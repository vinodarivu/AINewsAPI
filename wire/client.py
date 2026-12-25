"""Read a snapshot and continue at the matching sequence watermark."""

import json
import httpx
import time

base = "http://127.0.0.1:8765/v1"
with httpx.Client(timeout=30, trust_env=False) as c:
    cursor = None
    while True:
        try:
            if cursor is None:
                data = c.get(base + "/news?limit=10").raise_for_status().json()
                cursor = data["watermark"]
                for d in data["items"]:
                    print(d["publisher"], d["headline"])
            with c.stream(
                "GET", base + "/stream", headers={"Last-Event-ID": str(cursor)}
            ) as r:
                r.raise_for_status()
                event = "message"
                for line in r.iter_lines():
                    if line.startswith("id: "):
                        n = int(line[4:])
                    if line.startswith("event: "):
                        event = line[7:]
                    if line.startswith("data: "):
                        if event == "resync":
                            cursor = None
                            break
                        if event == "invalidate":
                            print("Remove", line[6:])
                        else:
                            d = json.loads(line[6:])
                            print(d["editorial"], d["publisher"], d["headline"])
                        cursor = n
                        event = "message"
        except httpx.HTTPError:
            time.sleep(3)
