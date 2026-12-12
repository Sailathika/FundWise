"""UI building blocks: navigation, chat, saved opportunities and startup profile."""

import html
import logging

import streamlit as st

import state
from agent_client import Opportunity, get_agent_response

logger = logging.getLogger(__name__)

EXAMPLE_PROMPTS = [
    "Find government grants for an early-stage startup in Tamil Nadu.",
    "Am I eligible for startup funding without company registration?",
    "Find sustainability and green technology grants.",
    "What documents are required to apply for startup grants?",
]
STAGES = ["Idea", "Prototype / MVP", "Early revenue", "Growth", "Scaling"]
REGISTRATION = [
    "Not registered",
    "Registration in progress",
    "Private Limited Company",
    "Limited Liability Partnership",
    "Partnership firm",
    "Sole proprietorship",
    "Other",
]
ASSISTANT_AVATAR = ":material/auto_awesome:"
USER_AVATAR = ":material/person:"


def _escape(text: str) -> str:
    return html.escape(str(text), quote=True)


# ---------- Navigation ----------

def top_nav() -> None:
    view = st.session_state.view
    with st.container(key="topnav", horizontal=True, vertical_alignment="center",
                      horizontal_alignment="distribute"):
        st.html(
            '<div class="brand"><div class="brand-mark">F</div><div>'
            '<div class="brand-name">FundWise AI</div>'
            '<div class="brand-sub">Your AI-powered funding discovery assistant</div>'
            "</div></div>",
            width="content",
        )
        with st.container(key="navlinks", horizontal=True, width="content", gap="small"):
            st.button("New chat", icon=":material/add:", key="nav_new",
                      on_click=state.new_conversation)
            count = len(st.session_state.saved)
            st.button(f"Saved ({count})" if count else "Saved", icon=":material/bookmark:",
                      key="nav_saved", on_click=state.set_view, args=("saved",),
                      type="primary" if view == "saved" else "secondary",
                      help="Saved Opportunities")
            st.button("Profile", icon=":material/account_circle:", key="nav_profile",
                      on_click=state.set_view, args=("profile",),
                      type="primary" if view == "profile" else "secondary",
                      help="Startup profile")


def view_header(title: str, caption: str) -> None:
    st.button("Back to chat", icon=":material/arrow_back:", key="back", type="tertiary",
              on_click=state.set_view, args=("chat",))
    st.html(f'<h2 class="view-title">{_escape(title)}</h2>'
            f'<p class="view-caption">{_escape(caption)}</p>')


# ---------- Chat ----------

def welcome_screen() -> None:
    st.html(
        '<div class="welcome"><h1>Welcome to FundWise AI</h1>'
        "<p>Discover funding opportunities that match your startup. Ask me anything about "
        "grants, eligibility and application requirements.</p>"
        '<span class="pill">Preview · AI agents not yet connected</span></div>'
    )
    with st.container(key="examples"):
        for row in range(0, len(EXAMPLE_PROMPTS), 2):
            columns = st.columns(2)
            for offset, column in enumerate(columns):
                index = row + offset
                column.button(EXAMPLE_PROMPTS[index], key=f"example_{index}", width="stretch",
                              on_click=state.submit_message, args=(EXAMPLE_PROMPTS[index],))


def _opportunity_details(item: dict) -> str:
    rows = [("Funding organisation", item["organisation"]), ("Funding amount", item["amount"]),
            ("Application deadline", item["deadline"])]
    cells = "".join(
        f"<div><span>{label}</span><strong>{_escape(value or 'Not specified')}</strong></div>"
        for label, value in rows
    )
    return (f'<div class="opp-title">{_escape(item["scheme_name"])}</div>'
            f'<div class="opp-grid">{cells}</div>')


def _source_link(url: str) -> None:
    url = state.safe_url(url)
    if url:
        st.link_button("Official source", url, icon=":material/open_in_new:")
    else:
        st.caption("No official source link")


def _opportunity_result(opportunity: Opportunity, key: str) -> None:
    """A card for an opportunity inside an assistant reply."""
    with st.container(border=True):
        st.html(_opportunity_details(vars(opportunity)))
        with st.container(horizontal=True, vertical_alignment="center"):
            _source_link(opportunity.source_url)
            saved = state.is_saved(opportunity)
            st.button("Saved" if saved else "Save", key=key, disabled=saved,
                      icon=":material/bookmark:", on_click=state.save_opportunity,
                      args=(opportunity,))


def _message(index: int, message: dict) -> None:
    role = message["role"]
    avatar = USER_AVATAR if role == "user" else ASSISTANT_AVATAR
    # The container key becomes a CSS class that styles.css uses to align each side.
    with st.container(key=f"msg-{role}-{index}"):
        with st.chat_message(role, avatar=avatar):
            if role == "user":
                st.html(f'<div class="user-text">{_escape(message["content"])}</div>')
                return
            if message.get("is_error"):
                st.error(message["content"], icon=":material/error:")
                if index == len(st.session_state.messages) - 1:
                    st.button("Try again", key=f"retry_{index}", on_click=state.retry_last)
                return
            if message.get("is_placeholder"):
                st.html('<span class="pill">Placeholder · not AI-generated</span>')
            else:
                st.html('<span class="pill">AI-generated · verify with the official source</span>')
            # Escape "$" so that amounts are not rendered as LaTeX.
            st.markdown(message["content"].replace("$", "\\$"))
            for n, opportunity in enumerate(message.get("opportunities", [])):
                _opportunity_result(opportunity, key=f"save_{index}_{n}")


