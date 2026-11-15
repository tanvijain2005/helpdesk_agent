"""Document ingestion pipeline for DeskPilot.

This script reads company policy and IT helpdesk documents from data/docs/,
splits them into smaller chunks, embeds them with local HuggingFace embeddings,
and stores them in a FAISS vector index saved to disk.
"""

from pathlib import Path
from typing import List

from langchain_community.document_loaders import TextLoader
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from src.config import settings
from src.embeddings import get_embeddings


def load_documents(docs_dir: Path) -> List[Document]:
    """Find and read all markdown and text documents from the docs directory.

    Args:
        docs_dir: Path object pointing to the directory containing documents.

    Returns:
        List of LangChain Document objects with content and file metadata.
    """
    if not docs_dir.exists():
        raise FileNotFoundError(
            f"Documents directory not found at: {docs_dir.resolve()}.\n"
            f"Please create the directory and add documents before running ingestion."
        )

    # Search for all .md and .txt files in the directory
    doc_paths = list(docs_dir.glob("*.md")) + list(docs_dir.glob("*.txt"))
    if not doc_paths:
        raise ValueError(f"No .md or .txt files found in {docs_dir.resolve()}.")

    documents: List[Document] = []
    for path in sorted(doc_paths):
        # Explicitly use utf-8 encoding to avoid Windows codepage errors
        loader = TextLoader(str(path), encoding="utf-8")
        loaded_docs = loader.load()

        # Add helpful metadata such as the filename for citation
        for doc in loaded_docs:
            doc.metadata["filename"] = path.name
            documents.append(doc)

    return documents


def split_documents(
    documents: List[Document],
    chunk_size: int = 600,
    chunk_overlap: int = 120,
) -> List[Document]:
    """Split documents into smaller, overlapping chunks.

    Why chunking matters:
      1. Embedding models work best on smaller, focused passages.
      2. LLMs have context size limits; smaller chunks retrieve only relevant facts.
      3. Overlap prevents information at chunk boundaries from being cut in half.

    Args:
        documents: Raw documents loaded from disk.
        chunk_size: Maximum number of characters per chunk.
        chunk_overlap: Number of characters shared between adjacent chunks.

    Returns:
        List of chunked Document objects.
    """
    # RecursiveCharacterTextSplitter tries splitting by headers first,
    # then paragraphs, sentences, and words to keep semantic blocks together.
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n## ", "\n### ", "\n\n", "\n", " ", ""],
    )
    return text_splitter.split_documents(documents)


def build_and_save_index(
    chunks: List[Document],
    output_dir: Path,
) -> FAISS:
    """Embed chunks using local embeddings and save the FAISS index to disk.

    Args:
        chunks: List of document chunks to vectorize.
        output_dir: Directory where the FAISS index files should be written.

    Returns:
        The populated FAISS vector store object.
    """
    print(f"Generating embeddings for {len(chunks)} chunks using {settings.embedding_model}...")
    embeddings = get_embeddings()

    # FAISS.from_documents takes text chunks, computes embedding vectors,
    # and constructs an in-memory index for fast similarity search.
    vector_store = FAISS.from_documents(chunks, embeddings)

    # Ensure target directory exists before saving
    output_dir.mkdir(parents=True, exist_ok=True)
    vector_store.save_local(str(output_dir))
    print(f"FAISS index successfully saved to: {output_dir.resolve()}")

    return vector_store


def run_ingestion() -> FAISS:
    """Main orchestration function for document ingestion."""
    print("=" * 60)
    print("DeskPilot: Starting Document Ingestion")
    print("=" * 60)

    # 1. Load raw markdown documents
    docs = load_documents(settings.docs_dir)
    print(f"Loaded {len(docs)} document(s) from {settings.docs_dir}")

    # 2. Split into chunks
    chunks = split_documents(docs)
    print(f"Created {len(chunks)} text chunks (avg ~{sum(len(c.page_content) for c in chunks)//len(chunks)} chars each)")

    # 3. Create FAISS vector store and persist to disk
    vector_store = build_and_save_index(chunks, settings.faiss_index_dir)

    print("=" * 60)
    print("Ingestion completed successfully!")
    print("=" * 60)
    return vector_store


if __name__ == "__main__":
    run_ingestion()

