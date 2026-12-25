"""Local-only operations. A service outage has to be positively recorded, never inferred from a missing ack."""

import argparse
from .store import Store, HOME, utc, canonical, uid, later, require
from .accounts import invoice, settle
from .worker import revoke


def incident(t, start, end):
    require(start < end <= t.at, 400, "invalid_incident")
    t.put("unavailable", uid(), {"start": start, "end": end}, immutable=True)
    # Credit once when the entire window was unavailable and no success was recorded.
    credited = 0
    a = t.get("config", "account")
    for m in t.all("delivery"):
        did = m["delivery_id"]
        if (
            not m.get("billable")
            or m["at"] < start
            or m["expires"] > end
            or t.get("credited", did)
        ):
            continue
        if (
            t.get("ack", did)
            or t.get("recovered", did)
            or any(r["status"] == "accepted" for r in t.all("attempt", did))
        ):
            continue
        if m["at"] < a["period"]:
            t.put("credit_due", did, {"period_closed": True, "units": 1})
            continue
        settle(t, "push", "credit-" + did, "unavailable_throughout_recovery", -1)
        t.put("credited", did, {"at": t.at}, immutable=True)
        credited += 1
    return credited


def report(t):
    events = t.all("revision")
    pending = t.all("outbox")
    audits = t.all("audit")
    ledger = invoice(t)
    categories = {
        k: sum(v["kind"] == k for v in audits)
        for k in (
            "held",
            "repair",
            "revoked",
            "activation",
            "integration_failure",
            "useful",
            "false_positive",
            "downgrade",
            "dispute",
        )
    }
    return {
        "is_demo": True,
        "observed_at": t.at,
        "billing_matches": ledger["matched"],
        "rest_push": ledger["units"],
        "oldest_pending": pending[0]["at"] if pending else None,
        "queued": len(pending),
        "failed_hooks": len(t.all("failed_hook")),
        "corrections": sum(v["kind"] == "correction" for v in events),
        "duplicates": len(t.all("support")),
        "acknowledged": len(t.all("ack")),
        "audit_counts": categories,
        "provider_events": len(t.all("provider")),
        "production_days": 0,
        "independent_accuracy": None,
        "commercial_margin": None,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["backup", "report", "revoke", "prune"])
    parser.add_argument("--org")
    parser.add_argument("--source", choices=["board", "mirror", "bank", "regulator"])
    args = parser.parse_args()
    db = Store()
    if args.action == "backup":
        p = HOME / ("backup-" + utc().replace(":", "-") + ".db")
        db.backup(p)
        print("Verified", p)
        return
    if args.action == "revoke":
        if not args.org or not args.source:
            parser.error("Specify both --org and --source")
        with db.tx(args.org) as t:
            revoke(t, args.source)
        return
    with db.engine.connect() as c:
        orgs = list(c.exec_driver_sql("select org from tenants").scalars())
    reports = {}
    for org in orgs:
        with db.tx(org, read=args.action == "report") as t:
            if args.action == "prune":
                t.sql(
                    "delete from records where org=:o and bucket in ('cursor','retry') and at<:at",
                    at=later(t.at, -86400),
                )
                t.sql(
                    "delete from records where org=:o and bucket in ('attempt','audit') and at<:at",
                    at=later(t.at, -30 * 86400),
                )
                for _, kid, k in t.rows("key"):
                    if k.get("expires") and k["expires"] < t.at:
                        t.delete("key", kid)
            reports[org] = report(t)
    HOME.mkdir(parents=True, exist_ok=True)
    target = HOME / ("daily-" + utc()[:10] + ".json")
    target.write_text(canonical(reports), encoding="utf8")
    print("Private report", target)


if __name__ == "__main__":
    main()
