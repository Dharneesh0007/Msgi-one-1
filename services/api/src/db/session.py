"""
MSGI One — Database Session Management
Supports both PostgreSQL (asyncpg) and local fallback storage.
"""

from collections.abc import AsyncGenerator
from pathlib import Path
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.core.config import settings

DEFAULT_SUPABASE_CA_PATH = Path(__file__).resolve().parents[2] / "certs" / "prod-ca-2021.crt"


def resolve_ca_cert_path(ca_file: str | None = None) -> Path:
    """Resolve the Supabase CA certificate path reliably regardless of working directory."""
    configured = ca_file if ca_file is not None else settings.DATABASE_SSL_CA_FILE
    if configured:
        p = Path(configured)
        if not p.is_absolute():
            p = Path(__file__).resolve().parents[2] / p
        return p
    return DEFAULT_SUPABASE_CA_PATH


def build_async_connect_args(database_url: str, ca_file: str | None = None) -> dict[str, Any]:
    """Build driver connect_args; enforces strict SSL CA & hostname verification for remote PostgreSQL."""
    if database_url.startswith("postgresql"):
        import ssl
        from urllib.parse import urlparse

        parsed = urlparse(database_url.replace("postgresql+asyncpg://", "postgresql://"))
        if parsed.hostname in ("127.0.0.1", "localhost") and ca_file is None:
            return {"statement_cache_size": 0}

        ca_path = resolve_ca_cert_path(ca_file)
        if not ca_path.is_file():
            raise FileNotFoundError(
                f"PostgreSQL SSL CA certificate not found at '{ca_path}'. "
                "Provide a valid CA certificate or set DATABASE_SSL_CA_FILE."
            )
        try:
            ssl_ctx = ssl.create_default_context(cafile=str(ca_path))
        except ssl.SSLError as exc:
            raise ValueError(f"Invalid PostgreSQL SSL CA certificate at '{ca_path}': {exc}") from exc
        ssl_ctx.check_hostname = True
        ssl_ctx.verify_mode = ssl.CERT_REQUIRED
        return {"statement_cache_size": 0, "ssl": ssl_ctx}
    return {}


# Engine configuration
connect_args = build_async_connect_args(settings.DATABASE_URL)

engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    future=True,
    pool_pre_ping=True,
    pool_recycle=300,
    connect_args=connect_args,
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency providing an asynchronous database session."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def get_optional_db() -> AsyncGenerator[AsyncSession | None, None]:
    """
    Provides an AsyncSession when persistent DB is enabled (always in staging/production,
    or when PostgreSQL is configured). Yields None only in local dev fallback mode.
    """
    if not settings.should_use_persistent_db():
        yield None
        return

    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def check_db_connectivity() -> str:
    """Execute a lightweight SELECT 1 check against the configured database."""
    try:
        async with AsyncSessionLocal() as session:
            await session.execute(text("SELECT 1"))
        return "connected"
    except Exception as exc:
        return f"unavailable ({type(exc).__name__})"
