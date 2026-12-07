"""Configuration module for DeskPilot.

Loads environment variables from .env using python-dotenv and exposes
the settings required across the application.
"""

import logging
import os
from pathlib import Path
from dotenv import load_dotenv

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

# Locate the project root directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Load environment variables from the .env file in project root
ENV_FILE = PROJECT_ROOT / ".env"
load_dotenv(dotenv_path=ENV_FILE)

# Read settings from environment with st.secrets and default fallbacks
def _get_setting(key: str, default: str = "") -> str:
    val = os.getenv(key)
    if val is not None and val != "":
        return val
    try:
        import streamlit as st

        if key in st.secrets:
            return str(st.secrets[key])
    except Exception:
        pass
    return default


GROQ_API_KEY: str = _get_setting("GROQ_API_KEY", "").strip()
LLM_MODEL: str = _get_setting("LLM_MODEL", "llama-3.1-8b-instant").strip()
EMBEDDING_MODEL: str = _get_setting(
    "EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
).strip()
INDEX_DIR: str = _get_setting("INDEX_DIR", "faiss_index").strip()
DB_PATH: str = _get_setting("DB_PATH", "deskpilot.db").strip()
CHECKPOINT_DB: str = _get_setting("CHECKPOINT_DB", "checkpoints.db").strip()
MANAGER_PASSWORD: str = _get_setting("MANAGER_PASSWORD", "")

# Validate that a real GROQ_API_KEY is provided
if not GROQ_API_KEY or GROQ_API_KEY == "your_groq_api_key_here":
    raise ValueError(
        "\n" + "=" * 70 + "\n"
        "ERROR: GROQ_API_KEY is missing or unconfigured in .env!\n"
        "Please copy .env.example to .env and add your valid Groq API key:\n"
        "  1. Copy template: cp .env.example .env\n"
        "  2. Edit .env and set: GROQ_API_KEY=gsk_your_actual_key\n"
        + "=" * 70
    )
