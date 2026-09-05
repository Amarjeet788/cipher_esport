import app as app_module
import datetime


def test_event_phase_uses_match_status_windows():
    start = datetime.datetime(2026, 7, 31, 12, 0)

    assert app_module.event_phase({"start_date": start}, start - datetime.timedelta(minutes=15, seconds=1)) == "upcoming"
    assert app_module.event_phase({"start_date": start}, start - datetime.timedelta(minutes=15)) == "ongoing"
    assert app_module.event_phase({"start_date": start}, start + datetime.timedelta(minutes=30)) == "ongoing"
    assert app_module.event_phase({"start_date": start}, start + datetime.timedelta(minutes=30, seconds=1)) == "finished"


def test_refresh_match_status_updates_fetched_match():
    start = datetime.datetime(2026, 7, 31, 12, 0)
    match = {"start_date": start, "status": "Upcoming"}

    result = app_module.refresh_match_status(match, start + datetime.timedelta(minutes=31))

    assert result is match
    assert match["phase"] == "finished"
    assert match["status"] == "Finished"


def test_match_listing_route(monkeypatch):
    class FakeCursor:
        def __init__(self):
            self.executed_sql = None

        def execute(self, sql, params=None):
            self.executed_sql = sql

        def fetchall(self):
            return [{
                "id": 1,
                "title": "Weekend Solo Clash",
                "game": "FreeFire",
                "mode": "solo",
                "entry_fee": 0.0,
                "max_participants": 50,
                "start_date": "2026-07-25 20:00:00",
                "status": "Upcoming"
            }]

        def close(self):
            pass

    class FakeConnection:
        def cursor(self, dictionary=True):
            return FakeCursor()

        def close(self):
            pass

    monkeypatch.setattr(app_module, "get_db_connection", lambda: FakeConnection())
    app_module.app.config["TESTING"] = True

    with app_module.app.test_client() as client:
        with client.session_transaction() as session:
            session["user_id"] = 1
            session["username"] = "tester"
        response = client.get("/match")

    assert response.status_code == 200
    assert b"All Matches" in response.data


def test_match_listing_paginates_upcoming_matches(monkeypatch):
    class FakeCursor:
        def __init__(self):
            self.executed_sql = []

        def execute(self, sql, params=None):
            self.executed_sql.append((sql, params))

        def fetchall(self):
            future_dates = [f"2026-08-{day:02d} 20:00:00" for day in range(11, 23)]
            return [{
                "id": index,
                "title": f"Upcoming Match {index}",
                "game": "FreeFire",
                "mode": "solo",
                "max_participants": 50,
                "start_date": future_dates[index - 1],
                "status": "Upcoming",
            } for index in range(1, 13)]

        def fetchone(self):
            return {"registered_count": 0}

        def close(self):
            pass

    class FakeConnection:
        def cursor(self, dictionary=True):
            return FakeCursor()

        def close(self):
            pass

    monkeypatch.setattr(app_module, "get_db_connection", lambda: FakeConnection())
    app_module.app.config["TESTING"] = True

    with app_module.app.test_client() as client:
        with client.session_transaction() as session:
            session["user_id"] = 1
            session["username"] = "tester"
        response = client.get("/match?tab=matches-upcoming&upcoming_page=2")

    assert response.status_code == 200
    assert b"Page 2" in response.data
    assert b"Upcoming Match 11" in response.data
    assert b"Upcoming Match 10" not in response.data


def test_admin_gate_accepts_real_admin_even_when_session_flag_is_false(monkeypatch):
    class FakeCursor:
        def __init__(self):
            self.executed_sql = []

        def execute(self, sql, params=None):
            self.executed_sql.append((sql, params))

        def fetchone(self):
            return {"is_admin": True}

        def close(self):
            pass

    class FakeConnection:
        def cursor(self, dictionary=True):
            return FakeCursor()

        def close(self):
            pass

    monkeypatch.setattr(app_module, "get_db_connection", lambda: FakeConnection())
    app_module.app.config["TESTING"] = True

    wrapped = app_module.admin_required(lambda: 'OK')
    with app_module.app.test_request_context('/debug-admin-check'):
        app_module.session['user_id'] = 42
        app_module.session['is_admin'] = False
        assert wrapped() == 'OK'


