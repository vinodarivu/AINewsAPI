"""Offline reconstruction only. Never mounted by either service."""

import json
import itertools
from pathlib import Path
from datetime import datetime
from .store import ROOT, HOME, Store, uid
from .intelligence import money
import tempfile


def interval(a, b):
    delta = datetime.fromisoformat(b) - datetime.fromisoformat(a)
    return delta // __import__("datetime").timedelta(milliseconds=1)


def import_observation(t, s):
    # Reviewed scope mappings for the regression documents, not automatic title matching.
    links = {"PIB:2354574": ["rail"], "PIB:2354579": ["road"], "AIR": ["rail", "road"]}[
        s["ref"]
    ]
    t.put("historical", s["id"], s, immutable=True)
    for name in links:
        old = t.get(
            "decision",
            name,
            {
                "id": name,
                "evidence": [],
                "amount": None,
                "awardee": None,
                "projects": [],
            },
        )
        old["evidence"].append(s["ref"])
        if s["ref"].startswith("PIB:"):
            old.update(
                amount=money(
                    s.get("capital_cost_crore", s.get("estimated_capital_cost_crore")),
                    "estimated_capital_cost" if name == "rail" else "capital_cost",
                    approximate=s.get("approximate", False),
                ),
                projects=["rail-1", "rail-2"] if name == "rail" else ["road-1"],
            )
        t.put("decision", name, old)
    return links


def reconstruct(t, at):
    def ids(k):
        return [
            x["id"]
            for x in sorted(t.all("historical"), key=lambda x: x[k])
            if datetime.fromisoformat(x[k]) <= datetime.fromisoformat(at)
        ]

    return dict(
        at=at,
        observed_sources=ids("first_seen_at"),
        publisher=ids("source_published_at"),
        customer_receipt="unknown",
        v2_visibility="no_historical_record",
    )


def run(pack):
    case = pack["recorded_case"]
    exp = case["expect"]
    with tempfile.TemporaryDirectory() as tmp:
        db = Store(Path(tmp) / "replay.db")
        for order in itertools.permutations(case["sources"]):
            with db.tx(uid(), True) as t:
                for s in order:
                    links = import_observation(t, s)
                    if s["ref"] == "AIR":
                        assert links == exp["release_links_from_roundup"]
                    assert (
                        interval(s["first_seen_at"], s["v1_emitted_at"])
                        == s["expected_prepare_ms"]
                    )
                    if s["id"] != "roundup":
                        d = t.get("decision", s["id"])
                        assert d["amount"]["value"] == s.get(
                            "estimated_capital_cost_inr", s.get("capital_cost_inr")
                        )
                assert len(t.all("decision")) == exp["distinct_approvals"]
                assert all(
                    len(d["evidence"]) == 2 and not d["awardee"]
                    for d in t.all("decision")
                )
                assert len(t.get("decision", "rail")["projects"]) == 2
                assert not t.all("delivery") and not t.all("ledger")
                assert all(x["backfill"] for x in t.all("historical"))
                assert (
                    interval(
                        t.get("historical", "rail")["source_published_at"],
                        t.get("historical", "roundup")["source_published_at"],
                    )
                    == exp["publisher_gap_rail_to_roundup_minutes"] * 60000
                )
                rows = []
                for expected in exp["as_of_checks"]:
                    row = reconstruct(t, expected["at"])
                    assert all(row[k] == v for k, v in expected.items())
                    rows.append(row)
                assert (
                    rows[-1]["publisher"] == exp["public_order"]
                    and rows[-1]["observed_sources"] == exp["observation_order"]
                )
        db.engine.dispose()
    return rows


if __name__ == "__main__":
    rows = run(
        json.loads(
            (ROOT.parent / "tests/fixtures/pulsewire-v2-contract.json").read_text(
                "utf8"
            )
        )
    )
    HOME.mkdir(parents=True, exist_ok=True)
    (HOME / "history.json").write_text(json.dumps(rows, indent=2))
    (HOME / "history.html").write_text(
        """<!doctype html><meta charset="UTF-8"><title>Personal regression</title><body style="background:#10151d;color:white;font:18px system-ui;padding:5vw"><small>PERSONAL · BACKFILL ONLY · IST</small><h1>Odisha decision reconstruction</h1>
 <p>PIB railway approval and NH-65 approval · AIR roundup · minute publication precision</p>
 <input type="range" aria-label="As of" min=0 max=3 value=0 oninput="show(this.value)" style="width:80%"><div id="result"></div><a style="color:aquamarine" href="history.json" download>Download clock checks</a>
 <script>const rows="""
        + json.dumps(rows)
        + """;function show(n){let r=rows[n];document.querySelector('#result').innerText=[new Date(r.at).toLocaleString('en-IN',{timeZone:'Asia/Kolkata'}),'Publisher postings · '+r.publisher.join(', '),'Actually seen · '+(r.observed_sources.join(', ')||'none'),'v2 availability · no historical record','Subscriber receipt · unknown',''].join('\\n')}show(0)</script>""",
        encoding="utf8",
    )
    print(HOME / "history.html")
