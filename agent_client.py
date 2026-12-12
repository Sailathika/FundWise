
"""Connect the FundWise Streamlit UI to IBM watsonx Orchestrate."""

import os
import time
from dataclasses import dataclass, field

import requests
from dotenv import load_dotenv

load_dotenv()

@dataclass
class Opportunity:
    scheme_name: str
    organisation: str = ""
    amount: str = ""
    deadline: str = ""
    source_url: str = ""

@dataclass
class AgentResponse:
    text: str
    is_placeholder: bool = False
    opportunities: list[Opportunity] = field(default_factory=list)
    thread_id: str | None = None


_token = None
_token_expiry = 0


def get_iam_token():
    """Exchange the IBM Cloud API key for an IAM access token."""
    global _token, _token_expiry

    if _token and time.time() < _token_expiry:
        return _token

    api_key = os.getenv("WXO_API_KEY")
    if not api_key:
        raise RuntimeError("WXO_API_KEY is missing from your .env file.")

    response = requests.post(
        "https://iam.cloud.ibm.com/identity/token",
        data={
            "grant_type": "urn:ibm:params:oauth:grant-type:apikey",
            "apikey": api_key,
        },
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        timeout=30,
    )
    response.raise_for_status()

    data = response.json()
    _token = data["access_token"]
    _token_expiry = time.time() + int(data.get("expires_in", 3600)) - 120

    return _token


def get_agent_response(
    message: str,
    history: list[dict],
    profile: dict,
    thread_id: str | None = None,
) -> AgentResponse:

    service_url = os.getenv("WXO_SERVICE_URL", "").rstrip("/")
    agent_id = os.getenv("WXO_AGENT_ID")

    if not service_url or not agent_id:
        raise RuntimeError(
            "WXO_SERVICE_URL or WXO_AGENT_ID is missing from .env."
        )

    token = get_iam_token()

    # Add the startup profile as context for the agent.
    profile_context = "\n".join(
        f"{key}: {value}"
        for key, value in profile.items()
        if str(value).strip()
    )

    user_message = message

    if profile_context:
        user_message += (
            "\n\nStartup profile context:\n" + profile_context
        )

    api_url = (
        f"{service_url}/v1/orchestrate/"
        f"{agent_id}/chat/completions"
    )

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }

    if thread_id:
        headers["X-IBM-THREAD-ID"] = thread_id

    payload = {
        "messages": [
            {"role": "user", "content": user_message}
        ],
        "stream": False,
    }

    response = requests.post(
        api_url,
        headers=headers,
        json=payload,
        timeout=120,
    )
    response.raise_for_status()

    data = response.json()

    reply = (
        data.get("choices", [{}])[0]
        .get("message", {})
        .get("content", "")
    )

    if isinstance(reply, list):
        reply = "\n".join(
            item.get("text", "")
            for item in reply
            if isinstance(item, dict)
        )

    if not reply:
        raise RuntimeError(
            "The Orchestrate API returned no assistant response."
        )

    return AgentResponse(
        text=reply,
        is_placeholder=False,
        thread_id=data.get("thread_id", thread_id),
    )
