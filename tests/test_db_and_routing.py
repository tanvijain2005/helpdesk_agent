"""Offline unit tests for SQLite helpers and graph routing/approval guards (F12)."""

import pytest

import src.db as db
import src.graph as graph_mod


@pytest.fixture()
def temp_db(tmp_path, monkeypatch):
    """Point src.db.DB_PATH to an isolated temporary SQLite file."""
    test_db = str(tmp_path / "test_deskpilot.db")
    monkeypatch.setattr(db, "DB_PATH", test_db)
    return test_db


def test_tickets_crud(temp_db):
    tid1 = db.insert_ticket("Q1", "HR", "Sum 1", "low")
    tid2 = db.insert_ticket("Q2", "IT", "Sum 2", "high")
    rows = db.list_tickets()
    assert [r["id"] for r in rows] == [tid2, tid1]
    assert rows[0]["status"] == "open"


def test_approvals_and_atomic_claim(temp_db):
    db.add_pending("t1", "Need monitor", "hardware", "Monitor", "medium")
    db.add_pending("t2", "VPN down", "IT", "VPN", "high")
    pending = db.list_pending()
    assert [p["thread_id"] for p in pending] == ["t1", "t2"]

    assert db.claim_pending("t1") is True
    assert db.claim_pending("t1") is False

    db.set_approval_status("t1", "approved")
    assert [p["thread_id"] for p in db.list_pending()] == ["t2"]


def test_conversations_pin_delete_and_session_scope(temp_db):
    db.upsert_conversation("c1", "Title 1", session_id="s1")
    db.upsert_conversation("c2", "Title 2", session_id="s1")
    db.upsert_conversation("c3", "Title 3", session_id="s2")
    db.set_pinned("c1", True)

    s1_convs = db.list_conversations(session_id="s1")
    assert [c["thread_id"] for c in s1_convs] == ["c1", "c2"]
    assert db.list_conversations(session_id="s2")[0]["thread_id"] == "c3"

    db.delete_conversation("c2")
    assert [c["thread_id"] for c in db.list_conversations(session_id="s1")] == ["c1"]


def test_memories_session_scope_and_limit(temp_db):
    for i in range(25):
        db.add_memory(f"fact {i}", session_id="s1")
    db.add_memory("secret fact", session_id="s2")

    assert len(db.list_memories("s1")) == 20
    assert db.list_memories("s2") == ["secret fact"]


def test_needs_approval_and_routing_guards():
    assert graph_mod.needs_approval({"priority": "high", "category": "IT"}) is True
    assert graph_mod.needs_approval({"priority": "High", "category": "IT"}) is True
    assert graph_mod.needs_approval({"priority": "low", "category": "Hardware"}) is True
    assert graph_mod.needs_approval({"priority": "medium", "category": "HR"}) is False
    assert graph_mod.needs_approval({}) is False

    assert graph_mod.after_filter({}) == "rewrite_query"
    assert graph_mod.after_filter({"retrieved_docs": [], "rewrite_count": 2}) == "draft_ticket"
    assert graph_mod.after_filter({"retrieved_docs": [{"text": "x"}]}) == "generate_answer"

    assert graph_mod.after_supported({}) == "revise_answer"
    assert graph_mod.after_supported({"supported": False, "revise_count": 2}) == "draft_ticket"
    assert graph_mod.after_supported({"supported": True}) == "check_useful"

    assert graph_mod.after_useful({}) == "rewrite_query"
    assert graph_mod.after_useful({"useful": False, "rewrite_count": 2}) == "draft_ticket"
    assert graph_mod.after_useful({"useful": True}) == "reply"

    assert graph_mod.after_draft({"ticket_draft": {"priority": "high"}}) == "human_approval"
    assert graph_mod.after_draft({"ticket_draft": {"priority": "low", "category": "HR"}}) == "create_ticket"

    assert graph_mod.after_approval({"approved": True}) == "create_ticket"
    assert graph_mod.after_approval({"approved": False}) == "reply"


def test_resume_graph_unknown_thread_raises(temp_db):
    with pytest.raises(ValueError, match="not waiting for approval"):
        graph_mod.resume_graph("nonexistent_thread_xyz", True)

