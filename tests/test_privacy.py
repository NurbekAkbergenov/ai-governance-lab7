import unittest

from app.privacy import mask_pii


class PrivacyTests(unittest.TestCase):
    def test_lab_example(self):
        text = "My name is John. Contact me at john@example.com or +123456789."
        self.assertEqual(mask_pii(text), "My name is John. Contact me at [EMAIL] or [PHONE].")

    def test_email_alias_subdomain_and_multiple_recipients(self):
        text = "Email J.Doe+shop@eu.example.org, then sam@example.co.uk."
        self.assertEqual(mask_pii(text), "Email [EMAIL], then [EMAIL].")

    def test_phone_formats_and_extensions(self):
        for number in (
            "(202) 555-0148", "+44 20 7946 0958", "+7 (701) 555-12-34",
            "202.555.0148 ext. 17", "2025550148", "555-0148",
        ):
            with self.subTest(number=number):
                self.assertEqual(mask_pii(f"Call {number} today."), "Call [PHONE] today.")

    def test_date_short_identifier_and_existing_labels_survive(self):
        text = "Case AB12345 opened on 2025-04-18. Reply to [EMAIL] or [PHONE]."
        self.assertEqual(mask_pii(text), text)

    def test_masking_is_idempotent(self):
        once = mask_pii("Call +1 202 555 0117 or email support.22@example.org.")
        self.assertEqual(once, "Call [PHONE] or email [EMAIL].")
        self.assertEqual(mask_pii(once), once)