def test_tournament_listing_shows_registered_count(monkeypatch):
    class FakeCursor:
        def __init__(self):
            self.executed_sql = None

        def execute(self, sql, params=None):
            self.executed_sql = sql

        def fetchall(self):
            return [{
                "id": 1,
                "title": "Summer Cup",
                "game": "FreeFire",
                "entry_fee": 0.0,
                "max_teams": 16,
                "start_date": "2026-07-25 20:00:00",
                "status": "Upcoming",
                "registered_count": 0,
            }]

        def close(self):
            pass

    class FakeConnection:
        def cursor(self, dictionary=True):
            return FakeCursor()

        def close(self):
            pass

    monkeypatch.setattr(app_module, "get_db_connection", lambda: FakeConnection())
    app_module.app.config["TESTING"] = True

    with app_module.app.test_client() as client:
        response = client.get("/tournaments")

    assert response.status_code == 200
    assert b"slots available" in response.data
    assert b">0</strong><span>/ 16 slots available</span>" in response.data


def test_tournament_details_hide_registration_after_user_registers(monkeypatch):
    class FakeCursor:
        def __init__(self):
            self.executed_sql = []

        def execute(self, sql, params=None):
            self.executed_sql.append((sql, params))

        def fetchone(self):
            if self.executed_sql and "SELECT * FROM tournaments" in self.executed_sql[-1][0]:
                return {
                    "id": 1,
                    "title": "Summer Cup",
                    "game": "PUBG",
                    "mode": "squad",
                    "max_teams": 16,
                    "start_date": "2026-07-25 20:00:00",
                    "status": "Finished",
                    "bracket_config": None,
                }
            if self.executed_sql and "SELECT tr.id FROM tournament_registrations" in self.executed_sql[-1][0]:
                return {"id": 1}
            return {"id": 1}

        def fetchall(self):
            return []

        def close(self):
            pass

    class FakeConnection:
        def cursor(self, dictionary=True):
            return FakeCursor()

        def close(self):
            pass

    monkeypatch.setattr(app_module, "get_db_connection", lambda: FakeConnection())
    app_module.app.config["TESTING"] = True

    with app_module.app.test_client() as client:
        with client.session_transaction() as session:
            session["user_id"] = 1
            session["username"] = "tester"
        response = client.get("/tournament/1")

    assert response.status_code == 200
    assert b"Register Team" not in response.data
    assert b"already registered" in response.data.lower()


def test_match_detail_route(monkeypatch):
    class FakeCursor:
        def __init__(self):
            self.executed_sql = None

        def execute(self, sql, params=None):
            self.executed_sql = sql
            if "FROM matches" in sql:
                return None

        def fetchone(self):
            return {
                "id": 1,
                "title": "Weekend Solo Clash",
                "game": "FreeFire",
                "mode": "solo",
                "entry_fee": 0.0,
                "max_participants": 50,
                "start_date": "2026-07-25 20:00:00",
                "status": "Upcoming"
            }

        def fetchall(self):
            return []

        def close(self):
            pass

    class FakeConnection:
        def cursor(self, dictionary=True):
            return FakeCursor()

        def close(self):
            pass

    monkeypatch.setattr(app_module, "get_db_connection", lambda: FakeConnection())
    app_module.app.config["TESTING"] = True

    with app_module.app.test_client() as client:
        with client.session_transaction() as session:
            session["user_id"] = 1
            session["username"] = "tester"
        response = client.get("/match/1")

    assert response.status_code == 200
    assert b"Weekend Solo Clash" in response.data
    assert b"Registered Entries" in response.data
    assert b"0 / 50" in response.data


