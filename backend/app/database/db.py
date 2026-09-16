"""Thin SQLite access layer.

One connection per request (SQLite is local and fast enough); WAL mode keeps
concurrent reads happy while the preprocessing pipeline writes.
"""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from ..config import settings

SCHEMA_PATH = Path(__file__).with_name("schema.sql")


def database_exists() -> bool:
    return settings.database_path.exists()


def connect(path: Path | None = None) -> sqlite3.Connection:
    target = Path(path) if path else settings.database_path
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(target, timeout=15, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


@contextmanager
def get_connection(path: Path | None = None) -> Iterator[sqlite3.Connection]:
    conn = connect(path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(path: Path | None = None) -> None:
    """Create the schema if it does not exist. Safe to call repeatedly."""
    with get_connection(path) as conn:
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))


def row_to_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    return dict(row) if row is not None else None


def rows_to_dicts(rows) -> list[dict[str, Any]]:
    return [dict(r) for r in rows]
