"""DeskPilot tickets list page (Stage 9)."""

import streamlit as st
from src.db import list_tickets

st.set_page_config(page_title="Tickets", page_icon="🛎️")
st.title("Tickets")

tickets = list_tickets()
if not tickets:
    st.info("No tickets yet.")
else:
    statuses = ["All"] + sorted({t["status"] for t in tickets})
    priorities = ["All"] + sorted({t["priority"] for t in tickets})
    col1, col2 = st.columns(2)
    status_filter = col1.selectbox("Status", statuses)
    priority_filter = col2.selectbox("Priority", priorities)

    filtered = [
        t
        for t in tickets
        if (status_filter == "All" or t["status"] == status_filter)
        and (priority_filter == "All" or t["priority"] == priority_filter)
    ]

    m1, m2 = st.columns(2)
    m1.metric("Total", len(filtered))
    m2.metric("High priority", sum(1 for t in filtered if t["priority"] == "high"))
    st.dataframe(filtered, use_container_width=True, hide_index=True)

