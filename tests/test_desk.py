import os
import tempfile
import unittest
import asyncio
from datetime import timedelta
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
os.environ.update(WIRE_DEMO="1", WIRE_DATA=tmp.name, WIRE_OFFLINE="1")
os.environ.pop("WIRE_DB", None)
from wire.config import SOURCES, KEY, now, utc
from wire.feeds import parse_feed, stamp, safe, retry_seconds
from wire.db import migrate, engine, put
from wire.api import app, stream
from wire.engine import ingest, infer, fingerprint
from wire.analysis import extract
from wire.ops import check_release
from fastapi.testclient import TestClient
from starlette.requests import Request


def item(title, id, ts=None):
    return dict(
        headline=title,
        source="rbi",
        native=id,
        url="https://rbi.org.in/" + id,
        fetched_at=utc(),
        source_published_at=ts or utc(),
        time_precision="exact",
        raw_time=None,
        source_updated_at=None,
    )


def setup():
    migrate()
    SOURCES["rbi"].update(owner="Meridian Central Bank", publisher="MCB")


class Desk(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        setup()
        cls.client = TestClient(app)
        cls.headers = {"Authorization": "Bearer " + KEY}

    def test_scenario(self):
        put("alerts", "test", {"id": "test", "name": "DEMO", "q": "policy"})
        d = item("Policy rate reduced from 6.50% to 6.25%, effective tomorrow.", "a")
        with ThreadPoolExecutor(16) as pool:
            results = [x for x in pool.map(ingest, [d] * 100) if x]
        self.assertEqual(len(results), 1)
        a = results[0]
        eid = a["event_id"]
        self.assertEqual(a["priority"], "flash")
        self.assertEqual(a["facts"]["change_bps"], -25)
        self.assertIsNotNone(a["facts"]["effective_at"])
        engine.dispose()
        migrate()
        self.assertFalse(ingest(d))
        for i in range(9):
            self.assertFalse(
                ingest(item(d["headline"], str(i), d["source_published_at"]))
            )
        rumor = ingest(item("Policy rate cut by 50 bps", "rumor"), verified=False)
        self.assertEqual(rumor["editorial"], "in review")
        self.assertEqual(
            self.client.get("/v1/news/" + rumor["event_id"]).status_code, 401
        )
        newer = ingest(
            item(
                "Correction: Policy rate reduced from 6.50% to 6.00%, effective tomorrow.",
                "a",
            )
        )
        self.assertEqual(newer["event_id"], eid)
        self.assertEqual(newer["facts"]["change_bps"], -50)
        data = self.client.get("/v1/news/" + eid).json()
        self.assertEqual(
            (data["revision"], data["editorial"], len(data["origins"])),
            (2, "corrected", 11),
        )
        self.assertEqual(
            len(
                [
                    r
                    for r in self.client.get(
                        "/v1/alerts/history", headers=self.headers
                    ).json()
                    if r["event_id"] == eid
                ]
            ),
            2,
        )
        self.assertNotEqual(
            ingest(
                item(
                    "Policy rate held at 6.00%",
                    "future",
                    utc(now() + timedelta(days=30)),
                )
            )["event_id"],
            eid,
        )

    def test_review(self):
        a, b = [ingest(item("Treasury issued " + x, x)) for x in ("one", "two")]
        route = "/v1/review/" + a["event_id"]
        for n, op in enumerate(
            ["hold", "approve", "merge", "split", "correct", "retract"]
        ):
            r = self.client.post(
                route,
                headers=self.headers,
                json={
                    "revision": n + 1,
                    "reason": "DEMO test",
                    "headline": "Updated filing",
                    "action": op,
                    "target": b["event_id"],
                },
            )
            self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["editorial"], "retracted")
        self.assertEqual(self.client.get("/metrics").status_code, 401)
        self.assertEqual(
            self.client.get("/metrics", headers=self.headers).status_code, 200
        )

    def test_gate(self):
        for i, phrase in enumerate(
            ["may cut", "denies plans to cut", "proposes changes to"]
        ):
            self.assertNotEqual(
                ingest(item("Bank " + phrase + " policy rate", "proposal" + str(i)))[
                    "priority"
                ],
                "flash",
            )
        old = item("Bank cuts policy rate", "old", utc(now() - timedelta(days=1)))
        self.assertNotEqual(ingest(old)["priority"], "flash")
        self.assertNotEqual(
            ingest(item("Bank raises policy rate", "back"), True)["priority"], "flash"
        )
        self.assertEqual(
            ingest(item("Bank cuts rate from 1% to 20%", "weird"))["editorial"],
            "in review",
        )
        self.assertEqual(
            infer("Reserve rate reduced from 6% to 5% by 10 bps", SOURCES["rbi"], None)[
                "suspect"
            ],
            True,
        )
        base = item("Filing Q1 FY26", "filing")
        base["source_updated_at"] = utc()
        ingest(base)
        self.assertIsNone(
            ingest(
                {
                    **base,
                    "headline": "Old filing",
                    "source_updated_at": utc(now() - timedelta(hours=2)),
                }
            )
        )
        self.assertEqual(ingest({**base, "headline": "Amended filing"})["revision"], 2)

    def test_parse(self):
        for text in [b"<html/>", b"<rss>", b"%PDF-not-a-feed", b"<!DOCTYPE rss><rss/>"]:
            with self.assertRaises(Exception):
                parse_feed(text, SOURCES["rbi"], utc())
        for link in [
            "https://rbi.org.in.bad.test",
            "file:///secret",
            "https://127.0.0.1",
            "https://evil@rbi.org.in",
        ]:
            with self.assertRaises(ValueError):
                safe(link, SOURCES["rbi"])
        self.assertEqual(
            stamp("24 Dec, 2026 +0530", "Asia/Kolkata"), ("2026-12-24", "day")
        )
        self.assertEqual(stamp("", "Asia/Kolkata"), (None, "unknown"))
        self.assertEqual(stamp("2026-11-01 01:30", "America/New_York")[1], "ambiguous")
        self.assertEqual(retry_seconds("300"), 300)
        with (
            patch.dict(os.environ, WIRE_MODEL="demo"),
            patch("httpx.Client.post", side_effect=TimeoutError),
        ):
            self.assertIsNone(extract("No news"))
        self.assertEqual(
            check_release(
                dict(source="bls", local="2020-03-02T08:30:00", match="unknown")
            )["state"],
            "delayed",
        )

    def test_stream(self):
        mark = self.client.get("/v1/news").json()["watermark"]
        d = ingest(item("Test stream disconnect", "stream"))

        async def read(n):
            req = Request(
                {
                    "type": "http",
                    "query_string": b"",
                    "headers": [(b"last-event-id", str(n).encode())],
                }
            )
            res = await stream(req)
            it = res.body_iterator
            await anext(it)
            return await anext(it)

        self.assertIn(d["event_id"], asyncio.run(read(mark)))
        self.assertIn("resync", asyncio.run(read(-1)))

    def test_poll(self):
        from wire.feeds import poll

        for response, expected in [
            (304, "empty"),
            (429, "blocked"),
            (403, "blocked"),
            (200, "empty"),
        ]:
            with patch(
                "wire.feeds.fetch", return_value=({"http": response, "wait": 3600}, [])
            ):
                result = asyncio.run(poll(None, "bls"))
                self.assertEqual(result["status"], expected)
        with patch("wire.feeds.fetch", side_effect=TimeoutError):
            self.assertEqual(asyncio.run(poll(None, "bls"))["status"], "failed")

    def test_two_decisions_and_conflict(self):
        from wire.engine import decisions

        parts = decisions(
            item(
                "Bank cuts policy rate from 5% to 4%; Board approves new lending rules",
                "two-decisions",
            )
        )
        self.assertEqual(len(parts), 2)
        a, b = map(ingest, parts)
        self.assertNotEqual(a["event_id"], b["event_id"])
        conflict = ingest(
            {**parts[0], "headline": "Bank cuts policy rate from 5% to 3%"}
        )
        self.assertEqual(conflict["conflict_with"], a["event_id"])
        self.assertEqual(conflict["editorial"], "in review")
        self.assertEqual(
            self.client.get("/v1/news/" + a["event_id"]).json()["facts"]["current"], "4"
        )

    def test_filters_and_rules(self):
        self.assertEqual(self.client.get("/v1/watchlists").status_code, 401)
        self.assertEqual(
            self.client.get(
                "/health/live", headers={"Origin": "https://external.invalid"}
            ).status_code,
            403,
        )
        for kind in ("alerts", "watchlists"):
            route = "/v1/" + kind
            obj = self.client.post(
                route, headers=self.headers, json={"name": "Energy", "sector": "Energy"}
            ).json()
            path = route + "/" + obj["id"]
            updated = self.client.put(
                path, headers=self.headers, json={**obj, "name": "New name"}
            ).json()
            self.assertEqual(updated["name"], "New name")
            self.client.delete(path, headers=self.headers)
            self.assertFalse(
                any(
                    r["id"] == obj["id"]
                    for r in self.client.get(route, headers=self.headers).json()
                )
            )
        for i in range(4):
            ingest(item("Gold record test " + str(i), "gold" + str(i)))
        page = self.client.get("/v1/news?q=gold&limit=2").json()
        after = self.client.get(
            "/v1/news", params={"q": "gold", "limit": 2, "cursor": page["cursor"]}
        ).json()
        self.assertEqual(
            len({r["event_id"] for r in page["items"] + after["items"]}), 4
        )
        self.assertTrue(all(x["is_demo"] for x in page["items"]))

    def test_publisher_parsers(self):
        rss = b"<rss><channel><item><title>Auction of State Government Securities</title><link>https://www.rbi.org.in/doc?ref=a&amp;utm_source=web</link><pubDate>Thu, 24 Dec 2026 18:45:00</pubDate></item></channel></rss>"
        row = parse_feed(rss, SOURCES["rbi"], utc())[0][0]
        self.assertEqual(row["url"], "https://www.rbi.org.in/doc?ref=a")
        self.assertEqual(row["source_published_at"], "2026-12-24T13:15:00.000Z")
        self.assertEqual(
            infer(row["headline"], SOURCES["rbi"], None)["sectors"], ["Bonds"]
        )
        page = b'<h2 class="wp-block-post-title"><a href="/actions/test">Sample announcement</a></h2><time datetime="2026-03-20T08:00:00-04:00"></time>'
        self.assertEqual(
            parse_feed(page, SOURCES["wh-actions"], utc())[0][0]["source_published_at"],
            "2026-03-20T12:00:00.000Z",
        )

    def test_report(self):
        page = b'<p class="colorPrimary">December 24, 2026 5:55 PM</p><h3 class="entry-title"><a href="/business/story" title="Bank cuts policy rate from 6% to 5%">Report</a></h3>'
        row = parse_feed(page, SOURCES["air-business"], utc())[0][0]
        self.assertEqual(row["source_published_at"], "2026-12-24T12:25:00.000Z")
        data = ingest({**row, "source_published_at": utc()})
        self.assertEqual(data["evidence"], "publisher report")
        self.assertNotEqual(data["priority"], "flash")

    def test_pib_primary_and_later_report(self):
        from wire.pib import index, detail

        src = SOURCES["pib-ccea"]
        links = b"""<a href='/PressReleseDetail.aspx?PRID=3456789' title='Decision'>Decision</a><a href='https://example.org/PressReleasePage.aspx?PRID=8765432' title='Other'>Other</a>"""
        self.assertEqual(index(links, src), {"3456789": "Decision"})
        doc = b"""<h1 id="Titleh2">Cabinet approves two new railway lines in Odisha</h1>
        <span id="ltrSubtitle">Total estimated capital cost is Rs. 11,220 crore (approx.)</span>
        <div id="PrDateTime">Posted On: 24 DEC 2026 3:17PM by PIB Delhi</div>
        <span id="ReleaseId">(Release ID: 3456789)</span>"""
        url = "https://www.pib.gov.in/PressReleasePage.aspx?PRID=3456789"
        with self.assertRaises(ValueError):
            detail(doc, src, url + "0", utc())
        primary = detail(doc, src, url, utc())
        self.assertEqual(primary["source_published_at"], "2026-12-24T09:47:00.000Z")
        d = ingest(primary, True)
        self.assertNotEqual(d["priority"], "flash")
        self.assertEqual(d["facts"]["base_amount"], "112200000000")
        self.assertIn("Infrastructure", d["sectors"])
        self.assertIsNone(
            ingest({**primary, "source": "pib", "headline": "Shorter RSS title"})
        )
        self.assertEqual(
            len(self.client.get("/v1/news/" + d["event_id"]).json()["origins"]), 2
        )
        a = ingest(
            {
                **item(
                    "Cabinet approves two new rail lines in Odisha, highway expansion",
                    "report_24",
                    "2026-12-24T15:06:00.000Z",
                ),
                "source": "air-national",
            },
            True,
        )
        res = self.client.get("/v1/news/" + a["event_id"]).json()
        self.assertEqual(res["earlier_decisions"][0]["event_id"], d["event_id"])
        self.assertEqual(res["source_published_at"], "2026-12-24T15:06:00.000Z")

    def test_pib_archive_cache(self):
        from wire.feeds import fetch

        responses = [
            ({"http": 200}, {"3456789": "Heading"}),
            ({"http": 200}, {"headline": "details"}),
            ({"http": 200}, {"3456789": "Heading"}),
        ]
        with patch("wire.feeds.fetch_page", side_effect=responses) as mock:
            src = SOURCES["pib-ccea"]
            meta, rows = asyncio.run(fetch(None, src, {}))
            self.assertEqual(len(rows), 1)
            meta, rows = asyncio.run(fetch(None, src, meta))
            self.assertEqual(rows, [])
            self.assertEqual(meta["count"], 1)
            self.assertEqual(mock.await_count, 3)

    def test_pib_upgrade_and_body_only(self):
        from wire.pib import detail
        from wire.feeds import fetch
        from wire.db import story

        rid = "7654321"
        link = "https://www.pib.gov.in/PressReleasePage.aspx?PRID=" + rid
        src = SOURCES["pib-ccea"]
        sparse = ingest(
            {**item("Demo rail", "pib:" + rid), "source": "pib", "url": link}, True
        )

        def version(amount):
            html = f'<h1 id="Titleh2">Demo rail</h1><div id="ltrDescription">Total project cost is Rs. {amount} crore</div><span id="ReleaseId">{rid}</span><div id="PrDateTime">Posted On: 24 DEC 2026 3:17PM by PIB Delhi</div>'
            return detail(html.encode(), src, link, utc())

        before = ingest(version("450"), True)
        self.assertEqual(sparse["event_id"], before["event_id"])
        self.assertEqual(before["facts"]["base_amount"], "4500000000")
        after = ingest(version("405"), True)
        self.assertEqual(
            (after["event_id"], after["revision"], after["editorial"]),
            (sparse["event_id"], 3, "corrected"),
        )
        self.assertIsNone(ingest(version("405"), True))
        with engine.connect() as conn:
            self.assertEqual(
                story(conn, after["event_id"])["facts"]["base_amount"], "4050000000"
            )
        with patch(
            "wire.feeds.fetch_page",
            side_effect=[
                ({"http": 200}, {rid: "Title"}),
                ({"http": 200, "etag": "a"}, version("405")),
                ({"http": 200}, {rid: "Title"}),
                ({"http": 304}, None),
            ],
        ) as mock:
            meta, _ = asyncio.run(fetch(None, src, {}))
            meta["details"][rid]["at"] = utc(now() - timedelta(hours=1))
            _, rows = asyncio.run(fetch(None, src, meta))
            self.assertEqual(rows, [])
            self.assertEqual(mock.call_args.args[-1]["etag"], "a")

    def test_pairs(self):
        import csv

        counts = dict(tp=0, tn=0, fp=0, fn=0)

        def key(t):
            s = SOURCES["rbi"]
            return fingerprint(t, s, "2026-01-05", infer(t, s, None))

        with open("tests/pairs.csv", encoding="utf8") as f:
            for left, right, label in csv.reader(f):
                yes = key(left) == key(right)
                counts[
                    ("t" if yes == bool(int(label)) else "f") + ("p" if yes else "n")
                ] += 1
        print("Synthetic pairs", counts)
        self.assertGreaterEqual(sum(counts.values()), 100)
