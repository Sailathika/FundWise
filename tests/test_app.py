"""Interaction tests. Run from the project folder: python -m unittest discover tests"""

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from streamlit.testing.v1 import AppTest  # noqa: E402

import agent_client  # noqa: E402
import components  # noqa: E402


def start() -> AppTest:
    return AppTest.from_file(str(ROOT / "app.py"), default_timeout=15).run()


class AppTests(unittest.TestCase):
    def setUp(self):
        patcher = patch.object(agent_client, "PLACEHOLDER_DELAY_SECONDS", 0)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_example_prompt_is_answered_with_labelled_placeholder(self):
        at = start()
        at.button(key="example_0").click().run()
        messages = at.session_state.messages
        self.assertEqual([m["role"] for m in messages], ["user", "assistant"])
        self.assertTrue(messages[1]["is_placeholder"])
        self.assertFalse(at.exception)

    def test_blank_input_is_ignored(self):
        at = start()
        at.chat_input[0].set_value("   \n ").run()
        self.assertEqual(at.session_state.messages, [])

    def test_history_survives_navigation_and_new_chat_clears_it(self):
        at = start()
        at.chat_input[0].set_value("line one\nline two").run()
        at.button(key="nav_saved").click().run()
        at.button(key="back").click().run()
        self.assertEqual(len(at.session_state.messages), 2)
        at.button(key="nav_new").click().run()
        self.assertEqual(at.session_state.messages, [])

    def test_backend_error_is_shown_and_can_be_retried(self):
        at = start()
        with patch.object(components, "get_agent_response", side_effect=TimeoutError):
            at.button(key="example_1").click().run()
        self.assertTrue(at.session_state.messages[-1]["is_error"])
        self.assertEqual(len(at.error), 1)
        at.button(key="retry_1").click().run()
        self.assertTrue(at.session_state.messages[-1]["is_placeholder"])

    def test_returned_opportunity_can_be_saved_and_removed(self):
        reply = agent_client.AgentResponse(
            text="TEST ONLY", opportunities=[agent_client.Opportunity("Test scheme")])
        at = start()
        with patch.object(components, "get_agent_response", return_value=reply):
            at.button(key="example_0").click().run()
        at.button(key="save_1_0").click().run()
        self.assertEqual(len(at.session_state.saved), 1)
        self.assertTrue(at.button(key="save_1_0").disabled)
        at.button(key="nav_saved").click().run()
        at.button(key="remove_0").click().run()
        self.assertEqual(at.session_state.saved, [])

    def test_manual_save_validates_input(self):
        at = start()
        at.button(key="nav_saved").click().run()
        submit = lambda: next(b for b in at.button if b.label == "Save opportunity")
        submit().click().run()
        self.assertEqual(len(at.warning), 1)
        at.text_input[0].set_value("Test scheme")
        at.text_input[4].set_value("javascript:alert(1)")
        submit().click().run()
        self.assertEqual(at.session_state.saved, [])
        at.text_input[4].set_value("https://example.org")
        submit().click().run()
        self.assertEqual(len(at.session_state.saved), 1)

    def test_profile_is_saved_and_kept_after_navigation(self):
        at = start()
        at.button(key="nav_profile").click().run()
        at.text_input[0].set_value("Acme")
        at.selectbox[0].set_value("Idea")
        next(b for b in at.button if b.label == "Save profile").click().run()
        at.button(key="back").click().run()
        at.button(key="nav_profile").click().run()
        self.assertEqual(at.text_input[0].value, "Acme")
        self.assertEqual(at.selectbox[0].value, "Idea")


if __name__ == "__main__":
    unittest.main()
