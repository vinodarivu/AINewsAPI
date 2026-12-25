"""Read-only daily personal coverage summary. No publisher requests, keys or story content."""

import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import httpx


def capture():
    with httpx.Client(base_url="http://127.0.0.1:8765", trust_env=False) as c:
        sources = c.get("/v1/sources").raise_for_status().json()
        releases = c.get("/v1/calendar").raise_for_status().json()
        rows = c.get("/v1/news?limit=500").raise_for_status().json()["items"]
    by_id = {d["id"]: d for d in sources["items"]}
    healthy = [d for d in by_id.values() if d["status"] == "healthy"]
    times = {}
    uncertain = backfill = 0
    for row in rows:
        if row["backfill"]:
            backfill += 1
            continue
        if (
            row["time_precision"] != "exact"
            or not row.get("source_published_at")
            or row.get("revision") != 1
        ):
            uncertain += 1
            continue
        delay = (
            datetime.fromisoformat(row["first_seen_at"])
            - datetime.fromisoformat(row["source_published_at"])
        ).total_seconds()
        if delay >= 0:
            times.setdefault(row["source"], []).append(delay)
        else:
            uncertain += 1
    states = [
        dict(
            id=d["id"],
            source=d["source"],
            window=d["local"],
            status="coverage_impaired"
            if by_id[d["source"]]["status"] not in ("healthy", "empty")
            else "unconfirmed",
        )
        for d in releases
        if d["state"] in ("delayed", "coverage impaired")
    ]
    return dict(
        at=sources["as_of"],
        connectors=len(by_id),
        publishers=len({s["publisher"] for s in by_id.values()}),
        healthy_connectors=len(healthy),
        healthy_publishers=len({s["publisher"] for s in healthy}),
        status_counts=dict(Counter(d["status"] for d in by_id.values())),
        sources=[
            {
                k: r.get(k)
                for k in (
                    "id",
                    "publisher",
                    "status",
                    "http",
                    "checked",
                    "count",
                    "interval",
                    "skipped",
                    "failures",
                )
            }
            for r in by_id.values()
        ],
        unconfirmed_calendar=states,
        window_records=len(rows),
        historical=backfill,
        imprecise_or_revised=uncertain,
        nonnegative_detection_sample_sizes={k: len(v) for k, v in times.items()},
        unknown_publication=sum(not d.get("source_published_at") for d in rows),
        missing_amount_review=sum(
            "crore" in d["headline"].lower() and not d["facts"].get("base_amount")
            for d in rows
        ),
        false_merges=None,
        live_customer_latency=None,
    )


if __name__ == "__main__":
    d = capture()
    path = Path("reports") / (
        "sources-" + datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S") + ".json"
    )
    path.write_text(json.dumps(d, indent=2) + "\n")
    print(path, d["status_counts"], d["healthy_publishers"], "healthy publishers")
