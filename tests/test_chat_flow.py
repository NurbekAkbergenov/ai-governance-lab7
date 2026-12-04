import json
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

import httpx
from openai import OpenAI
from streamlit.testing.v1 import AppTest

from app.audit_logger import AuditLogger
from app.service import Conversation, HISTORY_MESSAGES, Message, SYSTEM_MESSAGE, handle_request

APP = Path(__file__).resolve().parents[1] / "streamlit_app.py"


class ChatFlowTests(unittest.TestCase):
    def setUp(self):
        temp = Path(self.enterContext(TemporaryDirectory()))
        self.path = temp / "audit.jsonl"

    def test_model_receives_bounded_rescanned_history(self):
        chat = Conversation()
        chat.messages = [Message("user", "Old message", "You") for _ in range(HISTORY_MESSAGES)]
        chat.messages.extend([Message("assistant", "Legacy +123456789", "AI-generated reply"),
                              Message("system", "Unexpected historical instruction", "")])
        model = Mock(return_value="Please contact feedback@example.org.")
        handle_request("Email a@example.org", chat, model, AuditLogger(self.path))
        payload = model.call_args.args[0]
        self.assertEqual(payload[0], {"role": "system", "content": SYSTEM_MESSAGE})
        self.assertEqual(sum(m["role"] == "system" for m in payload), 1)
        self.assertLessEqual(len(payload), HISTORY_MESSAGES + 2)
        self.assertEqual(payload[-2:], [{"role": "assistant", "content": "Legacy [PHONE]"},
                                       {"role": "user", "content": "Email [EMAIL]"}])
        self.assertEqual(chat.messages[-1].content, "Please contact [EMAIL].")
        self.assertIn("history_masking", self.path.read_text(encoding="utf-8"))

    def test_ui_to_openai_http_boundary_then_review(self):
        captured = []

        def respond(request):
            self.assertEqual(request.url.path, "/v1/chat/completions")
            captured.append(json.loads(request.content))
            return httpx.Response(200, json={
                "id": "chatcmpl-fixture", "object": "chat.completion", "created": 1,
                "model": "fixture", "choices": [{
                    "index": 0, "finish_reason": "stop",
                    "message": {"role": "assistant", "content": "Contact receipt@example.org."},
                }],
            })

        def client(**kwargs):
            return OpenAI(**kwargs, base_url="https://test.invalid/v1",
                          http_client=httpx.Client(transport=httpx.MockTransport(respond)))

        self.enterContext(patch.dict(os.environ, {
            "OPENAI_API_KEY": "synthetic-fixture-key", "GOVERNANCE_AUDIT_PATH": str(self.path),
        }))
        self.enterContext(patch("app.responders.OpenAI", side_effect=client))
        app = AppTest.from_file(str(APP), default_timeout=15).run()
        app.radio[0].set_value("OpenAI").run()
        app.chat_input[0].set_value("Find a receipt for jo@example.org or +123456789.").run()
        self.assertFalse(list(app.exception))
        self.assertEqual(len(captured), 1)
        self.assertEqual(captured[0]["messages"][-1]["content"], "Find a receipt for [EMAIL] or [PHONE].")
        self.assertIs(captured[0]["store"], False)
        self.assertIn("AI-generated reply", [c.value for c in app.caption])
        self.assertIn("Contact [EMAIL].", [t.value for t in app.text])
        app.chat_input[0].set_value("Should this customer receive a loan?").run()
        self.assertFalse(list(app.exception))
        self.assertEqual(len(captured), 1)
        self.assertEqual(app.session_state["conversation"].active_review.status, "PENDING_REVIEW")
        self.assertEqual(app.expander[0].label, "Simulated review queue (1)")

    def test_demo_is_labeled_and_source_switch_clears_demo_context(self):
        self.enterContext(patch.dict(os.environ, {"GOVERNANCE_AUDIT_PATH": str(self.path)}))
        app = AppTest.from_file(str(APP), default_timeout=15).run()
        app.chat_input[0].set_value("Where is my receipt?").run()
        self.assertIn("Scripted demo reply", [c.value for c in app.caption])
        events = self.path.read_text(encoding="utf-8")
        self.assertIn("demo_response_generated", events)
        self.assertNotIn("ai_response_generated", events)
        app.radio[0].set_value("OpenAI").run()
        self.assertFalse(list(app.exception))
        self.assertEqual(app.session_state["conversation"].messages, [])
