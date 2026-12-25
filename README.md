# Pulsewire · AINewsAPI

## Pulsewire 2.0 customer sandbox

Start with `.\sandbox.ps1` or use `.\sandbox.ps1 -Build` for first-time installation. Open [the developer console](http://127.0.0.1:8787/) and choose Rail approvals. Only fictional data and offline payment simulations are enabled. The customer process uses its own unsynced database and has no personal desk routes. The existing Windows launcher, database and eight screens remain separate.

Read the [developer guide](docs/DEVELOPERS.md), [operating and rollback guide](docs/OPERATIONS.md), [private pilot plan](docs/PILOT.md), [acceptance and benchmark report](reports/validation-v2.md) and [work record](PROGRESS-v2.md). The saved [OpenAPI description](docs/openapi-v2.json) covers the customer interface. Keep real payments, external distribution and public ingress disabled.

## Personal reader

Local market-news reader and streaming API for Windows. Open [the terminal](http://127.0.0.1:8765/), [source health](http://127.0.0.1:8765/desk/operations) or [OpenAPI](http://127.0.0.1:8765/docs). This installation is for personal reading and evidence review. Keep it bound to loopback. No news subscription, metered API, cloud model or trial is required.

## Start and stop

The tested Windows environment uses Python 3.12, Node 24, npm 11 and Edge. With the local server already running, open the terminal directly. For a new checkout open PowerShell in the project directory and run

```powershell
.\start.ps1
```

On first use the script creates a virtual environment, installs pinned Python and npm dependencies, builds the interface and starts the server. Internet access is needed for installation and live sources. For a clean reinstall or after changing dependencies or UI code use `.\start.ps1 -Build`. To read cached items without new checks use `.\start.ps1 -Offline`. Stop a foreground server with Ctrl+C. This session also supports a background server. To stop that instance only, run `.\stop.ps1`. Start only one instance per database. No sign-in startup or paid hosting was installed.

The computer needs to be awake, connected and time-synchronized. Only the worker runs when the browser is closed. No mobile push or out-of-browser notification service is active. Power, existing hardware and internet remain your own costs.

The first run generates `data/operator.key`. Use Settings → Operator access, or Operations → Unlock. In the project PowerShell window copy the private key without printing it.

```powershell
Get-Content -Raw -LiteralPath .\data\operator.key | Set-Clipboard
```

Paste it into the local unlock dialog and clear the clipboard afterward. The operator can change review status, access metrics, and manage watchlists and alert rules. Reader views require no key on this computer. The browser stores the key for the tab session. Lock via Settings. Keep `data` private including backups, logs and the key. The project is inside OneDrive. For an unsynced deployment set `WIRE_DATA` to a local private directory outside OneDrive before the first launch. Moving an existing database requires stopping the worker and copying its data directory. Rotate a key with the service stopped by renaming the key file and restarting.

## Reading the wire

Use 1–8 to switch screens, / to search, J and K to navigate, and Space to pause. Each desk has its own URL and saved filters. Use the window icon for another monitor. The source-health strip counts surfaces, including multiple feeds from a publisher. “Live” means the event stream is connected. It says nothing about the age of the newest item.

- **Live wire** shows up to 3,000 recent records with incremental display, local search, region and source filters, sector tags and bookmarks. Use the API cursor to reach older history.
- **Flash wall** prioritizes qualifying policy or major corporate decisions with direct primary evidence. New alerts require a usable publication time within `WIRE_FRESH` seconds, default 120. The wall retains recent corrections separately. Date-only items, stale discoveries, initial imports and publisher reports cannot trigger a new Flash.
- **Bulletins** group dated items into 5, 15, 60 minute and 24 hour views. Use 24 hours to inspect older releases during quiet periods.
- **Leaders & policy** distinguishes statements from policy actions. The source is the publishing office or broadcaster. A speaker's identity or the legal effect of a statement may be unknown.
- **Banking & sectors** counts news items. Tagging uses headline terms and can miss context. No prices or trade direction are inferred.
- **Calendar** reads `calendar.json`. Dates and times come from the [RBI meeting schedule](https://www.rbi.org.in/Scripts/FS_PressRelease.aspx?prid=62422), [Bank of Canada](https://www.bankofcanada.ca/2026/07/bank-canada-publishes-2027-schedule-policy-interest-rate-announcements-other-major-publications/) and [BLS CPI calendar](https://www.bls.gov/schedule/news_release/cpi.htm). The RBI item is date-only. Scheduled entries are separate from actual releases. Delayed means the reader has not found a matching release. The publisher may be on time even if coverage fails.
- **Story & evidence** shows the source link, terms, most similar headlines, extracted fields, timeline, version history and review controls. Illustrations are original decorative SVGs. No publisher photographs are copied.
- **Operations** lists checks, cooldowns, partial coverage, monitoring statistics, review and replay. Use the event ID on a full story to merge it into a second story. Split from the queue to reverse a merge. A correction requires replacement text and a reason. The original is retained. Held items leave the public wire.

## How records get here

```mermaid
flowchart LR
  R[Reviewed registry] --> F[Conditional RSS / Atom and permitted public indexes]
  F --> V[Validate origin, times and headline]
  V --> C[Classify and extract claims]
  C --> D[Deduplicate observations]
  D --> DB[(Events, revisions and alert outbox)]
  DB --> A[FastAPI and replayable SSE]
  A --> UI[React newsroom]
  DB --> M[Local related story model]
  M --> UI
  UI --> Q[Authenticated editorial actions]
  Q --> DB
```

The collector accepts publisher metadata and short headlines, stores a content digest and retains retrieval evidence. Public reports from Akashvani are labeled separately from direct government records and excluded from automatic alerts. Content of linked articles, PDFs, recordings and social posts is not automatically transcribed or verified. The original link is the authority for details. Attribution means that the configured source published the text. It cannot guarantee the underlying claim.

The normalizer keeps percent units and meaningful URL fields. It matches repeated native IDs, links and normalized same-day headlines. Explicitly separated actions can form separate events. Different wording, translations and different dates can evade matching. Human merge and split remain available. Cross-source corroboration is not inferred from the number of URLs. Revisions and alert delivery keys are committed together. An old version replay cannot normally replace a newer observed version.

Local NLP uses a TF-IDF model fit to up to 1,500 local headlines for terms and related coverage on demand. Rules extract rate changes, periods, explicit amounts, action qualifiers and relevance tags. The optional subject extractor runs only when a user-provisioned local Ollama model is configured through `WIRE_MODEL` and the operator requests extraction. It only accepts an exact source substring. No model download or external AI endpoint is required. Model availability does not affect ingestion.

## API quick start

```powershell
$base = 'http://127.0.0.1:8765'
$news = Invoke-RestMethod "$base/v1/news?country=IN&limit=10"
$news.items | Select-Object publisher,headline,source_published_at,first_seen_at,url
$id = $news.items[0].event_id
Invoke-RestMethod "$base/v1/news/$id/revisions"
Invoke-RestMethod "$base/v1/sources"
$headers = @{Authorization = 'Bearer ' + (Get-Content -Raw .\data\operator.key).Trim()}
Invoke-RestMethod "$base/metrics" -Headers $headers
curl.exe -N "$base/v1/stream?after=$($news.watermark)&country=IN"
```

Read the initial snapshot with `GET /v1/news`. Use the returned watermark when opening `/v1/stream` and send `Last-Event-ID` on reconnect. Retain one record per event ID and keep its highest revision. An `invalidate` event removes a row. A `resync` event requests a new snapshot after a gap of over 5,000 revisions or a reset. Keep filters consistent between requests. The example client `.\.venv\Scripts\python.exe -m wire.client` handles reconnection.

| Endpoint | Use |
|---|---|
| GET /v1/news | q, publisher, source, sector, country, entity, symbol, evidence, priority, language, since, until, sort, cursor, limit |
| GET /v1/news/{id} | Evidence, original publisher URL, times, revision and related terms |
| GET /v1/news/{id}/revisions | Revision history |
| GET /v1/news/{id}/subject | Optional local model extraction |
| GET /v1/flash and /v1/bulletins?minutes=60 | Fresh items and time windows |
| GET /v1/sources, /v1/sectors, /v1/calendar | Registry and coverage |
| GET or POST /v1/watchlists and /v1/alerts | Authenticated rule lists and creation. PUT or DELETE with /{id} to update or remove. |
| GET /v1/alerts/history and /v1/review | Operator delivery and audit lists |
| POST /v1/review/{id} | Require the current revision, action and reason |
| POST /v1/sources/{key}/retry | Request an eligible retry subject to source cooldowns |
| GET /health/live and /health/ready | Process and ledger checks. See /v1/sources for ingestion health. |
| GET /metrics | Operator latency samples and counts |

Times are UTC ISO strings with milliseconds or date-only values. Use UTC for range filters. `first_seen_at` is immutable. `emitted_at` records preparation of a durable revision, `dispatched_at` records SSE dispatch. The live render sample is measured after two browser animation frames for a rendered row. Ignore clock-skewed or incomplete samples. Current live validation latency is measured through outbox preparation. The replay benchmark measures actual local SSE dispatch separately.

## Configure and extend

Copy `.env.example` to `.env` for overrides. The defaults run on SQLite in WAL mode with versioned SQL migrations on startup. The optional PostgreSQL profile includes full-text and trigram indexes. For Docker, set `POSTGRES_PASSWORD` to a newly generated long hexadecimal value in `.env` and run `docker compose up --build -d` with port 8765 free. Use `docker compose exec desk cat /desk/data/operator.key` privately for that instance. Docker uses independent volumes. It does not migrate the Windows database or key. Docker and PostgreSQL were not available for runtime validation on this machine.

- Add an approved publisher in `registry.json` with publisher family, country code, IANA timezone, discovery link and fallback sector. Add a feed with publisher code, topic, HTTPS endpoint and minimum seconds between checks. Honor terms, attribution, caching, rate limits, storage and allowed display. Only use public official hosts. The parser accepts RSS/Atom by default. A new HTML layout needs a dedicated parser and fixture. Disable individual feeds with comma-separated IDs under `WIRE_DISABLE`.
- Add official institutions and evidence links in `officials`. The directory currently identifies publishing offices. Social account IDs are intentionally empty. Do not treat unverified personal handles as an official source. X, Instagram, direct PM India, SEC and exchange data are listed as gaps until access is established. No browser session scraping, paid fallback or private access is configured.
- Add new sector patterns in `sectors` and explicitly supported issuer names in `symbols`. Restart to rebuild derived tags. New country codes should also get a label and optional flag in `ui/main.tsx`. Use a single approved identifier for related feeds to avoid double-counting origins.
- To add a release, supply a unique ID, source, source-local ISO time, official URL and distinctive headline match in `calendar.json`. Set `date_only` for an event with no published hour. Set `canceled` for cancellations. Refresh schedules manually as publishers revise them.
- Native collection intervals range from 60 to 1,800 seconds, plus jitter, publisher cache lifetime and failure cooldowns. Changing the Flash window does not change polling. The database stores short records on disk and retains revision history. Monitor free space and archive old database copies to private storage. There is no automatic purge of the source ledger.
- The daily PIB RSS reader checks every 60 seconds before jitter. Separate [economic affairs](https://www.pib.gov.in/PMContents/PMContents.aspx?menuid=7&reg=3&lang=1) and [Cabinet](https://www.pib.gov.in/PMContents/PMContents.aspx?menuid=6&reg=3&lang=1) indexes check every 90 seconds. The collector saves each verified linked release immediately, prioritizes new and changed links, and rechecks cached details after 15 minutes or longer under cache and request limits. Each check takes at most six detail requests. Only identified heading, subtitle and description fields participate. Edits elsewhere can be missed. A richer detail can update an earlier RSS observation under the same release ID.
- Story age measures time since a source published or updated a record. The timeline shows first observation separately. For AIR Cabinet summaries, earlier same-day official releases with matching project terms appear as related links. This is a heuristic, not a claim that two articles are identical. A historical import is excluded from Flash even when it is the newest item in the local database.
- Product code lives in `wire` and `ui`. To edit the UI use `npm.cmd run build` then refresh the browser. The backend serves the compiled files on one origin. Restart after Python or registry edits.

## Tests and checks

```powershell
.\.venv\Scripts\python.exe -X utf8 -m unittest tests.test_desk -v
npm.cmd run build
npm.cmd run test:browser
npm.cmd run benchmark
.\.venv\Scripts\python.exe -m wire.coverage
```

The browser check uses the running Windows instance and the installed Edge browser. Set `CHANNEL=chrome` to use installed Chrome instead. The test suite and replay use their own temporary demo databases. The benchmark runs on a separate loopback port 8873 for about 100 seconds and saves `reports/replay-v2-baseline.json`, preserving the earlier `reports/replay.json`. It tests simple 50-row DOM clients with two animation frames. The first live import cannot establish steady-state publication delay. See the [validation notes](reports/validation-v2.md) and [source status counts](reports/sources-20261225-040721.json). Personal screenshots and article-level coverage files stay local.

To manually probe a permitted publisher when its cooldown has elapsed, pause the collector and run `.\.venv\Scripts\python.exe -X utf8 -m wire.feeds rbi sebi`. This reads the publisher directly and does not modify story history. A quiet feed, a blocked endpoint and an unreachable database are separate conditions. If a host returns 403, leave it disabled or let the automatic cooldown run. Do not use the probe to repeat blocked requests.

## Backup and recovery

Run `.\.venv\Scripts\python.exe -m wire.maintenance backup` for a consistent SQLite copy while serving. To verify a snapshot independently, run `.\.venv\Scripts\python.exe -m wire.verify_backup`. For recovery stop the server, keep the current database and any `-wal` and `-shm` files together under a different private directory, and copy the verified snapshot as `data/desk.db`. Start offline, check story count, source links and keys, then start normally. Use `pg_dump` and `pg_restore` for PostgreSQL.

For a recovery drill, pause connectivity or start offline. Verify that cached stories stay dated and the source panel marks disabled feeds. Reconnect and inspect coverage. The worker retries at the next eligible check and labels imports after long outages. Manual replay of a failed item is available from Operations. A source may drop old entries before recovery. Completeness cannot be reconstructed from the latest feed alone.

The Windows launcher runs in the foreground. Compose has a restart policy and size-limited logs. Startup Windows background logs go to `data/server.log` and `data/out.log` in this installation. Avoid multiple schedulers or exposing the reader on a shared network.
