"""Score a frozen, local event-level holdout. Never infer independent review."""

import argparse
import json
from collections import defaultdict
from datetime import date
from math import sqrt
from pathlib import Path

from .store import ROOT

FIELDS = ("amount", "entity", "direction", "stage", "scope", "effective_at")


def check(condition):
    if not condition:
        raise ValueError("Invalid, overlapping or incomplete evaluation data")


def proportion(n, total):
    if not total:
        return dict(n=n, total=total, rate=None, wilson95=None)
    p = n / total
    z = 1.959963984540054
    k = 1 + z * z / total
    center = (p + z * z / (2 * total)) / k
    margin = z * sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / k
    return dict(
        n=n,
        total=total,
        rate=p,
        wilson95=[max(0.0, center - margin), min(1.0, center + margin)],
    )


def metrics(rows):
    decisions = sum(r["decision"] for r in rows)
    tp = sum(r["decision"] and r["prediction"] == "alert" for r in rows)
    fp = sum(not r["decision"] and r["prediction"] == "alert" for r in rows)
    counts = {}
    for key in FIELDS:
        relevant = [r for r in rows if r["decision"] and key in r["expected"]]
        missing = sum(
            key not in r["predicted"] and r["expected"][key] is not None
            for r in relevant
        )
        wrong = sum(
            key in r["predicted"] and r["predicted"][key] != r["expected"][key]
            for r in relevant
        )
        counts[key] = dict(
            wrong=wrong,
            missing=missing,
            error=proportion(missing + wrong, len(relevant)),
        )
    total = sum(r["alerts"] for r in rows)
    return dict(
        rows=len(rows),
        decisions=decisions,
        negatives=len(rows) - decisions,
        hard_negatives=sum(r.get("hard_negative", False) for r in rows),
        true_positives=tp,
        false_positives=fp,
        missed_decisions=decisions - tp,
        abstentions=sum(r["prediction"] == "abstain" for r in rows),
        false_merges=sum(r["false_merge"] for r in rows),
        precision=proportion(tp, tp + fp),
        recall=proportion(tp, decisions),
        alerts=total,
        excess_alerts=total - tp,
        excess_share=proportion(total - tp, total),
        fields=counts,
    )


def score(pack):
    cutoff = date.fromisoformat(pack["cutoff"])
    trained = set(pack["development_families"])
    seen = set()
    groups = defaultdict(list)
    check(0 < len(pack["cases"]) <= 100_000)
    for r in pack["cases"]:
        check(
            all(
                isinstance(r.get(k), str) and r[k].strip()
                for k in ("id", "family", "desk", "language")
            )
        )
        check(r["family"] not in trained and r["id"] not in seen)
        check(date.fromisoformat(r["day"]) > cutoff)
        seen.add(r["id"])
        check(r["desk"] in ("infrastructure", "banking", "regulation"))
        check(r["prediction"] in ("alert", "reject", "abstain"))
        check(
            all(
                type(r[k]) is bool for k in ("decision", "false_merge", "hard_negative")
            )
        )
        check(not (r["decision"] and r["hard_negative"]))
        check(
            type(r["alerts"]) is int
            and r["alerts"] >= 0
            and (r["alerts"] > 0) == (r["prediction"] == "alert")
        )
        for field in ("expected", "predicted"):
            check(isinstance(r[field], dict) and set(r[field]) <= set(FIELDS))
            check(all(v is None or isinstance(v, str) for v in r[field].values()))
        groups[r["desk"]].append(r)
    report = {}
    for desk in ("infrastructure", "banking", "regulation"):
        rows = groups[desk]
        d = metrics(rows)
        d["languages"] = {
            language: metrics([r for r in rows if r["language"] == language])
            for language in sorted(set(r["language"] for r in rows))
        }
        d["families"] = len({r["family"] for r in rows})
        d["enough_rows_for_review"] = d["decisions"] >= 200 and d["hard_negatives"] > 0
        report[desk] = d
    return dict(
        independent_accuracy="unverified", cutoff=cutoff.isoformat(), desks=report
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    for f in (args.input, args.output):
        check(
            not f.resolve().is_relative_to(ROOT.parent)
            and "onedrive" not in str(f.resolve()).casefold()
        )
    check(args.input.stat().st_size <= 32_000_000)
    result = score(json.loads(args.input.read_text("utf8")))
    with args.output.open("x", encoding="utf8") as output:
        json.dump(result, output, indent=2, allow_nan=False)
