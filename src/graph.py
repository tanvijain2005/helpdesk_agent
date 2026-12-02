"""Stage 10: Conversation memory, Past conversations, and Cross-thread memory."""

import json
import sqlite3
import sys
import time
from pathlib import Path
from typing import Annotated, Any, Literal, TypedDict
from uuid import uuid4

from langchain_community.tools import DuckDuckGoSearchRun
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.types import Command, interrupt
from pydantic import BaseModel

from src.config import CHECKPOINT_DB, DB_PATH, GROQ_API_KEY, LLM_MODEL
from src.db import (
    add_memory,
    add_pending,
    delete_conversation,
    insert_ticket,
    list_memories,
    list_pending,
    list_tickets,
    set_approval_status,
)
from src.prompts import RAG_PROMPT, format_context
from src.retriever import retrieve

# Initialize once at module load so every node invocation reuses the same client.
llm = ChatGroq(model=LLM_MODEL, temperature=0, groq_api_key=GROQ_API_KEY)

MAX_REVISIONS = 2
MAX_REWRITES = 2
PENDING_MESSAGE = "This request needs your manager's approval. You'll get a ticket number once it's approved."
DECLINED_MESSAGE = "Your request was declined by your manager, so no ticket was created."


class RouteDecision(BaseModel):
    category: Literal["HR", "IT", "web", "general"]


class DocGrades(BaseModel):
    relevant: list[int]


class SupportCheck(BaseModel):
    supported: bool
    unsupported_claims: list[str]


class UsefulCheck(BaseModel):
    useful: bool
    reason: str


class TicketDraft(BaseModel):
    category: Literal["HR", "IT", "hardware", "other"]
    summary: str
    priority: Literal["low", "medium", "high"]


class MemoryExtract(BaseModel):
    facts: list[str]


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
            "If the message is a follow-up, use the recent conversation to determine the route.\n"
            "If unsure between a company topic and web, choose HR or IT.",
        ),
        ("human", "Recent conversation:\n{history}\n\nMessage: {question}"),
    ]
)

CONTEXTUALIZE_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "Given the recent conversation and a follow-up question, rewrite the follow-up "
            "into ONE short standalone search query. Do not answer the question. "
            "If it is already standalone, return it unchanged.",
        ),
        ("human", "Recent conversation:\n{history}\n\nFollow-up: {question}"),
    ]
)

MEMORY_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "Extract ONLY durable facts or preferences about the employee from their message "
            "(such as department, role, office location, remote/hybrid status, laptop/OS, or team). "
            "Examples: 'works in the Pune office', 'in Engineering department', 'uses a MacBook'. "
            "Do NOT extract one-off questions, greetings, or general requests. Return an empty list if none.",
        ),
        ("human", "{question}"),
    ]
)

FILTER_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "Given the question and numbered document chunks, return the numbers of chunks "
            "that contain information useful for answering the question. Keep chunks with "
            "partial information. Drop chunks that are off-topic.",
        ),
        ("human", "Question: {question}\n\nChunks:\n{chunks}"),
    ]
)

SUPPORT_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "Check every factual claim in the answer against the context. Set supported=true "
            "only if every claim is backed by the context. List each unsupported claim. "
            "An answer that says the information was not found counts as supported.",
        ),
        ("human", "Context:\n{context}\n\nAnswer:\n{answer}"),
    ]
)

REVISE_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "Rewrite the answer using ONLY the context. Remove or correct the listed "
            "unsupported claims. Keep the source citations.",
        ),
        (
            "human",
            "Context:\n{context}\n\nCurrent answer:\n{answer}\n\nUnsupported claims:\n{claims}",
        ),
    ]
)

USEFUL_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "Given the employee's original question and the answer, set useful=true only if "
            "the answer directly addresses what was asked. An answer that only says the "
            "information was not found is NOT useful. Give a one-sentence reason.",
        ),
        ("human", "Original question: {question}\n\nAnswer:\n{answer}"),
    ]
)

REWRITE_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "Given the original question, the query used last time, and feedback about why "
            "it failed (may be empty), write ONE short standalone search query that keeps the "
            "original intent. Do not add facts, names, or details the employee did not mention. "
            "Return only the query text.",
        ),
        (
            "human",
            "Original question: {question}\nLast query: {last_query}\nFeedback: {feedback}",
        ),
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

