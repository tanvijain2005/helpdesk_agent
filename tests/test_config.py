"""Tests for configuration settings."""

from pathlib import Path
from src.config import Settings


def test_default_settings():
    """Verify that default settings initialize with sensible values."""
    config = Settings()
    assert config.embedding_model == "sentence-transformers/all-MiniLM-L6-v2"
    assert config.retriever_k == 3
    assert isinstance(config.docs_dir, Path)
    assert isinstance(config.faiss_index_dir, Path)


def test_groq_configured_check():
    """Verify the Groq configuration checker method."""
    # When no key or placeholder is set
    cfg_empty = Settings(groq_api_key="")
    assert not cfg_empty.is_groq_configured()

    cfg_placeholder = Settings(groq_api_key="your_groq_api_key_here")
    assert not cfg_placeholder.is_groq_configured()

    # When an actual key is present
    cfg_real = Settings(groq_api_key="gsk_1234567890abcdef")
    assert cfg_real.is_groq_configured()

