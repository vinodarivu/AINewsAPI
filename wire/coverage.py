"""Generate a dated, key-free operator report from the running instance."""

import httpx
from .config import ROOT, utc


def capture():
    with httpx.Client(base_url="http://127.0.0.1:8765", trust_env=False) as c:
        sources = c.get("/v1/sources").raise_for_status().json()
        data = c.get("/v1/news?limit=500").raise_for_status().json()
        assert data["items"] and not any(d["is_demo"] for d in data["items"])
        report = ROOT / "reports"
        report.mkdir(exist_ok=True)
        at = utc()
        content = [
            "# Local coverage check",
            "",
            f"Captured {at}. Current snapshot contains {len(data['items'])} stories (500 maximum in this report). HTTP 304 reuses a previously checked feed. Counts are item observations per connector.",
            "",
            "| Connector | Publisher | State | HTTP | Records | Last check UTC | Minimum seconds |",
            "|---|---|---|---|---|---|---|",
        ]
        for s in sources["items"]:
            content.append(
                f"| [{s['id']}]({s['discovery']}) | {s['owner']} | {s['status']} | {s.get('http') or '—'} | {s.get('count', 0)} | {s.get('checked', '—')} | {s['interval']} |"
            )
        content += ["", "## Other coverage gaps", ""]
        for k, (url, why) in sources["gaps"].items():
            content.append(f"- [{k}]({url}) — {why}")
        content += ["", "## Observations from this database", ""]
        used = set()
        for d in data["items"]:
            if d["publisher"] in used:
                continue
            used.add(d["publisher"])
            content.append(
                f"- [{d['publisher']} original]({d['url']}) · {d['event_id']} · published {d['source_published_at'] or 'unknown'} ({d['time_precision']}) · observed {d['first_seen_at']} · historical import {d['backfill']}"
            )
        (report / "coverage.md").write_text("\n".join(content) + "\n", encoding="utf8")
        print("\n".join(content[:23]))


if __name__ == "__main__":
    capture()
