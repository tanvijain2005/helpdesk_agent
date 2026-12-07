"""DeskPilot manager approval inbox (Stage 12)."""

import hmac
import logging
import time
import streamlit as st
from src.config import MANAGER_PASSWORD
from src.db import list_pending
from src.graph import resume_graph

logger = logging.getLogger(__name__)
ERROR_MSG = "Something went wrong. Please try again in a moment."

st.set_page_config(page_title="Pending approvals", page_icon="🛎️")
st.title("Pending approvals")

if not MANAGER_PASSWORD:
    st.error("Approvals are locked: no manager password is configured.")
    st.stop()

if "manager_ok" not in st.session_state:
    st.session_state["manager_ok"] = False
if "pw_attempts" not in st.session_state:
    st.session_state["pw_attempts"] = 0

if not st.session_state["manager_ok"]:
    if st.session_state["pw_attempts"] >= 5:
        st.error("Too many failed attempts. Please restart your session.")
        st.stop()
    entered = st.text_input("Manager password", type="password")
    if st.button("Unlock"):
        if hmac.compare_digest(entered, MANAGER_PASSWORD):
            st.session_state["manager_ok"] = True
            st.session_state["pw_attempts"] = 0
            st.rerun()
        else:
            st.session_state["pw_attempts"] += 1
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

try:
    pending = list_pending()
except Exception:
    logger.exception("Failed to load pending approvals")
    st.error(ERROR_MSG)
    st.stop()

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
                try:
                    result = resume_graph(tid, True)
                except Exception:
                    logger.exception("Failed to approve thread %s", tid)
                    st.error(ERROR_MSG)
                else:
                    st.success(result["answer"])
            if col2.button("Reject", key=f"reject_{tid}"):
                try:
                    result = resume_graph(tid, False)
                except Exception:
                    logger.exception("Failed to reject thread %s", tid)
                    st.error(ERROR_MSG)
                else:
                    st.warning(result["answer"])

