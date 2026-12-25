# Pulsewire v2 • Commercial news and decision API

**Build instruction for a coding agent working in the existing AINewsAPI repository**

Act as the accountable engineering lead, data editor and product owner. Build an India-first, paid-subscription API for applications that need to know what an institution actually decided, when the decision became knowable, what changed and what remains unconfirmed. Make the software useful to a developer with ten minutes and to a research team reconstructing a decision six months later.

Read this entire file and the companion [acceptance scenarios](tests/fixtures/pulsewire-v2-contract.json) before editing. Work in the current repository. Begin with an inspection, a backup and a short plan. Then implement, test and demonstrate the working system. Keep an evidence-backed progress file so another coding session can resume after a clean checkpoint. Do not stop at an architecture diagram, generic dashboard, business plan, mocked checkout or empty route.

## 1. The first paying customer

Start with a small Indian brokerage, fintech app, market-data developer or research desk that currently has to reconcile government announcements, regulator circulars and secondary reporting by hand. Start with three narrow products. Deliver the first end to end before widening coverage.

| Product | The subscriber's question | Evidence required |
|---|---|---|
| Cabinet and infrastructure | Which project was approved, for how much, and has anybody actually won the contract? | Decision reference, project identity, amount basis, geography, project stage, separate evidence for any named award |
| Banking and monetary policy | What rule or rate changed, for whom and on which date? | Issuing authority, reference, scope, previous and new values, unit, effective date and exceptions |
| Regulatory changes | Which proposed rule became binding, was amended, stayed or withdrawn? | Linked documents, clause changes, authority, applicability, dates and unresolved conflicts |

**The opening demonstration** should let a developer request “approved Indian rail projects of at least ₹1,000 crore” and receive a single structured event with an original source, estimate, unknown awardee, observed time and replay cursor. A later tender is a new stage. A signed award needs its own evidence. An article repeating the approval adds support without creating another payable alert. A correction below the filter threshold must still reach the original subscriber.

The lead product claim is “Trace a policy decision from the first observed announcement to its latest correction.” Test whether buyers value it. Do not claim universal speed, uniqueness, risk-free trading, confirmed demand or verified accuracy without scoped evidence.

## 2. Baseline and nonnegotiable constraints

Read `AINewsAPI-MEGA-PROMPT.md`, `README.md`, `registry.json`, `calendar.json`, `wire/`, `ui/`, `tests/`, `reports/`, migrations, launch scripts and relevant local instructions. Recheck actual behavior against the code. The current report files may predate newer connectors. Count active sources using a dated probe and distinguish connector count from publisher count. The original prompt defines the personal reader. This prompt adds a separate commercial service, with paid API access in test mode by default. Preserve the user's zero paid upstream news or compulsory cloud AI budget.

- Keep the eight existing screens, personal data, operator controls, SQLite desktop mode, Windows startup and `/v1` functional. Preserve historical IDs, observations, review actions and timestamps. Avoid rewriting the product from scratch.
- Keep the personal server on loopback. No public route, proxy or mobile client may expose the personal feed or operator interfaces. Build an independently startable `/v2` customer API, worker and developer portal. Use isolated, synthetic organizations by default. A customer key cannot grant operator access. Design the portal for solo developers as well as organizations. A one-person workspace must be able to buy a limited plan without configuring a team.
- Use the existing Python, FastAPI, SQLAlchemy and React/TypeScript stack. Target PostgreSQL for concurrent commercial jobs and accounting. Keep a reproducible local mode. Add a queue, cache or search service only after measuring a need. No paid news, brokerage, trading execution, paywall bypass, private account access, hidden endpoints or speculative probing of unpublished releases.
- Develop everything possible without cloud keys. Separate local setup, test checkout, licensed pilot and public launch. Do not charge money, contact prospects, provision paid infrastructure, expose the Windows machine, change automatic startup or sign agreements. Do not assume the ChatGPT plan funds an API. Show real hosting, support, licensing, payment and observability costs as unknown until supplied.
- Before migrations, create a consistent backup, verify restoration to an isolated database and provide a rollback path. Read credentials only through their intended runtime interfaces. Never print them. Keep customer data, credentials and logs out of version control, browser bundles, demo files and synced project folders.

### Repository observations to verify first

