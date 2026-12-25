import React, { useState as S, useEffect as E, useRef as R } from "react";
import { createRoot } from "react-dom/client";
import {
  Activity,
  Radio,
  GitBranch,
  Braces,
  Wallet,
  ChartNoAxesColumn,
  Settings2,
  ArrowUpRight,
  TrainFront,
  Landmark,
  FileText,
  Check,
  Play,
  ArrowRight,
  History,
  Clipboard,
  KeyRound,
} from "lucide-react";
import "@fontsource-variable/inter";
import "@fontsource/ibm-plex-mono/400.css";
import "./style.css";
import { Row } from "./compare";
import { fromCrore, rupees } from "./finance";
import { Costs, Compare, download } from "./lab";
async function api(
  path: string,
  body?: any,
  method = body === undefined ? "GET" : "POST",
  key = "",
) {
  const res = await fetch("/v2/" + path, {
    method,
    headers: {
      "Content-Type": "application/json",
      ...(key ? { Authorization: "Bearer " + key } : {}),
    },
    body: JSON.stringify(body),
  });
  const data = await res.json();
  if (!res.ok)
    throw Error(
      (data.error || "Check input") +
        " · HTTP " +
        res.status +
        (res.status === 403 ? " · Check plan or scope" : ""),
    );
  return data;
}
const tabs = [
  "Decision wire",
  "Inspector",
  "Subscriptions",
  "Developer",
  "Usage & billing",
  "Evidence lab",
  "Workspace",
];
const icons = [
  Radio,
  History,
  GitBranch,
  Braces,
  Wallet,
  ChartNoAxesColumn,
  Settings2,
];
const clock = (s: string) =>
  s ? new Date(s).toISOString().slice(11, 23) : "Unknown";
