"""
MSGI One — Controlled Development Demo Auth & Production Isolation Tests
"""

from fastapi.testclient import TestClient

from src.core.config import settings
from src.db.session import get_optional_db
from src.main import app
from src.routers import auth as auth_router


def test_demo_login_disabled_by_default_when_flag_false(monkeypatch):
    monkeypatch.setattr(settings, "ENVIRONMENT", "development")
    monkeypatch.setattr(settings, "DEBUG", True)
    monkeypatch.setattr(settings, "ENABLE_DEMO_AUTH", False)

    client = TestClient(app)
    res = client.post("/api/v1/auth/demo-login", json={"role": "student"})
    assert res.status_code == 403
    assert res.json()["error"]["code"] == "DEMO_AUTH_DISABLED"


def test_demo_login_blocked_in_production(monkeypatch):
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    monkeypatch.setattr(settings, "DEBUG", False)
    monkeypatch.setattr(settings, "ENABLE_DEMO_AUTH", True)

    client = TestClient(app)
    for role in ("student", "alumni", "admin"):
        res = client.post("/api/v1/auth/demo-login", json={"role": role})
        assert res.status_code == 403
        assert res.json()["error"]["code"] == "DEMO_AUTH_DISABLED"


def test_demo_login_rejects_unknown_role(monkeypatch):
    monkeypatch.setattr(settings, "ENVIRONMENT", "development")
    monkeypatch.setattr(settings, "DEBUG", True)
    monkeypatch.setattr(settings, "ENABLE_DEMO_AUTH", True)

    client = TestClient(app)
    res = client.post("/api/v1/auth/demo-login", json={"role": "superadmin"})
    assert res.status_code == 422


def test_demo_login_rate_limiting_enforced(monkeypatch):
    monkeypatch.setattr(settings, "ENVIRONMENT", "development")
    monkeypatch.setattr(settings, "DEBUG", True)
    monkeypatch.setattr(settings, "ENABLE_DEMO_AUTH", True)
    auth_router._DEMO_RATE_LIMIT_BUCKETS.clear()

    client = TestClient(app)
    app.dependency_overrides[get_optional_db] = lambda: None
    monkeypatch.setattr(auth_router, "_is_supabase_configured_backend", lambda: False)
    try:
        for _ in range(auth_router._DEMO_RATE_LIMIT_MAX_REQUESTS):
            res = client.post("/api/v1/auth/demo-login", json={"role": "student"})
            assert res.status_code == 200

        res_limited = client.post("/api/v1/auth/demo-login", json={"role": "student"})
        assert res_limited.status_code == 429
        assert res_limited.json()["error"]["code"] == "RATE_LIMIT_EXCEEDED"
    finally:
        app.dependency_overrides.clear()
        auth_router._DEMO_RATE_LIMIT_BUCKETS.clear()
