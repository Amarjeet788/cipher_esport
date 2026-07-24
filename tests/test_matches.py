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
        response = client.get("/match")

    assert response.status_code == 200
    assert b"All Matches" in response.data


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
        response = client.get("/match/1")

    assert response.status_code == 200
    assert b"Weekend Solo Clash" in response.data