def _generate_reply() -> None:
    messages = st.session_state.messages
    history = [{"role": m["role"], "content": m["content"]}
               for m in messages[:-1] if not m.get("is_error")]
    with st.container(key="msg-assistant-pending"):
        with st.chat_message("assistant", avatar=ASSISTANT_AVATAR):
            typing = st.empty()
            typing.html('<div class="typing" role="status">FundWise is typing'
                        "<i></i><i></i><i></i></div>")
            try:
                response = get_agent_response(
                    messages[-1]["content"], history,
                    dict(st.session_state.profile), st.session_state.thread_id,
                )
                if not response.text.strip():
                    raise ValueError("Empty response from the backend")
                st.session_state.thread_id = response.thread_id
                reply = {"role": "assistant", "content": response.text,
                         "is_placeholder": response.is_placeholder,
                         "opportunities": response.opportunities}
            except Exception:
                logger.exception("Agent request failed")
                reply = {"role": "assistant", "is_error": True,
                         "content": "Sorry, I couldn't get a response. Please try again."}
    messages.append(reply)
    st.rerun()


def chat_view() -> None:
    pending = state.is_pending()
    st.chat_input(
        "Ask about grants, eligibility or documents… (Shift+Enter for a new line)",
        key="chat_text", max_chars=4000, disabled=pending,
        on_submit=lambda: state.submit_message(st.session_state.chat_text),
    )
    welcome = st.empty()
    if not st.session_state.messages:
        with welcome.container():
            welcome_screen()
        return
    for index, message in enumerate(st.session_state.messages):
        _message(index, message)
    if pending:
        _generate_reply()


# ---------- Saved Opportunities ----------

def _add_opportunity_form() -> None:
    with st.expander("Add an opportunity yourself", icon=":material/add:"):
        with st.form("add_opportunity", clear_on_submit=False, border=False):
            name = st.text_input("Scheme name *")
            organisation = st.text_input("Funding organisation")
            left, right = st.columns(2)
            amount = left.text_input("Funding amount")
            deadline = right.text_input("Application deadline", placeholder="Date or 'Rolling'")
            url = st.text_input("Official source link", placeholder="https://")
            if not st.form_submit_button("Save opportunity", type="primary"):
                return
        if not name.strip():
            st.warning("Please enter the scheme name.")
        elif url.strip() and not state.safe_url(url):
            st.warning("The source link must start with http:// or https://")
        elif state.save_opportunity(Opportunity(
                name.strip(), organisation.strip(), amount.strip(), deadline.strip(), url.strip())):
            st.toast("Opportunity saved")
            st.rerun()
        else:
            st.info("That opportunity is already saved.")


def saved_view() -> None:
    view_header("Saved Opportunities", "Kept for this browser session only.")
    saved = st.session_state.saved
    if not saved:
        st.html('<div class="empty"><strong>No saved opportunities yet</strong>'
                "<p>Opportunities you save will appear here. You can also add one "
                "you have found yourself.</p></div>")
    for index, item in enumerate(saved):
        with st.container(border=True, key=f"saved-{index}"):
            st.html(_opportunity_details(item))
            with st.container(horizontal=True, vertical_alignment="center",
                              horizontal_alignment="distribute"):
                _source_link(item["source_url"])
                st.button("Remove", key=f"remove_{index}", icon=":material/delete:",
                          type="tertiary", on_click=state.remove_opportunity, args=(index,))
    _add_opportunity_form()


# ---------- Startup profile ----------

def profile_view() -> None:
    view_header("Startup profile",
                "Used to personalise funding discovery and eligibility checks once the agents "
                "are connected. Kept for this browser session only.")
    profile = st.session_state.profile
    with st.form("profile_form"):
        left, right = st.columns(2)
        name = left.text_input("Startup name", value=profile["name"])
        location = right.text_input("Startup location", value=profile["location"],
                                    placeholder="City, State")
        industry = left.text_input("Industry / domain", value=profile["industry"])
        stage = right.selectbox(
            "Startup stage", STAGES, placeholder="Select a stage",
            index=STAGES.index(profile["stage"]) if profile["stage"] in STAGES else None)
        registration = st.selectbox(
            "Registration status", REGISTRATION, placeholder="Select a status",
            index=REGISTRATION.index(profile["registration"])
            if profile["registration"] in REGISTRATION else None)
        description = st.text_area("Brief startup description", value=profile["description"],
                                   max_chars=1000)
        submitted = st.form_submit_button("Save profile", type="primary")
    if submitted:
        values = {"name": name, "location": location, "industry": industry,
                  "stage": stage, "registration": registration, "description": description}
        st.session_state.profile = {k: (v or "").strip() for k, v in values.items()}
        if any(st.session_state.profile.values()):
            st.success("Profile saved.")
        else:
            st.info("The profile is empty. Fill in at least one field to personalise answers.")
