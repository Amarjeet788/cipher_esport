import os
from flask import Flask, redirect, url_for, session, render_template_string
from authlib.integrations.flask_client import OAuth
from dotenv import load_dotenv
load_dotenv()

app = Flask(__name__)
app.secret_key = "super-secret-key-change-this"

# Configure local server name and bypass insecure transport for local HTTP testing
app.config['SERVER_NAME'] = 'localhost:5002'
os.environ['AUTHLIB_INSECURE_TRANSPORT'] = 'true'

# Initialize Authlib
oauth = OAuth(app)

# Register Discord OAuth provider
discord = oauth.register(
    name='discord',
    client_id=os.getenv('DISCORD_CLIENT_ID'),
    client_secret=os.getenv('DISCORD_CLIENT_SECRET'),
    access_token_url='https://discord.com/api/oauth2/token',
    access_token_params=None,
    authorize_url='https://discord.com/api/oauth2/authorize',
    authorize_params=None,
    api_base_url='https://discord.com/api/v10/',
    client_kwargs={'scope': 'identify email'}
)

# Embedded HTML template with an SVG Discord icon integrated into the login button
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Flask Discord Login</title>
    <style>
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background-color: #313338;
            color: #dbdee1;
            display: flex;
            justify-content: center;
            align-items: center;
            height: 100vh;
            margin: 0;
        }
        .card {
            background-color: #2b2d31;
            padding: 40px;
            border-radius: 8px;
            box-shadow: 0 4px 15px rgba(0, 0, 0, 0.4);
            text-align: center;
            width: 350px;
        }
        h2 {
            margin-bottom: 24px;
            color: #f2f3f5;
        }
        p {
            margin-bottom: 20px;
        }
        /* Custom Designed Discord Login Button with Icon Alignment */
        .discord-btn {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            background-color: #5865F2;
            color: white;
            padding: 12px 20px;
            font-size: 16px;
            font-weight: 600;
            text-decoration: none;
            border-radius: 4px;
            transition: background-color 0.2s ease;
            box-shadow: 0 2px 5px rgba(0,0,0,0.2);
            width: 100%;
            box-sizing: border-box;
        }
        .discord-btn:hover {
            background-color: #4752C4;
        }
        .discord-icon {
            width: 20px;
            height: 20px;
            fill: currentColor;
            margin-right: 10px;
        }
        .logout-btn {
            background-color: #ed4245;
        }
        .logout-btn:hover {
            background-color: #c03537;
        }
    </style>
</head>
<body>
    <div class="card">
        {% if user %}
            <h2>Welcome Back!</h2>
            <p>Logged in as: <strong>{{ user.get('username') }}</strong></p>
            <a href="/logout" class="discord-btn logout-btn">Logout</a>
        {% else %}
            <h2>Discord Authentication</h2>
            <p>Connect your account to continue.</p>
            <a href="/login" class="discord-btn">
                <svg class="discord-icon" viewBox="0 0 127.14 96.36">
                    <path d="M107.7,8.07A105.15,105.15,0,0,0,81.47,0a72.06,72.06,0,0,0-3.36,6.83A97.68,97.68,0,0,0,49,6.83,72.37,72.37,0,0,0,45.64,0,105.89,105.89,0,0,0,19.39,8.09C2.79,32.65-1.71,56.6.54,80.21h0A105.73,105.73,0,0,0,32.79,96.36,77.7,77.7,0,0,0,39.6,85.25a68.42,68.42,0,0,1-10.85-5.18c.91-.66,1.8-1.34,2.66-2a75.57,75.57,0,0,0,64.32,0c.87.71,1.76,1.39,2.66,2a68.68,68.68,0,0,1-10.87,5.19,77,77,0,0,0,6.81,11.1,105.25,105.25,0,0,0,32.25-16.15c2.62-27.28-4.48-51.2-19.53-72.15ZM42.45,65.69C36.18,65.69,31,60,31,53s5.18-12.72,11.45-12.72S53.9,46,53.88,53,48.71,65.69,42.45,65.69Zm42.24,0C78.41,65.69,73.25,60,73.25,53s5.18-12.72,11.44-12.72S96.15,46,96.13,53,91,65.69,84.69,65.69Z"/>
                </svg>
                Login with Discord
            </a>
        {% endif %}
    </div>
</body>
</html>
"""

@app.route('/')
def index():
    user = session.get('user')
    return render_template_string(HTML_TEMPLATE, user=user)

@app.route('/login')
def login():
    redirect_uri = url_for('discord_auth', _external=True)
    return discord.authorize_redirect(redirect_uri)

@app.route('/discord/auth')
def discord_auth():
    token = discord.authorize_access_token()
    resp = discord.get('users/@me', token=token)
    session['user'] = resp.json()
    return redirect(url_for('index'))

@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True, port=5002)