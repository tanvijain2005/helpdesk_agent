"""Stage 4: Routed LangGraph — HR/IT RAG, general reply, and web search routes."""

import json
import sys
import time
from pathlib import Path
from typing import Annotated, Any, Literal, TypedDict

from langchain_community.tools import DuckDuckGoSearchRun
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from pydantic import BaseModel

from src.config import GROQ_API_KEY, LLM_MODEL
from src.prompts import RAG_PROMPT, format_context
from src.retriever import retrieve

# Initialize once at module load so every node invocation reuses the same client.
llm = ChatGroq(model=LLM_MODEL, temperature=0, groq_api_key=GROQ_API_KEY)


class RouteDecision(BaseModel):
    category: Literal["HR", "IT", "web", "general"]


ROUTER_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "Classify the employee's message into exactly one route:\n"
            "- HR: leave, work from home, payroll, benefits, and other people policies\n"
            "- IT: VPN, passwords, laptops, hardware, software access, and vague problem reports like \"it's not working\"\n"
            "- web: public or current information that internal company docs would never contain "
            "(error code meanings, latest software news, general tech how-to)\n"
            "- general: greetings, thanks, and small talk\n"
            "If unsure between a company topic and web, choose HR or IT.",
        ),
        ("human", "{question}"),
    ]
)

WEB_ANSWER_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "Answer the user's question using ONLY the search results below. "
            "Keep the answer short and clear, and always start with: "
            "\"From a web search (not company policy):\"",
        ),
        ("human", "Search results:\n{web_results}\n\nQuestion: {question}"),
    ]
)


class State(TypedDict):
    messages: Annotated[list, add_messages]  # conversation history
    original_question: str                   # what the employee asked; never changes
    current_query: str                       # what we search with; later stages may rewrite it
    retrieved_docs: list[dict[str, Any]]     # each has "text", "source", "category"
    answer: str                              # final grounded response
    category: str                            # router decision: HR, IT, web or general
    web_results: str                         # raw DuckDuckGo output for the web route


def router(state: State) -> dict[str, Any]:
    """Classify the incoming question into HR, IT, web, or general."""
    decision = llm.with_structured_output(RouteDecision).invoke(
        ROUTER_PROMPT.format_messages(question=state["original_question"])
    )
    return {"category": decision.category}


def retrieve_docs(state: State) -> dict[str, Any]:
    """Fetch top-k chunks filtered by the routed category."""
    docs = retrieve(query=state["current_query"], category=state["category"], k=4)
    return {"retrieved_docs": docs}


def generate_answer(state: State) -> dict[str, Any]:
    """Format retrieved context into RAG_PROMPT and generate a grounded answer."""
    messages = RAG_PROMPT.format_messages(
        context=format_context(state["retrieved_docs"]),
        question=state["original_question"],
    )
    text = llm.invoke(messages).content.strip()
    return {"answer": text, "messages": [AIMessage(content=text)]}


def general_reply(state: State) -> dict[str, Any]:
    """Respond to greetings, thanks, or unclear small talk without inventing policy."""
    system = SystemMessage(
        content=(
            "You are the friendly helpdesk assistant for Northwind Labs. "
            "Reply briefly to the conversation. If the message is unclear, ask ONE "
            "clarifying question. Never invent or guess company policy."
        )
    )
    text = llm.invoke([system, *state["messages"]]).content.strip()
    return {"answer": text, "messages": [AIMessage(content=text)]}


def web_search(state: State) -> dict[str, Any]:
    """Strip company/employee specifics into a generic query and search DuckDuckGo."""
    query_msg = llm.invoke(
        "Turn this question into a short generic web search query with NO employee names, "
        f"internal system names, or company details. Return only the query:\n{state['original_question']}"
    )
    try:
        result = DuckDuckGoSearchRun().invoke(query_msg.content.strip())
    except Exception:
        result = ""
    return {"web_results": result}


def web_answer(state: State) -> dict[str, Any]:
    """Summarize web search results or return a safe fallback if search failed."""
    if not state["web_results"]:
        text = "Web search is unavailable right now. Please try again, or ask me to raise a ticket."
    else:
        messages = WEB_ANSWER_PROMPT.format_messages(
            web_results=state["web_results"],
            question=state["original_question"],
        )
        text = llm.invoke(messages).content.strip()
    return {"answer": text, "messages": [AIMessage(content=text)]}


builder = StateGraph(State)
builder.add_node("router", router)
builder.add_node("retrieve_docs", retrieve_docs)
builder.add_node("generate_answer", generate_answer)
builder.add_node("general_reply", general_reply)
builder.add_node("web_search", web_search)
builder.add_node("web_answer", web_answer)

builder.add_edge(START, "router")
builder.add_conditional_edges(
    "router",
    lambda s: s["category"],
    {"HR": "retrieve_docs", "IT": "retrieve_docs", "web": "web_search", "general": "general_reply"},
)
builder.add_edge("retrieve_docs", "generate_answer")
builder.add_edge("generate_answer", END)
builder.add_edge("general_reply", END)
builder.add_edge("web_search", "web_answer")
builder.add_edge("web_answer", END)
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
            "category": "",
            "web_results": "",
        }
    )


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg == "--draw":
        mermaid = graph.get_graph().draw_mermaid()
        out = Path("docs/graph.mmd")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(mermaid, encoding="utf-8")
        print(mermaid)
    elif arg == "--all":
        questions = json.loads(Path("tests/questions.json").read_text(encoding="utf-8"))
        results, routed, correct = [], 0, 0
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
            expected, actual = item.get("route", ""), state["category"]
            mismatch = bool(expected and expected != actual)
            if expected:
                routed += 1
                correct += int(not mismatch)
            sources = list(dict.fromkeys(d["source"] for d in state["retrieved_docs"] if d.get("source")))
            flag = " [MISMATCH]" if mismatch else ""
            print(f"[{idx + 1}/{len(questions)}] expected={expected} actual={actual}{flag}\nQ: {item['question']}\nA: {state['answer']}\nSources: {sources}\n")
            results.append({"question": item["question"], "expected_route": expected, "actual_route": actual, "mismatch": mismatch, "answer": state["answer"], "sources": sources})
            if idx < len(questions) - 1:
                time.sleep(2)
        print(f"routes correct: {correct}/{routed}")
        Path("tests/results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    elif arg:
        state = run_graph(arg)
        sources = list(dict.fromkeys(d["source"] for d in state["retrieved_docs"] if d.get("source")))
        print(f"Route: {state['category']}\n\nAnswer:\n{state['answer']}\n\nSources: {sources}")
    else:
        print('Usage: uv run python -m src.graph "question" | --all | --draw')
