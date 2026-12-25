"""Ordered outbox. Never queue a customer payload, only a revision reference."""

import asyncio
from .store import Store, uid, later
from .intelligence import project, matches, FREE
from .accounts import settle, usage


def active(t, at):
    rows = {}
    for rule in t.all("rule_version"):
        if rule["at"] <= at:
            rows[rule["id"]] = rule
    return [r for r in rows.values() if not r.get("paused")]


def deliver(t, key):
    r = t.get("revision", key)
    if not r["available_at"]:
        r["available_at"] = t.at
        r["recorded_from"] = t.at
        t.put("revision", key, r, r["event_id"])
    d = project(t, r, "sse")
    if d.get("evidence"):
        counts = t.get("coverage", r["_origin"], {})
        counts[r["precision"]] = counts.get(r["precision"], 0) + 1
        t.put("coverage", r["_origin"], counts)
    eid = r["event_id"]
    prior = t.get("seen", eid)
    versions = active(t, r["validated_at"])
    rules = [
        rule
        for rule in versions
        if matches(d, rule["filter"])
        and (not rule.get("language") or rule["language"] == d.get("language"))
        and (not r["backfill"] or rule.get("include_backfill"))
    ]
    repair = bool(prior and r["kind"] in FREE)
    if d:
        t.put(
            "evaluation",
            key,
            dict(
                at=t.at,
                prior=prior,
                remaining=max(0, usage(t)["push_cap"] - usage(t)["push"]),
                rules=[
                    dict(id=v["id"], version=v["version"], matched=v in rules)
                    for v in versions
                ],
                recovery=repair,
                source_health="coverage_impaired"
                if t.get("incident", r["_origin"])
                else "synthetic",
                dedupe="unique_revision",
            ),
            eid,
            True,
        )
    if not d or not (rules or repair):
        return
    if r["kind"] in FREE and not prior:
        return
    a = usage(t)
    if (
        a["renewal"] <= t.at
        and a["status"] != "grace"
        or (a["status"] == "grace" and a["grace_until"] <= t.at)
    ):
        return
    paid = not repair and not r["backfill"]
    did = uid()
    if paid and not settle(t, "push", key, "material_release"):
        if not t.get("notice", a["period"]):
            t.put("notice", a["period"], True)
            t.put(
                "delivery",
                did,
                dict(delivery_id=did, kind="quota_exhausted", at=t.at, is_demo=True),
            )
        return
    rule_ids = [dict(id=v["id"], version=v["version"]) for v in rules]
    msg = dict(
        delivery_id=did,
        key=key,
        at=t.at,
        billable=paid,
        rules=rule_ids,
        prior=prior,
        reason="prior_recipient" if repair else "filter_match",
        expires=later(t.at, 86400),
        is_demo=True,
    )
    t.put("delivery", did, msg, eid, True)
    t.put("seen", eid, did)
    if a["plan"] == "Team" and (
        repair or any("webhook" in v["delivery"] for v in rules)
    ):
        for hook in t.all("hook"):
            if not hook["paused"]:
                t.put(
                    "hook_job",
                    did + hook["id"],
                    dict(delivery=did, hook=hook["id"], attempt=0, due=t.at),
                )


def payload(t, m, channel="api", at=None):
    if not m:
        return None
    if "key" not in m:
        return m
    if m["expires"] <= t.at and m["billable"] and not at:
        return None
    r = t.get("revision", m["key"])
    d = project(t, r, channel, at or m["at"])
    if at and at > m["at"]:
        then = project(t, r, channel, m["at"])
        d = {k: v for k, v in then.items() if k in d}
    if not d:
        return None
    out = {k: v for k, v in m.items() if k != "key"}
    ack = t.get("ack", m["delivery_id"])
    cutoff = at or t.at
    attempts = [
        a for a in t.all("attempt", m["delivery_id"], reverse=True) if a["at"] <= cutoff
    ][:30]
    if "evidence" not in d:
        out.pop("rules", None)
    return {
        **out,
        "event": d,
        "acknowledged": ack if ack and ack <= cutoff else None,
        "attempts": attempts,
    }


def attempt(t, did, channel, status):
    t.put("attempt", uid(), dict(at=t.at, channel=channel, status=status), did)


def revoke(t, source):
    p = t.get("rights", source)
    if not p:
        return
    t.audit("revoked", version=p["version"])
    t.delete("rights", source)
    for eid in [k for _, k, _ in t.rows("seen")]:
        r = t.get("revision", t.get("head", eid))
        if r["_origin"] == source:
            did = uid()
            t.put(
                "delivery",
                did,
                dict(
                    delivery_id=did,
                    kind="removal",
                    previous=t.get("seen", eid),
                    at=t.at,
                    is_demo=True,
                ),
                eid,
            )


def drain(db, org, limit=64):
    with db.tx(org) as t:
        rows = t.rows("outbox", limit=limit)
        # Prefer corrections across events, preserving all prior revisions of each event.
        urgent = {key.rsplit(".v", 1)[0] for _, key, job in rows if job["priority"]}
        rows.sort(key=lambda row: row[1].rsplit(".v", 1)[0] not in urgent)
        for _, key, job in rows:
            deliver(t, key)
            t.delete("outbox", key)
        from .transport import run_hooks

        run_hooks(t)
        return len(rows)


async def work(db):
    while True:
        for org in await asyncio.to_thread(db.pending):
            try:
                await asyncio.to_thread(drain, db, org)
            except Exception:
                import logging

                logging.exception("Outbox retry", exc_info=False)
        await asyncio.sleep(0.06)


if __name__ == "__main__":
    asyncio.run(work(Store()))
