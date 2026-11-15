"""Convenience script to run the document ingestion pipeline.

Usage:
    uv run python scripts/run_ingest.py
"""

import sys
from pathlib import Path

# Ensure project root is in Python module search path
project_root = Path(__file__).resolve().parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from src.ingest import run_ingestion

if __name__ == "__main__":
    run_ingestion()

