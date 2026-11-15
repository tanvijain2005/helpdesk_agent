"""Prompt definitions and templates for DeskPilot.

This module contains system instructions and prompt templates used for
grounding the helpdesk agent in retrieved company documents.
"""

from langchain_core.prompts import ChatPromptTemplate

# ---------------------------------------------------------------------------
# System Prompt: Defines agent persona, boundaries, and grounding rules
# ---------------------------------------------------------------------------
HELPDESK_SYSTEM_PROMPT = """You are DeskPilot, an internal company helpdesk assistant for TechFlow Inc.
Your goal is to provide accurate, helpful, and concise answers to employee questions about IT, HR, and company policies.

Strict Operating Rules:
1. Grounding: Answer the user's question using ONLY the provided context documents below.
2. Honesty: If the answer cannot be found in the context, do NOT make up or hallucinate information.
   Instead, state clearly: "I'm sorry, but I couldn't find that in company documentation. Please contact IT Support at helpdesk@techflow.internal or HR at hr@techflow.internal."
3. Clarity: Keep answers structured and easy to read (use bullet points or numbered steps where appropriate).
4. Citations: If relevant, mention the source policy document name from the context metadata.
"""

# ---------------------------------------------------------------------------
# RAG Chat Prompt Template
# ---------------------------------------------------------------------------
# Combines the system instructions, retrieved document context, and user question.
RAG_PROMPT_TEMPLATE = ChatPromptTemplate.from_messages(
    [
        ("system", HELPDESK_SYSTEM_PROMPT),
        (
            "human",
            """Context Information:
---------------------
{context}
---------------------

User Question: {question}

Please provide a clear and grounded response based solely on the context above:""",
        ),
    ]
)


def format_docs_for_prompt(docs) -> str:
    """Format a list of retrieved Document objects into a single context string.

    Args:
        docs: List of LangChain Document objects.

    Returns:
        Formatted multi-document string with sources noted.
    """
    formatted_chunks = []
    for i, doc in enumerate(docs, start=1):
        source = doc.metadata.get("filename", "Unknown document")
        content = doc.page_content.strip()
        formatted_chunks.append(f"[Document {i} - Source: {source}]\n{content}")
    return "\n\n".join(formatted_chunks)

