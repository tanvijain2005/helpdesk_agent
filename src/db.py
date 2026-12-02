"""SQLite ticket, approval, conversation, and memory persistence for DeskPilot."""

import sqlite3
from datetime import datetime, timezone

from src.config import DB_PATH


def _connect() -> sqlite3.Connection:
    """Open DB_PATH, ensure all tables exist, and return the connection."""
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
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS conversations (
                thread_id TEXT PRIMARY KEY,
                title TEXT,
                created_at TEXT,
                updated_at TEXT,
                pinned INTEGER DEFAULT 0
            )
            """
        )
        cols = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(conversations)").fetchall()
        }
        if "pinned" not in cols:
            conn.execute(
                "ALTER TABLE conversations ADD COLUMN pinned INTEGER DEFAULT 0"
            )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT,
                fact TEXT UNIQUE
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


def upsert_conversation(thread_id: str, title: str) -> None:
    """Create a conversation record or refresh updated_at on subsequent turns."""
    now = datetime.now(timezone.utc).isoformat()
    conn = _connect()
    try:
        with conn:
            conn.execute(
                """
                INSERT INTO conversations (thread_id, title, created_at, updated_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(thread_id) DO UPDATE SET updated_at = excluded.updated_at
                """,
                (thread_id, title, now, now),
            )
    finally:
        conn.close()


def list_conversations() -> list[dict]:
    """Return saved conversations with pinned first, then newest updated_at first."""
    conn = _connect()
    try:
        with conn:
            rows = conn.execute(
                "SELECT * FROM conversations ORDER BY pinned DESC, updated_at DESC"
            ).fetchall()
            return [dict(row) for row in rows]
    finally:
        conn.close()


def set_pinned(thread_id: str, pinned: bool) -> None:
    """Update the pinned flag for a saved conversation."""
    conn = _connect()
    try:
        with conn:
            conn.execute(
                "UPDATE conversations SET pinned = ? WHERE thread_id = ?",
                (1 if pinned else 0, thread_id),
            )
    finally:
        conn.close()


def delete_conversation(thread_id: str) -> None:
    """Delete a conversation metadata row from the conversations table."""
    conn = _connect()
    try:
        with conn:
            conn.execute(
                "DELETE FROM conversations WHERE thread_id = ?",
                (thread_id,),
            )
    finally:
        conn.close()


def add_memory(fact: str) -> None:
    """Store a durable employee fact if it is non-empty and not already saved."""
    clean = fact.strip()
    if not clean:
        return
    now = datetime.now(timezone.utc).isoformat()
    conn = _connect()
    try:
        with conn:
            conn.execute(
                "INSERT OR IGNORE INTO memories (created_at, fact) VALUES (?, ?)",
                (now, clean),
            )
    finally:
        conn.close()


def list_memories() -> list[str]:
    """Return all remembered employee facts in insertion order."""
    conn = _connect()
    try:
        with conn:
            rows = conn.execute("SELECT fact FROM memories ORDER BY id ASC").fetchall()
            return [row["fact"] for row in rows]
    finally:
        conn.close()

