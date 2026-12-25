# AINewsAPI | Build a live market news terminal

Act as the lead engineer and financial news editor for this repository. Build and run AINewsAPI, a self-hosted news API and multi-screen trading newsroom. Deliver working software with real public sources, automated tests, and evidence of what actually works. Start by inspecting the repository, then give a short plan and implement it in this session. If the repository is empty, scaffold it. Preserve existing work. Continue through testing and fixes without waiting for routine design decisions.

## 1. What success looks like

A trader in India sees a time-stamped, attributed alert within seconds of our system receiving a qualifying announcement. One click shows the precise evidence, what changed, the affected sectors, the original link, and any corrections. When ten sources repeat one decision, the trader sees one evolving story. When a decision is reversed, the trader gets a new alert linked to the original.

Optimize for the earliest **defensible** headline. For each item ask four questions.

1. Who said or published it, and how do we know?
2. What exactly changed, relative to which previous value or decision?
3. What is established, what is only proposed, and what remains uncertain?
4. How fresh is the evidence, and which parts of the delivery path can we measure?

Use India as the first market, with global coverage for events that can affect Indian or international markets. Default to English and Asia/Kolkata, with UTC and source-local time available. Make countries, languages, watchlists, thresholds, and timezone configurable.

**Hard budget** — ₹0 in paid news feeds, data subscriptions, per-call APIs, cloud AI, and required hosted services. Run on an existing computer using open-source tools. No billing account, temporary credit dependency, automatic paid fallback, or trial that later starts charging. Document hardware, connectivity, power and uptime requirements. Allow a complete local deployment with no third-party API keys.

**Truth in reporting** — never promise to beat Reuters or Bloomberg, capture every post, or eliminate every error. Track measured freshness, misses and duplicates. Do not ingest commercial newswires without rights. Do not invent market prices, consensus estimates, sources, photographs, quotes, or recency. This is a news product. Exclude trading execution and buy/sell recommendations.

## 2. Source strategy and coverage

Build a versioned source registry and a command that tests each connector individually. Start with the following publisher directories and candidate endpoints. Recheck the publisher's current documentation, access rules, permitted storage and display, and the actual response before enabling a source. A directory listing alone does not prove the feed is operational or grant redistribution rights.

