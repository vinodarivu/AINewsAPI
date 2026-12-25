import os
import json
import uuid
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from .config import ROOT, utc, age, SOURCES
from .db import run, load, story, write, get, put, listing, engine
from .engine import save, infer
from .analysis import extract

router = APIRouter()
schedule = json.loads((ROOT / "calendar.json").read_text())


def timed(v):
    return utc(
        datetime.fromisoformat(v["local"]).replace(
            tzinfo=ZoneInfo(SOURCES[v["source"]]["timezone"])
        )
    )


def check_release(d):
    t = timed(d)
    result = {
        **d,
        "at": t,
        "timezone": SOURCES[d["source"]]["timezone"],
        "state": "upcoming",
        "actual": None,
        "previous": None,
    }
    if d.get("canceled"):
        return {**result, "state": "canceled"}
    if age(t) > 0:
        result.update(
            state="delayed"
            if age(t) > (86400 if d.get("date_only") else 900)
            else "awaiting"
        )
        with engine.connect() as c:
            for (b,) in run(
                c,
                "select body from stories where sort_time>=:t and sort_time<:end and state not in ('merged','in review','retracted')",
                t=t,
                end=utc(datetime.fromisoformat(t) + timedelta(days=1)),
            ):
                a = load(b)
                if (
                    a["source"] == d["source"]
                    and d["match"].lower() in a["headline"].lower()
                    and a["source_published_at"]
                    and "T" in a["source_published_at"]
                ):
                    result.update(
                        state="released" if a["revision"] == 1 else "revised",
                        event_id=a["event_id"],
                        previous=a["facts"]["previous"],
                        actual=a["facts"]["current"],
                    )
                    break
    if result["state"] == "delayed" and (get("source", d["source"]) or {}).get(
        "status"
    ) in {"blocked", "failed", "delayed", "disabled"}:
        result.update(state="coverage impaired", outcome=None)
    return result


@router.get("/v1/calendar")
def calendar():
    return [check_release(d) for d in schedule]


class Rule(BaseModel):
    name: str = Field(min_length=1, max_length=75)
    q: str = Field("", max_length=120)
    sector: str = ""
    country: str = ""
    publisher: str = ""
    priority: str = ""
    quiet_start: int = Field(0, ge=0, le=23)
    quiet_end: int = Field(0, ge=0, le=23)
    timezone: str = "Asia/Kolkata"
    desktop: bool = False


class Review(BaseModel):
    action: Literal["approve", "hold", "correct", "retract", "merge", "split"]
    reason: str = Field(min_length=3, max_length=400)
    headline: str = Field("", max_length=650)
    target: str = ""
    revision: int


class Render(BaseModel):
    seq: int
    client: str = Field(max_length=48)
    ms: int = Field(ge=0, le=60000)


@router.post("/v1/render")
def render(v: Render):
    with write() as c:
        if run(c, "select 1 from changes where seq=:s", s=v.seq).first():
            run(
                c,
                "insert into renders values (:seq,:client,:ms,:t) on conflict do nothing",
                **v.model_dump(),
                t=utc(),
            )
            run(c, "delete from renders where seq < :n", n=v.seq - 5000)
    return {"ok": True}


@router.get("/v1/news/{id}/subject")
def subject(id: str):
    with engine.connect() as c:
        d = story(c, id)
        if not d or d["editorial"] == "in review":
            raise HTTPException(404, "Unavailable")
    return {"subject": extract(d["headline"]), "enabled": bool(os.getenv("WIRE_MODEL"))}


def percentiles(arr):
    a = sorted(x for x in arr if x is not None and x >= 0)
    return {
        "n": len(a),
        **{
            f"p{p}": round(a[min(len(a) - 1, int((len(a) - 1) * p / 100))], 2)
            if a
            else None
            for p in (50, 95, 99)
        },
    }


def diff(start, end):
    if not start or "T" not in start:
        return None
    return (
        datetime.fromisoformat(end) - datetime.fromisoformat(start)
    ).total_seconds() * 1000


