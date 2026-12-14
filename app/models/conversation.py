"""Conversation history for the AI assistant (Feature 17 / 20).

One document = one exchange: what the user said and what Shobdo answered.
Every query is scoped by user_id taken from the session, so nobody can read another
person's conversation. Old exchanges are deleted automatically after 7 days (TTL index).
"""
from datetime import datetime, timezone

from app.extensions import mongo
from app.models.reminder import _iso, _oid

UTC = timezone.utc
MAX_TURNS = 10            # how many past exchanges are sent to the AI as context
MAX_STORED_TEXT = 1000


class Conversation:
    collection = 'conversations'

    @staticmethod
    def add(user_id, user_text, reply, reply_lang):
        owner = _oid(user_id)
        if owner is None:
            raise ValueError('invalid user_id')
        mongo.db[Conversation.collection].insert_one({
            'user_id': owner,
            'user_text': user_text[:MAX_STORED_TEXT],
            'reply': reply[:MAX_STORED_TEXT],
            'reply_lang': reply_lang,
            'created_at': datetime.now(UTC),
        })

    @staticmethod
    def recent(user_id, limit=MAX_TURNS):
        """Oldest first, so it can be sent to the AI in order."""
        owner = _oid(user_id)
        if owner is None:
            return []
        docs = list(mongo.db[Conversation.collection].find({'user_id': owner})
                    .sort('created_at', -1).limit(limit))
        return docs[::-1]

    @staticmethod
    def clear(user_id):
        owner = _oid(user_id)
        if owner is None:
            return 0
        return mongo.db[Conversation.collection].delete_many({'user_id': owner}).deleted_count

    @staticmethod
    def to_json(doc):
        """Never includes user_id."""
        return {'user_text': doc['user_text'], 'reply': doc['reply'],
                'reply_lang': doc.get('reply_lang', 'en'), 'created_at': _iso(doc['created_at'])}
