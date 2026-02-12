# config.py

class Config:
    """Base configuration."""
    SECRET_KEY = 'super_secret_key_change_this' # Used for sessions
    
    # Database Configuration
    DB_HOST = 'localhost'
    DB_USER = 'cipher_admin'
    DB_PASSWORD = 'Amar@123' # <-- Put your actual password here
    DB_NAME = 'cipher_esport'