import asyncio
import os
import secrets
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Request, Query
from fastapi.responses import FileResponse, StreamingResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from .config import ROOT, SOURCES, KEY, utc, age, REG, DEMO
from .db import migrate, engine, run, watermark, load, story, get, dump
from .feeds import schedule
from .ops import mount
from .limits import Limits
from .engine import eligible


@asynccontextmanager
async def life(app):
    migrate()
    from .maintenance import reindex

    reindex()
    task = (
        asyncio.create_task(schedule())
        if not DEMO and not os.getenv("WIRE_OFFLINE")
        else None
    )
    yield
    if task:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)


app = FastAPI(title="Pulsewire • Market intelligence", version="1.0", lifespan=life)

app.add_middleware(Limits)
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"]
)


def auth(request: Request):
    if not KEY or not secrets.compare_digest(
        request.headers.get("authorization", "").encode(), ("Bearer " + KEY).encode()
    ):
        raise HTTPException(401, "Operator key required")


@app.exception_handler(HTTPException)
async def errors(req, exc):
    return JSONResponse(
        {"error": exc.detail, "status": exc.status_code}, status_code=exc.status_code
    )


@app.get("/health/live")
def live():
    return {"ok": True, "demo": DEMO}


@app.get("/health/ready")
def ready():
    with engine.connect() as c:
        return {"ok": True, "watermark": watermark(c)}


@app.get("/v1/sources")
def sources():
    rows = []
    for key, s in SOURCES.items():
        v = get("source", key) or {"status": "untested"}
        if not s["enabled"] or os.getenv("WIRE_OFFLINE") or DEMO:
            v["status"] = "disabled"
        elif v["status"] in ("healthy", "empty") and age(v.get("next")) > 120:
            v["status"] = "delayed"
        for field in ("verified_links", "details", "index_seen", "last_absent"):
            v.pop(field, None)
        rows.append({**s, **v})
    return {
        "items": rows,
        "gaps": REG["unavailable"],
        "as_of": utc(),
        "officials": REG["officials"],
        "flash_seconds": int(os.getenv("WIRE_FRESH", "120")),
    }


@app.get("/v1/sectors")
def sectors():
    return {"sectors": list(REG["sectors"]), "symbols": REG["symbols"]}


def public(d):
    if d["priority"] == "flash" and not eligible(d):
        d["priority"] = "bulletin"
    d.pop("fingerprint", None)
    d.pop("search", None)
    return d


def filters(d, params):
    for k in (
        "country",
        "sector",
        "source",
        "publisher",
        "evidence",
        "priority",
        "language",
        "entity",
        "symbol",
    ):
        v = params.get(k)
        if not v:
            continue
        if k in ("sector", "symbol", "entity"):
            if not any(
                v.lower() in e.lower()
                for e in d[
                    {"entity": "entities", "sector": "sectors", "symbol": "symbols"}[k]
                ]
            ):
                return False
        elif d[k] != v:
            return False
    return all(w in d["search"] for w in (params.get("q") or "").lower().split())


@app.get("/v1/news")
def news(
    q: str = "",
    country: str = "",
    sector: str = "",
    source: str = "",
    publisher: str = "",
    entity: str = "",
    symbol: str = "",
    evidence: str = "",
    priority: str = "",
    language: str = "",
    since: str = "",
    until: str = "",
    sort: str = "latest",
    cursor: str = "",
    limit: int = Query(100, ge=1, le=500),
):
    params = locals().copy()
    return snapshot(params)


def snapshot(params):
    col = "first_seen" if params.get("sort") == "arrival" else "sort_time"
    limit = params.get("limit", 100)
    after = None
    cur = params.get("cursor")
    args = {"since": params.get("since") or "", "until": params.get("until") or "z"}
    condition = (
        f"{col} between :since and :until and state not in ('merged','in review')"
    )
    for n, word in enumerate((params.get("q") or "").lower().split()[:12]):
        condition += f" and search like :w{n}"
        args[f"w{n}"] = "%" + word + "%"
    if cur:
        try:
            args["t"], args["i"] = cur.split("|")
        except ValueError:
            raise HTTPException(400, "Bad cursor")
        condition += f" and ({col}<:t or ({col}=:t and id<:i))"
    items = []
    with engine.connect() as c:
        mark = watermark(c)
        for b, t, i in run(
            c,
            f"select body,{col},id from stories where {condition} order by {col} desc,id desc",
            **args,
        ):
            d = load(b)
            if d["priority"] == "flash" and not eligible(d):
                d["priority"] = "bulletin"
            if filters(d, params):
                if len(items) == limit:
                    return {
                        "items": items,
                        "cursor": after,
                        "watermark": mark,
                        "as_of": utc(),
                    }
                items.append(public(d))
                after = t + "|" + i
    return {"items": items, "watermark": mark, "cursor": None, "as_of": utc()}