def test_match_details_hide_registration_after_user_registers(monkeypatch):
    class FakeCursor:
        def __init__(self):
            self.executed_sql = []

        def execute(self, sql, params=None):
            self.executed_sql.append((sql, params))

        def fetchone(self):
            if self.executed_sql and "SELECT * FROM matches" in self.executed_sql[-1][0]:
                return {
                    "id": 1,
                    "title": "Weekend Solo Clash",
                    "game": "FreeFire",
                    "mode": "solo",
                    "max_participants": 50,
                    "start_date": "2026-07-25 20:00:00",
                    "status": "Finished",
                }
            return {"id": 1}

        def fetchall(self):
            if self.executed_sql and "FROM match_registrations AS r" in self.executed_sql[-1][0]:
                return [{"user_id": 1, "player_ign": "Tester", "player_slot": 1}]
            return []

        def close(self):
            pass

    class FakeConnection:
        def cursor(self, dictionary=True):
            return FakeCursor()

        def close(self):
            pass

    monkeypatch.setattr(app_module, "get_db_connection", lambda: FakeConnection())
    app_module.app.config["TESTING"] = True

    with app_module.app.test_client() as client:
        with client.session_transaction() as session:
            session["user_id"] = 1
            session["username"] = "tester"
        response = client.get("/match/1")

    assert response.status_code == 200
    assert b"Register for this match" not in response.data
    assert b"already registered" in response.data.lower()


def test_duplicate_match_registration_is_blocked(monkeypatch):
    class FakeCursor:
        def __init__(self):
            self.executed_sql = []
            self._duplicate_match = False

        def execute(self, sql, params=None):
            self.executed_sql.append((sql, params))
            if "SELECT * FROM matches WHERE id = %s" in sql:
                return None
            if "SELECT id FROM match_registrations" in sql:
                self._duplicate_match = True
                return None

        def fetchone(self):
            if self._duplicate_match:
                return {"id": 1}
            return {"id": 1, "title": "Weekend Solo Clash", "mode": "solo"}

        def fetchall(self):
            return []

        def close(self):
            pass

    class FakeConnection:
        def __init__(self):
            self.committed = False

        def cursor(self, dictionary=True):
            return FakeCursor()

        def commit(self):
            self.committed = True

        def close(self):
            pass

    monkeypatch.setattr(app_module, "get_db_connection", lambda: FakeConnection())
    app_module.app.config["TESTING"] = True

    with app_module.app.test_client() as client:
        with client.session_transaction() as session:
            session["user_id"] = 1
            session["username"] = "tester"

        response = client.post(
            "/match/1",
            data={"player_ign": "Hero"},
            follow_redirects=False,
        )

    assert response.status_code == 400
    assert b"already registered" in response.data.lower()


def test_duplicate_match_ign_registration_shows_error(monkeypatch):
    class FakeCursor:
        def __init__(self):
            self.executed_sql = []
            self._match_loaded = False
            self._duplicate_check = False

        def execute(self, sql, params=None):
            self.executed_sql.append((sql, params))
            if "SELECT * FROM matches WHERE id = %s" in sql:
                self._match_loaded = True
            if "SELECT id FROM match_registrations" in sql and self._match_loaded:
                self._duplicate_check = True

        def fetchone(self):
            if self._duplicate_check:
                return None
            return {
                "id": 1,
                "title": "Weekend Solo Clash",
                "game": "FreeFire",
                "mode": "solo",
                "entry_fee": 0.0,
                "max_participants": 50,
                "start_date": "2027-07-25 20:00:00",
                "status": "Upcoming"
            }

        def fetchall(self):
            return []

        def close(self):
            pass

    class FakeConnection:
        def cursor(self, dictionary=True):
            return FakeCursor()

        def close(self):
            pass

    monkeypatch.setattr(app_module, "get_db_connection", lambda: FakeConnection())
    monkeypatch.setattr(app_module, "update_user_ign", lambda connection, user_id, game, ign_value: False)
    app_module.app.config["TESTING"] = True

    with app_module.app.test_client() as client:
        with client.session_transaction() as session:
            session["user_id"] = 1
            session["username"] = "tester"

        response = client.post(
            "/match/1",
            data={"player_ign": "Hero"},
            follow_redirects=False,
        )

    assert response.status_code == 400
    assert b"That in-game name is already in use for this game." in response.data