TICKET_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "Given the employee's question and feedback about why it could not be answered "
            "(may be empty), fill in the ticket:\n"
            "- category: 'hardware' for requests for physical equipment (laptop, monitor, "
            "keyboard, desk); otherwise 'HR' or 'IT'; 'other' if neither.\n"
            "- summary: one clear sentence a support agent can act on, no greetings.\n"
            "- priority: 'high' = blocks the employee from working or affects many people "
            "(cannot log in, no laptop, VPN down); 'medium' = needed soon but there is a "
            "workaround; 'low' = information or policy requests.",
        ),
        ("human", "Question: {question}\n\nFeedback: {feedback}"),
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
    supported: bool                          # did the answer pass the grounding check
    unsupported_claims: list[str]            # claims the grader could not find in the docs
    revise_count: int                        # how many times the answer was revised
    useful: bool                             # did the answer address the question
    feedback: str                            # why the last attempt failed, used by rewrite_query
    rewrite_count: int                       # how many times the query was rewritten
    ticket_draft: dict                       # category, summary and priority filled by draft_ticket
    ticket_id: int                           # id of the saved ticket, 0 if none
    approved: bool                           # manager decision


def _format_recent_history(messages: list, limit: int = 6) -> str:
    """Format prior turns in this thread (excluding the latest message)."""
    prior = messages[:-1][-limit:]
    if not prior:
        return "None"
    lines = []
    for msg in prior:
        role = "User" if isinstance(msg, HumanMessage) else "Assistant"
        lines.append(f"{role}: {msg.content}")
    return "\n".join(lines)


def _build_rag_context(state: State) -> str:
    """Combine retrieved document chunks with remembered employee facts."""
    context = format_context(state["retrieved_docs"])
    memories = list_memories()
    if memories:
        facts = "\n".join(f"- {m}" for m in memories)
        context += f"\n\n--- Known employee context ---\n{facts}"
    return context


def _structured_invoke(schema: type[BaseModel], messages: list) -> Any:
    """Invoke structured output with retries on malformed tool-call XML or rate limits."""
    for attempt in range(4):
        try:
            return llm.with_structured_output(schema).invoke(messages)
        except Exception as exc:
            msg = str(exc).lower()
            if "tool_use_failed" in msg and attempt < 3:
                continue
            if ("429" in msg or "rate limit" in msg) and attempt < 3:
                time.sleep(2 * (2**attempt))
                continue
            raise


def _extract_and_save_memories(question: str) -> None:
    """Extract durable employee facts from the question and save them to SQLite."""
    try:
        extracted = _structured_invoke(
            MemoryExtract,
            MEMORY_PROMPT.format_messages(question=question),
        )
        for fact in extracted.facts:
            add_memory(fact)
    except Exception:
        pass


def router(state: State) -> dict[str, Any]:
    """Classify the incoming question into HR, IT, web, or general."""
    history = _format_recent_history(state["messages"])
    decision = _structured_invoke(
        RouteDecision,
        ROUTER_PROMPT.format_messages(history=history, question=state["original_question"]),
    )
    out: dict[str, Any] = {"category": decision.category}
    if history != "None" and decision.category in ("HR", "IT"):
        standalone = llm.invoke(
            CONTEXTUALIZE_PROMPT.format_messages(
                history=history,
                question=state["original_question"],
            )
        ).content.strip()
        if standalone:
            out["current_query"] = standalone
    return out


def retrieve_docs(state: State) -> dict[str, Any]:
    """Fetch top-k chunks filtered by the routed category."""
    docs = retrieve(query=state["current_query"], category=state["category"], k=4)
    return {"retrieved_docs": docs}


def filter_docs(state: State) -> dict[str, Any]:
    """Drop off-topic chunks in one LLM call while keeping partial matches."""
    docs = state["retrieved_docs"]
    if not docs:
        return {"retrieved_docs": [], "feedback": "No relevant documents were found for this query."}
    numbered = "\n\n".join(f"[{i}] ({d['source']}): {d['text']}" for i, d in enumerate(docs))
    grades = _structured_invoke(
        DocGrades,
        FILTER_PROMPT.format_messages(question=state["current_query"], chunks=numbered),
    )
    kept = [docs[i] for i in dict.fromkeys(grades.relevant) if 0 <= i < len(docs)]
    if not kept:
        return {"retrieved_docs": [], "feedback": "No relevant documents were found for this query."}
    return {"retrieved_docs": kept}


