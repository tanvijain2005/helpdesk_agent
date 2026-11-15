"""Tests for document loading, splitting, and retrieval."""

from langchain_core.documents import Document
from src.config import settings
from src.ingest import load_documents, split_documents


def test_load_documents():
    """Verify that fake company docs are loaded properly."""
    docs = load_documents(settings.docs_dir)
    assert len(docs) >= 5, "Expected at least 5 markdown documents in data/docs"

    filenames = [doc.metadata.get("filename") for doc in docs]
    assert "it_vpn_and_network.md" in filenames
    assert "it_hardware_and_software.md" in filenames
    assert "it_security_and_passwords.md" in filenames
    assert "hr_policies_and_benefits.md" in filenames
    assert "finance_expense_policy.md" in filenames


def test_split_documents():
    """Verify that documents are split into smaller chunks with overlap."""
    sample_doc = Document(
        page_content="Header\n\n" + "This is a sentence for testing chunking. " * 30,
        metadata={"filename": "sample.md"},
    )
    chunks = split_documents([sample_doc], chunk_size=200, chunk_overlap=50)
    assert len(chunks) > 1, "Long document should be split into multiple chunks"
    for chunk in chunks:
        assert chunk.metadata["filename"] == "sample.md"

