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


def test_login_page_uses_google_sign_in_only():
    app_module.app.config["TESTING"] = True

    with app_module.app.test_client() as client:
        response = client.get("/login")

    assert response.status_code == 200
    assert b"Continue with Google" in response.data
    assert b'type="email"' not in response.data
    assert b'type="password"' not in response.data


def test_register_page_uses_google_sign_in_only():
    app_module.app.config["TESTING"] = True

    with app_module.app.test_client() as client:
        response = client.get("/register")

    assert response.status_code == 200
    assert b"Sign up with Google" in response.data
    assert b'type="email"' not in response.data
    assert b'type="password"' not in response.data


def test_login_page_shows_google_sign_in_button():
    app_module.app.config["TESTING"] = True

    with app_module.app.test_client() as client:
        response = client.get("/login")

    assert response.status_code == 200
    assert b"Continue with Google" in response.data
