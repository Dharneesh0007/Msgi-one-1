"""
MSGI One — Application Configuration
Loaded from environment variables with safe development defaults.
"""

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    ENABLE_DEMO_AUTH: bool = False
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "MSGI One API"

    # Supabase Configuration
    SUPABASE_URL: str = "https://placeholder-project.supabase.co"
    SUPABASE_ANON_KEY: str = "placeholder-anon-key"
    SUPABASE_SERVICE_ROLE_KEY: str = "placeholder-service-role-key"
    SUPABASE_JWT_SECRET: str = "msgi-one-local-development-secret-key-32chars-min"

    # Database Configuration (PostgreSQL / Supabase Transaction Pooler)
    DATABASE_URL: str = "sqlite+aiosqlite:///./test.db"  # Fallback for local testing without hosted PG
    DATABASE_POOL_SIZE: int = 10
    DATABASE_MAX_OVERFLOW: int = 5
    DATABASE_SSL_CA_FILE: str | None = None
    USE_IN_MEMORY_FALLBACK: bool = True

    # Agentic AI Configuration
    AI_PROVIDER: str = "auto"  # "auto" (Gemini -> offline HF fallback), "gemini", "huggingface", or "deterministic"
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"

    def is_production_like(self) -> bool:
        return self.ENVIRONMENT.strip().lower() in ("staging", "production")

    def should_use_persistent_db(self) -> bool:
        return (not self.USE_IN_MEMORY_FALLBACK) or self.DATABASE_URL.startswith("postgresql")

    @model_validator(mode="after")
    def validate_production_database_settings(self) -> "Settings":
        if self.is_production_like():
            if self.USE_IN_MEMORY_FALLBACK:
                raise ValueError("USE_IN_MEMORY_FALLBACK must be False in staging/production environments.")
            if not self.DATABASE_URL.startswith("postgresql"):
                raise ValueError("DATABASE_URL must use PostgreSQL (postgresql+asyncpg://...) in staging/production.")
            if "your-project-id" in self.DATABASE_URL or "your-db-password" in self.DATABASE_URL:
                raise ValueError("DATABASE_URL contains placeholder credentials in staging/production.")
            if self.JWT_ALGORITHM.upper() == "HS256" and self.SUPABASE_JWT_SECRET == "msgi-one-local-development-secret-key-32chars-min":
                raise ValueError("SUPABASE_JWT_SECRET must be changed from the default development secret in staging/production when using HS256.")
            if self.JWT_ALGORITHM.upper() in ("ES256", "RS256") and (
                not self.SUPABASE_URL
                or self.SUPABASE_URL.startswith("https://placeholder")
                or "your-project-id" in self.SUPABASE_URL
            ):
                raise ValueError("SUPABASE_URL must be configured for JWKS verification when using ES256/RS256 in staging/production.")
            if self.AI_PROVIDER.strip().lower() != "gemini":
                raise ValueError(
                    "AI_PROVIDER must be 'gemini' in staging/production environments; deterministic fallback is forbidden."
                )
            if self.ENABLE_DEMO_AUTH:
                raise ValueError("ENABLE_DEMO_AUTH must be False in staging/production environments.")
        return self

    # Security & JWT Configuration
    JWT_ALGORITHM: str = "HS256"
    JWT_AUDIENCE: str = "authenticated"

    # CORS Configuration
    BACKEND_CORS_ORIGINS: list[str] = [
        "http://localhost:8081",
        "http://localhost:19006",
        "http://10.0.2.2:8000",
        "http://127.0.0.1:8000",
    ]

    @field_validator("BACKEND_CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: str | list[str]) -> list[str]:
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",")]
        elif isinstance(v, list):
            return v
        return ["*"]

    model_config = SettingsConfigDict(
        env_file=(".env", "../../.env"),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


settings = Settings()
