from app.extensions import mongo

def init_indexes():
    """Create database indexes for performance and uniqueness"""
    # Users: email must be unique (prevents duplicate accounts)
    mongo.db.users.create_index('email', unique=True)

    # Reminders: fast lookup by user + time
    mongo.db.reminders.create_index([('user_id', 1), ('remind_at', 1)])
    mongo.db.reminders.create_index([('user_id', 1), ('status', 1)])

    # Reminders: the same user cannot have two PENDING reminders with the same
    # idempotency key (same task + same time). Completed/cancelled ones don't count,
    # so a cancelled reminder can be created again.
    mongo.db.reminders.create_index(
        [('user_id', 1), ('idempotency_key', 1)],
        unique=True,
        partialFilterExpression={'idempotency_key': {'$type': 'string'}, 'status': 'pending'},
    )

    # Pending actions: fast double-tap lookup, and MongoDB deletes them one day after they
    # expire (TTL index), so the collection cannot grow forever.
    mongo.db.pending_actions.create_index([('user_id', 1), ('idempotency_key', 1), ('state', 1)])
    mongo.db.pending_actions.create_index('expires_at', expireAfterSeconds=24 * 60 * 60)

    # Contacts and messages: always looked up by owner.
    mongo.db.contacts.create_index([('user_id', 1), ('name_key', 1)], unique=True)
    mongo.db.messages.create_index([('user_id', 1), ('received_at', -1)])

    # AI conversation history (Feature 17/20): per user, deleted automatically after 7 days.
    mongo.db.conversations.create_index([('user_id', 1), ('created_at', -1)])
    mongo.db.conversations.create_index('created_at', expireAfterSeconds=7 * 24 * 60 * 60)

    # Caregiver pairing (Feature 18): find a code fast; MongoDB deletes it after it expires.
    mongo.db.users.create_index('managed_by')
    mongo.db.pairing_codes.create_index('code_hash')
    mongo.db.pairing_codes.create_index('expires_at', expireAfterSeconds=0)

    # Digital Guide: one session per user, deleted by MongoDB once it expires (30 min idle).
    mongo.db.guide_sessions.create_index('user_id', unique=True)
    mongo.db.guide_sessions.create_index('expires_at', expireAfterSeconds=0)

    print("Database indexes created successfully")