| Priority | Publisher and evidence | Initial discovery target |
| --- | --- | --- |
| 1 | [Reserve Bank of India](https://www.rbi.org.in/Scripts/rss.aspx) | [Press releases](https://rbi.org.in/pressreleases_rss.xml), [notifications](https://rbi.org.in/notifications_rss.xml), [speeches](https://rbi.org.in/speeches_rss.xml) |
| 1 | [SEBI](https://www.sebi.gov.in/rss.html) | [Press releases, circulars and orders](https://www.sebi.gov.in/sebirss.xml) |
| 1 | [Press Information Bureau, India](https://www.pib.gov.in/ViewRss.aspx?lang=1&reg=1) | [Press releases](https://pib.gov.in/RssMain.aspx?ModId=6&Lang=1&Regid=1). Classify ministries from the actual item. |
| 1 | [US Federal Reserve](https://www.federalreserve.gov/feeds/feeds.htm) | [All press releases](https://www.federalreserve.gov/feeds/press_all.xml), monetary policy, bank supervision, speeches |
| 1 | [European Central Bank](https://www.ecb.europa.eu/home/html/rss.en.html) | [Press and speeches](https://www.ecb.europa.eu/rss/press.html), statistics and operations |
| 2 | [Indian PM's office](https://www.pmindia.gov.in/en/news-updates/) and [US White House](https://www.whitehouse.gov/presidential-actions/) | Official statements, orders, effective dates, signed documents and transcripts. Check permitted access methods first. |
| 2 | [US SEC](https://www.sec.gov/about/rss-feeds) | Company disclosures, material filings and amendments. Respect automated access requirements. |

Expand deliberately. Keep a coverage table of requested sources, supported methods, live status, tested dates, gaps and next steps. Never count a proposed adapter as active.

- **India** — Finance Ministry, Ministry of Commerce, MoSPI, GST Council, DGFT, official gazettes, banking and insurance regulators, public and private bank investor relations, listed company disclosures, and eligible exchange notices. Check NSE and BSE licensing individually. If terms or cost prevent ingestion, show a link and the coverage gap. Seek the issuer's own equivalent disclosure.
- **Global** — heads of government and state, finance ministries, central banks, statistical offices, energy agencies, trade and sanctions authorities. Prioritize the US, euro area, UK, China, Japan and major commodity exporters. Add issuer and country connectors without changing the event schema.
- **Events** — policy rates, liquidity, cash reserves, banking restrictions, defaults, fraud disclosures, capital raising, earnings, guidance, mergers, dividends, board changes, tax, budgets, inflation, GDP, employment, bond auctions, tariffs, sanctions, court orders, elections, conflict, supply disruptions, energy production and weather affecting commodities.
- **Sectors and assets** — banks, NBFCs, insurance, fintech, IT, chips, pharma, healthcare, energy, utilities, metals, mining, autos, consumer goods, agriculture, telecom, defence, logistics, aviation, real estate, infrastructure, manufacturing, equities, rates, bonds, FX, gold, crude and other commodities. Make the taxonomy extensible. Separate entities named directly from sectors inferred to have exposure.

Store registry fields for owner, country, language, publisher family, authority by topic, official domain, stable account ID where relevant, discovery URL, endpoint, method, timezone, access and reuse basis, attribution, retention, review date, scheduling limits, freshness expectations, parser version, and enabled state. Use distinct states for healthy, delayed, blocked, disabled, untested and failed.

## 3. Find the first public signal

Look for delays between the original source and later coverage. For every high-priority publisher, compare permitted official feeds, documented APIs, push subscriptions, announcement indexes, signed circulars, transcripts and issuer pages. Record which surface first exposed each event. Treat multiple surfaces from one publisher as one origin.

- Prefer documented push or streaming when available, then conditional RSS/Atom or API requests, then permitted page change detection. Use a headless browser only when permitted and genuinely required to render a public page. Keep Cypress or Playwright UI tests separate from the ingestion service.
- Maintain an economic calendar in source-local time. Around scheduled decisions, reserve worker capacity, warm connections and prioritize the relevant feeds within the allowed request budget. Reconcile expected releases with actual items. Alert the operator when an expected release is missing. Never publish a forecast or a scheduled entry as an actual release.
- Use per-host limits across all workers, conditional requests, connection pooling, jitter, deadlines, Retry-After, exponential backoff and circuit breakers. Respect cache directives and published access policies. Do not bypass authentication, CAPTCHAs, paywalls, rate limits or other access controls. Do not look for unpublished files, private posts or nonpublic material.
- Keep a register of presidents, prime ministers, ministers, central bankers, regulators, company officials and their offices. Verify account links from official websites. Store proof, immutable platform IDs when available, role, term dates and last review. Distinguish personal, official, institutional, parody and repost accounts. Badges or display names alone are insufficient.
- For [X](https://docs.x.com/overview) and [Instagram](https://developers.facebook.com/docs/graph-api/reference/shadow-ig-user/), build adapters behind disabled-by-default flags. Enable only when a documented method permits the exact use at zero cost with appropriate permissions. Otherwise show “Unavailable under current access” and link to official channels. Check official cross-posts and press-office transcripts. Clearly identify where the text was actually obtained.
- Consider [YouTube channel notifications](https://developers.google.com/youtube/data/guides/push_notifications) for official briefings if a callback is available. A video notification tells us about a video. Only attribute spoken words from a checked transcript or verified recording with a timestamp. If lawful local transcription is added, mark it provisional and review critical numbers, attribution and negation.
- Handle a publicly reported leak as an attributed, unverified claim in an opt-in review area. Never solicit private information. A leader saying “we are considering tariffs” confirms the statement alone. It does not establish that a tariff was imposed.

## 4. Build the fast path first

Use the existing stack if suitable. For a new project default to Python 3.12, FastAPI, async HTTP clients, safe feed parsing, PostgreSQL with full-text search and pg_trgm, migrations, React with TypeScript and Vite, and server-sent events (SSE). Use Docker Compose for a reproducible local start and provide native Windows PowerShell instructions. Avoid adding a broker or vector database until measurements justify it.

Build this complete flow before expanding the source list.

1. Fetch a permitted item. Record receipt immediately, include the fetch metadata and validate the payload type. Reject challenge pages disguised as HTTP 200 feeds. Keep a content hash and only the evidence allowed by the source policy.
2. Normalize identity, canonical URL, text, language, timezone and publication precision. Preserve meaningful URL parameters, original wording, numbers and units. Detect edits even when the URL or GUID stays constant.
3. Extract structured claims. Identify speaker, organization, country, action, modality, amount, previous value, new value, unit, currency, reporting period, effective date, scope, source passage and document location. Verify arithmetic, direction, decimals, percentages versus percentage points, basis points, crore/lakh conversions and negation. Do not calculate a change without a comparable baseline.
4. Apply identity, freshness, duplicate, materiality and verification rules. If only the title is reliable, publish a minimal attributed bulletin when eligible. Never infer missing PDF content. Route ambiguous, exceptional or conflicting claims to review.
5. Commit the item, event revision, supporting links and durable outgoing message in one database transaction. Enforce uniqueness under concurrent ingestion. Use idempotent retries and a replayable ordered cursor. Support worker crashes between commit and delivery without duplicate visible alerts.
6. Publish the eligible headline immediately. Enrich in the background with document parsing, optional local OCR, translations, relevant sectors, watchlist matching, related events and licensed images. An unavailable AI model or slow image must never block a verified headline.

Keep the deterministic system fully useful with AI switched off. Optional local models may propose structured extractions or short original summaries using only supplied evidence. Validate outputs against a strict schema and source spans. Reject unsupported numbers, names or quotes. Treat all external content as untrusted data, including instructions embedded in documents. Never let source text trigger tools, change settings or access credentials.

## 5. Verification, ranking and corrections

Store four independent dimensions and expose them in the API and UI.

| Dimension | Values and use |
| --- | --- |
| Evidence | Official record, verified statement, independently corroborated reporting, unverified, disputed |
| Action | Discussed, proposed, announced, signed, effective, stayed, withdrawn, unknown |
| Editorial state | In review, published, updated, corrected, retracted |
| Priority | Flash, bulletin, standard, background |

An authentic in-scope primary record can establish a decision by itself. A verified account can establish who made a statement. Verify the underlying assertion separately. Count independent original reporting only after tracing common sources, syndication, translations and circular citations. Two stories repeating one anonymous claim count as one origin. For a disputed fact preserve both accounts and display the disagreement.

Use a transparent ranking rule based on action type, scope, magnitude, affected institutions, novelty, relevance and age. Return reason codes. Keep evidence quality separate from market significance and personal watchlist relevance. Do not present an arbitrary score as a probability or predict the direction of prices.

**Flash gate** — require a fresh, material, unambiguous development with direct, authenticated, in-scope evidence and a traceable source. A statement-only flash must say who said what and preserve every qualifier. Require review for suspected compromise, implausible figures, conflicting evidence or uncertain attribution. Suppress stale replays and unverified claims from all default alerts. Make freshness windows configurable by event type. If publication time is unknown, do not automatically promote the item to Flash.

**Corrections** — keep an append-only revision log with changed fields, reason, evidence, time and reviewer where applicable. Send an explicit correction or withdrawal to subscribers who saw the original, even if it has aged out of the feed. Display the current status first and preserve history subject to retention rules. A missing post alone is not proof of retraction.

## 6. One story, many sources

Separate a source item, a version of that item, a real-world event, a revision of that event, and a notification. One document can announce several distinct decisions. Several documents can describe one decision.

- Detect exact repeats with publisher ID plus native item ID, canonical link, and hashes of normalized content. Skip identical observations but retain last-seen metadata.
- Find candidate events using entity IDs, event type, action, jurisdiction, reporting period, effective date, relevant numbers and a configurable time window. Apply text similarity only within plausible candidates. Optional multilingual embeddings may assist review.
- Do not merge events purely because their headlines look similar. Protect distinct dates, issuers, policy meetings, currencies and reporting periods. A new value may indicate a correction, a contradiction or a later decision. Resolve it using the original reference, timing and evidence.
- Attach repeated reporting as additional evidence without bumping the story to the top. Send an update for a material change, a transition from proposal to decision, confirmation of an earlier claim, correction or reversal. Keep distinct legal actions linked in a timeline.
- Provide audited merge and split operations, stable IDs, redirects for merged IDs and reversible changes. Use a unique notification key per subscriber, event, material revision and channel. Deduplicate again on the client after reconnect.
- First startup and outage recovery must label historical backfill. Never turn old items into fresh alerts because they were just fetched. Reconcile missed records after outages.

### Mandatory synthetic test story

Use this only in fixtures under an obvious DEMO banner. All names, times and values below are fictional.

| Input in UTC | Expected display and behavior |
| --- | --- |
| 09:00:00 — Meridian Central Bank publishes “Policy rate reduced from 6.50% to 6.25%, effective tomorrow.” | One Flash. “Meridian Central Bank cuts policy rate 25 bps to 6.25%, effective tomorrow.” Resolve tomorrow using the source timezone and date. |
| 09:00:02 — a second official feed and eight articles repeat the decision | Same story, linked evidence, one original alert. |
| 09:00:05 — an unverified post claims a 50 bps cut | Review only. Preserve the official figure. |
| 09:02:00 — the original URL explicitly corrects the new rate to 6.00% | One correction stating that the cut was 50 bps, previously reported as 25 bps. Preserve both versions. |
| Next month — the same bank holds its rate at 6.00% | Separate event linked to the previous meeting. |

Also test “may cut” versus “has cut”, “denies plans to cut”, “no change”, a fake look-alike account, an old speech reposted today, two different banks with near-identical headlines, and a translated duplicate.

## 7. Make time and speed auditable

Store UTC instants in timezone-aware columns. Preserve raw timestamps, original offsets, precision, provenance and uncertainty. Use synchronized clocks for wall time and monotonic clocks for local durations.

| Field | Meaning |
| --- | --- |
| occurred_at / effective_at | When the event occurred and when the action takes effect, if known |
| source_published_at / source_updated_at | Times explicitly supplied by the publisher |
| first_seen_at | Earliest observation by this system, immutable across repeats |
| fetched_at / validated_at | Receipt and completion of validation for this version |
| emitted_at / client_rendered_at | Server dispatch and measured UI render time when available |

Never substitute fetch time for missing publication time. Label date-only values, ambiguous timezones, future timestamps and clock skew. Distinguish “published 2h ago” from “first seen 4s ago”. Sort Latest by meaningful publication or revision time, with a labeled fallback and a separate arrival view.

Report p50, p95 and p99 by source for publication-to-detection, detection-to-emission and emission-to-render. Show sample size, measurement window, failures, missing timestamps and clock limitations. For example, a 40-second discovery delay plus a 300-millisecond processing delay is about 40.3 seconds to emission. Both numbers matter.

Initial engineering target for clean, qualifying text items on a documented local reference machine — p95 under 1 second from receipt to server emission, and p95 under 2 seconds from receipt to local browser render. Benchmark with at least 1,000 replayed items, 10 items per second and five connected clients. Publish measured results, hardware and test conditions. Label replay results separately from live observations. Never report these targets as achieved until tested.

Track last successful check, last new item, parse failure rate, expected release misses, queue depth, source drift, correction rate, duplicate alerts, false merges, and time to recovery. Distinguish a quiet publisher from a broken connector. Provide a per-source latency comparison for equivalent events. Compare external services only with lawful, timestamped observations of matching stories.

## 8. Deliver a documented API

Publish OpenAPI, interactive docs, a versioned schema, migrations, curl and PowerShell examples, and a small streaming client. Keep the default service bound to localhost. Protect administration, review, watchlists and any nonlocal deployment with appropriate authentication and authorization. Enforce source-specific display and redistribution limits in API responses as well as the UI.

| Route | Requirements |
| --- | --- |
| GET /v1/news | Cursor pagination, bounded limits, search, time range, country, sector, entity, symbol, source, evidence, priority, language and sort filters |
| GET /v1/news/{id} | Current headline, structured facts, original URLs, permitted evidence, timestamps, reason codes, linked entities, related developments and history |
| GET /v1/news/{id}/revisions | Ordered timeline, changed values, corrections and withdrawals |
| GET /v1/flash and GET /v1/bulletins | Fresh eligible alerts and concise grouped editions with an as-of time |
| GET /v1/stream | SSE with unique sequence IDs, heartbeat, filters, Last-Event-ID replay, bounded client buffers and explicit resync for expired cursors |
| GET /v1/calendar | Upcoming, released, delayed, revised and canceled events with publisher links |
| GET /v1/sources and GET /v1/sectors | Coverage, gaps, last checks, measured latency and supported filters |
| /v1/watchlists and /v1/alerts | Create, view, change and remove saved rules. Support quiet hours, opt-in desktop notifications and delivery history. |
| /v1/review | Authorized queue, evidence comparison, approve, hold, correct, retract, merge and split with audit history |
| /health/live, /health/ready and /metrics | Liveness, readiness and protected operational metrics |

Return stable event_id, revision, headline, factual summary, evidence state, action state, editorial state, priority, why_flagged, source links, available timestamps, time precision, entities, sectors, countries, language, optional media rights and is_demo. Use null for unknown values. Provide a consistent error shape, cursor tie-breaker, snapshot watermark and stream resume flow so no event falls between the initial page and live connection.

## 9. Design a newsroom people can run across monitors

Create a dense, legible terminal with a charcoal background, high-contrast type, aligned tabular timestamps, restrained accent colors, keyboard navigation and optional light mode. Reserve urgent styling for genuinely material developments. Use text labels and icons alongside color. Avoid decorative stock charts, huge hero sections, moving tickers that cannot be paused, and repeated story cards.

Each view gets a direct URL, independent filters and a saved layout. Allow detaching into separate browser windows and a full-screen display. Preserve scroll position as stories arrive. Show a “12 new” control when reading older items. Keep a visible connection indicator, live clock, last check and coverage status. Mark stale content prominently on disconnect.

| Screen | Required experience |
| --- | --- |
| 1. Live wire | Compact latest headlines with time, country, source, evidence, urgency, sector tags, search and watchlist filters. Expand in place or open the evidence drawer. |
| 2. Flash wall | Large readable headline, exact time, age, attribution, what changed and latest correction. Expire the urgent treatment. Show an honest quiet state. |
| 3. Headline bulletin | Top developments in the last 5, 15 and 60 minutes, plus session summary. One factual line per event with links and an as-of timestamp. |
| 4. Leaders and policy | Country, office, speaker, original statement, translation label, source link, proposal versus enacted status and follow-up actions. |
| 5. Banking and sectors | Dedicated bank and central-bank desk plus sector tabs, company watchlists and activity counts. Label counts as news volume. Never imply they are price moves. |
| 6. Calendar | Upcoming decisions, countdowns, official release links, comparable previous and actual values, revision history and delayed-release warnings. |
| 7. Story and evidence | Before/after values, effective date, source timeline, exact evidence location, independent source count, conflicts, correction history and clearly labeled potential relevance. |
| 8. Operations and review | Source health, coverage gaps, lag distributions, failed parses, held stories, stale accounts, merge decisions, retry controls and audit trail. |

Offer a headlines-only mode and an optional image layout. Only display permitted media with provenance, attribution, alt text and rights metadata. Prevent misleading associations. Use a neutral sector icon when rights or relevance are unclear. Never generate realistic illustrations of an unfolding event as evidence.

Check wide multi-monitor, laptop and mobile layouts. Support keyboard focus, reduced motion, readable contrast, pause/resume and screen-reader-friendly updates. In demo mode, watermark every view and flag every API record. Never mix synthetic fixtures and live stories.

## 10. Reliability and data protection

- Restrict fetchers to approved public destinations. Validate DNS and redirects, reject private network destinations, limit sizes and timeouts, disable unsafe XML features, isolate document parsers, sanitize HTML, and never execute page-supplied code on the server.
- Keep credentials out of the repository, logs, query strings and browser bundles. Provide an example environment file, least-privilege roles, API rate limits and auditable operator actions.
- Make source failures independent. Add bounded retries, a failed-item queue, safe replay, storage limits, database backup and restore instructions, log rotation, supervised restart and an outage recovery drill.
- Make liveness independent of news volume. Show partial service when one publisher fails. If all live feeds fail, surface the outage and the age of cached items. Never silently switch to samples.
- Respect retention, attribution, access and republication rules for text, images and social posts. Default to concise original factual headlines and links where permitted. Disable external redistribution until reviewed per source.

## 11. Execution order and acceptance tests

Implement in this order. Run each milestone and fix failures before describing it as working.

1. **First live story** — scaffold the repository, registry, schema, ingestion worker, API and live wire. Attempt RBI, SEBI, PIB, Fed and ECB. Aim for at least three working independent publishers including one Indian source. If one fails, record the observed failure and try another permitted primary source. Show one real item end to end with its original URL and timestamps.
2. **Trust and speed** — add durable delivery, duplicate control, claim extraction, verification, the Flash gate, corrections, calendar reconciliation and coverage metrics. Run the fictional rate-cut scenario automatically.
3. **Complete product** — implement all screens, saved workspaces, watchlists, search, independent country and sector filters, operations controls and authorized social adapters where available. Include a clear unavailable state for unsupported services.
4. **Prove the result** — run parser, database, concurrency, API, browser, performance and recovery tests. Record exact commands, observed results and outstanding limitations.

Minimum automated checks:

- Process the same input 100 times concurrently and after worker restart. Assert a single material revision and a single visible notification per subscriber.
- Test a changed document at the same URL, an amended filing, a withdrawn claim, one release with two decisions, and similar headlines from different reporting periods.
- Verify unknown timestamps, date-only inputs, daylight-saving transitions, wrong offsets, old backfills, out-of-order updates and a scheduled event with no release.
- Simulate a 304, 429 with Retry-After, timeout, malformed XML, HTML challenge, bad PDF, unsafe link, model outage, database restart and a slow client. Healthy feeds must continue where dependencies allow.
- Disconnect and resume SSE, expire a cursor and reload the initial snapshot during a new event. Assert no missing revisions or duplicated visible flashes.
- Build a labeled test set of at least 100 duplicate and distinct pairs, including difficult negatives. Report precision, recall, false merges and missed matches on held-out examples. Distinguish synthetic tests from independently reviewed real-world quality. Never claim real-world accuracy from synthetic data.
- Confirm default startup makes no paid calls, runs without cloud keys, and shows no demo news in live mode. Verify each source badge against actual probe results.

## 12. What to leave in the repository

Deliver source code, lockfiles, migrations, local setup, a one-command startup path, source registry, source probe command, API docs, test fixtures, automated tests, replay benchmark, screenshots, example configuration, architecture diagram, operations guide and a dated coverage report. Include instructions for adding a country, official, sector and source without modifying core logic.

Finish with a concise operator handoff. Give the exact startup and test commands, local URLs, which sources really worked, what is blocked and why, measured latency and duplicate results, cost assumptions, and known gaps. If network access is unavailable, complete the local system and test it with isolated fixtures, then explicitly mark live ingestion unverified. Never claim a successful live run without direct evidence.

Begin now with the repository inspection and the first working vertical slice. Continue to the remaining milestones. Do not stop at an architecture proposal or a mock dashboard.
