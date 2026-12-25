import React, { useState as S, useEffect as E, useRef as R } from "react";
import { createRoot } from "react-dom/client";
import {
  Radio,
  Zap,
  Newspaper,
  Landmark,
  ChartNoAxesColumn,
  CalendarDays,
  Files,
  Activity,
  Search,
  Bookmark,
  Plus,
  Bell,
  Maximize,
  Minimize,
  PanelsTopLeft,
  Pause,
  Play,
  SlidersHorizontal,
  ExternalLink,
  X,
  ChevronDown,
  ChevronRight,
  ShieldCheck,
  Clock3,
  ArrowUpRight,
  Menu,
  Settings2,
  FileText,
  Globe2,
  List,
  Image as ImageIcon,
  Lock,
  RefreshCw,
  ArrowLeft,
  Check,
  Sun,
  Moon,
  Copy,
  PanelRight,
  AlertTriangle,
  Trash2,
  Pencil,
  Waves,
  Link,
  Building2,
  WifiOff,
  Dot,
  BookOpen,
  Layers,
  Save,
  ArrowDown,
  ArrowUp,
  CircleHelp,
} from "lucide-react";
import "@fontsource-variable/inter";
import "@fontsource/ibm-plex-mono/400.css";
import "@fontsource/ibm-plex-mono/500.css";
import "./style.css";

type Row = Record<string, any>;
const views = [
  "wire",
  "flash",
  "bulletin",
  "leaders",
  "sectors",
  "calendar",
  "story",
  "operations",
];
const labels = [
  "Live wire",
  "Flash wall",
  "Bulletins",
  "Leaders & policy",
  "Banking & sectors",
  "Calendar",
  "Story & evidence",
  "Operations",
];
const icons = [
  Radio,
  Zap,
  Newspaper,
  Landmark,
  ChartNoAxesColumn,
  CalendarDays,
  Files,
  Activity,
];
const regions: Row = {
  IN: "India",
  Global: "Global",
  US: "United States",
  GB: "United Kingdom",
  EU: "Euro area",
  CA: "Canada",
  AU: "Australia",
};
const zones = [
  "Asia/Kolkata",
  "UTC",
  "America/New_York",
  "Europe/London",
  "Europe/Berlin",
  "Australia/Sydney",
];
let zone = localStorage.zone || zones[0];
const idFromUrl = () => new URLSearchParams(location.search).get("id") || "";
const getView = () =>
  Math.max(0, views.indexOf(location.pathname.split("/").pop()!));
