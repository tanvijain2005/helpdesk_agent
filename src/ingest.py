"""Document ingestion pipeline for Northwind Labs helpdesk knowledge base.

Loads policy documents from data/docs/, splits them into chunks with metadata,
embeds them with FastEmbed, and builds/saves a persistent FAISS index.
"""

from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional

from langchain_community.document_loaders import TextLoader
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

try:
    from src.config import INDEX_DIR
    from src.embeddings import get_embeddings
except ImportError:
    from config import INDEX_DIR
    from embeddings import get_embeddings

# Category comes from a simple dict mapping filename -> "HR" or "IT" (hardware_policy is IT)
CATEGORY_MAPPING: Dict[str, str] = {
    "leave_policy.md": "HR",
    "wfh_policy.md": "HR",
    "vpn_setup.md": "IT",
    "password_reset.md": "IT",
    "hardware_policy.md": "IT",
}


def run_ingest(
    docs_dir: Optional[Path] = None,
    index_dir: Optional[str] = None,
) -> FAISS:
    """Load documents, split into chunks, embed, and save FAISS index.

    Note: The first run downloads the embedding model (FastEmbed weights) to the local cache.
    """
    project_root = Path(__file__).resolve().parent.parent
    docs_path = docs_dir or (project_root / "data" / "docs")
    target_index_dir = index_dir or INDEX_DIR

    # Load every .md in data/docs/
    md_files = sorted(docs_path.glob("*.md"))
    if not md_files:
        raise ValueError(f"No markdown (.md) documents found in {docs_path}")

    # Note: The first run downloads the embedding model to local cache
    embeddings = get_embeddings()

    # Split with RecursiveCharacterTextSplitter (chunk_size 500, overlap 50)
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50,
    )

    all_chunks: List[Document] = []
    category_counts: Counter = Counter()

    for filepath in md_files:
        filename = filepath.name
        category = CATEGORY_MAPPING.get(filename, "IT")

        loader = TextLoader(str(filepath), encoding="utf-8")
        loaded_docs = loader.load()

        for doc in loaded_docs:
            chunks = splitter.split_documents([doc])
            for chunk in chunks:
                # Each chunk gets metadata: source (filename) and category
                chunk.metadata = {
                    "source": filename,
                    "category": category,
                }
                all_chunks.append(chunk)
                category_counts[category] += 1

    # Build FAISS index with FAISS.from_documents and save it with save_local(INDEX_DIR)
    # Re-running overwrites the old index
    vector_store = FAISS.from_documents(all_chunks, embeddings)

    save_path = Path(target_index_dir)
    save_path.mkdir(parents=True, exist_ok=True)
    vector_store.save_local(str(save_path))

    # Print totals: docs, chunks, and chunks per category
    print(f"Total documents loaded: {len(md_files)}")
    print(f"Total chunks created: {len(all_chunks)}")
    print("Chunks per category:")
    for cat in sorted(category_counts.keys()):
        print(f"  {cat}: {category_counts[cat]}")

    return vector_store


# Backward compatibility alias
run_ingestion = run_ingest


if __name__ == "__main__":
    run_ingest()
