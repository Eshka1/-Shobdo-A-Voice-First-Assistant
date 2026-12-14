"""POST /api/assistant: the new front door for everything the user says (Feature 17).

    page --text--> /api/assistant --Gemini--> conversation | action | sensitive

- conversation: the answer comes back here and is spoken.
- action: we send back a plain command ("remind me to ...", "call son"). The page runs it
  through the EXISTING pipeline (/api/voice-command and extras.js), so every reminder and
  call is still read back and needs a clear "yes". The AI itself executes nothing.
- sensitive: only a calm answer pointing to the red SOS button. Nothing runs.
- local / fallback: the page uses the old keyword pipeline (controls such as "repeat",
  or when the AI is switched off or failing).
"""
from datetime import datetime, timezone

from flask import Blueprint, current_app, jsonify, request
from flask_login import current_user, login_required
from pymongo.errors import PyMongoError

from app.extensions import limiter
from app.models.conversation import Conversation
from app.services import ai_service
from app.services.intent import MAX_TEXT_LENGTH, interpret
from app.services.voice_service import CONTROLS, clean_text
from app.utils.validators import _check_fields

assistant_bp = Blueprint('assistant', __name__, url_prefix='/api/assistant')

# Actions whose command is fixed: the AI cannot change what runs.
FIXED_COMMANDS = {
    'read_message': 'read my message',
    'show_reminders': 'show reminders',
    'show_messages': 'show messages',
    'show_shopping': 'show shopping list',
    'go_home': 'go home',
    'shopping_read': 'read the shopping list',
    'bill_demo': 'pay my bill',
}
# Actions the server pipeline handles: the command must parse to this same intent.
SERVER_INTENTS = {'reminder': 'reminder', 'call_contact': 'call', 'read_message': 'read_message'}

NO_LIVE_INFO = ('এখন আমি লাইভ খবর বা তথ্য দেখতে পারছি না, তাই আন্দাজে বলব না। '
                'রেডিও, টিভি বা পরিবারের কাউকে জিজ্ঞেস করতে পারেন।',
                "I can't check live news or information right now, so I won't guess. "
                'You could check the radio, TV, or ask a family member.')


def _bad_request(message):
    return jsonify({'error': message, 'code': 'invalid_request'}), 400


def build_command(action, details):
    """Turn the AI's choice into a plain command for the old pipeline, or None if unsafe."""
    if action in FIXED_COMMANDS:
        command = FIXED_COMMANDS[action]
    elif action == 'reminder' and details:
        command = 'remind me to ' + details
    elif action == 'call_contact' and details:
        command = 'call ' + details
    elif action == 'shopping_add' and details:
        command = 'add ' + details + ' to the list'
    else:
        return None
    command = clean_text(command)[:MAX_TEXT_LENGTH]
    expected = SERVER_INTENTS.get(action)
    if expected and interpret(command)['intent'] != expected:
        return None            # the rewrite does not mean what the AI said: do not use it
    return command


def _save(user_text, reply, lang):
    try:
        Conversation.add(current_user.id, user_text, reply, lang)
    except PyMongoError:
        pass                   # history is a convenience; the answer still reaches the user


@assistant_bp.route('', methods=['POST'])
@limiter.limit('20 per minute')
@login_required
def assistant():
    data = request.get_json(silent=True)
    problem = _check_fields(data, allowed=['text', 'lang'], required=['text'])
    if problem:
        return _bad_request(problem)
    if not isinstance(data['text'], str):
        return _bad_request('text must be a string')
    lang = data.get('lang', 'en')
    if lang not in ('en', 'bn'):
        return _bad_request('lang must be "en" or "bn"')
    text = clean_text(data['text'])
    if not 1 <= len(text) <= MAX_TEXT_LENGTH:
        return _bad_request(f'text must be 1-{MAX_TEXT_LENGTH} characters')

    # Repeat / slower / stop: instant, no AI needed.
    if interpret(text)['intent'] in CONTROLS:
        return jsonify({'state': 'local'}), 200

    cfg = current_app.config
    if not cfg.get('GEMINI_API_KEY'):
        return jsonify({'state': 'fallback', 'code': 'ai_off'}), 200

    try:
        history = Conversation.recent(current_user.id)
    except PyMongoError:
        history = []
    now = datetime.now(timezone.utc)
    keys = {'api_key': cfg['GEMINI_API_KEY'], 'model': cfg['AI_MODEL']}
    try:
        routed = ai_service.route(text, lang, history, now, **keys)
    except ai_service.AIUnavailable:
        return jsonify({'state': 'fallback', 'code': 'ai_unavailable'}), 200

    category, reply, reply_lang = routed['category'], routed['reply'], routed['reply_lang']

    if category == 'action':
        command = build_command(routed['action'], routed['details'])
        if command is None:
            return jsonify({'state': 'fallback', 'code': 'unclear_action'}), 200
        _save(text, reply, reply_lang)
        return jsonify({'state': 'action', 'action': routed['action'], 'command': command,
                        'reply': reply, 'reply_lang': reply_lang}), 200

    if category == 'sensitive':
        _save(text, reply, reply_lang)
        return jsonify({'state': 'sensitive', 'highlight': 'sos', 'reply': reply,
                        'reply_lang': reply_lang}), 200

    if routed['needs_live_info']:
        reply_lang = lang
        reply = NO_LIVE_INFO[0] if lang == 'bn' else NO_LIVE_INFO[1]
        if cfg.get('AI_WEB_SEARCH'):
            try:
                reply = ai_service.answer_live(text, lang, history, now, **keys)
            except ai_service.AIUnavailable:
                pass           # keep the honest "I can't check" answer

    _save(text, reply, reply_lang)
    return jsonify({'state': 'chat', 'reply': reply, 'reply_lang': reply_lang}), 200


@assistant_bp.route('/history', methods=['GET'])
@login_required
def history():
    try:
        turns = Conversation.recent(current_user.id)
    except PyMongoError:
        return jsonify({'error': 'Could not load the conversation', 'code': 'db_error'}), 503
    return jsonify({'turns': [Conversation.to_json(t) for t in turns]}), 200


@assistant_bp.route('/history', methods=['DELETE'])
@login_required
def clear_history():
    try:
        Conversation.clear(current_user.id)
    except PyMongoError:
        return jsonify({'error': 'Could not clear the conversation', 'code': 'db_error'}), 503
    return jsonify({'cleared': True}), 200