def test_duplicate_tournament_registration_is_blocked(monkeypatch):
    class FakeCursor:
        def __init__(self):
            self.executed_sql = []
            self._duplicate_tournament = False

        def execute(self, sql, params=None):
            self.executed_sql.append((sql, params))
            if "SELECT id, team_name FROM teams" in sql:
                return None
            if "SELECT id FROM tournament_registrations" in sql:
                self._duplicate_tournament = True
                return None

        def fetchone(self):
            if self.executed_sql and "SELECT id, game, mode, start_date, status, bracket_config FROM tournaments" in self.executed_sql[-1][0]:
                return {
                    "id": 1,
                    "game": "PUBG",
                    "mode": "squad",
                    "start_date": "2026-12-25 20:00:00",
                    "status": "Upcoming",
                    "bracket_config": None,
                }
            if self._duplicate_tournament:
                return {"id": 1}
            return None

        def fetchall(self):
            if self.executed_sql and "SELECT id, title, start_date FROM matches" in self.executed_sql[-1][0]:
                return [{"id": 2, "title": "Qualifier", "start_date": "2026-12-25 20:00:00"}]
            if self.executed_sql and "FROM teams t JOIN team_members" in self.executed_sql[-1][0]:
                return [{"id": 1, "team_name": "Alpha"}]
            return [{"id": 1, "team_name": "Alpha"}]

        def close(self):
            pass

    class FakeConnection:
        def __init__(self):
            self.committed = False

        def cursor(self, dictionary=True):
            return FakeCursor()

        def commit(self):
            self.committed = True

        def close(self):
            pass

    monkeypatch.setattr(app_module, "get_db_connection", lambda: FakeConnection())
    app_module.app.config["TESTING"] = True

    with app_module.app.test_client() as client:
        with client.session_transaction() as session:
            session["user_id"] = 1
            session["username"] = "tester"

        response = client.post(
            "/register-team/1",
            data={"team_id": "1", "match_id": "2"},
            follow_redirects=False,
        )

    assert response.status_code == 400
    assert b"already registered" in response.data.lower()


def test_full_tournament_marks_all_round_slots_unavailable(monkeypatch):
    class FakeCursor:
        def __init__(self):
            self.last_sql = ""

        def execute(self, sql, params=None):
            self.last_sql = sql

        def fetchone(self):
            if "SELECT id, game, mode, start_date, status, bracket_config FROM tournaments" in self.last_sql:
                return {
                    "id": 1,
                    "game": "PUBG",
                    "mode": "squad",
                    "max_teams": 1,
                    "start_date": "2026-12-25 20:00:00",
                    "status": "Upcoming",
                    "bracket_config": None,
                }
            if "COUNT(*) AS registered_count" in self.last_sql:
                return {"registered_count": 1}
            return None

        def fetchall(self):
            if "SELECT id, title, start_date FROM matches" in self.last_sql:
                return [
                    {"id": 2, "title": "Qualifier 1", "start_date": "2026-12-25 20:00:00"},
                    {"id": 3, "title": "Qualifier 2", "start_date": "2026-12-25 21:00:00"},
                ]
            return []

        def close(self):
            pass

    class FakeConnection:
        def cursor(self, dictionary=True):
            return FakeCursor()

        def close(self):
            pass

    monkeypatch.setattr(app_module, "get_db_connection", lambda: FakeConnection())
    app_module.app.config["TESTING"] = True

    with app_module.app.test_client() as client:
        with client.session_transaction() as session:
            session["user_id"] = 1
        response = client.get("/register-team/1")

    assert response.status_code == 200
    assert b"All 1 tournament slots are unavailable across the scheduled rounds." in response.data
    assert b'name="match_id"' not in response.data


def test_match_details_show_updated_registration_table_headers(monkeypatch):
    class FakeCursor:
        def __init__(self):
            self.executed_sql = []

        def execute(self, sql, params=None):
            self.executed_sql.append((sql, params))
            if "FROM matches WHERE id = %s" in sql:
                return None
            if "FROM match_registrations" in sql:
                return None
            if "FROM users WHERE id = %s" in sql:
                return None

        def fetchone(self):
            return {
                "id": 1,
                "title": "Weekend Solo Clash",
                "game": "FreeFire",
                "mode": "solo",
                "entry_fee": 0.0,
                "max_participants": 50,
                "start_date": "2026-07-25 20:00:00",
                "status": "Upcoming"
            }

        def fetchall(self):
            return [{"username": "tester", "team_name": None, "player_ign": "Hero", "player_slot": 1}]

        def close(self):
            pass

    class FakeConnection:
        def cursor(self, dictionary=True):
            return FakeCursor()

        def close(self):
            pass

    monkeypatch.setattr(app_module, "get_db_connection", lambda: FakeConnection())
    app_module.app.config["TESTING"] = True

    with app_module.app.test_client() as client:
        with client.session_transaction() as session:
            session["user_id"] = 1
            session["username"] = "tester"
        response = client.get("/match/1")

    assert response.status_code == 200
    assert b"Entry Fee" not in response.data
    assert b"Slot no." in response.data
    assert b"Username" in response.data


