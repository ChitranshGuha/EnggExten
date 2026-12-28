# DEX — Dev's Engineering Xtension

A **local-first, private AI agent** with persistent memory. Dex runs entirely on your own machine: a quantized LLM for generation, local embeddings for semantic recall, and a from-scratch Retrieval-Augmented Generation (RAG) pipeline — **no cloud, no frameworks, no data leaving your device.**

Built as a hands-on learning project in data & AI engineering: every layer is written and understood from first principles (plain SQLite, raw cosine similarity, a hand-rolled RAG assembler, recursive summarization) rather than glued together from libraries.

---

## What it does
Dex remembers, using three kinds of memory that mirror how real agents work:
- **The Ledger** — a verbatim, chronological record of every message (SQLite). The source of truth.
- **Semantic Memory** — durable facts about Dev, extracted automatically after each turn and stored as embedding vectors, retrieved by *meaning* rather than keywords.
- **Running Summary** — older messages that scroll out of the recent window are compressed into a short per-session summary, so long conversations never blow the context window.

On each turn, Dex assembles a context of **running summary → relevant facts → last 6 messages**, adds his persona, and sends it to a local LLM.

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
│    1. build context (summary + facts + recent turns)      │
│    2. persona + context → LLM → reply                     │
│    3. log user turn + reply to the ledger                 │
│    4. summarize turns that aged out of the window         │
│    5. extract durable facts from Dev's message            │
└──────┬───────────────────────────────────┬───────────────┘
       │                                   │
┌──────▼─────────────────┐      ┌──────────▼────────────────┐
│  Memory layer          │      │  LLM client  (llm.py)     │
│  ledger.py     (SQL)   │      │  generate(mode="local")   │
│  embedder.py           │      │    → Ollama  :11434       │
│  vector_store.py       │      │  mode="smart" → cloud     │
│  ingest.py   (facts)   │      │    (seam, not yet built)  │
│  summarizer.py         │      └───────────────────────────┘
│  context.py    (RAG)   │
└────────────────────────┘
```

---

## Project structure
| File | Role |
| :--- | :--- |
| `memory/ledger.py` | SQLite ledger — `add_message`, `get_recent`, `get_messages_to_summarize` (no-overlap window boundary). |
| `memory/embedder.py` | Text → 384-dim vectors via all-MiniLM-L6-v2 (CPU). `embed`, `cosine_similarity`. |
| `memory/vector_store.py` | Semantic store — `add_memory` (with 0.92 dedup), `search` (brute-force cosine kNN). |
| `memory/ingest.py` | After each turn, extracts durable third-person facts ("Dev …") from Dev's message into the vector store. |
| `memory/summarizer.py` | Running summary per session — `summarize_if_needed` folds aged-out turns into the summary (SQLite UPSERT). |
| `memory/context.py` | `build_context` — running summary + relevant facts (relevance floor 0.25) + last 6 messages. |
| `llm.py` | HTTP client for the LLM. `generate(prompt, system, mode)`; dispatches local (Ollama) / smart (cloud, parked). |
| `engine.py` | `chat()` — the orchestration loop tying memory → context → LLM → logging → summarize → ingest. |
| `server.py` | FastAPI app — `POST /chat`, `GET /` (UI), auto docs at `/docs`. Creates all tables on startup. |
| `persona1b.md` | Dex's persona for small models (short, second-person, anti-invention rules). `persona.md` is the full version. |
| `static/index.html` | Self-contained futuristic chat UI (no external deps). |

---

## Tech stack
- **Python 3.10+**
- **SQLite** — ledger, vector storage (vectors as JSON), running summaries
- **sentence-transformers** (all-MiniLM-L6-v2) — local CPU embeddings
- **Ollama** (llama3.2:3b, quantized) — local LLM runtime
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
ollama pull llama3.2:3b             # model name is set in llm.py (MODEL)

# 3. Run
python -m uvicorn server:app --reload
```
Open **http://127.0.0.1:8000** for the chat UI, or **http://127.0.0.1:8000/docs** for the interactive API. The SQLite database (`data/dex.db`) and the embedding model are created/downloaded automatically on first run.

### Talk to Dex from your phone
```bash
python -m uvicorn server:app --host 0.0.0.0 --port 8000
```
Then browse to `http://<your-computer-IP>:8000` from your phone — use the Wi-Fi IP on the same network, or the Tailscale IP from anywhere. Allow port 8000 through your firewall.

---

## Status & roadmap

### Built & working
- [x] SQLite ledger (verbatim memory)
- [x] Local embeddings + cosine similarity
- [x] Vector store with semantic deduplication
- [x] Automatic fact extraction (from Dev's messages only)
- [x] Recursive running summary (context-bloat management)
- [x] RAG context assembly: summary + relevant facts + recent window
- [x] LLM client with dual-mode (local / smart) seam
- [x] Orchestration engine (chat loop)
- [x] FastAPI server + web chat UI, tables created on startup
- [x] Graceful 503 when the model is down
- [x] Phone access over LAN and Tailscale

### Next
**Usability**
- [ ] Background summarize + ingest — return the reply immediately, run housekeeping after (currently 3 LLM calls per turn)
- [ ] Resumable sessions — remember the session in the browser, "New chat" button, maybe a past-sessions sidebar
- [ ] Streaming replies — `stream=True` + server-sent events, words appear as they're generated

**Safety**
- [ ] Auth on `/chat` — API token, so not everyone on the network can talk to Dex

**Smarter**
- [ ] Smart mode — cloud model behind the `mode="smart"` seam, `.env` secrets, decide what context may leave the machine

**Data engineering**
- [ ] DuckDB analytics over the ledger — OLAP vs OLTP: messages per day, topics over time, reply lengths

**Networking**
- [ ] Replace Tailscale with raw WireGuard / Headscale — zero third party

**New project**
- [ ] Phone assistant spin-off — voice command → Android intents (call, alarm, note, open app); intent routing with the embedder + constrained JSON output

### Known limits
- With a 3B model on CPU, fact extraction is over-eager (saves one-off actions, sometimes mixes up who said what) and Dex occasionally hallucinates. Parked fix: a code-side gate before extraction (skip questions / messages without "I/my") and a validator after (must start with "Dev ", reject negations and code).
- `search()` returns `(score, text)` without the row id, so dedup updates match on text. Clean fix: return the id and match on the primary key.

---

## Design philosophy
Local-first, private by default, and built to be understood. No orchestration frameworks hiding the mechanics — the memory, retrieval, summarization, and RAG logic are all hand-written so the system is fully transparent and hackable.

> *Upwards and onwards.*
