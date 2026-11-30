"""SQLite ticket and approval persistence for DeskPilot (Stages 7-8)."""

import sqlite3
from datetime import datetime, timezone

from src.config import DB_PATH


def _connect() -> sqlite3.Connection:
    """Open DB_PATH, ensure tickets and approvals tables exist, and return the connection."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    with conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT,
                question TEXT,
                category TEXT,
                summary TEXT,
                priority TEXT,
                status TEXT DEFAULT 'open'
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS approvals (
                thread_id TEXT PRIMARY KEY,
                created_at TEXT,
                question TEXT,
                category TEXT,
                summary TEXT,
                priority TEXT,
                status TEXT DEFAULT 'pending'
            )
            """
        )
    return conn


def insert_ticket(question: str, category: str, summary: str, priority: str) -> int:
    """Insert a new support ticket and return its auto-incremented id."""
    created_at = datetime.now(timezone.utc).isoformat()
    conn = _connect()
    try:
        with conn:
            cur = conn.execute(
                """
                INSERT INTO tickets (created_at, question, category, summary, priority)
                VALUES (?, ?, ?, ?, ?)
                """,
                (created_at, question, category, summary, priority),
            )
            return int(cur.lastrowid)
    finally:
        conn.close()


def list_tickets() -> list[dict]:
    """Return all tickets ordered newest first."""
    conn = _connect()
    try:
        with conn:
            rows = conn.execute("SELECT * FROM tickets ORDER BY id DESC").fetchall()
            return [dict(row) for row in rows]
    finally:
        conn.close()


def add_pending(
    thread_id: str,
    question: str,
    category: str,
    summary: str,
    priority: str,
) -> None:
    """Record a paused approval request in the approvals table."""
    created_at = datetime.now(timezone.utc).isoformat()
    conn = _connect()
    try:
        with conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO approvals (
                    thread_id, created_at, question, category, summary, priority, status
                )
                VALUES (?, ?, ?, ?, ?, ?, 'pending')
                """,
                (thread_id, created_at, question, category, summary, priority),
            )
    finally:
        conn.close()


def list_pending() -> list[dict]:
    """Return all pending approvals ordered oldest first."""
    conn = _connect()
    try:
        with conn:
            rows = conn.execute(
                "SELECT * FROM approvals WHERE status = 'pending' ORDER BY created_at ASC"
            ).fetchall()
            return [dict(row) for row in rows]
    finally:
        conn.close()


def set_approval_status(thread_id: str, status: str) -> None:
    """Update the status of an approval record ('pending', 'approved', or 'rejected')."""
    conn = _connect()
    try:
        with conn:
            conn.execute(
                "UPDATE approvals SET status = ? WHERE thread_id = ?",
                (status, thread_id),
            )
    finally:
        conn.close()

