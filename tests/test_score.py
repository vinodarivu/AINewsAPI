import unittest
from commercial.score import score


class Holdout(unittest.TestCase):
    def setUp(self):
        self.pack = dict(
            cutoff="2029-06-01",
            development_families=["used"],
            cases=[
                dict(
                    id=str(i),
                    family="held-" + str(i),
                    desk="infrastructure",
                    day="2030-02-10",
                    language="en" if i != 1 else "hi",
                    decision=i < 2,
                    hard_negative=i == 2,
                    false_merge=i == 1,
                    prediction=p,
                    alerts=n,
                    expected={"amount": "10000000000", "entity": None} if i < 2 else {},
                    predicted={"amount": "9500000000", "entity": "unsupported"}
                    if i == 0
                    else {},
                )
                for i, (p, n) in enumerate(
                    [("alert", 2), ("abstain", 0), ("alert", 1), ("reject", 0)]
                )
            ],
        )

    def test_denominators_and_unknowns(self):
        report = score(self.pack)
        self.assertEqual(report["independent_accuracy"], "unverified")
        d = report["desks"]["infrastructure"]
        self.assertEqual((d["precision"]["rate"], d["recall"]["rate"]), (0.5, 0.5))
        self.assertAlmostEqual(d["precision"]["wilson95"][0], 0.0945312, places=6)
        self.assertEqual(
            (d["fields"]["amount"]["wrong"], d["fields"]["amount"]["missing"]), (1, 1)
        )
        self.assertEqual(d["fields"]["entity"]["wrong"], 1)
        self.assertIsNone(d["fields"]["stage"]["error"]["rate"])
        self.assertEqual(d["excess_alerts"], 2)
        self.assertEqual(d["languages"]["hi"]["abstentions"], 1)
        self.assertEqual(d["false_merges"], 1)
        self.assertIsNone(report["desks"]["regulation"]["precision"]["wilson95"])
        self.assertFalse(d["enough_rows_for_review"])

    def test_leakage_and_inexact_money_rejected(self):
        first = self.pack["cases"][0]
        for k, v in [
            ("family", "used"),
            ("day", "2029-06-01"),
            ("id", "1"),
            ("predicted", {"amount": 0.1}),
        ]:
            with self.subTest(k=k):
                with self.assertRaises(ValueError):
                    score(
                        {
                            **self.pack,
                            "cases": [{**first, k: v}] + self.pack["cases"][1:],
                        }
                    )
