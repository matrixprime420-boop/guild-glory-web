"""Small shared SQLite JSON store used by app.py and the bot worker modules.

All records share the app's kv_store table. JSON mirrors remain available for
backward compatibility and recovery, but SQLite is the primary durable copy.
"""
from __future__ import annotations

import json
import os
import sqlite3
import time
from pathlib import Path
from typing import Any


def _data_dir() -> str:
    value = os.environ.get("DATA_DIR")
    return os.path.abspath(value if value else os.path.join(os.path.dirname(__file__), "data"))


def _database_file() -> str:
    return os.path.join(_data_dir(), "matrix_glory.sqlite3")


def _key(path: str) -> str:
    try:
        return os.path.relpath(os.path.abspath(path), _data_dir()).replace(os.sep, "/")
    except ValueError:
        return os.path.basename(path)


def store_json_text(path: str, payload: str) -> None:
    """Persist already-serialized JSON into kv_store and keep the file mirror."""
    data_dir = _data_dir()
    os.makedirs(data_dir, exist_ok=True)
    try:
        # Validate first so a truncated/malformed write cannot poison the DB.
        json.loads(payload)
        with sqlite3.connect(_database_file(), timeout=30) as conn:
            conn.execute("PRAGMA busy_timeout=30000")
            conn.execute("PRAGMA synchronous=FULL")
            conn.execute("CREATE TABLE IF NOT EXISTS kv_store (key TEXT PRIMARY KEY, value_json TEXT NOT NULL, updated_at REAL NOT NULL)")
            conn.execute(
                "INSERT INTO kv_store(key,value_json,updated_at) VALUES(?,?,?) "
                "ON CONFLICT(key) DO UPDATE SET value_json=excluded.value_json,updated_at=excluded.updated_at",
                (_key(path), payload, time.time()),
            )
    except Exception:
        # The JSON mirror is still best-effort if the DB is temporarily busy.
        pass


def load_json(path: str, default: Any) -> Any:
    key = _key(path)
    try:
        with sqlite3.connect(_database_file(), timeout=30) as conn:
            conn.execute("PRAGMA busy_timeout=30000")
            conn.execute("CREATE TABLE IF NOT EXISTS kv_store (key TEXT PRIMARY KEY, value_json TEXT NOT NULL, updated_at REAL NOT NULL)")
            row = conn.execute("SELECT value_json FROM kv_store WHERE key=?", (key,)).fetchone()
        if row:
            value = json.loads(row[0])
            return value if default is None or isinstance(value, type(default)) else default
    except Exception:
        pass
    try:
        with open(path, "r", encoding="utf-8") as source:
            value = json.load(source)
        if default is not None and not isinstance(value, type(default)):
            return default
        store_json_text(path, json.dumps(value, ensure_ascii=False, separators=(",", ":")))
        return value
    except Exception:
        return default


def save_json(path: str, value: Any, *, indent: int | None = 2, default=None) -> None:
    payload = json.dumps(value, ensure_ascii=False, indent=indent, default=default) if indent is not None else json.dumps(value, ensure_ascii=False, separators=(",", ":"), default=default)
    store_json_text(path, payload)
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        temp_path = path + ".tmp"
        with open(temp_path, "w", encoding="utf-8") as target:
            target.write(payload)
            target.flush()
            os.fsync(target.fileno())
        os.replace(temp_path, path)
    except OSError:
        pass


def sync_json_file(path: str) -> None:
    try:
        store_json_text(path, Path(path).read_text(encoding="utf-8"))
    except OSError:
        pass
