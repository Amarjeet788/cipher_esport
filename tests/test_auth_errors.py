import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import app as app_module


class FakeCursor:
    def __init__(self, user=None):
        self.user = user
        self.last_sql = ""
        self.last_params = None

    def execute(self, sql, params=None):
        self.last_sql = sql
        self.last_params = params

    def fetchone(self):
        if "SELECT * FROM users WHERE email = %s" in self.last_sql:
            return self.user
        if "SELECT id FROM users WHERE email = %s" in self.last_sql:
            return self.user
        return None

    def fetchall(self):
        return []

    def close(self):
        pass


class FakeConnection:
    def __init__(self, user=None):
        self.cursor_obj = FakeCursor(user)

    def cursor(self, dictionary=True):
        return self.cursor_obj

    def close(self):
        pass


def test_login_shows_error_message_on_same_page(monkeypatch):
    monkeypatch.setattr(app_module, "get_db_connection", lambda: FakeConnection(user=None))
    app_module.app.config["TESTING"] = True

    with app_module.app.test_client() as client:
        response = client.post(
            "/login",
            data={"email": "wrong@example.com", "password": "badpass"},
            follow_redirects=False,
        )

    assert response.status_code == 200
    assert b"Invalid email or password." in response.data
    assert b"Welcome Back" in response.data


def test_register_shows_error_message_on_same_page(monkeypatch):
    monkeypatch.setattr(app_module, "get_db_connection", lambda: FakeConnection(user={"id": 1}))
    app_module.app.config["TESTING"] = True

    with app_module.app.test_client() as client:
        response = client.post(
            "/register",
            data={"username": "tester", "email": "taken@example.com", "password": "secret"},
            follow_redirects=False,
        )

    assert response.status_code == 200
    assert b"Email already registered." in response.data
    assert b"Join the Battle" in response.data
