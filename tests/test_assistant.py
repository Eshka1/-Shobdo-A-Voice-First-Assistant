"""Feature 17 + 20: the AI router. Gemini is replaced by a fake, so no key or network is used."""
import json
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest
from flask import Flask

mongomock = pytest.importorskip('mongomock')

from app.extensions import mongo, login_manager, csrf, limiter
from app.models import init_indexes
from app.routes.assistant import assistant_bp
from app.routes.auth import auth_bp
from app.routes.reminders import reminders_bp
from app.services import ai_service
from app.utils.security import init_security

URL, HISTORY = '/api/assistant', '/api/assistant/history'


class FakeGemini:
    """Records every request and answers with the next queued reply."""

    def __init__(self):
        self.calls, self.replies = [], []
        self.models = SimpleNamespace(generate_content=self.generate_content)

    def queue(self, payload=None, text=None, error=None):
        self.replies.append((payload, text, error))

    def generate_content(self, model, contents, config):
        self.calls.append({'model': model, 'contents': contents, 'config': config})
        payload, text, error = self.replies.pop(0)
        if error:
            raise error
        return SimpleNamespace(text=json.dumps(payload) if payload is not None else text)


def routed(category='conversation', reply='Hello!', action='none', details='',
           live=False, lang='en'):
    return {'category': category, 'action': action, 'details': details,
            'needs_live_info': live, 'reply': reply, 'reply_lang': lang}


def make_app(key='test-key', web_search=False):
    app = Flask(__name__)
    app.config.update(SECRET_KEY='test-secret', RATELIMIT_ENABLED=False,
                      GEMINI_API_KEY=key, AI_MODEL='gemini-3.8-flash', AI_WEB_SEARCH=web_search)
    mongo.db = mongomock.MongoClient().db
    login_manager.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)
    init_security(app)
    for bp in (auth_bp, assistant_bp, reminders_bp):
        app.register_blueprint(bp)
    with app.app_context():
        init_indexes()
    return app


@pytest.fixture
def fake(monkeypatch):
    gemini = FakeGemini()
    monkeypatch.setattr(ai_service, '_client', gemini)
    return gemini


@pytest.fixture
def app():
    return make_app()


def new_user(name):
    return str(mongo.db.users.insert_one(
        {'name': name, 'email': f'{name}@example.com', 'role': 'user', 'password_hash': 'x',
         'created_at': datetime.now(timezone.utc)}).inserted_id)


class Client:
    def __init__(self, app, user_id=None):
        self.c = app.test_client()
        if user_id:
            with self.c.session_transaction() as s:
                s['_user_id'] = user_id
                s['_fresh'] = True
        self.token = self.c.get('/api/auth/csrf-token').get_json()['csrf_token']

    def say(self, text, lang='en'):
        return self.c.post(URL, json={'text': text, 'lang': lang}, headers={'X-CSRFToken': self.token})

    def history(self):
        return self.c.get(HISTORY)

    def clear(self):
        return self.c.delete(HISTORY, headers={'X-CSRFToken': self.token})


# ---- who may use it, and what is accepted ---------------------------------------
def test_anonymous_gets_401(app, fake):
    assert Client(app).say('hello').status_code == 401
    assert fake.calls == []


@pytest.mark.parametrize('body', [{}, {'text': 5}, {'text': ''}, {'text': 'x' * 301},
                                  {'text': 'hi', 'lang': 'fr'}, {'text': 'hi', 'user_id': 'x'}])
def test_bad_requests_are_400(app, fake, body):
    c = Client(app, new_user('alice'))
    r = c.c.post(URL, json=body, headers={'X-CSRFToken': c.token})
    assert r.status_code == 400 and fake.calls == []


def test_without_a_key_the_old_pipeline_is_used(fake):
    r = Client(make_app(key=''), new_user('alice')).say('why does it rain?')
    assert r.get_json() == {'state': 'fallback', 'code': 'ai_off'} and fake.calls == []


def test_repeat_and_stop_never_call_the_ai(app, fake):
    c = Client(app, new_user('alice'))
    for text in ('repeat', 'stop', 'আবার বলো'):
        assert c.say(text).get_json()['state'] == 'local'
    assert fake.calls == []


# ---- general conversation ---------------------------------------------------------
def test_conversation_is_answered_and_remembered(app, fake):
    c = Client(app, new_user('alice'))
    fake.queue(routed(reply='Rain falls when tiny water drops in clouds join and get heavy.'))
    r = c.say('Why does it rain?').get_json()
    assert r == {'state': 'chat', 'reply': 'Rain falls when tiny water drops in clouds join and get heavy.',
                 'reply_lang': 'en'}
    # the follow-up sends the earlier exchange as context
    fake.queue(routed(reply='Because cold air holds less water.'))
    c.say('and why is it cold?')
    sent = fake.calls[1]['contents']
    assert [m['role'] for m in sent] == ['user', 'model', 'user']
    assert sent[0]['parts'][0]['text'] == 'Why does it rain?'
    assert sent[2]['parts'][0]['text'] == 'and why is it cold?'
    assert len(c.history().get_json()['turns']) == 2


def test_the_ai_gets_the_real_dhaka_date_and_the_preferred_language(app, fake):
    fake.queue(routed(reply='আজ সোমবার।', lang='bn'))
    Client(app, new_user('alice')).say('আজ কী বার?', lang='bn')
    config = fake.calls[0]['config']
    assert 'Asia/Dhaka' in config.system_instruction
    assert 'Preferred language: Bangla' in config.system_instruction
    assert str(datetime.now(timezone.utc).year) in config.system_instruction
    assert config.response_mime_type == 'application/json' and config.response_json_schema


