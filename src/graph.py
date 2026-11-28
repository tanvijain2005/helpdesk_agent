"""Stage 3: First LangGraph — linear Plain RAG (START -> retrieve_docs -> generate_answer -> END)."""

import json
import sys
import time
from pathlib import Path
from typing import Annotated, Any, TypedDict

from langchain_core.messages import AIMessage, HumanMessage
from langchain_groq import ChatGroq
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages

from src.config import GROQ_API_KEY, LLM_MODEL
from src.prompts import RAG_PROMPT, format_context
from src.retriever import retrieve

# Initialize once at module load so every node invocation reuses the same client.
llm = ChatGroq(model=LLM_MODEL, temperature=0, groq_api_key=GROQ_API_KEY)


class State(TypedDict):
    messages: Annotated[list, add_messages]  # conversation history
    original_question: str                   # what the employee asked; never changes
    current_query: str                       # what we search with; later stages may rewrite it
    retrieved_docs: list[dict[str, Any]]     # each has "text", "source", "category"
    answer: str                              # final grounded response


def retrieve_docs(state: State) -> dict[str, Any]:
    """Fetch top-k chunks for the active search query."""
    docs = retrieve(query=state["current_query"], k=4)
    return {"retrieved_docs": docs}


def generate_answer(state: State) -> dict[str, Any]:
    """Format retrieved context into RAG_PROMPT and generate a grounded answer."""
    messages = RAG_PROMPT.format_messages(
        context=format_context(state["retrieved_docs"]),
        question=state["original_question"],
    )
    text = llm.invoke(messages).content.strip()
    return {"answer": text, "messages": [AIMessage(content=text)]}


builder = StateGraph(State)
builder.add_node("retrieve_docs", retrieve_docs)
builder.add_node("generate_answer", generate_answer)
builder.add_edge(START, "retrieve_docs")
builder.add_edge("retrieve_docs", "generate_answer")
builder.add_edge("generate_answer", END)
graph = builder.compile()


def run_graph(question: str) -> State:
    """Invoke the compiled graph for a single employee question."""
    return graph.invoke(
        {
            "messages": [HumanMessage(content=question)],
            "original_question": question,
            "current_query": question,
            "retrieved_docs": [],
            "answer": "",
        }
    )


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg == "--draw":
        mermaid = graph.get_graph().draw_mermaid()
        out = Path("docs/graph_stage3.mmd")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(mermaid, encoding="utf-8")
        print(mermaid)
    elif arg == "--all":
        questions = json.loads(Path("tests/questions_stage2.json").read_text(encoding="utf-8"))
        results = []
        for idx, item in enumerate(questions):
            for attempt in range(4):
                try:
                    state = run_graph(item["question"])
                    break
                except Exception as exc:
                    if ("429" in str(exc) or "rate limit" in str(exc).lower()) and attempt < 3:
                        time.sleep(3 * (2**attempt))
                    else:
                        raise
            sources = list(dict.fromkeys(d["source"] for d in state["retrieved_docs"] if d.get("source")))
            print(f"[{idx + 1}/10] ({item['type']}) {item['question']}\nAnswer: {state['answer']}\nSources: {sources}\n")
            results.append({"question": item["question"], "type": item["type"], "answer": state["answer"], "sources": sources})
            if idx < len(questions) - 1:
                time.sleep(2)
        Path("tests/results_stage3.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    elif arg:
        state = run_graph(arg)
        sources = list(dict.fromkeys(d["source"] for d in state["retrieved_docs"] if d.get("source")))
        print(f"Answer:\n{state['answer']}\n\nSources: {sources}")
    else:
        print('Usage: uv run python -m src.graph "question" | --all | --draw')
