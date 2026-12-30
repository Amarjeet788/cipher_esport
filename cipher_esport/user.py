from cipher_esport import app
from .helper_func import *

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    user_id = session['user_id']
    connection = get_db_connection()
    user = None
    error_message = None
    teams = []
    tournament_registrations = []
    match_registrations = []

    if connection:
        cursor = None
        try:
            ensure_registration_user_column(connection, 'tournament_registrations')
            ensure_registration_user_column(connection, 'match_registrations')
            ensure_user_ign_columns(connection)

            cursor = get_buffered_cursor(connection, dictionary=True)

            if request.method == 'POST':
                freefire_ign = request.form.get('freefire_ign', '').strip()
                pubg_ign = request.form.get('pubg_ign', '').strip()
                if freefire_ign:
                    cursor.execute("UPDATE users SET freefire_ign = %s WHERE id = %s", (freefire_ign, user_id))
                if pubg_ign:
                    cursor.execute("UPDATE users SET pubg_ign = %s WHERE id = %s", (pubg_ign, user_id))
                if hasattr(connection, 'commit'):
                    connection.commit()
                return redirect(url_for('profile'))

            ensure_user_coins_column(connection)
            cursor.execute("SELECT id, username, email, created_at, freefire_ign, pubg_ign, COALESCE(coins, 0) AS coins FROM users WHERE id = %s", (user_id,))
            user = safe_fetchone(cursor)

            cursor.execute(
                "SELECT id, team_name, game_preference FROM teams WHERE captain_id = %s "
                f"ORDER BY created_at DESC LIMIT {MAX_LIST_ITEMS}",
                (user_id,),
            )
            teams = cursor.fetchall()

            cursor.execute(f"""
                SELECT t.title, t.status, tm.team_name
                FROM tournament_registrations tr
                JOIN tournaments t ON tr.tournament_id = t.id
                LEFT JOIN teams tm ON tr.team_id = tm.id
                WHERE tr.user_id = %s
                ORDER BY t.start_date DESC
                LIMIT {MAX_LIST_ITEMS}
            """, (user_id,))
            tournament_registrations = safe_fetchall(cursor)

            cursor.execute(f"""
                SELECT m.title, m.status, mr.player_ign
                FROM match_registrations mr
                JOIN matches m ON mr.match_id = m.id
                WHERE mr.user_id = %s
                ORDER BY m.start_date DESC
                LIMIT {MAX_LIST_ITEMS}
            """, (user_id,))
            match_registrations = safe_fetchall(cursor)
        except Error as e:
            if request.method == 'POST':
                # Show the profile page with an inline error instead of returning a plain string
                error_message = "That in-game name is already in use for this game."
            else:
                print(f"Error loading profile: {e}")
                return "Failed to load profile.", 500
        finally:
            if cursor:
                cursor.close()
            connection.close()

    if not user:
        return "User not found", 404

    return render_template(
        'profile.html',
        user=user,
        teams=teams,
        tournament_registrations=tournament_registrations,
        match_registrations=match_registrations,
        error_message=error_message
    )

@app.route('/support')
def support():
    """Displays the support page and any admin replies for the current user."""
    tickets = []
    is_authenticated = 'user_id' in session

    if is_authenticated:
        user_id = session['user_id']
        connection = get_db_connection()

        if connection:
            cursor = None
            try:
                cursor = get_buffered_cursor(connection, dictionary=True)
                cursor.execute(f"""
                    SELECT st.id, st.subject, st.description, st.status, st.reported_at
                    FROM support_tickets st
                    WHERE st.user_id = %s
                    ORDER BY st.reported_at DESC
                    LIMIT {MAX_LIST_ITEMS}
                """, (user_id,))
                tickets = cursor.fetchall()

                for ticket in tickets:
                    cursor.execute(f"""
                        SELECT r.id, r.message, r.created_at, u.username
                        FROM support_ticket_replies r
                        JOIN users u ON r.user_id = u.id
                        WHERE r.ticket_id = %s
                        ORDER BY r.created_at ASC
                        LIMIT {MAX_DETAIL_ITEMS}
                    """, (ticket['id'],))
                    ticket['replies'] = cursor.fetchall()
            finally:
                if cursor:
                    cursor.close()
                connection.close()

    return render_template('support.html', is_authenticated=is_authenticated, tickets=tickets)

@app.route('/submit-ticket', methods=['POST'])
@login_required
def submit_ticket():
    user_id = session['user_id']
    subject = request.form.get('subject', '').strip()
    description = request.form.get('description', '').strip()

    if not subject or not description:
        return render_template('support.html', is_authenticated=True, tickets=[], error_message="Subject and Description are required.")

    connection = get_db_connection()
    if not connection:
        return render_template('support.html', is_authenticated=True, tickets=[], error_message="Database connection failed.")
    
    cursor = None
    try:
        cursor = get_buffered_cursor(connection)
        sql = "INSERT INTO support_tickets (user_id, subject, description) VALUES (%s, %s, %s)"
        cursor.execute(sql, (user_id, subject, description))
        connection.commit()
        return redirect(url_for('support'))
    except Exception as e:
        print(f"Error submitting ticket: {e}")
        return render_template('support.html', is_authenticated=True, tickets=[], error_message="Failed to submit ticket due to a database error.")
    finally:
        if cursor:
            cursor.close()
        connection.close()

@app.route('/notifications')
@login_required
def notifications():
    connection = get_db_connection()
    if not connection:
        return render_template('notifications.html', notifications=[], error_message='Database connection failure.'), 500
    cursor = None
    try:
        ensure_team_tables(connection)
        cursor = get_buffered_cursor(connection, dictionary=True)
        cursor.execute(
            "SELECT id, notification_type, message, team_id, related_user_id, is_read, created_at "
            "FROM notifications WHERE user_id = %s ORDER BY created_at DESC "
            f"LIMIT {MAX_LIST_ITEMS}",
            (session['user_id'],),
        )
        items = safe_fetchall(cursor)
        return render_template('notifications.html', notifications=items)
    finally:
        if cursor:
            cursor.close()
        connection.close()
