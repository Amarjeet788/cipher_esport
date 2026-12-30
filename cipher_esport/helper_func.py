from .common_imports import *
from cipher_esport import app, ALLOWED_RESULT_EXTENSIONS, MAX_UPLOAD_BYTES, BRACKET_TEMPLATES_PATH, IST

MAX_LIST_ITEMS = 100
MAX_DETAIL_ITEMS = 500

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def get_db_connection():
    
    """Establishes a connection to the MySQL database."""

    try:
        connection = mysql.connector.connect(host=app.config['DB_HOST'],
                                            user=app.config['DB_USER'],
                                            password=app.config['DB_PASSWORD'],
                                            database=app.config['DB_NAME'])
        cursor = connection.cursor(buffered=True)
        cursor.execute("SET time_zone = '+05:30'")
        cursor.close()
        return connection
    except Error as e:
        print(f"Error connecting to MySQL: {e}")
        return None

def create_or_update_google_user(connection, userinfo):
    subject_id = (userinfo or {}).get('sub') or (userinfo or {}).get('id') or (userinfo or {}).get('email') or 'google-user'
    username = (userinfo or {}).get('name') or (userinfo or {}).get('given_name') or (userinfo or {}).get('preferred_username') or 'Google User'
    email = (userinfo or {}).get('email') or f'None'
    password_hash = generate_password_hash(str(subject_id))

    cursor = None
    try:
        cursor = get_buffered_cursor(connection, dictionary=True)
        cursor.execute("SELECT id, username, email, is_admin FROM users WHERE email = %s LIMIT 1", (email,))
        existing_user = safe_fetchone(cursor)

        if existing_user:
            cursor.execute(
                "UPDATE users SET username = %s, password_hash = %s WHERE id = %s",
                (username, password_hash, existing_user['id']),
            )
            user_id = existing_user['id']
        else:
            cursor.execute(
                "INSERT INTO users (username, email, password_hash) VALUES (%s, %s, %s)",
                (username, email, password_hash),
            )
            user_id = cursor.lastrowid

        if hasattr(connection, 'commit'):
            connection.commit()
        return user_id, username, email
    finally:
        if cursor:
            cursor.close()

def can_view_room_credentials(event, user_id):
    """Room credentials belong to admins and registered event participants."""
    if session.get('is_admin'):
        return True
    if not user_id or not event or event_phase(event) != 'ongoing':
        return False
    return bool(event.get('_registered_for_user'))

def public_event(event):
    """Remove private room fields before an event is rendered publicly."""
    if not event:
        return event
    event.pop('_registered_for_user', None)
    event['room_id'] = None
    event['room_pass'] = None
    return event

def save_result_upload(upload):
    """Validate and store a result screenshot outside the public static tree."""
    if not upload or not upload.filename:
        return None
    extension = upload.filename.rsplit('.', 1)[-1].lower() if '.' in upload.filename else ''
    if extension not in ALLOWED_RESULT_EXTENSIONS:
        raise ValueError('Only JPG, PNG, and WebP screenshots are allowed.')
    if request.content_length and request.content_length > MAX_UPLOAD_BYTES:
        raise ValueError('The screenshot is too large.')
    filename = f'{secrets.token_hex(16)}.{extension}'
    upload.save(os.path.join(app.config['RESULT_UPLOAD_FOLDER'], filename))
    return url_for('result_upload', filename=filename)

def parse_bulk_result_rows(raw_value):
    """Parse pipe-delimited bulk results such as rank|participant|score."""
    rows = []
    if not raw_value:
        return rows
    for line_number, line in enumerate(raw_value.splitlines(), start=1):
        cleaned = line.strip()
        if not cleaned:
            continue
        parts = [part.strip() for part in cleaned.split('|')]
        if len(parts) < 2:
            raise ValueError(f'Bulk result line {line_number} must include a placement and participant.')
        try:
            rank_position = int(parts[0])
        except ValueError as exc:
            raise ValueError(f'Bulk result line {line_number} has an invalid placement.') from exc
        participant = parts[1]
        if not participant:
            raise ValueError(f'Bulk result line {line_number} must include a participant.')

        # Support extended bulk format:
        # rank|participant|score|kills|placement_points|kill_points|total_points|prize|coin_reward
        score = parts[2] if len(parts) > 2 and parts[2] else None
        kills = parts[3] if len(parts) > 3 and parts[3] else None
        placement_points = parts[4] if len(parts) > 4 and parts[4] else None
        kill_points = parts[5] if len(parts) > 5 and parts[5] else None
        total_points = parts[6] if len(parts) > 6 and parts[6] else None
        prize = parts[7] if len(parts) > 7 and parts[7] else None
        coin_reward = parts[8] if len(parts) > 8 and parts[8] else None

        rows.append({
            'rank_position': rank_position,
            'participant': participant,
            'score': score,
            'kills': kills,
            'placement_points': placement_points,
            'kill_points': kill_points,
            'total_points': total_points,
            'prize': prize,
            'coin_reward': coin_reward,
        })
    if not rows:
        raise ValueError('Bulk results input is empty.')
    return rows

def validate_match_payload(form_data):
    """Validate create/edit match form values and return normalized values."""
    title = (form_data.get('title') or '').strip()
    game = (form_data.get('game') or '').strip()
    mode = (form_data.get('mode') or '').strip()
    max_participants_raw = (form_data.get('max_participants') or '').strip()
    start_date = (form_data.get('start_date') or '').strip()
    status = (form_data.get('status') or 'Upcoming').strip()

    if not title or not game or not mode or not start_date:
        raise ValueError('Title, game, mode, and start date are required.')
    if game not in {'PUBG', 'FreeFire'}:
        raise ValueError('Game must be PUBG or FreeFire.')
    if mode not in {'solo', 'duo', 'squad'}:
        raise ValueError('Mode must be solo, duo, or squad.')
    if status not in {'Upcoming', 'Ongoing', 'Finished'}:
        raise ValueError('Status is invalid.')
    try:
        max_participants = int(max_participants_raw)
    except (TypeError, ValueError):
        raise ValueError('Max participants must be a whole number.')
    if game == 'FreeFire':
        freefire_participants = {'solo': 48, 'duo': 24, 'squad': 12}
        max_participants = freefire_participants[mode]
    elif max_participants < 2:
        raise ValueError('Max participants must be at least 2.')
    try:
        datetime.datetime.fromisoformat(start_date.replace('Z', '+00:00'))
    except ValueError as exc:
        raise ValueError('Start date must be a valid date and time.') from exc

    return {
        'title': title,
        'game': game,
        'mode': mode,
        'max_participants': max_participants,
        'start_date': start_date,
        'status': status,
        'room_id': (form_data.get('room_id') or '').strip() or None,
        'room_pass': (form_data.get('room_pass') or '').strip() or None,
    }

