"""Local embeddings module for DeskPilot.

Groq provides high-speed text generation (LLM), but does NOT provide an
embeddings API endpoint. For vector search, we compute text embeddings locally
using Hugging Face sentence-transformers.
"""

from functools import lru_cache
from langchain_huggingface import HuggingFaceEmbeddings
from src.config import settings


@lru_cache(maxsize=1)
def get_embeddings() -> HuggingFaceEmbeddings:
    """Create and return a cached HuggingFaceEmbeddings instance.

    We use '@lru_cache(maxsize=1)' so Python keeps the loaded model in memory
    rather than reloading the weights from disk on every single function call.

    Settings used:
      - model_name: specified in .env (defaults to 'sentence-transformers/all-MiniLM-L6-v2')
      - device: 'cpu' ensures compatibility across all machines without needing GPU setup
      - normalize_embeddings: True normalizes vectors to unit length for cosine similarity
    """
    return HuggingFaceEmbeddings(
        model_name=settings.embedding_model,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )

