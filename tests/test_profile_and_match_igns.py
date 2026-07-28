import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import app as app_module


class FakeCursor:
    def __init__(self):
        self.executed_sql = []
        self._user = {"id": 1, "username": "tester", "email": "tester@example.com", "created_at": "2026-01-01"}

    def execute(self, sql, params=None):
        self.executed_sql.append((sql, params))

    def fetchone(self):
        if self.executed_sql and self.executed_sql[-1][0].startswith("SELECT * FROM matches"):
            return {
                "id": 1,
                "title": "Weekend Solo Clash",
                "game": "FreeFire",
                "mode": "solo",
                "entry_fee": 0.0,
                "max_participants": 50,
                "start_date": "2026-07-25 20:00:00",
                "status": "Upcoming",
            }
        if self.executed_sql and "FROM users" in self.executed_sql[-1][0]:
            return {**self._user, "freefire_ign": "FreeFireOne", "pubg_ign": "PubgOne"}
        return {"id": 1, "is_admin": False}

    def fetchall(self):
        return []

    def close(self):
        pass


class FakeConnection:
    def __init__(self):
        self.cursor_obj = FakeCursor()
        self.committed = False

    def cursor(self, dictionary=True):
        return self.cursor_obj

    def commit(self):
        self.committed = True

    def close(self):
        pass


def test_match_registration_prefills_saved_ign_for_matching_game(monkeypatch):
    fake_connection = FakeConnection()
    monkeypatch.setattr(app_module, "get_db_connection", lambda: fake_connection)
    app_module.app.config["TESTING"] = True

    with app_module.app.test_client() as client:
        with client.session_transaction() as session:
            session["user_id"] = 1
            session["username"] = "tester"
        response = client.get("/match/1")

    assert response.status_code == 200
    assert b'value="FreeFireOne"' in response.data


def test_profile_updates_saved_igns(monkeypatch):
    fake_connection = FakeConnection()
    monkeypatch.setattr(app_module, "get_db_connection", lambda: fake_connection)
    app_module.app.config["TESTING"] = True

    with app_module.app.test_client() as client:
        with client.session_transaction() as session:
            session["user_id"] = 1
            session["username"] = "tester"
        response = client.post(
            "/profile",
            data={"freefire_ign": "NewFreeFire", "pubg_ign": "NewPubg"},
            follow_redirects=False,
        )

    assert response.status_code == 302
    assert fake_connection.committed is True
