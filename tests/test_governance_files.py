import csv
import unittest
from pathlib import Path

GOVERNANCE = Path(__file__).resolve().parents[1] / "governance"


class GovernanceFileTests(unittest.TestCase):
    def test_register_has_assessed_risks_and_owners(self):
        fields = ["Risk ID", "Risk Description", "Likelihood", "Impact", "Risk Level",
                  "Mitigation Strategy", "Responsible Owner"]
        with (GOVERNANCE / "risk-register.csv").open(encoding="utf-8", newline="") as source:
            reader = csv.DictReader(source)
            self.assertEqual(reader.fieldnames, fields)
            rows = list(reader)
        self.assertGreaterEqual(len(rows), 5)
        self.assertEqual(len({r["Risk ID"] for r in rows}), len(rows))
        scores = {"Low": 1, "Medium": 2, "High": 3}
        for row in rows:
            self.assertTrue(all(row[f].strip() for f in fields))
            for field in ("Likelihood", "Impact", "Risk Level"):
                self.assertIn(row[field], scores)
            score = scores[row["Likelihood"]] * scores[row["Impact"]]
            expected = "High" if score >= 6 else "Medium" if score >= 3 else "Low"
            self.assertEqual(row["Risk Level"], expected, row["Risk ID"])

    def test_policy_has_all_required_sections(self):
        policy = (GOVERNANCE / "ai-governance-policy.md").read_text(encoding="utf-8")
        headings = {line.removeprefix("## ") for line in policy.splitlines() if line.startswith("## ")}
        required = {"Purpose and Scope", "Data Protection", "Human Oversight",
                    "Transparency", "Audit Logging", "Incident Reporting"}
        self.assertLessEqual(required, headings)
