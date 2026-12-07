"""Retriever module for DeskPilot (Stage 2: Plain RAG).

Loads the persisted FAISS vector index and provides a clean retrieval function
returning formatted chunk dictionaries with text, source, and category.
"""

from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document

try:
    from src.config import INDEX_DIR
    from src.embeddings import get_embeddings
except ImportError:
    from config import INDEX_DIR
    from embeddings import get_embeddings


@lru_cache(maxsize=1)
def get_vectorstore(index_dir: Optional[str] = None) -> FAISS:
    """Load the saved FAISS index from disk.

    Args:
        index_dir: Path to directory containing index.faiss. Defaults to INDEX_DIR from config.

    Returns:
        FAISS vectorstore instance.
    """
    target_dir = str(index_dir or INDEX_DIR)
    if not (Path(target_dir) / "index.faiss").exists():
        try:
            from src.ingest import run_ingest
        except ImportError:
            from ingest import run_ingest
        return run_ingest(index_dir=target_dir)
    # allow_dangerous_deserialization=True is fine because we load only our own index file.
    return FAISS.load_local(
        target_dir,
        get_embeddings(),
        allow_dangerous_deserialization=True,
    )


# Alias for backward compatibility with earlier tests and scripts
load_vector_store = get_vectorstore


def retrieve(
    query: str,
    category: Optional[str] = None,
    k: int = 4,
) -> List[Dict[str, Any]]:
    """Retrieve top-k relevant document chunks for a query.

    Args:
        query: User search query or question.
        category: Optional category filter (e.g. "HR" or "IT").
        k: Number of results to return (defaults to 4).

    Returns:
        List of dicts with keys "text", "source", "category".
    """
    vectorstore = get_vectorstore()

    if category:
        # If category is given, pass filter={"category": category} and fetch_k=20
        # to similarity_search so the filter still returns k results.
        docs = vectorstore.similarity_search(
            query=query,
            k=k,
            filter={"category": category},
            fetch_k=20,
        )
    else:
        docs = vectorstore.similarity_search(
            query=query,
            k=k,
        )

    results: List[Dict[str, Any]] = []
    for doc in docs:
        source = doc.metadata.get("source") or doc.metadata.get("filename", "")
        category_val = doc.metadata.get("category", "")
        results.append(
            {
                "text": doc.page_content,
                "source": source,
                "category": category_val,
            }
        )
    return results


def retrieve_with_scores(
    query: str,
    k: int = 3,
) -> List[Tuple[Document, float]]:
    """Retrieve relevant documents along with similarity distance scores."""
    vectorstore = get_vectorstore()
    return vectorstore.similarity_search_with_score(query=query, k=k)
