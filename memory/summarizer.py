#memory\summarizer.py
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent.parent/"data"/"dex.db"

SCHEMA = """
    CREATE TABLE IF NOT EXISTS summaries(
        session_id TEXT PRIMARY KEY,  --one running summary per session
        summary TEXT NOT NULL DEFAULT '', --the compressed convo so far
        last_summarized_id INTEGER NOT NULL DEFAULT 0, --highest messages.id folded in (the boundary)
        updated_at TEXT NOT NULL DEFAULT (datetime('now'))
    )
"""

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_summaries():
    conn = get_conn()
    cursor = conn.cursor()
    cursor.executescript(SCHEMA)
    conn.commit()
    conn.close()
    
def get_summary(session_id: str) -> dict:
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT summary, last_summarized_id FROM summaries WHERE session_id = ?",
        (session_id,)
    )
    row = cursor.fetchone()
    conn.close()

    if not row:
        return {
            "summary": "",
            "last_summarized_id": 0,
        }

    return {
        "summary": row[0],
        "last_summarized_id": row[1],
    }
    
def save_summary(session_id:str, summary:str, last_id:int):
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO summaries (session_id,summary,last_summarized_id,updated_at)
    VALUES (?,?,?,datetime('now'))
    ON CONFLICT(session_id) DO UPDATE SET
    summary = excluded.summary,
    last_summarized_id = excluded.last_summarized_id,
    updated_at = datetime('now')
    """,(session_id,summary,last_id),)
    conn.commit()
    conn.close()