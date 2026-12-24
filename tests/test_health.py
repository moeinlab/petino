from sqlalchemy.exc import OperationalError

def test_database_health_ok(
    client
):
    r = client.get("/health/database")
    data = r.json()

    assert data["api"] == "ok"
    assert data["database"] == "ok"
    assert r.status_code == 200


def test_database_health_failed(
    client,
    monkeypatch
):
    def mock_connect_fail(*args, **kwargs):
        raise OperationalError(
            "connection failed",
            params={},
            orig=Exception("simulated db down")
        )
    monkeypatch.setattr("database.engine.connect", mock_connect_fail)

    r = client.get("/health/database")
    data = r.json()

    assert data["api"] == "ok"
    assert data["database"] == "unavailable"
    assert r.status_code == 503