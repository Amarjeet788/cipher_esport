# config.py
from dotenv import load_dotenv
import os

load_dotenv()
class Config:
    """Base configuration."""
    SECRET_KEY = os.getenv('SECRET_KEY') or os.urandom(32)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    SESSION_COOKIE_SECURE = os.getenv('SESSION_COOKIE_SECURE', '0').lower() in ('1', 'true', 'yes')
    MAX_CONTENT_LENGTH = 8 * 1024 * 1024
    RESULT_UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'instance', 'uploads', 'results')
    
    # Database Configuration
    DB_HOST = os.getenv('HOST')
    DB_NAME = os.getenv('DATABASE')
    DB_USER = os.getenv('USER')
    DB_PORT = os.getenv('PORT')
    DB_PASSWORD = os.getenv('PASSWORD')
    SSL_CA = os.getenv("ca_content")
    ssl_mode = os.getenv("VERIFY_CA")