"""DeskPilot Streamlit chat UI (Stage 10)."""

from uuid import uuid4
import streamlit as st
from src.db import list_conversations, upsert_conversation
from src.graph import PENDING_MESSAGE, get_thread_history, run_graph

st.set_page_config(page_title="DeskPilot", page_icon="🛎️")
st.title("DeskPilot ")

if "thread_id" not in st.session_state:
    st.session_state.thread_id = uuid4().hex[:8]
if "messages" not in st.session_state:
    st.session_state.messages = []

with st.sidebar:
    if st.button("New conversation"):
        st.session_state.messages = []
        st.session_state.thread_id = uuid4().hex[:8]
        st.rerun()
    st.divider()
    st.subheader("Past conversations")
    for conv in list_conversations():
        if st.button(conv["title"], key=f"conv_{conv['thread_id']}"):
            st.session_state.thread_id = conv["thread_id"]
            st.session_state.messages = get_thread_history(conv["thread_id"])
            st.rerun()

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])
        if msg.get("caption"):
            st.caption(msg["caption"])

if question := st.chat_input("Ask about HR, IT or anything else"):
    upsert_conversation(st.session_state.thread_id, question[:60])
    st.session_state.messages.append({"role": "user", "content": question, "caption": ""})
    with st.chat_message("user"):
        st.write(question)

    with st.spinner("Thinking..."):
        result = run_graph(question, st.session_state.thread_id)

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