def validate_room_credentials_payload(form_data):
    """Validate optional room credentials for ongoing match updates."""
    room_id = (form_data.get('room_id') or '').strip() or None
    room_pass = (form_data.get('room_pass') or '').strip() or None
    if room_id is not None and len(room_id) > 100:
        raise ValueError('Room ID is too long.')
    if room_pass is not None and len(room_pass) > 100:
        raise ValueError('Room password is too long.')
    return {
        'room_id': room_id,
        'room_pass': room_pass,
    }

def get_buffered_cursor(connection, dictionary=False):
    """Return a buffered cursor for safe repeated queries on the same connection."""
    if not connection or not hasattr(connection, 'cursor'):
        return None
    try:
        return connection.cursor(dictionary=dictionary, buffered=True)
    except TypeError:
        try:
            return connection.cursor(dictionary=dictionary)
        except TypeError:
            return connection.cursor()

def safe_fetchone(cursor, default=None):
    """Return the next row from a cursor, or a default if the cursor lacks fetchone."""
    fetchone = getattr(cursor, 'fetchone', None)
    if callable(fetchone):
        return fetchone()
    return default

def safe_fetchall(cursor, default=None):
    """Return all rows from a cursor, or a default if the cursor lacks fetchall."""
    fetchall = getattr(cursor, 'fetchall', None)
    if callable(fetchall):
        return fetchall()
    return default if default is not None else []

def format_datetime_for_input(value):
    """Normalize a DB datetime/date/string for datetime-local form inputs."""
    if not value:
        return ''
    if isinstance(value, datetime.datetime):
        return value.strftime('%Y-%m-%dT%H:%M')
    if isinstance(value, datetime.date):
        return value.strftime('%Y-%m-%dT00:00')
    normalized = str(value).strip()
    if 'T' in normalized:
        date_part, time_part = normalized.split('T', 1)
        return f"{date_part}T{time_part[:5]}"
    if ' ' in normalized:
        date_part, time_part = normalized.split(' ', 1)
        return f"{date_part}T{time_part[:5]}"
    return normalized

def calculate_tournament_max_teams(mode, qualifier_match_count=1):
    """Return the tournament capacity based on the first qualifier round size."""
    per_match_slots = {
        'solo': 48,
        'duo': 24,
        'squad': 12,
    }.get(mode, 0)
    if per_match_slots <= 0:
        return 0
    try:
        qualifier_match_count = max(1, int(qualifier_match_count or 1))
    except (TypeError, ValueError):
        qualifier_match_count = 1
    return per_match_slots * qualifier_match_count

def default_bracket_plan():
    """Return the default bracket structure shown to admins."""
    return [
        {'type': 'qualifier', 'title': 'Qualifier 1', 'status': 'upcoming'},
        {'type': 'qualifier', 'title': 'Qualifier 2', 'status': 'upcoming'},
        {'type': 'semifinal', 'title': 'Semi Final', 'status': 'upcoming'},
        {'type': 'final', 'title': 'Final', 'status': 'upcoming'},
    ]

def parse_bracket_config(value):
    """Parse bracket data from the DB or from a form payload."""
    if isinstance(value, (list, tuple)):
        return [dict(item) for item in value]
    if not value:
        return default_bracket_plan()
    try:
        parsed = json.loads(value)
    except (TypeError, ValueError):
        return default_bracket_plan()
    if isinstance(parsed, list):
        return parsed
    return default_bracket_plan()

def first_bracket_match_count(bracket_plan):
    """Return the match count for the first scheduled bracket stage."""
    plan = parse_bracket_config(bracket_plan)
    if not plan:
        return 1
    matches = plan[0].get('matches', 1)
    if isinstance(matches, list):
        return max(1, len(matches))
    try:
        return max(1, int(matches or 1))
    except (TypeError, ValueError):
        return 1

def serialize_bracket_config(plan):
    """Serialize bracket data for database storage."""
    if not plan:
        return json.dumps(default_bracket_plan())
    return json.dumps(plan)

def bracket_plan_from_template(template_key):
    """Create a scheduled plan from a fixed JSON bracket template."""
    template = load_bracket_templates().get(template_key)
    if not isinstance(template, dict):
        return []
    plan = []
    for round_item in template.get('rounds', []):
        if not isinstance(round_item, dict):
            continue
        try:
            match_count = max(1, int(round_item.get('match_count', 1)))
        except (TypeError, ValueError):
            match_count = 1
        plan.append({
            'type': round_item.get('type', 'round'),
            'title': round_item.get('title', 'Round'),
            'matches': [{'start_date': ''} for _ in range(match_count)],
            'rewards': round_item.get('rewards', {}),
            'status': 'upcoming',
        })
    return plan

