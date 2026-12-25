import asyncio
import os
from contextlib import asynccontextmanager
from typing import Annotated, Literal
from fastapi import FastAPI, Depends, HTTPException, Query as Params, Request, Response
from fastapi.responses import FileResponse, StreamingResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel, Field
from .store import Store, ROOT, require, uid, canonical
from .accounts import create, verify, identity, limit, usage, issue
from .worker import work, payload, drain
from .demo import seed, advance
from .gateway import Query, history, rest, stream_page, decode
from .intelligence import changes


class Signup(BaseModel):
    name: str = Field(default="Solo studio", min_length=1, max_length=60)
    desk: Literal["rail", "rates", "rules"] = "rail"


class ApplicationKey(BaseModel):
    app: str = "default"
    role: Literal["reader", "developer", "finance"] = "developer"
    scopes: list[str] = ["event.read", "push", "usage", "rules"]


def bearer(request):
    h = request.headers.get("authorization")
    return (
        h[7:]
        if h and h.startswith("Bearer ")
        else request.cookies.get("pulse", "")
        if not h
        else ""
    )


def access(scope):
    def check(request: Request, response: Response):
        token = bearer(request)
        org, _ = identity(token)
        with request.app.state.db.tx(org) as t:
            k = verify(t, token, scope)
            response.headers["X-Rate-Remaining"] = str(
                limit(t, k, request.scope["route"].path)
            )
            t.principal = k
            t.display = k["session"]
            yield t

    return Depends(check, scope="function")


read = access("event.read")
manage = access("manage")
meter = access("usage")
push = access("push")


