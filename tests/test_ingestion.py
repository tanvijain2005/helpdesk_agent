"""Tests for document storage, categorization, embeddings, and retrieval."""

from pathlib import Path

# Import FAISS first to ensure OpenMP runtime initializes cleanly on Windows
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import FastEmbedEmbeddings

from src.config import INDEX_DIR
from src.embeddings import get_embeddings
from src.ingest import CATEGORY_MAPPING
from src.retriever import load_vector_store


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = PROJECT_ROOT / "data" / "docs"
GAPS_FILE = PROJECT_ROOT / "data" / "GAPS.md"


def test_docs_present():
    """Verify all 5 Northwind Labs documents and GAPS.md exist."""
    assert DOCS_DIR.exists(), "data/docs directory must exist"
    assert GAPS_FILE.exists(), "data/GAPS.md must exist"

    expected_docs = {
        "leave_policy.md",
        "wfh_policy.md",
        "vpn_setup.md",
        "password_reset.md",
        "hardware_policy.md",
    }
    actual_docs = {f.name for f in DOCS_DIR.glob("*.md")}
    assert expected_docs.issubset(actual_docs), f"Missing docs: {expected_docs - actual_docs}"

    # Ensure GAPS.md is not in data/docs
    assert "GAPS.md" not in actual_docs, "GAPS.md must NOT be inside data/docs"


def test_category_mapping():
    """Verify filename to category mapping rules."""
    assert CATEGORY_MAPPING.get("leave_policy.md") == "HR"
    assert CATEGORY_MAPPING.get("wfh_policy.md") == "HR"
    assert CATEGORY_MAPPING.get("vpn_setup.md") == "IT"
    assert CATEGORY_MAPPING.get("password_reset.md") == "IT"
    assert CATEGORY_MAPPING.get("hardware_policy.md") == "IT"


def test_embeddings_instance():
    """Verify get_embeddings returns a working FastEmbedEmbeddings instance."""
    embeddings = get_embeddings()
    assert isinstance(embeddings, FastEmbedEmbeddings)

    vector = embeddings.embed_query("test query")
    assert isinstance(vector, list)
    assert len(vector) == 384, f"Expected 384 dimensions, got {len(vector)}"


def test_retrieval_with_category_filter():
    """Verify vector search with category filter returns matching HR documents."""
    vector_store = load_vector_store()
    results = vector_store.similarity_search(
        "casual leave",
        filter={"category": "HR"},
        fetch_k=20,
    )

    assert len(results) > 0, "Expected at least 1 HR match for 'casual leave'"
    for doc in results:
        assert doc.metadata.get("category") == "HR", f"Expected category HR, got {doc.metadata.get('category')}"
        assert doc.metadata.get("source") in {"leave_policy.md", "wfh_policy.md"}