def test_admin_dashboard_shows_tournament_mode(monkeypatch):
    class FakeCursor:
        def __init__(self):
            self.executed_sql = []

        def execute(self, sql, params=None):
            self.executed_sql.append((sql, params))

        def fetchall(self):
            if self.executed_sql and "FROM tournaments" in self.executed_sql[-1][0]:
                return [{
                    "id": 1,
                    "title": "Summer Cup",
                    "game": "FreeFire",
                    "mode": "squad",
                    "status": "Upcoming",
                    "start_date": "2026-07-25 20:00:00",
                }]
            return []

        def fetchone(self):
            return {"id": 1, "is_admin": True}

        def close(self):
            pass

    class FakeConnection:
        def cursor(self, dictionary=True):
            return FakeCursor()

        def close(self):
            pass

    monkeypatch.setattr(app_module, "get_db_connection", lambda: FakeConnection())
    app_module.app.config["TESTING"] = True

    with app_module.app.test_client() as client:
        with client.session_transaction() as session:
            session["user_id"] = 1
            session["username"] = "tester"
        response = client.get("/admin")

    assert response.status_code == 200
    assert b"Mode" in response.data
    assert b"Squad" in response.data


def test_match_detail_page_uses_room_countdown_markup(monkeypatch):
    class FakeCursor:
        def __init__(self):
            self.executed_sql = []

        def execute(self, sql, params=None):
            self.executed_sql.append((sql, params))
            if "FROM matches" in sql:
                return None
            if "FROM users" in sql:
                return None

        def fetchone(self):
            return {
                "id": 1,
                "title": "Weekend Solo Clash",
                "game": "FreeFire",
                "mode": "solo",
                "entry_fee": 0.0,
                "max_participants": 50,
                "start_date": "2026-07-25 20:00:00",
                "status": "Upcoming",
                "room_id": "ROOM123",
                "room_pass": "PASS456",
            }

        def fetchall(self):
            return []

        def close(self):
            pass

    class FakeConnection:
        def cursor(self, dictionary=True):
            return FakeCursor()

        def close(self):
            pass

    monkeypatch.setattr(app_module, "get_db_connection", lambda: FakeConnection())
    app_module.app.config["TESTING"] = True

    with app_module.app.test_client() as client:
        with client.session_transaction() as session:
            session["user_id"] = 1
            session["username"] = "tester"
        response = client.get("/match/1")

    assert response.status_code == 200
    assert b'data-start-date="2026-07-25 20:00:00"' in response.data
    assert b'data-has-room="true"' in response.data


def test_create_match_page_does_not_show_room_credentials():
    app_module.app.config["TESTING"] = True

    with app_module.app.test_client() as client:
        with client.session_transaction() as session:
            session["user_id"] = 1
            session["username"] = "tester"
            session["is_admin"] = True
        response = client.get("/admin/create-match")

    assert response.status_code == 200
    assert b'name="room_id"' not in response.data
    assert b'name="room_pass"' not in response.data


def test_edit_match_rejects_invalid_data(monkeypatch):
    class FakeCursor:
        def __init__(self):
            self.executed_sql = []

        def execute(self, sql, params=None):
            self.executed_sql.append((sql, params))

        def fetchone(self):
            return {"start_date": "2026-07-25 20:00:00", "status": "Upcoming"}

        def fetchall(self):
            return []

        def close(self):
            pass

    class FakeConnection:
        def __init__(self):
            self.committed = False

        def cursor(self, dictionary=True):
            return FakeCursor()

        def commit(self):
            self.committed = True

        def close(self):
            pass

    connection = FakeConnection()
    monkeypatch.setattr(app_module, "get_db_connection", lambda: connection)
    app_module.app.config["TESTING"] = True

    with app_module.app.test_client() as client:
        with client.session_transaction() as session:
            session["user_id"] = 1
            session["username"] = "tester"
            session["is_admin"] = True
        response = client.post(
            "/admin/edit-match/1",
            data={
                "title": "",
                "game": "FreeFire",
                "mode": "solo",
                "max_participants": "0",
                "start_date": "2026-07-25T20:00",
                "status": "Upcoming",
            },
            follow_redirects=False,
        )

    assert response.status_code == 400
    assert not connection.committed


