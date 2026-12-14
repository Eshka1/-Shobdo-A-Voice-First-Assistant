import hashlib
import hmac
import os
import re
import secrets
from datetime import datetime, timezone

import bcrypt
from flask import Blueprint, request, jsonify, session, current_app, abort
from flask_login import login_user, logout_user, login_required, current_user
from flask_wtf.csrf import generate_csrf
from pymongo.errors import DuplicateKeyError, PyMongoError
from app.extensions import mongo, limiter
from app.models.user import User, LoginUser
from app.services.demo_data import seed_demo_data
from app.utils.validators import validate_register, validate_login

auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')

# Burns the same CPU time when the email doesn't exist (anti-enumeration)
_DUMMY_HASH = bcrypt.hashpw(b'not-a-real-password', bcrypt.gensalt(rounds=12))


def _invalid_credentials():
    return jsonify({'error': 'Invalid credentials'}), 401


@auth_bp.route('/csrf-token', methods=['GET'])
def csrf_token():
    return jsonify({'csrf_token': generate_csrf()}), 200


@auth_bp.route('/register', methods=['POST'])
@limiter.limit('10 per minute')
def register():
    data, error = validate_register(request.get_json(silent=True))
    if error:
        return jsonify({'error': error}), 400

    # Role is decided by the server. The request may only choose user or caregiver
    # (validated above); admin is never possible from this form.
    role = data['account_type']
    bootstrap = os.environ.get('ADMIN_BOOTSTRAP_EMAIL', '').strip().lower()
    if bootstrap and data['email'] == bootstrap \
            and mongo.db.users.count_documents({'role': 'admin'}) == 0:
        role = 'admin'

    try:
        user_id = User.create(data['name'], data['email'], data['password'], role)
    except DuplicateKeyError:
        return jsonify({'error': 'Could not register with these details'}), 409

    user = User.find_by_id(user_id)
    return jsonify({'user': User.to_json(user)}), 201


@auth_bp.route('/login', methods=['POST'])
@limiter.limit('5 per minute')
def login():
    data, error = validate_login(request.get_json(silent=True))
    if error:
        return jsonify({'error': error}), 400

    password = data['password']
    if len(password.encode('utf-8')) > 72:
        return _invalid_credentials()

    user = User.find_by_email(data['email'])
    if user is None:
        bcrypt.checkpw(password.encode('utf-8'), _DUMMY_HASH)
        return _invalid_credentials()
    if not User.verify_password(user, password):
        return _invalid_credentials()

    session.clear()
    login_user(LoginUser(user), remember=False)
    session.permanent = True
    return jsonify({'user': User.to_json(user),
                    'csrf_token': generate_csrf()}), 200


# ---------------------------------------------------------------- phone pairing (Feature 18)
_CODE_RE = re.compile(r'^[0-9]{6}$')
_TO_ASCII = str.maketrans('০১২৩৪৫৬৭৮৯', '0123456789')


def code_hash(code):
    """Only a keyed hash of a pairing code is stored, never the code itself."""
    key = current_app.config['SECRET_KEY'].encode('utf-8')
    return hmac.new(key, code.encode('utf-8'), hashlib.sha256).hexdigest()


@auth_bp.route('/pair', methods=['POST'])
@limiter.limit('5 per minute')
def pair_device():
    """An elderly user's phone types the 6-digit code its caregiver got. No password.

    The code works once, for 10 minutes. The phone then stays signed in (remember-me
    cookie) until the caregiver presses "Sign out this phone"."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or set(data) != {'code'} or not isinstance(data['code'], str):
        return jsonify({'error': 'Send only {"code": "123456"}'}), 400
    code = ''.join(data['code'].translate(_TO_ASCII).split())    # Bangla digits are fine too
    if not _CODE_RE.match(code):
        return jsonify({'error': 'The code has 6 digits'}), 400

    now = datetime.now(timezone.utc)
    # Atomic: a code can be used only once, even if two phones send it at the same moment.
    record = mongo.db.pairing_codes.find_one_and_delete(
        {'code_hash': code_hash(code), 'expires_at': {'$gt': now}})
    if record is None:
        return jsonify({'error': 'This code is wrong or has expired. Ask your family for a new one.'}), 401
    user = mongo.db.users.find_one({'_id': record['user_id']})
    if user is None or user.get('role') != 'user':
        return jsonify({'error': 'This code is wrong or has expired. Ask your family for a new one.'}), 401

    mongo.db.users.update_one({'_id': user['_id']}, {'$set': {'device_paired_at': now}})
    session.clear()
    login_user(LoginUser(user), remember=True)
    session.permanent = True
    return jsonify({'user': User.to_json(user), 'csrf_token': generate_csrf()}), 200


def _demo_user():
    """Find (or create once) the shared demo user. Returns None if it must not be used."""
    email = current_app.config['DEMO_USER_EMAIL']
    user = User.find_by_email(email)
    if user is None:
        try:
            # Random password that nobody knows: the normal /login can never open this account.
            User.create('Demo User', email, secrets.token_urlsafe(32), 'user')
        except DuplicateKeyError:
            pass                      # another request created it a moment ago
        user = User.find_by_email(email)
    if user is None or user.get('role') != 'user':     # never sign anyone in as an admin
        return None
    return user


def _sign_in_demo_user():
    """Returns the demo user's document, or None if the sign-in did not happen."""
    user = _demo_user()
    if user is None:
        return None
    seed_demo_data(str(user['_id']))
    session.clear()
    login_user(LoginUser(user), remember=False)
    session.permanent = True
    return user


@auth_bp.before_app_request
def demo_sign_in_on_page_load():
    """Demo mode only: opening the home page signs the visitor in as the demo user, so the
    page needs no login form (the target users cannot type one). It does nothing when
    DEMO_LOGIN_ENABLED is off, for any other URL, or for someone who is already signed in."""
    if request.endpoint != 'pages.home' or not current_app.config.get('DEMO_LOGIN_ENABLED'):
        return
    if current_user.is_authenticated:
        return
    try:
        _sign_in_demo_user()
    except PyMongoError:
        pass          # database down: still show the page; the API calls will report the problem


@auth_bp.route('/demo-login', methods=['POST'])
@limiter.limit('10 per minute')
def demo_login():
    """Sign the browser in as the shared demo user, with no password typed.

    It only works when DEMO_LOGIN_ENABLED=true is set on the server; otherwise it answers 404
    exactly like a route that does not exist. The request body is ignored: the browser cannot
    choose which account it gets, and the demo user is always an ordinary 'user', never admin.
    (The home page already does this by itself in demo mode; this route is for other clients.)
    """
    if not current_app.config.get('DEMO_LOGIN_ENABLED'):
        abort(404)
    user = _sign_in_demo_user()
    if user is None:
        return jsonify({'error': 'Demo sign-in is not available'}), 503
    return jsonify({'user': User.to_json(user), 'csrf_token': generate_csrf()}), 200


@auth_bp.route('/logout', methods=['POST'])
@login_required
def logout():
    logout_user()
    session.clear()
    return jsonify({'message': 'Logged out'}), 200


@auth_bp.route('/me', methods=['GET'])
@login_required
def me():
    return jsonify({'user': {'id': current_user.id, 'name': current_user.name,
                             'email': current_user.email, 'role': current_user.role,
                             'paired_device': current_user.managed}}), 200
