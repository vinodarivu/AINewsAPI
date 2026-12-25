"""Small synchronous SDK. Use one cursor file per application and filter."""

import json
import time
import uuid
from pathlib import Path
import httpx


class Pulsewire:
    def __init__(self, key, base="http://127.0.0.1:8787", cursor_file=None):
        self.client = httpx.Client(
            base_url=base + "/v2/",
            headers={"Authorization": "Bearer " + key},
            trust_env=False,
            timeout=20,
        )
        self.path = Path(cursor_file) if cursor_file else None
        self.cursor = self.path.read_text() if self.path and self.path.exists() else ""
        self.headers = {}
        self.seen = set()

    def request(self, path, body=None, request_id=None):
        headers = {"Idempotency-Key": request_id or uuid.uuid4().hex}
        for n in range(3):
            try:
                r = self.client.request(
                    "POST" if body is not None else "GET",
                    path,
                    json=body,
                    headers=headers,
                )
                self.headers = dict(r.headers)
                if r.status_code < 500 or n == 2 or body is not None:
                    if not r.is_success:
                        raise RuntimeError(
                            f"HTTP {r.status_code}: {r.json().get('error', 'check input')}"
                        )
                    return r.json()
            except httpx.TransportError:
                if n == 2 or body is not None:
                    raise
            time.sleep(0.2 * 2**n)

    def checkpoint(self, cur):
        if self.path:
            temp = self.path.with_suffix(".tmp")
            temp.write_text(cur)
            temp.replace(self.path)
        self.cursor = cur

    def listen(self, handle, filters="", count=None):
        delivered = 0
        for retry in range(4):
            try:
                with self.client.stream(
                    "GET",
                    "stream" + filters,
                    headers={"Last-Event-ID": self.cursor} if self.cursor else {},
                ) as r:
                    if r.status_code == 410:
                        raise RuntimeError("Resync snapshot and corrections")
                    r.raise_for_status()
                    for line in r.iter_lines():
                        if line.startswith("event: resync"):
                            raise RuntimeError("Resync snapshot and authorization")
                        if not line.startswith("data: "):
                            continue
                        msg = json.loads(line[6:])
                        did = msg["delivery_id"]
                        if did not in self.seen:
                            handle(msg)
                            self.seen.add(did)
                            delivered += 1
                        self.checkpoint(msg["cursor"])
                        if delivered == count:
                            return
            except httpx.TransportError:
                if retry == 3:
                    raise
            time.sleep(0.3 * 2**retry)
        raise RuntimeError("Stream interrupted. Resume from saved cursor")
