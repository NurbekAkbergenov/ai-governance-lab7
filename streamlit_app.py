"""Streamlit's chatbot template adapted for the AI governance lab."""

import os
from functools import partial
from pathlib import Path

import streamlit as st

from app.audit_logger import AuditLogger, AuditUnavailable
from app.responders import offline_reply, openai_reply
from app.service import Conversation, ModelUnavailable, handle_request

st.set_page_config(page_title="Support assistant")
st.title("Support assistant")
st.write("Ask a general support question or request a human review.")
st.caption("Email addresses and phone numbers are masked. Use synthetic examples for this lab.")

if "conversation" not in st.session_state:
    st.session_state.conversation = Conversation()
conversation = st.session_state.conversation

with st.sidebar:
    mode = st.radio(
        "Response source", ["Offline demo", "OpenAI"],
        on_change=conversation.new_case,
    )
    demo = mode == "Offline demo"
    responder = offline_reply
    ready = True
    if demo:
        st.caption("Scripted replies run on this computer.")
    else:
        key = os.getenv("OPENAI_API_KEY") or st.text_input("OpenAI API key", type="password")
        ready = bool(key)
        if ready:
            responder = partial(
                openai_reply, api_key=key, model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
            )
        st.caption("OpenAI receives masked chat history and generates the reply. Verify important information.")
    st.button("Start a new case", on_click=conversation.new_case)
    st.caption("Starting a case or switching source clears this conversation. Pending cases stay in this session's queue.")

if prompt := st.chat_input("Message", disabled=not ready, max_chars=4000):
    audit = AuditLogger(Path(os.getenv("GOVERNANCE_AUDIT_PATH", "var/audit.jsonl")))
    try:
        handle_request(prompt, conversation, responder, audit, demo=demo)
    except AuditUnavailable:
        st.error("The audit log is unavailable. This turn could not be completed.")
    except ModelUnavailable:
        st.error("The model could not return a reply. Try again later.")

for message in conversation.messages:
    with st.chat_message(message.role):
        st.caption(message.label)
        st.text(message.content)

if conversation.review_queue:
    with st.expander(f"Simulated review queue ({len(conversation.review_queue)})"):
        for ticket in conversation.review_queue:
            st.write(f"**{ticket.status}** — {ticket.reason}")
            st.code(str(ticket.reference), language=None)
            for request in ticket.requests:
                st.text(request)
