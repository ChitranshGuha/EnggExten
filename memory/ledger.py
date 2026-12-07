# memory/ledger.py
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "data" / "dex.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS messages (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,  -- monotonic order
    session_id  TEXT    NOT NULL,                   -- groups a conversation
    role        TEXT    NOT NULL,                   -- 'user' | 'assistant' | 'system'
    content     TEXT    NOT NULL,                   -- raw message
    created_at  TEXT    NOT NULL DEFAULT (datetime('now'))  -- ISO timestamp
);
CREATE INDEX IF NOT EXISTS idx_session_time ON messages(session_id, id);
"""

def get_conn():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    # TODO: so rows come back as dict-like, set conn.row_factory = sqlite3.Row
    conn.row_factory = sqlite3.Row  #dictionary like row
    return conn

def init_db():
    # TODO: open conn, executescript(SCHEMA), commit, close
    conn = get_conn()
    conn.executescript(SCHEMA) #for multi statement sql
    conn.commit()
    conn.close()

def add_message(session_id: str, role: str, content: str) -> int:
    # TODO: INSERT one row using ? placeholders (NOT f-strings — SQL injection!)
    #       return the new row id (cursor.lastrowid)
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute(
    "INSERT INTO messages (session_id, role, content) VALUES (?, ?, ?)",
    (session_id, role, content),   # ← values go here as a tuple
    )
    a = cursor.lastrowid
    conn.commit()
    conn.close()
    return a

def get_recent(session_id: str, limit: int = 8) -> list:
    # TODO: SELECT role, content, created_at WHERE session_id = ?
    #       ORDER BY id DESC LIMIT ?  → then reverse so it reads oldest→newest
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute(
    """
    SELECT role, content, created_at
    FROM messages
    WHERE session_id = ?
    ORDER BY id DESC
    LIMIT ?
    """,
    (session_id, limit),
    )
    rows = cursor.fetchall()
    conn.close()
    return list(reversed(rows))   # DB gave newest-first; flip to oldest→newest for the LLM

def get_messages_to_summarize(session_id:str,last_summarized_id:int,keep_recent:int=6)-> list:
    conn = get_conn()
    cursor = conn.cursor()
    #message id nikal rhe hai jiske baad se purane hojayenge
    cursor.execute(
        "SELECT id FROM messages WHERE session_id = ? ORDER BY id DESC LIMIT 1 OFFSET ?",
        (session_id,keep_recent-1),
    )
    row = cursor.fetchone()
    if row is None:
        conn.close()
        return []
    window_floor = row["id"]
    #sare messages ki list bana di uss pichle id se chote uptill last_summarized_id
    cursor.execute(
        """SELECT id, role, content FROM messages
        WHERE session_id = ? AND id > ? AND id < ?
        ORDER BY id ASC""",
        (session_id,last_summarized_id,window_floor),
    )
    rows = cursor.fetchall()
    conn.close()
    return rows
