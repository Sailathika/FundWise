# FundWise AI

Streamlit frontend for the FundWise AI grant and funding finder.

**Status:** the AI backend is not connected. Replies are placeholders and are labelled as such.

## Install and run

Requires Python 3.10 or newer.

```bash
cd fundwise-ai
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

The app opens at http://localhost:8501. Run commands from this folder so that the theme in
`.streamlit/config.toml` is picked up.

## Project structure

| File | What it does |
|---|---|
| `app.py` | Entry point: page setup, CSS, view switching |
| `components.py` | Navigation, welcome screen, chat, saved opportunities, profile |
| `state.py` | Session state and the actions that change it |
| `agent_client.py` | The backend boundary (placeholder for now) |
| `styles.css` | Custom styling |
| `.streamlit/config.toml` | Theme colours (the folder is hidden on macOS and Linux) |
| `tests/test_app.py` | Interaction tests: `python -m unittest discover tests` |

## Connecting watsonx Orchestrate

Replace the body of `get_agent_response()` in `agent_client.py`:

1. Call your existing FundWise orchestrator. It keeps routing to its four agents as it does now.
2. Send `message`, and pass `thread_id` to continue a conversation. Include `profile` in
   whatever form your orchestrator expects.
3. Return an `AgentResponse` with `text`, the new `thread_id` and `is_placeholder=False`.
4. To get a **Save** button on results, fill `opportunities` with `Opportunity` objects. This
   needs the orchestrator to return structured data; only include values it actually provided.
5. Set a request timeout and raise on failure. The UI shows an error with a retry button.

Keep API keys in environment variables or `.streamlit/secrets.toml`, never in the code, and do
not commit them. Check IBM's current documentation for authentication and endpoint details.

Then update the preview wording: the "AI agents not yet connected" label in
`welcome_screen()`, and the placeholder test expectations.

## Limitations

- Chat, saved opportunities and profile last for the browser session. Refreshing the page
  clears them; add a database if they need to persist.
- There are no user accounts or sign-in.
- Some styling relies on Streamlit's internal element names, so check the layout after
  upgrading Streamlit.
