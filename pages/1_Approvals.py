"""DeskPilot manager approval inbox (Stage 11)."""

import hmac
import time
import streamlit as st
from src.config import MANAGER_PASSWORD
from src.db import list_pending
from src.graph import resume_graph

st.set_page_config(page_title="Pending approvals", page_icon="🛎️")
st.title("Pending approvals")

if not MANAGER_PASSWORD:
    st.error("Approvals are locked: no manager password is configured.")
    st.stop()

if "manager_ok" not in st.session_state:
    st.session_state["manager_ok"] = False

if not st.session_state["manager_ok"]:
    entered = st.text_input("Manager password", type="password")
    if st.button("Unlock"):
        if hmac.compare_digest(entered, MANAGER_PASSWORD):
            st.session_state["manager_ok"] = True
            st.rerun()
        else:
            time.sleep(1)
            st.error("Incorrect password.")
    st.stop()

with st.sidebar:
    if st.button("Lock"):
        st.session_state["manager_ok"] = False
        st.rerun()

st.caption(
    "Demo approver login. A real deployment would route each request to the "
    "employee's own manager through company single sign-on."
)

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

