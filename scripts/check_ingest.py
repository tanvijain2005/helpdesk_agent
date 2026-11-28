"""Verification script to test FAISS index ingestion with filtered similarity search.

Loads the FAISS index and runs a similarity search for "casual leave"
with filter={"category": "HR"} and fetch_k=20, printing each result's source
and first 100 characters.
"""

import sys
from pathlib import Path

# Ensure project root is on sys.path
project_root = Path(__file__).resolve().parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from src.retriever import retrieve


def check_ingestion() -> None:
    """Run filtered similarity search via src.retriever and print results."""
    query = "casual leave"
    print(f"Running similarity search for query: '{query}'")
    print("Filter: {'category': 'HR'}, fetch_k: 20\n")

    results = retrieve(query, category="HR")

    print(f"Total results retrieved: {len(results)}\n" + "=" * 60)
    for idx, doc in enumerate(results, start=1):
        print(f"Result #{idx}")
        print(f"Source: {doc['source']}")
        print(f"First 100 chars:\n{doc['text'][:100]}")
        print("-" * 60)


if __name__ == "__main__":
    check_ingestion()

