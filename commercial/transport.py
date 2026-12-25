from itsdangerous import TimestampSigner, BadSignature
from .store import canonical, later, uid, require
from .worker import payload, attempt
import secrets


def hook(t, hook_id=None, paused=False, fail=False):
    h = dict(
        id=hook_id or uid(),
        paused=paused,
        fail=fail,
        destination="local://receiver",
        key=secrets.token_urlsafe(32),
    )
    return t.put("hook", h["id"], h)


def receive(secret, signed):
    import json

    try:
        return json.loads(
            TimestampSigner(secret, salt="pulse-hook").unsign(signed, max_age=300)
        )
    except BadSignature:
        require(False, 400, "invalid_signature")


def send(t, h, msg):
    signed = TimestampSigner(h["key"], salt="pulse-hook").sign(canonical(msg))
    d = receive(h["key"], signed)
    status = "failed" if h["fail"] else "accepted"
    attempt(t, d["delivery_id"], "webhook", status)
    if not h["fail"]:
        t.put("received", h["id"] + d["delivery_id"], dict(at=t.at))
    return status


def run_hooks(t):
    for _, key, j in t.rows("hook_job", limit=32):
        if j["due"] > t.at:
            continue
        h = t.get("hook", j["hook"])
        m = payload(t, t.get("delivery", j["delivery"]), "webhook")
        if h and not h["paused"] and m and t.get("config", "account")["plan"] == "Team":
            if send(t, h, m) == "failed":
                j["attempt"] += 1
                j["due"] = later(t.at, 2 ** j["attempt"])
                if j["attempt"] < 5:
                    t.put("hook_job", key, j)
                    continue
                t.put("failed_hook", key, j)
        t.delete("hook_job", key)