def make(db=None, worker=True):
    @asynccontextmanager
    async def life(app):
        app.state.db = db or Store()
        task = asyncio.create_task(work(app.state.db)) if worker else None
        try:
            yield
        finally:
            if task:
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
            if not db:
                app.state.db.engine.dispose()

    slots = asyncio.Semaphore(12)
    app = FastAPI(
        title="Pulsewire • synthetic decision sandbox",
        version="2.0",
        lifespan=life,
        docs_url=None,
        redoc_url=None,
        openapi_url="/v2/openapi.json",
    )
    app.add_middleware(
        TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"]
    )

    @app.middleware("http")
    async def boundary(req, call):
        if (
            req.client
            and req.client.host not in ("127.0.0.1", "::1", "testclient")
            or req.headers.get("origin")
            not in (None, "http://" + req.headers.get("host", ""))
        ):
            return JSONResponse({"error": "local_only"}, 403)
        size = req.headers.get("content-length", "0")
        if (
            not size.isdigit()
            or int(size) > 32000
            or "transfer-encoding" in req.headers
        ):
            return JSONResponse({"error": "request_too_large"}, 413)
        async with slots:
            res = await call(req)
        res.headers["Cache-Control"] = "no-store"
        res.headers["X-Pulsewire-Mode"] = "demo"
        res.headers["Content-Security-Policy"] = (
            "default-src 'self'; object-src 'none'; frame-ancestors 'none'; style-src 'self' 'unsafe-inline'"
        )
        return res

    @app.exception_handler(HTTPException)
    async def error(request, e):
        return JSONResponse(
            dict(error=e.detail, status=e.status_code, is_demo=True),
            e.status_code,
            headers={"Retry-After": "60"} if e.status_code == 429 else {},
        )

    @app.get("/health")
    def health():
        return {"is_demo": True, "payments": False, "external_delivery": False}

    @app.post("/v2/sandbox")
    def sandbox(v: Signup, response: Response):
        org = uid()
        with app.state.db.tx(org, create=True) as t:
            owner = create(t, v.name)
            seed(t, v.desk)
        drain(app.state.db, org)
        response.set_cookie(
            "pulse",
            path="/v2",
            value=owner["token"],
            httponly=True,
            samesite="strict",
            max_age=28800,
        )
        return dict(workspace=v.name, is_demo=True)

    @app.post("/v2/session")
    def session(request: Request, response: Response):
        token = bearer(request)
        org, kid = identity(token)
        with app.state.db.tx(org) as t:
            k = t.get("key", kid)
            require(k and k["app"].startswith("member-"), 401, "member_access_required")
            verify(t, token, k["scopes"][0])
            response.set_cookie(
                "pulse",
                path="/v2",
                value=token,
                httponly=True,
                samesite="strict",
                max_age=28800,
            )
            return {"role": k["role"]}

    @app.get("/v2/me")
    def me(request: Request):
        token = bearer(request)
        org, kid = identity(token)
        with app.state.db.tx(org, read=True) as t:
            k = t.get("key", kid)
            require(k and k["scopes"], 401, "session_required")
            verify(t, token, k["scopes"][0])
            return dict(
                role=k["role"], scopes=k["scopes"], workspace=usage(t)["workspace"]
            )

    @app.post("/v2/logout")
    def logout(response: Response, request: Request):
        token = bearer(request)
        org, kid = identity(token)
        with app.state.db.tx(org) as t:
            k = t.get("key", kid)
            if k and k["session"] and not k["app"].startswith("member-"):
                verify(t, token, "manage")
                t.delete("key", kid)
        response.delete_cookie("pulse", path="/v2")
        return {"ok": True}

    @app.post("/v2/sandbox/{step}")
    def step(step: str, t=manage):
        return {"queued": bool(advance(t, step)), "is_demo": True}

    @app.post("/v2/keys")
    def newkey(v: ApplicationKey, t=manage):
        require(t.get("application", v.app))
        return issue(t, v.scopes, v.role, v.app)

    @app.get("/v2/keys")
    def keys(t=manage):
        return [
            {k: v for k, v in r.items() if k != "verifier"}
            for r in t.all("key")
            if not r["session"]
        ]

    @app.delete("/v2/keys/{kid}")
    def remove(kid: str, t=manage):
        k = t.get("key", kid)
        require(k and not k["session"])
        t.delete("key", kid)
        return {"revoked": True}

    @app.post("/v2/keys/{kid}/rotate")
    def rotate(kid: str, t=manage):
        k = t.get("key", kid)
        remove(kid, t)
        return issue(t, k["scopes"], k["role"], k["app"])

    @app.get("/v2/events")
    def events(
        q: Annotated[Query, Params()], request: Request, response: Response, t=read
    ):
        return rest(t, q, request, response)

    @app.get("/v2/events/{eid}")
    def detail(eid: str, request: Request, response: Response, as_of: str = "", t=read):
        return rest(t, Query(as_of=as_of), request, response, eid)

    @app.get("/v2/events/{eid}/changes")
    def revisions(eid: str, t=read):
        rows = [d for r, d in history(t, eid)]
        require(rows)
        return dict(items=rows, changes=changes(rows), is_demo=True)

    @app.get("/v2/projects/{pid}/timeline")
    def timeline(pid: str, t=read):
        data = [d for r, d in history(t) if pid in d.get("projects", [])]
        require(data)
        return dict(items=data, is_demo=True)

    @app.get("/v2/usage")
    def stats(t=meter):
        return usage(t)

    @app.get("/v2/usage/ledger")
    def ledger(t=meter):
        return t.all("ledger", reverse=True)

    @app.get("/v2/deliveries")
    def deliveries(as_of: str = "", t=read):
        from .gateway import instant

        at = instant(as_of) if as_of else t.at
        require(at <= t.at, 422, "future_as_of")
        return [
            d
            for m in t.all("delivery", reverse=True)
            if m["at"] <= at and (d := payload(t, m, at=at))
        ]

    @app.get("/v2/corrections")
    def corrections(t=read):
        return [d for d in deliveries(t=t) if d.get("reason") == "prior_recipient"]

    @app.get("/v2/deliveries/{did}")
    def get_delivery(did: str, t=read):
        result = payload(t, t.get("delivery", did))
        require(result)
        if not t.get("recovered", did):
            t.put("recovered", did, t.at)
        return result

    @app.post("/v2/deliveries/{did}/retry")
    def retry(did: str, t=push):
        from .worker import attempt

        get_delivery(did, t)
        attempt(t, did, "recovery", "retrieved")
        return get_delivery(did, t)

    @app.post("/v2/deliveries/{did}/ack")
    def ack(did: str, t=push):
        m = t.get("delivery", did)
        require(m)
        if "key" in m:
            from .intelligence import project

            require(project(t, t.get("revision", m["key"]), "sse", m["at"]))
        return t.get("ack", did) or t.put("ack", did, t.at)

    @app.get("/v2/stream")
    def stream(request: Request, q: Annotated[Query, Params()], t=push):
        auth = bearer(request)
        cursor = request.headers.get("last-event-id") or q.cursor
        f = q.filters()
        start = decode(t, "stream", f, cursor) if cursor else 0
        org = t.org
        from .store import later

        stream_id = uid()
        cap = {"Sandbox": 6, "Developer": 10, "Team": 30}[usage(t)["plan"]]
        t.sql(
            "delete from records where org=:o and bucket='stream' and at<:cut",
            cut=later(t.at, -45),
        )
        require(len(t.all("stream")) < cap, 429, "concurrency_limit")
        t.put("stream", stream_id, {"app": t.principal["app"]})

        def close():
            with app.state.db.tx(org) as tx:
                tx.delete("stream", stream_id)

        def next_one(pos):
            with app.state.db.tx(org, read=True) as tenant:
                verify(tenant, auth, "push")
                if tenant.mark("delivery") <= pos:
                    return pos, None
            with app.state.db.tx(org) as tenant:
                tenant.display = verify(tenant, auth, "push")["session"]
                return stream_page(tenant, pos, f)

        async def generate():
            pos = start
            yield "retry: 1500\n\n"
            idle = 0
            while True:
                try:
                    pos, msg = await asyncio.to_thread(next_one, pos)
                except HTTPException:
                    yield 'event: resync\ndata: {"is_demo":true,"reason":"authorization_changed"}\n\n'
                    return
                if msg:
                    import json
                    from .store import utc

                    header, body = msg.split("\ndata: ")
                    outgoing = json.loads(body)
                    outgoing["gateway_at"] = utc()
                    yield header + "\ndata: " + canonical(outgoing) + "\n\n"
                else:
                    idle += 1
                    if idle % 100 == 0:

                        def renew():
                            with app.state.db.tx(org) as tx:
                                tx.put("stream", stream_id, {"app": t.principal["app"]})

                        await asyncio.to_thread(renew)
                        yield ": heartbeat\n\n"
                    await asyncio.sleep(0.055)

        from starlette.background import BackgroundTask

        return StreamingResponse(
            generate(), media_type="text/event-stream", background=BackgroundTask(close)
        )

    from .operations import attach

    attach(app, access)
    root = ROOT.parent / "portal-dist"
    if root.is_dir():
        app.mount("/assets", StaticFiles(directory=root / "assets"))

        @app.get("/", include_in_schema=False)
        def portal():
            return FileResponse(root / "index.html")

    from .schema import configure

    configure(app)
    return app


app = make(worker=os.getenv("PULSE_EXTERNAL_WORKER") != "1")
