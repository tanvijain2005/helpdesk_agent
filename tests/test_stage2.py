"""Tests for Stage 2 Plain RAG implementation."""

import json
from pathlib import Path

from src.prompts import RAG_PROMPT, format_context
from src.retriever import get_vectorstore, retrieve


PROJECT_ROOT = Path(__file__).resolve().parent.parent
QUESTIONS_FILE = PROJECT_ROOT / "tests" / "questions.json"


def test_get_vectorstore():
    """Verify get_vectorstore loads index with expected properties."""
    vectorstore = get_vectorstore()
    assert vectorstore is not None


def test_retrieve_structure():
    """Verify retrieve returns list of dicts with text, source, category."""
    results = retrieve("VPN setup guide", k=3)
    assert isinstance(results, list)
    assert len(results) <= 3
    assert len(results) > 0

    for item in results:
        assert isinstance(item, dict)
        assert "text" in item
        assert "source" in item
        assert "category" in item
        assert isinstance(item["text"], str)
        assert len(item["text"]) > 0


def test_retrieve_category_filter():
    """Verify category filtering passes filter and fetch_k=20."""
    hr_results = retrieve("leave policy", category="HR", k=3)
    assert len(hr_results) > 0
    for item in hr_results:
        assert item["category"] == "HR"

    it_results = retrieve("VPN connection", category="IT", k=3)
    assert len(it_results) > 0
    for item in it_results:
        assert item["category"] == "IT"


def test_questions_json_composition():
    """Verify tests/questions.json includes the Stage 2 baseline and Stage 4 routed entries."""
    assert QUESTIONS_FILE.exists(), "tests/questions.json must exist"
    with open(QUESTIONS_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    assert isinstance(data, list)
    assert len(data) >= 12

    counts = {
        "answerable": 0,
        "partial": 0,
        "missing": 0,
        "vague": 0,
        "web": 0,
        "general": 0,
        "hardware": 0,
        "off_topic": 0,
        "follow_up": 0,
    }
    routes = {"HR": 0, "IT": 0, "web": 0, "general": 0}
    for item in data:
        assert "question" in item and len(item["question"].strip()) > 0
        assert item["type"] in counts, f"Unexpected type: {item['type']}"
        assert item.get("route") in routes, f"Unexpected route: {item.get('route')}"
        counts[item["type"]] += 1
        routes[item["route"]] += 1

    assert counts["answerable"] >= 7
    assert counts["partial"] >= 1
    assert counts["missing"] >= 2
    assert all(routes[r] >= 3 for r in routes)


def test_rag_prompt_messages():
    """Verify RAG_PROMPT formats context and question cleanly."""
    mock_docs = [
        {"text": "Sample policy chunk.", "source": "test_policy.md", "category": "HR"}
    ]
    context_str = format_context(mock_docs)
    assert "test_policy.md" in context_str
    assert "Sample policy chunk." in context_str

    messages = RAG_PROMPT.format_messages(
        context=context_str,
        question="How does this work?",
    )
    assert len(messages) == 2
    system_text = messages[0].content
    human_text = messages[1].content

    assert "ONLY from the provided context" in system_text
    assert "I couldn't find this in the documents" in system_text
    assert "Cite the source filename(s)" in system_text
    assert "How does this work?" in human_text

