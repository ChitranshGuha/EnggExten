# DEX — Dev's Engineering Xtension

A **local-first, private AI agent** with persistent two-tier memory. Dex runs entirely on your own machine: a quantized LLM for generation, local embeddings for semantic recall, and a from-scratch Retrieval-Augmented Generation (RAG) pipeline — **no cloud, no frameworks, no data leaving your device.**

Built as a hands-on learning project in data & AI engineering: every layer is written and understood from first principles (plain SQLite, raw cosine similarity, a hand-rolled RAG assembler) rather than glued together from libraries.

---

## What it does
Dex remembers. Two kinds of memory, mirroring how real agents work:
-**The Ledger** — a verbatim, chronological record of every message (SQLite). The source of truth.
-**Semantic Memory** — important facts stored as embedding vectors, retrieved by *meaning* rather than keywords.
On each turn, Dex pulls recent conversation from the Ledger, finds semantically relevant facts from the vector store, stitches them into context, and feeds that to a local LLM.

---

## Architecture
```
┌──────────────────────────────────────────────────────────┐
│  Web UI  (static/index.html)  — browser, fetch() → /chat  │
└───────────────────────────┬──────────────────────────────┘
                            │ HTTP POST /chat
┌───────────────────────────▼──────────────────────────────┐
│  FastAPI server  (server.py)  — validation, routing       │
└───────────────────────────┬──────────────────────────────┘
                            │ chat(session_id, text)
┌───────────────────────────▼──────────────────────────────┐
│  Orchestration engine  (engine.py)                        │
│    1. log user turn        4. call LLM                    │
│    2. build RAG context    5. log reply                   │
│    3. persona + context                                   │
└──────┬───────────────────────────────────┬───────────────┘
       │                                   │
┌──────▼─────────────┐          ┌──────────▼────────────────┐
│  Memory layer      │          │  LLM client  (llm.py)     │
│  ledger.py  (SQL)  │          │  generate(mode="local")   │
│  embedder.py       │          │    → Ollama  :11434       │
│  vector_store.py   │          │  mode="smart" → cloud     │
│  context.py (RAG)  │          │    (seam, not yet built)  │
└────────────────────┘          └───────────────────────────┘

```

---

## Project structure
| File | Role |
| :--- | :--- |
| memory/ledger.py | SQLite ledger — add_message, get_recent, init_db. Parameterized SQL, verbatim history. |
| memory/embedder.py | Text → 384-dim vectors via all-MiniLM-L6-v2 (CPU). embed, cosine_similarity. |
| memory/vector_store.py | Semantic store — add_memory (with 0.92 dedup), search (brute-force cosine kNN). |
| memory/context.py | build_context — assembles recent turns + relevant facts (relevance floor 0.25) into one prompt block. |
| llm.py | HTTP client for the LLM. generate(prompt, system, mode); dispatches local (Ollama) / smart (cloud, parked). |
| engine.py | chat() — the orchestration loop tying memory → context → LLM → logging. || server.py | FastAPI app — POST /chat, GET / (UI), auto docs at /docs. |
| static/index.html | Self-contained futuristic chat UI (no external deps). |

---

## Tech stack
- **Python 3.11+**
- **SQLite** — transactional ledger + vector storage (vectors as JSON)
- **sentence-transformers** (all-MiniLM-L6-v2) — local CPU embeddings
- **Ollama** (llama3.2:1b, quantized) — local LLM runtime
- **FastAPI + Uvicorn** — API layer
- Vanilla HTML/CSS/JS — frontend, zero external assets

---

## Setup
```bash
# 1. Environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1        # Windows
# source .venv/bin/activate         # macOS/Linux
pip install -r requirements.txt


# 2. LLM runtime — install Ollama from https://ollama.com/download, then:
ollama pull llama3.2:1b


# 3. Run
python -m uvicorn server:app --reload
```
Open **http://127.0.0.1:8000** for the chat UI, or **http://127.0.0.1:8000/docs** for the interactive API.The SQLite database (`data/dex.db`) and the embedding model are created/downloaded automatically on first run.

### Talk to Dex from your phone (same Wi-Fi)
```bash
python -m uvicorn server:app --host 0.0.0.0 --port 8000
```
Then browse to `http://<your-computer-LAN-IP>:8000` from a device on the same network (allow the port through your firewall).---## Status & roadmap**Built & working**
[x] SQLite ledger (verbatim memory)
[x] Local embeddings + cosine similarity
[x] Vector store with semantic deduplication
[x] RAG context assembly (relevance-filtered)
[x] LLM client with dual-mode (local / smart) seam
[x] Orchestration engine (chat loop)
[x] FastAPI server + web chat UI
**Next**
[ ] Cloud backend for mode="smart" (API fallback for harder tasks) + secrets management
[ ] Graceful error handling (clean 503 instead of raw 500 when the model is down)
[ ] Token streaming (stream=True) for live, typed-out replies
[ ] Context-bloat management (sliding window + recursive summarization)
[ ] Remote access from anywhere via WireGuard / Tailscale (zero-trust overlay)

---

## Design philosophy
Local-first, private by default, and built to be understood. No orchestration frameworks hiding the mechanics — the memory, retrieval, and RAG logic are all hand-written so the system is fully transparent and hackable.

> *Upwards and onwards.*