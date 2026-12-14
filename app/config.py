import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()

class Config:
    """Base configuration"""
    SECRET_KEY = os.environ.get('SECRET_KEY')
    MONGO_URI = os.environ.get('MONGO_URI')
    FLASK_ENV = os.environ.get('FLASK_ENV', 'development')

    # Security settings
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    PERMANENT_SESSION_LIFETIME = timedelta(hours=2)
    RATELIMIT_HEADERS_ENABLED = True
    # Demo sign-in (POST /api/auth/demo-login). OFF unless DEMO_LOGIN_ENABLED=true in .env.
    DEMO_LOGIN_ENABLED = os.environ.get('DEMO_LOGIN_ENABLED', '').strip().lower() == 'true'
    DEMO_USER_EMAIL = os.environ.get('DEMO_USER_EMAIL', 'demo@shobdo.local').strip().lower()
    # Set TRUST_PROXY=true only when the app runs behind ONE reverse proxy (Render, Railway...).
    TRUST_PROXY = os.environ.get('TRUST_PROXY', '').strip().lower() == 'true'
    MAX_CONTENT_LENGTH = 16 * 1024   # reject oversized request bodies (413) before they are read

    # Paired elder phones stay signed in with Flask-Login's "remember me" cookie (Feature 18).
    # A caregiver can end it at any time ("Sign out this phone"), which bumps session_version.
    REMEMBER_COOKIE_DURATION = timedelta(days=180)
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SAMESITE = 'Lax'

    # General AI conversation (Feature 17). The key is read ONLY here, on the server.
    # Leave GEMINI_API_KEY empty and Shobdo keeps working with the old keyword commands.
    GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY', '').strip()
    AI_MODEL = os.environ.get('AI_MODEL', 'gemini-3.8-flash').strip()
    # true = questions about news/weather/prices use Google Search grounding (paid tier only).
    AI_WEB_SEARCH = os.environ.get('AI_WEB_SEARCH', '').strip().lower() == 'true'

    @classmethod
    def validate(cls):
        """Check required settings exist"""
        required = ['SECRET_KEY', 'MONGO_URI']
        missing = [var for var in required if not getattr(cls, var)]
        if missing:
            raise ValueError(f"Missing required environment variables: {', '.join(missing)}")

class DevelopmentConfig(Config):
    DEBUG = True

class ProductionConfig(Config):
    DEBUG = False
    SESSION_COOKIE_SECURE = True
    REMEMBER_COOKIE_SECURE = True

config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}
