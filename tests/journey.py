import tempfile
import time
import json
from pathlib import Path
import httpx
from sdk.pulsewire import Pulsewire

base = "http://127.0.0.1:8874"
with (
    tempfile.TemporaryDirectory() as tmp,
    httpx.Client(base_url=base + "/v2/", trust_env=False) as owner,
):
    start = time.perf_counter()
    owner.post("sandbox", json={}).raise_for_status()
    token = owner.post("keys", json={}).json()["token"]
    p = Pulsewire(token, base, Path(tmp) / "cursor")
    q = "?subject=rail&stage=approved&min_inclusive=10000000000"
    page = p.request("events" + q)
    assert page["items"][0]["amount"]["source_value"] == "1000"
    first = time.perf_counter() - start
    p.request("subscriptions", dict(name="Overlap", filter=dict(subject=["rail"])))
    p.checkpoint(page["watermark"])
    owner.post("sandbox/correction").raise_for_status()
    messages = []
    p.listen(messages.append, q, 1)
    m = messages[0]
    assert m["event"]["amount"]["source_value"] == "950" and not m["billable"]
    assert p.request("deliveries/" + m["delivery_id"])["event"] == m["event"]
    assert p.request("corrections")[0]["delivery_id"] == m["delivery_id"]
    p.request("deliveries/" + m["delivery_id"] + "/ack", {})
    a = p.request("usage")
    assert a["rest"] == a["push"] == 1 and not a["actual_paise"]
    assert p.path.read_text() == m["cursor"]
    result = dict(
        automated=True,
        language="Python",
        first_ms=round(first * 1000),
        complete_ms=round((time.perf_counter() - start) * 1000),
        push=a["push"],
        rest=a["rest"],
    )
    print(result)
    Path("reports/sdk-python.json").write_text(json.dumps(result, indent=2))
    p.client.close()