def generate_answer(state: State) -> dict[str, Any]:
    """Format retrieved context and employee memory into RAG_PROMPT and generate an answer."""
    messages = RAG_PROMPT.format_messages(
        context=_build_rag_context(state),
        question=state["current_query"],
    )
    return {"answer": llm.invoke(messages).content.strip()}


def check_supported(state: State) -> dict[str, Any]:
    """Verify every factual claim in the draft answer against docs and employee context."""
    result = _structured_invoke(
        SupportCheck,
        SUPPORT_PROMPT.format_messages(
            context=_build_rag_context(state),
            answer=state["answer"],
        ),
    )
    return {"supported": result.supported, "unsupported_claims": result.unsupported_claims}


def revise_answer(state: State) -> dict[str, Any]:
    """Rewrite the draft answer to remove or fix unsupported claims."""
    claims = "\n".join(f"- {c}" for c in state["unsupported_claims"]) or "None"
    messages = REVISE_PROMPT.format_messages(
        context=_build_rag_context(state),
        answer=state["answer"],
        claims=claims,
    )
    text = llm.invoke(messages).content.strip()
    return {"answer": text, "revise_count": state["revise_count"] + 1}


def check_useful(state: State) -> dict[str, Any]:
    """Check whether the supported answer actually addresses the employee's question."""
    result = _structured_invoke(
        UsefulCheck,
        USEFUL_PROMPT.format_messages(
            question=state["current_query"],
            answer=state["answer"],
        ),
    )
    return {"useful": result.useful, "feedback": result.reason}


def rewrite_query(state: State) -> dict[str, Any]:
    """Reformulate the search query using feedback from the failed attempt."""
    messages = REWRITE_PROMPT.format_messages(
        question=state["original_question"],
        last_query=state["current_query"],
        feedback=state["feedback"],
    )
    new_query = llm.invoke(messages).content.strip()
    # revise_count resets so each new round gets a fresh revision budget.
    return {
        "current_query": new_query,
        "rewrite_count": state["rewrite_count"] + 1,
        "revise_count": 0,
    }


def draft_ticket(state: State) -> dict[str, Any]:
    """Fill in structured ticket fields from the unanswered question and feedback."""
    draft = _structured_invoke(
        TicketDraft,
        TICKET_PROMPT.format_messages(
            question=state["original_question"],
            feedback=state["feedback"],
        ),
    )
    return {"ticket_draft": draft.model_dump()}


def needs_approval(draft: dict) -> bool:
    """Return True when a drafted ticket requires manager approval."""
    return draft.get("priority") == "high" or draft.get("category") == "hardware"


def human_approval(state: State) -> dict[str, Any]:
    """Pause for manager approval and return the approval decision."""
    # IMPORTANT: Keep this node free of side effects (no DB writes, no prints)
    # before interrupt(), because LangGraph re-runs a node from the top on resume.
    decision = interrupt(
        {"question": state["original_question"], "ticket": state["ticket_draft"]}
    )
    if decision:
        return {"approved": True}
    return {"approved": False, "answer": DECLINED_MESSAGE}


def create_ticket(state: State) -> dict[str, Any]:
    """Save the drafted ticket to SQLite and return the confirmation message."""
    draft = state["ticket_draft"]
    ticket_id = insert_ticket(state["original_question"], **draft)
    priority = draft["priority"]
    category = draft["category"]
    return {
        "ticket_id": ticket_id,
        "answer": (
            f"I couldn't find a reliable answer in the company documents, so I raised "
            f"ticket #{ticket_id} ({priority} priority, {category}). Someone from the team will follow up."
        ),
    }


def general_reply(state: State) -> dict[str, Any]:
    """Respond to greetings, thanks, or unclear small talk without inventing policy."""
    memories = list_memories()
    mem_text = f"\nKnown employee context: {'; '.join(memories)}." if memories else ""
    system = SystemMessage(
        content=(
            "You are the friendly helpdesk assistant for Northwind Labs. "
            "Reply briefly to the conversation. If the message is unclear, ask ONE "
            "clarifying question. Never invent or guess company policy." + mem_text
        )
    )
    return {"answer": llm.invoke([system, *state["messages"]]).content.strip()}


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
    return {"answer": text}


