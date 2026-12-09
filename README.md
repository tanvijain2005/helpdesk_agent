# DeskPilot

A self-correcting internal HR & IT helpdesk agent built with **LangChain**, **LangGraph**, **FAISS**, **FastEmbed**, **Groq**, **SQLite**, and **Streamlit**.

**Live Demo:** https://deskpilot-tanvi.streamlit.app

## Features

- **Intent Routing:** Classifies queries into `HR`, `IT`, `web` (public IT/workplace tech info via DuckDuckGo), or `general` (greetings and polite off-topic refusals).
- **Self-Correcting RAG:** Retrieves category-filtered chunks from a local FAISS index (`data/docs/`), drops off-topic chunks, verifies claims against context (`check_supported` + `revise_answer`, up to 2 revisions), and checks usefulness (`check_useful` + `rewrite_query`, up to 2 rewrites).
- **Automated Ticketing & HITL Approvals:** Unanswered requests draft a structured ticket (`category`, `summary`, `priority`). Low/medium non-hardware tickets are created immediately in SQLite; `high` priority or `hardware` requests pause via LangGraph `interrupt` + `SqliteSaver` until a manager approves or rejects them.
- **Memory & Conversation Management:** Supports within-thread follow-up questions, session-scoped **Past conversations** (open, pin, delete with checkpoint cleanup), and session-scoped cross-thread employee context.
- **Multi-Page Streamlit UI:**
  - `app.py` — Chat interface with rate limiting, input validation, and sidebar conversation history.
  - `pages/1_Approvals.py` — Fail-closed, password-protected manager approval inbox (5-attempt lockout).
  - `pages/2_Tickets.py` — Filterable ticket dashboard with metrics.

## Project Structure

```text
helpdesk_agent/
├── app.py                     # Streamlit chat UI
├── pages/
│   ├── 1_Approvals.py         # Password-gated manager approval inbox
│   └── 2_Tickets.py           # Tickets table & filters
├── src/
│   ├── config.py              # Env / st.secrets config & logging
│   ├── db.py                  # SQLite persistence (tickets, approvals, conversations, memories)
│   ├── embeddings.py          # Cached FastEmbed embeddings
│   ├── graph.py               # LangGraph workflow, checkpointer, & CLI runner
│   ├── ingest.py              # Markdown loader, splitter, & FAISS indexer
│   ├── prompts.py             # RAG prompt & context formatter
│   └── retriever.py           # Cached FAISS loader (auto-builds on cold start)
├── data/docs/                 # Company HR & IT policy markdown docs
├── docs/graph.mmd             # Auto-generated Mermaid diagram of the graph
├── tests/                     # Pytest unit tests & isolated eval runner
├── .env.example               # Environment variable template
└── pyproject.toml             # Project dependencies (managed with uv)
```

## Setup Instructions

### 1. Install Dependencies
Make sure you have [uv](https://github.com/astral-sh/uv) installed, then run:

```bash
uv sync
```

### 2. Configure Environment Variables
Copy `.env.example` to `.env` and fill in your keys:

```bash
cp .env.example .env
```

Key variables in `.env` (or Streamlit `st.secrets` when deploying):
```ini
GROQ_API_KEY=gsk_your_actual_key_here
LLM_MODEL=llama-3.1-8b-instant
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
INDEX_DIR=faiss_index
DB_PATH=deskpilot.db
CHECKPOINT_DB=checkpoints.db
MANAGER_PASSWORD=your_manager_password
```

### 3. Build the Vector Index (Optional)
The app automatically builds `faiss_index/` from `data/docs/` on first retrieval if missing, or you can pre-build it manually:

```bash
uv run python -m src.ingest
```

## Running the App

### Streamlit UI
Start the app from the project root:

```bash
uv run streamlit run app.py
```

### CLI Commands
```bash
# Ask a single question (prints a thread_id)
uv run python -m src.graph "How many days of Casual Leave do full-time employees receive?"

# Continue an existing conversation thread
uv run python -m src.graph --thread <thread_id> "What about parental leave?"

# View tickets, pending approvals, or CLI remembered facts
uv run python -m src.graph --tickets
uv run python -m src.graph --pending
uv run python -m src.graph --memories

# Approve or reject a paused thread
uv run python -m src.graph --approve <thread_id>
uv run python -m src.graph --reject <thread_id>

# Reset local SQLite databases (deskpilot.db & checkpoints.db)
uv run python -m src.graph --reset-db

# Regenerate docs/graph.mmd
uv run python -m src.graph --draw
```

## Quality

### Unit Tests (Offline)
```bash
uv run pytest
```

### End-to-End Evaluations
Runs against temporary SQLite databases so your local `deskpilot.db` and `checkpoints.db` are untouched:
```bash
uv run python -m tests.test_cases
# Or run a single type:
uv run python -m tests.test_cases --only off_topic
```

### LangSmith Tracing (Optional)
To trace graph runs in LangSmith, add these variables to `.env`:
```ini
LANGSMITH_TRACING=true
LANGSMITH_API_KEY=lsv2_...
LANGSMITH_PROJECT=deskpilot
```
With no `LANGSMITH_API_KEY` set, the app runs normally without tracing.

## Known Limitations
- **Shared demo approvals & tickets:** Approvals use one shared demo password (`MANAGER_PASSWORD`), and the **Tickets** page is shared across all visitors in this demo. A production deployment would look up each employee's manager from a company directory and scope tickets by authenticated user.
- **Ephemeral storage on free-tier cloud hosts:** On Streamlit Community Cloud's free tier, idle apps go to sleep and spin up a fresh container from GitHub when woken up, which wipes runtime SQLite files (`deskpilot.db`, `checkpoints.db`). Normal browser reloads while the app is awake preserve your session via the `deskpilot_sid` cookie; persisting data across overnight sleep would require an external database (e.g., Postgres/Turso) or a persistent disk.
