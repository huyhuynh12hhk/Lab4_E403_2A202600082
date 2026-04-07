"""Lightweight SQLite persistence for TravelBuddy chat sessions and turns."""

import os
import sqlite3
from datetime import datetime

# ── DB path: src/agent/db.py  →  ../../data/chat_sessions.db ─────────────────
_HERE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.normpath(os.path.join(_HERE, "..", "..", "data", "chat_sessions.db"))


# ── Internal helper ────────────────────────────────────────────────────────────

def _connect() -> sqlite3.Connection:
    """Return a connection with dict-like Row factory enabled."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _ensure_turns_schema(conn: sqlite3.Connection) -> None:
    """Migrate old turns schema (with log columns) to the current minimal schema."""
    cols = {
        row["name"]
        for row in conn.execute("PRAGMA table_info(turns)").fetchall()
    }
    needs_migration = "tool_log" in cols or "raw_log" in cols
    if not needs_migration:
        return

    # Recreate turns table without log columns and keep existing conversation data.
    conn.executescript(
        """
        ALTER TABLE turns RENAME TO turns_old;

        CREATE TABLE turns (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id    INTEGER NOT NULL,
            user_msg      TEXT    NOT NULL DEFAULT '',
            assistant_msg TEXT    NOT NULL DEFAULT '',
            created_at    TEXT    NOT NULL,
            FOREIGN KEY (session_id) REFERENCES sessions(id)
        );

        INSERT INTO turns (id, session_id, user_msg, assistant_msg, created_at)
        SELECT id, session_id, user_msg, assistant_msg, created_at
        FROM turns_old;

        DROP TABLE turns_old;
        """
    )


# ── Schema ─────────────────────────────────────────────────────────────────────

def init_db() -> None:
    """Create tables if they do not yet exist.  Safe to call on every startup."""
    with _connect() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS sessions (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                started_at  TEXT    NOT NULL,
                ended_at    TEXT,
                is_active   INTEGER NOT NULL DEFAULT 1
            );

            CREATE TABLE IF NOT EXISTS turns (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id    INTEGER NOT NULL,
                user_msg      TEXT    NOT NULL DEFAULT '',
                assistant_msg TEXT    NOT NULL DEFAULT '',
                created_at    TEXT    NOT NULL,
                FOREIGN KEY (session_id) REFERENCES sessions(id)
            );
        """)
        _ensure_turns_schema(conn)


# ── Session management ─────────────────────────────────────────────────────────

def get_or_create_active_session() -> dict:
    """
    Return the current active session row as a dict.
    If no active session exists, create a new one first.
    Returned keys: id, started_at
    """
    with _connect() as conn:
        row = conn.execute(
            "SELECT id, started_at FROM sessions WHERE is_active = 1 ORDER BY id DESC LIMIT 1"
        ).fetchone()
        if row:
            return {"id": row["id"], "started_at": row["started_at"]}

        # No active session — create one now
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cur = conn.execute(
            "INSERT INTO sessions (started_at, is_active) VALUES (?, 1)", (now,)
        )
        conn.commit()
        return {"id": cur.lastrowid, "started_at": now}


def create_new_session() -> dict:
    """
    Deactivate every currently active session and create a fresh one.
    Returns the new session dict with keys: id, started_at
    """
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with _connect() as conn:
        conn.execute(
            "UPDATE sessions SET is_active = 0, ended_at = ? WHERE is_active = 1",
            (now,),
        )
        cur = conn.execute(
            "INSERT INTO sessions (started_at, is_active) VALUES (?, 1)", (now,)
        )
        conn.commit()
        return {"id": cur.lastrowid, "started_at": now}


# ── Turn persistence ───────────────────────────────────────────────────────────

def save_turn(
    session_id: int,
    user: str,
    assistant: str,
) -> None:
    """Persist one conversation turn to the DB immediately after it completes."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO turns
                (session_id, user_msg, assistant_msg, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (session_id, user or "", assistant or "", now),
        )
        conn.commit()


# ── Queries ────────────────────────────────────────────────────────────────────

def load_turns(session_id: int) -> list[dict]:
    """
    Return all turns for the given session, oldest-first.
    Each dict has keys: user, assistant
    """
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT user_msg, assistant_msg
            FROM turns
            WHERE session_id = ?
            ORDER BY id ASC
            """,
            (session_id,),
        ).fetchall()
    return [
        {
            "user": r["user_msg"],
            "assistant": r["assistant_msg"],
        }
        for r in rows
    ]


def load_sessions_metadata() -> list[dict]:
    """
    Return metadata for all *ended* sessions that contain at least one turn.
    Ordered newest-first.  Does NOT load turn content (lazy, for performance).
    Returned keys: id, started_at, ended_at, turn_count
    """
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT s.id, s.started_at, s.ended_at, COUNT(t.id) AS turn_count
            FROM   sessions s
            LEFT JOIN turns t ON t.session_id = s.id
            WHERE  s.is_active = 0
            GROUP  BY s.id
            HAVING COUNT(t.id) > 0
            ORDER  BY s.id DESC
            """
        ).fetchall()
    return [
        {
            "id": r["id"],
            "started_at": r["started_at"],
            "ended_at": r["ended_at"],
            "turn_count": r["turn_count"],
        }
        for r in rows
    ]
