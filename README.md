# DEX — Dev's Engineering Xtension

A **local-first, private AI agent** with persistent memory. Dex runs on your own machine: a quantized LLM for generation, local embeddings for semantic recall, and a from-scratch Retrieval-Augmented Generation (RAG) pipeline — **no frameworks, and by default no data leaving your device.** For hard one-off questions you can opt into a cloud "smart mode", which sends only that single message.

Built as a hands-on learning project in data & AI engineering: every layer is written and understood from first principles (plain SQLite, raw cosine similarity, a hand-rolled RAG assembler, recursive summarization) rather than glued together from libraries.

---

## What it does
Dex remembers, using three kinds of memory that mirror how real agents work:
- **The Ledger** — a verbatim, chronological record of every message (SQLite). The source of truth.
- **Semantic Memory** — durable facts about Dev, extracted automatically after each turn and stored as embedding vectors, retrieved by *meaning* rather than keywords.
- **Running Summary** — older messages that scroll out of the recent window are compressed into a short per-session summary, so long conversations never blow the context window.

On each turn, Dex assembles a context of **running summary → relevant facts → last 6 messages**, adds his persona, and sends it to a local LLM.

Dex has **two brains**:
- **Local (default)** — Ollama on your machine, with full memory.
- **Smart (`/smart <question>`)** — a 120B cloud model via Groq. Only the persona and that one question are sent: no summary, no memories, no conversation history. Each smart message is a standalone Q&A, and replies are labelled **Dex · ☁️ smart** so you always know what left your machine.

The chat API is protected with a **bearer token**, so only you can talk to Dex.

---