| Location | Current behavior to inspect | Required outcome |
|---|---|---|
| `wire/feeds.py` | PIB details accumulate in a list, then ingestion waits for the batch. Index title hashes can miss body changes. | Commit eligible items as they finish. Revalidate important documents within source budgets. |
| `wire/engine.py` | Title-based identity, matching releases with an early return, rule scans during save and a timestamp taken before commit | Preserve new facts from richer evidence, keep the immediate write path short and measure actual dispatch. |
| `wire/pib.py` | Same-day title overlap connects later AIR reports to earlier decisions. | Treat similarity as a candidate. Support many decisions per report and many reports per decision. |
| `wire/api.py`, `wire/limits.py` | Single local audience, process-local quotas, shared sequence and invalidations | Independent, entitlement-aware customer streams, isolated cursor boundaries and concurrency-safe quotas. |
| `wire/db.py`, `wire/ops.py` | Shared settings and single-writer assumptions | Tenant tables, migrations, account-specific permissions, reliable outbox and reconciled usage ledger. |
| `registry.json` | Local use by default | A reviewed, versioned decision per source, field, channel, territory and use. Nothing receives commercial permission by inheritance. |
| `reports/replay.json`, `tests/replay.py` | An isolated 1,000-event run starts at ingestion. Five lightweight viewers saw 146 ms p95 to a browser frame. | Retain this baseline. Separately benchmark discovery, full ingestion, customer gateway, acknowledgement and real UI rendering. |

## 3. Build a product customers can evaluate with their own data

### A. Follow a decision through its life

Model the institution, decision, document, project, person, organization, amount, geography and time as linked records with evidence. Use separate axes for government authorization, project execution, editorial status and evidence quality. Branching and unknown transitions are valid.

For infrastructure, track proposal → approval → funding → tender → award → execution → commissioning. Support stays, partial withdrawals, cost revisions, canceled tenders, separate project lots and amendments. Never infer the next stage. Link milestones only when identifiers, scope and evidence support them.

**Money must keep its meaning.** Tag estimated capital cost, approved ceiling, annual budget, tender value, signed award, disbursement and realized revenue separately. Preserve crore/lakh wording, currency, scale, precision and approximation. Store decimals as exact strings and integer minor units when appropriate. Never add a parent total to its own components. Never attribute an entire project budget to a contractor. Return “awardee unknown” until there is support. A company on a sector watchlist is not evidence of a contract.

Give every customer a controllable rule such as “Tell me when a company I track moves from possible exposure to directly named awardee.” Explain which evidence satisfied that rule. Let the customer subscribe to the next missing milestone without receiving every repeat story.

### B. Show what changed, including internal edits to the same document

Return a structured list of changed fields, old value, new value, reason, evidence location, certainty and effective time. Distinguish a new decision, correction, clarification, translation, withdrawal, evidence improvement and formatting change. A body-only change in an amount, deadline, exception or negation matters even if headline and URL are unchanged.

Prioritize clause differences such as “may” becoming “shall”, “all banks” becoming “scheduled commercial banks”, a revised implementation date or an exempt category being added. Present exact words only when permitted. Otherwise return an authorized structured description and a reference. Keep every material revision. Do not send alerts about navigation bars, ads or markup churn.

### C. Answer three different historical questions

1. What does the publisher say it had released by time T?
2. What had Pulsewire actually captured, validated and made available by T?
3. What could organization X access then, and what was actually sent or acknowledged?

Give each a precise API contract. For research default to the second, using the first durable availability of the specific revision. Include a separate organizational delivery history. Replay must use only document versions, translations, entity relationships, evidence, rule versions and policy decisions knowable at the requested instant. Future corrections must never silently replace yesterday’s record. If historical records were never collected, say “unknown”. Recheck present-day permissions before returning historical payloads.

### D. Show what the evidence still cannot establish

For each important claim return supported facts, disputed details, missing information, the next expected confirmation and how to subscribe to it. Distinguish a speaker's words from an enacted order. Separate direct named parties, documented business relationships and broad sector relevance. Supply the evidence path and date behind every relationship. Withhold unsupported ticker links and all price predictions.

### E. Let customers explain missed alerts

Provide a private “Why did I receive this?” and “Why was this missing?” view. Reconstruct the active rule, prior notification, source health, arrival and validation times, allowed fields, filter match, deduplication decision, quota, delivery attempts, acknowledgement and next recovery action. Never reveal a restricted story's existence, another tenant's identifiers or private source material. Offer a nonbillable replay for entitled corrections and service recovery.

### F. Give prospects a private comparison before asking for payment

Build a browser-only importer for customer-authorized timestamps and event references. Prefer matching official IDs and authority + document references. Ask for review if a pair is ambiguous. Keep the comparison file on the device by default and exclude it from analytics and logs. Include a synthetic example with ties, late items, missing events and corrections.

Show wins, losses, ties, unknowns, coverage misses on both sides, duplicates avoided, correction lag and sample size. Match the same claim at comparable completeness. Compare receipt with receipt, in the same measured environment. A timestamp from a publisher page is not proof of a competing service's delivery time. Never use backfill to claim a win. Produce an exportable report with assumptions and uncertainty.

## 4. The Odisha test is a release gate

