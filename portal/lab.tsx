import React, { useState } from "react";
import { Row, report, example } from "./compare";
import { scenario } from "./finance";
export function download(name: string, d: any) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob([JSON.stringify(d, null, 2)], { type: "application/json" }),
  );
  a.download = name + ".json";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}
export function Compare() {
  const [data, set] = useState<Row | null>(report(example)),
    [source, title] = useState("Fictional example"),
    [error, warn] = useState("");
  return (
    <section>
      <small>ON DEVICE ONLY</small>
      <h2>Compare receipt times</h2>
      <p>
        Choose a JSON file you have permission to use. This browser matches
        official references and equally complete claims. No file contents leave
        this tab.
      </p>
      <div className="actions">
        <input
          type="file"
          aria-label="Comparison JSON"
          accept=".json"
          onChange={async (e) => {
            const f = e.target.files?.[0];
            e.target.value = "";
            if (!f) return;
            try {
              if (f.size > 3000000) throw Error();
              set(report(JSON.parse(await f.text())));
              title("Private comparison");
              warn("");
            } catch {
              warn("Check the example format and use a file under 3 MB.");
            }
          }}
        />
        <button onClick={() => download("fictional-receipts", example)}>
          Example JSON
        </button>
        <button onClick={() => set(null)}>Clear</button>
      </div>
      {error && <p role="alert">{error}</p>}
      {data && (
        <>
          <h3>{source}</h3>
          <div className="grid">
            {Object.entries(data)
              .filter(([k, v]) => typeof v === "number")
              .map(([k, v]) => (
                <article key={k}>
                  <small>{k.replace(/([A-Z])/g, " $1").toUpperCase()}</small>
                  <h2>{v}</h2>
                </article>
              ))}
          </div>
          <p>
            Correction lag relative to baseline in ms ·{" "}
            {data.correctionLag.join(", ") || "unknown"}
          </p>
          <p>{data.assumptions}</p>
          {data.ambiguousRows.length > 0 && (
            <article>
              <h3>Review required</h3>
              <p>
                Confirm the first receipt for each group in your file, then
                import it again. These groups are excluded.
              </p>
              {data.ambiguousRows.slice(0, 20).map((rows: number[]) => (
                <p key={rows[0]}>Input rows {rows.join(", ")}</p>
              ))}
            </article>
          )}
          {data.series.map((series: Row) => (
            <article key={JSON.stringify(series.group)}>
              <h3>{series.group.join(" · ")}</h3>
              <p>
                {series.pairs} paired · {series.indeterminate} indeterminate ·{" "}
                {series.qualifying} eligible by input flags
              </p>
              {series.leadMs ? (
                <>
                  <p>
                    Paired lead p50 / p95 / p99 in ms ·{" "}
                    {series.leadMs.join(" / ")}
                  </p>
                  <p>Lower clock bounds · {series.lowerMs.join(" / ")} ms</p>
                  <p>Upper clock bounds · {series.upperMs.join(" / ")} ms</p>
                </>
              ) : (
                <p>Insufficient live evidence for percentiles</p>
              )}
            </article>
          ))}
          <button onClick={() => download("comparison", { source, ...data })}>
            Export results
          </button>
        </>
      )}
    </section>
  );
}
const labels = [
  "Revenue per organization",
  "Fixed ingest",
  "Hosting and monitoring",
  "Licensing",
  "Storage",
  "Payment fees per customer",
  "Support minutes per customer",
  "Cost per support minute",
  "Refunds per customer",
  "Free tier cost",
  "Compute per call",
  "Bytes per call",
  "Transfer per GB",
  "Model inference per call",
  "Median monthly calls",
  "Heavy monthly calls",
];
export function Costs() {
  const [v, set] = useState<string[]>(labels.map(() => ""));
  const [count, setCount] = useState("25");
  return (
    <section>
      <small>HYPOTHESES · MONTHLY INR</small>
      <h2>Contribution calculator</h2>
      <p>
        Enter confirmed zeros explicitly. Blank costs remain unknown. Use whole
        numbers for bytes, calls and organizations. Costs accept up to nine
        decimal places. Only displayed amounts round to paise.
      </p>
      <div className="grid">
        {labels.map((name, i) => (
          <label key={name}>
            {name}
            <input
              inputMode={[11, 14, 15].includes(i) ? "numeric" : "decimal"}
              placeholder="Unknown"
              value={v[i]}
              onChange={(e) =>
                set(v.map((x, j) => (i === j ? e.target.value : x)))
              }
            />
          </label>
        ))}
        <label>
          Paid organizations to model
          <input
            inputMode="numeric"
            value={count}
            onChange={(e) => setCount(e.target.value)}
          />
        </label>
      </div>
      {["Median", "Heavy"].map((name, i) => {
        const result = scenario(v, i === 1);
        return (
          <article key={name}>
            <b>{name}</b>
            <p>
              {!result
                ? v.some((x) => !x)
                  ? "Costs unknown"
                  : "Check amounts and whole-number counts."
                : "Contribution ₹" +
                  result.contribution +
                  " per organization · " +
                  (result.breakEven === null
                    ? "Nonpositive contribution · no break-even"
                    : "break-even at " + result.breakEven)}
            </p>
            {result &&
              [...new Set(["10", "100", "1000", count])].map((n) => (
                <p key={n}>
                  {result.net(n) === null
                    ? "Use a whole organization count."
                    : n +
                      " organizations · ₹" +
                      result.net(n) +
                      " after fixed costs"}
                </p>
              ))}
          </article>
        );
      })}
    </section>
  );
}
