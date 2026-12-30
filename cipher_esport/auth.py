from cipher_esport import app, google, discord
from .helper_func import *

@app.route('/login', methods=['GET', 'POST'])
def login():
    error_message = None
    if request.method == 'POST':
        return redirect(url_for('login_google'))
    return render_template('login.html', error_message=error_message, mode='login')

@app.route('/login/google')
def login_google():
    if not google:
        return render_template('login.html', error_message='Google sign-in is not configured yet.', mode='login'), 500

    redirect_uri = url_for('google_callback', _external=True)
    return google.authorize_redirect(redirect_uri)

@app.route('/login/discord')
def login_discord():
    if not discord:
        return render_template('login.html', error_message='Discord sign-in is not configured yet.', mode='login'), 500

    redirect_uri = url_for('discord_callback', _external=True)
    return discord.authorize_redirect(redirect_uri)

@app.route('/auth/google/callback')
def google_callback():
    if not google:
        return render_template('login.html', error_message='Google sign-in is not configured yet.', mode='login'), 500

    token = google.authorize_access_token()
    userinfo = token.get('userinfo')
    if not userinfo:
        try:
            userinfo = google.parse_id_token(token)
        except Exception:
            userinfo = {}

    if not userinfo:
        return render_template('login.html', error_message='Unable to sign in with Google right now.', mode='login'), 400

    connection = get_db_connection()
    if not connection:
        return render_template('login.html', error_message='Database connection failed.', mode='login'), 500

    try:
        user_id, username, email = create_or_update_google_user(connection, userinfo)
        session.permanent = True
        session['user_id'] = user_id
        session['username'] = username or email
        refresh_admin_session_state(user_id)
        return redirect(url_for('home'))
    finally:
        connection.close()

@app.route('/auth/discord/callback')
def discord_callback():
    if not discord:
        return render_template('login.html', error_message='Discord sign-in is not configured yet.', mode='login'), 500

    token = discord.authorize_access_token()
    userinfo = token.get('userinfo')
    if not userinfo:
        try:
            userinfo = discord.get('users/@me', token=token).json()
        except Exception:
            userinfo = {}

    if not userinfo:
        return render_template('login.html', error_message='Unable to sign in with Discord right now.', mode='login'), 400

    normalized_userinfo = {
        'sub': str(userinfo.get('id') or userinfo.get('email') or 'discord-user'),
        'id': str(userinfo.get('id') or userinfo.get('email') or 'discord-user'),
        'name': userinfo.get('global_name') or userinfo.get('username') or 'Discord User',
        'given_name': userinfo.get('global_name') or userinfo.get('username') or 'Discord User',
        'preferred_username': userinfo.get('username') or 'discord-user',
        'email': userinfo.get('email') or f"{userinfo.get('id') or 'discord-user'}@discord.local",
    }

    connection = get_db_connection()
    if not connection:
        return render_template('login.html', error_message='Database connection failed.', mode='login'), 500

    try:
        user_id, username, email = create_or_update_google_user(connection, normalized_userinfo)
        session.permanent = True
        session['user_id'] = user_id
        session['username'] = username or email
        refresh_admin_session_state(user_id)
        return redirect(url_for('home'))
    finally:
        connection.close()

@app.route('/admin/login', methods=['GET'])
@login_required
def admin_login():
    """Checks whether the logged-in user has admin privileges and sets session accordingly."""
    user_id = session.get('user_id')
    connection = get_db_connection()
    if not connection:
        return render_template('admin.html', error_message='Database connection failed'), 500

    cursor = None
    try:
        cursor = get_buffered_cursor(connection, dictionary=True)
        cursor.execute("SELECT is_admin FROM users WHERE id = %s LIMIT 1", (user_id,))
        user_row = safe_fetchone(cursor)
        if user_row and user_row.get('is_admin'):
            session['is_admin'] = True
            next_url = request.args.get('next') or url_for('admin')
            return redirect(next_url)
        return render_template('admin.html', error_message='Unauthorized: you are not an admin.'), 403
    except Error as e:
        print(f"DB error during admin_login: {e}")
        return render_template('admin.html', error_message='Database error'), 500
    finally:
        if cursor:
            cursor.close()
        connection.close()

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('home'))
