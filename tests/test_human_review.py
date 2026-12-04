import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from app.audit_logger import AuditLogger
from app.human_review import PENDING_REVIEW, review_reason
from app.service import Conversation, handle_request


class HumanReviewTests(unittest.TestCase):
    def setUp(self):
        temp = self.enterContext(tempfile.TemporaryDirectory())
        self.audit = AuditLogger(Path(temp) / "audit.jsonl")
        self.chat = Conversation()
        self.model = Mock(return_value="General support.")

    def send(self, text):
        handle_request(text, self.chat, self.model, self.audit)

    def test_lab_loan_request_is_forwarded_without_model_call(self):
        self.send("Should this customer receive a loan? Contact lee@example.org.")
        ticket, = self.chat.review_queue
        self.assertEqual(ticket.status, PENDING_REVIEW)
        self.assertEqual(ticket.reason, "Lending and credit")
        self.assertEqual(ticket.requests, ["Should this customer receive a loan? Contact [EMAIL]."])
        self.assertIn("requires human review", self.chat.messages[-1].content)
        self.assertIn(str(ticket.reference), self.chat.messages[-1].content)
        self.model.assert_not_called()

    def test_other_defined_triggers(self):
        for prompt in (
            "Should we hire this person?", "Can we increase her credit limit?",
            "Decide this insurance claim.", "Can I speak to a human?",
        ):
            with self.subTest(prompt=prompt):
                self.assertIsNotNone(review_reason(prompt))

    def test_overdraft_is_held_for_review_before_generation(self):
        self.send("Should we extend an overdraft to this customer?")
        self.model.assert_not_called()
        self.assertEqual(self.chat.review_queue[0].status, PENDING_REVIEW)

    def test_follow_up_stays_on_same_ticket(self):
        self.send("Decide this mortgage application.")
        self.send("Go ahead. Please call +1 202 555 0148.")
        self.model.assert_not_called()
        ticket, = self.chat.review_queue
        self.assertEqual(ticket.requests[-1], "Go ahead. Please call [PHONE].")

    def test_fresh_case_uses_no_pending_case_content(self):
        self.send("Approve my loan.")
        self.chat.new_case()
        self.send("Where is my receipt?")
        messages = self.model.call_args.args[0]
        self.assertEqual([m["role"] for m in messages], ["system", "user"])
        self.assertEqual(messages[-1]["content"], "Where is my receipt?")
        self.assertEqual(len(self.chat.review_queue), 1)
        self.assertIsNone(self.chat.active_review)

    def test_general_support_and_personal_email_do_not_trigger_review(self):
        self.send("How do I find a receipt? Email loan@example.org.")
        self.model.assert_called_once()
        self.assertEqual(self.chat.review_queue, [])
