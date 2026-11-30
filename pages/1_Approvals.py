"""DeskPilot manager approval inbox (Stage 9)."""

import streamlit as st
from src.db import list_pending
from src.graph import resume_graph

st.set_page_config(page_title="Pending approvals", page_icon="🛎️")
st.title("Pending approvals")
st.caption("Demo only — no login is required on this page.")

pending = list_pending()
if not pending:
    st.info("No pending approvals.")
else:
    for row in pending:
        tid = row["thread_id"]
        with st.container(border=True):
            st.markdown(f"**{row['question']}**")
            st.write(f"Category: `{row['category']}` | Priority: `{row['priority']}`")
            st.write(row["summary"])
            col1, col2 = st.columns(2)
            if col1.button("Approve", key=f"approve_{tid}"):
                result = resume_graph(tid, True)
                st.success(result["answer"])
            if col2.button("Reject", key=f"reject_{tid}"):
                result = resume_graph(tid, False)
                st.warning(result["answer"])