def mount(app, auth):
    admin = APIRouter(dependencies=[Depends(auth)])

    @admin.get("/metrics")
    def metrics():
        with engine.connect() as c:
            items = [
                load(b)
                for (b,) in run(
                    c, "select body from changes order by seq desc limit 5000"
                )
            ]
            renders = {}
            for b, ms in run(
                c,
                "select changes.body,renders.ms from renders join changes on renders.seq=changes.seq",
            ):
                renders.setdefault(load(b)["source"], []).append(ms)
            counts = {
                k: run(c, "select count(*) from " + k).scalar()
                for k in ["observations", "stories", "changes", "deliveries"]
            }
        rows = {}
        for k in SOURCES:
            sample = [x for x in items if x["source"] == k]
            rows[k] = dict(
                count=len(sample),
                backfill=sum(x["backfill"] for x in sample),
                imprecise=sum(x["time_precision"] != "exact" for x in sample),
                detection_ms=percentiles(
                    [
                        diff(x["source_published_at"], x["first_seen_at"])
                        for x in sample
                        if not x["backfill"] and x["revision"] == 1
                    ]
                ),
                validation_ms=percentiles(
                    [
                        diff(x["fetched_at"], x["emitted_at"])
                        for x in sample
                        if x["revision"] == 1
                    ]
                ),
                render_ms=percentiles(renders.get(k, [])),
            )
        return {
            "counts": counts,
            "sources": rows,
            "start": items[-1]["emitted_at"] if items else None,
            "end": utc(),
            "corrections": sum(x["editorial"] == "corrected" for x in items),
        }

    @admin.get("/v1/review")
    def queue():
        with engine.connect() as c:
            held = [
                load(b)
                for (b,) in run(
                    c, "select body from stories where state in ('in review','merged')"
                )
            ]
            audit = [
                dict(event_id=e, kind=k, reason=r, time=t, headline=load(b)["headline"])
                for e, k, r, t, b in run(
                    c,
                    "select event_id,kind,reason,created,body from changes where actor='operator' order by seq desc limit 100",
                )
            ]
        return {"held": held, "audit": audit, "failed": listing("failed")}

    @admin.post("/v1/review/failed/{id}/replay")
    def replay(id: str):
        from .engine import ingest

        fail = get("failed", id)
        if not fail:
            raise HTTPException(404, "Failed item not found")
        ingest(fail["item"], True)
        with write() as c:
            run(c, "delete from settings where kind='failed' and id=:i", i=id)
        return {"ok": True}

    @admin.post("/v1/review/{id}")
    def review(id: str, v: Review):
        with write() as c:
            d = story(c, id)
            if not d:
                raise HTTPException(404, "No event")
            if v.revision != d["revision"]:
                raise HTTPException(409, "Revision changed, refresh first")
            if d["editorial"] == "merged" and v.action != "split":
                raise HTTPException(400, "Split the merge first")
            if v.action == "merge":
                target = story(c, v.target)
                if (
                    not target
                    or target["editorial"] in ("merged", "in review", "retracted")
                    or id == v.target
                ):
                    raise HTTPException(400, "Choose a published target")
                if run(
                    c,
                    "select 1 from stories where state='merged' and body like :match",
                    match='%"merged_into":"' + id + '"%',
                ).first():
                    raise HTTPException(409, "Split child stories first")
                d["merged_into"] = v.target
                d["before_merge"] = d["editorial"]
            if v.action == "split":
                if not d.pop("merged_into", None):
                    raise HTTPException(400, "No merge to reverse")
            if v.action == "correct":
                if not v.headline.strip():
                    raise HTTPException(400, "Provide corrected headline")
                d.update(
                    headline=v.headline.strip(),
                    **infer(v.headline, SOURCES[d["source"]], d["source_published_at"]),
                )
            d["editorial"] = {
                "correct": "corrected",
                "hold": "in review",
                "approve": "published",
                "retract": "retracted",
                "merge": "merged",
                "split": d.get("before_merge", "published"),
            }[v.action]
            d["priority"] = "standard"
            d["sort_time"] = utc()
            return save(c, d, v.reason, "operator")

    @admin.post("/v1/sources/{key}/retry")
    def retry(key: str):
        if key not in SOURCES or not SOURCES[key]["enabled"]:
            raise HTTPException(404, "Inactive source")
        s = get("source", key)
        if s and age(s["checked"]) < max(SOURCES[key]["interval"], s.get("wait", 0)):
            raise HTTPException(429, "Publisher cooldown still active")
        if s:
            s["next"] = utc()
            put("source", key, s)
        return {"ok": True}

    @admin.get("/v1/alerts/history")
    def deliveries():
        with engine.connect() as c:
            return [
                load(b)
                for (b,) in run(
                    c, "select body from deliveries order by created desc limit 200"
                )
            ]

    def resource(k):
        def fetch():
            return listing(k)

        def change(v: Rule, id: str):
            try:
                ZoneInfo(v.timezone)
            except Exception:
                raise HTTPException(400, "Unknown timezone")
            obj = {**v.model_dump(), "id": id}
            put(k, id, obj)
            return obj

        def create(v: Rule):
            return change(v, uuid.uuid4().hex[:12])

        def remove(id: str):
            with write() as c:
                run(c, "delete from settings where kind=:k and id=:i", k=k, i=id)
            return {"ok": True}

        for path, method, fn in [
            ("", "GET", fetch),
            ("", "POST", create),
            ("/{id}", "PUT", change),
            ("/{id}", "DELETE", remove),
        ]:
            admin.add_api_route(
                "/v1/" + k + path, fn, methods=[method], name=k + method
            )

    resource("alerts")
    resource("watchlists")
    app.include_router(admin)
    app.include_router(router)
