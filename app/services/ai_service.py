"""General AI conversation + intent routing (Features 17 and 20), using Google Gemini.

Gemini reads what the user said and sorts it into ONE of three kinds:

  conversation  -> Shobdo just answers (questions, chat, stories, explanations).
  action        -> an app action (reminder, call, read message, navigation, shopping list).
                   The AI never runs it. It only names the action; the route turns that
                   into a plain command for the EXISTING pipeline, which still reads the
                   details back and waits for a clear "yes" before anything is saved.
  sensitive     -> emergency / SOS / money. Nothing runs at all. Shobdo only tells the
                   user to press the red SOS button (the dedicated, confirmed workflow).

The API key never leaves the server. If the AI fails for any reason, AIUnavailable is
raised and the caller falls back to the old keyword pipeline.
"""
import json
import logging
import re

from google import genai
from google.genai import types

from app.services.bangla_datetime import TZ

log = logging.getLogger(__name__)

ACTIONS = ('none', 'reminder', 'call_contact', 'read_message', 'show_reminders',
           'show_messages', 'show_shopping', 'go_home', 'shopping_add', 'shopping_read',
           'bill_demo')
MAX_REPLY_CHARS = 700

ROUTE_SCHEMA = {
    'type': 'object',
    'properties': {
        'category': {'type': 'string', 'enum': ['conversation', 'action', 'sensitive']},
        'action': {'type': 'string', 'enum': list(ACTIONS)},
        'details': {'type': 'string'},
        'needs_live_info': {'type': 'boolean'},
        'reply': {'type': 'string'},
        'reply_lang': {'type': 'string', 'enum': ['bn', 'en']},
    },
    'required': ['category', 'action', 'details', 'needs_live_info', 'reply', 'reply_lang'],
}

SYSTEM_PROMPT = """You are Shobdo, a warm, patient voice assistant for elderly people in \
Bangladesh, many of whom cannot read. Everything you write is read aloud by text-to-speech.

How to answer
- Default length: 1-3 short sentences. Simple everyday words. No lists, tables, markdown, \
emoji, or web links: they cannot be spoken.
- Explain hard ideas with a simple example from daily life.
- Answer in the user's preferred language (given below) unless they clearly ask for the \
other one. Bangla means natural spoken Bangla (Bangladesh), not formal written Bangla.
- Users may speak Bangla, English, or a mix (Banglish). Speech recognition makes mistakes: \
guess the most likely meaning. If you really cannot tell what they want, ask ONE short question.
- Use the earlier conversation for follow-up questions ("and why?", "tell me more").

Honesty and safety
- Never pretend to know. If you are not sure, say so simply.
- Today's date and time are given below; use them. Never invent news, prices, weather, \
scores or other live facts. If the user asks for anything current or recent, set \
needs_live_info=true and in reply say briefly that you will check.
- No dangerous, illegal or harmful instructions. For health, medicine doses, law or money, \
give only general safe information and say to ask a doctor / trusted person.
- You cannot see the user's messages, contacts or reminders, and you cannot place calls.

Routing: choose exactly one category
1. conversation: questions, chat, stories, jokes, explanations, word meanings, asking how \
to do something, ANY talk ABOUT emergencies, phones, reminders or messages.
2. action: ONLY when the user is clearly asking Shobdo to do one of these app tasks now:
   reminder       details = "<what to remember, in the user's own words> <day> at <time>", \
e.g. "ওষুধ খাওয়া tomorrow at 9 am" or "call the doctor today at 5:30 pm". Write day and \
time in English (today / tomorrow, "9 am", "8:30 pm"). If the user gave no time, leave the \
time out (the app will ask). If the user did not say WHAT to remember, do not use action: \
use conversation and ask what to remind them about.
   call_contact   details = the person's name or relation as said (e.g. "son", "ছেলে", \
"Rahima"). Use this for "call X" and also for "find X's number/contact".
   read_message   read the user's next message aloud. details = "".
   show_reminders / show_messages / show_shopping / go_home   move on the screen. details = "".
   shopping_add   details = the items, comma separated (e.g. "rice, lentils").
   shopping_read  read the shopping list. details = "".
   bill_demo      pay a bill (a demonstration only). details = "".
   For action, reply = one short sentence saying what you are starting.
3. sensitive: the user says they are in danger, hurt, very ill, need an ambulance / police \
/ emergency help, or asks you to call an emergency number. Do NOT start any action. reply = \
calmly tell them to press the red SOS button on the screen, and that in Bangladesh the \
national emergency number is 999.
Never choose action or sensitive just because a word like "call", "emergency" or \
"reminder" appears: "tell me about emergency services" is conversation.
For conversation and sensitive, action = "none" and details = "".
reply_lang = the language your reply is written in ("bn" or "en")."""

