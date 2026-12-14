"""Feature 18: login pages, registration, caregiver pairing and device-bound sessions."""
from datetime import datetime, timedelta, timezone

import pytest
from bson import ObjectId
from flask import Flask, jsonify

mongomock = pytest.importorskip('mongomock')

from app.extensions import mongo, login_manager, csrf, limiter
from app.models import init_indexes
from app.routes.auth import auth_bp
from app.routes.caregiver import caregiver_bp
from app.routes.contacts import contacts_bp
from app.routes.pages import pages_bp
from app.routes.reminders import reminders_bp
from app.utils.security import init_security

PASSWORD = 'garden2024'


def make_app():
    app = Flask(__name__)
    app.config.update(SECRET_KEY='test-secret', RATELIMIT_ENABLED=False)
    mongo.db = mongomock.MongoClient().db
    login_manager.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)
    init_security(app)
    for bp in (auth_bp, caregiver_bp, contacts_bp, reminders_bp, pages_bp):
        app.register_blueprint(bp)

    @app.errorhandler(403)
    def forbidden(error):
        return jsonify({'error': 'Forbidden'}), 403
    with app.app_context():
        init_indexes()
    return app


@pytest.fixture
def app():
    return make_app()


class Client:
    def __init__(self, app):
        self.c = app.test_client()
        self.refresh()

    def refresh(self):
        self.token = self.c.get('/api/auth/csrf-token').get_json()['csrf_token']

    def get(self, url):
        return self.c.get(url)

    def post(self, url, body=None):
        r = self.c.post(url, json=body, headers={'X-CSRFToken': self.token})
        if r.is_json and r.get_json().get('csrf_token'):
            self.token = r.get_json()['csrf_token']
        return r

    def delete(self, url):
        return self.c.delete(url, headers={'X-CSRFToken': self.token})


def signed_in(app, email, account_type='caregiver'):
    c = Client(app)
    assert c.post('/api/auth/register', {'name': 'Nadia', 'email': email, 'password': PASSWORD,
                                         'account_type': account_type}).status_code == 201
    assert c.post('/api/auth/login', {'email': email, 'password': PASSWORD}).status_code == 200
    return c


def add_person(caregiver, name='Ammu'):
    return caregiver.post('/api/caregiver/people', {'name': name}).get_json()['person']['id']


def pair(app, caregiver, person_id):
    code = caregiver.post(f'/api/caregiver/people/{person_id}/pairing-code').get_json()['code']
    phone = Client(app)
    assert phone.post('/api/auth/pair', {'code': code}).status_code == 200
    return phone, code


# ---- registration and login ----------------------------------------------------------
def test_register_rejects_admin_and_weak_passwords(app):
    c = Client(app)
    base = {'name': 'Eve', 'email': 'eve@example.com', 'password': PASSWORD}
    assert c.post('/api/auth/register', {**base, 'account_type': 'admin'}).status_code == 400
    for weak in ('short1', 'onlyletters', '12345678', 'eve@example.com'):
        assert c.post('/api/auth/register', {**base, 'password': weak}).status_code == 400
    assert mongo.db.users.count_documents({}) == 0


def test_register_hashes_the_password_and_blocks_duplicates(app):
    c = Client(app)
    body = {'name': 'Nadia', 'email': 'Nadia@Example.com', 'password': PASSWORD, 'account_type': 'caregiver'}
    r = c.post('/api/auth/register', body)
    assert r.status_code == 201 and r.get_json()['user']['role'] == 'caregiver'
    assert 'password' not in str(r.get_json())
    doc = mongo.db.users.find_one({'email': 'nadia@example.com'})
    assert doc['password_hash'].startswith('$2b$12$') and PASSWORD not in doc['password_hash']
    assert c.post('/api/auth/register', body).status_code == 409


def test_wrong_password_gives_the_same_safe_error(app):
    signed_in(app, 'nadia@example.com')
    c = Client(app)
    wrong = c.post('/api/auth/login', {'email': 'nadia@example.com', 'password': 'nope12345'})
    missing = c.post('/api/auth/login', {'email': 'nobody@example.com', 'password': 'nope12345'})
    assert wrong.status_code == missing.status_code == 401
    assert wrong.get_json() == missing.get_json() == {'error': 'Invalid credentials'}


def test_logout_ends_the_session(app):
    c = signed_in(app, 'nadia@example.com')
    assert c.get('/api/auth/me').status_code == 200
    assert c.post('/api/auth/logout').status_code == 200
    assert c.get('/api/auth/me').status_code == 401


def test_forms_without_csrf_token_are_rejected(app):
    c = app.test_client()
    r = c.post('/api/auth/login', json={'email': 'a@b.co', 'password': PASSWORD})
    assert r.status_code == 400


def test_pages(app):
    c = Client(app)
    assert c.get('/login').status_code == 200 and b'Sign in' in c.get('/login').data
    assert c.get('/register').status_code == 200
    assert c.get('/pair').status_code == 200
    assert c.get('/').status_code == 302 and c.get('/caregiver').status_code == 302
    user = signed_in(app, 'solo@example.com', 'user')
    assert user.get('/').status_code == 200
    assert user.get('/caregiver').status_code == 302          # not a caregiver
    assert signed_in(app, 'care@example.com').get('/caregiver').status_code == 200


