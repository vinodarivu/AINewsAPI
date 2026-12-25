"""Bound API requests and block browser requests from other origins."""

import time
from collections import deque
from starlette.responses import JSONResponse


class Limits:
    def __init__(self, app):
        self.app = app
        self.recent = deque()
        self.streams = 0

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        async def reject(code, msg):
            return await JSONResponse({"status": code, "error": msg}, status_code=code)(
                scope, receive, send
            )

        hdr = dict(scope["headers"])
        origin = hdr.get(b"origin")
        if origin and origin not in (
            b"http://" + hdr.get(b"host", b""),
            b"https://" + hdr.get(b"host", b""),
        ):
            return await reject(403, "Local use only")
        size = hdr.get(b"content-length", b"0")
        if not size.isdigit() or int(size) > 32000 or b"transfer-encoding" in hdr:
            return await reject(413, "Request too large")
        if not scope["path"].startswith(("/v1/", "/metrics")):
            return await self.app(scope, receive, send)
        tick = time.monotonic()
        while self.recent and tick - self.recent[0] > 10:
            self.recent.popleft()
        stream = scope["path"] == "/v1/stream"
        if len(self.recent) >= 1500 or stream and self.streams >= 24:
            return await reject(429, "Local usage limit")
        self.recent.append(tick)
        if stream:
            self.streams += 1
        try:
            await self.app(scope, receive, send)
        finally:
            if stream:
                self.streams -= 1
