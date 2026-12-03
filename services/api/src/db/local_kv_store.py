"""
MSGI One — Durable Local SQLite Key-Value Persistence Store
Ensures local-mode data (resumes, avatars, location preferences, bookmarks,
community posts, conversations, messages) survives backend server restarts.
"""

import json
import logging
import os
import sqlite3
from pathlib import Path
from typing import Any, Dict

logger = logging.getLogger(__name__)

_DEFAULT_DB_PATH = Path(__file__).resolve().parents[2] / ".msgi_local_state.db"


def _get_conn() -> sqlite3.Connection:
    db_path = Path(os.getenv("MSGI_LOCAL_STATE_DB") or _DEFAULT_DB_PATH)
    conn = sqlite3.connect(db_path)
    conn.execute(
        "CREATE TABLE IF NOT EXISTS kv_store (ns TEXT NOT NULL, k TEXT NOT NULL, v TEXT NOT NULL, PRIMARY KEY (ns, k))"
    )
    return conn


def load_namespace(namespace: str) -> Dict[str, Any]:
    try:
        with _get_conn() as conn:
            rows = conn.execute("SELECT k, v FROM kv_store WHERE ns = ?", (namespace,)).fetchall()
            return {k: json.loads(v) for k, v in rows}
    except Exception:
        return {}


def save_item(namespace: str, key: str, value: Any) -> None:
    try:
        payload = json.dumps(value, default=str)
        with _get_conn() as conn:
            conn.execute(
                "INSERT INTO kv_store (ns, k, v) VALUES (?, ?, ?) "
                "ON CONFLICT(ns, k) DO UPDATE SET v = excluded.v",
                (namespace, key, payload),
            )
            conn.commit()
    except Exception as exc:
        logger.debug("Local KV save skipped: %s", type(exc).__name__)
