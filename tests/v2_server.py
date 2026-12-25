"""Isolated loopback publisher and customer integration harness. No real publishers."""

import os
import tempfile
import time
import asyncio
import re
from pathlib import Path
import httpx
import uvicorn
from fastapi import Request
from fastapi.responses import HTMLResponse
from commercial.store import Store, utc
from commercial.api import make
from commercial.accounts import identity, simulate, verify
from commercial.intelligence import record

tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
os.environ.update(WIRE_DATA=tmp.name, WIRE_OFFLINE="1", WIRE_DEMO="1")
os.environ.pop("WIRE_DB", None)
from wire.pib import detail, index
from datetime import datetime
from zoneinfo import ZoneInfo
from wire.config import SOURCES

db = Store(Path(tmp.name) / "bench.db")
app = make(db)


@app.get("/surface/{rid}")
def surface(rid: int):
    return HTMLResponse(
        f'<a href="/PressReleasePage.aspx?PRID={rid}" title="Synthetic decision">Demo</a>'
    )


@app.get("/mock/{rid}")
def simulated(rid: int):
    posted = datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%d %b %Y %I:%M%p")
    return HTMLResponse(
        f'<h1 id="Titleh2">Fictional rail approval {rid}</h1><span id="ltrSubtitle">Total estimated capital cost is Rs. 1,550 crore</span><span id="ReleaseId">{rid}</span><div id="PrDateTime">Posted On: {posted} by PIB Delhi</div>'
    )


@app.post("/v2/test/replay")
async def replay(request: Request, n: int = 1000):
    org, _ = identity(request.cookies["pulse"])
    with db.tx(org) as t:
        verify(t, request.cookies["pulse"], "manage")
        simulate(t, "change", "Team")
    stats = []

    def publish(rid, doc, arrived, observed):
        amount = re.search(r"₹([\d,]+)", doc["headline"])[1]
        with db.tx(org) as t:
            record(
                t,
                "board:" + rid,
                "Bench" + rid,
                "approved",
                amount,
                detail_at=arrived,
                index_at=observed,
                published=doc["source_published_at"],
                precision="minute",
                raw_time=doc["raw_time"],
                timezone="Asia/Kolkata",
            )

    async with httpx.AsyncClient(trust_env=False) as client:
        start = time.perf_counter()

        async def observe(i):
            await asyncio.sleep(max(0, start + i / 10 - time.perf_counter()))
            rid = str(50000 + i)
            check = time.perf_counter()
            surface = await client.get("http://127.0.0.1:8874/surface/" + rid)
            links = index(surface.content, SOURCES["pib-ccea"])
            assert list(links) == [rid]
            observed = utc()
            at = time.perf_counter()
            r = await client.get("http://127.0.0.1:8874/mock/" + rid)
            arrived = utc()
            received = time.perf_counter()
            doc = detail(
                r.content,
                SOURCES["pib-ccea"],
                "https://example.invalid/PressReleasePage.aspx?PRID=" + rid,
                arrived,
            )
            await asyncio.to_thread(publish, rid, doc, arrived, observed)
            stats.append(
                [
                    round(1000 * (received - at), 3),
                    round(1000 * (time.perf_counter() - received), 3),
                    round(1000 * (at - check), 3),
                ]
            )

        # These are independent synthetic documents, with at most four in flight.
        # No change to the single-host budgets or ordering of the real collectors.
        async def lane(offset):
            for i in range(offset, min(1000, n), 4):
                await observe(i)

        await asyncio.gather(*(lane(i) for i in range(4)))
    return dict(samples=stats, elapsed=time.perf_counter() - start)


@app.get("/v2/test/stats")
def stats(request: Request):
    org, _ = identity(request.cookies["pulse"])
    with db.tx(org) as t:
        ack = {k: datetime.fromisoformat(v) for _, k, v in t.rows("ack")}
        details = {
            k: datetime.fromisoformat(v["detail_at"])
            for _, k, v in t.rows("revision")
            if k.startswith("Bench")
        }
        durations = sorted(
            round(1000 * (ack[k] - details[v["key"]]).total_seconds(), 2)
            for _, k, v in t.rows("delivery")
            if k in ack and v.get("key") in details
        )
        return dict(
            bench_ack_count=len(durations),
            bench_receipt_to_first_ack_ms={
                f"p{p}": durations[max(0, (len(durations) * p + 99) // 100 - 1)]
                if durations
                else None
                for p in (50, 95, 99)
            },
            acknowledged=len(t.all("ack")),
            logical=len(t.all("delivery")),
            pending=len(t.all("outbox")),
        )


@app.post("/v2/test/withdraw-rights")
def withdraw_rights(request: Request):
    from commercial.worker import revoke

    token = request.cookies["pulse"]
    org, _ = identity(token)
    with db.tx(org) as t:
        verify(t, token, "manage")
        revoke(t, "board")
    return {"is_demo": True}


@app.post("/test/end")
def stop():
    server.should_exit = True
    return {"ok": True}


if __name__ == "__main__":
    server = uvicorn.Server(
        uvicorn.Config(
            app,
            host="127.0.0.1",
            port=8874,
            access_log=False,
            proxy_headers=False,
            timeout_graceful_shutdown=2,
        )
    )
    server.run()
    db.engine.dispose()