# ---- caregiver permissions --------------------------------------------------------------
def test_normal_users_cannot_use_caregiver_routes(app):
    user = signed_in(app, 'solo@example.com', 'user')
    assert user.get('/api/caregiver/people').status_code == 403
    assert Client(app).get('/api/caregiver/people').status_code == 401


def test_a_caregiver_only_sees_their_own_people(app):
    nadia, other = signed_in(app, 'nadia@example.com'), signed_in(app, 'other@example.com')
    pid = add_person(nadia)
    assert other.get('/api/caregiver/people').get_json()['people'] == []
    for url in (f'/api/caregiver/people/{pid}/pairing-code', f'/api/caregiver/people/{pid}/sign-out'):
        assert other.post(url).status_code == 404
    assert other.get(f'/api/caregiver/people/{pid}/contacts').status_code == 404


# ---- pairing a phone ------------------------------------------------------------------
def test_pairing_signs_the_phone_in_without_a_password(app):
    nadia = signed_in(app, 'nadia@example.com')
    pid = add_person(nadia)
    phone, code = pair(app, nadia, pid)
    me = phone.get('/api/auth/me').get_json()['user']
    assert me['name'] == 'Ammu' and me['role'] == 'user' and me['paired_device'] is True
    assert phone.get('/api/reminders').status_code == 200
    assert phone.c.get_cookie('remember_token') is not None          # stays signed in
    assert Client(app).post('/api/auth/pair', {'code': code}).status_code == 401   # one use only
    assert nadia.get('/api/caregiver/people').get_json()['people'][0]['paired'] is True


def test_the_elder_account_cannot_log_in_with_a_password(app):
    nadia = signed_in(app, 'nadia@example.com')
    add_person(nadia)
    email = mongo.db.users.find_one({'managed_by': {'$exists': True}})['email']
    for guess in ('', 'None', PASSWORD):
        assert Client(app).post('/api/auth/login', {'email': email, 'password': guess}).status_code == 401


def test_expired_and_wrong_codes_fail(app):
    nadia = signed_in(app, 'nadia@example.com')
    pid = add_person(nadia)
    code = nadia.post(f'/api/caregiver/people/{pid}/pairing-code').get_json()['code']
    mongo.db.pairing_codes.update_many({}, {'$set': {'expires_at': datetime.now(timezone.utc) - timedelta(seconds=1)}})
    phone = Client(app)
    assert phone.post('/api/auth/pair', {'code': code}).status_code == 401
    for bad in ({'code': '12'}, {'code': {'$ne': ''}}, {'code': '123456', 'user_id': pid}):
        assert phone.post('/api/auth/pair', bad).status_code == 400
    assert phone.get('/api/auth/me').status_code == 401


def test_codes_are_stored_hashed(app):
    nadia = signed_in(app, 'nadia@example.com')
    code = nadia.post(f'/api/caregiver/people/{add_person(nadia)}/pairing-code').get_json()['code']
    assert code not in str(list(mongo.db.pairing_codes.find()))


def test_bangla_digits_work(app):
    nadia = signed_in(app, 'nadia@example.com')
    code = nadia.post(f'/api/caregiver/people/{add_person(nadia)}/pairing-code').get_json()['code']
    bangla = code.translate(str.maketrans('0123456789', '০১২৩৪৫৬৭৮৯'))
    assert Client(app).post('/api/auth/pair', {'code': bangla}).status_code == 200


def test_caregiver_can_sign_the_phone_out_remotely(app):
    nadia = signed_in(app, 'nadia@example.com')
    pid = add_person(nadia)
    phone, _ = pair(app, nadia, pid)
    assert nadia.post(f'/api/caregiver/people/{pid}/sign-out').status_code == 200
    assert phone.get('/api/auth/me').status_code == 401              # session AND remember cookie dead
    assert mongo.db.users.find_one({'_id': ObjectId(pid)})['session_version'] == 1


# ---- contacts the caregiver sets up -----------------------------------------------------
def test_caregiver_contacts_reach_the_phone_and_sos_is_unique(app):
    nadia = signed_in(app, 'nadia@example.com')
    pid = add_person(nadia)
    url = f'/api/caregiver/people/{pid}/contacts'
    assert nadia.post(url, {'name': 'ছেলে', 'phone': '+8801700000001', 'sos': True}).status_code == 201
    assert nadia.post(url, {'name': 'মেয়ে', 'phone': '+8801700000002', 'sos': True}).status_code == 201
    assert nadia.post(url, {'name': '<b>x</b>', 'phone': '1'}).status_code == 400
    phone, _ = pair(app, nadia, pid)
    contacts = phone.get('/api/contacts').get_json()['contacts']
    assert [c['name'] for c in contacts if 'sos' in c['aliases']] == ['মেয়ে']
    assert len(contacts) == 2
