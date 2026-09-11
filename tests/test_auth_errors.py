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


def test_register_route_is_removed():
    app_module.app.config["TESTING"] = True

    with app_module.app.test_client() as client:
        response = client.get("/register")

    assert response.status_code == 404


def test_login_page_shows_google_sign_in_button():
    app_module.app.config["TESTING"] = True

    with app_module.app.test_client() as client:
        response = client.get("/login")

    assert response.status_code == 200
    assert b"Continue with Google" in response.data


def test_player_guides_are_public_and_linked():
    app_module.app.config["TESTING"] = True

    with app_module.app.test_client() as client:
        response = client.get("/guides")

    assert response.status_code == 200
    assert b"Player Guides" in response.data
    assert b"team-formation-free-fire" in response.data
    assert b"team-formation-pubg" in response.data


def test_game_guide_contains_original_practical_content():
    app_module.app.config["TESTING"] = True

    with app_module.app.test_client() as client:
        response = client.get("/guides/team-formation-pubg")

    assert response.status_code == 200
    assert b"four-player role map" in response.data
    assert b"smokes and cover" in response.data


def test_terms_of_service_page_is_public_and_linked():
    app_module.app.config["TESTING"] = True

    with app_module.app.test_client() as client:
        response = client.get("/terms-of-service")

    assert response.status_code == 200
    assert b"Terms of Service" in response.data
    assert b"Use of the platform" in response.data

    home_response = client.get("/")
    assert b"/terms-of-service" in home_response.data


def test_unknown_player_guide_returns_not_found():
    app_module.app.config["TESTING"] = True

    with app_module.app.test_client() as client:
        response = client.get("/guides/not-a-real-guide")

    assert response.status_code == 404
