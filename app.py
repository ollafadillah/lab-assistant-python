from __future__ import annotations

from datetime import date

import pandas as pd
import streamlit as st

from lab_assistant import KnowledgeBase, answer_question, load_inventory


st.set_page_config(
    page_title="Lab Equipment Assistant",
    page_icon="",
    layout="wide",
)

st.markdown(
    """
    <style>
    .block-container {max-width: 1180px; padding-top: 2rem;}
    [data-testid="stSidebar"] {background: #f5f7f5;}
    .source-card {
        border-left: 4px solid #3d7a57;
        background: #f5faf7;
        padding: 0.75rem 1rem;
        margin-bottom: 0.6rem;
        border-radius: 0.35rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource
def get_knowledge_base() -> KnowledgeBase:
    return KnowledgeBase()


@st.cache_data
def get_inventory() -> list[dict[str, str]]:
    return load_inventory()


knowledge = get_knowledge_base()
inventory = get_inventory()

st.title("Lab Equipment Assistant")
st.caption("Room B-204 | Safety, operation, fault reporting and equipment status")

with st.sidebar:
    st.header("Lab overview")
    frame = pd.DataFrame(inventory)
    status_counts = frame["status"].value_counts()
    st.metric("Total assets", len(frame))
    st.metric("In service", int(status_counts.get("In service", 0)))
    st.metric("Out of service", int(status_counts.get("Out of service", 0)))
    st.metric("Maintenance", int(status_counts.get("Maintenance", 0)))
    st.divider()
    st.caption("Use: LAB-104, 24 V, isopropyl alcohol")

tab_chat, tab_inventory = st.tabs(["Assistant", "Equipment inventory"])

with tab_chat:
    if "messages" not in st.session_state:
        st.session_state.messages = [
            {
                "role": "assistant",
                "content": (
                    "Ask me about lab safety, instrument operation, calibration, "
                    "fault reporting or equipment status."
                ),
                "evidence": [],
            }
        ]

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if message.get("evidence"):
                for item in message["evidence"][:3]:
                    st.markdown(
                        f'<div class="source-card"><b>{item.document_code}</b> '
                        f'- Page {item.page}<br>{item.text[:420].replace(chr(10), " ")}</div>',
                        unsafe_allow_html=True,
                    )

    question = st.chat_input("Ask a question...")
    if question:
        with st.chat_message("user"):
            st.markdown(question)
        answer, evidence = answer_question(
            question,
            inventory=inventory,
            knowledge=knowledge,
            as_of=date.today(),
        )
        st.session_state.messages.append(
            {"role": "user", "content": question, "evidence": []}
        )
        with st.chat_message("assistant"):
            st.markdown(answer)
            for item in evidence[:3]:
                st.markdown(
                    f'<div class="source-card"><b>{item.document_code}</b> '
                    f'- Page {item.page}<br>{item.text[:420].replace(chr(10), " ")}</div>',
                    unsafe_allow_html=True,
                )
        st.session_state.messages.append(
            {"role": "assistant", "content": answer, "evidence": evidence}
        )

with tab_inventory:
    frame = pd.DataFrame(inventory)
    statuses = ["All"] + sorted(frame["status"].unique().tolist())
    selected_status = st.selectbox("Status", statuses)
    search = st.text_input("Search asset, equipment, model or technician")

    filtered = frame
    if selected_status != "All":
        filtered = filtered[filtered["status"] == selected_status]
    if search:
        needle = search.lower()
        filtered = filtered[
            filtered.astype(str).apply(
                lambda row: row.str.lower().str.contains(needle, regex=False).any(),
                axis=1,
            )
        ]
    st.dataframe(
        filtered,
        use_container_width=True,
        hide_index=True,
    )
