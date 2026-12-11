"""SQLite-backed conversation and explicit user-approved fact memory."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from threading import RLock
from typing import Any


class MemoryStore:
    """Local-first memory store. The database is excluded from version control."""

    def __init__(self, db_path: str | Path = "memory/jarvis.db") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = RLock()
        self._initialise()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path, timeout=10)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialise(self) -> None:
        with self._lock, self._connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                role TEXT NOT NULL CHECK(role IN ('user','assistant')),
                content TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )""")
            db.execute("""CREATE TABLE IF NOT EXISTS facts (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )""")

    def add_message(self, role: str, content: str) -> None:
        if role not in {"user", "assistant"}:
            raise ValueError("role must be user or assistant")
        if content.strip():
            with self._lock, self._connect() as db:
                db.execute("INSERT INTO messages(role, content) VALUES (?, ?)", (role, content))

    def recent_messages(self, limit: int = 20) -> list[dict[str, str]]:
        limit = max(1, min(int(limit), 200))
        with self._lock, self._connect() as db:
            rows = db.execute(
                "SELECT role, content FROM messages ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
        return [{"role": row["role"], "content": row["content"]} for row in reversed(rows)]

    def remember(self, key: str, value: Any) -> None:
        key = key.strip()
        if not key or len(key) > 120:
            raise ValueError("key must be between 1 and 120 characters")
        encoded = json.dumps(value, ensure_ascii=False)
        with self._lock, self._connect() as db:
            db.execute("""INSERT INTO facts(key, value) VALUES (?, ?)
                ON CONFLICT(key) DO UPDATE SET value=excluded.value,
                updated_at=CURRENT_TIMESTAMP""", (key, encoded))

    def recall(self, key: str, default: Any = None) -> Any:
        with self._lock, self._connect() as db:
            row = db.execute("SELECT value FROM facts WHERE key=?", (key,)).fetchone()
        return json.loads(row["value"]) if row else default

    def all_facts(self) -> dict[str, Any]:
        with self._lock, self._connect() as db:
            rows = db.execute("SELECT key, value FROM facts ORDER BY key").fetchall()
        return {row["key"]: json.loads(row["value"]) for row in rows}

    def forget(self, key: str) -> bool:
        with self._lock, self._connect() as db:
            cursor = db.execute("DELETE FROM facts WHERE key=?", (key.strip(),))
        return cursor.rowcount > 0

    def clear_messages(self) -> None:
        with self._lock, self._connect() as db:
            db.execute("DELETE FROM messages")

    def clear_facts(self) -> None:
        with self._lock, self._connect() as db:
            db.execute("DELETE FROM facts")
