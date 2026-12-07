"""SQLite ticket, approval, conversation, and memory persistence for DeskPilot."""

import sqlite3
from datetime import datetime, timezone

from src.config import DB_PATH


def _connect() -> sqlite3.Connection:
    """Open DB_PATH, ensure all tables exist, and return the connection."""
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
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
                pinned INTEGER DEFAULT 0,
                session_id TEXT DEFAULT 'cli'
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
        if "session_id" not in cols:
            conn.execute(
                "ALTER TABLE conversations ADD COLUMN session_id TEXT DEFAULT 'cli'"
            )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT,
                session_id TEXT DEFAULT 'cli',
                fact TEXT,
                UNIQUE(session_id, fact)
            )
            """
        )
        mem_cols = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(memories)").fetchall()
        }
        if "session_id" not in mem_cols:
            conn.execute(
                "ALTER TABLE memories ADD COLUMN session_id TEXT DEFAULT 'cli'"
            )
        mem_row = conn.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name='memories'"
        ).fetchone()
        if mem_row and "fact TEXT UNIQUE" in mem_row["sql"]:
            conn.execute(
                """
                CREATE TABLE memories_new (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT,
                    session_id TEXT DEFAULT 'cli',
                    fact TEXT,
                    UNIQUE(session_id, fact)
                )
                """
            )
            conn.execute(
                "INSERT OR IGNORE INTO memories_new (id, created_at, session_id, fact) "
                "SELECT id, created_at, COALESCE(session_id, 'cli'), fact FROM memories"
            )
            conn.execute("DROP TABLE memories")
            conn.execute("ALTER TABLE memories_new RENAME TO memories")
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


def claim_pending(thread_id: str) -> bool:
    """Atomically claim a pending approval so double-clicks cannot resume it twice."""
    conn = _connect()
    try:
        with conn:
            cur = conn.execute(
                "UPDATE approvals SET status = 'processing' WHERE thread_id = ? AND status = 'pending'",
                (thread_id,),
            )
            return cur.rowcount == 1
    finally:
        conn.close()


def upsert_conversation(thread_id: str, title: str, session_id: str = "cli") -> None:
    """Create a conversation record or refresh updated_at on subsequent turns."""
    now = datetime.now(timezone.utc).isoformat()
    conn = _connect()
    try:
        with conn:
            conn.execute(
                """
                INSERT INTO conversations (thread_id, title, created_at, updated_at, session_id)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(thread_id) DO UPDATE SET updated_at = excluded.updated_at
                """,
                (thread_id, title, now, now, session_id),
            )
    finally:
        conn.close()


def list_conversations(session_id: str | None = None) -> list[dict]:
    """Return saved conversations with pinned first, then newest updated_at first."""
    conn = _connect()
    try:
        with conn:
            if session_id is not None:
                rows = conn.execute(
                    "SELECT * FROM conversations WHERE session_id = ? ORDER BY pinned DESC, updated_at DESC",
                    (session_id,),
                ).fetchall()
            else:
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


def add_memory(fact: str, session_id: str = "cli") -> None:
    """Store a durable employee fact scoped to a session if non-empty."""
    clean = fact.strip()
    if not clean:
        return
    now = datetime.now(timezone.utc).isoformat()
    conn = _connect()
    try:
        with conn:
            conn.execute(
                "INSERT OR IGNORE INTO memories (created_at, session_id, fact) VALUES (?, ?, ?)",
                (now, session_id, clean),
            )
    finally:
        conn.close()


def list_memories(session_id: str = "cli") -> list[str]:
    """Return remembered employee facts for a session in insertion order."""
    conn = _connect()
    try:
        with conn:
            rows = conn.execute(
                "SELECT fact FROM memories WHERE session_id = ? ORDER BY id ASC LIMIT 20",
                (session_id,),
            ).fetchall()
            return [row["fact"] for row in rows]
    finally:
        conn.close()

