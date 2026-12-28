#memory\summarizer.py
import sqlite3
from pathlib import Path
from memory.ledger import get_messages_to_summarize
from llm import generate

DB_PATH = Path(__file__).parent.parent/"data"/"dex.db"

KEEP_RECENT = 6 #size of the raw windoe - must watch n_recent in build_context

SCHEMA = """
    CREATE TABLE IF NOT EXISTS summaries(
        session_id TEXT PRIMARY KEY,  --one running summary per session
        summary TEXT NOT NULL DEFAULT '', --the compressed convo so far
        last_summarized_id INTEGER NOT NULL DEFAULT 0, --highest messages.id folded in (the boundary)
        updated_at TEXT NOT NULL DEFAULT (datetime('now'))
    )
"""

SUMMARIZE_PROMPT = (
    "You maintain a running summary of a conversation between Dev and his AI, Dex.\n\n"
    "Always refer to the user as Dev, never as 'a user' or 'the user'.\n\n"
    "Existing summary (may be empty):\n{old_summary}\n\n"
    "New messages that just scrolled out of recent view:\n{turns}\n\n"
    "Rewrite the running summary so it incorporates the new messages.\n\n"
    "Keep it CONCISE (a short paragraph), factual, and in the third person about the conversation.\n\n"
    "Keep only what matters later: topics Dev discussed, decisions and personal things Dev shared.\n\n"
    "Skip small talk and trivia (math, general-knowledge questions). Maximum 80 words.\n\n"
    "Output ONLY the updated summary — no preamble, no commentary.\n\n"
)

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

#if any old messages have scrolled out of the 6-message window and arent in the summary yet, ask the llm to merge them into the summary, then save the new summary and remember how far we have summarized    
def summarize_if_needed(session_id:str,keep_recent:int=6):
    state = get_summary(session_id) #{"summary":.......,"last_summarized_id":......}
    aged = get_messages_to_summarize(session_id,state["last_summarized_id"],keep_recent)
    if not aged:
        return 
    turn_text = "\n".join(f"{r['role']}:{r['content']}" for r in aged)
    # \n joined after each line
    prompt = SUMMARIZE_PROMPT.format(
        old_summary = state["summary"] or "none yet",
        turns = turn_text,
    )
    
    new_summary = generate(prompt,system="you write concise running summaries.").strip()
    
    new_last_id = aged[-1]["id"]
    save_summary(session_id,new_summary,new_last_id)