def reply(state: State) -> dict[str, Any]:
    """Save durable employee facts and append the final answer to conversation history."""
    _extract_and_save_memories(state["original_question"])
    return {"messages": [AIMessage(content=state["answer"])]}


def after_filter(state: State) -> str:
    if state["retrieved_docs"]:
        return "generate_answer"
    return "draft_ticket" if state["rewrite_count"] >= MAX_REWRITES else "rewrite_query"


def after_supported(state: State) -> str:
    if state["supported"]:
        return "check_useful"
    if state["revise_count"] >= MAX_REVISIONS:
        return "draft_ticket"
    return "revise_answer"


def after_useful(state: State) -> str:
    if state["useful"]:
        return "reply"
    return "draft_ticket" if state["rewrite_count"] >= MAX_REWRITES else "rewrite_query"


def after_draft(state: State) -> str:
    return "human_approval" if needs_approval(state["ticket_draft"]) else "create_ticket"


def after_approval(state: State) -> str:
    return "create_ticket" if state["approved"] else "reply"


builder = StateGraph(State)
for name, fn in [
    ("router", router),
    ("retrieve_docs", retrieve_docs),
    ("filter_docs", filter_docs),
    ("generate_answer", generate_answer),
    ("check_supported", check_supported),
    ("revise_answer", revise_answer),
    ("check_useful", check_useful),
    ("rewrite_query", rewrite_query),
    ("draft_ticket", draft_ticket),
    ("human_approval", human_approval),
    ("create_ticket", create_ticket),
    ("general_reply", general_reply),
    ("web_search", web_search),
    ("web_answer", web_answer),
    ("reply", reply),
]:
    builder.add_node(name, fn)

builder.add_edge(START, "router")
builder.add_conditional_edges(
    "router",
    lambda s: s["category"],
    {"HR": "retrieve_docs", "IT": "retrieve_docs", "web": "web_search", "general": "general_reply"},
)
builder.add_edge("retrieve_docs", "filter_docs")
builder.add_conditional_edges(
    "filter_docs",
    after_filter,
    {"generate_answer": "generate_answer", "rewrite_query": "rewrite_query", "draft_ticket": "draft_ticket"},
)
builder.add_edge("generate_answer", "check_supported")
builder.add_conditional_edges(
    "check_supported",
    after_supported,
    {"check_useful": "check_useful", "revise_answer": "revise_answer", "draft_ticket": "draft_ticket"},
)
builder.add_edge("revise_answer", "check_supported")
builder.add_conditional_edges(
    "check_useful",
    after_useful,
    {"reply": "reply", "rewrite_query": "rewrite_query", "draft_ticket": "draft_ticket"},
)
builder.add_edge("rewrite_query", "retrieve_docs")
builder.add_edge("web_search", "web_answer")
builder.add_edge("general_reply", "reply")
builder.add_edge("web_answer", "reply")
builder.add_conditional_edges(
    "draft_ticket",
    after_draft,
    {"human_approval": "human_approval", "create_ticket": "create_ticket"},
)
builder.add_conditional_edges(
    "human_approval",
    after_approval,
    {"create_ticket": "create_ticket", "reply": "reply"},
)
builder.add_edge("create_ticket", "reply")
builder.add_edge("reply", END)

_checkpoint_conn = sqlite3.connect(CHECKPOINT_DB, check_same_thread=False)
checkpointer = SqliteSaver(_checkpoint_conn)
graph = builder.compile(checkpointer=checkpointer)


def run_graph(question: str, thread_id: str | None = None) -> dict[str, Any]:
    """Invoke the compiled graph for a single employee question."""
    tid = thread_id or uuid4().hex[:8]
    config = {"configurable": {"thread_id": tid}}
    result = dict(
        graph.invoke(
            {
                "messages": [HumanMessage(content=question)],
                "original_question": question,
                "current_query": question,
                "retrieved_docs": [],
                "answer": "",
                "category": "",
                "web_results": "",
                "supported": False,
                "unsupported_claims": [],
                "revise_count": 0,
                "useful": False,
                "feedback": "",
                "rewrite_count": 0,
                "ticket_draft": {},
                "ticket_id": 0,
                "approved": False,
            },
            config=config,
        )
    )
    snapshot = graph.get_state(config)
    paused = bool(snapshot.next)
    result["paused"] = paused
    if paused:
        draft = snapshot.values.get("ticket_draft", {})
        add_pending(
            tid,
            snapshot.values.get("original_question", question),
            draft.get("category", "other"),
            draft.get("summary", ""),
            draft.get("priority", "medium"),
        )
        result["answer"] = PENDING_MESSAGE
    return result


