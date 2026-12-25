from .accounts import rule, usage, PLANS, invoice, simulate, callback
from .gateway import history, Rule
from .intelligence import matches, FREE
from .transport import hook, send
from .store import uid, require
from .worker import payload
from fastapi import Body
from typing import Literal
from pydantic import BaseModel, Field


class Checkout(BaseModel):
    op: Literal["change", "renew", "failure", "cancel", "refund", "dispute"]
    plan: str = ""


class Member(BaseModel):
    alias: str = Field(min_length=1, max_length=60)
    role: Literal["developer", "reader", "finance"]


class Hook(BaseModel):
    paused: bool = False
    fail: bool = False


class Feedback(BaseModel):
    category: Literal[
        "useful",
        "false_positive",
        "downgrade",
        "integration_failure",
        "dispute",
        "activation",
    ]
    receipt: str = Field(default="", max_length=64)


def coverage(t):
    sources = []
    for source in ["board", "bank", "regulator"]:
        incident = t.get("incident", source)
        from .intelligence import allowed

        if "evidence" not in allowed(t, source, t.at, "api"):
            continue
        counts = t.get("coverage", source, {})
        sources.append(
            dict(
                source=source,
                precision=sorted(counts),
                versions=sum(counts.values()),
                status="coverage_impaired" if incident else "demo_only",
                incident=incident,
                expected_outcome=None,
                live_samples=0,
                lag_ms=None,
            )
        )
    waiting = t.all("outbox")
    return dict(
        items=sources,
        is_demo=True,
        queued=len(waiting),
        oldest_pending=waiting[0]["at"] if waiting else None,
        failed_hooks=len(t.all("failed_hook")),
        eligible_live_pairs=0,
        comparative_result="insufficient evidence",
        acknowledgements=t.sql(
            "select count(*) from records where org=:o and bucket='ack'"
        ).scalar(),
    )


