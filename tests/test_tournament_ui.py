import app as app_module


def test_tournament_page_shows_registered_and_allowed_teams(monkeypatch):
    class FakeCursor:
        def __init__(self):
            self.executed_sql = []

        def execute(self, sql, params=None):
            self.executed_sql.append((sql, params))

        def fetchone(self):
            if self.executed_sql and "SELECT * FROM tournaments" in self.executed_sql[-1][0]:
                return {
                    "id": 1,
                    "title": "Weekend Cup",
                    "game": "PUBG",
                    "mode": "squad",
                    "entry_fee": 10.0,
                    "max_teams": 16,
                    "start_date": "2026-07-30 20:00:00",
                    "status": "Upcoming",
                    "room_id": None,
                    "room_pass": None,
                }
            if self.executed_sql and "SELECT id FROM tournament_registrations" in self.executed_sql[-1][0]:
                return None
            return None

        def fetchall(self):
            if self.executed_sql and "SELECT t.team_name" in self.executed_sql[-1][0]:
                return [
                    {"team_name": "Alpha"},
                    {"team_name": "Beta"},
                    {"team_name": "Gamma"},
                    {"team_name": "Delta"},
                    {"team_name": "Epsilon"},
                ]
            return []

        def close(self):
            pass

    class FakeConnection:
        def __init__(self):
            self.cursor_obj = FakeCursor()

        def cursor(self, dictionary=True):
            return self.cursor_obj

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
    assert b"Registered Teams:" in response.data
    assert b"5/16" in response.data
