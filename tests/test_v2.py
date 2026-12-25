"""Offline contract runner. No live collector, paid calls or shared databases."""

import unittest
import tempfile
import json
from pathlib import Path
from datetime import datetime, timedelta
from fastapi.testclient import TestClient
from commercial.store import Store, utc
from commercial.api import make
from commercial.accounts import create, issue, rule, usage
from commercial.intelligence import record, grant
from commercial.demo import RAIL
from commercial.worker import drain, revoke
from commercial.gateway import stream_page
from commercial.gateway import decode, history

PACK = json.loads(
    (Path(__file__).parent / "fixtures/pulsewire-v2-contract.json").read_text(
        encoding="utf8"
    )
)
S = PACK["synthetic"]


def stamp(ms):
    return utc(datetime.fromisoformat(S["base_utc"]) + timedelta(milliseconds=ms))


class Contract(unittest.TestCase):
    def setUp(self):
        self.at = stamp(0)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = Store(Path(self.tmp.name) / "test.db", lambda: self.at)
        self.addCleanup(self.db.engine.dispose)
        self.client = TestClient(make(self.db, False))
        self.client.__enter__()
        self.addCleanup(self.client.__exit__, None, None, None)
        self.headers = {}
        for org in S["orgs"]:
            name = org["id"]
            with self.db.tx(name, create=True) as t:
                create(t, name, org["admitted_sources"], push_cap=org["max_push_units"])
                rule(t, RAIL)
                key = issue(t, org["scope"])
                self.headers[name] = {"Authorization": "Bearer " + key["token"]}

    def get(self, path, org="alpha", **headers):
        return self.client.get("/v2/" + path, headers={**self.headers[org], **headers})

    def test_slice(self):
        self.client.post("/v2/sandbox", json={}).raise_for_status()
        k = self.client.post("/v2/keys", json={}).json()
        h = {"authorization": "Bearer " + k["token"]}
        d = self.client.get(
            "/v2/events?subject=rail&stage=approved&min_inclusive=10000000000",
            headers=h,
        ).json()
        self.assertEqual(len(d["items"]), 1)
        self.assertIsNone(d["items"][0]["awardee"])
        self.assertEqual(self.get("events", "beta").json()["items"], [])
        org = k["token"].split(".")[0][4:]
        with self.db.tx(org) as t:
            pos, sse = stream_page(t, 0, {})
            self.assertIn("E1", sse)
            self.assertEqual(usage(t)["push"], 1)
        self.client.post("/v2/sandbox/correction").raise_for_status()
        drain(self.db, org)
        with self.db.tx(org) as t:
            self.assertIn("950", stream_page(t, pos, {})[1])
            self.assertEqual(usage(t)["push"], 1)
            self.assertEqual(len(t.all("ledger")), 2)

    def test_recorded(self):
        from commercial.research import run

        self.assertEqual(run(PACK)[0]["publisher"], ["rail"])

    def test_pack(self):
        exp = S["expect"]
        self.assertEqual(PACK["network"], "forbidden")
        self.assertFalse(PACK["live_export"])
        from commercial.worker import attempt

        ids = []
        for step in S["steps"]:
            self.at = stamp(step["at_ms"])
            for org in self.headers:
                with self.db.tx(org) as t:
                    before = t.mark("delivery")
                    match step["op"]:
                        case "input":
                            record(t, **step)
                        case "retry":
                            if org == "alpha":
                                did = t.get("seen", "E1")
                                for channel in step["channels"]:
                                    attempt(t, did, channel, "retry")
                        case "revoke_source_rights":
                            revoke(t, step["source"])
                        case _:
                            self.fail(step)
                drain(self.db, org)
                with self.db.tx(org) as t:
                    msgs = t.all("delivery", after=before)
                    new = [m["key"] for m in msgs if "key" in m]
                    if org == "alpha":
                        self.assertEqual(new, step["expected_alpha_push"])
                        ids.extend(new)
                        self.assertEqual(
                            usage(t)["push"], step["alpha_cumulative_units"]
                        )
                        if "expected_notice" in step:
                            self.assertEqual(msgs[0]["kind"], step["expected_notice"])
                        if step["at_ms"] == 5000:
                            self.assertEqual(
                                [
                                    m["key"]
                                    for m in t.all("delivery")
                                    if m["at"] <= stamp(2000)
                                ],
                                exp["alpha_deliveries_at_2000ms"],
                            )
                            for ms in (2000, 2500):
                                d = list(history(t, "E1", stamp(ms)))[-1][1]
                                self.assertEqual(
                                    d["amount"]["source_value"],
                                    exp[f"alpha_amount_at_{ms}ms_crore"],
                                )
                    else:
                        self.assertEqual(msgs, [])
                        self.assertEqual(usage(t)["push"], exp["beta_billable_units"])
                if org == "beta":
                    for p in ("events", "deliveries", "corrections"):
                        res = self.get(p, "beta")
                        res.raise_for_status()
                        self.assertEqual(
                            res.json()["items"] if p == "events" else res.json(), []
                        )
            self.assertFalse(exp["real_money_moved"])
        self.at = stamp(5300)
        self.assertEqual(len(set(ids)), exp["alpha_unique_content_notifications"])
        for p in ["events", "events?as_of=" + stamp(2000)]:
            self.assertEqual(
                self.get(p).json()["items"], exp["alpha_content_query_at_5300ms"]
            )
        self.assertEqual(self.get("events/E1/changes").status_code, 404)
        controls = self.get("deliveries").json()
        self.assertCountEqual(
            [m["kind"] for m in controls], ["removal", "removal", "quota_exhausted"]
        )
        self.assertTrue(all("event" not in m for m in controls))
        with self.db.tx("alpha") as t:
            self.assertEqual(usage(t)["push"], exp["alpha_simulated_push_units"])
            self.assertEqual(sum(r["actual_paise"] for r in t.all("ledger")), 0)
        print("virtual timeline", ids)

    def test_rest_contract(self):
        spec = PACK["rest_billing_cases"]
        with self.db.tx("alpha") as t:
            a = t.get("config", "account")
            a.update(rest_cap=spec["included_units"], rest=spec["prior_units"])
            t.put("config", "account", a)
            for i in range(100):
                record(t, "board:" + str(i), "T" + str(i), "approved", "450")
        drain(self.db, "alpha", 100)
        with self.db.tx("alpha") as t:
            from commercial.store import canonical, hashof

            etag = (
                '"'
                + hashof(canonical([d for _, d in reversed(list(history(t)))]))
                + '"'
            )
        for i, step in enumerate(spec["steps"]):
            headers = {"Idempotency-Key": step["key"]} if step.get("key") else {}
            if i == 1:
                headers["If-None-Match"] = etag
            if i == 6:
                self.at = stamp(200)
                with self.db.tx("alpha") as t:
                    record(t, "board:1", "T1", "correction", "405", action="approved")
                drain(self.db, "alpha")
            path = (
                "corrections"
                if i == 6
                else "events?limit=100"
                + ("&subject=road" if i == 0 else "&subject=rail" if i == 4 else "")
            )
            res = self.get(path, **headers)
            self.assertEqual(res.status_code, step["status"], step["request"])
            self.assertEqual(int(res.headers.get("X-Rest-Units", 0)), step["units"])
            self.assertEqual(
                len(res.json() if i == 6 else res.json().get("items", []))
                if res.content
                else 0,
                step["returned"],
            )
        with self.db.tx("alpha") as t:
            self.assertEqual(usage(t)["rest"], spec["expected_end_units"])
            self.assertEqual(usage(t)["actual_paise"], 0)

    def test_concurrent_final_unit(self):
        import threading
        import concurrent.futures
        from commercial.accounts import settle

        barrier = threading.Barrier(100)
        with self.db.tx("alpha") as t:
            a = t.get("config", "account")
            a.update(rest=9999, rest_cap=10000)
            t.put("config", "account", a)

        def one(i):
            barrier.wait(timeout=20)
            with self.db.tx("alpha") as t:
                return settle(t, "rest", str(i), "list_page")

        with concurrent.futures.ThreadPoolExecutor(100) as pool:
            results = list(pool.map(one, range(100)))
        self.assertEqual(sum(results), 1)
        print("last unit allocations", sum(results), "/", len(results))

    def test_faults(self):
        for case in PACK["fault_cases"]:
            with self.subTest(case=case["id"]):
                getattr(self, "fault_" + case["id"].replace("-", "_"))()
                print("fault exercised", case["id"])

    def fault_slow_second_page(self):
        import asyncio
        import os
        from unittest.mock import patch

        os.environ.update(WIRE_DATA=self.tmp.name, WIRE_DEMO="1", WIRE_OFFLINE="1")
        os.environ.pop("WIRE_DB", None)
        from wire.feeds import fetch, SOURCES
        from wire.pib import detail
        from wire.config import utc as now

        async def run():
            gate = asyncio.Event()
            waiting = asyncio.Event()

            async def page(client, s, cache):
                if not s.get("release"):
                    return {"http": 200}, {"12345": "One", "23456": "Two"}
                rid = s["url"][-5:]
                if rid == "23456":
                    waiting.set()
                    await gate.wait()
                body = f'<h1 id="Titleh2">Demo {rid}</h1><span id="ReleaseId">{rid}</span><div id="PrDateTime">Posted On: 24 DEC 2026 3:17PM by PIB Delhi</div>'
                return {"http": 200}, detail(body.encode(), s, s["url"], now())

            async def accept(doc):
                rid = doc["native"][4:]
                if rid == "23456":
                    return False
                with self.db.tx("alpha") as t:
                    record(t, "board:" + rid, "slow" + rid, "approved", "1000")
                drain(self.db, "alpha")
                return rid != "23456"

            with patch("wire.feeds.fetch_page", side_effect=page):
                task = asyncio.create_task(fetch(None, SOURCES["pib-ccea"], {}, accept))
                await asyncio.wait_for(waiting.wait(), 3)
                self.assertFalse(task.done())
                data = self.get("events").json()["items"]
                self.assertEqual([x["event_id"] for x in data], ["slow12345"])
                gate.set()
                meta, _ = await task
                self.assertEqual(list(meta["verified_links"]), ["12345"])

        asyncio.run(run())

    def fault_unchanged_title(self):
        with self.db.tx("alpha") as t:
            record(t, "board:x", "X", "approved", "450", title="unchanged")
        drain(self.db, "alpha")
        self.get("events/X").raise_for_status()
        with self.db.tx("alpha") as t:
            record(
                t,
                "board:x",
                "X",
                "correction",
                "405",
                title="unchanged",
                action="approved",
            )
        drain(self.db, "alpha")
        diff = self.get("events/X/changes").json()["changes"]
        change = [x for x in diff if x["field"] == "amount"][-1]
        self.assertEqual(
            [change[k]["source_value"] for k in ("old", "new")], ["450", "405"]
        )
        self.assertEqual(self.get("corrections").json()[-1]["billable"], False)

    def fault_source_midnight(self):
        from wire.feeds import poll
        from wire.db import migrate, engine

        self.addCleanup(engine.dispose)
        import asyncio
        from unittest.mock import patch

        migrate()
        with patch("wire.feeds.fetch", return_value=({"http": 200, "count": 0}, [])):
            self.assertIn("gap", asyncio.run(poll(None, "pib")))
        with self.db.tx("alpha") as t:
            for _ in range(2):
                record(
                    t,
                    "board:archive",
                    "midnight",
                    "approved",
                    "2000",
                    backfill=True,
                    published=stamp(-86400000),
                )
        drain(self.db, "alpha")
        with self.db.tx("alpha") as t:
            self.assertEqual(len(t.all("revision", "midnight")), 1)
            self.assertFalse(t.all("delivery", "midnight"))

    def fault_translated_echo(self):
        with self.db.tx("alpha") as t:
            for lang, money in [("en", "200"), ("hi", "२००"), ("hi", "300")]:
                record(t, "board:multi", "multi", "approved", money, language=lang)
            self.assertEqual(len(t.all("audit", "held")), 1)
        drain(self.db, "alpha")
        self.assertEqual(len(self.get("events/multi").json()["evidence"]), 2)

    def fault_three_clocks(self):
        with self.db.tx("alpha") as t:
            record(t, "board:day", "day", "approved", "50", published="2020-12-30")
            self.assertFalse(
                record(
                    t, "board:future", "future", "approved", "50", published=stamp(2000)
                )
            )
            self.assertEqual(t.get("revision", "day.v1")["uncertainty_seconds"], 86400)
            self.assertFalse(t.get("head", "future"))

    def fault_restart_and_retry(self):
        with self.db.tx("alpha") as t:
            rule(t, RAIL)
            record(t, "board:restart", "restart", "approved", "1500")
        self.db.engine.dispose()
        for _ in range(2):
            drain(self.db, "alpha")
        with self.db.tx("alpha") as t:
            self.assertEqual(len(t.all("delivery", "restart")), 1)
            self.assertEqual(usage(t)["push"], 2)

    def fault_review_reversal(self):
        self.at = stamp(6000)
        with self.db.tx("alpha") as t:
            record(t, "board:fix", "fix", "approved", "100")
        drain(self.db, "alpha")
        self.get("events/fix").raise_for_status()
        for ms, link in [(6100, "restart"), (6200, None)]:
            self.at = stamp(ms)
            with self.db.tx("alpha") as t:
                record(t, "board:fix", "fix", "repair", merged_into=link)
                t.audit("repair", merged_into=link)
            drain(self.db, "alpha")
        self.assertEqual(
            self.get("events/fix?as_of=" + stamp(6150)).json()["merged_into"], "restart"
        )
        self.assertIsNone(self.get("events/fix").json()["merged_into"])
        with self.db.tx("alpha") as t:
            self.assertEqual(
                [d["billable"] for d in t.all("delivery", "fix")], [False, False]
            )

    def fault_mixed_rights(self):
        with self.db.tx("alpha") as t:
            grant(t, "board", ["amount"])
            t.put("private", "secret", {"headline": "FORBIDDEN"})
        self.assertEqual(list(self.get("events/X").json()), ["amount"])
        for route in [
            "events",
            "events/X/changes",
            "events/X/explain",
            "corrections",
            "deliveries",
            "usage/ledger",
            "projects/X-P/timeline",
            "coverage",
        ]:
            text = self.get(route).text
            self.assertNotIn("FORBIDDEN", text)
            self.assertNotIn("board:", text)
            self.assertNotIn("primary_record", text)
        self.assertEqual(self.get("events?subject=rail").json()["items"], [])
        self.assertEqual(self.get("events/X", "beta").status_code, 404)

    def fault_slow_consumer(self):
        with self.db.tx("alpha") as t:
            grant(t, "board")
            for i in range(2):
                record(
                    t,
                    "board:fix" + str(i),
                    "fix",
                    "correction",
                    str(110 + i),
                    action="approved",
                )
        drain(self.db, "alpha")
        with self.db.tx("alpha") as t:
            pos, msg = stream_page(t, 0, {})
            self.assertTrue(msg)
            fast = pos
            while True:
                end, out = stream_page(t, fast, {})
                if not out:
                    break
                fast = end
            self.assertGreater(fast, pos)
            resume = decode(t, "stream", {}, msg.splitlines()[0][4:])
            self.assertTrue(stream_page(t, resume, {})[1])

    def fault_no_post_is_not_no_event(self):
        from commercial.demo import advance

        with self.db.tx("alpha") as t:
            grant(t, "bank")
            advance(t, "outage")
        row = next(r for r in self.get("calendar").json() if r["source"] == "bank")
        self.assertEqual(row["state"], "coverage_impaired")
        self.assertIsNone(row["outcome"])
