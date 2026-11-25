"""Tests for configuration settings."""

from src.config import EMBEDDING_MODEL, GROQ_API_KEY, INDEX_DIR, LLM_MODEL


def test_config_variables():
    """Verify that configuration settings load expected non-empty values."""
    assert isinstance(GROQ_API_KEY, str) and len(GROQ_API_KEY) > 0, "GROQ_API_KEY should be configured"
    assert isinstance(LLM_MODEL, str) and len(LLM_MODEL) > 0, "LLM_MODEL should be non-empty"
    assert isinstance(EMBEDDING_MODEL, str) and len(EMBEDDING_MODEL) > 0, "EMBEDDING_MODEL should be non-empty"
    assert isinstance(INDEX_DIR, str) and len(INDEX_DIR) > 0, "INDEX_DIR should be non-empty"


def test_embedding_model_setting():
    """Verify default embedding model is sentence-transformers/all-MiniLM-L6-v2."""
    assert EMBEDDING_MODEL == "sentence-transformers/all-MiniLM-L6-v2"