const text = (v: string) => v?.replaceAll("_", " ") || "Unknown";
function Brand() {
  return (
    <div className="brand">
      <Activity size={28} strokeWidth={2.7} />
      Pulsewire
    </div>
  );
}
function Code({ data }: { data: any }) {
  const code = typeof data === "string" ? data : JSON.stringify(data, null, 2);
  return (
    <div className="code">
      <button
        title="Copy"
        aria-label="Copy"
        onClick={() => navigator.clipboard.writeText(code)}
      >
        <Clipboard size={15} />
      </button>
      <pre>{code}</pre>
    </div>
  );
}
function Rail() {
  return (
    <svg viewBox="0 0 480 224" className="rail" aria-hidden="true">
      <defs>
        <pattern id="dot" width="15" height="15" patternUnits="userSpaceOnUse">
          <circle cx="4" cy="4" r="1" fill="#3e6666" />
        </pattern>
      </defs>
      <rect width="480" height="224" fill="url(#dot)" />
      {[0, 1, 2, 3].map((i) => (
        <path
          key={i}
          d={
            "M-10 " +
            (155 + i * 11) +
            " H102 Q125 " +
            (155 + i * 11) +
            " 143 " +
            (137 + i * 11) +
            " L222 " +
            (58 + i * 11) +
            " Q240 " +
            (40 + i * 11) +
            " 260 " +
            (40 + i * 11) +
            " H490"
          }
          stroke={["#61e6bc", "#317972", "#61e6bc", "#317972"][i]}
          strokeWidth="3"
          fill="none"
        />
      ))}
      <path
        d="M190 111 L239 160 Q250 172 273 172 H480"
        stroke="#edb767"
        strokeWidth="3"
        fill="none"
        strokeDasharray="6 6"
      />
      {[
        [88, 155],
        [279, 40],
        [376, 172],
      ].map(([x, y], i) => (
        <g key={i}>
          <circle
            cx={x}
            cy={y}
            r="10"
            fill="#112025"
            stroke={i === 2 ? "#edb767" : "#61e6bc"}
            strokeWidth="3"
          />
          <text x={x - 30} y={y - 20} fontSize="12" fill="#d4e7e4">
            {["Proposal", "Approval", "Award ?"][i]}
          </text>
        </g>
      ))}
    </svg>
  );
}
function Welcome({ refresh, run }: any) {
  const [member, access] = S("");
  const [desk, set] = S("rail"),
    [name, change] = S("My research desk");
  return (
    <div className="intro">
      <Brand />
      <div className="welcome">
        <div>
          <small>DEVELOPER SANDBOX · V2.0</small>
          <h1>
            Follow a decision
            <br />
            through every revision.
          </h1>
          <p>
            Trace a fictional approval, inspect its evidence and handle a
            correction in your own local workspace.
          </p>
          <Rail />
        </div>
        <section>
          <h2>Create a test workspace</h2>
          <label>
            Workspace name
            <input
              value={name}
              maxLength={60}
              onChange={(e) => change(e.target.value)}
            />
          </label>
          <p>Choose your first workflow</p>
          {[
            ["rail", "Rail approvals", TrainFront],
            ["rates", "Banking decisions", Landmark],
            ["rules", "Regulatory changes", FileText],
          ].map(([id, title, Icon]: any) => (
            <button
              className={"option " + (desk === id ? "selected" : "")}
              onClick={() => set(id)}
              key={id}
            >
              <Icon size={20} />
              {title}
              {desk === id && <Check size={16} />}
            </button>
          ))}
          <button
            className="primary wide"
            disabled={!name.trim()}
            onClick={() =>
              run(async () => {
                await api("sandbox", { name, desk });
                await refresh();
              })
            }
          >
            Open sandbox <ArrowRight size={18} />
          </button>
          <p>Fictional data only · ₹0 · No card required</p>
          <details>
            <summary>Return with workspace access</summary>
            <input
              aria-label="Workspace access"
              type="password"
              value={member}
              onChange={(e) => access(e.target.value)}
            />
            <button
              onClick={() =>
                run(async () => {
                  await api("session", {}, "POST", member);
                  await refresh();
                })
              }
            >
              Continue
            </button>
          </details>
        </section>
      </div>
    </div>
  );
}
function Fact({ d }: any) {
  return (
    <>
      <small>
        {d.reference} / REV {d.revision}
      </small>
      <h2>
        {d.subject === "rail"
          ? "Northport rail · " + d.event_id
          : d.subject === "rates"
            ? "Policy rate"
            : "Bank reporting rule"}
      </h2>
      <p>{d.institution}</p>
      <div className="amount">
        {d.amount
          ? "₹" + d.amount.source_value + " crore"
          : d.rate
            ? d.rate.current + "%"
            : d.obligation || text(d.stage)}
      </div>
      <p>{text(d.amount?.basis || d.scope || d.stage)}</p>
      {Object.entries({
        Stage: text(d.stage),
        Awardee: d.awardee || (d.subject === "rail" ? "Unknown" : null),
        "Published UTC": clock(d.source_published_at),
        "Observed UTC": clock(d.first_seen_at),
        "Available UTC": clock(d.available_at),
        "Next evidence": d.next_evidence?.map(text).join(", "),
        Effective: d.effective_at,
        Exceptions: d.exceptions?.join(", "),
      }).map(([k, v]) =>
        v ? (
          <div className="line" key={k}>
            <span>{k}</span>
            <b>{String(v)}</b>
          </div>
        ) : null,
      )}
    </>
  );
}
function Inspector({ id, run, revision }: any) {
  const [data, set] = S<Row>(),
    [index, slide] = S(0),
    [why, explain] = S<Row>();
  E(() => {
    run(async () => {
      const r = await api("events/" + id + "/changes");
      set(r);
      slide(r.items.length - 1);
      explain(await api("events/" + id + "/explain"));
    });
  }, [id, revision]);
  const d = data?.items[index];
  if (!d) return <p>No permitted revision.</p>;
  return (
    <div className="columns">
      <section>
        <Fact d={d} />
        <h3>Available as of revision {index + 1}</h3>
        <input
          aria-label="Revision"
          type="range"
          min={0}
          max={data!.items.length - 1}
          value={index}
          onChange={(e) => slide(+e.target.value)}
        />
        <p>{d.available_at}</p>
        <h3>Unresolved</h3>
        <p>
          {d.unknowns.map(text).join(" · ") || "No additional fields reported"}
        </p>
        <h3>Source trail</h3>
        {d.evidence.map((e: Row) => (
          <article key={e.document}>
            {e.document} · {e.type} · {e.locator}
          </article>
        ))}
      </section>
      <section>
        <small>FIELD HISTORY</small>
        <h2>What changed</h2>
        {data!.changes
          .filter((c: Row) => c.revision <= index + 1 && c.field !== "evidence")
          .map((c: Row) => (
            <article key={c.field + c.revision}>
              <b>
                {c.field} · v{c.revision}
              </b>
              <p>
                {JSON.stringify(c.old?.source_value ?? c.old)} →{" "}
                {JSON.stringify(c.new?.source_value ?? c.new)}
              </p>
            </article>
          ))}
        <details>
          <summary>Why did I receive or miss this?</summary>
          <Code data={why} />
        </details>
        <details>
          <summary>Revision JSON</summary>
          <Code data={d} />
        </details>
      </section>
    </div>
  );
}
function Rules({ run }: any) {
  const [name, n] = S("Rail threshold"),
    [amount, a] = S("1000"),
    [stage, s] = S("approved"),
    [company, c] = S(""),
    [relation, changeRelation] = S(""),
    [inst, i] = S(""),
    [data, d] = S<Row>(),
    [rules, set] = S<Row[]>([]),
    [hook, h] = S(false);
  const refresh = async () => set(await api("subscriptions"));
  E(() => {
    run(refresh);
  }, []);
  const body = () => ({
    name,
    filter: {
      ...(inst ? { institution: [inst] } : {}),
      ...(stage ? { stage: [stage] } : {}),
      ...(company ? { entity: [company] } : {}),
      ...(relation ? { relevance: [relation] } : {}),
      ...(amount
        ? {
            amount: {
              currency: "INR",
              min_inclusive: fromCrore(amount),
            },
          }
        : {}),
    },
    delivery: hook ? ["sse", "webhook"] : ["sse"],
  });
  return (
    <div className="columns">
      <section>
        <h2>Build a rule</h2>
        <label>
          Rule name
          <input value={name} onChange={(e) => n(e.target.value)} />
        </label>
        <label>
          Milestone
          <select value={stage} onChange={(e) => s(e.target.value)}>
            {[
              "",
              "approved",
              "tender",
              "awarded",
              "withdrawn",
              "binding",
              "announced",
            ].map((x) => (
              <option key={x} value={x}>
                {x || "All"}
              </option>
            ))}
          </select>
        </label>
        <label>
          Minimum INR crore
          <input
            type="text"
            inputMode="decimal"
            value={amount}
            onChange={(e) => a(e.target.value)}
          />
        </label>
        <label>
          Authority
          <input
            placeholder="All"
            value={inst}
            onChange={(e) => i(e.target.value)}
          />
        </label>
        <label>
          Exposure
          <select
            value={relation}
            onChange={(e) => changeRelation(e.target.value)}
          >
            <option value="">All permitted evidence</option>
            <option value="direct">Direct named awardee</option>
            <option value="sector_only">Sector relevance only</option>
          </select>
        </label>
        <label>
          Direct awardee
          <input
            placeholder="Any company"
            value={company}
            onChange={(e) => c(e.target.value)}
          />
        </label>
        <p>Sector exposure alone cannot confirm an award.</p>
        <label>
          <input
            type="checkbox"
            checked={hook}
            onChange={(e) => h(e.target.checked)}
          />{" "}
          Add test webhook · Team
        </label>
        <div className="actions">
          <button
            onClick={() =>
              run(async () => d(await api("subscriptions/preview", body())))
            }
          >
            Preview
          </button>
          <button
            className="primary"
            onClick={() =>
              run(async () => {
                await api("subscriptions", body());
                await refresh();
              })
            }
          >
            Save rule
          </button>
        </div>
        {data && (
          <article>
            Simulation · {data.simulated_push} push units ·{" "}
            {data.crossing_corrections} crossing corrections · {data.duplicates}{" "}
            duplicates suppressed<p>{data.missing}</p>
            <details>
              <summary>Matched history</summary>
              <Code data={data.matches} />
            </details>
          </article>
        )}
      </section>
      <section>
        <h2>Saved rules</h2>
        {rules.map(({ id, at, version, ...v }) => (
          <article key={id}>
            <b>{v.name}</b>
            <p>
              v{version} · {v.paused ? "Paused" : "Active"}
            </p>
            <details>
              <summary>Filters</summary>
              <Code data={v.filter} />
            </details>
            <div className="actions">
              {["Replace", "Pause", "Remove"].map((x) => (
                <button
                  key={x}
                  onClick={() =>
                    run(async () => {
                      await api(
                        "subscriptions/" + id,
                        x === "Remove"
                          ? undefined
                          : x === "Replace"
                            ? body()
                            : { ...v, paused: !v.paused },
                        x === "Remove" ? "DELETE" : "PUT",
                      );
                      await refresh();
                    })
                  }
                >
                  {x === "Pause" && v.paused ? "Resume" : x}
                </button>
              ))}
            </div>
          </article>
        ))}
      </section>
    </div>
  );
}
function Developer({ run, refresh }: any) {
  const [token, key] = S(""),
    [result, show] = S<Row>(),
    [keys, set] = S<Row[]>([]),
    [role, r] = S("developer"),
    [apps, list] = S<Row[]>([]),
    [app, select] = S("default");
  const load = async () => {
    set(await api("keys"));
    list(await api("applications"));
  };
  E(() => {
    run(load);
  }, []);
  return (
    <div className="columns">
      <section>
        <small>01 / CREDENTIALS</small>
        <h2>Issue a test key</h2>
        <label>
          Application
          <select value={app} onChange={(e) => select(e.target.value)}>
            {apps.map((a) => (
              <option key={a.id} value={a.id}>
                {a.name}
              </option>
            ))}
          </select>
        </label>
        <label>
          Access
          <select value={role} onChange={(e) => r(e.target.value)}>
            <option value="developer">
              Developer · events, usage, push, rules
            </option>
            <option value="reader">Reader · events only</option>
            <option value="finance">Finance · invoices and usage</option>
          </select>
        </label>
        <button
          className="primary"
          onClick={() =>
            run(async () => {
              key(
                (
                  await api("keys", {
                    app,
                    role,
                    ...(role !== "developer"
                      ? {
                          scopes:
                            role === "reader"
                              ? ["event.read"]
                              : ["billing", "usage"],
                        }
                      : {}),
                  })
                ).token,
              );
              await load();
            })
          }
        >
          <KeyRound size={16} /> Issue test key
        </button>
        {token && (
          <>
            <p>Shown once. Keep this key private.</p>
            <Code data={token} />
            <button onClick={() => key("")}>Hide key</button>
          </>
        )}
        {keys.map((k) => (
          <article key={k.id}>
            {k.role} · {k.id.slice(-8)}
            <div className="actions">
              <button
                onClick={() =>
                  run(async () => {
                    key((await api("keys/" + k.id + "/rotate", {})).token);
                    await load();
                  })
                }
              >
                Rotate
              </button>
              <button
                onClick={() =>
                  run(async () => {
                    await api("keys/" + k.id, undefined, "DELETE");
                    key("");
                    await load();
                  })
                }
              >
                Revoke
              </button>
            </div>
          </article>
        ))}
      </section>
      <section>
        <small>02 / LOCAL API</small>
        <h2>Make a request</h2>
        <Code
          data={
            'curl.exe -H "Authorization: Bearer $env:PULSE_KEY" "' +
            location.origin +
            '/v2/events?subject=rail&stage=approved"'
          }
        />
        <button
          disabled={!token}
          onClick={() =>
            run(async () => {
              const start = performance.now();
              const d = await api(
                "events?subject=rail&stage=approved",
                undefined,
                "GET",
                token,
              );
              show({ elapsed_ms: Math.round(performance.now() - start), ...d });
              await refresh();
            })
          }
        >
          Run request · up to 1 REST unit <Play size={14} />
        </button>
        <p>
          Resume /v2/stream with the same filters and the watermark as
          Last-Event-ID. Acknowledge each delivery ID after handling it.
        </p>
        <a href="/v2/openapi.json" target="_blank">
          OpenAPI 2.0 sandbox <ArrowUpRight size={15} />
        </a>
        {result && <Code data={result} />}
      </section>
    </div>
  );
}
function Billing({ u, run, refresh }: any) {
  const [invoice, set] = S<Row>(),
    [ledger, rows] = S<Row[]>([]),
    [plans, offer] = S<Row>({});
  E(() => {
    run(async () => {
      set(await api("invoice"));
      rows(await api("usage/ledger"));
      offer(await api("plans"));
    });
  }, [u]);
  return (
    <>
      <section>
        <small>OFFLINE CHECKOUT · TEST PRICING</small>
        <h2>
          {u.plan} · {u.status}
        </h2>
        <p>
          Renewal {u.renewal.slice(0, 10)} UTC · Hard caps · No overages · No
          real charges
        </p>
        <div className="grid">
          {Object.entries(plans).map(([name, p]) => (
            <article key={name}>
              <b>{name}</b>
              <h2>₹{rupees(BigInt(p.paise))}</h2>
              <p>
                {p.rest} REST · {p.push} push
              </p>
              <button
                onClick={() =>
                  run(async () => {
                    await api("billing/simulate", { op: "change", plan: name });
                    await refresh();
                  })
                }
              >
                Simulate {name}
              </button>
            </article>
          ))}
        </div>
        <div className="actions">
          {["failure", "cancel", "dispute", "refund"].map((op) => (
            <button
              key={op}
              onClick={() =>
                run(async () => {
                  await api("billing/simulate", { op });
                  await refresh();
                })
              }
            >
              Simulate {op}
            </button>
          ))}
        </div>
        <details>
          <summary>Itemized invoice</summary>
          <Code data={invoice} />
        </details>
      </section>
      <section>
        <h2>Usage receipts</h2>
        <button onClick={() => download("reconciliation", { invoice, ledger })}>
          Export ledger
        </button>
        {ledger.map((d) => (
          <article key={d.receipt}>
            <b>
              {d.units} {d.meter} · {text(d.reason)}
            </b>
            <p>
              {d.at} · {d.receipt.slice(-10)}
            </p>
            <button
              onClick={() =>
                run(
                  () =>
                    api("feedback", {
                      category: "dispute",
                      receipt: d.receipt,
                    }),
                  "Dispute recorded locally",
                )
              }
            >
              Dispute entry
            </button>
          </article>
        ))}
      </section>
      <Costs />
    </>
  );
}
function Members({ run }: any) {
  const [list, set] = S<Row[]>([]),
    [alias, name] = S(""),
    [role, select] = S("reader"),
    [secret, show] = S("");
  const refresh = async () => set(await api("members"));
  E(() => {
    run(refresh);
  }, []);
  return (
    <>
      <h3>Workspace members</h3>
      <p>
        Save an owner access code privately to return after sign-out. Issuing
        another code revokes the old one. Team member access lasts eight hours.
      </p>
      {list.map((m) => (
        <article key={m.id}>
          {m.alias} · {m.role}
          <div className="actions">
            <button
              onClick={() =>
                run(async () =>
                  show((await api("members/" + m.id + "/access", {})).access),
                )
              }
            >
              Issue access
            </button>
            {m.id !== "owner" && (
              <button
                onClick={() =>
                  run(async () => {
                    await api("members/" + m.id, undefined, "DELETE");
                    show("");
                    await refresh();
                  })
                }
              >
                Remove
              </button>
            )}
          </div>
        </article>
      ))}
      <label>
        Team member alias
        <input value={alias} onChange={(e) => name(e.target.value)} />
      </label>
      <select
        aria-label="Member role"
        value={role}
        onChange={(e) => select(e.target.value)}
      >
        <option>reader</option>
        <option>developer</option>
        <option>finance</option>
      </select>
      <button
        onClick={() =>
          run(async () => {
            show((await api("members", { alias, role })).access);
            await refresh();
          })
        }
      >
        Add member
      </button>
      {secret && (
        <>
          <p>Private access code · shown once</p>
          <Code data={secret} />
          <button onClick={() => show("")}>Hide</button>
        </>
      )}
    </>
  );
}
function Workspace({ run, u }: any) {
  const [hooks, set] = S<Row[]>([]),
    [result, r] = S<Row>(),
    [name, n] = S("");
  const reload = async () => set(await api("webhooks"));
  E(() => {
    run(reload);
  }, []);
  return (
    <div className="columns">
      <section>
        <small>OWNER / TEST ONLY</small>
        <h2>{u.workspace}</h2>
        <p>
          Solo workspace · {u.apps} application limit. Issue scoped access from
          Developer. Your local browser session expires after eight hours.
        </p>
        <label>
          New application
          <input value={name} onChange={(e) => n(e.target.value)} />
        </label>
        <button
          onClick={() =>
            run(() => api("applications", { name }), "Application created")
          }
        >
          Add application
        </button>
        <Members run={run} />
        <p>
          Signing out clears the owner session. Keep your test keys if you need
          API access later.
        </p>
        <button
          onClick={() =>
            run(async () => {
              await api("logout", {});
              location.reload();
            })
          }
        >
          Sign out
        </button>
      </section>
      <section>
        <h2>Webhook receiver</h2>
        <p>Team · Signed deliveries stay inside this sandbox.</p>
        <button
          onClick={() =>
            run(async () => {
              r(await api("webhooks", {}));
              await reload();
            })
          }
        >
          Add local receiver
        </button>
        {hooks.map((h) => (
          <article key={h.id}>
            {h.destination} · {h.paused ? "Paused" : "Ready"}
            <div className="actions">
              {["test", "rotate", "pause", "remove"].map((x) => (
                <button
                  key={x}
                  onClick={() =>
                    run(async () => {
                      r(
                        await api(
                          "webhooks/" +
                            h.id +
                            (["test", "rotate"].includes(x) ? "/" + x : ""),
                          x === "remove"
                            ? undefined
                            : x === "pause"
                              ? { paused: !h.paused }
                              : {},
                          x === "remove"
                            ? "DELETE"
                            : x === "pause"
                              ? "PUT"
                              : "POST",
                        ),
                      );
                      await reload();
                    })
                  }
                >
                  {x === "pause" && h.paused ? "resume" : x}
                </button>
              ))}
            </div>
          </article>
        ))}
        {result && <Code data={result} />}
      </section>
    </div>
  );
}
function App() {
  const [u, user] = S<Row | null>(),
    [page, go] = S(0),
    [error, warn] = S(""),
    [messages, set] = S<Row[]>([]),
    [connected, live] = S(false),
    [id, select] = S("E1"),
    [coverage, health] = S<Row>(),
    [result, show] = S<Row>(),
    [busy, working] = S(false);
  const start = R(performance.now()),
    first = R<number | null>(null);
  async function refresh() {
    const me = await api("me");
    if (me.role !== "owner") {
      user(me);
      return;
    }
    const v = await api("usage");
    user(v);
    if (["active", "grace"].includes(v.status)) health(await api("coverage"));
    else {
      set([]);
      go(4);
    }
  }
  async function run(fn: () => any, success = "") {
    try {
      warn("");
      await fn();
      if (success) warn(success);
    } catch (e: any) {
      warn(e.message);
    }
  }
  E(() => {
    refresh().catch(() => user(null));
  }, []);
  const active = !!u && ["active", "grace"].includes(u.status);
  E(() => {
    if (!active) return;
    const es = new EventSource("/v2/stream");
    es.onopen = () => live(true);
    es.onerror = () => live(false);
    es.addEventListener("resync", () => {
      set([]);
      live(false);
      es.close();
      run(refresh);
    });
    let timer = 0;
    es.onmessage = (e) => {
      const m = JSON.parse(e.data);
      if (m.kind === "removal") {
        set([]);
        show(undefined);
        go(0);
        return;
      }
      if (m.event) select(m.event.event_id);
      set((old) =>
        [m, ...old.filter((x) => x.delivery_id !== m.delivery_id)].slice(0, 50),
      );
      window.clearTimeout(timer);
      timer = window.setTimeout(() => run(refresh), 400);
    };
    return () => {
      es.close();
      window.clearTimeout(timer);
    };
  }, [active]);
  E(() => {
    if (page !== 0) return;
    for (const m of messages) {
      const node = document.getElementById("d-" + m.delivery_id);
      if (!node || node.dataset.pending || !m.event) continue;
      node.dataset.pending = "1";
      requestAnimationFrame(() =>
        requestAnimationFrame(() => {
          if (!node.isConnected) return;
          node.dataset.render = String(Date.now());
          if (!first.current) first.current = performance.now() - start.current;
          if (!m.acknowledged)
            api("deliveries/" + m.delivery_id + "/ack", {}).catch(() =>
              warn("Acknowledgement pending. Retry from the receipt."),
            );
        }),
      );
    }
  }, [messages, page]);
  const alert = error && (
    <button className="toast" role="alert" onClick={() => warn("")}>
      {error} ×
    </button>
  );
  if (u === undefined) return <p>Checking local session…</p>;
  if (!u)
    return (
      <>
        <Welcome run={run} refresh={refresh} />
        {alert}
      </>
    );
  if (u.role)
    return (
      <div className="intro">
        <Brand />
        <h1>
          {u.workspace} · {u.role}
        </h1>
        <p>Test access only · {u.scopes.join(", ")}</p>
        {u.scopes.includes("event.read") && (
          <button onClick={() => run(async () => show(await api("events")))}>
            View events · up to 1 REST unit
          </button>
        )}
        {u.scopes.includes("billing") && (
          <button onClick={() => run(async () => show(await api("invoice")))}>
            Inspect invoice
          </button>
        )}
        {u.scopes.includes("rules") && <Rules run={run} />}
        {result && <Code data={result} />}
        <button
          onClick={() =>
            run(async () => {
              await api("logout", {});
              location.reload();
            })
          }
        >
          Sign out
        </button>
        {alert}
      </div>
    );
  const head = messages.find((m) => m.event)?.event;
  return (
    <div className="app">
      <aside>
        <Brand />
        <div className="org">
          {u.workspace}
          <small>{u.plan} · Test mode</small>
        </div>
        <nav>
          {tabs.map((name, j) => {
            const Icon = icons[j];
            return (
              <button
                key={j}
                className={page === j ? "active" : ""}
                onClick={() => go(j)}
              >
                <Icon size={17} />
                {name}
              </button>
            );
          })}
        </nav>
        <p className="foot">
          v2.0 / Loopback only
          <br />
          Live payments disabled
        </p>
      </aside>
      <main>
        <header>
          <span>
            Developer console <i>/</i> {tabs[page]}
          </span>
          <small className="badge">SYNTHETIC DATA</small>
        </header>
        <div className="content">
          <div className="heading">
            <h1>{tabs[page]}</h1>
            <span className={connected ? "good" : "amber"}>
              ● {connected ? "Stream connected" : "Stream offline"}
            </span>
          </div>
          {Object.entries(u.alerts as Record<string, number[]>).map(
            ([k, levels]) =>
              levels.length > 0 && (
                <p className="amber" key={k}>
                  {k} allowance reached {levels.at(-1)}%
                </p>
              ),
          )}
          {page === 0 && (
            <>
              <div className="grid meters">
                {["rest", "push"].map((k) => (
                  <section key={k}>
                    <small>{k.toUpperCase()} UNITS</small>
                    <h2>
                      {u[k]} <span>/ {u[k + "_cap"]}</span>
                    </h2>
                    <progress max={u[k + "_cap"]} value={u[k]} />
                  </section>
                ))}
                <section>
                  <small>ACTUAL CHARGES</small>
                  <h2>₹0.00</h2>
                  <span>Sandbox · Hard cap on</span>
                </section>
              </div>
              <div className="columns">
                <section>
                  <div className="heading">
                    <h2>Delivery stream</h2>
                    <small>UTC</small>
                  </div>
                  {messages.length === 0 && (
                    <p>
                      No eligible notifications yet. Check your rules and source
                      coverage.
                    </p>
                  )}
                  {messages.map((m) => (
                    <button
                      id={"d-" + m.delivery_id}
                      data-detail={m.event?.detail_at}
                      data-dispatch={m.gateway_at}
                      className="delivery"
                      key={m.delivery_id}
                      onClick={() =>
                        run(async () => {
                          show(await api("deliveries/" + m.delivery_id));
                        })
                      }
                    >
                      <span className={m.billable ? "tile" : "tile amber"}>
                        {m.event?.subject === "rail" ? (
                          <TrainFront />
                        ) : (
                          <FileText />
                        )}
                      </span>
                      <span>
                        <strong>
                          {m.event
                            ? m.event.event_id + " · " + text(m.event.stage)
                            : m.kind}
                        </strong>
                        <em>
                          {text(m.event?.kind || "control")} ·{" "}
                          {m.billable ? "1 push" : "free"}
                        </em>
                      </span>
                      <span>
                        <b>
                          {m.event?.amount
                            ? "₹" + m.event.amount.source_value + " cr"
                            : m.event?.rate?.current || ""}
                        </b>
                        <em>{clock(m.at)}</em>
                      </span>
                    </button>
                  ))}
                  {result && (
                    <details open>
                      <summary>Recovery receipt</summary>
                      <button
                        onClick={() =>
                          run(async () =>
                            show(
                              await api(
                                "deliveries/" + result.delivery_id + "/retry",
                                {},
                              ),
                            ),
                          )
                        }
                      >
                        Replay free
                      </button>
                      <button
                        onClick={() =>
                          run(async () => {
                            await api(
                              "deliveries/" + result.delivery_id + "/ack",
                              {},
                            );
                            show(await api("deliveries/" + result.delivery_id));
                          })
                        }
                      >
                        Acknowledge
                      </button>
                      <Code data={result} />
                    </details>
                  )}
                  <h3>Run a scenario</h3>
                  <p>
                    Follow the rail approval through a correction. A separate
                    signed award belongs to E2.
                  </p>
                  <div className="actions">
                    {[
                      "correction",
                      "tender",
                      "award",
                      "withdrawal",
                      "desks",
                      "outage",
                    ].map((x, j) => (
                      <button
                        disabled={busy}
                        className={j === 0 ? "primary" : ""}
                        key={x}
                        onClick={() =>
                          run(async () => {
                            working(true);
                            try {
                              const m = await api("sandbox/" + x, {});
                              warn(
                                m.queued
                                  ? "Scenario recorded. Check your rules for a match."
                                  : "Already recorded",
                              );
                              await refresh();
                            } finally {
                              working(false);
                            }
                          })
                        }
                      >
                        {
                          [
                            "Correct to ₹950 cr",
                            "Tender",
                            "Award E2",
                            "Withdraw E2",
                            "Add other desks",
                            "Bank outage",
                          ][j]
                        }
                      </button>
                    ))}
                  </div>
                  <p>
                    First visible update ·{" "}
                    {first.current
                      ? Math.round(first.current) + " ms since page opened"
                      : "Pending"}
                  </p>
                </section>
                <section className="focus">
                  {head ? (
                    <>
                      <Fact d={head} />
                      <button
                        className="wide"
                        onClick={() => {
                          select(head.event_id);
                          go(1);
                        }}
                      >
                        Inspect decision <ArrowRight size={16} />
                      </button>
                    </>
                  ) : (
                    <Rail />
                  )}
                </section>
              </div>
              <section>
                <div className="heading">
                  <h2>Source coverage</h2>
                  <button onClick={() => go(5)}>
                    Methodology <ArrowUpRight size={16} />
                  </button>
                </div>
                {coverage?.items.map((s: Row) => (
                  <div key={s.source} className="line">
                    <span>
                      {s.source} · {s.versions} revisions
                    </span>
                    <b className={s.incident ? "amber" : ""}>
                      {text(s.status)}
                    </b>
                  </div>
                ))}
              </section>
            </>
          )}
          {page === 1 && (
            <>
              <div className="actions">
                {["E1", "E2", "M1", "N1"].map((x) => (
                  <button
                    key={x}
                    onClick={() => select(x)}
                    className={id === x ? "selected" : ""}
                  >
                    {x}
                  </button>
                ))}
              </div>
              <Inspector key={id} id={id} run={run} revision={head?.revision} />
            </>
          )}
          {page === 2 && <Rules run={run} />}
          {page === 3 && <Developer run={run} refresh={refresh} />}
          {page === 4 && <Billing u={u} run={run} refresh={refresh} />}
          {page === 5 && (
            <>
              <section>
                <small>LIVE EVIDENCE / INSUFFICIENT</small>
                <h2>0 eligible live pairs</h2>
                <p>
                  At least 30 days and 100 comparable, clock-checked
                  observations are required for each comparison. Backfills and
                  demo records are excluded. Blocked coverage leaves the outcome
                  unknown.
                </p>
                <Code data={coverage} />
              </section>
              <Compare />
            </>
          )}
          {page === 6 && <Workspace run={run} u={u} />}
          {alert}
        </div>
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
