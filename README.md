# DeskPilot

A self-correcting internal helpdesk agent built with LangChain, LangGraph, FAISS, and Groq.

## Setup Instructions

### 1. Install Dependencies
Make sure you have [uv](https://github.com/astral-sh/uv) installed, then run:

```bash
uv sync
```

### 2. Configure Environment Variables
Copy `.env.example` to `.env` and fill in your Groq API key:

```bash
cp .env.example .env
```

Edit `.env`:
```ini
GROQ_API_KEY=gsk_your_actual_key_here
LLM_MODEL=llama-3.1-8b-instant
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
INDEX_DIR=faiss_index
```

### 3. Verify Setup (Stage 0)
Run the hello verification script:

```bash
uv run python -m scripts.hello
```

### 4. Run the UI
Start the Streamlit app from the project root:

```bash
uv run streamlit run app.py
```

## Known limitations
- Approvals use one shared demo password. A real deployment would look up each employee's manager from the company directory and route the request to them; only the lookup step would change, not the graph. The Tickets page, past conversations and remembered facts are shared across all visitors in this demo.
