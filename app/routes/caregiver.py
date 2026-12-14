"""Caregiver pairing (Feature 18), following the plan's security design (section 9.2):

  - the elderly person never types a password;
  - a caregiver (password + login) adds them, then gets a 6-digit one-time code;
  - the code typed on the elder's phone signs THAT phone in (device-bound session);
  - the caregiver can sign that phone out at any time, and adds the phone's contacts.

A caregiver only ever sees the people they added: every query includes managed_by.
"""
import secrets
from datetime import datetime, timedelta, timezone

from flask import Blueprint, jsonify, request
from flask_login import current_user, login_required
from pymongo.errors import DuplicateKeyError

from app.extensions import limiter, mongo
from app.models.contact import Contact, MAX_CONTACTS_PER_USER, clean_phone
from app.models.reminder import _oid
from app.routes.auth import code_hash
from app.routes.contacts import _clean_name
from app.utils.security import caregiver_required
from app.utils.validators import _check_fields

caregiver_bp = Blueprint('caregiver', __name__, url_prefix='/api/caregiver')

CODE_LIFETIME = timedelta(minutes=10)
MAX_PEOPLE = 10
SOS_ALIAS = 'sos'          # the contact the red SOS button offers to call


def _error(message, code, status):
    return jsonify({'error': message, 'code': code}), status


def _my_person(person_id):
    """The elder, only if THIS caregiver added them (otherwise None -> 404)."""
    pid, me = _oid(person_id), _oid(current_user.id)
    if pid is None or me is None:
        return None
    return mongo.db.users.find_one({'_id': pid, 'managed_by': me})


def _person_json(doc):
    paired = doc.get('device_paired_at')
    return {'id': str(doc['_id']), 'name': doc['name'], 'paired': paired is not None}


@caregiver_bp.route('/people', methods=['GET'])
@login_required
@caregiver_required
def list_people():
    docs = mongo.db.users.find({'managed_by': _oid(current_user.id)}).sort('created_at', 1)
    return jsonify({'people': [_person_json(d) for d in docs]}), 200


@caregiver_bp.route('/people', methods=['POST'])
@limiter.limit('10 per minute')
@login_required
@caregiver_required
def add_person():
    data = request.get_json(silent=True)
    problem = _check_fields(data, allowed=['name'], required=['name'])
    if problem:
        return _error(problem, 'invalid_request', 400)
    name = _clean_name(data['name'])
    if name is None:
        return _error('Name must be 1-60 letters, digits or spaces', 'invalid_name', 400)
    me = _oid(current_user.id)
    if mongo.db.users.count_documents({'managed_by': me}) >= MAX_PEOPLE:
        return _error(f'You can add at most {MAX_PEOPLE} people', 'limit_reached', 409)
    doc = {
        'name': name,
        # Placeholder address (the users.email index is unique). Nobody can log in with it:
        # there is no password hash, so /api/auth/login always says "Invalid credentials".
        'email': f'elder-{secrets.token_hex(8)}@paired.shobdo.invalid',
        'password_hash': None,
        'role': 'user',
        'managed_by': me,
        'session_version': 0,
        'created_at': datetime.now(timezone.utc),
    }
    doc['_id'] = mongo.db.users.insert_one(doc).inserted_id
    return jsonify({'person': _person_json(doc)}), 201


@caregiver_bp.route('/people/<person_id>/pairing-code', methods=['POST'])
@limiter.limit('10 per minute')
@login_required
@caregiver_required
def new_pairing_code(person_id):
    person = _my_person(person_id)
    if person is None:
        return _error('Not found', 'not_found', 404)
    now = datetime.now(timezone.utc)
    mongo.db.pairing_codes.delete_many({'user_id': person['_id']})     # one live code per person
    for _ in range(5):                       # avoid two live codes that happen to be equal
        code = f'{secrets.randbelow(1_000_000):06d}'
        if not mongo.db.pairing_codes.find_one({'code_hash': code_hash(code), 'expires_at': {'$gt': now}}):
            break
    mongo.db.pairing_codes.insert_one({'user_id': person['_id'], 'code_hash': code_hash(code),
                                       'expires_at': now + CODE_LIFETIME, 'created_at': now})
    return jsonify({'code': code, 'expires_in_seconds': int(CODE_LIFETIME.total_seconds())}), 201


@caregiver_bp.route('/people/<person_id>/sign-out', methods=['POST'])
@login_required
@caregiver_required
def sign_out_phone(person_id):
    """Ends every session of this person at once (lost or shared phone)."""
    person = _my_person(person_id)
    if person is None:
        return _error('Not found', 'not_found', 404)
    mongo.db.users.update_one({'_id': person['_id']},
                              {'$inc': {'session_version': 1}, '$unset': {'device_paired_at': ''}})
    mongo.db.pairing_codes.delete_many({'user_id': person['_id']})
    return jsonify({'signed_out': True}), 200


# ------------------------------------------------------------------ their contacts
@caregiver_bp.route('/people/<person_id>/contacts', methods=['GET'])
@login_required
@caregiver_required
def list_person_contacts(person_id):
    person = _my_person(person_id)
    if person is None:
        return _error('Not found', 'not_found', 404)
    return jsonify({'contacts': [Contact.to_json(c) for c in Contact.find_by_user(person['_id'])]}), 200


@caregiver_bp.route('/people/<person_id>/contacts', methods=['POST'])
@limiter.limit('20 per minute')
@login_required
@caregiver_required
def add_person_contact(person_id):
    person = _my_person(person_id)
    if person is None:
        return _error('Not found', 'not_found', 404)
    data = request.get_json(silent=True)
    problem = _check_fields(data, allowed=['name', 'phone', 'sos'], required=['name', 'phone'])
    if problem:
        return _error(problem, 'invalid_request', 400)
    name, phone = _clean_name(data['name']), clean_phone(data['phone'])
    if name is None:
        return _error('Name must be 1-60 letters, digits or spaces', 'invalid_name', 400)
    if phone is None:
        return _error('Phone must be 3-15 digits, optionally starting with +', 'invalid_phone', 400)
    if not isinstance(data.get('sos', False), bool):
        return _error('sos must be true or false', 'invalid_request', 400)
    owner = person['_id']
    if Contact.count_for_user(owner) >= MAX_CONTACTS_PER_USER:
        return _error('Contact limit reached', 'limit_reached', 409)
    if data.get('sos'):        # only one SOS contact: take the label off the old one
        mongo.db.contacts.update_many({'user_id': owner}, {'$pull': {'aliases': SOS_ALIAS}})
    try:
        cid = Contact.create(owner, name, phone, [SOS_ALIAS] if data.get('sos') else [])
    except DuplicateKeyError:
        return _error('This person already has a contact with this name', 'duplicate_contact', 409)
    return jsonify({'contact': Contact.to_json(Contact.find_by_id(cid, owner))}), 201


@caregiver_bp.route('/people/<person_id>/contacts/<contact_id>', methods=['DELETE'])
@login_required
@caregiver_required
def delete_person_contact(person_id, contact_id):
    person = _my_person(person_id)
    if person is None or not Contact.delete(contact_id, person['_id']):
        return _error('Not found', 'not_found', 404)
    return jsonify({'deleted': True}), 200
