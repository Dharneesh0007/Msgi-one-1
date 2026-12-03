"""
MSGI One — Common Declarative Base Model
Principle: Martin Fowler (Layer Supertype) & Silberschatz (Relational Schema Metadata).
Includes SQLite compatibility compilation rules for PostgreSQL-specific types (ARRAY, JSONB).
"""

from sqlalchemy import JSON, String, TypeDecorator
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


class UUIDString(TypeDecorator):
    """Uses native PostgreSQL UUID(as_uuid=False) in production and String(36) in SQLite unit tests."""

    impl = String(36)
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(PG_UUID(as_uuid=False))
        return dialect.type_descriptor(String(36))


class StringArray(TypeDecorator):
    """Uses native PostgreSQL ARRAY(String) in production and JSON in SQLite unit tests."""

    impl = ARRAY(String)
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(ARRAY(String))
        return dialect.type_descriptor(JSON())


# SQLite fallback compilation rules for PostgreSQL dialects
@compiles(ARRAY, "sqlite")
def compile_array_sqlite(type_, compiler, **kw):
    return "TEXT"


@compiles(JSONB, "sqlite")
def compile_jsonb_sqlite(type_, compiler, **kw):
    return "JSON"