def attach(app, access):
    manage = access("manage")
    read = access("event.read")
    edit = access("rules")
    billing = access("billing")

    @app.get("/v2/members")
    def members(t=manage):
        return t.all("member")

    @app.post("/v2/members")
    def member(v: Member, t=manage):
        require(usage(t)["plan"] == "Team", 403, "plan_restricted")
        require(len(members(t)) < 10, 409, "member_limit")
        i = uid()
        t.put("member", i, {"id": i, **v.model_dump()})
        return invite(i, t)

    @app.post("/v2/members/{i}/access")
    def invite(i: str, t=manage):
        from .accounts import issue, ROLES

        m = t.get("member", i)
        require(m)
        role = m["role"]
        for _, kid, _ in t.rows("key", "member-" + i):
            t.delete("key", kid)
        credential = issue(t, ROLES[role], role, "member-" + i, session=i != "owner")
        t.put(
            "key",
            credential["id"],
            {**t.get("key", credential["id"]), "session": True},
            "member-" + i,
        )
        return dict(
            access=credential["token"], role=role, expires=credential["expires"]
        )

    @app.delete("/v2/members/{i}")
    def delete_member(i: str, t=manage):
        require(i != "owner" and t.get("member", i))
        for _, kid, _ in t.rows("key", "member-" + i):
            t.delete("key", kid)
        t.delete("member", i)
        return {"removed": True}

    @app.get("/v2/coverage")
    def status(t=read):
        return coverage(t)

    @app.get("/v2/calendar")
    def calendar(t=read):
        return [
            dict(
                source=s["source"],
                state=s["status"],
                outcome=None,
                window="fictional scenario",
                is_demo=True,
            )
            for s in coverage(t)["items"]
        ]

    @app.get("/v2/applications")
    def apps(t=manage):
        return t.all("application")

    @app.post("/v2/applications")
    def newapp(name: str = Body(embed=True, max_length=60, min_length=1), t=manage):
        require(len(apps(t)) < usage(t)["apps"], 403, "plan_restricted")
        i = uid()
        return t.put("application", i, dict(id=i, name=name))

    @app.delete("/v2/applications/{i}")
    def deleteapp(i: str, t=manage):
        require(i != "default" and t.get("application", i))
        for _, key, k in t.rows("key", i):
            t.delete("key", key)
        t.delete("application", i)
        return {"removed": True}

    @app.get("/v2/subscriptions")
    def subs(t=edit):
        return t.all("rule")

    @app.post("/v2/subscriptions/preview")
    def preview(v: Rule, t=edit):
        seen = set()
        estimated = corrections = duplicates = 0
        items = []
        for r, d in history(t):
            match = (
                matches(d, v.filter.model_dump(exclude_none=True))
                and d.get("language") == v.language
            )
            if r["backfill"] and not v.include_backfill:
                continue
            if r["kind"] in FREE:
                if r["event_id"] in seen:
                    corrections += int(not match)
                else:
                    continue
            elif match:
                estimated += int(not r["backfill"])
                seen.add(r["event_id"])
            else:
                continue
            duplicates += max(0, len(d.get("evidence", [])) - 1)
            items.append(d)
        return dict(
            matches=items[:100],
            simulated_push=estimated,
            crossing_corrections=corrections,
            duplicates=duplicates,
            missing="Live coverage unverified",
            is_demo=True,
        )

    @app.post("/v2/subscriptions")
    def subscribe(v: Rule, t=edit):
        require(len(subs(t)) < 100, 409, "rule_limit")
        return save(v, None, t)

    @app.put("/v2/subscriptions/{rid}")
    def save(v: Rule, rid: str, t=edit):
        if rid:
            require(t.get("rule", rid))
        require(
            "webhook" not in v.delivery or usage(t)["plan"] == "Team",
            403,
            "plan_restricted",
        )
        require("sse" in v.delivery, 422, "sandbox_sse_required")
        return rule(t, v.model_dump(exclude_none=True), rid)

    @app.delete("/v2/subscriptions/{rid}")
    def drop(rid: str, t=edit):
        old = t.get("rule", rid)
        require(old)
        rule(t, {**old, "paused": True}, rid)
        t.delete("rule", rid)
        return {"removed": True}

    @app.get("/v2/events/{eid}/explain")
    def explain(eid: str, t=edit):
        rows = list(history(t, eid))
        require(rows)
        r, d = rows[-1]
        messages = [p for m in t.all("delivery", eid) if (p := payload(t, m))]
        rules = [
            dict(
                id=v["id"],
                version=v["version"],
                matched=matches(d, v["filter"]),
                paused=v.get("paused", False),
            )
            for v in subs(t)
        ]
        return dict(
            current_rules=rules,
            evaluation=t.get("evaluation", r["_id"]) if d.get("evidence") else None,
            suppressed_support=max(0, len(d.get("evidence", [])) - 1),
            deliveries=messages,
            allowed=sorted(d),
            last_arrival=d.get("detail_at"),
            validation=d.get("validated_at"),
            push_remaining=usage(t)["push_cap"] - usage(t)["push"],
            recovery="Use delivery ID or /v2/corrections"
            if messages
            else "Check rule time, coverage and allowance",
            is_demo=True,
        )

    @app.get("/v2/webhooks/failures")
    def failures(t=edit):
        return [
            dict(delivery=j["delivery"], hook=j["hook"], attempts=j["attempt"])
            for j in t.all("failed_hook")
            if payload(t, t.get("delivery", j["delivery"]), "webhook")
        ]

    @app.post("/v2/webhooks/{hid}/retry/{did}")
    def retry_hook(hid: str, did: str, t=edit):
        h = t.get("hook", hid)
        require(
            usage(t)["plan"] == "Team" and h and not h["paused"],
            403,
            "receiver_unavailable",
        )
        j = t.get("failed_hook", did + hid)
        require(j and payload(t, t.get("delivery", did), "webhook"))
        t.put("hook_job", did + hid, {**j, "attempt": 0, "due": t.at})
        t.delete("failed_hook", did + hid)
        return {"queued": True, "units": 0, "is_demo": True}

    @app.get("/v2/webhooks")
    def hooks(t=edit):
        return [{k: v for k, v in h.items() if k != "key"} for h in t.all("hook")]

    @app.post("/v2/webhooks")
    def add(v: Hook, t=edit):
        require(usage(t)["plan"] == "Team", 403, "plan_restricted")
        require(len(hooks(t)) < 5, 409, "hook_limit")
        return hook(t, **v.model_dump())

    @app.put("/v2/webhooks/{hid}")
    def update(hid: str, v: Hook, t=edit):
        h = t.get("hook", hid)
        require(h)
        h.update(v.model_dump())
        t.put("hook", hid, h)
        return hooks(t)

    @app.post("/v2/webhooks/{hid}/rotate")
    def rotate(hid: str, t=edit):
        h = t.get("hook", hid)
        require(h)
        return hook(t, hid, h["paused"], h["fail"])

    @app.post("/v2/webhooks/{hid}/test")
    def test(hid: str, t=edit):
        h = t.get("hook", hid)
        require(h and not h["paused"] and usage(t)["plan"] == "Team")
        return dict(
            outcome=send(t, h, dict(delivery_id=uid(), kind="test", is_demo=True)),
            is_demo=True,
        )

    @app.delete("/v2/webhooks/{hid}")
    def delete(hid: str, t=edit):
        t.delete("hook", hid)
        return hooks(t)

    @app.get("/v2/plans")
    def plans(t=read):
        return {
            k: dict(paise=v[0], rest=v[1], push=v[2], applications=v[3])
            for k, v in PLANS.items()
        }

    @app.post("/v2/billing/simulate")
    def checkout(v: Checkout, t=billing):
        return simulate(t, v.op, v.plan)

    @app.post("/v2/billing/callback")
    def verify_callback(signed: str = Body(embed=True), t=billing):
        return {"result": callback(t, signed)}

    @app.get("/v2/invoice")
    def details(t=billing):
        return invoice(t)

    @app.post("/v2/feedback")
    def feedback(v: Feedback, t=access("usage")):
        if v.receipt:
            require(t.get("ledger", v.receipt))
        t.audit(**dict(kind=v.category, receipt=v.receipt))
        return {"recorded": True}
