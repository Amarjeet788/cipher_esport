from cipher_esport import app
from .helper_func import *

@app.route('/')
def home():
    """Renders the main Home experience for the app."""

    user_id = session.get('user_id')
    connection = get_db_connection()
    matches = []
    tournaments = []
    user = None
    stats = {
        "teams": 0,
        "tournaments": 0,
        "matches": 0,
    }

    if connection:
        cursor = None
        try:
            sync_match_statuses(connection)
            cursor = get_buffered_cursor(connection, dictionary=True)
            if user_id:
                cursor.execute(
                    "SELECT id, username, freefire_ign, pubg_ign FROM users WHERE id = %s",
                    (user_id,),
                )
                user = safe_fetchone(cursor)

                cursor.execute(
                    "SELECT COUNT(*) AS total FROM teams WHERE captain_id = %s",
                    (user_id,),
                )
                team_row = safe_fetchone(cursor)
                if team_row:
                    stats["teams"] = int(team_row.get("total") or 0)

            cursor.execute(
                "SELECT COUNT(*) AS total FROM tournaments WHERE status != 'Finished'"
            )
            tournament_row = safe_fetchone(cursor)
            if tournament_row:
                stats["tournaments"] = int(tournament_row.get("total") or 0)

            cursor.execute(
                "SELECT COUNT(*) AS total FROM matches WHERE start_date > %s - INTERVAL 30 MINUTE",
                (current_ist(),)
            )
            match_row = safe_fetchone(cursor)
            if match_row:
                stats["matches"] = int(match_row.get("total") or 0)

            cursor.execute(
                "SELECT id, title, game, mode, start_date, status FROM matches ORDER BY start_date ASC"
            )
            matches = safe_fetchall(cursor)
            refresh_match_statuses(connection, matches)
            matches = prioritize_home_events(matches)

            cursor.execute(
                "SELECT id, title, game, mode, start_date, status FROM tournaments ORDER BY start_date ASC"
            )
            tournaments = safe_fetchall(cursor)
            tournaments = prioritize_home_events(tournaments)
        finally:
            if cursor:
                cursor.close()
            connection.close()

    return render_template(
        'home.html',
        matches=matches,
        tournaments=tournaments,
        user=user or {'username': session.get('username', 'Guest')},
        stats=stats,
        guest=not user_id,
    )

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/privacy-policy')
def privacy_policy():
    return render_template('privacy_policy.html')

@app.route('/terms-of-service')
def terms_of_service():
    return render_template('terms_of_service.html')

@app.route('/guides')
def guides():
    return render_template('guides.html')

@app.route('/guides/general-queries')
def guide_general_queries():
    return render_template('guide_general_queries.html', slug='general-queries')

@app.route('/guides/how-to-play')
def guide_how_to_play():
    return render_template('guide_how_to_play.html', slug='how-to-play')

@app.route('/guides/team-formation-free-fire')
def guide_team_formation_free_fire():
    return render_template('guide_team_formation_free_fire.html', slug='team-formation-free-fire')

@app.route('/guides/team-formation-pubg')
def guide_team_formation_pubg():
    return render_template('guide_team_formation_pubg.html', slug='team-formation-pubg')

@app.route('/robots.txt')
def robots_txt():
    return send_from_directory(os.path.dirname(__file__), 'robots.txt', mimetype='text/plain')

@app.route('/sitemap.xml')
def sitemap_xml():
    return send_from_directory(os.path.dirname(__file__), 'sitemap.xml', mimetype='application/xml')

@app.route('/ads.txt')
def ads_txt():
    return send_from_directory(os.path.dirname(__file__), 'ads.txt', mimetype='text/plain')
