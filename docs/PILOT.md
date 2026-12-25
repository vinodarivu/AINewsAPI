# Pulsewire · private evaluation plan

Prepared 25 December 2026 IST. These are proposed experiments. No pilots, interviews, commitments, sales, testimonials, market share, independently reviewed accuracy or comparative speed are recorded.

## Product and rights review

The question for buyers is whether tracing the decision, evidence, revisions and charge together saves enough reconciliation work. Differences below are research questions. No inference is made about undocumented capabilities, prices or comparative performance.

| First-party reference checked | Comparable capability | Question for a buyer |
|---|---|---|
| [Marketaux](https://www.marketaux.com/documentation) | News filtering by entity, market and industry | When a report combines two approvals, how often must someone separate them manually? |
| [Benzinga](https://docs.benzinga.com/ws-reference/actions) | Streaming changes and bounded replay | Does the desk need a per-rule receipt explaining a correction and its billing? |
| [RavenPack Edge](https://www.ravenpack.com/products/edge) | Entity and event analytics | Does separating publisher time, local capture and organization delivery improve an India-specific research workflow? |
| [Global Datafeeds](https://docs.globaldatafeeds.in/getcorporateannouncements-2211779m0) | Corporate filings, announcement categories and attachments | Is tracing a Cabinet authorization to a separately evidenced award useful alongside company disclosures? |
| [Indian API](https://dev.indianapi.in/) | Company information, recent news and exchange announcements | How frequently do bank rules require scope and effective-date reconstruction? |
| [PIB releases](https://www.pib.gov.in/ViewRss.aspx?lang=1&reg=1), [RBI RSS](https://www.rbi.org.in/Scripts/rss.aspx), [SEBI RSS](https://www.sebi.gov.in/rss.html) | Public first-party discovery for personal review | What does maintaining the buyer's own script cost in time, repairs and review? |
| Buyer-managed scripts | Buyer-specific scope, latency, maintenance and permissions unknown | Reconstruct the last miss from their authorized logs. Include outages and manual effort. |

The master [PIB page](https://www.pib.gov.in/ContentPage.aspx?menuid=132&reg=1&lang=1) did not expose the substantive text in the retrieved view. A [regional PIB copyright page](https://www.pib.gov.in/ContentPage.aspx?lang=1&menuid=754&reg=24) describes attribution, accuracy, context and third-party exceptions. [RBI website policies](https://www.rbi.org.in/Scripts/Disclaimer.aspx) address unmodified reproduction, attribution, third-party exceptions and separate linking conditions. Neither check amounts to approval of the precise transformed fields, links, feeds, audience or archival uses planned here. Keep both denied commercially. Check individual documents and obtain a qualified review of collection, automation, transformations, retention, territory, customer display, access links and downstream distribution. Use [the matrix](../reports/source-rights.json) as an engineering inventory. A blank reviewer or missing term is unresolved.

## Interviews

Recruit only with explicit permission. Plan three independent fintech developers, three brokerage product teams and three research desks. Ask for past incidents before demonstrating the service. Record an incident date, source, workflow, lost time, measured cost and evidence separately from opinions and a hypothetical purchase. Never request licensed text, trade secrets or customer credentials.

- Walk through the last missed decision. Which signal was available, and when did someone first receive it?
- Show the last duplicate and the manual reconciliation steps. How many people and minutes did they involve?
- Which correction mattered most? Who needed to know after the original fell out of scope?
- Which source, territory, storage and display rights are essential? Is a private software installation acceptable?
- For fintech teams ask about integration errors and downstream screens. For brokerages ask about internal versus client-facing use. For researchers ask for a reconstruction they could not reproduce.
- Who owns the budget? What did the last comparable solution cost? What specific evidence would justify a paid pilot?
- Record objections, alternatives chosen and explicit commitments separately. Leave missing responses unknown.

## Five-minute demo

1. Spend two minutes on E1. Compare its proposal and approval, the shared estimate, mirror and unknown contractor. Show the distinct signature on E2 with Award E2. Never assign E1 funding to E2.
2. In the next two minutes return to E1. Show Correct to ₹950 cr and the rule preview with the ₹1,000 crore threshold. Inspect revision history, original recipient, recovery, ledger row and unchanged push count.
3. In the last minute select Bank outage, then Evidence lab and Calendar via the API. Show impaired coverage and an unknown outcome. Ask what action the buyer takes when the primary feed fails.

## Fourteen-day comparison design

Do not start until permissions and access are recorded. Pre-register one desk, authorities, exact claims and completeness, fixed event list, validation reviewer, comparison environment, clock checks, uncertainty intervals and exclusions. Agree whether a qualifying win requires a lead larger than clock uncertainty. Capture receipt timestamps on the same machine. Use official references and require manual review for ambiguous groups. Include ties, missed events on both sides, duplicates, incorrect merges, complete-detail delays, correction lag and outages. Backfill cannot win. Positive paired lead is baseline receipt minus Pulsewire receipt. Count overlapping uncertainty as indeterminate. Report p50/p95/p99 on comparable samples with denominators and unmatched reasons. Preserve separate series for initial, complete and corrected notifications.

The buyer imports authorized JSON in Evidence lab, exports the aggregate report and clears the local inputs. Record engineering hours, support time and total cost. A 14-day pilot is too short for a sales latency claim. Require at least 30 days, 100 eligible live pairs per comparison and independent review. For accuracy reserve at least 200 independently labeled decisions per desk plus separate difficult negatives, languages and time periods. Split by event family. Report abstentions, critical-field errors, precision, recall, false merges, fatigue and 95% Wilson intervals where appropriate. No independent set has been supplied.

### Receipt comparison file

Use the Evidence lab example JSON for the column names. Each side provides an official ID or a shared authority and reference, claim, environment, completeness (such as initial or detail), correction flag, clock set to receipt, timestamp with zone and a nonnegative errorMs bound. Authority and reference take precedence when present. Use the same identifiers on both sides. Use a distinct document version or claim per revision. Compare the listed input row numbers for ambiguous matches, document the first receipt selection and re-import after review. The browser groups each correction separately from the initial claim. Missing, unhealthy, invalid or backfilled samples cannot produce a win.

For live evidence both records must explicitly set live, clockHealthy, availabilityBound and deliveryRecorded to true and backfill to false. Only set those flags with supporting logs. A series displays nearest-rank p50, p95 and p99 once 100 qualifying pairs span at least 30 days. Lower and upper clock bounds subtract and add the sum of each pair's timing errors before quantile calculation. Those bounds measure clock uncertainty only. They are not statistical confidence intervals. The browser cannot verify the source of the inputs. A qualified reviewer must check sample selection, exclusions, gaps, outages, clock health and representativeness before any publication. Exported reports contain comparison group names, row numbers and timing differences. Keep them private.

### Independent holdout scoring

Use `python -m commercial.score INPUT OUTPUT` outside synced storage with a new output filename. Supply an authorized JSON file with a development cutoff day, all development event families and one case per unique adjudicated decision or negative. The example illustrates the shape with an invented label.

```json
{
  "cutoff": "2029-06-01",
  "development_families": ["fictional-A"],
  "cases": [{
    "id": "one", "family": "fictional-B", "day": "2030-02-01",
    "desk": "infrastructure", "language": "en",
    "decision": true, "hard_negative": false, "false_merge": false,
    "prediction": "alert", "alerts": 1,
    "expected": {"stage": "approved", "entity": null, "amount": "10000000000"},
    "predicted": {"stage": "approved", "entity": null, "amount": "10000000000"}
  }]
}
```

Supported desks are infrastructure, banking and regulation. Predictions are alert, reject or abstain. Only alerts may have positive counts. Independently adjudicate false merges. Compare canonical strings for amount, entity, direction, stage, scope and effective_at. Use the same currency, basis and units on both sides. Omit unscored fields. Explicit null labels mean unknown, so naming an unsupported company counts as a wrong prediction. The scorer rejects duplicate IDs, cases before or on the cutoff, and family overlap with development. It reports abstentions and counts missed positive abstentions against recall. Excess notifications include false positives and repeats. It reports per-desk and per-language counts with 95% Wilson intervals for proportions. Correlated families can make intervals optimistic. This tool cannot certify reviewer independence, completeness or usable accuracy. It always marks independent accuracy unverified.

## Price and cost experiment

Test flat per-desk pricing against a capped usage bundle. Hypotheses before tax are ₹0 for synthetic Sandbox, ₹999 for Developer, ₹4,999 for Team and separately quoted Distribution. Distribution, quoted exports and live use remain disabled. No overages. The portal calculator accepts explicit monthly INR assumptions and shows median and heavy loads at 10, 100 and 1,000 organizations. Fixed costs include ingest, hosting, observability, licensing, storage and free-tier costs. Subtract allocated compute, bytes, inference, payment fees, support and refunds from revenue per organization. Divide fixed costs by positive contribution and round up. Leave unsupplied costs unknown. Scenario counts are not sales forecasts.

Local signals include request completion, delivery IDs, acknowledgements, incident flags, ledger disputes and test billing events. Use /v2/feedback to log activation, integration_failure, useful, false_positive, downgrade or dispute with an optional ledger receipt. Keep an independent pilot log outside the repository for unique useful decisions, production days, renewals, documented downgrade reasons, actual contribution and rights changes. Record zero production days until an authorized pilot starts. Seek five qualified pilots and two independent commitments for the same workflow at viable contribution. This is a proposed decision rule. If rejected, document why and retest the workflow before increasing coverage.
