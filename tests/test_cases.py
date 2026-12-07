"""Isolated evaluation runner for DeskPilot (Stage 12).

Run with:
    uv run python -m tests.test_cases [--only <type>]
"""

import json
import os
import sys
import tempfile
import time
from pathlib import Path
from uuid import uuid4

# Isolate DB_PATH and CHECKPOINT_DB before importing src.graph so real DBs are untouched.
_tmp_dir = Path(tempfile.mkdtemp(prefix="deskpilot_eval_"))
os.environ["DB_PATH"] = str(_tmp_dir / "deskpilot.db")
os.environ["CHECKPOINT_DB"] = str(_tmp_dir / "checkpoints.db")

from src.graph import run_graph  # noqa: E402


def _run_with_retry(question: str, thread_id: str) -> dict:
    """Invoke run_graph with exponential backoff on 429 rate-limit errors."""
    for attempt in range(4):
        try:
            return run_graph(question, thread_id=thread_id)
        except Exception as exc:
            msg = str(exc).lower()
            if ("429" in msg or "rate limit" in msg) and attempt < 3:
                time.sleep(3 * (2**attempt))
            else:
                raise
    raise RuntimeError("Unreachable")


def _outcome_label(state: dict) -> str:
    if state.get("paused"):
        return "pending"
    if state.get("ticket_id", 0) > 0:
        return "ticket"
    return "answer"


def _evaluate_case(item: dict, state: dict) -> list[str]:
    """Return a list of failure reasons for a case (empty if passed)."""
    reasons: list[str] = []
    exp_route = item.get("route", "")
    act_route = state.get("category", "")
    if exp_route and exp_route != act_route:
        reasons.append(f"route={act_route} (expected {exp_route})")

    exp_out = item.get("outcome", "answer")
    act_out = _outcome_label(state)
    if exp_out == "any":
        pass
    elif exp_out == "any_ticket":
        if not (state.get("ticket_id", 0) > 0 or state.get("paused")):
            reasons.append(f"outcome={act_out} (expected any_ticket)")
    elif exp_out != act_out:
        reasons.append(f"outcome={act_out} (expected {exp_out})")

    sources = list(
        dict.fromkeys(
            d["source"] for d in state.get("retrieved_docs", []) if d.get("source")
        )
    )
    if exp_out == "answer" and act_out == "answer":
        answer_lower = state.get("answer", "").lower()
        for kw in item.get("must_contain", []):
            if kw.lower() not in answer_lower:
                reasons.append(f"missing keyword {kw!r}")
        exp_source = item.get("source", "")
        if exp_source and exp_source not in sources:
            reasons.append(f"missing source {exp_source!r} (got {sources})")

    if item.get("type") == "hardware":
        draft_cat = state.get("ticket_draft", {}).get("category", "")
        if draft_cat != "hardware":
            reasons.append(f"ticket_draft.category={draft_cat!r} (expected 'hardware')")

    return reasons


def main() -> int:
    only_type = ""
    if len(sys.argv) >= 3 and sys.argv[1] == "--only":
        only_type = sys.argv[2]

    questions = json.loads(Path("tests/questions.json").read_text(encoding="utf-8"))
    if only_type:
        questions = [q for q in questions if q.get("type") == only_type]

    results: list[dict] = []
    passed_count = 0
    total = len(questions)

    for idx, item in enumerate(questions):
        tid = uuid4().hex[:8]
        state = _run_with_retry(item["question"], tid)
        for follow_up in item.get("follow_ups", []):
            state = _run_with_retry(follow_up, tid)

        reasons = _evaluate_case(item, state)
        ok = len(reasons) == 0
        passed_count += int(ok)
        status = "PASS" if ok else "FAIL"
        suffix = "" if ok else f" -- {'; '.join(reasons)}"
        print(f"{status}: {item['question']}{suffix}")

        sources = list(
            dict.fromkeys(
                d["source"] for d in state.get("retrieved_docs", []) if d.get("source")
            )
        )
        results.append(
            {
                "question": item["question"],
                "follow_ups": item.get("follow_ups", []),
                "type": item.get("type", ""),
                "passed": ok,
                "reasons": reasons,
                "expected_route": item.get("route", ""),
                "actual_route": state.get("category", ""),
                "expected_outcome": item.get("outcome", "answer"),
                "actual_outcome": _outcome_label(state),
                "ticket_id": state.get("ticket_id", 0),
                "ticket_draft": state.get("ticket_draft", {}),
                "answer": state.get("answer", ""),
                "sources": sources,
            }
        )
        if idx < total - 1:
            time.sleep(2)

    print(f"{passed_count}/{total} passed")
    Path("tests/results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    return 0 if passed_count == total else 1


if __name__ == "__main__":
    raise SystemExit(main())

