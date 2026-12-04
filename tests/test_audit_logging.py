import json
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock
from uuid import UUID, uuid4

from app.audit_logger import AuditLogger, AuditUnavailable, Event
from app.service import Conversation, ModelUnavailable, handle_request


class AuditLoggingTests(unittest.TestCase):
    def setUp(self):
        self.temp = Path(self.enterContext(TemporaryDirectory()))
        self.path = self.temp / "audit.jsonl"
        self.audit = AuditLogger(self.path)

    def rows(self):
        return [json.loads(line) for line in self.path.read_text(encoding="utf-8").splitlines()]

    def test_normal_and_reviewed_requests_emit_required_events(self):
        model = Mock(return_value="Write to billing@example.org.")
        chat = Conversation()
        handle_request("Find a receipt for test@example.com.", chat, model, self.audit)
        handle_request("Should this customer receive a loan?", chat, model, self.audit)
        rows = self.rows()
        self.assertEqual([r["event_type"] for r in rows], [
            "user_request_received", "governance_control_triggered", "pii_masked",
            "governance_control_triggered", "pii_masked", "ai_response_generated",
            "user_request_received", "governance_control_triggered", "human_review_requested",
        ])
        self.assertEqual({r["control"] for r in rows if "control" in r},
                         {"input_masking", "output_masking", "human_review"})
        self.assertEqual({r["request_id"] for r in rows[:6]}, {rows[0]["request_id"]})
        self.assertEqual({r["request_id"] for r in rows[6:]}, {str(chat.active_review.reference)})
        self.assertNotEqual(rows[0]["request_id"], rows[-1]["request_id"])
        for row in rows:
            self.assertEqual(datetime.fromisoformat(row["timestamp"]).utcoffset(), timedelta(0))
            self.assertEqual(UUID(row["request_id"]).version, 4)
            self.assertLessEqual(set(row), {"timestamp", "event_type", "request_id", "control"})
        model.assert_called_once()

    def test_input_output_and_secret_values_do_not_enter_log(self):
        samples = ["test@example.org", "+1 202 555 0109", "EXAMPLE_PASSWORD",
                   "EXAMPLE_API_KEY", "EXAMPLE_TOKEN"]
        handle_request(" ".join(samples), Conversation(), lambda _: "PRIVATE_MODEL_TEXT", self.audit)
        contents = self.path.read_text(encoding="utf-8")
        for value in [*samples, "PRIVATE_MODEL_TEXT"]:
            self.assertNotIn(value, contents)

    def test_logger_rejects_arbitrary_strings(self):
        for args in (
            ("private text", uuid4()), (Event.RECEIVED, "user@sample.test"),
            (Event.CONTROL, uuid4(), "secret"),
        ):
            with self.subTest(args=args), self.assertRaises(TypeError):
                self.audit.record(*args)
        self.assertFalse(self.path.exists())

    def test_unwritable_destination_stops_before_model(self):
        model = Mock()
        chat = Conversation()
        with self.assertRaises(AuditUnavailable):
            handle_request("Where is my receipt?", chat, model, AuditLogger(self.temp))
        model.assert_not_called()
        self.assertEqual(chat.messages, [])

    def test_empty_and_failed_responses_do_not_create_success_events(self):
        for model in (Mock(return_value=" "), Mock(side_effect=ModelUnavailable())):
            chat = Conversation()
            with self.assertRaises(ModelUnavailable):
                handle_request("What is a receipt?", chat, model, self.audit)
            self.assertEqual(chat.messages, [])
        self.assertEqual([r["event_type"] for r in self.rows()],
                         ["user_request_received", "model_error"] * 2)

    def test_output_is_withheld_if_last_audit_write_fails(self):
        class FailingAudit(AuditLogger):
            def record(self, event, request_id, control=None):
                if event == Event.AI_REPLY:
                    raise AuditUnavailable()
                super().record(event, request_id, control)

        chat = Conversation()
        with self.assertRaises(AuditUnavailable):
            handle_request("Locate receipt.", chat, lambda _: "result", FailingAudit(self.path))
        self.assertEqual(chat.messages, [])
