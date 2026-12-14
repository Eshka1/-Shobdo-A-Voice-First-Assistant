from flask import Blueprint, jsonify, request
from flask_login import current_user, login_required
from pymongo.errors import PyMongoError

from app.extensions import limiter, mongo
from app.services.guide_content import PLATFORMS, TOPICS
from app.services.guide_engine import ACTIONS, GuideEngine, MongoGuideStore, topic_list
from app.utils.validators import _check_fields

guide_bp = Blueprint('guide', __name__, url_prefix='/api/guide')


def _bad_request(message):
    return jsonify({'error': message, 'code': 'invalid_request'}), 400


def _respond(payload, status=200):
    """Same aliases as /api/voice-command, so the page reads every reply the same way."""
    payload['state'] = payload['status']
    payload['message_bn'], payload['message_en'] = payload['speak_bn'], payload['speak_en']
    return jsonify(payload), status


@guide_bp.route('/topics', methods=['GET'])
@login_required
def topics():
    return jsonify({'topics': topic_list(), 'platforms': list(PLATFORMS)}), 200


@guide_bp.route('', methods=['POST'])
@limiter.limit('60 per minute')
@login_required
def guide_action():
    """Buttons only: the body is an allowlisted action, a known topic id and a known platform.
    No free text is accepted here (spoken text goes through /api/voice-command)."""
    data = request.get_json(silent=True)
    problem = _check_fields(data, allowed=['action', 'topic', 'platform'], required=['action'])
    if problem:
        return _bad_request(problem)
    action, topic, platform = data['action'], data.get('topic'), data.get('platform')
    if not all(v is None or isinstance(v, str) for v in (action, topic, platform)):
        return _bad_request('action, topic and platform must be strings')   # blocks {"$gt": ""} input
    if action not in ACTIONS:
        return _bad_request('unknown action')
    if platform is not None and platform not in PLATFORMS:
        return _bad_request('unknown platform')
    if action == 'start':
        if topic not in TOPICS:
            return _bad_request('unknown topic')
    elif topic is not None:
        return _bad_request('topic is only used with start')
    if action == 'platform' and platform is None:
        return _bad_request('platform is required')

    engine = GuideEngine(MongoGuideStore(mongo.db.guide_sessions))
    try:
        if action == 'start':
            payload = engine.start(current_user.id, topic, platform=platform)
        else:
            payload = engine.act(current_user.id, action, platform=platform)
    except PyMongoError:
        return _respond({'status': 'failed', 'code': 'db_error',
                         'speak_bn': 'এখন গাইড চালানো যাচ্ছে না। একটু পরে আবার চেষ্টা করুন।',
                         'speak_en': 'The guide is not available right now. Please try again soon.'}, 503)
    return _respond(payload)
