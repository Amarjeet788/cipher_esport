# config.py
from dotenv import load_dotenv
import os

load_dotenv()
class Config:
    """Base configuration."""
    SECRET_KEY = 'super_secret_key_change_this' # Used for sessions
    
    # Database Configuration
    DB_HOST = os.getenv('HOST')
    DB_NAME = os.getenv('DATABASE')
    DB_USER = os.getenv('USER')
    DB_PORT = os.getenv('PORT')
    DB_PASSWORD = os.getenv('PASSWORD')
    ssl_ca = os.getenv("ca_content")
    ssl_mode = os.getenv("VERIFY_CA")