function date(s: string, full = false) {
  if (!s) return "Unknown";
  return new Date(s).toLocaleDateString("en-GB", {
    day: "2-digit",
    month: "short",
    ...(full ? { year: "numeric" } : {}),
    timeZone: s.length === 10 ? "UTC" : zone,
  });
}
function clock(s: string, seconds = true) {
  return !s || s.length === 10
    ? "—"
    : new Date(s).toLocaleTimeString("en-GB", {
        hour: "2-digit",
        minute: "2-digit",
        second: seconds ? "2-digit" : undefined,
        timeZone: zone,
      });
}
function when(s: string) {
  return !s
    ? "Not supplied"
    : date(s, true) + (s.length > 10 ? " · " + clock(s) : " · Date only");
}
function since(s: string) {
  if (!s || s.length < 11) return Infinity;
  return (Date.now() - Date.parse(s)) / 1000;
}
function span(sec: number) {
  return !Number.isFinite(sec)
    ? "—"
    : sec < 60
      ? Math.floor(sec) + "s"
      : sec < 3600
        ? Math.floor(sec / 60) + "m"
        : sec < 86400
          ? Math.floor(sec / 3600) + "h " + Math.floor((sec / 60) % 60) + "m"
          : Math.floor(sec / 86400) + "d";
}
function ago(s: string) {
  let t = since(s);
  return isFinite(t) ? (t < 0 ? "Check time" : span(t) + " ago") : "Date only";
}
function stamp(d: Row) {
  return d.source_updated_at || d.source_published_at;
}
function Flag({ c }: { c: string }) {
  if (c === "Global") return <Globe2 />;
  return (
    <span
      role="img"
      aria-label={regions[c]}
      title={regions[c]}
      className={"flag " + c}
    >
      {c == "IN" ? "◉" : c == "CA" ? "✦" : c == "EU" ? "◌" : ""}
    </span>
  );
}
function stored(key: string, fallback: any) {
  try {
    return JSON.parse(localStorage[key] || "null") ?? fallback;
  } catch {
    return fallback;
  }
}
async function api(path: string, method = "GET", body?: any) {
  let r = await fetch(path, {
    method,
    headers: {
      ...(body ? { "Content-Type": "application/json" } : {}),
      ...(sessionStorage.token
        ? { Authorization: "Bearer " + sessionStorage.token }
        : {}),
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!r.ok) {
    const obj = await r.json().catch(() => ({}));
    throw Error(
      obj.error || obj.detail?.[0]?.msg || "Request failed (" + r.status + ")",
    );
  }
  return r.json();
}
function Icon({
  title,
  children,
  click,
  active = false,
}: {
  title: string;
  children: any;
  click: () => void;
  active?: boolean;
}) {
  return (
    <button
      aria-label={title}
      title={title}
      className={"icon " + (active ? "on" : "")}
      onClick={click}
    >
      {children}
    </button>
  );
}
function Picker({
  value,
  change,
  options,
  label,
}: {
  value: string;
  change: (v: string) => void;
  options: string[];
  label: string;
}) {
  return (
    <label className={"picker " + (value ? "filtered" : "")}>
      <span>{value || label}</span>
      <ChevronDown size={14} />
      <select
        aria-label={label}
        value={value || ""}
        onChange={(e) => change(e.target.value)}
      >
        <option value="">{label}</option>
        {options.map((x) => (
          <option key={x}>{x}</option>
        ))}
      </select>
    </label>
  );
}
function Quiet({ title, hint, children, icon: Mark = Radio }: any) {
  return (
    <div className="quiet">
      <Mark />
      <h3>{title}</h3>
      <p>{hint}</p>
      {children}
    </div>
  );
}

function Art({ sector }: { sector: string }) {
  const bank = ["Banking", "Bonds", "Rates", "Equities", "Policy"].includes(
    sector,
  );
  return (
    <svg
      className="art"
      role="img"
      aria-label={
        bank
          ? "Decorative engraving of a financial institution"
          : "Decorative city skyline"
      }
      viewBox="0 0 380 132"
      preserveAspectRatio="xMidYMid slice"
    >
      <defs>
        <linearGradient id="sea" x1=".1" y1=".1" x2="1" y2="1">
          <stop stopColor="#174441" />
          <stop offset="1" stopColor="#08252c" />
        </linearGradient>
        <pattern id="lines" width="4" height="4" patternUnits="userSpaceOnUse">
          <path d="M0 4L4 0" stroke="#7bcab8" strokeWidth=".5" opacity=".38" />
        </pattern>
        <pattern id="win" width="7" height="7" patternUnits="userSpaceOnUse">
          <rect x="1" y="1" width="3" height="4" fill="#65bcac" opacity=".4" />
        </pattern>
      </defs>
      <rect width="380" height="132" fill="url(#sea)" />
      <rect width="380" height="132" fill="url(#lines)" opacity=".5" />
      <g stroke="#68c6ad" fill="none" opacity=".21">
        {Array.from({ length: 12 }, (_, i) => (
          <circle key={i} cx="186" cy="147" r={80 + 9 * i} />
        ))}
      </g>
      <circle cx="125" cy="66" r="38" fill="#a3e3c3" opacity=".45" />
      {Array.from({ length: 23 }, (_, i) => {
        let w = (i % 4) * 5 + 13,
          h = 12 + ((i * 17) % 63);
        return (
          <g key={i} transform={`translate(${i * 18 - 9},${120 - h})`}>
            <rect width={w} height={h + 15} fill="#174044" stroke="#528e80" />
            <rect width={w} height={h} fill="url(#win)" />
          </g>
        );
      })}
      {bank && (
        <g
          fill="#113b3c"
          stroke="#91d8bc"
          strokeWidth=".9"
          transform="translate(72 0)"
        >
          <path d="M7 60L119 10L233 60Z" fill="#78b7a1" />
          <path d="M24 55L119 17L214 55Z" fill="#164947" />
          <path d="M33 53L119 21L205 53Z" fill="url(#lines)" />
          <circle cx="119" cy="39" r="10" />
          <circle cx="119" cy="39" r="7" fill="#9bd7ba" />
          <path d="M9 60H230V65H9ZM14 65H225V72H14Z" />
          <rect x="15" y="72" width="208" height="52" fill="#0d2e33" />
          {Array.from({ length: 8 }, (_, i) => (
            <g key={i} transform={`translate(${19 + i * 27} 72)`}>
              <path d="M0 0H12L14 49H-2Z" fill="#6db4a0" />
              <path
                d="M3 3L2 47M6 3V47M9 3L10 47"
                stroke="#1b5152"
                strokeWidth="2"
              />
              <rect x="-3" width="18" height="4" />
              <rect x="-3" y="46" width="18" height="4" />
            </g>
          ))}
          <path d="M10 122H229V126H10ZM5 126H235V130H5ZM0 130H240V135H0Z" />
        </g>
      )}
    </svg>
  );
}
const blank = {
  country: "",
  sector: "",
  publisher: "",
  q: "",
  priority: "",
  evidence: "",
  sort: "latest",
  saved: false,
};
function App() {
  const [v, V] = S(getView),
    [rows, Rows] = S<Row[]>([]),
    [sources, Sources] = S<Row[]>([]),
    [gaps, Gaps] = S<Row>({}),
    [sectors, Sectors] = S<string[]>([]);
  const [id, Id] = S(idFromUrl),
    [item, Item] = S<Row | null>(null),
    [open, Open] = S(!!idFromUrl()),
    [drawer, Drawer] = S(true);
  const [mode, Mode] = S(localStorage.theme || "dark"),
    [time, Time] = S(Date.now()),
    [connected, Connected] = S(false),
    [loading, Loading] = S(true),
    [paused, Paused] = S(false),
    [err, Err] = S(""),
    [demo, Demo] = S(false);
  const [filters, F] = S<Row>(stored("view" + getView(), blank)),
    [more, More] = S(false),
    [menu, MenuOpen] = S(false),
    [minutes, Minutes] = S(60),
    [calendar, Calendar] = S<Row[]>([]);
  const [saved, Saved] = S<string[]>(stored("bookmarks", [])),
    [pictures, Pictures] = S(stored("art", true)),
    [compact, Compact] = S(stored("compact", false));
  const [pending, Pending] = S(0),
    [modal, Modal] = S(""),
    [token, Token] = S(sessionStorage.token || ""),
    [key, Key] = S(""),
    [rules, Rules] = S<Row[]>([]),
    [alerts, Alerts] = S<Row[]>([]),
    [messages, Messages] = S<Row[]>([]),
    [metrics, Metrics] = S<Row>({}),
    [review, Review] = S<Row>({}),
    [form, Form] = S<Row>({}),
    [toast, Toast] = S("");
  const [fullscreen, Full] = S(false),
    [subject, Subject] = S(""),
    [refresh, Refresh] = S(0),
    [max, Max] = S(150);
  const [flashWindow, FlashWindow] = S(120);
  const blocked = R(false),
    buffer = R(new Map<string, Row>()),
    list = R<HTMLDivElement>(null),
    input = R<HTMLInputElement>(null),
    client = R(crypto.randomUUID()),
    timer = R(0),
    streamRef = R<EventSource | null>(null);
  const active = sources.filter((s) => s.status == "healthy"),
    latestCheck = sources
      .map((s) => s.checked)
      .filter(Boolean)
      .sort()
      .pop();
  const pubs = [...new Set(sources.map((s) => s.publisher))];
  const countries = Object.keys(regions);
  function say(t: string) {
    Toast(t);
    window.clearTimeout(timer.current);
    timer.current = window.setTimeout(() => Toast(""), 4500);
  }
  function set(patch: Row) {
    F((old) => {
      const n = { ...old, ...patch };
      localStorage["view" + v] = JSON.stringify(n);
      return n;
    });
    list.current?.scrollTo(0, 0);
    Max(150);
  }
  function navigate(n: number, story = "") {
    V(n);
    Id(story);
    Open(!!story);
    MenuOpen(false);
    Modal("");
    More(false);
    Max(150);
    F(stored("view" + n, blank));
    list.current?.scrollTo(0, 0);
    history.pushState(
      {},
      "",
      "/desk/" + views[n] + (story ? "?id=" + story : ""),
    );
  }
  function select(d: Row) {
    Id(d.event_id);
    Open(true);
    Drawer(true);
    if (v === 6) history.replaceState({}, "", "/desk/story?id=" + d.event_id);
  }
  function star(event: string) {
    const n = saved.includes(event)
      ? saved.filter((s) => s !== event)
      : [...saved, event];
    Saved(n);
    localStorage.bookmarks = JSON.stringify(n);
  }
  function launch(name: string, f: Row = {}) {
    Form(f);
    Modal(
      !token && ["alerts", "watchlists", "review", "history"].includes(name)
        ? "unlock"
        : name,
    );
  }
  async function sync() {
    try {
      const [s, cal] = await Promise.all([
        api("/v1/sources"),
        api("/v1/calendar"),
      ]);
      Sources(s.items);
      Gaps(s.gaps);
      Calendar(cal);
      FlashWindow(s.flash_seconds);
      if (sessionStorage.token) {
        const [w, a, m, r, h] = await Promise.all(
          [
            "watchlists",
            "alerts",
            "alerts/history",
            "review",
            "../metrics",
          ].map((x) => api("/v1/" + x)),
        );
        Rules(w);
        Alerts(a);
        Messages(m);
        Review(r);
        Metrics(h);
      }
    } catch (e: any) {
      if (e.message.includes("Operator")) {
        sessionStorage.removeItem("token");
        Token("");
        say("Check your operator key");
      }
    }
  }
  async function mutate(path: string, method: string, body?: any) {
    try {
      await api(path, method, body);
      Modal("");
      await sync();
      Refresh((n) => n + 1);
      say("Saved");
    } catch (e: any) {
      say(e.message);
    }
  }
  function release() {
    const incoming = [...buffer.current.values()];
    if (incoming.length)
      Rows((old) => [
        ...incoming.filter((d) => !d.hide),
        ...old.filter((d) => !incoming.some((n) => d.event_id === n.event_id)),
      ]);
    buffer.current.clear();
    Pending(0);
    list.current?.scrollTo(0, 0);
  }
  E(() => {
    blocked.current = paused;
    if (!paused) release();
  }, [paused]);
  E(() => {
    document.documentElement.dataset.theme = mode;
    localStorage.theme = mode;
  }, [mode]);
  E(() => {
    const tick = window.setInterval(() => Time(Date.now()), 1000),
      check = window.setInterval(sync, 30000);
    sync();
    api("/health/live")
      .then((d) => Demo(d.demo))
      .catch(() => {});
    api("/v1/sectors")
      .then((d) => Sectors(d.sectors))
      .catch(() => {});
    window.onpopstate = () => location.reload();
    document.onfullscreenchange = () => Full(!!document.fullscreenElement);
    return () => {
      clearInterval(tick);
      clearInterval(check);
    };
  }, []);
  E(() => {
    let stop = false,
      timeout = 0;
    async function run() {
      try {
        let data = await api("/v1/news?limit=500");
        let all = [...data.items],
          cursor = data.cursor;
        while (cursor && all.length < 3000) {
          let x = await api(
            "/v1/news?limit=500&cursor=" + encodeURIComponent(cursor),
          );
          all.push(...x.items);
          cursor = x.cursor;
        }
        if (stop) return;
        buffer.current.clear();
        Pending(0);
        Rows([...new Map(all.map((d) => [d.event_id, d])).values()]);
        Loading(false);
        Err("");
        const stream = new EventSource("/v1/stream?after=" + data.watermark);
        streamRef.current = stream;
        stream.onopen = () => {
          Connected(true);
          sync();
        };
        stream.onerror = () => Connected(false);
        stream.addEventListener("resync", () => Refresh((n) => n + 1));
        stream.addEventListener("invalidate", (e) => {
          buffer.current.delete(e.data);
          Pending(buffer.current.size);
          Rows((a) => a.filter((d) => d.event_id != e.data));
          sync();
        });
        stream.onmessage = (e) => {
          const d = JSON.parse(e.data);
          const urgent = ["retracted", "corrected"].includes(d.editorial);
          if (
            !urgent &&
            (blocked.current || (list.current?.scrollTop || 0) > 80)
          ) {
            buffer.current.set(d.event_id, d);
            Pending(buffer.current.size);
          } else {
            buffer.current.delete(d.event_id);
            Rows((a) =>
              a.some(
                (x) => x.event_id === d.event_id && x.revision >= d.revision,
              )
                ? a
                : [d, ...a.filter((x) => x.event_id !== d.event_id)],
            );
          }
          if (urgent && !d.backfill) say(d.editorial + " · " + d.headline);
          if (sessionStorage.token)
            api("/v1/alerts/history")
              .then((a: Row[]) => {
                Messages(a);
                for (const m of a.filter(
                  (m) =>
                    m.event_id === d.event_id &&
                    m.revision === d.revision &&
                    m.desktop &&
                    !m.silent,
                )) {
                  const tag = m.rule + "-" + m.event_id + "-" + m.revision;
                  if (
                    !localStorage[tag] &&
                    "Notification" in window &&
                    Notification.permission === "granted"
                  ) {
                    localStorage[tag] = "sent";
                    new Notification(m.name, { body: m.headline, tag });
                  }
                }
              })
              .catch(() => {});
          requestAnimationFrame(() =>
            requestAnimationFrame(() => {
              if (document.querySelector('[data-event="' + d.event_id + '"]'))
                api("/v1/render", "POST", {
                  seq: +e.lastEventId,
                  client: client.current,
                  ms: Math.max(0, Date.now() - Date.parse(d.dispatched_at)),
                }).catch(() => {});
            }),
          );
        };
      } catch {
        if (!stop) {
          Loading(false);
          Err("Service unavailable · retrying");
          timeout = window.setTimeout(run, 4000);
        }
      }
    }
    run();
    return () => {
      stop = true;
      clearTimeout(timeout);
      streamRef.current?.close();
    };
  }, [refresh]);
  const visible = rows
    .filter((d) => {
      if (
        v === 1 &&
        !(
          (d.priority === "flash" &&
            since(d.source_published_at) <= flashWindow) ||
          (["corrected", "retracted"].includes(d.editorial) &&
            since(d.emitted_at) < 3600)
        )
      )
        return false;
      if (
        v === 2 &&
        !(
          since(d.source_published_at) >= 0 &&
          since(d.source_published_at) < minutes * 60
        )
      )
        return false;
      if (
        v === 3 &&
        !(
          d.evidence === "verified statement" ||
          d.sectors.includes("Policy") ||
          d.material
        )
      )
        return false;
      if (filters.saved && !saved.includes(d.event_id)) return false;
      for (const k of ["country", "publisher", "priority", "evidence"])
        if (filters[k] && filters[k] !== d[k]) return false;
      if (filters.sector && !d.sectors.includes(filters.sector)) return false;
      const hay = [
        d.headline,
        d.publisher,
        ...d.entities,
        ...d.symbols,
        ...d.sectors,
        regions[d.country],
      ]
        .join(" ")
        .toLowerCase();
      return (filters.q || "")
        .toLowerCase()
        .split(" ")
        .every((w: string) => hay.includes(w));
    })
    .sort((a, b) => {
      if (v === 2 && a.priority !== b.priority)
        return (
          ["flash", "bulletin", "standard"].indexOf(a.priority) -
          ["flash", "bulletin", "standard"].indexOf(b.priority)
        );
      const k = filters.sort === "arrival" ? "first_seen_at" : "sort_time";
      return b[k].localeCompare(a[k]) || b.event_id.localeCompare(a.event_id);
    });
  const selected =
    (v === 6 || open
      ? rows.find((d) => d.event_id === id) ||
        review.held?.find((d: Row) => d.event_id === id)
      : visible.find((d) => d.event_id === id)) || visible[0];
  const sid = v === 6 && id ? id : selected?.event_id;
  E(() => {
    let cancel = false;
    Item(null);
    Subject("");
    if (sid)
      api("/v1/news/" + sid)
        .then((d) => {
          if (!cancel) Item(d);
        })
        .catch(() => {});
    return () => {
      cancel = true;
    };
  }, [sid, selected?.revision, refresh]);
  E(() => {
    window.onkeydown = (e) => {
      if (e.key === "Escape") {
        Modal("");
        Open(false);
        MenuOpen(false);
        More(false);
        input.current?.blur();
        return;
      }
      if (
        modal ||
        ["INPUT", "SELECT", "TEXTAREA"].includes(
          (e.target as HTMLElement).tagName,
        ) ||
        e.ctrlKey ||
        e.metaKey ||
        e.altKey
      )
        return;
      if (e.key === "/") {
        e.preventDefault();
        input.current?.focus();
      }
      if (/^[1-8]$/.test(e.key)) navigate(+e.key - 1);
      if (e.key === " ") {
        e.preventDefault();
        Paused((p) => !p);
      }
      if (["j", "k"].includes(e.key)) {
        const n =
          visible.findIndex((d) => d.event_id === sid) +
          (e.key === "j" ? 1 : -1);
        if (visible[n]) {
          Id(visible[n].event_id);
          document
            .querySelector('[data-event="' + visible[n].event_id + '"]')
            ?.scrollIntoView({ block: "nearest" });
        }
      }
    };
  });
  const detail = item || (sid === selected?.event_id ? selected : undefined);
  const status =
    err ||
    (!connected
      ? "Reconnecting"
      : paused
        ? "Paused"
        : active.length
          ? "Live"
          : "Waiting");
  const now = new Date(time).toISOString(),
    tz =
      zone === "Asia/Kolkata"
        ? "IST"
        : zone === "UTC"
          ? "UTC"
          : zone.split("/")[1];
  const filtersOn = Object.keys(blank).some(
    (k) => filters[k] && filters[k] !== (blank as Row)[k],
  );
  function apply(r: Row) {
    const next = { ...blank, ...r };
    F(next);
    localStorage["view0"] = JSON.stringify(next);
    navigate(0);
  }
  const tools = (
    <>
      <Icon
        title={paused ? "Resume wire" : "Pause wire"}
        click={() => Paused(!paused)}
        active={paused}
      >
        {paused ? <Play /> : <Pause />}
      </Icon>
      <Icon
        title="Open separate window"
        click={() =>
          window.open(
            location.href,
            "_blank",
            "popup,width=1300,height=850,noopener",
          )
        }
      >
        <PanelsTopLeft />
      </Icon>
      <Icon
        title="Full screen"
        click={() =>
          document.fullscreenElement
            ? document.exitFullscreen()
            : document.documentElement.requestFullscreen()
        }
      >
        {fullscreen ? <Minimize /> : <Maximize />}
      </Icon>
    </>
  );

  function evidence(d: Row, full = false) {
    return (
      <article className={"evidence " + (full ? "expanded" : "")}>
        <div className="bar">
          <span className="kicker">
            <FileText /> Story detail
          </span>
          <div className="flex">
            <Icon
              title="Copy story link"
              click={() =>
                navigator.clipboard
                  .writeText(location.origin + "/desk/story?id=" + d.event_id)
                  .then(() => say("Link copied"))
              }
            >
              <Copy />
            </Icon>
            <Icon
              title="Save story"
              active={saved.includes(d.event_id)}
              click={() => star(d.event_id)}
            >
              <Bookmark
                fill={saved.includes(d.event_id) ? "currentColor" : "none"}
              />
            </Icon>
            {!full && (
              <Icon
                title="Close details"
                click={() => {
                  Drawer(false);
                  Open(false);
                }}
              >
                <X />
              </Icon>
            )}
          </div>
        </div>
        <div className="storybody">
          {pictures && <Art sector={d.sectors[0]} />}
          <div className="byline">
            <Flag c={d.country} />
            <strong>{d.publisher}</strong>
            <span>·</span>
            {regions[d.country]}
            <span className="spacer" />
            <span className="verified">
              {d.evidence === "publisher report" ? (
                <Newspaper />
              ) : (
                <ShieldCheck />
              )}{" "}
              {d.evidence === "official record" ? "Official" : d.evidence}
            </span>
          </div>
          <h2>{d.headline}</h2>
          <div className="flex wrap">
            {d.sectors.map((k: string) => (
              <button
                className="tag"
                key={k}
                onClick={() => apply({ sector: k })}
              >
                {k}
              </button>
            ))}
            {d.editorial !== "published" && (
              <b className="warn">{d.editorial}</b>
            )}
          </div>
          {d.facts.change_bps != null && (
            <p>
              {d.facts.previous}% → {d.facts.current}% · {d.facts.change_bps}{" "}
              bps
            </p>
          )}
          {["corrected", "retracted"].includes(d.editorial) && (
            <p className="warn">{d.history?.[0]?.reason}</p>
          )}
          <a className="primary" href={d.url} target="_blank" rel="noreferrer">
            View original source <ArrowUpRight />
          </a>
          {!!d.earlier_decisions?.length && (
            <section>
              <h4>
                Earlier official releases <span>{tz}</span>
              </h4>
              {d.earlier_decisions.map((earlier: Row) => (
                <button
                  className="ref release"
                  key={earlier.event_id}
                  onClick={() => navigate(6, earlier.event_id)}
                >
                  <b>
                    {earlier.publisher} ·{" "}
                    {clock(earlier.source_published_at, false)} ·{" "}
                    {span(
                      (Date.parse(d.source_published_at) -
                        Date.parse(earlier.source_published_at)) /
                        1000,
                    )}{" "}
                    earlier
                  </b>
                  {earlier.headline} <ChevronRight />
                </button>
              ))}
            </section>
          )}
          <section>
            <h4>
              Timeline <span>{tz}</span>
            </h4>
            {[
              [d.source_published_at, d.publisher + " published"],
              [d.source_updated_at, "Source updated"],
              [d.first_seen_at, "Pulsewire first saw"],
              [d.validated_at, "Validated"],
            ]
              .filter((x, i) => x[0] || i === 0)
              .map(([s, k]) => (
                <div key={k} className="kv">
                  <span>{k}</span>
                  <b>{when(s)}</b>
                </div>
              ))}
            {d.source_published_at?.includes("T") && d.revision === 1 && (
              <div className="kv">
                <span>
                  {d.backfill ? "Age at import" : "Publication to detection"}
                </span>
                <b>
                  {Date.parse(d.first_seen_at) <
                  Date.parse(d.source_published_at)
                    ? "Check source clock"
                    : span(
                        (Date.parse(d.first_seen_at) -
                          Date.parse(d.source_published_at)) /
                          1000,
                      )}
                </b>
              </div>
            )}
            {d.time_precision !== "exact" && (
              <p className="note">
                {d.time_precision === "source timezone assumed"
                  ? "Publisher time interpreted in " +
                    sources.find((s) => s.id === d.source)?.timezone
                  : "Publication precision · " + d.time_precision}
              </p>
            )}
            {d.backfill && (
              <p className="note">Historical import · excluded from Flash</p>
            )}
          </section>
          <section>
            <h4>Evidence & context</h4>
            {d.conflict_with && (
              <button
                className="ref warn"
                onClick={() => navigate(6, d.conflict_with)}
              >
                Compare previous record <ChevronRight />
              </button>
            )}
            <p>
              {d.entities[0]} · {d.why_flagged.join(" · ")}
            </p>
            {Object.entries({
              Action: d.action,
              Speaker: d.facts.speaker,
              Previous: d.facts.previous,
              Current: d.facts.current,
              Amount: d.facts.amount,
              "Change (bps)": d.facts.change_bps,
              Effective: d.facts.effective_at,
              Period: d.facts.period,
            })
              .filter(([_, val]) => val != null && val !== "unknown")
              .map(([k, val]) => (
                <div className="kv" key={k}>
                  <span>{k}</span>
                  <b>
                    {String(val)}
                    {["Previous", "Current"].includes(k) ? d.facts.unit : ""}
                  </b>
                </div>
              ))}
            <p className="note">
              {d.facts.location} · {d.evidence} · {d.origin_count || 1}{" "}
              publisher {d.origin_count > 1 ? "families" : "family"}
            </p>
            {d.origins?.map((o: Row, i: number) => (
              <a
                key={i}
                className="ref"
                target="_blank"
                rel="noreferrer"
                href={o.url}
              >
                {o.source.toUpperCase()} · {o.headline} <ExternalLink />
              </a>
            ))}
          </section>
          {full && (
            <>
              <section>
                <h4>Top terms · {d.model}</h4>
                {d.keywords?.join(" · ")}
                <p className="note">
                  Sector tags reflect possible relevance, not price forecasts.
                </p>
                <button
                  className="outline"
                  onClick={async () => {
                    const r = await api("/v1/news/" + sid + "/subject");
                    Subject(
                      r.subject ||
                        (r.enabled
                          ? "No supported span returned"
                          : "Optional local language model is off"),
                    );
                  }}
                >
                  Extract subject
                </button>
                <p>{subject}</p>
              </section>
              <section>
                <h4>Revision history</h4>
                {d.history?.map((r: Row) => (
                  <p key={r.seq}>
                    v{r.revision} · {r.kind} · {when(r.created)}
                    <br />
                    {r.reason} · {r.actor}
                  </p>
                ))}
              </section>
            </>
          )}
          {d.related?.length > 0 && (
            <section>
              <h4>Related coverage</h4>
              {d.related.map((r: Row) => (
                <button
                  key={r.event_id}
                  className="ref"
                  onClick={() => navigate(6, r.event_id)}
                >
                  {r.headline} <ChevronRight />
                </button>
              ))}
            </section>
          )}
          <div className="flex wrap">
            {!full && (
              <button
                className="outline"
                onClick={() => navigate(6, d.event_id)}
              >
                Full evidence <ArrowUpRight />
              </button>
            )}
            <button
              className="outline"
              onClick={() =>
                launch("review", {
                  event_id: d.event_id,
                  revision: d.revision,
                  action: "hold",
                  headline: d.headline,
                })
              }
            >
              Review
            </button>
          </div>
          {full && <p className="note">Event ID · {d.event_id}</p>}
        </div>
      </article>
    );
  }
  function line(d: Row) {
    const t = stamp(d),
      fresh = since(t) < 1800 && since(t) >= 0 && !d.backfill;
    return (
      <div
        key={d.event_id}
        data-event={d.event_id}
        className={
          "row " +
          (sid === d.event_id && drawer ? "chosen " : "") +
          (fresh ? "fresh" : "")
        }
      >
        <button className="rowmain" onClick={() => select(d)}>
          <div className="when">
            <b>{t?.length > 10 ? clock(t) : date(t)}</b>
            <small>
              {t?.length > 10 ? date(t) : t ? "Date only" : "Unknown"}
            </small>
          </div>
          <div className="copy">
            <strong>
              {d.priority === "flash" &&
                since(d.source_published_at) <= flashWindow && <em>Flash </em>}
              {d.editorial !== "published" && <em>{d.editorial} </em>}
              {d.headline}
            </strong>
            {v === 3 && (
              <p className="note">
                {d.facts.speaker || d.entities[0]} ·{" "}
                {d.action === "unknown" ? d.evidence : d.action}
              </p>
            )}
            {!compact && (
              <div className="meta">
                <Flag c={d.country} />
                <b>{d.publisher}</b>
                {d.evidence === "publisher report" ? (
                  <span title="Attributed reporting">Report</span>
                ) : (
                  <ShieldCheck className="teal" />
                )}
                <i />
                {d.sectors.slice(0, 2).map((k: string) => (
                  <span className="tag" key={k}>
                    {k}
                  </span>
                ))}
                <span
                  className="age"
                  title={
                    d.publisher +
                    " · " +
                    when(t) +
                    " / First seen · " +
                    when(d.first_seen_at) +
                    " " +
                    tz
                  }
                >
                  {t?.length > 10
                    ? (d.source_updated_at &&
                      d.source_updated_at !== d.source_published_at
                        ? "Updated "
                        : "Published ") + ago(t)
                    : t
                      ? "Date only"
                      : "Time unknown"}
                </span>
              </div>
            )}
          </div>
        </button>
        <Icon
          title={saved.includes(d.event_id) ? "Remove bookmark" : "Bookmark"}
          active={saved.includes(d.event_id)}
          click={() => star(d.event_id)}
        >
          <Bookmark
            fill={saved.includes(d.event_id) ? "currentColor" : "none"}
          />
        </Icon>
      </div>
    );
  }
  const nav = (
    <aside className={menu ? "show" : ""}>
      <div className="brand">
        <svg width="34" height="34" viewBox="0 0 36 36">
          <rect width="36" height="36" rx="10" fill="var(--green)" />
          <path
            d="M5 20h6l4-11 6 18 4-11 2 4h4"
            fill="none"
            stroke="#081a19"
            strokeWidth="2.8"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
        Pulsewire
      </div>
      <nav>
        <h5>Workspace</h5>
        {labels.map((label, i) => {
          const Mark = icons[i];
          return (
            <React.Fragment key={i}>
              {i === 7 && <h5>System</h5>}
              <button
                className={v === i ? "active" : ""}
                onClick={() => navigate(i)}
              >
                <Mark />
                {label}
                {i === 7 &&
                sources.length > 0 &&
                active.length < sources.length ? (
                  <span className="amberdot" />
                ) : (
                  <kbd>{i + 1}</kbd>
                )}
              </button>
            </React.Fragment>
          );
        })}
        <h5>
          Watchlists
          <Icon
            title="New watchlist"
            click={() => launch("watchlists", filters)}
          >
            <Plus />
          </Icon>
        </h5>
        <button
          onClick={() => apply({ saved: true })}
          className={filters.saved ? "active" : ""}
        >
          <Bookmark />
          Saved stories <small>{saved.length}</small>
        </button>
        {rules.map((r) => (
          <div key={r.id} className="flex">
            <button onClick={() => apply(r)}>
              <span className="sq" />
              {r.name}
            </button>
            <Icon title="Edit list" click={() => launch("watchlists", r)}>
              <Pencil />
            </Icon>
          </div>
        ))}
        <button onClick={() => launch("watchlists", filters)} className="sub">
          <Plus />
          Create watchlist
        </button>
      </nav>
      <div className="bottom">
        <button onClick={() => navigate(7)} className="coverage">
          <span>
            <Activity />
            Source health
            <b>
              {active.length}/{sources.length}
            </b>
          </span>
          <div>
            {sources.map((s) => (
              <i
                key={s.id}
                title={s.id + " · " + s.status}
                className={s.status}
              />
            ))}
          </div>
          <small>Checked {latestCheck ? ago(latestCheck) : "—"}</small>
        </button>
        <button className="settings" onClick={() => launch("settings")}>
          <Settings2 />
          Settings <ChevronRight />
        </button>
      </div>
    </aside>
  );
  const streamHeader = (
    <div className="filters">
      <Picker
        label="All regions"
        value={regions[filters.country] || ""}
        options={Object.values(regions)}
        change={(x) =>
          set({ country: countries.find((k) => regions[k] === x) || "" })
        }
      />
      <Picker
        label="All sectors"
        value={filters.sector}
        options={sectors}
        change={(x) => set({ sector: x })}
      />
      <Picker
        label="All sources"
        value={filters.publisher}
        options={pubs}
        change={(x) => set({ publisher: x })}
      />
      <Icon
        title="More filters"
        active={more || filters.priority || filters.evidence}
        click={() => More(!more)}
      >
        <SlidersHorizontal />
      </Icon>
      {filtersOn && (
        <button className="reset" onClick={() => set(blank)}>
          Reset
        </button>
      )}
      <div className="spacer" />
      <Icon
        title="Compact rows"
        active={compact}
        click={() => {
          localStorage.compact = JSON.stringify(!compact);
          Compact(!compact);
        }}
      >
        <List />
      </Icon>
      <Icon
        title="Story panel"
        active={drawer}
        click={() => {
          Drawer(!drawer);
          Open(!drawer);
        }}
      >
        <PanelRight />
      </Icon>
    </div>
  );
  const extra = more && (
    <div className="filters wrap">
      <Picker
        label="Priority"
        value={filters.priority}
        options={["flash", "bulletin", "standard"]}
        change={(x) => set({ priority: x })}
      />
      <Picker
        label="Evidence"
        value={filters.evidence}
        options={["official record", "verified statement", "publisher report"]}
        change={(x) => set({ evidence: x })}
      />
      <button
        className="outline"
        onClick={() =>
          set({ sort: filters.sort === "latest" ? "arrival" : "latest" })
        }
      >
        {filters.sort === "latest" ? "By publication" : "By arrival"}
      </button>
      <button className="outline" onClick={() => launch("watchlists", filters)}>
        Save filters
      </button>
    </div>
  );
  function operations() {
    return (
      <div className="scroll padded">
        <div className="tabs">
          <b>{active.length} healthy feeds</b>
          <span className="note">
            {sources.length - active.length} need attention
          </span>
          <div className="spacer" />
          <button className="outline" onClick={sync}>
            <RefreshCw />
            Refresh
          </button>
          <button
            className="outline"
            onClick={() => launch(token ? "history" : "unlock")}
          >
            <Lock />
            {token ? "Alert history" : "Unlock"}
          </button>
        </div>
        {metrics.counts && (
          <div className="stats">
            {Object.entries(metrics.counts).map(([k, val]) => (
              <div key={k}>
                <h4>{k}</h4>
                <strong>{String(val)}</strong>
              </div>
            ))}
          </div>
        )}
        <h4>Source monitor</h4>
        {sources.map((s) => (
          <details key={s.id}>
            <summary>
              <Flag c={s.country} />
              <b>{s.publisher}</b>
              <span>{s.topic}</span>
              <span className="spacer" />
              <small>{s.count ?? "—"} items</small>
              <b className={"state " + s.status}>{s.status}</b>
            </summary>
            <p>
              {s.owner} · {s.interval}s minimum · {s.timezone}
            </p>
            <p>
              Last check {when(s.checked)} · Last new item {when(s.last_new)}
            </p>
            <p>
              Last success {when(s.success)} · Next check {when(s.next)} · HTTP{" "}
              {s.http || "—"}
            </p>
            <p className="warn">{s.error}</p>
            {metrics.sources?.[s.id] && (
              <>
                <p>
                  p50 / p95 / p99 in ms · {metrics.sources[s.id].backfill}{" "}
                  historical · {metrics.sources[s.id].imprecise} imprecise
                </p>
                {["detection_ms", "validation_ms", "render_ms"].map((k) => {
                  const a = metrics.sources[s.id][k];
                  return (
                    <p key={k}>
                      {k} · {a.n} samples ·{" "}
                      {[a.p50, a.p95, a.p99].map((n) => n ?? "—").join(" / ")}
                    </p>
                  );
                })}
              </>
            )}
            <div className="flex">
              <a
                className="outline"
                href={s.discovery}
                target="_blank"
                rel="noreferrer"
              >
                Publisher <ExternalLink />
              </a>
              <button
                className="outline"
                onClick={() =>
                  token
                    ? mutate("/v1/sources/" + s.id + "/retry", "POST")
                    : launch("unlock")
                }
              >
                Retry
              </button>
            </div>
          </details>
        ))}
        <h4>Coverage gaps</h4>
        {Object.keys(gaps).map((k) => (
          <a
            className="ref"
            key={k}
            href={gaps[k][0]}
            target="_blank"
            rel="noreferrer"
          >
            <b>{k}</b> · {gaps[k][1]} <ExternalLink />
          </a>
        ))}
        <h4>Review queue & audit</h4>
        {token && metrics.start && (
          <p className="note">
            Up to 5,000 revisions from {when(metrics.start)} to{" "}
            {when(metrics.end)} · {metrics.corrections} corrections. Detection
            excludes historical imports. Render timing requires synchronized
            clocks.
          </p>
        )}
        {review.failed?.map((x: Row) => (
          <button
            className="ref"
            key={x.id}
            onClick={() =>
              mutate("/v1/review/failed/" + x.id + "/replay", "POST")
            }
          >
            Replay · {x.error} · {x.item.headline} <RefreshCw />
          </button>
        ))}
        {!token ? (
          <button className="outline" onClick={() => launch("unlock")}>
            Unlock operator tools
          </button>
        ) : (
          <>
            {!review.held?.length && <p>No pending reviews.</p>}
            {review.held?.map((r: Row) => (
              <button
                className="ref"
                key={r.event_id}
                onClick={() =>
                  r.editorial === "merged"
                    ? launch("review", {
                        event_id: r.event_id,
                        revision: r.revision,
                        action: "split",
                      })
                    : navigate(6, r.event_id)
                }
              >
                {r.editorial} · {r.headline} <ChevronRight />
              </button>
            ))}
            {review.audit?.map((r: Row) => (
              <p key={r.time}>
                {when(r.time)} · {r.kind} · {r.reason} · {r.headline}
              </p>
            ))}
          </>
        )}
      </div>
    );
  }
  function field(k: string, label: string, opts?: string[], type = "text") {
    return (
      <label className="field">
        {label}
        {opts ? (
          <select
            value={form[k] || ""}
            onChange={(e) => Form({ ...form, [k]: e.target.value })}
          >
            <option value="">Any</option>
            {opts.map((x) => (
              <option key={x}>{x}</option>
            ))}
          </select>
        ) : (
          <input
            type={type}
            value={form[k] ?? ""}
            onChange={(e) =>
              Form({
                ...form,
                [k]:
                  type === "number" ? Number(e.target.value) : e.target.value,
              })
            }
          />
        )}
      </label>
    );
  }

  function dialog() {
    const name: Row = {
      alerts: "Alert rule",
      watchlists: "Watchlist",
      settings: "Workspace settings",
      unlock: "Operator access",
      history: "Notifications",
      review: "Editorial review",
    };
    return (
      <div className="overlay" onMouseDown={() => Modal("")}>
        <div
          className="dialog"
          role="dialog"
          aria-modal="true"
          onMouseDown={(e) => e.stopPropagation()}
        >
          <div className="bar">
            <h3>{name[modal]}</h3>
            <Icon title="Close" click={() => Modal("")}>
              <X />
            </Icon>
          </div>
          {modal === "unlock" && (
            <form
              onSubmit={async (e) => {
                e.preventDefault();
                sessionStorage.token = key.trim();
                try {
                  await api("/metrics");
                  Token(sessionStorage.token);
                  Key("");
                  Modal("");
                  sync();
                  say("Operator tools unlocked");
                } catch {
                  sessionStorage.removeItem("token");
                  say("Check your operator key");
                }
              }}
            >
              <p>
                Copy your private key from <code>data/operator.key</code> in the
                project folder. It stays in this browser tab until locked.
              </p>
              <input
                autoFocus
                aria-label="Operator key"
                type="password"
                value={key}
                onChange={(e) => Key(e.target.value)}
              />
              <button className="primary">Unlock</button>
            </form>
          )}
          {modal === "settings" && (
            <>
              <h4>Display</h4>
              <div className="flex wrap">
                <button
                  className="outline"
                  onClick={() => Mode(mode === "light" ? "dark" : "light")}
                >
                  {mode === "light" ? <Moon /> : <Sun />}Switch theme
                </button>
                <button
                  className="outline"
                  onClick={() => {
                    localStorage.art = JSON.stringify(!pictures);
                    Pictures(!pictures);
                  }}
                >
                  <ImageIcon />
                  Illustrations {pictures ? "on" : "off"}
                </button>
                <Picker
                  label="Timezone"
                  value={zone}
                  options={zones}
                  change={(z) => {
                    zone = z || zones[0];
                    localStorage.zone = zone;
                    Time(Date.now());
                  }}
                />
              </div>
              <h4>Keyboard</h4>
              <p>
                1–8 switch screens · J/K navigate · / search · Space pauses ·
                Esc closes
              </p>
              <h4>Local desk</h4>
              <div className="flex wrap">
                <button
                  className="outline"
                  onClick={() => {
                    if (token) {
                      sessionStorage.removeItem("token");
                      location.reload();
                    } else launch("unlock");
                  }}
                >
                  <Lock />
                  {token ? "Lock desk" : "Operator access"}
                </button>
                <a className="outline" href="/docs" target="_blank">
                  API docs <ExternalLink />
                </a>
              </div>
              <p>
                Personal use · no external redistribution. Illustrations are
                decorative.
              </p>
            </>
          )}
          {modal === "history" && (
            <>
              <button
                className="outline"
                onClick={() => launch("alerts", filters)}
              >
                <Plus />
                New alert
              </button>
              {alerts.map((a) => (
                <button
                  key={a.id}
                  className="ref"
                  onClick={() => launch("alerts", a)}
                >
                  {a.name} <Pencil />
                </button>
              ))}
              <h4>Delivery history</h4>
              {!messages.length && <p>No deliveries yet.</p>}
              {messages.map((m, i) => (
                <button
                  className="ref"
                  key={i}
                  onClick={() => navigate(6, m.event_id)}
                >
                  {m.name} · {m.editorial} · {m.headline} · {when(m.created)}
                </button>
              ))}
            </>
          )}
          {modal === "review" && (
            <>
              {field("action", "Action", [
                "hold",
                "approve",
                "correct",
                "retract",
                "merge",
                "split",
              ])}
              {form.action === "correct" &&
                field("headline", "Corrected headline")}
              {form.action === "merge" && field("target", "Target event ID")}
              {field("reason", "Reason for audit log")}
              <button
                className="primary"
                onClick={() =>
                  mutate("/v1/review/" + form.event_id, "POST", form)
                }
              >
                Apply revision
              </button>
            </>
          )}
          {["alerts", "watchlists"].includes(modal) && (
            <>
              {field("name", "Name")}
              {field("q", "Words in story")}
              <div className="grid2">
                {field("country", "Country", countries)}
                {field("sector", "Sector", sectors)}
                {field("publisher", "Publisher", pubs)}
                {field("priority", "Priority", [
                  "flash",
                  "bulletin",
                  "standard",
                ])}
              </div>
              {modal === "alerts" && (
                <>
                  <p>
                    Quiet hours in {zone} · use 0–23. Equal hours disable quiet
                    mode.
                  </p>
                  <div className="grid2">
                    {field("quiet_start", "Start", undefined, "number")}
                    {field("quiet_end", "End", undefined, "number")}
                  </div>
                  <label>
                    <input
                      type="checkbox"
                      checked={!!form.desktop}
                      onChange={async (e) => {
                        const enabled =
                          e.target.checked &&
                          "Notification" in window &&
                          (await Notification.requestPermission()) ===
                            "granted";
                        Form({ ...form, desktop: enabled });
                      }}
                    />{" "}
                    Desktop notifications while open
                  </label>
                </>
              )}
              <button
                className="primary"
                onClick={() =>
                  mutate(
                    "/v1/" + modal + (form.id ? "/" + form.id : ""),
                    form.id ? "PUT" : "POST",
                    { ...form, timezone: zone },
                  )
                }
              >
                Save
              </button>
              {form.id && (
                <button
                  className="outline"
                  onClick={() =>
                    mutate("/v1/" + modal + "/" + form.id, "DELETE")
                  }
                >
                  <Trash2 />
                  Delete
                </button>
              )}
            </>
          )}
        </div>
      </div>
    );
  }
  return (
    <div className={"app " + (demo ? "demo" : "")}>
      {menu && <div className="veil" onClick={() => MenuOpen(false)} />}
      {nav}
      <main>
        <header>
          <div className="hamb">
            <Icon title="Navigation" click={() => MenuOpen(!menu)}>
              <Menu />
            </Icon>
          </div>
          <div className="search">
            <Search />
            <input
              aria-label="Search news"
              placeholder="Search news, sources, sectors..."
              ref={input}
              value={filters.q || ""}
              onChange={(e) => {
                if (v >= 5) apply({ q: e.target.value });
                else set({ q: e.target.value });
              }}
            />
            {filters.q ? (
              <Icon title="Clear search" click={() => set({ q: "" })}>
                <X />
              </Icon>
            ) : (
              <kbd>/</kbd>
            )}
          </div>
          <div className="spacer" />
          {demo && <strong className="warn">DEMO</strong>}
          <div className={"status " + (connected && !paused ? "" : "offline")}>
            <i />
            {status}
          </div>
          <button className="time" onClick={() => launch("settings")}>
            {clock(now)} <small>{tz}</small>
          </button>
          <Icon title="Alerts" click={() => launch("history")}>
            <Bell />
          </Icon>
        </header>
        {(!connected ||
          paused ||
          !!err ||
          (!!sources.length && !active.length)) &&
          !loading && (
            <div className="banner">
              {paused
                ? "Updates paused"
                : !active.length
                  ? "No active feeds · cached results"
                  : "Disconnected · cached results"}{" "}
              · last check {when(latestCheck)}
            </div>
          )}
        <div className="title">
          <h1>{labels[v]}</h1>
          {v < 5 && <span className="count">{visible.length}</span>}
          <div className="spacer" />
          {tools}
        </div>
        {v === 7 ? (
          operations()
        ) : v === 5 ? (
          <div className="scroll padded">
            <h4>Release schedule · {tz}</h4>
            {calendar.filter((c) => c.state === "delayed").length > 0 && (
              <p className="warn">
                One or more releases have not been detected. Check the source
                monitor.
              </p>
            )}
            {calendar.map((c) => (
              <div className="cal" key={c.id}>
                <div>
                  <b>{date(c.date_only ? c.local : c.at, true)}</b>
                  <small>
                    {c.date_only ? "Date only" : clock(c.at, false) + " " + tz}
                  </small>
                </div>
                <div>
                  <a href={c.url} target="_blank" rel="noreferrer">
                    {c.title} <ExternalLink />
                  </a>
                  <small>
                    {c.source.toUpperCase()} · {c.state} · {c.timezone}
                    {c.actual
                      ? " · actual " + c.actual + " · previous " + c.previous
                      : ""}
                  </small>
                </div>
                {c.event_id ? (
                  <button
                    className="outline"
                    onClick={() => navigate(6, c.event_id)}
                  >
                    Details
                  </button>
                ) : (
                  <span>
                    {!c.date_only && since(c.at) < 0
                      ? "In " + span(-since(c.at))
                      : c.state}
                  </span>
                )}
              </div>
            ))}
            {!calendar.length && (
              <Quiet title="No scheduled releases" icon={CalendarDays} />
            )}
          </div>
        ) : v === 6 ? (
          <div className="scroll padded">
            {detail ? (
              evidence(detail, true)
            ) : (
              <Quiet
                title="Select a story"
                hint="Open a headline on the wire to inspect its sources."
              />
            )}
          </div>
        ) : (
          <div className={"split " + (drawer && detail ? "" : "single")}>
            <div className="wire">
              {v === 2 && (
                <div className="tabs">
                  {[5, 15, 60, 1440].map((n) => (
                    <button
                      className={n === minutes ? "on" : ""}
                      key={n}
                      onClick={() => Minutes(n)}
                    >
                      {n === 1440 ? "24 hours" : n + " min"}
                    </button>
                  ))}
                  <span className="note">As of {clock(now)}</span>
                </div>
              )}
              {v === 4 && (
                <div className="tabs sector">
                  {[...new Set(["Banking", "Rates", "Bonds", ...sectors])].map(
                    (s) => (
                      <button
                        key={s}
                        className={filters.sector === s ? "on" : ""}
                        onClick={() =>
                          set({ sector: filters.sector === s ? "" : s })
                        }
                      >
                        {s} · {rows.filter((d) => d.sectors.includes(s)).length}
                      </button>
                    ),
                  )}
                </div>
              )}
              {streamHeader}
              {extra}
              <div className="cols">
                <span>Time · {tz}</span>
                <span>
                  {v === 4
                    ? "News volume · headlines"
                    : v === 3
                      ? "Statements & decisions"
                      : "Headline"}
                </span>
                <button
                  onClick={() =>
                    set({
                      sort: filters.sort === "latest" ? "arrival" : "latest",
                    })
                  }
                >
                  {filters.sort === "latest" ? "Latest" : "Arrival"}{" "}
                  <ArrowDown />
                </button>
              </div>
              {!!pending && (
                <button
                  className="pending"
                  onClick={() => {
                    Paused(false);
                    release();
                  }}
                >
                  {pending} new · Show updates <ArrowUp />
                </button>
              )}
              <div
                className={
                  "scroll stories " +
                  (v === 1 ? "flashes " : "") +
                  (compact ? "compact" : "")
                }
                ref={list}
              >
                {visible.slice(0, max).map(line)}
                {max < visible.length && (
                  <button
                    className="outline load"
                    onClick={() => Max(max + 150)}
                  >
                    Show more
                  </button>
                )}
                {!visible.length && (
                  <Quiet
                    icon={v === 1 ? Zap : Radio}
                    title={
                      loading
                        ? "Connecting to feeds…"
                        : v === 1
                          ? "No active flashes"
                          : v === 2
                            ? "No releases in this window"
                            : "No matching stories"
                    }
                    hint={
                      loading
                        ? ""
                        : v === 1
                          ? "Fresh, material decisions and corrections will appear here."
                          : v === 2
                            ? "Only releases with a known publication time qualify."
                            : "Adjust the filters or check source health."
                    }
                  >
                    {filtersOn && (
                      <button className="outline" onClick={() => set(blank)}>
                        Clear filters
                      </button>
                    )}
                  </Quiet>
                )}
              </div>
            </div>
            {drawer && detail && (
              <div
                className={"panel " + (open ? "opened" : "")}
                key={detail.event_id}
              >
                {evidence(detail)}
              </div>
            )}
          </div>
        )}
        <footer>
          <span>
            <i className={connected ? "healthy" : ""} />
            {connected ? "Stream connected" : "Stream offline"}
          </span>
          <span>Last check {clock(latestCheck)}</span>
          <div className="spacer" />
          <span>{date(now, true)}</span>
          <a href="/docs" target="_blank">
            API <ArrowUpRight />
          </a>
        </footer>
      </main>
      {modal && dialog()}
      {toast && (
        <div className="toast" role="alert">
          {toast}
        </div>
      )}
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
