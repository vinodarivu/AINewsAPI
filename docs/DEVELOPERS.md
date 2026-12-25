# Pulsewire 2.0 · local developer guide

Use [the console](http://127.0.0.1:8787/) for **synthetic decisions only**. All commercial connectors start denied. No published service, hosted checkout, real payment, public webhook, third-party model, trade or sales contact is enabled. HTTP on loopback is for one trusted Windows user. Keep credentials private, including screenshots and PowerShell history. Use a dedicated local browser profile.

## Start

From this repository run the following in PowerShell. The first command installs pinned packages when needed and builds the separate portal. Later runs need only `./sandbox.ps1`. Ctrl+C stops a foreground service. Do not rerun setup during another database migration.

```powershell
.\sandbox.ps1 -Build
```

The default uses a local SQLite file at `%USERPROFILE%\AppData\Local\Pulsewire\sandbox\sandbox.db` with WAL and FULL synchronization. The new app never opens the personal database, operator key or v1 server. For separate processes, run `.\sandbox.ps1 -SeparateWorker` and `.\sandbox.ps1 -Worker` in two terminals. Use one worker locally. An optional PostgreSQL target accepts a dedicated `PULSE_PG` URL using the postgresql+psycopg driver. Install the optional driver from the existing Dockerfile pin, use a private database with a non-superuser, non-BYPASSRLS role and no shared v1 schema. PostgreSQL has **not** been runtime qualified on this computer. The supplied personal Compose file remains independent.

1. Choose Rail approvals, type a fictional workspace name and open the sandbox. An owner cookie grants eight hours. For return visits use Workspace → Issue access for the owner, store the code in a password manager and use Return with workspace access on the start screen. Keep this code separate from machine keys. Issuing a new code invalidates the previous one. Team test members receive time-limited access codes. No emails are sent.
2. Open Developer, select the application and role, issue a key and run a request. Copy the credential only to your own local secret manager. It is displayed once. Use Authorization headers. Access is the intersection of current workspace status, scope, historical and current source permission, field and channel. A more expensive plan cannot grant a source license.
3. Check Decision wire for E1 v2. Inspect the proposal, the approval and the source trail. The mirror provides evidence without another charge. Click Correct to ₹950 cr. E1 v3 is still delivered to prior recipients. Inspect the earlier value with the slider. A tender changes the execution stage. The signed award belongs to E2 alone. It has its own contractor and amount.
4. Try a saved rule or [example body](rail-subscription.json). Preview is free. The Team simulation enables up to five applications and the local signed webhook receiver. A failure simulation enters grace for three days. Cancellation, refund or dispute restricts data access. Billing management remains available.
5. Open Evidence lab to compare your own authorized receipts on this device. Load only JSON in the example format. Clear the tab to discard inputs. The export contains aggregate results and timing differences. There is no upload.

## Requests

Use the test key from Developer. These examples use a securely populated process environment variable. Avoid terminal transcripts. Open [the API contract](http://127.0.0.1:8787/v2/openapi.json) or the [saved OpenAPI](openapi-v2.json), [event projection schema](decision-v2.json) and [subscription schema](subscription-v2.json).

```powershell
$base='http://127.0.0.1:8787/v2'
$headers=@{Authorization="Bearer $env:PULSE_KEY"; 'Idempotency-Key'=[guid]::NewGuid().ToString()}
$filter='jurisdiction=IN&subject=rail&stage=approved&basis=estimated_capital_cost&currency=INR&min_inclusive=10000000000'
$page=Invoke-RestMethod "$base/events?$filter" -Headers $headers
$page.items
Invoke-RestMethod "$base/usage" -Headers $headers
Invoke-RestMethod "$base/subscriptions/preview" -Headers $headers -Method Post -ContentType 'application/json' -Body (Get-Content -Raw docs/rail-subscription.json)
curl.exe -N -H "Authorization: Bearer $env:PULSE_KEY" -H "Last-Event-ID: $($page.watermark)" "$base/stream?$filter"
```

```sh
curl -H "Authorization: Bearer $PULSE_KEY" 'http://127.0.0.1:8787/v2/events?stage=approved&subject=rail&min_inclusive=10000000000'
```

### Python

```python
from pathlib import Path
import os
from sdk.pulsewire import Pulsewire
p = Pulsewire(os.environ["PULSE_KEY"], cursor_file=Path.home()/".pulse-rail-cursor")
query = "?subject=rail&stage=approved&min_inclusive=10000000000"
if not p.cursor:
    snapshot = p.request("events"+query)
    print(snapshot["items"])
    p.checkpoint(snapshot["watermark"])
def handle(message):
    print(message.get("event", {}).get("kind", message.get("kind")))
    p.request("deliveries/"+message["delivery_id"]+"/ack", {})
p.listen(handle, query, 1)
print(p.request("usage"))
```

### TypeScript on Node 24

Run from a local ES module at the project root. Save cursors outside the synced project. Change the file when switching accounts or filters.

```ts
import {Pulsewire} from "./sdk/pulsewire.ts"
import fs from "node:fs"
import os from "node:os"
const file = os.homedir()+"/.pulse-rail-ts"
const client = new Pulsewire(process.env.PULSE_KEY, "http://127.0.0.1:8787",
  fs.existsSync(file) ? fs.readFileSync(file,"utf8") : "",
  value => fs.writeFileSync(file,value))
const query = "?subject=rail&stage=approved&min_inclusive=10000000000"
if (!client.cursor) {
  const page = await client.request("events"+query)
  console.log(page.items)
  client.checkpoint(page.watermark)
}
await client.listen(async message => {
  console.log(message.event?.kind ?? message.kind)
  await client.request("deliveries/"+message.delivery_id+"/ack",{})
},query,1)
console.log(await client.request("usage"))
```

See [Python integration](../tests/journey.py) and [TypeScript integration](../tests/journey.mjs) for automatic activation, correction, acknowledgement, free retrieval and inspection. The SDK retries bounded reads with the same request ID. Management mutations need explicit caller recovery. Local in-memory duplicate suppression resets on process restart. Persist each delivery ID with your application effects before acknowledgement. A reconnect can repeat network delivery.

## Meaning and limits

| Interface | Semantics |
|---|---|
| GET events, GET events/{eid} | One REST unit for each nonempty successful list page up to 100 events or successful detail. Use an idempotency key per logical request for 24 hours. Within the same workspace and path, changed input conflicts. Permission changes override retries. Empty pages, errors and 304 are free. ETag covers projected items. |
| GET events?clock=available&as_of=... | Default clock uses the first stored release timestamp for each revision, distinct from first sighting and client receipt. Aware ISO timestamps required. The release timestamp is taken in the worker transaction after ingest commits, before the release transaction commits. It is not a storage-engine commit timestamp. |
| GET events?clock=publisher | Reconstruct posting chronology from currently held publisher metadata. May use documents obtained later. Day-only times do not establish ordering within the day. Use available for point-in-time research. |
| GET events?clock=delivery and GET deliveries?as_of=... | Logical releases to this organization. Use acknowledgement and attempt fields for actual evidence of later receipt. The first route follows normal REST metering. The second is free. |
| GET events/{eid}/changes, projects/{pid}/timeline, events/{eid}/explain | Free inspection of permitted revision fields, project links and why a rule did or did not fire. Access can return 404 when rights are missing. |
| GET stream | SSE for subscribed releases and controls. Start with the snapshot watermark and identical filters. Supply Last-Event-ID on reconnect. Pages and stream positions are distinct signed, opaque references. Cursors expire after 24h. On resync discard the old cursor, reload snapshot and corrections, then reconnect. |
| GET deliveries/{id}, POST deliveries/{id}/retry or /ack, GET corrections | Free recovery within the licensed window, subject to current permission. Corrections, withdrawals, repair and control messages do not consume push. No guaranteed recovery after 24h. |
| Rules, previews, webhooks, usage, ledger, invoice, keys, accounts, coverage, calendar, feedback | Zero REST units. The sandbox never contacts external endpoints. An approved material release matching any number of rules consumes one push unit per organization. REST is independently metered. |

Application credentials cannot act as personal operators. Metered responses carry X-Rest-Units and X-Rest-Remaining. X-Rate-Remaining is a separate technical allowance. Retry-After on 429 is a technical hint. For quota_exhausted wait until renewal or explicitly simulate a different plan. No overages or automatic paid upgrades. Corrections are retrievable from the free recovery routes even at the cap.

| Example | Action |
|---|---|
| E1 revision 3, kind correction, correction_of E1.v2, amount.source_value 950 | Replace the prior 1000 estimate. Keep its evidence trail. |
| kind removal and previous delivery ID | Delete the dependent local payload. Do not attempt to infer revoked facts. |
| items [] with gap unknown_or_no_match | No entitled match. No assertion that nothing happened. |
| status coverage_impaired, outcome null | Check the incident before interpreting a missing decision. |
| HTTP 429 rate_limited or concurrency_limit | Back off with jitter or close idle streams. |
| HTTP 429 quota_exhausted | No new paid unit. Use unmetered corrections and usage. |
| HTTP 403 plan_restricted or scope_denied | Check workspace and key scope. |
| HTTP 409 idempotency_conflict or visibility_changed | Compare query inputs, scope and current rights. |
| HTTP 410 resync | Acquire a new snapshot and recover corrections. |
| HTTP 404 unavailable | No permitted result. No hidden ID or evidence supplied. |

### Receiver example

Only the local test transport is enabled. A Team workspace issues the signing key once. Verify the signed body using the same timestamped library as the simulator, enforce a five-minute window and deduplicate by delivery ID. Rotating replaces the key. Failure retries back off before entering the failed queue.

```python
from commercial.transport import receive
def handle(secret, signed_bytes, persist_once):
    d = receive(secret, signed_bytes)
    persist_once(d["delivery_id"], d)
```

## Change policy

2.0.0 local preview adds independent customer workspaces, three synthetic desks, stream, usage, receipts, rights checks, SDKs and offline settlement. Version 1 remains on port 8765. No personal identifiers or keys migrate. Additive fields may appear within v2. Consumers must handle withheld fields and new control kinds. Breaking changes require a separate major path, fixture replay, migration examples, a parallel validation window and explicit operator approval before any retirement. No production deprecation schedule exists.
