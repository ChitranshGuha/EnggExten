# memory/vector_store.py
import sqlite3, json
from pathlib import Path
from memory.embedder import embed, cosine_similarity

DB_PATH = Path(__file__).parent.parent / "data" / "dex.db"
DEDUP = 0.92

SCHEMA = """
CREATE TABLE IF NOT EXISTS memories (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    text        TEXT NOT NULL,              -- the fact, human-readable
    embedding   TEXT NOT NULL,              -- JSON string of the 384-float list
    created_at  TEXT NOT NULL DEFAULT (datetime('now'))
);
"""

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row #each row is dict-like (access by column name)
    return conn

def init_vectors():
    # TODO: open conn, executescript(SCHEMA), commit, close   (same pattern as ledger)
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute(SCHEMA)
    conn.commit()
    conn.close()

def search(query: str, k: int = 3) -> list:
    q_vec = embed(query)

    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute("SELECT id, text, embedding FROM memories")
    rows = cursor.fetchall()          # ALL rows — brute force
# [
#     <Row: id=1, text="Dev is a data engineer...", embedding='[0.02, -0.41, ...]'>,
#     <Row: id=2, text="Dev loves guitar...",       embedding='[0.11,  0.33, ...]'>,
#     <Row: id=3, text="Dev trains at the gym...",  embedding='[-0.5,  0.08, ...]'>,
# ]
    conn.close()
    results = []                                  # vector<pair<score,text>>
    for row in rows:
        stored = json.loads(row["embedding"])     # text → list[float] 
        # "[0.02, -0.41, ...]"  →  [0.02, -0.41, ...]
        score = cosine_similarity(q_vec, stored)  # compare query vs this memory
        results.append((score, row["text"]))      # push_back the pair

    results.sort(key=lambda r: r[0], reverse=True)  # sort by score, descending
    return results[:k]                              # top k

def add_memory(text: str) -> int | None:
    res = search(text, 1)                 # most similar existing memory, or []
    vec = embed(text)           # vec = [0.02, -0.41, 0.88, ...]   ← real Python list of floats
    blob = json.dumps(vec)      # blob = "[0.02, -0.41, 0.88, ...]" ← a STRING of characters

    conn = get_conn()
    cursor = conn.cursor()

    if res and res[0][0] >= DEDUP:                      # near-duplicate exists
        matched_text = res[0][1]                        # the row we're replacing
        cursor.execute(
            "UPDATE memories SET text = ?, embedding = ? WHERE text = ?",
            (text, blob, matched_text),
        )
        conn.commit()
        conn.close()
        print(f"[dedup] updated (score {res[0][0]:.3f}): {text}")
        return None                                     # no new row created
    else:
        cursor.execute(
            "INSERT INTO memories (text, embedding) VALUES (?, ?)",
            (text, blob),
        )
        new_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return new_id