def resume_graph(thread_id: str, approved: bool) -> dict[str, Any]:
    """Resume a paused graph run with the manager's approval decision."""
    config = {"configurable": {"thread_id": thread_id}}
    result = dict(graph.invoke(Command(resume=approved), config=config))
    set_approval_status(thread_id, "approved" if approved else "rejected")
    return result


def get_thread_history(thread_id: str) -> list[dict[str, str]]:
    """Load saved HumanMessage/AIMessage turns for a thread from the checkpointer."""
    snapshot = graph.get_state({"configurable": {"thread_id": thread_id}})
    messages = snapshot.values.get("messages", []) if snapshot.values else []
    history: list[dict[str, str]] = []
    for msg in messages:
        if isinstance(msg, HumanMessage):
            history.append({"role": "user", "content": str(msg.content), "caption": ""})
        elif isinstance(msg, AIMessage):
            history.append({"role": "assistant", "content": str(msg.content), "caption": ""})
    return history


def remove_conversation(thread_id: str) -> bool:
    """Delete a conversation and its checkpoint state unless it has a pending approval."""
    if any(p["thread_id"] == thread_id for p in list_pending()):
        return False
    checkpointer.delete_thread(thread_id)
    delete_conversation(thread_id)
    return True


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg == "--draw":
        mermaid = graph.get_graph().draw_mermaid()
        out = Path("docs/graph.mmd")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(mermaid, encoding="utf-8")
        print(mermaid)
    elif arg == "--tickets":
        tickets = list_tickets()
        if not tickets:
            print("No tickets found.")
        else:
            for t in tickets:
                print(
                    f"#{t['id']} [{t['status']}] ({t['priority']}, {t['category']}) "
                    f"{t['created_at']} | {t['summary']} | Q: {t['question']}"
                )
    elif arg == "--pending":
        pending = list_pending()
        if not pending:
            print("No pending approvals.")
        else:
            for p in pending:
                print(
                    f"[{p['thread_id']}] ({p['priority']}, {p['category']}) "
                    f"{p['created_at']} | {p['summary']} | Q: {p['question']}"
                )
    elif arg == "--approve":
        if len(sys.argv) < 3:
            print("Usage: uv run python -m src.graph --approve <thread_id>")
        else:
            state = resume_graph(sys.argv[2], approved=True)
            print(state["answer"])
    elif arg == "--reject":
        if len(sys.argv) < 3:
            print("Usage: uv run python -m src.graph --reject <thread_id>")
        else:
            state = resume_graph(sys.argv[2], approved=False)
            print(state["answer"])
    elif arg == "--memories":
        memories = list_memories()
        if not memories:
            print("No remembered facts.")
        else:
            for m in memories:
                print(f"- {m}")
    elif arg == "--thread":
        if len(sys.argv) < 4:
            print('Usage: uv run python -m src.graph --thread <thread_id> "question"')
        else:
            thread_id, question = sys.argv[2], sys.argv[3]
            print(f"Thread: {thread_id}")
            state = run_graph(question, thread_id=thread_id)
            if state["paused"]:
                print(f"PAUSED: waiting for approval, thread {thread_id}")
                print(state["answer"])
            else:
                sources = list(dict.fromkeys(d["source"] for d in state["retrieved_docs"] if d.get("source")))
                print(
                    f"Route: {state['category']} | Kept: {len(state['retrieved_docs'])} | "
                    f"Supported: {state['supported']} | Useful: {state['useful']} | "
                    f"Revisions: {state['revise_count']} | Rewrites: {state['rewrite_count']}\n\n"
                    f"Answer:\n{state['answer']}\n\nSources: {sources}"
                )
    elif arg == "--reset-db":
        _checkpoint_conn.close()
        for db_path in (DB_PATH, CHECKPOINT_DB):
            db_file = Path(db_path)
            if db_file.exists():
                db_file.unlink()
                print(f"Deleted {db_file}")
            else:
                print(f"No database file at {db_file}")
    elif arg == "--all":
        questions = json.loads(Path("tests/questions.json").read_text(encoding="utf-8"))
        if len(sys.argv) > 2:
            questions = [q for q in questions if q.get("type") == sys.argv[2]]
        results, routes_ok, outcomes_ok, total = [], 0, 0, len(questions)
        for idx, item in enumerate(questions):
            tid = uuid4().hex[:8]
            for attempt in range(4):
                try:
                    state = run_graph(item["question"], thread_id=tid)
                    break
                except Exception as exc:
                    if ("429" in str(exc) or "rate limit" in str(exc).lower()) and attempt < 3:
                        time.sleep(3 * (2**attempt))
                    else:
                        raise
            exp_route, act_route = item.get("route", ""), state["category"]
            exp_out = item.get("outcome", "answer")
            if state["paused"]:
                act_out = "pending"
            elif state["ticket_id"] > 0:
                act_out = "ticket"
            else:
                act_out = "answer"
            route_bad = bool(exp_route) and exp_route != act_route
            if exp_out == "any":
                out_bad = False
            elif exp_out == "any_ticket":
                out_bad = not (state["ticket_id"] > 0 or state["paused"])
            else:
                out_bad = exp_out != act_out
            routes_ok += int(not route_bad)
            outcomes_ok += int(not out_bad)
            sources = list(dict.fromkeys(d["source"] for d in state["retrieved_docs"] if d.get("source")))
            flag = " [MISMATCH]" if (route_bad or out_bad) else ""
            ticket_info = ""
            if state["paused"]:
                draft = state["ticket_draft"]
                ticket_info = (
                    f" | PAUSED thread={tid} "
                    f"category={draft.get('category')} priority={draft.get('priority')}"
                )
            elif state["ticket_id"] > 0:
                draft = state["ticket_draft"]
                ticket_info = (
                    f" | ticket=#{state['ticket_id']} "
                    f"category={draft.get('category')} priority={draft.get('priority')}"
                )
            print(
                f"[{idx + 1}/{total}] route={act_route}(exp={exp_route}) outcome={act_out}(exp={exp_out}) "
                f"kept={len(state['retrieved_docs'])} revise={state['revise_count']} "
                f"rewrite={state['rewrite_count']} query={state['current_query']!r}{ticket_info}{flag}\n"
                f"Q: {item['question']}\nA: {state['answer']}\nSources: {sources}\n"
            )
            results.append(
                {
                    "question": item["question"],
                    "thread_id": tid,
                    "expected_route": exp_route,
                    "actual_route": act_route,
                    "expected_outcome": exp_out,
                    "actual_outcome": act_out,
                    "paused": state["paused"],
                    "ticket_id": state["ticket_id"],
                    "ticket_draft": state["ticket_draft"],
                    "kept_chunks": len(state["retrieved_docs"]),
                    "revise_count": state["revise_count"],
                    "rewrite_count": state["rewrite_count"],
                    "final_query": state["current_query"],
                    "mismatch": route_bad or out_bad,
                    "answer": state["answer"],
                    "sources": sources,
                }
            )
            if idx < total - 1:
                time.sleep(2)
        print(f"routes correct: {routes_ok}/{total}\noutcomes correct: {outcomes_ok}/{total}")
        Path("tests/results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    elif arg:
        thread_id = uuid4().hex[:8]
        print(f"Thread: {thread_id}")
        state = run_graph(arg, thread_id=thread_id)
        if state["paused"]:
            print(f"PAUSED: waiting for approval, thread {thread_id}")
            print(state["answer"])
        else:
            sources = list(dict.fromkeys(d["source"] for d in state["retrieved_docs"] if d.get("source")))
            ticket_line = ""
            if state["ticket_id"] > 0:
                draft = state["ticket_draft"]
                ticket_line = (
                    f" | Ticket: #{state['ticket_id']} "
                    f"({draft.get('priority')} priority, {draft.get('category')})"
                )
            print(
                f"Route: {state['category']} | Kept: {len(state['retrieved_docs'])} | "
                f"Supported: {state['supported']} | Useful: {state['useful']} | "
                f"Revisions: {state['revise_count']} | Rewrites: {state['rewrite_count']}{ticket_line}\n\n"
                f"Answer:\n{state['answer']}\n\nSources: {sources}"
            )
    else:
        print(
            'Usage: uv run python -m src.graph "question" | --thread <thread_id> "question" | '
            "--all [type] | --tickets | --pending | --memories | --approve <thread_id> | "
            "--reject <thread_id> | --reset-db | --draw"
        )
