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

from langchain_community.vectorstores import FAISS
try:
    from src.config import INDEX_DIR
    from src.embeddings import get_embeddings
except ImportError:
    from config import INDEX_DIR
    from embeddings import get_embeddings


def check_ingestion() -> None:
    """Load index, run filtered similarity search, and print results."""
    print(f"Loading FAISS index from: {INDEX_DIR}")
    embeddings = get_embeddings()
    vector_store = FAISS.load_local(
        str(INDEX_DIR),
        embeddings,
        allow_dangerous_deserialization=True,
    )

    query = "casual leave"
    print(f"Running similarity search for query: '{query}'")
    print("Filter: {'category': 'HR'}, fetch_k: 20\n")

    results = vector_store.similarity_search(
        query,
        filter={"category": "HR"},
        fetch_k=20,
    )

    print(f"Total results retrieved: {len(results)}\n" + "=" * 60)
    for idx, doc in enumerate(results, start=1):
        source = doc.metadata.get("source", "Unknown")
        first_100 = doc.page_content[:100]
        print(f"Result #{idx}")
        print(f"Source: {source}")
        print(f"First 100 chars:\n{first_100}")
        print("-" * 60)


if __name__ == "__main__":
    check_ingestion()

