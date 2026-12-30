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