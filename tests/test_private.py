import json
import unittest

from fastapi import HTTPException
from commercial.extract import facts
from commercial.private import analyze, isolated
from commercial.store import utc, later


class PrivateWorkflow(unittest.TestCase):
    def setUp(self):
        self.pack = dict(
            approval=dict(
                source="demo",
                reviewer="test",
                reference="demo-cleared",
                expires=later(utc(), 3600),
                customer_authorized=True,
                software_reviewed=True,
                local_processing=True,
                local_storage=True,
            ),
            documents=[
                dict(authority="A", reference="1", source="demo", text=clause)
                for clause in (
                    "All banks may apply. Estimated ₹450 crore.",
                    "  All banks may  apply. Estimated   ₹450 crore.",
                    "Scheduled commercial banks shall not apply, except regional rural banks. Estimated ₹405 crore. Effective 2030-03-01.",
                )
            ],
        )

    def test_isolated_review(self):
        rows = isolated(json.dumps(self.pack).encode())["A/1"]
        self.assertEqual(len(rows), 2)
        self.assertEqual(
            set(rows[1]["changed_fields"]),
            {"amounts", "scope", "exceptions", "obligation", "effective_at"},
        )
        self.assertEqual(rows[1]["extracted"]["exceptions"], ["regional rural banks"])
        self.assertEqual(rows[1]["extracted"]["obligation"], "shall not")
        start, end = rows[1]["extracted"]["amounts"][0]["span"]
        self.assertEqual(self.pack["documents"][-1]["text"][start:end], "₹405 crore")
        self.assertTrue(all(d["review"] for d in rows))

    def test_review_denials(self):
        for invalid in ("unknown", None, "2099-01-01", later(utc(), -10)):
            self.pack["approval"]["expires"] = invalid
            with self.assertRaises(HTTPException):
                analyze(self.pack)
        self.pack["approval"]["expires"] = later(utc(), 3600)
        self.pack["documents"][1]["source"] = "another source"
        with self.assertRaises(HTTPException):
            analyze(self.pack)

    def test_scales_and_scope(self):
        data = facts("Estimated ₹4 crore, signed award ₹3 crore and ₹5 billion.")
        self.assertEqual(
            [x["amount"]["basis"] for x in data["amounts"]],
            ["estimated_capital_cost", "signed_award"],
        )
        self.assertIn("ambiguous scale", data["review"])
        self.assertIsNone(facts("May 2, 2030")["obligation"])
        self.assertIsNone(facts("They shall apply and may not withdraw")["obligation"])
        self.assertIn(
            "multiple scopes", facts("All banks and regional rural banks")["review"]
        )
        self.assertEqual(
            facts("अनुमानित ₹११ लाख")["amounts"][0]["amount"]["value"], "1100000"
        )