def test_answers_are_cleaned_for_speech(app, fake):
    fake.queue(routed(reply='**Rice**: wash it, then boil. See https://example.com [1]'))
    reply = Client(app, new_user('alice')).say('How can I cook rice?').get_json()['reply']
    assert reply == 'Rice: wash it, then boil. See 1'


def test_history_is_private_and_can_be_cleared(app, fake):
    alice, bob = Client(app, new_user('alice')), Client(app, new_user('bob'))
    fake.queue(routed(reply='Hi Alice'))
    alice.say('hello')
    assert bob.history().get_json()['turns'] == []          # never another user's conversation
    assert 'user_id' not in alice.history().get_json()['turns'][0]
    assert alice.clear().get_json() == {'cleared': True}
    assert alice.history().get_json()['turns'] == []
    fake.queue(routed(reply='Fresh start'))
    alice.say('hello again')
    assert len(fake.calls[1]['contents']) == 1                # cleared history is not sent


# ---- actions are never executed by the AI -------------------------------------------
def test_reminder_becomes_a_command_and_nothing_is_saved(app, fake):
    fake.queue(routed('action', 'Okay, a reminder.', 'reminder', 'ওষুধ খাওয়া tomorrow at 9 am'))
    r = Client(app, new_user('alice')).say('kal shokal 9tay oshudh khawar kotha mone koriye dio').get_json()
    assert r['state'] == 'action' and r['command'] == 'remind me to ওষুধ খাওয়া tomorrow at 9 am'
    # the page now sends this to /api/voice-command, which reads it back and waits for "yes"
    assert mongo.db.reminders.count_documents({}) == 0
    assert mongo.db.pending_actions.count_documents({}) == 0


@pytest.mark.parametrize('action,details,command', [
    ('call_contact', 'son', 'call son'),
    ('read_message', 'ignored text', 'read my message'),
    ('go_home', '', 'go home'),
    ('shopping_add', 'rice, lentils', 'add rice, lentils to the list'),
])
def test_actions_map_to_fixed_commands(app, fake, action, details, command):
    fake.queue(routed('action', 'Okay.', action, details))
    assert Client(app, new_user('alice')).say('do it').get_json()['command'] == command


@pytest.mark.parametrize('action,details', [('call_contact', ''), ('reminder', ''), ('none', '')])
def test_an_unusable_action_falls_back(app, fake, action, details):
    fake.queue(routed('action', 'Okay.', action, details))
    r = Client(app, new_user('alice')).say('something').get_json()
    assert r == {'state': 'fallback', 'code': 'unclear_action'}


def test_emergency_words_never_start_an_action(app, fake):
    fake.queue(routed('sensitive', 'Press the red SOS button. The emergency number is 999.'))
    r = Client(app, new_user('alice')).say('I need emergency assistance').get_json()
    assert r['state'] == 'sensitive' and r['highlight'] == 'sos'
    assert 'command' not in r and mongo.db.pending_actions.count_documents({}) == 0


def test_talking_about_emergencies_is_just_conversation(app, fake):
    fake.queue(routed(reply='Emergency services help in danger. In Bangladesh, call 999.'))
    r = Client(app, new_user('alice')).say('Tell me about emergency services').get_json()
    assert r['state'] == 'chat' and 'highlight' not in r


# ---- live information, failures and refusals ------------------------------------------
def test_live_questions_are_not_guessed_without_web_search(app, fake):
    fake.queue(routed(reply='Dhaka had big protests today.', live=True))     # must NOT be used
    r = Client(app, new_user('alice')).say('What is happening in Bangladesh?').get_json()
    assert 'protests' not in r['reply'] and "won't guess" in r['reply']
    assert len(fake.calls) == 1


def test_live_questions_use_web_search_when_enabled(fake):
    c = Client(make_app(web_search=True), new_user('alice'))
    fake.queue(routed(reply='Let me check.', live=True))
    fake.queue(text='According to BSS this morning, schools reopen on Sunday. https://bss.com.bd/x')
    r = c.say('What is the news?').get_json()
    assert r['reply'] == 'According to BSS this morning, schools reopen on Sunday.'
    assert fake.calls[1]['config'].tools[0].google_search is not None


@pytest.mark.parametrize('error', [ConnectionError('network down'), RuntimeError('429 quota')])
def test_api_failures_fall_back_to_the_keyword_pipeline(app, fake, error):
    fake.queue(error=error)
    r = Client(app, new_user('alice')).say('hello')
    assert r.status_code == 200 and r.get_json() == {'state': 'fallback', 'code': 'ai_unavailable'}


def test_broken_ai_output_falls_back(app, fake):
    fake.queue(text='not json at all')
    assert Client(app, new_user('alice')).say('hello').get_json()['state'] == 'fallback'
    fake.queue({'category': 'execute_anything', 'action': 'none', 'details': '',
                'needs_live_info': False, 'reply': 'x', 'reply_lang': 'en'})
    assert Client(app, new_user('bob')).say('hello').get_json()['state'] == 'fallback'


def test_a_blocked_answer_gets_a_safe_short_reply(app, fake):
    fake.queue(text=None)                       # Gemini's safety filter returns no text
    r = Client(app, new_user('alice')).say('something harmful').get_json()
    assert r['state'] == 'chat' and "can't help" in r['reply']


def test_the_model_comes_from_config(fake):
    app = make_app()
    app.config['AI_MODEL'] = 'gemini-3.5-flash-lite'
    fake.queue(routed())
    Client(app, new_user('alice')).say('hello')
    assert fake.calls[0]['model'] == 'gemini-3.5-flash-lite'