@app.get("/v1/flash")
def flash():
    return snapshot({"priority": "flash"})


@app.get("/v1/bulletins")
def bulletins(minutes: int = Query(60, ge=1, le=1440)):
    from datetime import timedelta
    from .config import now

    result = snapshot({"since": utc(now() - timedelta(minutes=minutes)), "limit": 500})
    result["items"] = [
        x
        for x in result["items"]
        if x["source_published_at"]
        and "T" in x["source_published_at"]
        and age(x["source_published_at"]) >= 0
    ]
    result["items"].sort(key=lambda x: x["priority"] == "standard")
    return result


def revisions(c, id):
    return [
        dict(
            seq=n,
            revision=v,
            kind=k,
            created=t,
            reason=r,
            actor=a,
            headline=load(b)["headline"],
            facts=load(b)["facts"],
        )
        for n, v, k, t, r, a, b in run(
            c,
            "select seq,revision,kind,created,reason,actor,body from changes where event_id=:id order by seq desc",
            id=id,
        )
    ]


@app.get("/v1/news/{id}")
def detail(id: str, request: Request):
    with engine.connect() as c:
        d = story(c, id)
        if not d:
            raise HTTPException(404, "Unknown event")
        if d["editorial"] == "in review":
            auth(request)
        if d["editorial"] == "merged":
            from fastapi.responses import RedirectResponse

            return RedirectResponse("/v1/news/" + d["merged_into"])
        d["history"] = revisions(c, id)
        d["origins"] = [
            {**load(b), "seen": s}
            for b, s in run(
                c,
                "select body,seen_at from observations where event_id=:i order by seen_at",
                i=id,
            )
        ]
        from .analysis import expand

        for (b,) in run(c, "select body from stories where state='merged'"):
            other = load(b)
            if other.get("merged_into") == id:
                d["origins"] += [
                    {**load(row), "seen": ts}
                    for row, ts in run(
                        c,
                        "select body,seen_at from observations where event_id=:i",
                        i=other["event_id"],
                    )
                ]
        d["origin_count"] = len(
            {SOURCES[x["source"]]["publisher"] for x in d["origins"]}
        )
        from .pib import earlier_decisions

        d["earlier_decisions"] = earlier_decisions(c, d)
        expand(c, d)
        return public(d)


@app.get("/v1/news/{id}/revisions")
def history(id: str, request: Request):
    result = detail(id, request)
    if not isinstance(result, dict):
        from fastapi.responses import RedirectResponse

        return RedirectResponse(result.headers["location"] + "/revisions")
    return result["history"]


@app.get("/v1/stream")
async def stream(request: Request, after: int = 0):
    try:
        pos = int(request.headers.get("last-event-id") or after)
    except ValueError:
        raise HTTPException(400, "Invalid sequence")

    async def generate(pos):
        beats = 0
        yield "retry: 2500\n\n"
        while True:
            with engine.connect() as c:
                top = watermark(c)
                rows = run(
                    c,
                    "select seq,body from changes where seq>:p order by seq limit 100",
                    p=pos,
                ).fetchall()
            if pos > top or pos < max(0, top - 5000):
                yield f"id: {top}\nevent: resync\ndata: {top}\n\n"
                pos = top
                continue
            for seq, b in rows:
                d = load(b)
                pos = seq
                if d["editorial"] in ("in review", "merged") or not filters(
                    d, request.query_params
                ):
                    yield f"id: {seq}\nevent: invalidate\ndata: {d['event_id']}\n\n"
                else:
                    d["dispatched_at"] = utc()
                    yield f"id: {seq}\ndata: {dump(public(d))}\n\n"
            if not rows:
                beats += 1
                if beats % 100 == 0:
                    yield ": heartbeat\n\n"
                await asyncio.sleep(0.12)

    return StreamingResponse(
        generate(pos),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


mount(app, auth)
if (ROOT / "dist/assets").exists():
    app.mount("/assets", StaticFiles(directory=ROOT / "dist/assets"))


@app.get("/", include_in_schema=False)
@app.get("/desk/{page}", include_in_schema=False)
def ui(page: str = "wire"):
    return FileResponse(ROOT / "dist/index.html")
