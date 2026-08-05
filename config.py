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