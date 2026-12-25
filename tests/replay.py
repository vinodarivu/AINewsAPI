"""Isolated synthetic SSE workload for tests/bench.mjs only."""

import os
import tempfile
import asyncio
import time

tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
os.environ.update(WIRE_DEMO="1", WIRE_OFFLINE="1", WIRE_DATA=tmp.name)
os.environ.pop("WIRE_DB", None)
from wire.api import app
from wire.config import utc, SOURCES
from wire.engine import ingest
import uvicorn

SOURCES["rbi"].update(owner="Meridian Central Bank", publisher="MCB")
started = False


@app.post("/bench")
async def go():
    global started
    if started:
        return {}
    started = True
    start = time.perf_counter()
    for i in range(1000):
        await asyncio.sleep(max(0, start + i * 0.1 - time.perf_counter()))
        at = utc()
        await asyncio.to_thread(
            ingest,
            dict(
                headline=f"DEMO · Meridian decision {i} · policy rate reduced from 6.50% to 6.25%",
                source="rbi",
                native=str(i),
                url=f"https://example.invalid/{i}",
                source_published_at=at,
                time_precision="exact",
                raw_time=at,
                fetched_at=at,
                source_updated_at=None,
            ),
        )
    return {"elapsed": time.perf_counter() - start}


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8873, access_log=False)
