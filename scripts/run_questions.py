"""Test runner for Stage 2 Plain RAG benchmarks.

Loads the 10 benchmark questions from tests/questions_stage2.json, runs each
through the plain RAG pipeline, and outputs:
- Question
- Question Type (answerable / partial / missing)
- Generated Answer
- Sources Used

Includes a 2-second pause between questions and exponential backoff retry
logic (up to 3 retries) when encountering HTTP 429 rate limits.

Usage:
    python scripts/run_questions.py
"""

import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

# Add project root to path for direct script execution
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import groq

from scripts.ask import ask


QUESTIONS_FILE = PROJECT_ROOT / "tests" / "questions_stage2.json"


def load_benchmark_questions() -> List[Dict[str, str]]:
    """Load benchmark questions from tests/questions_stage2.json."""
    if not QUESTIONS_FILE.exists():
        raise FileNotFoundError(f"Questions benchmark file not found at {QUESTIONS_FILE}")

    with open(QUESTIONS_FILE, "r", encoding="utf-8") as f:
        questions = json.load(f)

    if not isinstance(questions, list) or len(questions) != 10:
        print(f"[Warning] Expected 10 questions, found {len(questions)} in {QUESTIONS_FILE}")

    return questions


def run_benchmark():
    """Run all benchmark questions through the Plain RAG pipeline."""
    questions = load_benchmark_questions()

    print("=" * 80)
    print(f"STAGE 2: Plain RAG Benchmark ({len(questions)} questions)")
    print("=" * 80)

    results: List[Dict[str, Any]] = []

    for idx, item in enumerate(questions, start=1):
        q_text = item.get("question", "").strip()
        q_type = item.get("type", "unknown")

        print(f"\n[{idx}/{len(questions)}] [{q_type.upper()}]")
        print(f"Question: {q_text}")
        print("-" * 80)

        # Rate-limit retry loop (up to 3 retries)
        retries = 3
        backoff = 3.0
        response_data = None

        for attempt in range(1, retries + 2):
            try:
                response_data = ask(question=q_text, k=4)
                break
            except (groq.RateLimitError, Exception) as exc:
                err_msg = str(exc).lower()
                is_rate_limit = isinstance(exc, groq.RateLimitError) or "429" in err_msg or "rate limit" in err_msg
                if is_rate_limit and attempt <= retries:
                    print(f"  [Rate Limit 429] Waiting {backoff:.1f}s before retry {attempt}/{retries}...")
                    time.sleep(backoff)
                    backoff *= 2
                else:
                    print(f"  [Error] Failed to process query after retries: {exc}")
                    response_data = {
                        "question": q_text,
                        "answer": f"Error: {exc}",
                        "sources": [],
                    }
                    break

        answer = response_data.get("answer", "") if response_data else "No response"
        sources = response_data.get("sources", []) if response_data else []

        print("Answer:")
        print(answer)
        print("\nSources:")
        if sources:
            print(", ".join(sources))
        else:
            print("None")
        print("-" * 80)

        results.append(
            {
                "index": idx,
                "question": q_text,
                "type": q_type,
                "answer": answer,
                "sources": sources,
            }
        )

        # Wait 2 seconds between questions as specified
        if idx < len(questions):
            time.sleep(2)

    print("\n" + "=" * 80)
    print("Benchmark completed successfully.")
    print("=" * 80)
    return results


if __name__ == "__main__":
    run_benchmark()