def build_bracket_plan(form_data):
    """Build a bracket plan from the admin form inputs."""
    template_plan = bracket_plan_from_template(form_data.get('bracket_template'))
    if template_plan:
        raw_schedule = form_data.get('rounds_config') or ''
        try:
            submitted_rounds = json.loads(raw_schedule)
        except (TypeError, ValueError):
            submitted_rounds = []
        if isinstance(submitted_rounds, list):
            for round_index, round_item in enumerate(template_plan):
                submitted_item = submitted_rounds[round_index] if round_index < len(submitted_rounds) else {}
                submitted_matches = submitted_item.get('matches', []) if isinstance(submitted_item, dict) else []
                if not isinstance(submitted_matches, list):
                    submitted_matches = []
                for match_index, match_item in enumerate(round_item['matches']):
                    if match_index < len(submitted_matches) and isinstance(submitted_matches[match_index], dict):
                        match_item['start_date'] = submitted_matches[match_index].get('start_date', '')
        return template_plan
    raw_schedule = form_data.get('rounds_config') or form_data.get('round_schedule') or ''
    if raw_schedule:
        try:
            parsed_schedule = json.loads(raw_schedule)
        except (TypeError, ValueError):
            parsed_schedule = []
        if isinstance(parsed_schedule, list) and parsed_schedule:
            normalized_rounds = []
            for index, item in enumerate(parsed_schedule, start=1):
                if not isinstance(item, dict):
                    continue
                title = (item.get('name') or item.get('title') or f'Round {index}').strip()
                match_entries = item.get('matches') or item.get('match_count') or []
                if isinstance(match_entries, list):
                    normalized_matches = []
                    for match_index, match_item in enumerate(match_entries, start=1):
                        if not isinstance(match_item, dict):
                            continue
                        normalized_matches.append({
                            'title': match_item.get('title') or f'Match {match_index}',
                            'start_date': match_item.get('start_date') or match_item.get('date') or '',
                        })
                    if not normalized_matches:
                        normalized_matches = [{'title': 'Match 1', 'start_date': item.get('start_date') or item.get('date') or ''}]
                else:
                    try:
                        match_count = max(1, int(match_entries or 1))
                    except (TypeError, ValueError):
                        match_count = 1
                    normalized_matches = [
                        {'title': f'Match {match_number}', 'start_date': item.get('start_date') or item.get('date') or ''}
                        for match_number in range(1, match_count + 1)
                    ]
                normalized_rounds.append({
                    'type': 'round',
                    'title': title or f'Round {index}',
                    'matches': normalized_matches,
                    'status': 'upcoming',
                })
            if normalized_rounds:
                return normalized_rounds

    qualifier_titles = []
    raw_qualifiers = (form_data.get('qualifier_rounds') or '').strip()
    for segment in raw_qualifiers.split(','):
        title = segment.strip()
        if title:
            qualifier_titles.append(title)
    if not qualifier_titles:
        qualifier_titles = ['Qualifier 1']

    semifinal_title = (form_data.get('semifinal_name') or 'Semi Final').strip() or 'Semi Final'
    final_title = (form_data.get('final_name') or 'Final').strip() or 'Final'

    plan = []
    for title in qualifier_titles:
        plan.append({'type': 'qualifier', 'title': title, 'status': 'upcoming'})
    plan.append({'type': 'semifinal', 'title': semifinal_title, 'status': 'upcoming'})
    plan.append({'type': 'final', 'title': final_title, 'status': 'upcoming'})
    return plan

def build_tournament_internal_matches(tournament, bracket_plan):
    """Build the hidden match rows generated from the tournament round schedule."""
    plan = parse_bracket_config(bracket_plan)
    created_matches = []
    tournament_title = (tournament or {}).get('title') or 'Tournament'
    tournament_game = (tournament or {}).get('game') or 'PUBG'
    tournament_mode = (tournament or {}).get('mode') or 'solo'
    tournament_id = (tournament or {}).get('id')

    fallback_start = (tournament or {}).get('start_date') or current_ist().strftime('%Y-%m-%d %H:%M:%S')
    for round_index, round_item in enumerate(plan, start=1):
        if round_item.get('type') not in {'round', 'qualifier', 'semifinal', 'final'}:
            continue
        round_title = (round_item.get('title') or f'Round {round_index}').strip() or f'Round {round_index}'
        matches = round_item.get('matches') or []
        if isinstance(matches, list) and matches:
            match_entries = matches
        else:
            match_count = max(1, int(matches or 1))
            match_entries = [{'title': f'Match {match_index}', 'start_date': fallback_start} for match_index in range(1, match_count + 1)]
        for match_index, match_data in enumerate(match_entries, start=1):
            match_title = (match_data or {}).get('title') or f'Match {match_index}'
            match_start = (match_data or {}).get('start_date') or fallback_start
            created_matches.append({
                'title': f'{tournament_title} - {round_title} - {match_title}',
                'game': tournament_game,
                'mode': tournament_mode,
                'max_participants': calculate_tournament_max_teams(tournament_mode),
                'start_date': match_start,
                'status': 'Upcoming',
                'is_tournament_round': 1,
                'tournament_id': tournament_id,
                'tournament_round': round_index,
                'tournament_match_number': match_index,
            })
    return created_matches

