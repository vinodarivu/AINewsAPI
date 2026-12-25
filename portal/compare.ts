export type Row = Record<string, any>;
function summarize(
  rows: { lead: number; error: number; time: number; live: boolean }[],
) {
  const verified = rows.filter((r) => r.live);
  const times = verified.map((r) => r.time);
  const spanDays = times.length
    ? (Math.max(...times) - Math.min(...times)) / 86400000
    : 0;
  const quantiles = (values: number[]) => {
    values.sort((a, b) => a - b);
    return [0.5, 0.95, 0.99].map(
      (q) => values[Math.ceil(q * values.length) - 1],
    );
  };
  // Keep uncertain pairs in the latency distribution. Excluding overlaps
  // would bias the estimate toward large absolute leads.
  const eligible = verified.length >= 100 && spanDays >= 30;
  return {
    pairs: rows.length,
    qualifying: verified.length,
    spanDays,
    indeterminate: rows.filter(
      (r) => r.error > 0 && Math.abs(r.lead) <= r.error,
    ).length,
    leadMs: eligible ? quantiles(verified.map((r) => r.lead)) : null,
    lowerMs: eligible ? quantiles(verified.map((r) => r.lead - r.error)) : null,
    upperMs: eligible ? quantiles(verified.map((r) => r.lead + r.error)) : null,
  };
}
export function report(rows: Row[]) {
  if (!Array.isArray(rows) || rows.length > 10000)
    throw Error("Use a JSON array with up to 10,000 rows");
  const groups = new Map<string, Map<string, Row[]>>();
  const series = new Map<string, Parameters<typeof summarize>[0]>();
  const ambiguousRows: number[][] = [];
  const excludedRows: number[] = [];
  let unknown = 0,
    duplicates = 0,
    review = 0,
    wins = 0,
    losses = 0,
    ties = 0,
    pulseMiss = 0,
    baselineMiss = 0;
  const leads: number[] = [],
    correctionLag: number[] = [];
  for (const [index, r] of rows.entries()) {
    if (
      !r ||
      r.backfill ||
      ![r.environment, r.claim, r.completeness].every(
        (x) => typeof x === "string" && x.trim(),
      ) ||
      r.clockHealthy === false ||
      !["baseline", "pulse"].includes(r.side) ||
      !(
        (typeof r.id === "string" && r.id.trim()) ||
        [r.authority, r.reference].every(
          (x) => typeof x === "string" && x.trim(),
        )
      ) ||
      (r.correction !== undefined && typeof r.correction !== "boolean") ||
      typeof r.at !== "string" ||
      r.clock !== "receipt" ||
      !Number.isFinite(Date.parse(r.at)) ||
      !/(Z|[+-]\d\d:\d\d)$/.test(r.at) ||
      !Number.isFinite(r.errorMs) ||
      r.errorMs < 0
    ) {
      excludedRows.push(index + 1);
      unknown++;
      continue;
    }
    const k = JSON.stringify([
      [r.authority, r.reference].every((x) => typeof x === "string" && x.trim())
        ? [r.authority, r.reference]
        : r.id,
      r.claim,
      r.completeness,
      r.environment,
      r.correction === true,
    ]);
    if (!groups.has(k)) groups.set(k, new Map());
    const pair = groups.get(k)!,
      records = pair.get(r.side) || [];
    if (records.some((x) => x.at === r.at)) duplicates++;
    else records.push({ ...r, inputRow: index + 1 });
    pair.set(r.side, records);
  }
  for (const pair of groups.values()) {
    const p = pair.get("pulse") || [],
      b = pair.get("baseline") || [];
    if (p.length > 1 || b.length > 1) {
      ambiguousRows.push([...p, ...b].map((r) => r.inputRow));
      review++;
      continue;
    }
    if (!p.length) {
      pulseMiss++;
      continue;
    }
    if (!b.length) {
      baselineMiss++;
      continue;
    }
    const lead = Date.parse(b[0].at) - Date.parse(p[0].at);
    const uncertainty = p[0].errorMs + b[0].errorMs;
    const group = JSON.stringify([
      p[0].environment,
      p[0].claim,
      p[0].completeness,
      p[0].correction ? "correction" : "initial",
    ]);
    if (!series.has(group)) series.set(group, []);
    series.get(group)!.push({
      lead,
      error: uncertainty,
      time: Date.parse(p[0].at),
      live: [p[0], b[0]].every(
        (r) =>
          r.live === true &&
          r.clockHealthy === true &&
          r.availabilityBound === true &&
          r.deliveryRecorded === true &&
          r.backfill === false,
      ),
    });
    if (lead === 0 && !uncertainty) ties++;
    else if (Math.abs(lead) <= uncertainty) {
      unknown++;
      continue;
    } else if (lead > 0) wins++;
    else losses++;
    leads.push(lead);
    if (p[0].correction) correctionLag.push(-lead);
  }
  leads.sort((a, b) => a - b);
  return {
    rows: rows.length,
    matched: leads.length,
    wins,
    losses,
    ties,
    unknown,
    review,
    pulseMiss,
    baselineMiss,
    duplicates,
    ambiguousRows,
    excludedRows,
    series: Array.from(series, ([key, pairs]) => ({
      group: JSON.parse(key),
      ...summarize(pairs),
    })),
    correctionLag,
    pairedLeadMs: leads,
    assumptions:
      "Positive lead favors Pulsewire. Overlap is indeterminate. Matched counts only decisive pairs and exact ties. Series include overlaps. Review ambiguous groups manually. Percentiles require 100 eligible pairs spanning 30 days within a series. Input attestations are unverified.",
  };
}
export const example = Array.from({ length: 7 }, (_, i) =>
  ["baseline", "pulse"].map((side, s) => ({
    side,
    id: "FICTION-" + i,
    environment: "demo",
    claim: "approval",
    completeness: "detail",
    clock: "receipt",
    errorMs: i === 5 ? 500 : 0,
    at: new Date(
      Date.UTC(2030, 1, 1, 0, 0, i, s * [0, 200, -300, 50, 20, 10, -10][i]),
    ).toISOString(),
    correction: i === 1,
    backfill: i === 6,
  })),
)
  .flat()
  .filter((r, i) => i !== 7 && i !== 8);
example.push(example[0]);
