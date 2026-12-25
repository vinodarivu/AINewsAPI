# Pulsewire 2.0 · controlled validation

25 December 2026 IST. Windows 11, Intel Core 7 240H, 16 GB RAM, Python 3.12 and Node 24. This is a local engineering report. Browser recordings use installed headless Edge. Data is fictional except for personal source health and the isolated historical regression. No competitor receipt comparisons, externally verified labels or buying commitments were obtained.

## Reproduce

Use the repository as the working directory. The fixture runner does not contact publishers. Browser journeys and simulations use loopback only. Run benchmarks separately on ports 8873 and 8874. Never use an external target. The private history command writes to the unsynced sandbox folder.

```powershell
.\.venv\Scripts\python.exe -X utf8 -m tests.verify_release
.\.venv\Scripts\python.exe -X utf8 -m commercial.schema
.\.venv\Scripts\python.exe -X utf8 -m commercial.rights
.\.venv\Scripts\python.exe -X utf8 -m commercial.research
.\.venv\Scripts\python.exe -X utf8 -m tests.ladder
npm.cmd run build:portal
npm.cmd run test:portal
npm.cmd run benchmark
npm.cmd run benchmark:portal
.\.venv\Scripts\python.exe -X utf8 -m tests.personal_smoke "$env:USERPROFILE\AppData\Local\Pulsewire\backups\pre-v2-20261225-015634\restored.db"
```

## Checks and interpretation

- [Machine-readable test record](acceptance-v2.json) includes 45 passing tests with zero failures and zero skips. All ten named fixture faults run as subtests. TestClient reported a deprecation warning for its httpx integration. No paid service, live provider credentials or authority web requests were used by the fixture suite.
- Separate API cases checked a 6.50 to 6.25 percent synthetic rate cut, a draft “may” becoming binding “shall” with a scope restriction and exemption, and an E1 tender without an awardee. Application removal revoked the application's key. A Developer downgrade was denied until the extra Team app was removed. A simulated usage series at 500, 800 and 1,000 of 1,000 REST units triggered the expected thresholds. A disputed receipt was linked to the audit log. A route-specific technical limit blocked a request without billing and reset after the minute changed.
- The private text worker processed three inputs into two review versions. Formatting alone created no additional version. The changed amount, scope, exception, obligation and date were all detected in the constructed clause case. Absent or malformed authorization dates, expired approvals and mismatched sources were rejected. The offline holdout scorer rejected overlapping event families, dates and duplicate IDs, and tested abstentions, missing fields and Wilson bounds on artificial labels. No independent holdout was scored.
- The existing 13 tests passed before edits. The original slow-page barrier showed zero ingests while detail two waited, then two ingests. The revised callback exposes the first mapped demo record through the customer API before the barrier opens. The second uncommitted detail has no verified checkpoint. Another test exercises a sparse RSS item, richer detail, unchanged headline with a ₹450 to ₹405 crore edit, duplicate and subsequent conditional 304. Original event identity survives. Live PIB markup and arbitrary PDF changes are not validated by those fixtures.
- [Historical reconstruction](../commercial/research.py) imports the recorded metadata into isolated tables with reviewed mappings from the two official references and the combined AIR report. All six orders retain two decisions, two railway children sharing one estimated total, a separate highway value and no awardee. This tests configured links, not automatic discovery of novel roundups. The 319 minutes measure publisher postings. The 8,072 ms rail, 12,095 ms road and 35 ms roundup intervals end at v1 preparation. At 09:48 UTC only rail was publicly posted and none locally seen. At 19:30 only AIR had been observed. The subsequent two checks show AIR plus road, then all three. All are backfill. Historical v2 receipts are unknown.
- The fictional clock produces E1 v1 proposed, E1 v2 approved ₹1,000 crore, a mirror and repeated attempts, E1 v3 corrected ₹950 crore, E2 v1 independently awarded ₹1,250 crore, E3 suppressed at quota and E2 v2 withdrawn. Alpha receives four logical content releases with **two simulated push units** and two removal controls plus a quota control. Beta sees no content, private identifiers or charges. The timeline's historical assertions use internal reads. REST metering is exercised separately. After board revocation neither the history endpoint nor the mirror supplies board facts. The amount-only test checks search, detail, changes, evidence, project lookup, delivery history and secondary output. This is controlled regression evidence, not independent security certification.
- The REST sequence starts at 9,999 of 10,000 units. Empty and unchanged reads cost zero, the nonempty 100-item page costs one, retry costs zero, changed inputs conflict, the next request hits the hard cap and correction recovery remains free. The HTTP race sent 100 simultaneous distinct inputs with one remaining unit. One returned success and 99 returned 429. The separate transaction race also allocated exactly once. Signed offline billing events cover rejection, deduplication, old callbacks, suspension, recovery and renewal. Same-period failure credit is idempotent. All real charges are zero.
- [Portal automation](portal-test.json) tested workspace creation, correction, as-of slider, preview, rule save, key issue, REST request, Team checkout simulation, local webhook, comparison view and mobile width. See [setup](sandbox.png), [dashboard](portal.png) and [mobile](portal-mobile.png). [Python](sdk-python.json) and [TypeScript](sdk-ts.json) each use a fresh synthetic workspace, perform filtered REST and a subscribed correction, recover the release, acknowledge it and inspect usage. Each used one REST and one push unit, with zero actual paise. Timings measure automated workflows. No human usability trial occurred.
- The [organization ladder](ladder.json) completed 30, 150, 300 and 600 processing cycles respectively with 10, 50, 100 and 200 isolated organizations, distinct rules and eight worker threads. There were zero recorded errors. The maximum individual cycle reached 1,724.59 ms at 200. This is a storage, policy, allocation and frame-construction test, excluding HTTP clients, on an earlier SQLite build. It stopped at the bound. The first observed constraint was writer contention. No sustainable production capacity is claimed.
- Personal source state fluctuated. At 20:29:29 UTC on Dec 24 there were 17 healthy surfaces from 10 publishers. At 04:05:55 on Dec 25 there were 12 from six. The [saved probe](sources-20261225-040721.json) at 04:07:16 counted 11 healthy surfaces from seven publishers out of 22 surfaces and 13 publishers. One was empty, six failed, four blocked. The snapshot includes 200 historical records out of 201. It contains no live v2 latency sample. Status reflects the original running process. The updated desk passed an offline eight-screen check on a temporary copy of the restored snapshot. Both services were later restarted for the [local deployment](../PROGRESS-v2.md).
- The personal constructed pair set still yielded 55 true matches, 60 true negatives, zero false positives and five missed matches. Independent accuracy per desk, including Hindi, is unverified. The synthetic suite has no statistical claim over unseen documents.

