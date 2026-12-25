import secrets
import time
from datetime import datetime
from dateutil.relativedelta import relativedelta
from itsdangerous import TimestampSigner, BadSignature
from .store import require, hashof, uid, utc, canonical, later
from .intelligence import grant, SOURCES

# Editable hypotheses. All amounts in paise.
PLANS = {
    "Sandbox": (0, 1000, 100, 1),
    "Developer": (99900, 10000, 1000, 1),
    "Team": (499900, 100000, 10000, 5),
}
ROLES = {
    "owner": {"manage", "billing", "push", "event.read", "usage", "rules"},
    "developer": {"event.read", "push", "usage", "rules"},
    "reader": {"event.read"},
    "finance": {"billing", "usage"},
}


def issue(t, scopes, role="developer", app="default", session=False):
    require(scopes and set(scopes) <= ROLES[role], 403, "scope_denied")
    kid = uid()
    token = (
        ("pws_" if session else "pwt_")
        + t.org
        + "."
        + kid
        + "."
        + secrets.token_urlsafe(32)
    )
    item = dict(
        id=kid,
        scopes=sorted(scopes),
        role=role,
        app=app,
        created=t.at,
        expires=later(t.at, 28800) if session else None,
        session=session,
    )
    t.put("key", kid, {**item, "verifier": hashof(token)}, app)
    return {**item, "token": token}


def identity(token):
    parts = token.split(".")
    require(
        len(parts) == 3 and parts[0].startswith(("pwt_", "pws_")), 401, "key_required"
    )
    return parts[0][4:], parts[1]


def verify(t, token, scope):
    org, kid = identity(token)
    k = t.get("key", kid)
    require(
        org == t.org
        and k
        and secrets.compare_digest(k["verifier"], hashof(token))
        and (not k["expires"] or k["expires"] > t.at),
        401,
        "invalid_key",
    )
    require(scope in k["scopes"], 403, "scope_denied")
    a = t.get("config", "account")
    if k["app"].startswith("member-") and k["role"] != "owner":
        require(a["plan"] == "Team", 403, "plan_restricted")
    if scope not in ("billing", "manage", "usage"):
        require(
            a["status"] == "active"
            or (a["status"] == "grace" and a["grace_until"] > t.at),
            403,
            "plan_restricted",
        )
        require(a["renewal"] > t.at or a["status"] == "grace", 403, "renewal_required")
    return k


def period(t, plan):
    price, rest, push, apps = PLANS[plan]
    return dict(
        plan=plan,
        version="2026-12-test",
        period=t.at,
        renewal=utc(datetime.fromisoformat(t.at) + relativedelta(months=1)),
        price_paise=price,
        rest_cap=rest,
        push_cap=push,
        apps=apps,
        rest=0,
        push=0,
        status="active",
    )


def create(t, name="Studio", sources=SOURCES, **override):
    a = {**period(t, "Sandbox"), "workspace": name, "billing_seq": 0, **override}
    t.put("config", "account", a)
    t.put("config", "secret", secrets.token_urlsafe(32))
    t.put("application", "default", {"id": "default", "name": "First application"})
    for s in sources:
        grant(t, s)
    t.put(
        "member", "owner", {"id": "owner", "role": "owner", "alias": "Workspace owner"}
    )
    return issue(t, ROLES["owner"], "owner", session=True)


def rule(t, data, rid=None):
    rid = rid or uid()
    v = (t.get("rule", rid) or {}).get("version", 0) + 1
    r = {**data, "id": rid, "version": v, "at": t.at}
    t.put("rule_version", rid + "." + str(v), r, rid, True)
    return t.put("rule", rid, r)


def settle(t, meter, ref, reason, units=1):
    a = t.get("config", "account")
    key = hashof(canonical([meter, ref]))
    if t.get("ledger", key):
        return True
    if a[meter] + units > a[meter + "_cap"]:
        return False
    a[meter] += units
    require(a[meter] >= 0, 409, "invalid_credit")
    t.put("config", "account", a)
    t.put(
        "ledger",
        key,
        dict(
            receipt=key,
            meter=meter,
            units=units,
            reason=reason,
            at=t.at,
            period=a["period"],
            actual_paise=0,
        ),
        a["period"],
        True,
    )
    return True


def usage(t):
    a = t.get("config", "account")
    return dict(
        **a,
        actual_paise=0,
        overages=False,
        is_demo=True,
        alerts={
            k: [p for p in [50, 80, 100] if a[k] * 100 >= a[k + "_cap"] * p]
            for k in ("rest", "push")
        },
    )


def invoice(t):
    a = usage(t)
    rows = t.all("ledger", a["period"])
    totals = {
        k: sum(d["units"] for d in rows if d["meter"] == k) for k in ("rest", "push")
    }
    return dict(
        period=a["period"],
        through=a["renewal"],
        plan=a["plan"],
        units=totals,
        matched=all(a[k] == n for k, n in totals.items()),
        subscription_paise=a["price_paise"],
        simulated_paise=0 if a["status"] == "refunded" else a["price_paise"],
        overages_paise=0,
        actual_paise=0,
        entries=len(rows),
        is_demo=True,
    )


def sign(t, payload, salt="provider"):
    return (
        TimestampSigner(t.get("config", "secret"), salt=salt)
        .sign(canonical(payload))
        .decode()
    )


def callback(t, signed):
    import json

    try:
        p = json.loads(
            TimestampSigner(t.get("config", "secret"), salt="provider").unsign(
                signed, max_age=300
            )
        )
    except (BadSignature, ValueError):
        require(False, 400, "invalid_callback")
    a = t.get("config", "account")
    if t.get("provider", p["id"]):
        return "duplicate"
    t.put("provider", p["id"], p, immutable=True)
    if p["sequence"] <= a["billing_seq"]:
        return "superseded"
    op = p["op"]
    if op in ("change", "renew"):
        require(p["plan"] in PLANS, 422, "quote_required")
        t.put("invoice", a["period"], invoice(t))
        if op == "renew":
            require(t.at >= a["renewal"], 409, "period_open")
            a.update(period(t, p["plan"]))
        else:
            previous = {k: a[k] for k in ("period", "renewal", "rest", "push")}
            a.update(period(t, p["plan"]))
            a.update(previous)
            require(len(t.all("application")) <= a["apps"], 409, "remove_extra_apps")
    elif op == "failure":
        a.update(status="grace", grace_until=later(t.at, 3 * 86400))
    elif op in ("cancel", "refund", "dispute"):
        a["status"] = {
            "cancel": "cancelled",
            "refund": "refunded",
            "dispute": "disputed",
        }[op]
    else:
        require(False, 422, "unknown_action")
    a["billing_seq"] = p["sequence"]
    t.put("config", "account", a)
    return "applied"


def simulate(t, op, plan):
    a = usage(t)
    event = dict(id=uid(), sequence=a["billing_seq"] + 1, plan=plan or a["plan"], op=op)
    return dict(
        result=callback(t, sign(t, event)),
        invoice=invoice(t),
        event=event,
        is_demo=True,
    )


def limit(t, k, route):
    window = int(time.time()) // 60
    scale = {"Sandbox": 1, "Developer": 2, "Team": 8}[
        t.get("config", "account")["plan"]
    ]
    for label, cap in [
        (t.org, 1200 * scale),
        (k["app"], 900 * scale),
        (k["app"] + route, 600 * scale),
    ]:
        value = t.get("limit", label, {})
        count = value.get("n", 0) if value.get("window") == window else 0
        require(count < cap, 429, "rate_limited")
        t.put("limit", label, dict(n=count + 1, window=window))
    return cap - count - 1
