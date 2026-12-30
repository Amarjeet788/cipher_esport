from .common_imports import *
from cipher_esport import app
from .helper_func import *

@app.route('/admin', methods=['GET'])
@login_required
@admin_required
def admin():
    connection = get_db_connection()
    if not connection:
        return render_template('admin.html', error_message='Database connection failure.'), 500

    cursor = None
    try:
        ensure_team_tables(connection)
        # During tests we prefer the DB-provided statuses from fake cursors.
        if not app.testing:
            sync_match_statuses(connection)

        cursor = get_buffered_cursor(connection, dictionary=True)
        page_size = 10

        def page_value(name):
            return max(1, request.args.get(name, 1, type=int) or 1)

        def fetch_page(count_sql, data_sql, page_name):
            cursor.execute(count_sql)
            total = int((safe_fetchone(cursor) or {}).get('total') or 0)
            total_pages = max(1, (total + page_size - 1) // page_size)
            page = min(page_value(page_name), total_pages)
            offset = (page - 1) * page_size
            cursor.execute(data_sql, (page_size, offset))
            return safe_fetchall(cursor), page, total_pages

        tournaments, tournament_page, tournament_total_pages = fetch_page(
            "SELECT COUNT(*) AS total FROM tournaments",
            "SELECT id, title, game, mode, start_date, status FROM tournaments ORDER BY start_date DESC LIMIT %s OFFSET %s",
            'tournament_page',
        )

        matches, match_page, match_total_pages = fetch_page(
            "SELECT COUNT(*) AS total FROM matches",
            "SELECT id, title, game, mode, start_date, status FROM matches ORDER BY start_date DESC LIMIT %s OFFSET %s",
            'match_page',
        )
        refresh_match_statuses(connection, matches)

        for tournament in tournaments:
            tournament['phase'] = event_phase(tournament)

        finished_matches = [match for match in matches if match.get('phase') == 'finished']
        finished_tournaments = [tournament for tournament in tournaments if tournament.get('phase') == 'finished']

        teams, team_page, team_total_pages = fetch_page(
            "SELECT COUNT(*) AS total FROM teams",
            "SELECT t.id, t.team_name, t.game_preference, u.username "
            "FROM teams t JOIN users u ON u.id = t.captain_id "
            "ORDER BY t.team_name LIMIT %s OFFSET %s",
            'team_page',
        )

        result_participant_options = result_participants(cursor, finished_matches, finished_tournaments)

        cursor.execute("SELECT COUNT(*) AS total FROM redeem_vouchers WHERE status = 'available'")
        available_voucher_row = safe_fetchone(cursor) or {}
        available_voucher_count = int(available_voucher_row.get('total') or 0)

        return render_template(
            'admin.html',
            tournaments=tournaments,
            matches=matches,
            finished_matches=finished_matches,
            finished_tournaments=finished_tournaments,
            result_participant_options=result_participant_options,
            teams=teams,
            available_voucher_count=available_voucher_count,
            tournament_page=tournament_page,
            tournament_total_pages=tournament_total_pages,
            match_page=match_page,
            match_total_pages=match_total_pages,
            team_page=team_page,
            team_total_pages=team_total_pages,
        )
    finally:
        if cursor:
            cursor.close()
        connection.close()

@app.route('/admin/results', methods=['GET', 'POST'])
@login_required
@admin_required
def upload_result():
    if request.method == 'GET':
        connection = get_db_connection()
        if not connection:
            return render_template('admin_results.html', error_message='Database connection failure.', finished_matches=[], finished_tournaments=[], result_participant_options=[]), 500
        cursor = None
        try:
            sync_match_statuses(connection)
            cursor = get_buffered_cursor(connection, dictionary=True)
            cursor.execute(
                "SELECT id, title, game, mode, start_date FROM matches ORDER BY start_date DESC LIMIT %s",
                (MAX_LIST_ITEMS,)
            )
            matches = safe_fetchall(cursor)
            refresh_match_statuses(connection, matches)
            cursor.execute(
                "SELECT id, title, game, start_date FROM tournaments ORDER BY start_date DESC LIMIT %s",
                (MAX_LIST_ITEMS,)
            )
            tournaments = safe_fetchall(cursor)
            for tournament in tournaments:
                tournament['phase'] = event_phase(tournament)
            finished_matches = [match for match in matches if match['phase'] == 'finished']
            finished_tournaments = [tournament for tournament in tournaments if tournament['phase'] == 'finished']
            return render_template(
                'admin_results.html',
                finished_matches=finished_matches,
                finished_tournaments=finished_tournaments,
                result_participant_options=result_participants(cursor, finished_matches, finished_tournaments),
            )
        finally:
            if cursor:
                cursor.close()
            connection.close()

    bulk_results_raw = request.form.get('bulk_results', '').strip()
    bulk_results_requested = bool(bulk_results_raw)
    result_rows = []
    
    if bulk_results_requested:
        try:
            # Accept bulk rows in these common shapes:
            # rank|participant|kills|coin_reward
            # rank|participant|kills
            # rank|participant
            raw_lines = bulk_results_raw.split('\n')
            for line in raw_lines:
                parts = [p.strip() for p in line.split('|')]
                if len(parts) < 2:
                    continue
                rank_position = parts[0]
                participant = parts[1]
                kills = '0'
                coin_reward = None
                if len(parts) >= 3 and parts[2]:
                    kills = parts[2]
                if len(parts) >= 4 and parts[3]:
                    coin_reward = parts[3]
                if not rank_position or not participant:
                    continue
                result_rows.append({
                    'rank_position': rank_position,
                    'participant': participant,
                    'kills': kills,
                    'coin_reward': coin_reward,
                })
        except Exception as error:
            # Re-render admin results page with the error
            connection = get_db_connection()
            if not connection:
                return render_template('admin_results.html', error_message='Database connection failure.', finished_matches=[], finished_tournaments=[], result_participant_options=[]), 500
            cursor = None
            try:
                sync_match_statuses(connection)
                cursor = get_buffered_cursor(connection, dictionary=True)
                cursor.execute(
                    "SELECT id, title, game, mode, start_date FROM matches ORDER BY start_date DESC LIMIT %s",
                    (MAX_LIST_ITEMS,)
                )
                matches = safe_fetchall(cursor)
                refresh_match_statuses(connection, matches)
                cursor.execute(
                    "SELECT id, title, game, start_date FROM tournaments ORDER BY start_date DESC LIMIT %s",
                    (MAX_LIST_ITEMS,)
                )
                tournaments = safe_fetchall(cursor)
                for tournament in tournaments:
                    tournament['phase'] = event_phase(tournament)
                finished_matches = [match for match in matches if match['phase'] == 'finished']
                finished_tournaments = [tournament for tournament in tournaments if tournament['phase'] == 'finished']
                return render_template('admin_results.html', finished_matches=finished_matches, finished_tournaments=finished_tournaments, result_participant_options=result_participants(cursor, finished_matches, finished_tournaments), error_message='Invalid bulk format.')
            finally:
                if cursor:
                    cursor.close()
                connection.close()
    else:
        event_type = request.form.get('event_type', '').strip()
        event_id = request.form.get('event_id', '').strip()
        rank_position = request.form.get('rank_position', '').strip()
        participant = request.form.get('participant', '').strip()
        kills = request.form.get('kills', '').strip() or '0'
        coin_reward = request.form.get('coin_reward', '').strip() or None

        if event_type not in ('match', 'tournament') or not event_id.isdigit() or not rank_position.isdigit() or not participant:
            # render admin results with error
            return render_template('admin_results.html', error_message='Event, placement, and participant are required.'), 400
        if int(rank_position) < 1 or len(participant) > 150:
            return render_template('admin_results.html', error_message='Placement and participant are invalid.'), 400
        try:
            if int(kills) < 0:
                raise ValueError
            if coin_reward is not None and float(coin_reward) < 0:
                raise ValueError
        except ValueError:
            return render_template('admin_results.html', error_message='Kills and coin rewards must be non-negative numbers.'), 400

        result_rows.append({
            'event_type': event_type,
            'event_id': int(event_id),
            'rank_position': int(rank_position),
            'participant': participant,
            'kills': int(kills),
            'coin_reward': coin_reward,
        })

    if not result_rows:
        return render_template('admin_results.html', error_message='No results were provided.'), 400

    connection = get_db_connection()
    if not connection:
        return render_template('admin_results.html', error_message='Database connection failure.'), 500

    cursor = None
    try:
        ensure_results_table(connection)
        ensure_team_tables(connection)
        cursor = get_buffered_cursor(connection, dictionary=True)
        
        processed_rows = []
        for result_row in result_rows:
            event_type = result_row.get('event_type') or request.form.get('event_type', '').strip()
            event_id_raw = result_row.get('event_id')
            if event_id_raw is None:
                event_id_raw = request.form.get('event_id', '0')
            try:
                event_id = int(event_id_raw)
            except (TypeError, ValueError):
                return render_template('admin_results.html', error_message='Event is required.'), 400

            try:
                rank_position = int(result_row.get('rank_position'))
                kills = int(result_row.get('kills', 0))
            except (TypeError, ValueError):
                return render_template('admin_results.html', error_message='Placement and kills must be valid numbers.'), 400

            participant = result_row.get('participant')
            coin_reward = result_row.get('coin_reward')

            if event_type not in ('match', 'tournament') or event_id < 1:
                return render_template('admin_results.html', error_message='Event is required.'), 400
            if participant is None or len(participant) > 150 or rank_position < 1:
                return render_template('admin_results.html', error_message='Placement and participant are invalid.'), 400
            if kills < 0:
                return render_template('admin_results.html', error_message='Kills cannot be negative.'), 400

            # Free Fire Official Points Calculation Logic
            if rank_position == 1:
                placement_points = 12.0
            elif rank_position == 2:
                placement_points = 9.0
            else:
                placement_points = float(max(0, 9 - (rank_position - 2)))

            kill_points = float(kills) # 1 point per kill
            total_points = placement_points + kill_points
            score = str(total_points)

            event_table = 'matches' if event_type == 'match' else 'tournaments'
            event_columns = 'id, start_date, status'
            if event_type == 'match':
                event_columns += ', tournament_id, tournament_round'
            cursor.execute(
                f"SELECT {event_columns} FROM {event_table} WHERE id = %s",
                (event_id,)
            )
            event = safe_fetchone(cursor)
            if not event:
                return render_template('admin_results.html', error_message='Event not found.'), 404
            if event_phase(event) != 'finished':
                return render_template('admin_results.html', error_message='Results can only be uploaded for finished events.'), 400

            configured_rewards = tournament_match_rewards(cursor, event) if event_type == 'match' else {}
            if event_type == 'match' and event.get('tournament_id'):
                coin_reward = configured_rewards.get(rank_position, 0)

            if not bulk_results_requested:
                cursor.execute(
                    "SELECT id, rank_position FROM event_results "
                    "WHERE event_type = %s AND event_id = %s "
                    "AND (rank_position = %s OR participant = %s) LIMIT 1",
                    (event_type, event_id, rank_position, participant),
                )
                existing_result = safe_fetchone(cursor)
                if existing_result:
                    if existing_result.get('rank_position') == rank_position:
                        return render_template('admin_results.html', error_message='That placement already has a published result.'), 409
                    return render_template('admin_results.html', error_message='That participant already has a published result for this event.'), 409

            processed_rows.append({
                'event_type': event_type,
                'event_id': event_id,
                'rank_position': rank_position,
                'participant': participant,
                'score': score,
                'notes': None,
                'kills': kills,
                'placement_points': placement_points,
                'kill_points': kill_points,
                'total_points': total_points,
                'coin_reward': coin_reward
            })

        screenshot_url = None
        try:
            uploaded_file = request.files.get('screenshot')
            if uploaded_file:
                screenshot_url = save_result_upload(uploaded_file)
        except ValueError as error:
            return render_template('admin_results.html', error_message=str(error)), 400

        cursor.close()
        cursor = get_buffered_cursor(connection)
        
        for row in processed_rows:
            cursor.execute(
                """INSERT INTO event_results
                (event_type, event_id, rank_position, participant, score, notes, kills,
                 placement_points, kill_points, total_points, prize, coin_reward, screenshot_url)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NULL, %s, %s)""",
                (row['event_type'], row['event_id'], row['rank_position'], row['participant'],
                 row['score'], row['notes'], row['kills'], row['placement_points'],
                 row['kill_points'], row['total_points'], row['coin_reward'], screenshot_url)
            )
            coin_reward_val = float(row['coin_reward']) if row['coin_reward'] is not None else 0.0
            if coin_reward_val > 0:
                award_coins_to_result_participant(connection, row['event_type'], row['event_id'], row['participant'], coin_reward_val)
            if row['event_type'] == 'match':
                advance_tournament_round(connection, row['event_id'])

        cursor.close()
        connection.commit()
    except Error as e:
        print(f"Database Error saving result: {e}")
        return render_template('admin_results.html', error_message='Failed to save result.'), 500
    finally:
        if cursor:
            cursor.close()
        connection.close()

    return redirect(url_for('admin'))

@app.route('/admin/create-match', methods=['GET', 'POST'])
@login_required
@admin_required
def create_match():
    error_message = None
    if request.method == 'POST':
        try:
            payload = validate_match_payload(request.form)
        except ValueError as error:
            error_message = str(error)
            return render_template('create_match.html', error_message=error_message)

        connection = get_db_connection()
        if connection:
            cursor = None
            try:
                ensure_column(connection, 'matches', 'room_id', "room_id VARCHAR(100) DEFAULT NULL")
                ensure_column(connection, 'matches', 'room_pass', "room_pass VARCHAR(100) DEFAULT NULL")
                cursor = get_buffered_cursor(connection)
                sql = """
                    INSERT INTO matches (title, game, mode, max_participants, start_date, room_id, room_pass, status)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """
                room_pass = encrypt_room_password(payload.get('room_pass'))
                cursor.execute(sql, (
                    payload['title'],
                    payload['game'],
                    payload['mode'],
                    payload['max_participants'],
                    payload['start_date'],
                    payload.get('room_id'),
                    room_pass,
                    payload['status'],
                ))
                connection.commit()
                return redirect(url_for('matches'))
            except Error as e:
                print(f"Database Error: {e}")
                error_message = "Failed to create match."
            finally:
                if cursor:
                    cursor.close()
                connection.close()

    return render_template('create_match.html', error_message=error_message)

@app.route('/admin/create-tournament', methods=['GET', 'POST'])
@login_required
@admin_required
def create_tournament():
    error_message = None
    if request.method == 'POST':
        title = request.form.get('title')
        game = request.form.get('game')
        mode = request.form.get('mode', 'solo').strip() or 'solo'
        round_schedule = build_bracket_plan(request.form)
        max_teams = calculate_tournament_max_teams(mode, first_bracket_match_count(round_schedule))
        start_date = request.form.get('start_date')

        connection = get_db_connection()
        if connection:
            cursor = None
            try:
                ensure_column(connection, 'tournaments', 'mode', "mode ENUM('solo','duo','squad') NOT NULL DEFAULT 'solo'")
                ensure_column(connection, 'tournaments', 'bracket_config', 'bracket_config TEXT DEFAULT NULL')
                bracket_plan = build_bracket_plan(request.form)
                cursor = get_buffered_cursor(connection)
                sql = """
                    INSERT INTO tournaments (title, game, mode, max_teams, start_date, status, bracket_config)
                    VALUES (%s, %s, %s, %s, %s, 'Upcoming', %s)
                """
                cursor.execute(sql, (title, game, mode, max_teams, start_date, serialize_bracket_config(bracket_plan)))
                tournament_id = cursor.lastrowid
                sync_tournament_round_matches(
                    connection,
                    tournament_id,
                    title,
                    game,
                    mode,
                    serialize_bracket_config(bracket_plan),
                )
                connection.commit()
                return redirect(url_for('tournaments'))
            except Error as e:
                print(f"Database Error: {e}")
                error_message = "Failed to create tournament."
            finally:
                if cursor:
                    cursor.close()
                connection.close()

    return render_template('create_tournament.html', error_message=error_message, bracket_context=build_bracket_form_context(), bracket_templates=load_bracket_templates())

@app.route('/admin/edit-tournament/<int:tournament_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_tournament(tournament_id):
    connection = get_db_connection()
    if not connection:
        return render_template('edit_tournament.html', tournament={'id': tournament_id}, error_message='Database Connection Error'), 500

    error_message = None

    # POST logic (Update)
    if request.method == 'POST':
        title = request.form.get('title')
        game = request.form.get('game')
        mode = request.form.get('mode', 'solo').strip() or 'solo'
        round_schedule = build_bracket_plan(request.form)
        max_teams = calculate_tournament_max_teams(mode, first_bracket_match_count(round_schedule))
        start_date = request.form.get('start_date')
        status = request.form.get('status')

        try:
            cursor = get_buffered_cursor(connection, dictionary=True)
            cursor.execute("SELECT start_date, status FROM tournaments WHERE id = %s", (tournament_id,))
            current = safe_fetchone(cursor) or {}
            if event_phase(current) == 'ongoing':
                cursor.close()
                cursor = get_buffered_cursor(connection)
                return redirect(url_for('events', tab='tournaments', tournament_id=tournament_id))
            if event_phase(current) == 'finished':
                error_message = "This tournament is finished. Upload results instead of editing event details."
            else:
                cursor.close()
                ensure_column(connection, 'tournaments', 'mode', "mode ENUM('solo','duo','squad') NOT NULL DEFAULT 'solo'")
                ensure_column(connection, 'tournaments', 'bracket_config', 'bracket_config TEXT DEFAULT NULL')
                bracket_plan = build_bracket_plan(request.form)
                cursor = get_buffered_cursor(connection)
                sql = """
                    UPDATE tournaments 
                    SET title = %s, game = %s, mode = %s, max_teams = %s, 
                        start_date = %s, status = %s, bracket_config = %s
                    WHERE id = %s
                """
                cursor.execute(sql, (title, game, mode, max_teams, start_date, status, serialize_bracket_config(bracket_plan), tournament_id))
                sync_tournament_round_matches(
                    connection,
                    tournament_id,
                    title,
                    game,
                    mode,
                    serialize_bracket_config(bracket_plan),
                )
                connection.commit()
                return redirect(url_for('events', tab='tournaments', tournament_id=tournament_id))
        except Error as e:
            print(f"Database Error: {e}")
            error_message = "Failed to update tournament."
        finally:
            cursor.close()
            connection.close()

        tournament = {
            'id': tournament_id,
            'title': request.form.get('title', ''),
            'game': request.form.get('game', ''),
            'mode': request.form.get('mode', 'solo'),
            'max_teams': request.form.get('max_teams', ''),
            'start_date': request.form.get('start_date', ''),
            'status': request.form.get('status', 'Upcoming'),
        }
        return render_template('edit_tournament.html', tournament=tournament, error_message=error_message, bracket_context=build_bracket_form_context(), bracket_templates=load_bracket_templates())

    # GET logic (Read)
    try:
        cursor = get_buffered_cursor(connection, dictionary=True)
        cursor.execute("SELECT * FROM tournaments WHERE id = %s", (tournament_id,))
        tournament = safe_fetchone(cursor)

        if not tournament:
            return render_template('edit_tournament.html', tournament={'id': tournament_id}, error_message='Tournament not found'), 404

        if tournament.get('start_date'):
            tournament['start_date'] = format_datetime_for_input(tournament['start_date'])
        tournament['bracket_plan'] = parse_bracket_config(tournament.get('bracket_config'))

        return render_template('edit_tournament.html', tournament=tournament, bracket_context=build_bracket_form_context(tournament.get('bracket_config')), bracket_templates=load_bracket_templates())
    except Error as e:
        print(f"Database Error: {e}")
        return render_template('edit_tournament.html', tournament={'id': tournament_id}, error_message='Error loading tournament details'), 500
    finally:
        cursor.close()
        connection.close()

@app.route('/admin/edit-match/<int:match_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_match(match_id):
    """Handles editing a specific match record."""
    connection = get_db_connection()
    if not connection:
        return render_template('edit_match.html', match={'id': match_id}, error_message='Database Connection Error'), 500

    error_message = None

    # GET request: Fetch the existing match details
    if request.method == 'GET':
        cursor = None
        try:
            cursor = get_buffered_cursor(connection, dictionary=True)
            cursor.execute("SELECT * FROM matches WHERE id = %s", (match_id,))
            match = safe_fetchone(cursor)

            if not match:
                return render_template('edit_match.html', match={'id': match_id}, error_message='Match not found'), 404

            decrypt_event_credentials(match)

            sync_match_statuses(connection)
            refresh_match_statuses(connection, [match])

            if match.get('start_date'):
                match['start_date'] = format_datetime_for_input(match['start_date'])

            return render_template('edit_match.html', match=match, error_message=error_message)

        except Error as e:
            print(f"Database Error during GET: {e}")
            return render_template('edit_match.html', match={'id': match_id}, error_message='Error loading match details'), 500
        finally:
            if cursor:
                cursor.close()
            connection.close()

    # POST request: Update the match details
    if request.method == 'POST':
        cursor = None
        try:
            cursor = get_buffered_cursor(connection, dictionary=True)
            cursor.execute("SELECT start_date, status FROM matches WHERE id = %s", (match_id,))
            current = safe_fetchone(cursor) or {}
            refresh_match_status(current)
            current_phase = current.get('phase') or event_phase(current)
            if current_phase == 'ongoing':
                try:
                    room_payload = validate_room_credentials_payload(request.form)
                except ValueError as error:
                    error_message = str(error)
                else:
                    room_id = room_payload.get('room_id')
                    room_pass = encrypt_room_password(room_payload.get('room_pass'))
                    cursor.close()
                    cursor = get_buffered_cursor(connection)
                    cursor.execute("UPDATE matches SET room_id = %s, room_pass = %s WHERE id = %s", (room_id, room_pass, match_id))
                    connection.commit()
                    return redirect(url_for('matches'))
            elif current_phase == 'finished':
                error_message = "This match is finished. Upload results instead of editing event details."
            else:
                try:
                    payload = validate_match_payload(request.form)
                except ValueError as error:
                    error_message = str(error)
                else:
                    cursor.close()

                    ensure_column(connection, 'matches', 'room_id', "room_id VARCHAR(100) DEFAULT NULL")
                    ensure_column(connection, 'matches', 'room_pass', "room_pass VARCHAR(100) DEFAULT NULL")
                    
                    sql = """
                        UPDATE matches 
                        SET title = %s, game = %s, mode = %s, max_participants = %s, 
                            start_date = %s, room_id = %s, room_pass = %s, status = %s
                        WHERE id = %s
                    """
                    room_pass = encrypt_room_password(payload.get('room_pass'))
                    cursor = get_buffered_cursor(connection)
                    cursor.execute(sql, (
                        payload['title'],
                        payload['game'],
                        payload['mode'],
                        payload['max_participants'],
                        payload['start_date'],
                        payload.get('room_id'),
                        room_pass,
                        payload['status'],
                        match_id,
                    ))
                    connection.commit()
                    return redirect(url_for('matches'))
        except Error as e:
            print(f"Database Error during POST: {e}")
            error_message = "Failed to update match."
        finally:
            if cursor:
                cursor.close()
            connection.close()

        match = {
            'id': match_id,
            'title': request.form.get('title', ''),
            'game': request.form.get('game', ''),
            'mode': request.form.get('mode', 'solo'),
            'max_participants': request.form.get('max_participants', ''),
            'start_date': request.form.get('start_date', ''),
            'status': request.form.get('status', 'Upcoming'),
            'room_id': request.form.get('room_id', ''),
            'room_pass': request.form.get('room_pass', ''),
            'phase': current_phase if 'current_phase' in locals() else 'upcoming',
        }
        status_code = 400 if error_message else 200
        return render_template('edit_match.html', match=match, error_message=error_message), status_code

    return render_template('edit_match.html', match={'id': match_id}, error_message='Error processing request'), 500

@app.route('/admin/delete-match/<int:match_id>', methods=['POST'])
@login_required
@admin_required
def delete_match(match_id):
    return render_template('admin.html', error_message='You do not have permission to delete matches.'), 403

@app.route('/admin/support')
@login_required
@admin_required
def admin_support():
    connection = get_db_connection()
    tickets = []

    if connection:
        cursor = None
        try:
            cursor = get_buffered_cursor(connection, dictionary=True)
            cursor.execute(f"""
                SELECT st.id, st.subject, st.status, st.reported_at, u.username, st.description
                FROM support_tickets st
                JOIN users u ON st.user_id = u.id
                ORDER BY st.reported_at DESC
                LIMIT {MAX_LIST_ITEMS}
            """)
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

    return render_template('admin_support.html', tickets=tickets)

@app.route('/admin/support/<int:ticket_id>/reply', methods=['POST'])
@login_required
@admin_required
def reply_to_support_ticket(ticket_id):
    message = request.form.get('message', '').strip()
    if not message:
        return render_template('admin_support.html', tickets=[], error_message='Reply message is required.'), 400

    connection = get_db_connection()
    if not connection:
        return render_template('admin_support.html', tickets=[], error_message='Database connection failed.'), 500

    cursor = None
    try:
        cursor = get_buffered_cursor(connection)
        cursor.execute("""
            INSERT INTO support_ticket_replies (ticket_id, user_id, message)
            VALUES (%s, %s, %s)
        """, (ticket_id, session['user_id'], message))
        cursor.execute("""
            UPDATE support_tickets
            SET status = 'In Progress'
            WHERE id = %s
        """, (ticket_id,))
        connection.commit()
        return redirect(url_for('admin_support'))
    except Error as e:
        print(f"Error replying to ticket: {e}")
        return render_template('admin_support.html', tickets=[], error_message='Failed to save reply.'), 500
    finally:
        if cursor:
            cursor.close()
        connection.close()

@app.route('/admin/redeem-codes', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_redeem_codes():
    connection = get_db_connection()
    if not connection:
        return render_template('admin_redeem_codes.html', vouchers=[], error_message='Database connection failure.'), 500

    cursor = None
    error_message = None
    success_message = None
    vouchers = []

    try:
        ensure_user_coins_column(connection)
        ensure_redeem_voucher_table(connection)
        cursor = get_buffered_cursor(connection, dictionary=True)

        if request.method == 'POST':
            label = request.form.get('label', '').strip()
            code = request.form.get('code', '').strip()
            coins_cost_raw = request.form.get('coins_cost', '').strip()
            quantity_raw = request.form.get('quantity', '1').strip()

            if not label or not code or not coins_cost_raw:
                error_message = 'Label, code, and coins cost are required.'
            else:
                try:
                    coins_cost = float(coins_cost_raw)
                    quantity = max(1, int(quantity_raw))
                except ValueError:
                    error_message = 'Enter a valid coins cost and quantity.'
                else:
                    for index in range(quantity):
                        insert_code = code if quantity == 1 else f"{code}-{index + 1}"
                        cursor.execute(
                            "INSERT INTO redeem_vouchers (label, code, coins_cost) VALUES (%s, %s, %s)",
                            (label, insert_code, coins_cost),
                        )
                    if hasattr(connection, 'commit'):
                        connection.commit()
                    success_message = f'Added {quantity} voucher code(s) for {label}.'

        cursor.execute("""
            SELECT rv.id, rv.label, rv.code, rv.coins_cost, rv.status, rv.user_id, u.username, rv.redeemed_at, rv.created_at
            FROM redeem_vouchers rv
            LEFT JOIN users u ON u.id = rv.user_id
            ORDER BY rv.status ASC, rv.coins_cost ASC, rv.id DESC
        """)
        vouchers = safe_fetchall(cursor)
    except Error as e:
        print(f"Error managing redeem codes: {e}")
        error_message = 'Unable to load redeem codes right now.'
    finally:
        if cursor:
            cursor.close()
        connection.close()

    return render_template(
        'admin_redeem_codes.html',
        vouchers=vouchers,
        error_message=error_message,
        success_message=success_message,
    )

@app.route('/uploads/results/<path:filename>')
@login_required
def result_upload(filename):
    """Serve stored result screenshots only to authenticated users."""
    return send_from_directory(app.config['RESULT_UPLOAD_FOLDER'], filename)

@app.route('/admin/results/participants', methods=['GET'])
@login_required
@admin_required
def refresh_result_participants():
    event_type = (request.args.get('event_type') or '').strip()
    event_id = (request.args.get('event_id') or '').strip()
    if event_type not in ('match', 'tournament') or not event_id.isdigit():
        return jsonify({'error': 'Invalid event type or event ID.'}), 400

    connection = get_db_connection()
    if not connection:
        return jsonify({'error': 'Database connection failed.'}), 500

    cursor = None
    try:
        cursor = get_buffered_cursor(connection, dictionary=True)
        participants = result_participants_for_event(cursor, event_type, int(event_id))
        return jsonify({'participants': participants})
    finally:
        if cursor:
            cursor.close()
        connection.close()