def sync_tournament_round_matches(connection, tournament_id, title, game, mode, bracket_plan):
    """Ensure hidden round match rows match the stored tournament schedule."""
    if not connection or not tournament_id:
        return

    ensure_column(connection, 'matches', 'is_tournament_round', "is_tournament_round TINYINT(1) NOT NULL DEFAULT 0")
    ensure_column(connection, 'matches', 'tournament_id', "tournament_id INT DEFAULT NULL")
    ensure_column(connection, 'matches', 'tournament_round', "tournament_round INT DEFAULT NULL")
    ensure_column(connection, 'matches', 'tournament_match_number', "tournament_match_number INT DEFAULT NULL")

    cursor = None
    try:
        cursor = get_buffered_cursor(connection)
        cursor.execute(
            "DELETE FROM matches WHERE tournament_id = %s AND is_tournament_round = 1",
            (tournament_id,),
        )
        tournament_payload = {
            'id': tournament_id,
            'title': title,
            'game': game,
            'mode': mode,
            'start_date': None,
        }
        for match_row in build_tournament_internal_matches(tournament_payload, bracket_plan):
            cursor.execute(
                """
                    INSERT INTO matches (title, game, mode, max_participants, start_date, status, is_tournament_round, tournament_id, tournament_round, tournament_match_number)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    match_row['title'],
                    match_row['game'],
                    match_row['mode'],
                    match_row['max_participants'],
                    match_row['start_date'],
                    match_row['status'],
                    match_row['is_tournament_round'],
                    match_row['tournament_id'],
                    match_row['tournament_round'],
                    match_row['tournament_match_number'],
                ),
            )
    finally:
        if cursor:
            cursor.close()

def build_bracket_form_context(bracket_plan=None):
    """Convert a bracket plan into form-friendly values for create/edit template fields."""
    plan = parse_bracket_config(bracket_plan)
    round_schedule = []
    for item in plan:
        if item.get('type') in {'round', 'qualifier', 'semifinal', 'final'} and isinstance(item.get('matches'), list):
            round_schedule.append({
                'name': item.get('title', ''),
                'matches': item.get('matches', 1),
                'start_date': item.get('start_date', ''),
            })
    qualifier_titles = [item.get('title', '') for item in plan if item.get('type') == 'qualifier']
    semifinal_title = next((item.get('title', 'Semi Final') for item in plan if item.get('type') == 'semifinal'), 'Semi Final')
    final_title = next((item.get('title', 'Final') for item in plan if item.get('type') == 'final'), 'Final')
    selected_template = 'template_1'
    for template_key, template in load_bracket_templates().items():
        template_rounds = template.get('rounds', []) if isinstance(template, dict) else []
        if len(template_rounds) != len(round_schedule):
            continue
        if all(
            current.get('name') == expected.get('title')
            and len(current.get('matches', [])) == expected.get('match_count')
            for current, expected in zip(round_schedule, template_rounds)
        ):
            selected_template = template_key
            break
    return {
        'qualifier_rounds': ', '.join(qualifier_titles),
        'semifinal_name': semifinal_title,
        'final_name': final_title,
        'bracket_templates': load_bracket_templates(),
        'selected_template': selected_template,
        'computed_slots': calculate_tournament_max_teams(
            'solo',
            first_bracket_match_count(bracket_plan_from_template(selected_template)),
        ),
        'rounds_config': json.dumps(round_schedule if round_schedule else [
            {'name': 'Round 1', 'matches': 1, 'start_date': ''},
        ]),
    }

def _event_start_datetime(event):
    start_value = (event or {}).get('start_date')
    if isinstance(start_value, datetime.datetime):
        return start_value
    try:
        return datetime.datetime.fromisoformat(str(start_value).replace('T', ' '))
    except (TypeError, ValueError):
        return datetime.datetime.max

def event_phase(event, now=None):
    """Classify an event for registration and room-management windows."""
    now = now or current_ist()
    start_value = (event or {}).get('start_date')
    if isinstance(start_value, datetime.datetime):
        start_date = start_value
    else:
        try:
            start_date = datetime.datetime.fromisoformat(str(start_value).replace('T', ' '))
        except (TypeError, ValueError):
            return 'upcoming'
    if now < start_date - datetime.timedelta(minutes=15):
        return 'upcoming'
    if now <= start_date + datetime.timedelta(minutes=30):
        return 'ongoing'
    return 'finished'

def refresh_match_status(match, now=None):
    """Set a fetched match's display fields from its scheduled time."""
    phase = event_phase(match, now=now)
    match['phase'] = phase
    match['status'] = phase.title()
    return match

def prioritize_home_events(events, now=None, limit=4):
    """Put soonest upcoming events first, then ongoing and finished events."""
    now = now or current_ist()
    phase_order = {'upcoming': 0, 'ongoing': 1, 'finished': 2}
    for event in events:
        refresh_match_status(event, now=now)

    events.sort(
        key=lambda event: (
            phase_order.get(event.get('phase'), 0),
            _event_start_datetime(event),
        )
    )
    return events[:limit]

def refresh_match_statuses(connection, matches, now=None):
    """Refresh fetched match statuses and persist any time-based changes."""
    now = now or current_ist()
    cursor = None
    try:
        cursor = get_buffered_cursor(connection)
        for match in matches:
            refresh_match_status(match, now=now)
            cursor.execute(
                "UPDATE matches SET status = %s WHERE id = %s AND status <> %s",
                (match['status'], match['id'], match['status']),
            )
        commit = getattr(connection, 'commit', None)
        if callable(commit):
            commit()
    finally:
        if cursor:
            cursor.close()
    return matches

def sync_match_statuses(connection):
    """Keep persisted match statuses aligned with their scheduled start times."""
    cursor = None
    try:
        cursor = get_buffered_cursor(connection)
        cursor.execute(
            """UPDATE matches
            SET status = CASE
                WHEN NOW() < DATE_SUB(start_date, INTERVAL 15 MINUTE) THEN 'Upcoming'
                WHEN NOW() <= DATE_ADD(start_date, INTERVAL 30 MINUTE) THEN 'Ongoing'
                ELSE 'Finished'
            END
            WHERE status <> CASE
                WHEN NOW() < DATE_SUB(start_date, INTERVAL 15 MINUTE) THEN 'Upcoming'
                WHEN NOW() <= DATE_ADD(start_date, INTERVAL 30 MINUTE) THEN 'Ongoing'
                ELSE 'Finished'
            END"""
        )
        commit = getattr(connection, 'commit', None)
        if callable(commit):
            commit()
    finally:
        if cursor:
            cursor.close()

def build_tournament_roadmap(tournament, has_results=False, now=None):
    """Build the public lifecycle roadmap without storing derived state."""
    now = now or current_ist()
    start_value = tournament.get('start_date') if tournament else None
    start_date = None
    if isinstance(start_value, datetime.datetime):
        start_date = start_value
    elif start_value:
        normalized = str(start_value).replace('T', ' ')
        try:
            start_date = datetime.datetime.fromisoformat(normalized)
        except ValueError:
            start_date = None

    status = (tournament or {}).get('status', 'Upcoming')
    check_in_open = bool(start_date and now >= start_date - datetime.timedelta(hours=1))
    if status == 'Finished':
        active_stage = 'results'
    elif status == 'Ongoing':
        active_stage = 'live'
    elif check_in_open:
        active_stage = 'check-in'
    else:
        active_stage = 'registration'

    stages = [
        {
            'key': 'registration',
            'label': 'Registration',
            'description': 'Teams claim their place in the tournament.',
            'state': 'complete' if active_stage != 'registration' else 'active'
        },
        {
            'key': 'check-in',
            'label': 'Check-in',
            'description': 'Confirm your team before the room opens.',
            'state': 'complete' if active_stage in ('live', 'results') else ('active' if active_stage == 'check-in' else 'upcoming')
        },
        {
            'key': 'live',
            'label': 'Live event',
            'description': 'The tournament matches are running.',
            'state': 'complete' if active_stage == 'results' else ('active' if active_stage == 'live' else 'upcoming'),
        },
        {
            'key': 'results',
            'label': 'Results',
            'description': 'Placements and scores are published here.',
            'state': 'active' if active_stage == 'results' and has_results else ('complete' if has_results else 'upcoming')
        }
    ]
    return stages

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        # If session already marks user as admin, allow access
        if session.get('is_admin'):
            return f(*args, **kwargs)

        # Otherwise, verify against the users table
        user_id = session.get('user_id')
        connection = get_db_connection()
        if not connection:
            return "Database connection failed", 500

        cursor = None
        try:
            cursor = get_buffered_cursor(connection, dictionary=True)
            cursor.execute("SELECT is_admin FROM users WHERE id = %s LIMIT 1", (user_id,))
            user_row = safe_fetchone(cursor)
            if user_row and user_row.get('is_admin'):
                session['is_admin'] = True
                return f(*args, **kwargs)
        except Error as e:
            print(f"DB error checking admin: {e}")
            return "Database error", 500
        finally:
            if cursor:
                cursor.close()
            connection.close()

        # Not an admin — redirect to admin login page
        return redirect(url_for('admin_login', next=request.path))
    return decorated_function

def ensure_registration_user_column(connection, table_name):
    """Add a user_id column to registration tables when missing."""
    if not connection or not hasattr(connection, 'cursor'):
        return

    cursor = None
    try:
        cursor = get_buffered_cursor(connection)
        cursor.execute(f"SHOW COLUMNS FROM `{table_name}` LIKE 'user_id'")
        if safe_fetchone(cursor):
            return
        cursor.execute(f"ALTER TABLE `{table_name}` ADD COLUMN user_id INT NULL")
        if hasattr(connection, 'commit'):
            connection.commit()
    except Error as e:
        print(f"Error ensuring user_id column for {table_name}: {e}")
    finally:
        if cursor:
            cursor.close()

def ensure_column(connection, table_name, column_name, column_definition):
    """Add a column to an existing table when missing."""
    if not connection or not hasattr(connection, 'cursor'):
        return

    cursor = None
    try:
        cursor = get_buffered_cursor(connection)
        cursor.execute(f"SHOW COLUMNS FROM `{table_name}` LIKE '{column_name}'")
        if safe_fetchone(cursor):
            return
        # Accept callers that pass either a full column definition including
        # the column name (e.g. "freefire_ign VARCHAR(100) ...") or just the
        # type/constraints (e.g. "VARCHAR(100) DEFAULT NULL"). Normalize so
        # the ALTER TABLE statement always includes the column name once.
        definition = (column_definition or '').strip()
        if not definition.lower().startswith(column_name.lower()):
            definition = f"{column_name} {definition}"
        cursor.execute(f"ALTER TABLE `{table_name}` ADD COLUMN {definition}")
        if hasattr(connection, 'commit'):
            connection.commit()
    except Error as e:
        print(f"Error ensuring column {column_name} for {table_name}: {e}")
    finally:
        if cursor:
            cursor.close()

def ensure_user_ign_columns(connection):
    """Ensure the current user table has per-game IGN columns."""
    ensure_column(connection, 'users', 'freefire_ign', "freefire_ign VARCHAR(100) DEFAULT NULL")
    ensure_column(connection, 'users', 'pubg_ign', "pubg_ign VARCHAR(100) DEFAULT NULL")
    ensure_unique_index(connection, 'users', 'unique_freefire_ign', 'freefire_ign')
    ensure_unique_index(connection, 'users', 'unique_pubg_ign', 'pubg_ign')

def ensure_user_coins_column(connection):
    """Ensure the current user table has a coin wallet column."""
    ensure_column(connection, 'users', 'coins', 'coins DECIMAL(10, 2) DEFAULT 0')

def ensure_redeem_voucher_table(connection):
    """Ensure the voucher pool table exists for redeeming rewards."""
    if not connection or not hasattr(connection, 'cursor'):
        return

    cursor = None
    try:
        cursor = get_buffered_cursor(connection)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS redeem_vouchers (
                id INT AUTO_INCREMENT PRIMARY KEY,
                label VARCHAR(100) NOT NULL,
                code VARCHAR(100) NOT NULL UNIQUE,
                coins_cost DECIMAL(10, 2) NOT NULL,
                status ENUM('available', 'used') NOT NULL DEFAULT 'available',
                user_id INT DEFAULT NULL,
                redeemed_at TIMESTAMP NULL DEFAULT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                KEY idx_redeem_status_cost (status, coins_cost),
                CONSTRAINT fk_redeem_voucher_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
            ) ENGINE=InnoDB
        """)
        if hasattr(connection, 'commit'):
            connection.commit()

        ensure_column(connection, 'redeem_vouchers', 'status', "ENUM('available', 'used') NOT NULL DEFAULT 'available'")
        ensure_column(connection, 'redeem_vouchers', 'user_id', 'INT DEFAULT NULL')
        ensure_column(connection, 'redeem_vouchers', 'redeemed_at', 'TIMESTAMP NULL DEFAULT NULL')
        ensure_column(connection, 'redeem_vouchers', 'created_at', 'TIMESTAMP DEFAULT CURRENT_TIMESTAMP')
    except Error as e:
        print(f"Error ensuring redeem voucher table: {e}")
    finally:
        if cursor:
            cursor.close()

def get_redeem_reward_options(connection):
    """Return reward options that still have available codes in the pool."""
    if not connection:
        return []

    ensure_redeem_voucher_table(connection)
    cursor = None
    try:
        cursor = get_buffered_cursor(connection, dictionary=True)
        cursor.execute(
            "SELECT label, coins_cost, COUNT(*) AS available_count "
            "FROM redeem_vouchers WHERE status = 'available' "
            "GROUP BY label, coins_cost ORDER BY coins_cost ASC"
        )
        rows = safe_fetchall(cursor)
        return [
            {
                'label': row['label'],
                'coins_cost': float(row['coins_cost']),
                'available_count': int(row['available_count'] or 0),
            }
            for row in rows
        ]
    except Error as e:
        print(f"Error loading redeem rewards: {e}")
        return []
    finally:
        if cursor:
            cursor.close()

def allocate_redeem_voucher(connection, cursor, user_id, selected_label, coins_cost):
    """Reserve a redeem voucher for the selected reward inside a transaction."""
    try:
        if not connection or not cursor:
            return None, None, 'Unable to process redemption right now.'

        if hasattr(connection, 'start_transaction') and not getattr(connection, 'in_transaction', False):
            connection.start_transaction()

        cursor.execute(
            "SELECT id, COALESCE(coins, 0) AS coins FROM users WHERE id = %s FOR UPDATE",
            (user_id,),
        )
        user_row = safe_fetchone(cursor)
        if not user_row:
            if hasattr(connection, 'rollback'):
                connection.rollback()
            return None, None, 'User not found.'

        balance = float(user_row.get('coins', 0) if isinstance(user_row, dict) else user_row[1])
        if balance < float(coins_cost):
            if hasattr(connection, 'rollback'):
                connection.rollback()
            return None, balance, 'Not enough coins to redeem this reward.'

        cursor.execute(
            "SELECT id, code FROM redeem_vouchers "
            "WHERE status = 'available' AND label = %s AND coins_cost = %s "
            "ORDER BY id LIMIT 1 FOR UPDATE",
            (selected_label, float(coins_cost)),
        )
        voucher_row = safe_fetchone(cursor)
        if not voucher_row:
            if hasattr(connection, 'rollback'):
                connection.rollback()
            return None, balance, 'No redeem codes are available for this reward right now.'

        voucher_id = voucher_row.get('id', 0) if isinstance(voucher_row, dict) else voucher_row[0]
        voucher_code = voucher_row.get('code') if isinstance(voucher_row, dict) else voucher_row[1]

        cursor.execute(
            "UPDATE users SET coins = COALESCE(coins, 0) - %s WHERE id = %s",
            (float(coins_cost), user_id),
        )
        cursor.execute(
            "UPDATE redeem_vouchers SET status = 'used', user_id = %s, redeemed_at = NOW() WHERE id = %s",
            (user_id, voucher_id),
        )
        if hasattr(connection, 'commit'):
            connection.commit()
        return voucher_code, balance - float(coins_cost), None
    except Error as e:
        print(f"Redeem allocation error: {e}")
        if hasattr(connection, 'rollback'):
            connection.rollback()
        return None, None, 'Unable to process redemption right now.'

def award_coins_to_result_participant(connection, event_type, event_id, participant, coin_reward):
    """Credit coins to the event participant(s) after a result is published."""
    if not connection or not participant or coin_reward is None:
        return

    cursor = None
    try:
        cursor = get_buffered_cursor(connection, dictionary=True)
        if event_type == 'match':
            cursor.execute(
                "SELECT DISTINCT user_id FROM match_registrations "
                "WHERE match_id = %s AND (LOWER(player_ign) = LOWER(%s) OR LOWER(team_name) = LOWER(%s))",
                (event_id, participant, participant),
            )
        else:
            cursor.execute(
                "SELECT DISTINCT tr.user_id FROM tournament_registrations tr "
                "LEFT JOIN teams t ON t.id = tr.team_id "
                "WHERE tr.tournament_id = %s AND LOWER(COALESCE(t.team_name, tr.player_ign)) = LOWER(%s)",
                (event_id, participant),
            )
        recipients = safe_fetchall(cursor)
        for row in recipients:
            user_id = row.get('user_id') if isinstance(row, dict) else row[0]
            if not user_id:
                continue
            cursor.execute(
                "UPDATE users SET coins = COALESCE(coins, 0) + %s WHERE id = %s",
                (coin_reward, user_id),
            )
            if hasattr(connection, 'commit'):
                connection.commit()
    except Error as e:
        print(f"Error awarding coins for result participant {participant}: {e}")
    finally:
        if cursor:
            cursor.close()

def ensure_unique_index(connection, table, index_name, column_name):
    cursor = None
    try:
        cursor = get_buffered_cursor(connection)
        cursor.execute(f"SHOW INDEX FROM {table} WHERE Key_name = %s", (index_name,))
        if not safe_fetchone(cursor):
            cursor.execute(f"ALTER TABLE {table} ADD UNIQUE KEY {index_name} ({column_name})")
            if hasattr(connection, 'commit'):
                connection.commit()
    except Error as e:
        print(f"Could not ensure unique index {index_name}: {e}")
    finally:
        if cursor:
            cursor.close()

def ensure_composite_unique_index(connection, table, index_name, columns):
    cursor = None
    try:
        cursor = get_buffered_cursor(connection)
        cursor.execute(f"SHOW INDEX FROM {table} WHERE Key_name = %s", (index_name,))
        if not safe_fetchone(cursor):
            cursor.execute(f"ALTER TABLE {table} ADD UNIQUE KEY {index_name} ({', '.join(columns)})")
            if hasattr(connection, 'commit'):
                connection.commit()
    except Error as e:
        print(f"Could not ensure unique index {index_name}: {e}")
    finally:
        if cursor:
            cursor.close()

def ensure_results_table(connection):
    """Create the shared result table for matches and tournaments when needed."""
    cursor = None
    try:
        cursor = get_buffered_cursor(connection)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS event_results (
                id INT AUTO_INCREMENT PRIMARY KEY,
                event_type ENUM('match', 'tournament') NOT NULL,
                event_id INT NOT NULL,
                rank_position INT NOT NULL,
                participant VARCHAR(150) NOT NULL,
                score VARCHAR(50) DEFAULT NULL,
                notes VARCHAR(255) DEFAULT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_event_results (event_type, event_id)
            )
        """)
        for column, definition in (
            ('kills', 'INT DEFAULT NULL'),
            ('placement_points', 'DECIMAL(10, 2) DEFAULT NULL'),
            ('kill_points', 'DECIMAL(10, 2) DEFAULT NULL'),
            ('total_points', 'DECIMAL(10, 2) DEFAULT NULL'),
            ('prize', 'VARCHAR(100) DEFAULT NULL'),
            ('coin_reward', 'DECIMAL(10, 2) DEFAULT NULL'),
            ('screenshot_url', 'VARCHAR(500) DEFAULT NULL'),
        ):
            ensure_column(connection, 'event_results', column, definition)
        ensure_composite_unique_index(
            connection, 'event_results', 'unique_event_placement',
            ('event_type', 'event_id', 'rank_position'),
        )
        ensure_composite_unique_index(
            connection, 'event_results', 'unique_event_participant',
            ('event_type', 'event_id', 'participant'),
        )
        if hasattr(connection, 'commit'):
            connection.commit()
    except Error as e:
        print(f"Error ensuring event_results table: {e}")
    finally:
        if cursor:
            cursor.close()

