"""CLI question-answering script for DeskPilot (Stage 2: Plain RAG).

Takes a question from the command line, retrieves relevant document chunks,
constructs the grounded prompt, calls ChatGroq, and prints the answer along
with the sources used.

Usage:
    python scripts/ask.py "How many days of casual leave do full-time employees get?"
"""

import argparse
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

# Add project root to path for direct script execution
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import groq
from langchain_groq import ChatGroq

from src.config import GROQ_API_KEY, LLM_MODEL
from src.prompts import RAG_PROMPT, format_context
from src.retriever import retrieve


def get_llm(model: Optional[str] = None, temperature: float = 0.0) -> ChatGroq:
    """Initialize a ChatGroq LLM instance with deterministic temperature."""
    return ChatGroq(
        model=model or LLM_MODEL,
        temperature=temperature,
        groq_api_key=GROQ_API_KEY,
    )


def ask(
    question: str,
    category: Optional[str] = None,
    k: int = 4,
    max_retries: int = 3,
    initial_backoff: float = 3.0,
) -> Dict[str, Any]:
    """Execute the Plain RAG pipeline for a given question.

    1. Retrieve relevant document chunks.
    2. Format retrieved chunks into context.
    3. Build prompt and invoke ChatGroq (with rate-limit handling).
    4. Return answer and sources used.

    Args:
        question: User query string.
        category: Optional category filter ("HR" or "IT").
        k: Number of chunks to retrieve (default: 4).
        max_retries: Max retry attempts on HTTP 429 rate limits.
        initial_backoff: Backoff seconds to wait when rate-limited.

    Returns:
        Dict with "question", "answer", "sources", and "retrieved_chunks".
    """
    # 1. Retrieve
    chunks = retrieve(query=question, category=category, k=k)

    # Collect unique source names
    sources: List[str] = []
    for chunk in chunks:
        src = chunk.get("source")
        if src and src not in sources:
            sources.append(src)

    # 2. Build prompt
    context_str = format_context(chunks)
    messages = RAG_PROMPT.format_messages(context=context_str, question=question)

    # 3. Call ChatGroq with rate-limit retry handling
    llm = get_llm(temperature=0.0)

    attempt = 0
    backoff = initial_backoff
    answer = ""

    while attempt <= max_retries:
        try:
            response = llm.invoke(messages)
            answer = response.content.strip() if hasattr(response, "content") else str(response).strip()
            break
        except (groq.RateLimitError, Exception) as exc:
            err_msg = str(exc).lower()
            is_rate_limit = isinstance(exc, groq.RateLimitError) or "429" in err_msg or "rate limit" in err_msg
            if is_rate_limit and attempt < max_retries:
                attempt += 1
                print(f"[Warning] Rate limit (HTTP 429) hit. Retrying in {backoff:.1f}s (Attempt {attempt}/{max_retries})...")
                time.sleep(backoff)
                backoff *= 2
            else:
                raise exc

    return {
        "question": question,
        "answer": answer,
        "sources": sources,
        "retrieved_chunks": chunks,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Ask a question against Northwind Labs helpdesk knowledge base (Plain RAG)."
    )
    parser.add_argument(
        "question",
        nargs="*",
        help="The question to ask (can be enclosed in quotes or entered as separate words).",
    )
    parser.add_argument(
        "--category",
        choices=["HR", "IT"],
        default=None,
        help="Optional category filter (HR or IT).",
    )
    parser.add_argument(
        "-k",
        type=int,
        default=4,
        help="Number of document chunks to retrieve (default: 4).",
    )

    args = parser.parse_args()

    if args.question:
        query = " ".join(args.question).strip()
    else:
        query = input("Enter your question: ").strip()

    if not query:
        print("Error: No question provided.")
        sys.exit(1)

    print("\n" + "=" * 70)
    print(f"Question: {query}")
    if args.category:
        print(f"Category Filter: {args.category}")
    print("=" * 70)

    result = ask(query, category=args.category, k=args.k)

    print("\nAnswer:")
    print(result["answer"])
    print("\n" + "-" * 70)
    print("Sources Used:")
    if result["sources"]:
        for src in result["sources"]:
            print(f"  - {src}")
    else:
        print("  - None")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    main()

