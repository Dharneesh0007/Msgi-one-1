"""
MSGI One — Pytest Session Configuration
Forces offline test runs into ENVIRONMENT=development so local staging .env files
do not trigger production-guard startup failures during offline unit/integration suites.
"""

import os
import tempfile

# Isolate local SQLite KV state per pytest session so repeated test runs are deterministic
_TEST_KV_DB = os.path.join(tempfile.gettempdir(), f"msgi_pytest_kv_{os.getpid()}.db")
os.environ.setdefault("MSGI_LOCAL_STATE_DB", _TEST_KV_DB)

if os.environ.get("LIVE_GEMINI_ACCEPTANCE") != "1":
    os.environ.setdefault("ENVIRONMENT", "development")
    if os.environ.get("ENVIRONMENT") == "staging":
        # Do not let a local staging .env block offline pytest collection
        os.environ["ENVIRONMENT"] = "development"
    os.environ.setdefault("AI_PROVIDER", "deterministic")
    os.environ.setdefault("GEMINI_MODEL", "gemini-3.8-flash")
