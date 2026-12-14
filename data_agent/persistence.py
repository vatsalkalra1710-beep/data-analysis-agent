"""Small SQLite helpers for storing chat turns without storing datasets."""

from __future__ import annotations

import sqlite3
from pathlib import Path


def initialize_database(database_path: str | Path) -> None:
    with sqlite3.connect(database_path) as connection:
        connection.execute(
            """CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
                content TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )"""
        )


def save_message(database_path: str | Path, session_id: str, role: str, content: str) -> None:
    if role not in {"user", "assistant"}:
        raise ValueError("role must be user or assistant")
    with sqlite3.connect(database_path) as connection:
        connection.execute(
            "INSERT INTO messages(session_id, role, content) VALUES (?, ?, ?)",
            (session_id, role, content),
        )


def load_messages(database_path: str | Path, session_id: str, limit: int = 30) -> list[dict[str, str]]:
    with sqlite3.connect(database_path) as connection:
        rows = connection.execute(
            "SELECT role, content FROM messages WHERE session_id = ? ORDER BY id DESC LIMIT ?",
            (session_id, max(1, min(limit, 100))),
        ).fetchall()
    return [{"role": role, "content": content} for role, content in reversed(rows)]