def test_admin_cannot_delete_match(monkeypatch):
    class FakeCursor:
        def __init__(self):
            self.executed_sql = []

        def execute(self, sql, params=None):
            self.executed_sql.append((sql, params))

        def close(self):
            pass

    class FakeConnection:
        def __init__(self):
            self.committed = False

        def cursor(self, dictionary=True):
            return FakeCursor()

        def commit(self):
            self.committed = True

        def close(self):
            pass

    connection = FakeConnection()
    monkeypatch.setattr(app_module, "get_db_connection", lambda: connection)
    app_module.app.config["TESTING"] = True

    with app_module.app.test_client() as client:
        with client.session_transaction() as session:
            session["user_id"] = 1
            session["username"] = "tester"
            session["is_admin"] = True
        response = client.post("/admin/delete-match/1", follow_redirects=False)

    assert response.status_code == 403
    assert not connection.committed


def test_ongoing_match_edit_rejects_invalid_room_credentials(monkeypatch):
    class FakeCursor:
        def __init__(self):
            self.executed_sql = []

        def execute(self, sql, params=None):
            self.executed_sql.append((sql, params))

        def fetchone(self):
            return {"start_date": "2026-07-25 20:00:00", "status": "Ongoing"}

        def fetchall(self):
            return []

        def close(self):
            pass

    class FakeConnection:
        def __init__(self):
            self.committed = False

        def cursor(self, dictionary=True):
            return FakeCursor()

        def commit(self):
            self.committed = True

        def close(self):
            pass

    connection = FakeConnection()
    monkeypatch.setattr(app_module, "get_db_connection", lambda: connection)
    app_module.app.config["TESTING"] = True

    with app_module.app.test_client() as client:
        with client.session_transaction() as session:
            session["user_id"] = 1
            session["username"] = "tester"
            session["is_admin"] = True
        response = client.post(
            "/admin/edit-match/1",
            data={
                "room_id": "x" * 101,
                "room_pass": "secret",
            },
            follow_redirects=False,
        )

    assert response.status_code == 400
    assert not connection.committed


def test_bulk_results_upload_accepts_multiple_rows(monkeypatch):
    class FakeCursor:
        def __init__(self):
            self.executed_sql = []
            self._insert_count = 0

        def execute(self, sql, params=None):
            self.executed_sql.append((sql, params))
            if sql.startswith("SELECT id, start_date, status FROM matches"):
                return None
            if "SELECT id, rank_position FROM event_results" in sql:
                return None
            if sql.strip().startswith("INSERT INTO event_results"):
                self._insert_count += 1
                return None

        def fetchone(self):
            return {"id": 1, "start_date": "2026-07-25 20:00:00", "status": "Finished"}

        def fetchall(self):
            return []

        def close(self):
            pass

    class FakeConnection:
        def __init__(self):
            self.committed = False
            self.cursor_obj = FakeCursor()

        def cursor(self, dictionary=True):
            return self.cursor_obj

        def commit(self):
            self.committed = True

        def close(self):
            pass

    connection = FakeConnection()
    monkeypatch.setattr(app_module, "get_db_connection", lambda: connection)
    app_module.app.config["TESTING"] = True

    with app_module.app.test_client() as client:
        with client.session_transaction() as session:
            session["user_id"] = 1
            session["username"] = "tester"
            session["is_admin"] = True
        response = client.post(
            "/admin/results",
            data={
                "event_type": "match",
                "event_id": "1",
                "bulk_results": "1|Alpha|10\n2|Beta|20",
            },
            follow_redirects=False,
        )

    assert response.status_code == 302
    assert connection.cursor_obj._insert_count == 2
