"""DeskPilot Streamlit chat UI (Stage 12)."""

import logging
import time
from uuid import uuid4
import streamlit as st
from streamlit_cookies_controller import CookieController
from src.db import list_conversations, set_pinned, upsert_conversation
from src.graph import PENDING_MESSAGE, get_thread_history, remove_conversation, run_graph

logger = logging.getLogger(__name__)
ERROR_MSG = "Something went wrong. Please try again in a moment."

st.set_page_config(page_title="DeskPilot", page_icon="🛎️")
st.title("DeskPilot ")

def _set_sid_cookie(cookies: CookieController, sid: str) -> None:
    """Set deskpilot_sid using Partitioned SameSite=None on HTTPS cloud iframes."""
    host = st.context.headers.get("host", "")
    if "localhost" in host or "127.0.0.1" in host:
        cookies.set("deskpilot_sid", sid, max_age=30 * 24 * 3600, same_site="lax")
    else:
        cookies.set(
            "deskpilot_sid",
            sid,
            max_age=30 * 24 * 3600,
            same_site="none",
            secure=True,
            partitioned=True,
        )


cookies = CookieController()
sid = st.context.cookies.get("deskpilot_sid") or cookies.get("deskpilot_sid")
if sid:
    st.session_state.session_id = sid
elif not st.session_state.get("session_id"):
    if st.session_state.get("_cookie_waited"):
        sid = uuid4().hex[:12]
        _set_sid_cookie(cookies, sid)
        st.session_state.session_id = sid
    else:
        st.session_state["_cookie_waited"] = True
        st.session_state.session_id = ""
if "thread_id" not in st.session_state:
    st.session_state.thread_id = uuid4().hex[:8]
if "messages" not in st.session_state:
    st.session_state.messages = []

with st.sidebar:
    if st.button("New conversation"):
        st.session_state.messages = []
        st.session_state.thread_id = uuid4().hex[:8]
        st.session_state.pop("confirm_delete", None)
        st.rerun()
    st.divider()
    st.subheader("Past conversations")
    if warning := st.session_state.pop("delete_warning", None):
        st.warning(warning)

    try:
        conversations = list_conversations(session_id=st.session_state.session_id)
    except Exception:
        logger.exception("Failed to load past conversations")
        st.error(ERROR_MSG)
        conversations = []

    pinned_convs = [c for c in conversations if c.get("pinned")]
    recent_convs = [c for c in conversations if not c.get("pinned")]

    sections = []
    if pinned_convs:
        sections.append(("Pinned", pinned_convs))
    if recent_convs:
        sections.append(("Recent", recent_convs))

    for label, items in sections:
        st.caption(label)
        for conv in items:
            tid = conv["thread_id"]
            is_pinned = bool(conv.get("pinned"))
            c1, c2 = st.columns([5, 1])
            if c1.button(conv["title"], key=f"open_{tid}", use_container_width=True):
                try:
                    history = get_thread_history(tid)
                except Exception:
                    logger.exception("Failed to load conversation %s", tid)
                    st.error(ERROR_MSG)
                else:
                    st.session_state.thread_id = tid
                    st.session_state.messages = history
                    st.session_state.pop("confirm_delete", None)
                    st.rerun()
            with c2.popover("⋯", help="Options"):
                if st.button(
                    "Unpin" if is_pinned else "Pin",
                    key=f"pin_{tid}",
                    use_container_width=True,
                ):
                    try:
                        set_pinned(tid, not is_pinned)
                    except Exception:
                        logger.exception("Failed to update pin for %s", tid)
                        st.error(ERROR_MSG)
                    else:
                        st.rerun()
                if st.button("Delete", key=f"del_{tid}", use_container_width=True):
                    st.session_state["confirm_delete"] = tid
                    st.rerun()

            if st.session_state.get("confirm_delete") == tid:
                st.caption("Delete this conversation?")
                yes_col, no_col = st.columns(2)
                if yes_col.button("Yes, delete", key=f"confirm_yes_{tid}"):
                    try:
                        deleted = remove_conversation(tid)
                    except Exception:
                        logger.exception("Failed to delete conversation %s", tid)
                        st.error(ERROR_MSG)
                    else:
                        if not deleted:
                            st.session_state["delete_warning"] = (
                                "This conversation has a pending approval and can't be deleted yet."
                            )
                        elif st.session_state.thread_id == tid:
                            st.session_state.thread_id = uuid4().hex[:8]
                            st.session_state.messages = []
                        st.session_state.pop("confirm_delete", None)
                        st.rerun()
                if no_col.button("Cancel", key=f"confirm_no_{tid}"):
                    st.session_state.pop("confirm_delete", None)
                    st.rerun()

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])
        if msg.get("caption"):
            st.caption(msg["caption"])

if question := st.chat_input("Ask about HR, IT or anything else"):
    if not question.strip():
        st.warning("Please enter a question.")
        st.stop()
    if len(question) > 500:
        st.warning("Please keep your question under 500 characters.")
        st.stop()

    now = time.monotonic()
    if now - st.session_state.get("last_ask", 0) < 3:
        st.warning("Please wait a few seconds between questions.")
        st.stop()
    if st.session_state.get("ask_count", 0) >= 25:
        st.warning("Session limit reached. Please start a new session later.")
        st.stop()
    st.session_state["last_ask"] = now
    st.session_state["ask_count"] = st.session_state.get("ask_count", 0) + 1

    if not st.session_state.session_id:
        st.session_state.session_id = uuid4().hex[:12]
        _set_sid_cookie(cookies, st.session_state.session_id)

    try:
        upsert_conversation(
            st.session_state.thread_id,
            question[:60],
            session_id=st.session_state.session_id,
        )
    except Exception:
        logger.exception("Failed to save conversation %s", st.session_state.thread_id)
        st.error(ERROR_MSG)
        st.stop()

    st.session_state.messages.append({"role": "user", "content": question, "caption": ""})
    with st.chat_message("user"):
        st.write(question)

    with st.spinner("Thinking..."):
        try:
            result = run_graph(
                question,
                st.session_state.thread_id,
                session_id=st.session_state.session_id,
            )
        except Exception:
            logger.exception("Failed to run graph for thread %s", st.session_state.thread_id)
            st.error(ERROR_MSG)
            st.stop()

    content = result["answer"] or PENDING_MESSAGE
    sources = list(dict.fromkeys(d["source"] for d in result["retrieved_docs"] if d.get("source")))
    parts = [f"Route: {result['category']}"]
    if sources:
        parts.append(f"Sources: {', '.join(sources)}")
    if result["ticket_id"] > 0:
        parts.append(f"Ticket #{result['ticket_id']}")
    if result["paused"]:
        parts.append("Waiting for manager approval")
    if result["rewrite_count"] > 0:
        parts.append(f"rewrites: {result['rewrite_count']}")
    if result["revise_count"] > 0:
        parts.append(f"revisions: {result['revise_count']}")
    caption = " | ".join(parts)

    st.session_state.messages.append({"role": "assistant", "content": content, "caption": caption})
    with st.chat_message("assistant"):
        st.write(content)
        if caption:
            st.caption(caption)

    if result["paused"]:
        # The paused thread is waiting for its manager's decision; new input on it could overwrite the pause.
        st.session_state.thread_id = uuid4().hex[:8]

