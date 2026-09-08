import os
import datetime
import secrets
import base64
import hashlib
import json
from functools import wraps
from flask import Flask, render_template, request, jsonify, redirect, url_for, session, abort, send_from_directory
import mysql.connector
from mysql.connector import Error
from werkzeug.security import generate_password_hash
from werkzeug.middleware.proxy_fix import ProxyFix
from cryptography.fernet import Fernet, InvalidToken
from dotenv import load_dotenv
from authlib.integrations.flask_client import OAuth
from cipher_esport.config import Config



app = Flask(
    __name__,
    template_folder=os.path.join(os.path.dirname(os.path.dirname(__file__)), 'templates'),
    static_folder=os.path.join(os.path.dirname(os.path.dirname(__file__)), 'static'),
)
app.config.from_object(Config)
app.secret_key = app.config['SECRET_KEY']
load_dotenv()
os.makedirs(app.config['RESULT_UPLOAD_FOLDER'], exist_ok=True)
BRACKET_TEMPLATES_PATH = os.path.join(os.path.dirname(__file__), 'bracket_templates.json')


oauth = OAuth(app)
os.environ['AUTHLIB_INSECURE_TRANSPORT'] = 'true'

google_client_id = os.getenv('GOOGLE_CLIENT_ID')
google_client_secret = os.getenv('GOOGLE_CLIENT_SECRET')
google = None
discord_client_id = os.getenv('DISCORD_CLIENT_ID')
discord_client_secret = os.getenv('DISCORD_CLIENT_SECRET')
discord = None

app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)
if google_client_id and google_client_secret:
    google = oauth.register(
        name='google',
        client_id=google_client_id,
        client_secret=google_client_secret,
        server_metadata_url='https://accounts.google.com/.well-known/openid-configuration',
        client_kwargs={'scope': 'openid email profile'},
    )


if discord_client_id and discord_client_secret:
    discord = oauth.register(
        name='discord',
        client_id=discord_client_id,
        client_secret=discord_client_secret,
        access_token_url='https://discord.com/api/oauth2/token',
        access_token_params={'grant_type': 'authorization_code'},
        authorize_url='https://discord.com/api/oauth2/authorize',
        authorize_params={'prompt': 'consent'},
        api_base_url='https://discord.com/api/v10/',
        client_kwargs={'scope': 'identify email'},
    )

ALLOWED_RESULT_EXTENSIONS = {'jpg', 'jpeg', 'png', 'webp'}
MAX_UPLOAD_BYTES = 8 * 1024 * 1024
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))

from cipher_esport.helper_func import * 

from .auth import *
from .admin import *
from .events import *
from .public import *
from .user import *

