"""Retriever module for DeskPilot.

This module loads the persisted FAISS vector index and provides functions
to query the index and retrieve relevant context documents for user questions.
"""

from pathlib import Path
from typing import List, Optional, Tuple

from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_core.vectorstores import VectorStoreRetriever

from src.config import settings
from src.embeddings import get_embeddings


def load_vector_store(index_dir: Optional[Path] = None) -> FAISS:
    """Load the persisted FAISS vector store from disk.

    Args:
        index_dir: Optional path to the vector store directory.
                   Defaults to settings.faiss_index_dir.

    Returns:
        FAISS vector store ready for querying.

    Raises:
        FileNotFoundError: If the index files do not exist (run ingest.py first).
    """
    target_dir = index_dir or settings.faiss_index_dir
    faiss_file = target_dir / "index.faiss"

    if not faiss_file.exists():
        raise FileNotFoundError(
            f"FAISS index not found at '{target_dir.resolve()}'.\n"
            f"Please run the ingestion script first: python -m src.ingest"
        )

    # Note on 'allow_dangerous_deserialization=True':
    # FAISS saves metadata using Python's pickle format. LangChain requires
    # this explicit flag to prevent loading untrusted files from the internet.
    # Since this index is created locally on your machine, it is safe to load.
    embeddings = get_embeddings()
    return FAISS.load_local(
        str(target_dir),
        embeddings,
        allow_dangerous_deserialization=True,
    )


def get_retriever(k: Optional[int] = None) -> VectorStoreRetriever:
    """Get a LangChain retriever object configured for similarity search.

    Args:
        k: Number of documents to retrieve. Defaults to settings.retriever_k.

    Returns:
        VectorStoreRetriever instance.
    """
    top_k = k or settings.retriever_k
    vector_store = load_vector_store()
    return vector_store.as_retriever(search_kwargs={"k": top_k})


def retrieve_relevant_documents(
    query: str,
    k: Optional[int] = None,
) -> List[Document]:
    """Retrieve the top-k most relevant documents for a given query string.

    Args:
        query: User question or search query.
        k: Number of documents to return (defaults to settings.retriever_k).

    Returns:
        List of matching Document objects.
    """
    vector_store = load_vector_store()
    top_k = k or settings.retriever_k
    return vector_store.similarity_search(query=query, k=top_k)


def retrieve_with_scores(
    query: str,
    k: Optional[int] = None,
) -> List[Tuple[Document, float]]:
    """Retrieve relevant documents along with their similarity distance scores.

    Lower distance score in L2 distance indicates higher similarity (closer match).

    Args:
        query: User question or search query.
        k: Number of documents to return.

    Returns:
        List of (Document, score) tuples.
    """
    vector_store = load_vector_store()
    top_k = k or settings.retriever_k
    return vector_store.similarity_search_with_score(query=query, k=top_k)

