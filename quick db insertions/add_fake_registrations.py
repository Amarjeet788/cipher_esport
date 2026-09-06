import random
import string
import mysql.connector

import os
from flask import Flask, url_for, session, redirect, render_template_string
from authlib.integrations.flask_client import OAuth

app = Flask(__name__)

# Flask session secret key (use a secure random key in production)
app.secret_key = "your_flask_secret_key_here"

# Configure Google OAuth credentials
GOOGLE_CLIENT_ID = "153711572750-edhqm5ni2una3r7btc6m8b0qbg9u4f8q.apps.googleusercontent.com"
GOOGLE_CLIENT_SECRET = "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"

oauth = OAuth(app)
google = oauth.register(
    name='google',
    client_id=GOOGLE_CLIENT_ID,
    client_secret=GOOGLE_CLIENT_SECRET,
    server_metadata_url='https://accounts.google.com/.well-known/openid-configuration',
    client_kwargs={
        'scope': 'openid email profile'
    }
)

@app.route('/')
def homepage():
    user = session.get('user')
    if user:
        # Display user information when logged in
        return f'''
            <h1>Welcome, {user.get("name")}!</h1>
            <p>Email: {user.get("email")}</p>
            <p><img src="{user.get("picture")}" alt="Profile Picture" width="80" style="border-radius: 50%;"></p>
            <a href="/logout">Log out</a>
        '''
    return '<h1>Welcome!</h1><a href="/login">Log in with Google</a>'

@app.route('/login')
def login():
    # Redirect user to Google authorization page
    redirect_uri = url_for('auth', _external=True)
    return google.authorize_redirect(redirect_uri)

@app.route('/authorize')
def auth():
    # Receive access token and user info from Google
    token = google.authorize_access_token()
    session['user'] = token.get('userinfo')
    return redirect('/')

@app.route('/logout')
def logout():
    # Clear user session
    session.pop('user', None)
    return redirect('/')

if __name__ == '__main__':
    app.run(debug=True, port=5002)
    exit()

# Database Configuration
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "Am12!ar34",
    "database": "cipher_esport"
}

def get_connection():
    return mysql.connector.connect(**DB_CONFIG)

def generate_random_string(length=5):
    """Generates a random string for unique usernames and IGNs."""
    return ''.join(random.choices(string.ascii_lowercase + string.digits, k=length))

def list_and_select_match(cursor):
    """Fetches and displays available matches, allowing the user to select one."""
    cursor.execute("SELECT id, title, game, mode, status, max_participants FROM matches")
    matches = cursor.fetchall()

    if not matches:
        print("❌ No matches found in the database.")
        return None

    print("\n--- Available Matches ---")
    print(f"{'ID':<5} | {'Title':<20} | {'Game':<10} | {'Mode':<6} | {'Status':<10}")
    print("-" * 65)
    for m in matches:
        print(f"{m[0]:<5} | {m[1]:<20} | {m[2]:<10} | {m[3]:<6} | {m[4]:<10}")

    try:
        match_id = int(input("\nEnter the Match ID you want to add participants to: "))
        cursor.execute("SELECT id, mode FROM matches WHERE id = %s", (match_id,))
        match = cursor.fetchone()
        if not match:
            print("❌ Invalid Match ID selected.")
            return None
        return match
    except ValueError:
        print("❌ Please enter a valid numeric ID.")
        return None

def add_fake_participants(cursor, db, match):
    """Creates 10 fake users and registers them into the chosen match based on mode."""
    match_id, mode = match
    print(f"\n⚙️ Generating 10 fake participants for Match ID {match_id} (Mode: {mode})...")

    user_ids = []
    
    # Step 1: Insert 10 fake users into the 'users' table to satisfy foreign key constraints
    for _ in range(10):
        rand_str = generate_random_string(6)
        username = f"bot_{rand_str}"
        email = f"bot_{rand_str}@esport.test"
        password_hash = "dummy_hash_value"
        ign = f"IGN_{rand_str}"

        cursor.execute("""
            INSERT INTO users (username, email, password_hash, freefire_ign) 
            VALUES (%s, %s, %s, %s)
        """, (username, email, password_hash, ign))
        
        user_ids.append(cursor.lastrowid)

    db.commit()

    # Step 2: Register participants into 'match_registrations' matching the match mode
    if mode == 'solo':
        # 10 individual participants
        for i, user_id in enumerate(user_ids, start=1):
            cursor.execute("""
                INSERT INTO match_registrations (match_id, mode, player_ign, player_slot, user_id)
                VALUES (%s, 'solo', %s, %s, %s)
            """, (match_id, f"SoloBot_{user_id}", i, user_id))

    elif mode == 'duo':
        # 5 duo teams, 2 players each
        team_batches = [(user_ids[i:i+2], f"DuoTeam_{generate_random_string(4)}") for i in range(0, 10, 2)]
        for team_users, team_name in team_batches:
            for slot, user_id in enumerate(team_users, start=1):
                cursor.execute("""
                    INSERT INTO match_registrations (match_id, mode, team_name, player_ign, player_slot, user_id)
                    VALUES (%s, 'duo', %s, %s, %s, %s)
                """, (match_id, team_name, f"BotPlayer_{user_id}", slot, user_id))

    elif mode == 'squad':
        # Squad configuration spanning 10 rows (Squad Alpha: 4, Squad Beta: 4, Squad Gamma: 2)
        squad_configs = [
            (user_ids[0:4], "Squad_Alpha"),
            (user_ids[4:8], "Squad_Beta"),
            (user_ids[8:10], "Squad_Gamma")
        ]
        for team_users, team_name in squad_configs:
            for slot, user_id in enumerate(team_users, start=1):
                cursor.execute("""
                    INSERT INTO match_registrations (match_id, mode, team_name, player_ign, player_slot, user_id)
                    VALUES (%s, 'squad', %s, %s, %s, %s)
                """, (match_id, team_name, f"SquadBot_{user_id}", slot, user_id))

    db.commit()
    print("✅ Successfully added 10 fake participants to the match!")

if __name__ == "__main__":
    db = None
    try:
        db = get_connection()
        cursor = db.cursor()

        selected_match = list_and_select_match(cursor)
        if selected_match:
            add_fake_participants(cursor, db, selected_match)

    except mysql.connector.Error as err:
        print(f"❌ Database Error: {err}")
    finally:
        if db and db.is_connected():
            cursor.close()
            db.close()