def ensure_team_tables(connection):
    """Create roster and notification tables for databases created before teams had members."""
    cursor = None
    try:
        cursor = get_buffered_cursor(connection)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS team_members (
                id INT AUTO_INCREMENT PRIMARY KEY,
                team_id INT NOT NULL,
                user_id INT NOT NULL,
                status ENUM('pending', 'accepted', 'rejected') NOT NULL DEFAULT 'pending',
                invited_by INT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE KEY unique_team_member (team_id, user_id),
                FOREIGN KEY (team_id) REFERENCES teams(id) ON DELETE CASCADE,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (invited_by) REFERENCES users(id) ON DELETE CASCADE
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS notifications (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                notification_type VARCHAR(50) NOT NULL,
                message VARCHAR(255) NOT NULL,
                team_id INT DEFAULT NULL,
                related_user_id INT DEFAULT NULL,
                is_read TINYINT(1) NOT NULL DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (team_id) REFERENCES teams(id) ON DELETE CASCADE
            )
        """)
        ensure_column(connection, 'notifications', 'related_user_id', 'related_user_id INT DEFAULT NULL')
        ensure_unique_index(connection, 'teams', 'unique_team_name', 'team_name')
        if hasattr(connection, 'commit'):
            connection.commit()
    except Error as e:
        print(f"Error ensuring team tables: {e}")
    finally:
        if cursor:
            cursor.close()

def ensure_tournament_registration_columns(connection):
    """Add participant and first-round match fields to older tournament databases."""
    ensure_column(connection, 'tournament_registrations', 'match_id', 'match_id INT DEFAULT NULL')
    ensure_column(connection, 'tournament_registrations', 'player_ign', 'player_ign VARCHAR(100) DEFAULT NULL')
    cursor = None
    try:
        cursor = get_buffered_cursor(connection)
        cursor.execute("ALTER TABLE tournament_registrations MODIFY team_id INT DEFAULT NULL")
        if hasattr(connection, 'commit'):
            connection.commit()
    except Error as e:
        print(f"Could not make tournament team optional: {e}")
    finally:
        if cursor:
            cursor.close()

def update_user_ign(connection, user_id, game, ign_value):
    """Persist a user's saved IGN for the matching game."""
    if not user_id or not ign_value:
        return

    column_name = 'pubg_ign' if game == 'PUBG' else 'freefire_ign'
    cursor = None
    try:
        cursor = get_buffered_cursor(connection)
        cursor.execute(f"SELECT id FROM users WHERE {column_name} = %s AND id <> %s LIMIT 1", (ign_value, user_id))
        if safe_fetchone(cursor):
            return False
        cursor.execute(f"UPDATE users SET {column_name} = %s WHERE id = %s", (ign_value, user_id))
        if hasattr(connection, 'commit'):
            connection.commit()
        return True
    except Error as e:
        print(f"Error updating IGN for user {user_id}: {e}")
        return False
    finally:
        if cursor:
            cursor.close()

def result_participants(cursor, finished_matches, finished_tournaments):
    """Return registered participant names grouped by result event."""
    participants = {}
    match_ids = [match['id'] for match in finished_matches]
    tournament_ids = [tournament['id'] for tournament in finished_tournaments]

    if match_ids:
        placeholders = ', '.join(['%s'] * len(match_ids))
        cursor.execute(
            f"""
            SELECT DISTINCT match_id AS event_id, COALESCE(NULLIF(team_name, ''), player_ign) AS participant
            FROM match_registrations
            WHERE match_id IN ({placeholders})
            ORDER BY participant
            """,
            tuple(match_ids),
        )
        for row in safe_fetchall(cursor):
            participants.setdefault(('match', row['event_id']), []).append(row['participant'])

    if tournament_ids:
        placeholders = ', '.join(['%s'] * len(tournament_ids))
        cursor.execute(
            f"""
            SELECT DISTINCT tr.tournament_id AS event_id, COALESCE(t.team_name, tr.player_ign) AS participant
            FROM tournament_registrations tr
            LEFT JOIN teams t ON t.id = tr.team_id
            WHERE tr.tournament_id IN ({placeholders})
            ORDER BY participant
            """,
            tuple(tournament_ids),
        )
        for row in safe_fetchall(cursor):
            participants.setdefault(('tournament', row['event_id']), []).append(row['participant'])

    return participants

def result_participants_for_event(cursor, event_type, event_id):
    """Return participant names for a single finished event."""
    if event_type == 'match':
        cursor.execute(
            "SELECT DISTINCT COALESCE(NULLIF(team_name, ''), player_ign) AS participant "
            "FROM match_registrations WHERE match_id = %s ORDER BY participant",
            (event_id,),
        )
    elif event_type == 'tournament':
        cursor.execute(
            "SELECT DISTINCT COALESCE(t.team_name, tr.player_ign) AS participant "
            "FROM tournament_registrations tr "
            "LEFT JOIN teams t ON t.id = tr.team_id "
            "WHERE tr.tournament_id = %s ORDER BY participant",
            (event_id,),
        )
    else:
        return []

    return [row['participant'] for row in safe_fetchall(cursor)]

def tournament_match_rewards(cursor, match):
    """Return the configured rank-to-coins table for a tournament match."""
    if not match or not match.get('tournament_id'):
        return {}
    cursor.execute(
        "SELECT bracket_config FROM tournaments WHERE id = %s",
        (match['tournament_id'],),
    )
    tournament = safe_fetchone(cursor) or {}
    plan = parse_bracket_config(tournament.get('bracket_config'))
    round_number = int(match.get('tournament_round') or 0)
    if round_number < 1 or round_number > len(plan):
        return {}
    rewards = plan[round_number - 1].get('rewards', {})
    if not isinstance(rewards, dict):
        return {}
    return {int(rank): float(coins) for rank, coins in rewards.items() if str(rank).isdigit()}
    
def final_rewards_for_plan(plan):
    """Resolve final rewards from saved bracket data or its current JSON template."""
    if not plan:
        return {}
    configured_rewards = plan[-1].get('rewards', {})
    if not isinstance(configured_rewards, dict) or not configured_rewards:
        configured_rewards = {}
        for template in load_bracket_templates().values():
            template_rounds = template.get('rounds', []) if isinstance(template, dict) else []
            if len(template_rounds) != len(plan):
                continue
            if all(
                saved.get('title') == template_round.get('title')
                for saved, template_round in zip(plan, template_rounds)
            ):
                configured_rewards = template_rounds[-1].get('rewards', {})
                break
    if not isinstance(configured_rewards, dict):
        return {}
    return {
        int(rank): float(coins)
        for rank, coins in configured_rewards.items()
        if str(rank).isdigit()
    }

def tournament_qualification_message(cursor, match):
    """Return the qualification notice for a non-final tournament round."""
    if not match:
        return None
    tournament_id = match.get('tournament_id')
    if tournament_id:
        cursor.execute(
            "SELECT bracket_config, mode FROM tournaments WHERE id = %s",
            (tournament_id,),
        )
    else:
        cursor.execute(
            "SELECT id, bracket_config, mode FROM tournaments "
            "WHERE %s LIKE CONCAT(title, ' - %%') LIMIT 1",
            (match.get('title') or '',),
        )
    tournament = safe_fetchone(cursor) or {}
    if not tournament:
        return None
    plan = parse_bracket_config(tournament.get('bracket_config'))
    round_number = int(match.get('tournament_round') or 0)
    if round_number < 1:
        match_title = match.get('title') or ''
        for index, round_item in enumerate(plan, start=1):
            if f" - {round_item.get('title', '')} - " in match_title:
                round_number = index
                break
    if round_number < 1 or round_number >= len(plan):
        return None
    qualified_players = (load_bracket_templates().get('template_1', {}).get('qualified_players', {}) or {})
    for template in load_bracket_templates().values():
        if isinstance(template, dict) and len(template.get('rounds', [])) == len(plan):
            qualified_players = template.get('qualified_players', {}) or {}
            break
    qualified_count = qualified_players.get(tournament.get('mode', 'solo'))
    if not qualified_count:
        return None
    unit = 'player' if tournament.get('mode') == 'solo' else 'team'
    plural = 'player' if int(qualified_count) == 1 else f'{unit}s'
    return f'Top {qualified_count} {plural} will qualify for the next round.'

def advance_tournament_round(connection, match_id):
    """Move qualified participants from a completed generated match round forward."""
    cursor = None
    try:
        cursor = get_buffered_cursor(connection, dictionary=True)
        cursor.execute(
            "SELECT id, tournament_id, tournament_round, mode FROM matches "
            "WHERE id = %s AND is_tournament_round = 1",
            (match_id,),
        )
        current_match = safe_fetchone(cursor)
        if not current_match or not current_match.get('tournament_id'):
            return
        tournament_id = current_match['tournament_id']
        round_number = int(current_match.get('tournament_round') or 0)
        if round_number < 1:
            return
        cursor.execute(
            "SELECT id, tournament_round FROM matches WHERE tournament_id = %s "
            "AND is_tournament_round = 1 ORDER BY tournament_round, tournament_match_number, id",
            (tournament_id,),
        )
        all_matches = safe_fetchall(cursor)
        current_round_matches = [row for row in all_matches if int(row.get('tournament_round') or 0) == round_number]
        next_round_matches = [row for row in all_matches if int(row.get('tournament_round') or 0) == round_number + 1]
        if not next_round_matches:
            return
        placeholders = ', '.join(['%s'] * len(current_round_matches))
        current_ids = [row['id'] for row in current_round_matches]
        cursor.execute(
            f"SELECT event_id FROM event_results WHERE event_type = 'match' AND event_id IN ({placeholders}) GROUP BY event_id",
            tuple(current_ids),
        )
        if len(safe_fetchall(cursor)) != len(current_ids):
            return
        cursor.execute("SELECT bracket_config, mode FROM tournaments WHERE id = %s", (tournament_id,))
        tournament = safe_fetchone(cursor) or {}
        plan = parse_bracket_config(tournament.get('bracket_config'))
        template = next((value for value in load_bracket_templates().values() if isinstance(value, dict) and len(value.get('rounds', [])) == len(plan)), {})
        qualified_count = (template.get('qualified_players', {}) or {}).get(tournament.get('mode', 'solo'), 1)
        cursor.execute(
            f"SELECT participant, rank_position FROM event_results WHERE event_type = 'match' AND event_id IN ({placeholders}) ORDER BY rank_position ASC, id ASC LIMIT %s",
            tuple(current_ids) + (int(qualified_count),),
        )
        results = safe_fetchall(cursor)
        for index, result in enumerate(results):
            cursor.execute(
                "SELECT user_id, team_id, team_name, player_ign, mode FROM match_registrations "
                "WHERE match_id IN (" + placeholders + ") AND "
                "(LOWER(player_ign) = LOWER(%s) OR LOWER(team_name) = LOWER(%s)) LIMIT 1",
                tuple(current_ids) + (result['participant'], result['participant']),
            )
            registration = safe_fetchone(cursor)
            if not registration:
                continue
            target_match = next_round_matches[index % len(next_round_matches)]['id']
            cursor.execute(
                "INSERT IGNORE INTO match_registrations "
                "(match_id, mode, team_name, player_ign, player_slot, user_id, team_id) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s)",
                (target_match, registration['mode'], registration.get('team_name'), registration.get('player_ign'), index + 1, registration['user_id'], registration.get('team_id')),
            )
    except Error as e:
        print(f"Could not advance tournament round: {e}")
    finally:
        if cursor:
            cursor.close()

def load_bracket_templates():
    """Load the administrator's fixed bracket structures from JSON."""
    try:
        with open(BRACKET_TEMPLATES_PATH, encoding='utf-8') as template_file:
            templates = json.load(template_file)
    except (OSError, TypeError, ValueError):
        return {}
    return templates if isinstance(templates, dict) else {}

def current_ist():
    """Return the current IST time as a naive value for DB DATETIME fields."""
    return datetime.datetime.now(IST).replace(tzinfo=None)

def room_cipher():
    if Fernet is None:
        return None
    secret = app.secret_key.encode() if isinstance(app.secret_key, str) else app.secret_key
    key = base64.urlsafe_b64encode(hashlib.sha256(secret).digest())
    return Fernet(key)

def encrypt_room_password(value):
    cipher = room_cipher()
    return cipher.encrypt(value.encode()).decode() if cipher and value else value or None

def decrypt_room_password(value):
    if not value:
        return None
    cipher = room_cipher()
    if cipher is None:
        return value
    try:
        return cipher.decrypt(value.encode()).decode()
    except (InvalidToken, ValueError):
        return value

def decrypt_event_credentials(event):
    if event:
        event['room_pass'] = decrypt_room_password(event.get('room_pass'))
    return event

@app.errorhandler(413)
def request_too_large(error):
    return 'Uploaded file is too large. Maximum size is 8 MB.', 413

def csrf_token():
    """Return the per-session CSRF token used by all state-changing forms."""
    token = session.get('_csrf_token')
    if not token:
        token = secrets.token_urlsafe(32)
        session['_csrf_token'] = token
    return token

@app.context_processor
def inject_csrf_token():
    return {'csrf_token': csrf_token}

@app.before_request
def protect_state_changes():
    if request.method == 'POST' and not app.testing:
        submitted = request.form.get('_csrf_token', '')
        expected = session.get('_csrf_token', '')
        if not expected or not secrets.compare_digest(submitted, expected):
            abort(400, description='Invalid CSRF token.')

def refresh_admin_session_state(user_id):
    """Sync the session admin flag with the database truth for the current user."""
    if not user_id:
        session['is_admin'] = False
        return False

    connection = get_db_connection()
    if not connection:
        return bool(session.get('is_admin'))

    cursor = None
    try:
        cursor = get_buffered_cursor(connection, dictionary=True)
        cursor.execute("SELECT is_admin FROM users WHERE id = %s LIMIT 1", (user_id,))
        user_row = safe_fetchone(cursor)
        is_admin = bool(user_row and user_row.get('is_admin'))
        session['is_admin'] = is_admin
        return is_admin
    except Error as e:
        print(f"DB error checking admin: {e}")
        session['is_admin'] = False
        return False
    finally:
        if cursor:
            cursor.close()
        connection.close()
