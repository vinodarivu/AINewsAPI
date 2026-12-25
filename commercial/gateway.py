from datetime import datetime
from typing import Literal
from fastapi import Response, HTTPException
from pydantic import BaseModel, Field, ConfigDict
from .store import canonical, uid, hashof, require, utc, later
from .intelligence import project, matches
from .accounts import settle, usage
from .worker import payload, attempt
from itsdangerous import URLSafeSerializer, BadSignature


class Amount(BaseModel):
    model_config = ConfigDict(extra="forbid")
    basis: str | None = None
    currency: str | None = None
    min_inclusive: str = Field(default="0", pattern=r"^\d{1,24}(\.\d{1,8})?$")


class Filters(BaseModel):
    model_config = ConfigDict(extra="forbid")
    jurisdiction: list[str] = []
    subject: list[str] = []
    stage: list[str] = []
    institution: list[str] = []
    authority_level: list[str] = []
    sector: list[str] = []
    entity: list[str] = []
    relevance: list[Literal["sector_only", "direct"]] = []
    geography: list[str] = []
    instrument: list[str] = []
    decision_type: list[str] = []
    language: list[str] = []
    amount: Amount | None = None


class Rule(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=100)
    filter: Filters
    delivery: list[Literal["sse", "webhook"]] = ["sse"]
    include_backfill: bool = False
    include_corrections: Literal[True] = True
    language: Literal["en", "hi"] = "en"
    paused: bool = False


class Query(BaseModel):
    model_config = ConfigDict(extra="forbid")
    region: str = ""
    jurisdiction: str = ""
    institution: str = ""
    sector: str = ""
    entity: str = ""
    relevance: str = ""
    geography: str = ""
    instrument: str = ""
    decision_type: str = ""
    subject: str = ""
    stage: str = ""
    evidence: str = ""
    authority_level: str = ""
    language: str = ""
    basis: str = ""
    currency: str = ""
    min_inclusive: str = Field(default="", pattern=r"^(?:\d{1,24}(?:\.\d{1,8})?)?$")
    since: str = ""
    until: str = ""
    as_of: str = ""
    clock: Literal["available", "publisher", "delivery"] = "available"
    cursor: str = ""
    limit: int = Field(default=50, ge=1, le=100)

    def filters(self):
        f = {
            k: v
            for k, v in self.model_dump(
                exclude={
                    "cursor",
                    "limit",
                    "as_of",
                    "clock",
                    "basis",
                    "currency",
                    "min_inclusive",
                }
            ).items()
            if v
        }
        a = {
            k: v
            for k, v in self.model_dump(
                include={"basis", "currency", "min_inclusive"}
            ).items()
            if v
        }
        if a:
            f["amount"] = a
        for k in ("since", "until"):
            if k in f:
                f[k] = instant(f[k])
        return f


def instant(raw):
    try:
        d = datetime.fromisoformat(raw)
        if not d.tzinfo:
            raise ValueError
        return utc(d)
    except ValueError:
        raise HTTPException(422, "timezone_required")


def token(t, kind, filters, data):
    key = uid()
    t.put(
        "cursor",
        key,
        dict(kind=kind, filters=filters, expires=later(t.at, 86400), data=data),
    )
    return URLSafeSerializer(t.get("config", "secret"), salt="cursor").dumps(key)


def decode(t, kind, filters, value):
    try:
        key = URLSafeSerializer(t.get("config", "secret"), salt="cursor").loads(value)
    except BadSignature:
        raise HTTPException(400, "invalid_cursor")
    row = t.get("cursor", key)
    require(row and row["expires"] > t.at, 410, "resync")
    require(
        row["kind"] == kind and row["filters"] == filters, 400, "cursor_filter_changed"
    )
    return row["data"]


def history(t, eid=None, at=None, clock="available", mark=None):
    at = at or t.at
    if clock == "delivery":
        for m in t.all("delivery", eid):
            if m.get("key") and m["at"] <= at:
                r = t.get("revision", m["key"])
                d = project(t, r, "replay", at)
                if d:
                    yield r, d
        return
    for r in t.all("revision", eid, before=mark):
        if not r.get("available_at"):
            continue
        stamp = r["source_published_at"] if clock == "publisher" else r["available_at"]
        if not stamp or stamp > at:
            continue
        if clock == "publisher" and r["precision"] == "day" and stamp >= at[:10]:
            continue
        d = project(t, r, "api", at)
        if d:
            yield r, d


