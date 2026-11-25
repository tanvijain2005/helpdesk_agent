"""Prompt definitions and templates for DeskPilot (Stage 2: Plain RAG).

Defines RAG_PROMPT enforcing strict grounding:
- Answer ONLY from the provided context.
- Cite the source filename(s) at the end.
- Say "I couldn't find this in the documents" only if the context truly has nothing relevant.
"""

from typing import Any, Dict, List
from langchain_core.prompts import ChatPromptTemplate

RAG_SYSTEM_PROMPT = """You are an internal helpdesk assistant for Northwind Labs.
Answer the user's question based strictly on the provided context documents.

Rules:
1. Answer ONLY from the provided context. Do not make up facts, extrapolate, or use outside knowledge.
2. If the context truly has nothing relevant to answer the question, say: "I couldn't find this in the documents" (do not guess or speculate).
3. If the context partially answers the question, answer only what is supported by the context and state what part is missing.
4. Cite the source filename(s) at the end of your response (for example: Sources: leave_policy.md)."""

RAG_HUMAN_TEMPLATE = """Context:
{context}

Question: {question}

Answer:"""

RAG_PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", RAG_SYSTEM_PROMPT),
        ("human", RAG_HUMAN_TEMPLATE),
    ]
)


def format_context(docs: List[Dict[str, Any]]) -> str:
    """Format a list of retrieved chunk dicts into a readable context string.

    Args:
        docs: List of dicts with 'text', 'source', and 'category' keys.

    Returns:
        Formatted multi-chunk string with sources marked.
    """
    if not docs:
        return "No context available."

    formatted = []
    for i, doc in enumerate(docs, start=1):
        source = doc.get("source", "unknown")
        text = doc.get("text", "").strip()
        formatted.append(f"--- Document Chunk {i} [Source: {source}] ---\n{text}")
    return "\n\n".join(formatted)


# Backward compatibility alias
format_docs_for_prompt = format_context
