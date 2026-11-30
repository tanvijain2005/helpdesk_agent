"""DeskPilot Streamlit chat UI (Stage 9)."""

from uuid import uuid4
import streamlit as st
from src.graph import PENDING_MESSAGE, resume_graph, run_graph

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
    st.markdown(
        "**Example questions:**\n"
        "- How many days of Casual Leave do full-time employees receive?\n"
        "- What is the VPN portal address for US East and Central?\n"
        "- What does HTTP 429 Too Many Requests mean?\n"
        "- I need a new laptop"
    )

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])
        if msg.get("caption"):
            st.caption(msg["caption"])

if question := st.chat_input("Ask about HR, IT or anything else"):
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