## Architecture
```
┌──────────────────────────────────────────────────────────┐
│  Web UI  (static/index.html)                              │
│  fetch() → /chat with "Authorization: Bearer <token>"     │
│  renders replies as Markdown (escaped first, XSS-safe)    │
└───────────────────────────┬──────────────────────────────┘
                            │ HTTP POST /chat
┌───────────────────────────▼──────────────────────────────┐
│  FastAPI server  (server.py)                              │
│  token check (Depends) → validation → routing             │
└───────────────────────────┬──────────────────────────────┘
                            │ chat(session_id, text)
┌───────────────────────────▼──────────────────────────────┐
│  Orchestration engine  (engine.py)                        │
│    "/smart ..."  → persona.md + question → cloud LLM      │
│    otherwise     → summary + facts + recent turns         │
│                    + persona1b.md → local LLM             │
│    then (both):  log turns → summarize → extract facts    │
└──────┬───────────────────────────────────┬───────────────┘
       │                                   │
┌──────▼─────────────────┐      ┌──────────▼────────────────┐
│  Memory layer          │      │  LLM client  (llm.py)     │
│  ledger.py     (SQL)   │      │  mode="local"             │
│  embedder.py           │      │    → Ollama  :11434       │
│  vector_store.py       │      │  mode="smart"             │
│  ingest.py   (facts)   │      │    → Groq (OpenAI-style   │
│  summarizer.py         │      │      API, gpt-oss-120b)   │
│  context.py    (RAG)   │      └───────────────────────────┘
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
| `llm.py` | LLM client. `generate(prompt, system, mode)` → `_ollama_generate` (local) or `_groq_generate` (smart). |
| `engine.py` | `parse_mode` (`/smart` prefix) + `chat()` — routes to local (with memory) or smart (prompt-only), then logs, summarizes, extracts. |
| `server.py` | FastAPI app — `POST /chat` (bearer-token protected), `GET /` (UI), docs at `/docs`. Creates all tables on startup. |
| `persona1b.md` | Short persona for the local small model (second-person, anti-invention rules). |
| `persona.md` | Full persona (three operating modes) used by the smart cloud model. |
| `static/index.html` | Self-contained chat UI: token prompt (stored in the browser), smart-mode label, safe Markdown rendering. |
| `.env` *(not in git)* | Secrets: `DEX_TOKEN`, `GROQ_API_KEY`. |

---

## Tech stack
- **Python 3.10+**
- **SQLite** — ledger, vector storage (vectors as JSON), running summaries
- **sentence-transformers** (all-MiniLM-L6-v2) — local CPU embeddings
- **Ollama** (llama3.2:3b, quantized) — local LLM runtime
- **Groq** (`openai/gpt-oss-120b`, free tier) — optional cloud "smart mode"
- **FastAPI + Uvicorn** — API layer, `HTTPBearer` auth
- **python-dotenv** — loads secrets from `.env`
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

# 3. Secrets — generate a token for the chat API
python -c "import secrets; print(secrets.token_urlsafe(32))"
```
Create a `.env` file in the project root (it's gitignored — never commit it):
```
DEX_TOKEN=<the token you just generated>
GROQ_API_KEY=<your key from console.groq.com>   # optional, only for /smart
```
```bash
# 4. Run
python -m uvicorn server:app --reload
```
Open **http://127.0.0.1:8000**. The first message asks for your token (paste only the value); the browser remembers it. The interactive API lives at **http://127.0.0.1:8000/docs** (use the 🔒 Authorize button). The SQLite database (`data/dex.db`) and the embedding model are created/downloaded automatically on first run.

### Using smart mode
Start a message with `/smart`:
```
/smart explain how Kadane's algorithm works
```
Only the persona and that question go to the cloud. Follow-ups need their own context (smart mode has no memory by design). If a token leaks, generate a new one, update `.env`, restart — the page will ask for the new one.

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
- [x] Orchestration engine (chat loop)
- [x] FastAPI server + web chat UI, tables created on startup
- [x] Graceful 503 when the model is down (also covers cloud rate limits)
- [x] Phone access over LAN and Tailscale
- [x] **Auth on `/chat`** — bearer token in `.env`, constant-time comparison, 401 on bad/missing token
- [x] **Smart mode** — `/smart` prefix → Groq, prompt-only (data minimization), labelled in the UI
- [x] **Markdown rendering** in the chat UI, HTML-escaped first so model output can't inject scripts

### Next
**Usability**
- [ ] Background summarize + ingest — return the reply immediately, run housekeeping after (currently 3 LLM calls per turn)
- [ ] Resumable sessions — remember the session in the browser, "New chat" button, maybe a past-sessions sidebar
- [ ] Streaming replies — `stream=True` + server-sent events, words appear as they're generated

**Safety**
- [ ] HTTPS on the LAN (the token currently travels unencrypted over Wi-Fi; Tailscale is already encrypted)

**Data engineering**
- [ ] DuckDB analytics over the ledger — OLAP vs OLTP: messages per day, topics over time, reply lengths *(explored in a local scratch script — "Dex Wrapped" — not yet part of the repo)*

**Networking**
- [ ] Replace Tailscale with raw WireGuard / Headscale — zero third party

**New project**
- [ ] Phone assistant spin-off — voice command → Android intents (call, alarm, note, open app); intent routing with the embedder + constrained JSON output

### Known limits
- With a 3B model on CPU, fact extraction is over-eager (saves one-off actions, sometimes mixes up who said what) and Dex occasionally hallucinates. Parked fix: a code-side gate before extraction (skip questions / messages without "I/my") and a validator after (must start with "Dev ", reject negations and code).
- Smart mode has no memory by design, and the Groq free tier allows ~100 requests/day.
- `search()` returns `(score, text)` without the row id, so dedup updates match on text. Clean fix: return the id and match on the primary key.

---

## Design philosophy
Local-first, private by default, and built to be understood. No orchestration frameworks hiding the mechanics — the memory, retrieval, summarization, and RAG logic are all hand-written so the system is fully transparent and hackable. When data does leave the machine, it's explicit, minimal, and labelled.

> *Upwards and onwards.*
