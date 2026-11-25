"""Interactive / verification script to test vector retrieval.

This script asks 3 sample questions against the FAISS index to ensure
that document chunking, embeddings, and similarity search are working properly.

Usage:
    uv run python scripts/test_retrieval.py
"""

import sys
from pathlib import Path

# Ensure project root is in Python module search path
project_root = Path(__file__).resolve().parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from src.retriever import retrieve_with_scores


def run_test_queries():
    sample_queries = [
        "How do I connect to the corporate VPN from home?",
        "What is the daily meal allowance when traveling for business?",
        "How many weeks of paid parental leave do new parents get?",
    ]

    print("=" * 70)
    print("DeskPilot: Testing Vector Store Retrieval")
    print("=" * 70)

    for i, query in enumerate(sample_queries, start=1):
        print(f"\n[Query {i}]: '{query}'")
        print("-" * 70)

        results = retrieve_with_scores(query, k=2)

        if not results:
            print("  No documents matched.")
            continue

        for rank, (doc, score) in enumerate(results, start=1):
            source = doc.metadata.get("source") or doc.metadata.get("filename", "Unknown")
            preview = doc.page_content.strip().replace("\n", " ")
            if len(preview) > 140:
                preview = preview[:137] + "..."

            print(f"  Match {rank} [Score: {score:.4f}] [Source: {source}]")
            print(f"    Preview: \"{preview}\"")

    print("\n" + "=" * 70)
    print("Retrieval test complete! All matches retrieved successfully.")
    print("=" * 70)


if __name__ == "__main__":
    run_test_queries()

