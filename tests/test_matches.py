import app as app_module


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
    assert b"Registered Teams" in response.data
    assert b"0 / 16" in response.data


def test_tournament_details_hide_registration_after_user_registers(monkeypatch):
    class FakeCursor:
        def __init__(self):
            self.executed_sql = []

        def execute(self, sql, params=None):
            self.executed_sql.append((sql, params))

        def fetchone(self):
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
            if self._duplicate_tournament:
                return {"id": 1}
            return None

        def fetchall(self):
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
            data={"team_id": "1"},
            follow_redirects=False,
        )

    assert response.status_code == 400
    assert b"already registered" in response.data.lower()
