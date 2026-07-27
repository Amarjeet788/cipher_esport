import app as app_module


def test_profile_link_is_available_in_main_nav_for_authenticated_user(monkeypatch):
    class FakeCursor:
        def __init__(self):
            self.executed_sql = []

        def execute(self, sql, params=None):
            self.executed_sql.append((sql, params))

        def fetchall(self):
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
        response = client.get("/dashboard")

    assert response.status_code == 200
    assert b'href="/profile"' in response.data


def test_admin_page_contains_admin_support_link(monkeypatch):
    class FakeCursor:
        def __init__(self):
            self.executed_sql = []

        def execute(self, sql, params=None):
            self.executed_sql.append((sql, params))

        def fetchall(self):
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
    assert b'href="/admin/support"' in response.data


def test_admin_support_page_loads_for_authenticated_user(monkeypatch):
    class FakeCursor:
        def __init__(self):
            self.executed_sql = []

        def execute(self, sql, params=None):
            self.executed_sql.append((sql, params))

        def fetchall(self):
            return [{"id": 1, "subject": "Login issue", "status": "Open", "reported_at": "2026-07-27 10:00:00", "username": "tester"}]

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
        response = client.get("/admin/support")

    assert response.status_code == 200
    assert b"Support Tickets" in response.data