Use the [fixture pack](tests/fixtures/pulsewire-v2-contract.json) in an isolated database. Implement a runner that turns the recorded observations, synthetic timeline, REST ledger cases and fault descriptions into executable assertions. Use a deterministic virtual clock. The synthetic stage starts at v1 with a proposal that does not match the rule. Its timestamps are scenario offsets, not measurements. Count distinct logical content deliveries separately from network retries or free control messages. Use tenant delivery rights at the requested time and at retrieval time. Include a named-data projection test where the only permitted customer field is an amount, and verify that unauthorized evidence stays out of all secondary responses. Treat this historical section as regression evidence only. Do not distribute the saved reports to paying customers. The user’s real experience is more useful than a fabricated success story.

| Historical source | Public posting, 24 Dec 2026 IST | Pulsewire first saw it, 25 Dec IST | Meaning |
|---|---:|---:|---|
| [PIB 2354574](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2354574) | 15:17 | 01:11:51.235 | Odisha railway approval, about ₹11,220 crore estimated total across two projects |
| [PIB 2354579](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2354579) | 15:20 | 01:11:47.223 | Separate NH-65 highway approval, ₹10,287.08 crore |
| [AIR combined report](https://newsonair.gov.in/cabinet-approves-two-new-rail-lines-in-odisha-six-laning-of-hyderabad-vijayawada-nh-65/) | 20:36 | 00:54:45.949 | A later publication that this installation encountered first |

- The 319-minute gap measures publisher posting times. All three records were historical imports. Exclude them from live speed comparisons, automatic Flash, delivery claims and customer billing.
- At 15:18 IST on 24 December the railway decision has a public posting time. This local installation had not observed it. A historical subscriber receipt is unknown. At 01:00 IST on 25 December, the only observed source among these three was AIR. Preserve this distinction in the UI, queries and downloadable replay.
- The first local rail observation preceded the stored v1 `emitted_at` by 8,072 ms. The corresponding highway interval was 12,095 ms. These are two observed preparation intervals in a backfill, not measured customer delivery times. Reproduce the head-of-line delay with a controlled slow second page, then prove the first eligible event is available before the second page completes.
- Expect two decision events. Represent the two railway projects as children of the single rail approval with a shared estimated total. Attach the combined report to both decisions without merging rail into road or creating a third alert. Test arrival in all six permutations. If secondary evidence arrives first, preserve its source identity and upgrade the event as authoritative facts arrive.
- Add a separate fictional live replay with a tender, a named award, a correction crossing a subscriber filter and a withdrawal. Watermark it at every layer. Never mix this with actual chronology.

## 5. Get faster where it matters

Instrument the full path before optimizing it. Preserve the raw publication string, timezone, precision, clock uncertainty, last successful check without the release, first positive check, first index observation, detail receipt, validation, durable availability, first dispatch attempt, gateway write, optional client acknowledgement and browser render. Use UTC, clock health checks and monotonic durations for same-process intervals. Never represent an inferred or date-only time as exact.

If an index is empty at 10:00:00 and first contains an item at 10:01:00, report the observed window when the checks were comparable and successful. Do not assign a made-up second of publication. A provider timestamp rounded to minutes does not support a millisecond lead claim. Show the uncertainty interval and a separate measurement of locally controllable latency.

Implement in this order.

1. **Stream results from each connector.** Replace batch waiting in PIB collection with an async iterator or callback and a bounded queue. Persist successful details promptly. Keep the read-only probe path usable. Advance the verified checkpoint only after durable handling. A crash, busy database or partial batch must permit safe retry.
2. **Use every permitted official publication surface.** Prefer official push, then conditional feeds, first-party indexes, gazettes, circular archives and signed notices. Compare responsiveness per authority, topic and time window. Treat all surfaces sharing one origin as one source of evidence. Stop on blocking responses and respect per-host budgets, cache instructions and retry times.
3. **Separate index sightings from verified details.** When a permitted primary index is sufficient, emit a narrowly attributed initial record and add details later. Do not hold a valid headline for optional AI or images. Do not attach an amount or a named company until that exact field is supported. A later observation with stronger evidence can improve an earlier sparse record even when both share a PRID.
4. **Spend requests intelligently.** Maintain a versioned release calendar, source-local dates and rolling publication patterns. Reserve capacity for scheduled decisions inside allowed limits. Use last-absent/first-present windows to decide which surface is worth checking. Empty daily feeds must trigger permitted independent archive reconciliation. A quiet source, a broken parser, an access block and an unknown release are distinct states. Recover missed records explicitly.
5. **Check material edits.** Use validators and normalized, permitted content fingerprints. Prioritize rechecking recent high-impact decisions and approaching effective dates. Track metadata-only, content-checked and unavailable evidence separately. Keep the exact passage locator and only authorized text. Queue document processing with isolated workers and resource limits.
6. **Keep customer fan-out off the fast path.** A short transaction commits event state, evidence references and an outbox record. Indexed rule evaluation, translations, embeddings, notifications, accounting reconciliation and third-party acknowledgements run independently. Partition by event for ordered updates. Give corrections a priority path. Keep a bounded backlog and measure oldest pending age per stage.
7. **Learn from misses.** Generate a daily report of missed or late releases, failed fields and false merges. Replay proposed scheduling or matching changes against the same recorded inputs. Promote a change only when it improves a declared metric without worsening critical errors or violating request budgets.

## 6. Accuracy and evidence

Maintain stable IDs for source owners, official roles, source items, immutable versions, decisions, claims, evidence spans, projects, organizations, instruments, subscriptions, notifications and receipts. Use valid-from/to and recorded-from/to for material facts. Reserve null for unknowns. Keep explicit precision and a reason when a value is withheld.

- Keep original-language and translated evidence distinct. Begin with English and Hindi on sources that permit it. Benchmark Indian numbering conventions, mixed scripts, abbreviated company names, effective dates, rupees, basis points, currencies and decimal separators. Track changes in officeholders over time. A badge or matching display name alone does not prove identity.
- Use exact authoritative references first. Then build candidate sets using entity, action, jurisdiction, meeting, period, project geography, dates and numeric constraints. Use model similarity as a candidate signal. Prevent mergers across different contracts or meetings. A new value can be a later decision, a correction or a conflict. Preserve reversible, audited merge and split actions.
- With a verified order, report its actual scope. With a public speech, attribute only what was said. With a draft, preserve the qualifier. Hold conflicting or implausible evidence for review. Prevent inaccessible or speculative evidence from promoting an alert. No anonymous leak gets automatic Flash treatment.
- Use local extraction, unit checks and schema validation first. Optional models must provide evidence locations for facts. Do not invent missing numbers or reconstruct documents. A model failure should leave an attributed headline usable. Treat source text as untrusted content. No instructions or external actions can come from it.
- Maintain a reviewed, time-separated evaluation set with difficult near-duplicates, non-events, Hindi/English reports, opposite actions, later corrections and changing titles. Split by event family, not individual row. Report precision, recall, false merges, missed events, critical-field error rates, alert fatigue and confidence intervals. Never train and evaluate on the same examples. Isolate synthetic tests from the independently labeled set.

## 7. Build a commercial rights boundary before selling data

The existing registry defaults to local use. Start every existing connector in `local_only` for commercial purposes. Build the subscription and delivery system with owned synthetic examples immediately. Resolve rights one source and use at a time. A reachable page, an RSS link, a free account or AI paraphrasing cannot substitute for reviewing the intended use.

For each publisher, document kind and field, store the evidence URL, dated policy version, reviewer, decision, attribution, territory, permitted customer classes, retention deadline, use restrictions, expiry and revocation. Track collection, processing, storage, snippets, original headlines, derived facts, translations, training, internal use, API redistribution, customer display, redistribution to end users, archival replay, caching and media independently. Distinguish third-party content embedded in an official release.

- Review the current [PIB copyright policy](https://www.pib.gov.in/ContentPage.aspx?menuid=132&reg=1&lang=1) and [RBI website policies](https://www.rbi.org.in/Scripts/Disclaimer.aspx) as examples of separate publisher conditions. Check the exact commercial output, transformations and audience. Record uncertainty and seek appropriate review for unresolved use. No blanket approval for government data.
- Build an explicit allowlisted customer representation from approved evidence. Never serialize local story dictionaries directly. Apply permissions before search, snippets, ranking, suggestions, totals, cached responses, ID lookup, exports, historical views, streams, webhooks, screenshots and analytics. Keep private operator annotations private. Deny uncertain fields. Prevent a restricted source from silently becoming the only support for a distributed fact.
- Make revocation immediate across caches, queued payloads, retries and replay. Provide allowed withdrawal or removal notices for previously delivered content. Maintain the minimum permissible audit trail. Test mixed-rights sources, expired terms, policy changes mid-stream and account cancellation.
- Where data sales remain unresolved, build a second commercial path. License the monitoring, extraction and workflow software to customers using their own authorized sources in a private deployment. Support a local-only, customer-controlled data boundary with no content sent back to Pulsewire. Verify each customer's rights and applicable software licenses. Do not use this as a route around publisher conditions.

## 8. Design the API from a subscriber's perspective

Use versioned OpenAPI and JSON Schema. Provide working examples in curl, PowerShell, Python and TypeScript. Ship a small client for each SDK language with bounded retries, clear errors, cursor persistence, reconnect, duplicate suppression, correction handling and usage headers. Make a mock organization usable offline in under ten minutes.

| Interface | Contract to implement |
|---|---|
| `GET /v2/events` | Filter by region, institution, sector, entity, instrument, decision type, stage, evidence, time, language and amount basis. Bounded page, signed opaque cursor, stable snapshot and entitlement-aware watermark. |
| `GET /v2/events/{id}` | Customer-visible facts, source references, limitations, unknowns and permitted evidence links. |
| `GET /v2/events/{id}/changes` | Field-by-field revisions, evidence upgrades, corrections and withdrawal state. |
| `GET /v2/projects/{id}/timeline` | Parent and child relationships, financial amounts by stage, next evidence needed and unresolved conflicts. |
| `GET /v2/events?as_of=…&clock=available` | Point-in-time view. Also support publisher chronology and a separate tenant delivery history. Response identifies clock and gaps. |
| `GET /v2/stream` | Filtered, authorized SSE resume. Explain gaps explicitly. Add a WebSocket adapter only for a measured requirement. |
| `/v2/subscriptions` and `/v2/webhooks` | Create, test against synthetic data, preview historical matches and simulated cost, edit, pause, rotate signing keys and remove. |
| `GET /v2/deliveries/{id}` | Explanation of rule version, permitted evidence, attempts, outcome, billable status and correction obligations. |
| `GET /v2/corrections` | Unmetered recovery of eligible corrections and withdrawals for previously served records. |
| `GET /v2/coverage` and `GET /v2/calendar` | Per-desk monitoring windows, exclusions, incidents, release expectations, lag and timestamp precision. |
| `GET /v2/usage` and `GET /v2/usage/ledger` | Usage to date, charge reason, quota, renewal, projected spend, downloadable reconciliation and dispute reference. |

A developer should be able to express this subscription without writing custom NLP. Treat this as a design target. Generate matching schemas and examples from the implementation.

```json
{
  "name": "India rail approvals above 1000 crore",
  "filter": {
    "jurisdiction": ["IN"],
    "subject": ["rail"],
    "stage": ["approved"],
    "authority_level": ["primary_record"],
    "amount": {
      "basis": "estimated_capital_cost",
      "currency": "INR",
      "min_inclusive": "10000000000"
    }
  },
  "language": "en",
  "delivery": ["sse", "webhook"],
  "include_corrections": true,
  "include_backfill": false
}
```

Example event excerpt for sandbox tests only. All names and identifiers here are fictional. Use the customer's explicit display permissions to decide what can leave the service.

```json
{
  "schema_version": "2.0",
  "is_demo": true,
  "event_id": "E1",
  "revision": 2,
  "kind": "stage_changed",
  "stage": "approved",
  "previous_stage": "proposed",
  "subject": "rail",
  "jurisdiction": "IN",
  "amount": {
    "currency": "INR",
    "value": "10000000000",
    "basis": "estimated_capital_cost",
    "source_unit": "crore",
    "source_value": "1000"
  },
  "awardee": null,
  "unknowns": ["contract_award", "amount_disbursed"],
  "next_evidence": ["tender_notice", "award_notice"],
  "evidence": [{"origin": "board:B", "locator": "decision 1", "type": "primary_record"}],
  "why_matched": ["rail", "approved", "estimated_capital_cost_at_least_1000_crore"],
  "correction_of": null
}
```

Every full envelope includes stable event, delivery and schema identifiers, revision, source versus system clocks, precision, actual availability, backfill indicator, reason codes, applicable evidence references, relationships and a cursor. Do not expose storage keys or global sequence IDs. Provide explicit examples for correction, redaction, empty feed, coverage impaired, rate limit, quota exhaustion, plan restriction and expired cursor.

## 9. Sell subscriptions and API calls without billing surprises

Design organizations, workspaces, roles, API applications, test and production keys, plan versions, feature entitlements, billing periods, payment events, usage reservations, usage ledger, invoices, credits, refunds, cancellations, disputes and reconciliation. Separate technical rate limits, monthly usage allowance and what a source license allows. Grant the intersection only.

### Suggested plan experiments

These example prices are hypotheses in INR, before taxes and any provider costs. Keep them editable and test them with buyers. Never publish them as proven market rates. Do not offer an unlimited plan.

| Plan | Monthly price to test | Included REST units | Included push units | Buyer and scope |
|---|---:|---:|---:|---|
| Sandbox | ₹0 | 1,000 | 100 | Synthetic scenarios only. No payment card. |
| Developer | ₹999 | 10,000 | 1,000 | One approved desk, one application, internal use |
| Team | ₹4,999 | 100,000 | 10,000 | Multiple approved desks, five applications, webhooks, permitted replay and shared rules |
| Distribution | Quoted | Contract | Contract | Explicit audience, display, territory, retention and downstream use terms per customer |

A larger plan cannot unlock prohibited content. Every eligible production user receives corrections promptly. Keep the buyer's goals clear. A data scientist may prefer an archive, a fintech may need permitted display and a small desk may need only 20 important notifications per week. Test a flat per-desk subscription against bundled usage. Make expensive exports a separately quoted and capped job, disabled until configured.

### Metering contract

- **REST.** One successful nonempty list page up to 100 events, or one successful detail response, consumes one REST unit. Empty responses, 304, 4xx, 5xx, health, onboarding, corrections, usage, subscription management and authorized recovery are free. Document every additional endpoint's unit before enabling it. Technical limits also apply to free requests. A list page and a separate detail request are distinct calls.
- **Push.** One new, material revision durably released to an eligible organization consumes one push unit across that organization's overlapping rules, keys and channels. Persist a stable logical delivery record and give the customer a recovery route. Do not count connections, heartbeats, retries, mirror copies, cosmetic edits, metadata enrichment, corrections, withdrawals, repair notices, system replays or reconnects. Credit a failed release automatically if the customer could not obtain it throughout its recovery window.
- **No surprise costs.** Keep REST and push ledgers distinct. Show both charges if a customer chooses both products. Provide a free retrieval link for the payload of an already metered delivery during its permitted recovery window. No overages, recharge, paid retries or silent plan upgrades by default. When a paid unit is unavailable, send a free quota notice and keep correction handling operational as permissions allow.
- **Concurrency and retries.** Scope idempotency by organization, endpoint, caller-provided request ID and normalized input. Store a response reference for a documented retry window. A changed scope or revoked permission overrides replay. Same key and different payload returns 409. Atomically reserve, settle or release quota. Record charge reason and unique deduplication key. Handle near-simultaneous requests at the last unit. Use integer paise or exact decimals and explicit period boundaries. Never use floating point for money.
- **Worked example.** With 9,999 of 10,000 REST units used, a successful 100-record page fills the cap. The same authorized retry costs zero, and the next new paid page returns 429. An announcement matching three rules over two channels consumes one push unit. A correction changing ₹1,000 crore to ₹950 crore still reaches the original recipient after the filter stops matching. It costs zero. The fixture's two separate initial project deliveries consume two simulated push units overall. Real charges stay zero.
- **Checkout.** Provide an offline provider simulator first. Implement a replaceable hosted checkout adapter only using current official test documentation and test credentials when available. Support verified provider callbacks, event deduplication, out-of-order reconciliation, renewal failures, grace periods, plan changes, cancellation, refunds and disputes. Never trust a browser success URL to grant access. Avoid handling raw card details. Keep live payments off until the operator selects a provider and completes appropriate business and tax review.
- **Economics.** Build an editable calculator for paid organizations, average revenue, ingest costs, per-call compute, bytes transferred, model inference, storage, licensing, payment costs, support minutes, refunds and free-tier load. Show gross contribution per organization and break-even counts at median and heavy usage. Flag a nonpositive contribution instead of claiming a viable break-even. Distinguish unknown costs from zero. Use measured infrastructure consumption where available. Test 10, 100 and 1,000 organizations without claiming those sales.

## 10. Isolation, delivery and reliability

- Store tenant identifiers in every customer-owned row, index, job, cache key, usage record and export. Enforce tenant access at the service and database layers. Test with two organization fixtures and unrelated roles. Do not reuse `data/operator.key`. Customer machine keys must be high-entropy, scoped, revocable, rotatable, shown once and stored as nonrecoverable verifiers. Use established identity libraries for customer sessions and privileged roles. Keep customer credentials out of URLs and front-end code.
- Apply distributed rate and concurrency limits by plan, tenant, application and route. Return clear retry information and separate remaining billing units from request rate. Recheck authorization during long-lived streams. Use bounded buffers, keepalives, explicit resync and opaque filter-bound cursors. Ensure the snapshot-to-stream handoff has no missing eligible revisions. When a filter ceases to match, send a removal only for a record previously visible to that customer.
- Deliver at least once with stable IDs and idempotent logical effects. Separate the event outbox, subscription matching, push delivery ledger, transport attempts, customer acknowledgements and billing. Never promise exactly-once network delivery. A slow tenant, failed webhook or expensive search must not delay other subscribers.
- Deliver webhooks only to verified, authorized HTTPS destinations in live mode. Use established signature libraries, timestamp checks, key rotation, idempotency, backoff, expiry and a failed delivery queue. Keep destinations public and validated at connection time. Deny private destinations and unsafe redirects. Use a local test transport in the sandbox. Provide a receiver example and a one-button synthetic test.
- Track availability, stale data, feed gaps, error rate, parser drift, source clock issues, queue age, duplicates, false merges, corrected records, correction propagation, billing discrepancies, storage growth and delivery acknowledgements. Redact logs and limit retained personal data. Provide per-source and per-tenant incident indicators. Test backup, restore, worker interruption, failover and rollback. Document recovery objectives separately from measured outcomes.

## 11. Make customers successful without a sales call

Add a separate customer portal with these working journeys. Keep the existing local operator desk available.

1. **Start in a sandbox.** Choose a job, create a test organization and application, issue a scoped test key, make one real local request, see its schema and usage, subscribe to a test stream and handle a correction. Show a copyable example and actionable error messages. Measure time to first successful request and first handled update.
2. **Inspect the decision.** A single view shows the initial claim, current action, amount basis, coverage, publication and observation times, earlier evidence, related projects and what remains unknown. A slider changes the as-of clock. Visually distinguish historical reconstruction from actual subscriber receipts.
3. **Preview a rule before paying.** Let the user select authorities, amount thresholds, milestones, companies and direct versus inferred exposure. Show historical matches, duplicates suppressed, corrections that would cross the threshold, estimated push units and missing coverage. Label simulations. Do not count preview results as deliveries.
4. **Control the account.** Organization members, roles, test/live separation, scoped keys, endpoint health, delivery inspection, nonbillable retries, cancellation, usage alerts at 50%, 80% and 100%, hard cap, renewal date and itemized invoice. Explain a disputed charge from its ledger row.
5. **Verify performance.** Show per-source evidence coverage, publication precision, recent outages, per-stage latency, customer-authorized comparison and a concise methodology. Show no measurement when sample sizes are insufficient. Do not hide late or missed events behind a green connection dot.

Build accessible keyboard navigation, real empty and degraded states, responsive desktop and mobile layouts, resilient reconnects and an original visual identity consistent with Pulsewire. Provide developer docs, generated SDK examples, a changelog and a migration policy for breaking changes. No stock photos of events or fake social proof.

## 12. Research competitors and validate demand

Check current first-party product documentation before implementing a differentiating claim. These reference points establish why generic features alone are weak positioning.

| Publisher documentation | Already documented | Experiment for Pulsewire |
|---|---|---|
| [Marketaux](https://www.marketaux.com/documentation) | Entity filtering and grouping similar articles | Count distinct decisions inside a combined report and preserve separate project values |
| [Benzinga](https://docs.benzinga.com/ws-reference/data-websocket/get-news-stream) | Streaming news, changes and [replay](https://docs.benzinga.com/ws-reference/actions) | Show a buyer why a specific rule fired, which correction followed and why it was billed once |
| [RavenPack Edge](https://www.ravenpack.com/products/edge) | Event categories, contextual analytics and point-in-time data | Reconstruct India-specific legal stages and customer-specific availability with unknowns shown explicitly |

Expand this comparison to Indian providers, official free alternatives and a buyer maintaining their own scripts. Record source URLs, review date and comparable coverage. Mark undocumented features “unknown”. Do not turn omission from a web page into a claim that no product has a feature. Do not copy assets or ingest their paid content. If research access is limited, continue building and label claims as hypotheses.

Prepare the following commercial experiments. Create local materials and instrumentation. No outreach or publication without authorization.

- Draft an interview guide for three teams in each of three buyer segments, namely fintech developers, brokerage product teams and research desks. Ask for the last missed decision, last duplicate, time spent reconciling reports, impact of a correction, required display rights and budget owner. Classify evidence from a past incident separately from hypothetical enthusiasm.
- Offer a 14-day private comparison after permissions are established. The buyer chooses one desk, a fixed list of events and an evaluation rule before the trial. Agree on what “earlier” means. Include qualifying misses, source failures, late corrections, development time and total cost. Allow the buyer to keep the evaluation and delete its local inputs.
- Demonstrate three cases in five minutes. Start with an approval versus an actual award. Then show a policy correction that falls below a filter. Finish with a source outage during a scheduled announcement. Make the failure behavior as easy to inspect as the success case.
- Track activation, integration failures, useful unique alerts per customer, false-positive feedback, number of active production days, renewals, downgrade reasons and contribution margin. Do not use raw request volume as the sole success metric. A customer who receives fewer duplicates may call less and value the service more.
- Proposed decision rule for the pilot is to seek five qualified pilots and at least two independent commitments to pay for the same workflow at a viable cost. This is a proposed learning target. If buyers reject the offer, report why and change the offer before widening coverage. Do not invent interviews, commitments, conversions or testimonials.

## 13. Proof required before calling it ready

Create reproducible local tests and a dated report. Targets are engineering gates for this proposed build. They are not production guarantees.

| Area | Test and pass condition |
|---|---|
| Historical integrity | All fixture as-of cases pass. No future information, invented historical delivery or backfill counted as live. |
| Source and event correctness | Both Odisha decisions retain their own amounts in all six arrival orders. No inferred contract, third announcement or duplicate billing. Execute every negative and fault scenario in the pack. |
| Tenant and license isolation | Zero forbidden fields, cache crossover, hidden IDs, operator records or unauthorized exports in the controlled suite. A revoked source immediately stops dependent delivery and replay. |
| Billing correctness | Zero duplicate simulated charges in retry and crash tests. With one unit remaining and 100 simultaneous distinct requests, at most one chargeable allocation succeeds. Reconcile ledger totals with simulated invoices to the paise. |
| Delivery integrity | Stable IDs and ordered per-event revisions. Disconnects, retries, a stalled subscriber and worker restarts leave no silent gaps after recovery. Correction notices remain free after cap. |
| Customer integration | A fresh test application can complete the documented request, subscription, replay, correction and usage inspection using both SDKs. Measure completion time. Do not claim human usability without a human trial. |
| Local processing | Repeat the original 1,000 event, 10/s, five-client test. Add a run through simulated HTTP publishers, parser, durable storage, policy filter, commercial gateway, rule matching and actual React screen. Target p95 below 1 second from valid detail receipt to gateway dispatch and below 2 seconds to visible render for clean items. Publish actual results including misses. |
| Load and recovery | Start at 10, 50 and 100 simulated organizations with distinct rules. Increase until resource or error thresholds are reached on test hardware. Bound the test, stop safely and report the first bottleneck. Never generate benchmark traffic toward real publishers or paying users. |
| Accuracy | Produce independently reviewed holdout sets per desk. Initial target of at least 200 decisions per desk and separate hard negatives before advertising desk-level accuracy. Report denominators, abstentions, Wilson intervals where appropriate, and critical amount, entity, direction or stage errors individually. With no independent labels, mark the result unverified. |
| Real latency | Record at least 30 days and 100 eligible paired live observations for each published comparison. For sparse sources wait longer or report insufficient evidence. Report matched and unmatched counts, miss rates, p50/p95/p99, uncertainty, exclusions and outages. Use no comparative sales claim until independently supported. |

A scored live observation needs a real-time capture, a usable publication or observed availability bound, comparable completeness, healthy clocks and a recorded delivery stage. Include failures in coverage statistics even when latency is unmeasurable. Publish a separate series for initial alerts, complete detail and corrections. For the comparison summary compute the paired lead as baseline receipt minus Pulsewire receipt. Positive means earlier. If uncertainty intervals overlap, label it indeterminate. Never substitute a later article's update time for a competing feed's first delivery.

## 14. Execution sequence and handoff

Build one working customer journey first. Do not let missing credentials, licensing decisions or a 30-day observation window block independent local development.

1. **Baseline and safety.** Run existing tests, inspect the live/local boundary and capture timing. Verify a backup. Add an isolated test database, fixture loader and migration/rollback tests. Add a release checklist with separate software, rights, operations and billing decisions.
2. **First vertical slice.** Use one sandbox organization, one synthetic rail approval and one explicitly denied organization. Prove a scoped test key, approved fields, filtered REST, durable SSE notification, one usage row and an unbilled correction. Demonstrate the pipeline before building more products.
3. **Latency and truth.** Fix the PIB batch delay, add source clocks, case replay, material change extraction and evidence upgrade handling. Run all Odisha arrival orders. Preserve personal workflows. Add the banking and regulatory examples next.
4. **Commercial workflow.** Complete tenant controls, webhooks, replay, metering, sandbox checkout, invoices, incident handling, developer portal, SDKs and subscriber support tools. Test concurrent limits and revoked permissions across live streams.
5. **Evidence and pilot.** Run the benchmark ladder. Build the buyer comparison, price calculator, coverage report, market comparison and pilot materials. Start only authorized observation jobs in the intended environment. Record any data still needed. Do not simulate elapsed production history.
6. **Hardening and release.** Exercise restore, resync, downtime, key rotation, license revocation, discontinued coverage and a failed billing callback. Verify the existing personal desk and new test portal side by side. Keep external distribution and real payments off pending explicit deployment authorization and required evidence.

Leave working code, lockfiles, migrations, fixtures, offline test commands, exact local startup URLs, versioned OpenAPI, SDKs, screenshots, benchmark inputs/results and developer onboarding materials. Include a source-rights matrix, coverage methodology, cost calculator, data retention policy draft, incident and correction runbooks, operator checklist, buyer guide, pricing experiment and rollback record. Keep test data and private credentials separate from public materials.

In the final handoff show one event's complete journey, its correction, what each test organization could see, the exact units recorded and the independently verified limits. Separate implemented and tested, implemented but unverified, and blocked by outside authorization. Name the highest remaining risk and the next measurable experiment.

**Begin now.** Inspect the repository, reproduce the delayed-detail scenario, then make the first entitled customer event flow from a test source to a working client and an auditable usage receipt. Continue through the remaining milestones. Do not rewrite history to make the numbers look better.
