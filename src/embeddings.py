"""Embeddings module for DeskPilot using FastEmbed.

Provides a unified get_embeddings() function returning FastEmbedEmbeddings
configured with EMBEDDING_MODEL from config.
"""

from functools import lru_cache
from langchain_community.embeddings import FastEmbedEmbeddings

try:
    from src.config import EMBEDDING_MODEL
except ImportError:
    from config import EMBEDDING_MODEL


@lru_cache(maxsize=1)
def get_embeddings() -> FastEmbedEmbeddings:
    """Return a cached FastEmbedEmbeddings instance using EMBEDDING_MODEL from config.

    Both ingest and retriever use this single function to ensure identical embedding models.
    """
    return FastEmbedEmbeddings(model_name=EMBEDDING_MODEL)
