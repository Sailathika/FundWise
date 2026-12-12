"""Session state: initialisation and every action that changes it."""

from dataclasses import asdict
from urllib.parse import urlparse

import streamlit as st

from agent_client import Opportunity

PROFILE_FIELDS = ("name", "location", "industry", "stage", "registration", "description")


def init_state() -> None:
    defaults = {
        "view": "chat",
        "messages": [],
        "thread_id": None,
        "saved": [],
        "profile": {key: "" for key in PROFILE_FIELDS},
    }
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)


def set_view(view: str) -> None:
    st.session_state.view = view


def submit_message(text: str) -> None:
    """Queue a user message. Blank input is ignored."""
    text = (text or "").strip()
    if text and not is_pending():
        st.session_state.messages.append({"role": "user", "content": text})
        st.session_state.view = "chat"


def is_pending() -> bool:
    """True while the last user message is still waiting for a reply."""
    messages = st.session_state.messages
    return bool(messages) and messages[-1]["role"] == "user"


def new_conversation() -> None:
    st.session_state.messages = []
    st.session_state.thread_id = None
    st.session_state.view = "chat"


def retry_last() -> None:
    """Drop a failed reply so that the question is sent again."""
    messages = st.session_state.messages
    if messages and messages[-1].get("is_error"):
        messages.pop()


def safe_url(url: str) -> str:
    """Return the URL if it is a plain http(s) link, otherwise an empty string."""
    url = (url or "").strip()
    try:
        parsed = urlparse(url)
    except ValueError:
        return ""
    return url if parsed.scheme in ("http", "https") and parsed.netloc else ""


def _identity(item: dict) -> tuple[str, str]:
    return item["scheme_name"].strip().lower(), item["source_url"].strip().lower()


def is_saved(opportunity: Opportunity) -> bool:
    target = _identity(asdict(opportunity))
    return any(_identity(item) == target for item in st.session_state.saved)


def save_opportunity(opportunity: Opportunity) -> bool:
    """Save an opportunity. Returns False if it is already saved."""
    if is_saved(opportunity):
        return False
    st.session_state.saved.append(asdict(opportunity))
    return True


def remove_opportunity(index: int) -> None:
    if 0 <= index < len(st.session_state.saved):
        st.session_state.saved.pop(index)
