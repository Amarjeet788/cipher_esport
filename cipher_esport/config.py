# config.py
from dotenv import load_dotenv
import os
from datetime import timedelta
import secrets
import base64

load_dotenv()

# Persist a generated SECRET_KEY to .env if none is provided in the environment.
# This ensures server restarts won't invalidate existing signed session cookies.
_env_path = os.path.join(os.path.dirname(__file__), '.env')
_secret = os.getenv('SECRET_KEY')
if not _secret:
    try:
        _secret = base64.urlsafe_b64encode(secrets.token_bytes(32)).decode()
        with open(_env_path, 'a') as _f:
            _f.write(f'\nSECRET_KEY={_secret}\n')
    except Exception:
        # If writing fails, fall back to an in-memory generated key.
        _secret = base64.urlsafe_b64encode(secrets.token_bytes(32)).decode()


class Config:
    """Base configuration."""
    SECRET_KEY = _secret
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    SESSION_COOKIE_SECURE = os.getenv('SESSION_COOKIE_SECURE', '0').lower() in ('1', 'true', 'yes')
    # Make sessions last 7 days when `session.permanent = True` is set.
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)
    MAX_CONTENT_LENGTH = 8 * 1024 * 1024
    RESULT_UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'instance', 'uploads', 'results')
    
    # Database Configuration
    DB_HOST = os.getenv('HOST')
    DB_NAME = os.getenv('DATABASE')
    DB_USER = "root"
    DB_PASSWORD = os.getenv('PASSWORD')


if __name__ == '__main__':
    config = Config()
    print("Database Configuration:")
    print(f"DB_HOST: {config.DB_HOST}")
    print(f"DB_NAME: {config.DB_NAME}")
    print(f"DB_USER: {config.DB_USER}")
    print(f"DB_PASSWORD: {config.DB_PASSWORD}")
    print(os.urandom(32))