LIVE_SYSTEM_PROMPT = """You are Shobdo, a voice assistant for elderly people in Bangladesh. \
Your answer is read aloud. Search the web, then answer in 2-4 short, simple sentences. \
Say where the information comes from and how recent it is (e.g. "According to Prothom Alo \
this morning..."). If the search finds nothing reliable, say you could not confirm it. \
Never guess. No links, lists or markdown. Answer in {language}."""


class AIUnavailable(Exception):
    """The AI could not answer (no key, network, API error, bad output). Use the fallback."""


_client = None


def get_client(api_key):
    global _client
    if _client is None:
        # Short timeout (milliseconds): a person is waiting with the phone in their hand.
        _client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=20000))
    return _client


def _context(lang, now):
    local = now.astimezone(TZ)
    language = 'Bangla' if lang == 'bn' else 'English'
    return (f"Preferred language: {language}.\n"
            f"Now in Bangladesh: {local.strftime('%A, %d %B %Y, %I:%M %p')} (Asia/Dhaka).")


def _contents(history, text):
    """Gemini calls the assistant role 'model'."""
    out = []
    for turn in history:
        out.append({'role': 'user', 'parts': [{'text': turn['user_text']}]})
        out.append({'role': 'model', 'parts': [{'text': turn['reply']}]})
    out.append({'role': 'user', 'parts': [{'text': text}]})
    return out


def _generate(client, model, contents, config):
    """One Gemini call. Every failure becomes AIUnavailable (logged without user content)."""
    try:
        response = client.models.generate_content(model=model, contents=contents, config=config)
    except Exception as e:      # API errors (4xx/5xx, quota 429) and network errors alike
        log.warning('AI request failed: %s %s', type(e).__name__, getattr(e, 'code', ''))
        raise AIUnavailable()
    return (response.text or '').strip()      # empty when Gemini blocked the answer for safety


def speakable(text):
    """Remove things TTS reads badly: links, markdown symbols, citation brackets."""
    text = re.sub(r'https?://\S+', '', text)
    text = re.sub(r'[*_#`>\[\]]', '', text)
    return ' '.join(text.split())[:MAX_REPLY_CHARS]


def route(text, lang, history, now, *, api_key, model, client=None):
    """Return a dict with category, action, details, needs_live_info, reply, reply_lang."""
    client = client or get_client(api_key)
    raw = _generate(client, model, _contents(history, text), types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT + '\n\n' + _context(lang, now),
        response_mime_type='application/json',
        response_json_schema=ROUTE_SCHEMA,
        max_output_tokens=2000))
    if not raw:                              # blocked by Gemini's safety filter
        return {'category': 'conversation', 'action': 'none', 'details': '',
                'needs_live_info': False, 'reply_lang': lang,
                'reply': 'এ বিষয়ে আমি সাহায্য করতে পারব না।' if lang == 'bn'
                else "Sorry, I can't help with that."}
    try:
        data = json.loads(raw)
    except ValueError:
        log.warning('AI request failed: output was not JSON')
        raise AIUnavailable()
    # Double-check the shape even though the schema should guarantee it.
    if (not isinstance(data, dict)
            or data.get('category') not in ('conversation', 'action', 'sensitive')
            or data.get('action') not in ACTIONS
            or data.get('reply_lang') not in ('bn', 'en')
            or not isinstance(data.get('reply'), str)
            or not isinstance(data.get('details'), str)):
        raise AIUnavailable()
    data['needs_live_info'] = data.get('needs_live_info') is True
    data['reply'] = speakable(data['reply'])
    data['details'] = ' '.join(data['details'].split())[:200]
    return data


def answer_live(text, lang, history, now, *, api_key, model, client=None):
    """Answer a question about current events with Google Search grounding."""
    client = client or get_client(api_key)
    language = 'Bangla' if lang == 'bn' else 'English'
    reply = speakable(_generate(client, model, _contents(history, text), types.GenerateContentConfig(
        system_instruction=LIVE_SYSTEM_PROMPT.format(language=language) + '\n' + _context(lang, now),
        tools=[types.Tool(google_search=types.GoogleSearch())],
        max_output_tokens=4000)))
    if not reply:
        raise AIUnavailable()
    return reply
