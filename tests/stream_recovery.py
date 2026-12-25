"""Exercise real HTTP SSE on the isolated harness only. No tokens are persisted."""

import json
from datetime import datetime, timezone
from pathlib import Path
import httpx

base = "http://127.0.0.1:8874/v2/"


def message(lines):
    for line in lines:
        if line.startswith("data: "):
            return json.loads(line[6:])
    raise RuntimeError("stream closed without a frame")


with httpx.Client(base_url=base, trust_env=False, timeout=8) as owner:
    owner.post("sandbox", json={}).raise_for_status()
    key = owner.post("keys", json={}).raise_for_status().json()
    headers = {"Authorization": "Bearer " + key["token"]}
    with httpx.Client(
        base_url=base, headers=headers, trust_env=False, timeout=8
    ) as sdk:
        # One consumer stays idle while another reads. Both can recover by stable ID.
        with sdk.stream("GET", "stream") as idle, sdk.stream("GET", "stream") as fast:
            fast.raise_for_status()
            first = message(fast.iter_lines())
            assert first["event"]["revision"] == 2
            owner.post("sandbox/correction").raise_for_status()
            assert message(idle.iter_lines())["delivery_id"] == first["delivery_id"]
        with sdk.stream(
            "GET", "stream", headers={"Last-Event-ID": first["cursor"]}
        ) as resumed:
            lines = resumed.iter_lines()
            second = message(lines)
            assert (
                second["event"]["revision"] == 3
                and second["prior"] == first["delivery_id"]
                and not second["billable"]
            )
            owner.post("test/withdraw-rights").raise_for_status()
            removal = message(lines)
            assert removal["kind"] == "removal" and "event" not in removal
            assert sdk.get("events").json()["items"] == []
            assert sdk.get("deliveries/" + first["delivery_id"]).status_code == 404
            owner.post("keys/" + key["id"] + "/rotate").raise_for_status()
            assert message(lines)["reason"] == "authorization_changed"
            assert sdk.get("events").status_code == 401
        assert owner.get("usage").json()["push"] == 1
        report = dict(
            at=datetime.now(timezone.utc).isoformat(),
            is_demo=True,
            idle_and_fast_same_delivery=True,
            resume_revisions=[2, 3],
            after_revocation=removal["kind"],
            rotated_key_http=401,
            logical_push=1,
        )
        Path("reports/stream-recovery.json").write_text(json.dumps(report, indent=2))
        print(report)
