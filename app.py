"""FundWise AI: Streamlit frontend. Run with `streamlit run app.py`."""
import os
from pathlib import Path

import streamlit as st

import components
import state
# Make Streamlit Cloud secrets available to the IBM client.
try:
    for key in ("WXO_SERVICE_URL", "WXO_API_KEY", "WXO_AGENT_ID"):
        if key in st.secrets:
            os.environ[key] = str(st.secrets[key])
except Exception:
    pass
st.set_page_config(page_title="FundWise AI", page_icon=":material/savings:", layout="centered")


def load_css() -> None:
    css_file = Path(__file__).with_name("styles.css")
    try:
        st.html(f"<style>{css_file.read_text(encoding='utf-8')}</style>")
    except OSError:
        st.warning("styles.css could not be loaded, so default styling is shown.")


def main() -> None:
    load_css()
    state.init_state()
    components.top_nav()
    views = {
        "chat": components.chat_view,
        "saved": components.saved_view,
        "profile": components.profile_view,
    }
    views.get(st.session_state.view, components.chat_view)()


main()
