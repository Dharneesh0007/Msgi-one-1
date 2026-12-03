"""
MSGI One — Stage 3 Security Hardening Tests
Verifies strict JWT signature verification, dev-auth gating, and production secret checks.
"""

import ssl
from datetime import datetime, timedelta, timezone

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from src.core.config import Settings, settings
from src.db.session import DEFAULT_SUPABASE_CA_PATH, build_async_connect_args, resolve_ca_cert_path
from src.main import app


def test_unsigned_or_forged_asymmetric_jwt_is_rejected():
    """ES256/RS256 tokens without valid JWKS verification must be rejected with 401."""
    now = datetime.now(timezone.utc)
    header = {"alg": "RS256", "typ": "JWT"}
    payload = {
        "sub": "attacker-001",
        "email": "attacker@example.msgi.edu",
        "aud": settings.JWT_AUDIENCE,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(hours=1)).timestamp()),
        "app_metadata": {"roles": ["admin"]},
    }
    # Build a raw RS256-header JWT with a dummy signature
    import base64
    import json
    def _b64(obj):
        return base64.urlsafe_b64encode(json.dumps(obj).encode()).rstrip(b"=").decode()

    raw_rs256 = f"{_b64(header)}.{_b64(payload)}.fakesignature"
    with TestClient(app) as client:
        res = client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {raw_rs256}"})
        assert res.status_code == 401


def test_unexpected_jwt_errors_do_not_expose_exception_details(monkeypatch):
    import base64

    from src.core import security

    sensitive_detail = "internal-key-provider-response"

    class BrokenJwksClient:
        def get_signing_key_from_jwt(self, _token):
            raise RuntimeError(sensitive_detail)

    monkeypatch.setattr(security, "get_jwks_client", lambda: BrokenJwksClient())
    header = base64.urlsafe_b64encode(b'{"alg":"RS256","typ":"JWT"}').rstrip(b"=").decode()
    payload = base64.urlsafe_b64encode(
        b'{"sub":"user-1","aud":"authenticated","exp":4102444800}'
    ).rstrip(b"=").decode()

    with pytest.raises(HTTPException) as exc_info:
        security.verify_jwt_token(f"{header}.{payload}.ZmFrZXNpZ25hdHVyZQ")

    assert exc_info.value.status_code == 401
    assert sensitive_detail not in exc_info.value.detail["message"]
    assert exc_info.value.detail["message"] == "Asymmetric JWT signature verification failed."


def test_dev_login_blocked_when_not_development(monkeypatch):
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    monkeypatch.setattr(settings, "DEBUG", False)
    with TestClient(app) as client:
        res = client.post("/api/v1/auth/dev-login", json={"email": "alex.rivera@example.msgi.edu", "password": "x"})
        assert res.status_code == 403
        assert res.json()["error"]["code"] == "DEV_AUTH_DISABLED"


def test_production_rejects_default_jwt_secret():
    with pytest.raises(ValueError, match="SUPABASE_JWT_SECRET"):
        Settings(
            ENVIRONMENT="production",
            USE_IN_MEMORY_FALLBACK=False,
            DATABASE_URL="postgresql+asyncpg://user:secret@db.example.com:5432/msgi",
            JWT_ALGORITHM="HS256",
        )


def test_staging_es256_allows_jwks_without_hs256_secret():
    cfg = Settings(
        _env_file=None,
        ENVIRONMENT="staging",
        DEBUG=False,
        USE_IN_MEMORY_FALLBACK=False,
        DATABASE_URL="postgresql+asyncpg://user:secret@db.example.com:5432/msgi",
        SUPABASE_URL="https://example-proj.supabase.co",
        JWT_ALGORITHM="ES256",
        AI_PROVIDER="gemini",
    )
    assert cfg.JWT_ALGORITHM == "ES256"


def _resolve_or_create_ca_cert(monkeypatch, tmp_path):
    if DEFAULT_SUPABASE_CA_PATH.is_file():
        return DEFAULT_SUPABASE_CA_PATH
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import NameOID

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = issuer = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "MSGI Test CA")])
    now = datetime.now(timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(days=1))
        .not_valid_after(now + timedelta(days=30))
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
        .sign(key, hashes.SHA256())
    )
    cert_path = tmp_path / "test-ca.crt"
    cert_path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    import src.db.session as db_session

    monkeypatch.setattr(db_session, "DEFAULT_SUPABASE_CA_PATH", cert_path)
    monkeypatch.setattr(db_session.settings, "DATABASE_SSL_CA_FILE", None)
    return cert_path


def test_postgres_ssl_enforces_certificate_and_hostname_verification(monkeypatch, tmp_path):
    expected_ca = _resolve_or_create_ca_cert(monkeypatch, tmp_path)
    assert expected_ca.is_file()
    pg_args = build_async_connect_args("postgresql+asyncpg://user:secret@db.example.com:5432/postgres")
    assert pg_args["statement_cache_size"] == 0
    ssl_ctx = pg_args["ssl"]
    assert isinstance(ssl_ctx, ssl.SSLContext)
    assert ssl_ctx.check_hostname is True
    assert ssl_ctx.verify_mode == ssl.CERT_REQUIRED
    assert ssl_ctx.cert_store_stats()["x509_ca"] >= 1

    assert build_async_connect_args("sqlite+aiosqlite:///./test.db") == {}


def test_postgres_ssl_missing_or_invalid_ca_raises_clear_error(tmp_path):
    with pytest.raises(FileNotFoundError, match="CA certificate not found"):
        build_async_connect_args(
            "postgresql+asyncpg://user:secret@db.example.com:5432/postgres",
            ca_file=str(tmp_path / "missing-ca.crt"),
        )

    bad_cert = tmp_path / "invalid.crt"
    bad_cert.write_text("NOT A VALID PEM CERTIFICATE", encoding="utf-8")
    with pytest.raises(ValueError, match="Invalid PostgreSQL SSL CA certificate"):
        build_async_connect_args(
            "postgresql+asyncpg://user:secret@db.example.com:5432/postgres",
            ca_file=str(bad_cert),
        )


def test_resolve_ca_cert_path_independent_of_cwd(monkeypatch, tmp_path):
    expected_ca = _resolve_or_create_ca_cert(monkeypatch, tmp_path)
    monkeypatch.chdir(tmp_path)
    resolved = resolve_ca_cert_path()
    assert resolved == expected_ca
    assert resolved.is_file()