## Latency history

The [original baseline](replay.json) remains unchanged. Its [repeat](replay-v2-baseline.json) delivered 1,000 unique items to each lightweight viewer in 99.91 seconds, with 136 ms dispatch and 148 ms render p95. The following customer experiments are more expensive. Early and later runs differ in instrumentation and load. Do not combine their percentiles.

| Run | Unique render markers | Dispatch p95 | Render p95 | Observation |
|---|---:|---:|---:|---|
| [First](gateway-first.json) | 749 / 5,000 | 7,512 ms | 8,196 ms | Only surviving samples measured. Counters under-reported during delayed rendering. |
| [Second](gateway-second.json) | 5,000 / 5,000 | 1,622 ms | 1,647 ms | Independent contexts, row-specific frame marker and reduced coverage work. Missed dispatch gate. |
| [Third](gateway-third.json) | 5,000 / 5,000 | 220 ms | 248 ms | Queued SQLite writers before connection checkout. Synthetic detail-only requests took 99.92 seconds. |
| [Serial index plus detail](gateway-serial-index.json) | 5,000 / 5,000 | 532 ms | 562 ms | Full 1,000 first acks. Producer took 146.20 s, below requested throughput. |
| [Bounded concurrent index and detail](gateway-1000.json) | 5,000 / 5,000 | 529 ms | 557 ms | 1,000 events in 99.964 s, 1,000 first acknowledgements and zero reported errors. |

The gateway timestamp is taken before yielding a frame to ASGI. DOM times are captured at the second animation frame after rendering a mounted row. Neither measurement is a wire-level packet trace or proof of human visibility. Acknowledgements are the first received per organization, not five separately billed messages. Same-host wall time is used for process boundaries and monotonic timing for publisher and parsing intervals. Publishing clocks in the simulator are fictional. The simulated index request duration excludes real-world polling intervals. All benchmark customer data belongs to one organization, with a separate ladder testing multiple organizations.

### Full local replay on 25 December at 04:18 UTC

At a scheduled ten items per second, up to four concurrent synthetic tasks fetched a loopback index and detail, parsed the release, wrote to durable SQLite, matched rules, checked policy and delivered via the gateway to five React browser contexts. Each rendered all 1,000 distinct rows. The initial approval is excluded from the timing sample. Including it, there were 1,001 logical deliveries, 1,001 acknowledgements and zero pending. These samples met both local processing targets. They do not measure external publisher availability, human reaction time or sustained service capacity.

| Interval in ms | p50 | p95 | p99 |
|---|---:|---:|---:|
| Synthetic index check | 11.824 | 18.601 | 30.417 |
| Synthetic detail request | 10.044 | 17.821 | 24.338 |
| Parse through transaction completion | 48.354 | 116.455 | 134.167 |
| Valid detail receipt to dispatch | 205 | 529 | 652 |
| Valid detail receipt to render marker | 235 | 557 | 681 |
| Valid detail receipt to first organization acknowledgement | 243.85 | 609.51 | 732.12 |

The [separate loopback SSE check](stream-recovery.json) observed the same logical ID on idle and fast clients. Disconnect and resume recovered revisions 2 and 3. Revocation yielded a removal, and the previous key returned HTTP 401 after rotation. Exactly one simulated push unit was recorded. The example is too small to establish behavior under prolonged network backpressure.

Run `node tests/finance.mjs` to check price and threshold parsing across the JavaScript safe-integer boundary, sub-paise costs, whole-number counts, explicit unknowns and a loss-making heavy-use case. Arithmetic retains exact integer ratios until display. The illustrative scenario uses ₹9 per GB and ten bytes per call. It has no customer or infrastructure pricing evidence.

Run `node tests/comparison.mjs` to exercise separate series, excluded clocks, clock uncertainty, ambiguous row references and both sample-size and elapsed-time gates. The dates and eligibility flags in this test are constructed inputs. No elapsed production history was generated. The [latest automated portal run](portal-test.json) at 04:30 UTC reached the first rendered decision in 574 ms and the corrected decision in 846 ms from the initial button click. Python reached its first response in 925 ms and completed in 1,071 ms. TypeScript took 221 ms and 429 ms respectively. These are single examples using a fresh workspace on the same host. The large replay preceded the final calculator and private comparison edits. The latter changes were tested with the ordinary browser journey and focused arithmetic tests.

## Release decision

Keep the customer sandbox local and synthetic. The [work record](../PROGRESS-v2.md) lists remaining implementation and qualification gaps. These controlled checks do not show that every requirement in the master specification is fulfilled. The [source inventory](source-rights.json) denies all existing publisher uses commercially. Neither real-money billing nor external delivery is authorized or enabled.