def rest(t, q, req, res, eid=None):
    f = q.filters()
    binding = q.model_dump(exclude={"cursor"})
    scope = req.url.path
    idem = req.headers.get("idempotency-key")
    require(not idem or len(idem) <= 128, 400, "invalid_idempotency_key")
    ref = hashof(canonical([scope, idem])) if idem else uid()
    retry = t.get("retry", ref) if idem else None
    if retry and retry["expires"] <= t.at:
        retry = None
    if retry:
        require(retry["params"] == q.model_dump(), 409, "idempotency_conflict")
        require(retry.get("scopes") == t.principal["scopes"], 409, "scope_changed")
        snap = retry["snapshot"]
    elif q.cursor:
        snap = decode(t, "page", binding, q.cursor)
    else:
        at = instant(q.as_of) if q.as_of else t.at
        require(at <= t.at, 422, "future_as_of")
        snap = dict(
            at=at,
            offset=0,
            mark=t.mark("revision"),
            watermark=token(t, "stream", f, t.mark("delivery")),
        )
    latest = {}
    for r, d in history(t, eid, snap["at"], q.clock, snap["mark"]):
        latest[r["event_id"]] = (r, d)
    data = [d for r, d in reversed(list(latest.values())) if matches(d, f)]
    offset = snap["offset"]
    items = data[offset : offset + q.limit]
    if eid:
        require(items)
    etag = '"' + hashof(canonical(items)) + '"'
    res.headers["ETag"] = etag
    if req.headers.get("if-none-match") == etag:
        return Response(status_code=304, headers={"ETag": etag, "X-Rest-Units": "0"})
    if retry:
        require(retry["etag"] == etag, 409, "visibility_changed")
    cursor = (
        token(t, "page", binding, {**snap, "offset": offset + q.limit})
        if offset + q.limit < len(data)
        else None
    )
    units = 0
    if items and not retry:
        require(
            settle(t, "rest", uid(), "detail" if eid else "list_page"),
            429,
            "quota_exhausted",
        )
        units = 1
        if idem:
            t.put(
                "retry",
                ref,
                dict(
                    snapshot=snap,
                    params=q.model_dump(),
                    scopes=t.principal["scopes"],
                    etag=etag,
                    expires=later(t.at, 86400),
                ),
            )
        matched = [r for r, d in reversed(list(latest.values())) if matches(d, f)]
        for r in matched[offset : offset + q.limit]:
            event = r["event_id"]
            if not t.get("seen", event):
                t.put("seen", event, "rest")
            t.put("served", r["_id"], {"at": t.at}, event)
    a = usage(t)
    res.headers["X-Rest-Units"] = str(units)
    res.headers["X-Rest-Remaining"] = str(max(0, a["rest_cap"] - a["rest"]))
    if eid:
        return items[0]
    return dict(
        items=items,
        clock=q.clock,
        as_of=snap["at"],
        gap=None if items else "unknown_or_no_match",
        cursor=cursor,
        watermark=snap["watermark"],
        is_demo=True,
    )


def stream_page(t, pos, f):
    rows = t.rows("delivery", after=pos, limit=32)
    for i, did, m in rows:
        pos = i
        outgoing = payload(t, m, "sse")
        if not outgoing:
            continue
        if "event" in outgoing and not matches(outgoing["event"], f):
            if m["reason"] != "prior_recipient":
                continue
            revision = t.get("revision", m["key"])
            visible = False
            prior = m.get("prior")
            while prior and prior != "rest":
                previous = t.get("delivery", prior)
                if not previous:
                    break
                p = payload(t, previous, "sse", previous["at"])
                if p and matches(p["event"], f):
                    visible = True
                    break
                prior = previous.get("prior")
            if not visible:
                for _, key, served in t.rows("served", revision["event_id"]):
                    if served["at"] <= m["at"] and matches(
                        project(t, t.get("revision", key), "sse", served["at"]), f
                    ):
                        visible = True
                        break
            if not visible:
                continue
        attempt(t, did, "sse", "dispatch")
        cursor = token(t, "stream", f, i)
        outgoing.update(dispatched_at=t.at, cursor=cursor)
        return pos, f"id: {cursor}\ndata: {canonical(outgoing)}\n\n"
    return pos, None
