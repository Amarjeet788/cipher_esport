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
        response = client.get("/")

    assert response.status_code == 200
    assert b'href="/profile"' in response.data


def test_notifications_link_is_available_in_main_nav_for_authenticated_user(monkeypatch):
    class FakeCursor:
        def execute(self, sql, params=None):
            pass

        def fetchall(self):
            return []

        def fetchone(self):
            return {"id": 1, "is_admin": False}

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
        response = client.get("/")

    assert response.status_code == 200
    assert b'href="/notifications"' in response.data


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


def test_home_shows_quick_start_section(monkeypatch):
    class FakeCursor:
        def __init__(self):
            self.executed_sql = []

        def execute(self, sql, params=None):
            self.executed_sql.append((sql, params))

        def fetchall(self):
            return []

        def fetchone(self):
            return {"id": 1, "username": "tester", "freefire_ign": "Tester", "pubg_ign": None}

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
        response = client.get("/")

    assert response.status_code == 200
    assert b"Quick Start" in response.data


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


def test_admin_reply_is_visible_to_user_on_support_page(monkeypatch):
    class FakeCursor:
        def __init__(self):
            self.executed_sql = []
            self._replies = []

        def execute(self, sql, params=None):
            self.executed_sql.append((sql, params))
            if "INSERT INTO support_ticket_replies" in sql:
                self._replies.append({"id": 1, "ticket_id": params[0], "message": params[2], "created_at": "2026-07-27 10:30:00"})

        def fetchall(self):
            sql = self.executed_sql[-1][0] if self.executed_sql else ""
            if "FROM support_tickets" in sql:
                return [{"id": 1, "subject": "Login issue", "description": "Can't log in", "status": "In Progress", "reported_at": "2026-07-27 10:00:00"}]
            if "FROM support_ticket_replies" in sql:
                return self._replies
            return []

        def fetchone(self):
            if self.executed_sql and "SELECT is_admin FROM users" in self.executed_sql[-1][0]:
                return {"id": 1, "is_admin": True}
            return None

        def close(self):
            pass

    class FakeConnection:
        def __init__(self):
            self.cursor_obj = FakeCursor()

        def cursor(self, dictionary=True):
            return self.cursor_obj

        def commit(self):
            pass

        def close(self):
            pass

    fake_connection = FakeConnection()
    monkeypatch.setattr(app_module, "get_db_connection", lambda: fake_connection)
    app_module.app.config["TESTING"] = True

    with app_module.app.test_client() as client:
        with client.session_transaction() as session:
            session["user_id"] = 1
            session["username"] = "tester"
        response = client.post(
            "/admin/support/1/reply",
            data={"message": "Thanks for the update"},
            follow_redirects=True,
        )
        support_response = client.get("/support")

    assert response.status_code == 200
    assert b"Login issue" in support_response.data
    assert b"Thanks for the update" in support_response.data
