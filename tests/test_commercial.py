import unittest
import tempfile
from pathlib import Path
from fastapi.testclient import TestClient
from fastapi import HTTPException
from commercial.api import make
from commercial.store import Store, later, utc
from commercial.accounts import usage, callback, sign
from commercial.intelligence import grant, money
from commercial.worker import drain, revoke
from commercial.transport import receive
from commercial.extract import facts
from commercial.private import analyze
from commercial.rights import matrix


class Portal(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.at = utc()
        self.db = Store(Path(self.tmp.name) / "test.db", lambda: self.at)
        self.addCleanup(self.db.engine.dispose)
        self.c = TestClient(make(self.db, False), base_url="http://testserver/v2/")
        self.c.__enter__()
        self.addCleanup(self.c.__exit__, None, None, None)
        self.c.post("sandbox", json={}).raise_for_status()
        self.org = self.c.cookies["pulse"].split(".")[0][4:]

    def access_beyond_session(self):
        from commercial.accounts import issue

        with self.db.tx(self.org) as t:
            key = issue(
                t, ["billing", "usage", "event.read"], role="owner", session=False
            )
        self.c.headers.update({"Authorization": "Bearer " + key["token"]})

    def billing(self, op, plan="Team"):
        return (
            self.c.post("billing/simulate", json=dict(op=op, plan=plan))
            .raise_for_status()
            .json()
        )

    def test_billing(self):
        self.assertEqual(
            self.c.post("billing/callback", json={"signed": "invalid"}).status_code, 400
        )
        self.assertEqual(self.billing("change")["invoice"]["simulated_paise"], 499900)
        with self.db.tx(self.org) as t:
            late = sign(t, dict(id="late", sequence=1, op="cancel"))
            self.assertEqual(callback(t, late), "superseded")
            self.assertEqual(callback(t, late), "duplicate")
        self.access_beyond_session()
        self.billing("failure")
        self.c.get("events").raise_for_status()
        self.at = later(self.at, 86400 * 4)
        self.assertEqual(self.c.get("events").status_code, 403)
        for op in ["cancel", "dispute", "refund"]:
            self.billing(op)
            self.assertEqual(self.c.get("events/E1").status_code, 403)
        self.assertEqual(self.c.get("invoice").json()["simulated_paise"], 0)
        self.at = later(self.at, 86400 * 32)
        self.billing("renew")
        self.assertEqual(self.c.get("usage").json()["rest"], 0)
        self.assertTrue(self.c.get("invoice").json()["matched"])

    def test_application_downgrade(self):
        self.assertEqual(
            self.c.post("applications", json={"name": "second"}).status_code, 403
        )
        self.billing("change")
        app = (
            self.c.post("applications", json={"name": "second"})
            .raise_for_status()
            .json()
        )
        key = self.c.post("keys", json={"app": app["id"]}).raise_for_status().json()
        auth = {"Authorization": "Bearer " + key["token"]}
        self.c.get("usage", headers=auth).raise_for_status()
        self.assertEqual(
            self.c.post(
                "billing/simulate", json={"op": "change", "plan": "Developer"}
            ).status_code,
            409,
        )
        self.assertEqual(self.c.get("usage").json()["plan"], "Team")
        self.c.delete("applications/" + app["id"]).raise_for_status()
        self.assertEqual(self.c.get("usage", headers=auth).status_code, 401)
        self.assertEqual(
            self.billing("change", "Developer")["invoice"]["simulated_paise"], 99900
        )

    def test_desk_fields_and_tender(self):
        self.c.post("sandbox/desks").raise_for_status()
        self.c.post("sandbox/tender").raise_for_status()
        drain(self.db, self.org)
        rate = self.c.get("events?sector=Banking&instrument=repo").json()["items"][0]
        self.assertEqual(
            [rate["rate"][k] for k in ("previous", "current", "change_bps")],
            ["6.50", "6.25", -25],
        )
        self.assertEqual(rate["effective_at"], "2030-04-02")
        rules = self.c.get("events/N1/changes").json()["items"]
        self.assertEqual(
            [(v["stage"], v["obligation"]) for v in rules],
            [("draft", "may"), ("binding", "shall")],
        )
        self.assertEqual(rules[-1]["scope"], "scheduled commercial banks")
        self.assertEqual(rules[-1]["exceptions"], ["regional rural banks"])
        project = self.c.get("projects/E1-P/timeline").json()["items"]
        self.assertEqual(
            [v["stage"] for v in project], ["proposed", "approved", "tender"]
        )
        self.assertEqual(project[-1]["amount"]["basis"], "tender_value")
        self.assertTrue(all(v["awardee"] is None for v in project))
        self.assertEqual(self.c.get("usage").json()["push"], 1)

    def test_alerts_feedback_and_reconciliation(self):
        from commercial.accounts import settle
        from commercial.audit import report

        for i, (delta, alerts) in enumerate(
            [(500, [50]), (300, [50, 80]), (200, [50, 80, 100])]
        ):
            with self.db.tx(self.org) as t:
                self.assertTrue(settle(t, "rest", "batch" + str(i), "fixture", delta))
            self.assertEqual(self.c.get("usage").json()["alerts"]["rest"], alerts)
        self.assertEqual(self.c.get("events").status_code, 429)
        ledger = self.c.get("usage/ledger").json()
        self.assertEqual(sum(d["units"] for d in ledger if d["meter"] == "rest"), 1000)
        self.assertEqual(
            self.c.post(
                "feedback", json={"category": "dispute", "receipt": "unknown"}
            ).status_code,
            404,
        )
        self.c.post(
            "feedback", json={"category": "dispute", "receipt": ledger[0]["receipt"]}
        ).raise_for_status()
        with self.db.tx(self.org, read=True) as t:
            result = report(t)
        self.assertEqual(result["audit_counts"]["dispute"], 1)
        self.assertTrue(result["billing_matches"])
        self.assertEqual(result["rest_push"], {"rest": 1000, "push": 1})

    def test_technical_limit_reset(self):
        from unittest.mock import patch

        with patch("commercial.accounts.time.time", return_value=6000):
            with self.db.tx(self.org) as t:
                t.put("limit", "default/v2/events", dict(n=600, window=100))
            response = self.c.get("events")
            self.assertEqual(response.status_code, 429)
            self.assertEqual(response.json()["error"], "rate_limited")
            self.assertEqual(response.headers["Retry-After"], "60")
            self.assertEqual(self.c.get("usage").json()["rest"], 0)
        with patch("commercial.accounts.time.time", return_value=6061):
            self.assertEqual(self.c.get("events").headers["X-Rest-Units"], "1")

    def test_key_scopes(self):
        self.assertEqual(self.c.get("/v1/news").status_code, 404)
        self.assertEqual(
            self.c.get(
                "events", headers={"Origin": "https://unrelated.invalid"}
            ).status_code,
            403,
        )
        k = self.c.post(
            "keys", json={"role": "reader", "scopes": ["event.read"]}
        ).json()
        h = {"Authorization": "Bearer " + k["token"]}
        for p in ["usage", "keys", "subscriptions"]:
            self.assertEqual(self.c.get(p, headers=h).status_code, 403)
        self.assertNotIn(k["token"], self.c.get("keys").text)
        self.c.post("keys/" + k["id"] + "/rotate").raise_for_status()
        self.assertEqual(self.c.get("events", headers=h).status_code, 401)

    def test_paging_expiry(self):
        self.c.post("sandbox/desks").raise_for_status()
        drain(self.db, self.org)
        page = self.c.get("events?limit=1").json()
        self.at = later(self.at, 1)
        self.c.post("sandbox/award").raise_for_status()
        drain(self.db, self.org)
        params = dict(limit=1, cursor=page["cursor"])
        self.assertEqual(
            self.c.get("events", params={**params, "subject": "rail"}).status_code, 400
        )
        self.assertNotIn("E2", str(self.c.get("events", params=params).json()["items"]))
        self.access_beyond_session()
        self.at = later(self.at, 86401)
        self.assertEqual(self.c.get("events", params=params).status_code, 410)

    def test_revocation(self):
        self.billing("change")
        self.c.post("webhooks", json={"fail": True}).raise_for_status()
        self.c.post(
            "subscriptions",
            json=dict(name="Team", filter={}, delivery=["sse", "webhook"]),
        ).raise_for_status()
        self.c.post("sandbox/award").raise_for_status()
        drain(self.db, self.org)
        with self.db.tx(self.org) as t:
            self.assertEqual(len(t.all("hook_job")), 1)
            revoke(t, "board")
        self.at = later(self.at, 10)
        drain(self.db, self.org)
        with self.db.tx(self.org) as t:
            self.assertFalse(t.all("hook_job"))
            self.assertFalse(t.all("received"))
        self.assertFalse(self.c.get("events").json()["items"])
        self.assertTrue(
            all(m["kind"] == "removal" for m in self.c.get("deliveries").json())
        )

    def test_receiver(self):
        self.assertEqual(self.c.post("webhooks", json={}).status_code, 403)
        self.billing("change")
        h = self.c.post("webhooks", json={}).json()
        path = "webhooks/" + h["id"]
        self.assertEqual(self.c.post(path + "/test").json()["outcome"], "accepted")
        self.assertNotEqual(h["key"], self.c.post(path + "/rotate").json()["key"])
        with self.assertRaises(HTTPException):
            receive(h["key"], b"bad")
        self.c.delete(path).raise_for_status()

    def test_backup(self):
        dest = Path(self.tmp.name) / "snapshot.db"
        self.db.backup(dest)
        with self.assertRaises(RuntimeError):
            with self.db.tx(self.org) as t:
                t.put("config", "account", {})
                raise RuntimeError("interrupt")
        restored = Store(dest)
        with restored.tx(self.org) as t:
            self.assertEqual(usage(t)["push"], 1)
            self.assertEqual(len(t.all("delivery")), 1)
        restored.engine.dispose()
        self.assertEqual(self.c.get("usage").json()["push"], 1)

    def test_evidence(self):
        self.assertEqual(len(matrix()), 22)
        self.assertTrue(all(not any(r["commercial_uses"].values()) for r in matrix()))
        self.assertEqual(
            money("1,00,000.10", "annual_budget", "lakh")["minor_units"], 1000001000000
        )
        self.assertEqual(
            facts("estimated ₹११,२२० करोड़")["amounts"][0]["amount"]["value"],
            "112200000000",
        )
        self.assertEqual(
            facts("cut from 6.50% to 6.25% by 25 bps")["rate"]["change_bps"], "-25"
        )
        self.assertTrue(facts("cut from 6.50% to 6.75%")["review"])
        self.assertEqual(
            facts("shall not apply effective 2030-02-03")["obligation"], "shall not"
        )
        with self.assertRaises(HTTPException):
            analyze(dict(approval={}))
        with self.db.tx(self.org) as t:
            with self.assertRaises(HTTPException):
                grant(t, "pib")
            grant(t, "board", expiry=later(t.at, 60))
        self.at = later(self.at, 61)
        self.assertEqual(self.c.get("events/E1").status_code, 404)

    def test_member_and_session(self):
        self.billing("change")
        m = (
            self.c.post("members", json=dict(alias="Desk two", role="reader"))
            .raise_for_status()
            .json()
        )
        auth = {"Authorization": "Bearer " + m["access"]}
        self.assertEqual(self.c.get("members", headers=auth).status_code, 403)
        self.c.get("events", headers=auth).raise_for_status()
        user = next(r for r in self.c.get("members").json() if r["role"] == "reader")
        self.c.delete("members/" + user["id"]).raise_for_status()
        self.assertEqual(self.c.get("events", headers=auth).status_code, 401)
        code = self.c.post("members/owner/access").json()["access"]
        self.c.post("logout").raise_for_status()
        self.assertEqual(self.c.get("me").status_code, 401)
        self.c.post(
            "session", headers={"Authorization": "Bearer " + code}
        ).raise_for_status()
        self.assertEqual(self.c.get("me").json()["role"], "owner")

    def test_http_race(self):
        import threading
        import concurrent.futures
        from commercial.accounts import settle

        with self.db.tx(self.org) as t:
            self.assertTrue(settle(t, "rest", "initial", "fixture", 999))
        barrier = threading.Barrier(100)

        def run(i):
            barrier.wait(timeout=30)
            return self.c.get("events", headers={"Idempotency-Key": str(i)}).status_code

        with concurrent.futures.ThreadPoolExecutor(100) as p:
            results = list(p.map(run, range(100)))
        self.assertEqual(results.count(200), 1)
        self.assertEqual(results.count(429), 99)
        self.assertEqual(self.c.get("usage").json()["rest"], 1000)
        self.assertTrue(self.c.get("invoice").json()["matched"])
        print(
            "HTTP final unit",
            results.count(200),
            "success",
            results.count(429),
            "quota responses",
        )

    def test_attempt_and_knowledge_clocks(self):
        receipt = self.c.get("deliveries").json()[0]
        at = self.at
        self.at = later(at, 1)
        self.c.post("deliveries/" + receipt["delivery_id"] + "/ack").raise_for_status()
        self.c.post("sandbox/correction").raise_for_status()
        drain(self.db, self.org)
        past = self.c.get("deliveries", params={"as_of": at}).json()
        self.assertEqual(len(past), 1)
        self.assertIsNone(past[0]["acknowledged"])
        for clock in ["delivery", "publisher", "available"]:
            old = self.c.get("events", params={"clock": clock, "as_of": at}).json()[
                "items"
            ][0]
            self.assertEqual(old["amount"]["source_value"], "1000")
        self.assertEqual(
            self.c.get("events/E1").json()["amount"]["source_value"], "950"
        )

    def test_webhook_backoff_and_pause(self):
        self.billing("change")
        self.c.post("webhooks", json={"fail": True}).raise_for_status()
        self.c.post(
            "subscriptions",
            json=dict(name="Both", filter={}, delivery=["sse", "webhook"]),
        ).raise_for_status()
        self.c.post("sandbox/award").raise_for_status()
        for i in range(5):
            drain(self.db, self.org)
            self.at = later(self.at, 2 ** (i + 1))
        self.assertEqual(self.c.get("coverage").json()["failed_hooks"], 1)
        self.assertEqual(self.c.get("usage").json()["push"], 2)

    def test_rule_preview(self):
        before = self.c.get("usage").json()
        self.c.post("sandbox/correction").raise_for_status()
        drain(self.db, self.org)
        from commercial.demo import RAIL

        simulated = self.c.post("subscriptions/preview", json=RAIL).json()
        self.assertEqual(
            [
                simulated[k]
                for k in ("simulated_push", "duplicates", "crossing_corrections")
            ],
            [1, 1, 1],
        )
        self.assertEqual(before, self.c.get("usage").json())
        subscription = self.c.post("subscriptions", json=RAIL).json()
        route = "subscriptions/" + subscription["id"]
        self.assertEqual(
            self.c.put(route, json={**RAIL, "paused": True}).json()["version"], 2
        )
        self.c.delete(route).raise_for_status()
        self.assertEqual(len(self.c.get("subscriptions").json()), 1)

    def test_credit_and_replay(self):
        from commercial.audit import incident

        self.access_beyond_session()
        start = self.at
        self.at = later(start, 86401)
        with self.db.tx(self.org) as t:
            self.assertEqual(incident(t, start, self.at), 1)
            self.assertEqual(incident(t, start, self.at), 0)
        self.assertEqual(self.c.get("usage").json()["push"], 0)
        self.assertTrue(self.c.get("invoice").json()["matched"])

    def test_nonbillable_retry(self):
        d = self.c.get("deliveries").json()[0]
        before = self.c.get("usage").json()
        recovered = (
            self.c.post("deliveries/" + d["delivery_id"] + "/retry")
            .raise_for_status()
            .json()
        )
        self.assertEqual(recovered["event"], d["event"])
        self.assertEqual(self.c.get("usage").json(), before)
        self.assertEqual(
            self.c.get("events/E1/explain").json()["evaluation"]["remaining"], 100
        )

    def test_claim_filter_and_private_input(self):
        from commercial.intelligence import record

        with self.db.tx(self.org) as t:
            record(t, "board:L1", "lot1", "approved", "1500", contractor="Unverified")
            record(
                t, "board:L2", "lot2", "awarded", "1200", contractor="Fictional Rail"
            )
        drain(self.db, self.org)
        page = self.c.get("events?relevance=direct").json()["items"]
        self.assertEqual([d["event_id"] for d in page], ["lot2"])
        self.assertIsNone(self.c.get("events/lot1").json()["awardee"])
        pack = {
            "approval": dict(
                source="fixture",
                reviewer="test",
                reference="private",
                expires=later(utc(), 3600),
                customer_authorized=True,
                software_reviewed=True,
                local_processing=True,
                local_storage=True,
            ),
            "documents": [
                dict(source="fixture", authority="Test", reference="rule1", text=clause)
                for clause in ["may apply", "may apply", "shall apply"]
            ],
        }
        self.assertEqual(len(analyze(pack)["Test/rule1"]), 2)
        with self.db.tx(self.org) as t:
            grant(t, "board", ["amount"])
        self.assertEqual(list(self.c.get("events/lot2").json()), ["amount"])

    def test_fake_endpoint_not_contacted(self):
        self.billing("change")
        h = self.c.post("webhooks", json={"fail": True}).json()
        self.c.post(
            "subscriptions",
            json=dict(name="Receipts", filter={}, delivery=["sse", "webhook"]),
        ).raise_for_status()
        self.c.post("sandbox/award").raise_for_status()
        for i in range(5):
            drain(self.db, self.org)
            self.at = later(self.at, 2 ** (i + 1))
        failures = self.c.get("webhooks/failures").json()
        self.assertEqual(len(failures), 1)
        path = "webhooks/" + h["id"]
        self.c.put(path, json={"fail": False}).raise_for_status()
        self.c.post(path + "/retry/" + failures[0]["delivery"]).raise_for_status()
        drain(self.db, self.org)
        self.assertEqual(self.c.get("webhooks/failures").json(), [])
        self.assertEqual(self.c.get("usage").json()["push"], 2)
