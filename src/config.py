"""Configuration module for DeskPilot.

Loads environment variables from .env using python-dotenv and exposes
the settings required across the application.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Locate the project root directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Load environment variables from the .env file in project root
ENV_FILE = PROJECT_ROOT / ".env"
load_dotenv(dotenv_path=ENV_FILE)

# Read settings from environment with default fallbacks
GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "").strip()
LLM_MODEL: str = os.getenv("LLM_MODEL", "llama-3.1-8b-instant").strip()
EMBEDDING_MODEL: str = os.getenv(
    "EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
).strip()
INDEX_DIR: str = os.getenv("INDEX_DIR", "faiss_index").strip()
DB_PATH: str = os.getenv("DB_PATH", "deskpilot.db").strip()
CHECKPOINT_DB: str = os.getenv("CHECKPOINT_DB", "checkpoints.db").strip()
MANAGER_PASSWORD: str = os.getenv("MANAGER_PASSWORD", "").strip()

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
