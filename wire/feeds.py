"""Read only the reviewed publisher endpoints. Resolve and validate every destination."""

import asyncio
import ipaddress
import html
import re
import ssl
import random
import time
from collections import defaultdict
from urllib.parse import urljoin, urlsplit, urlunsplit, parse_qsl, urlencode
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import aiohttp
from aiohttp.resolver import ThreadedResolver
from dateutil.parser import parse
from defusedxml import ElementTree as ET
from .config import SOURCES, utc, now, age, DEMO


class PublicDNS(ThreadedResolver):
    async def resolve(self, *a, **kw):
        rows = await super().resolve(*a, **kw)
        if not rows or any(not ipaddress.ip_address(x["host"]).is_global for x in rows):
            raise ValueError("Non-public DNS result")
        return rows


def safe(url, src):
    u = urlsplit(urljoin(src["url"], url.strip()))
    if (
        u.scheme not in ("https", "http")
        or not u.hostname
        or u.username
        or u.password
        or u.port not in (None, 80, 443)
        or not (u.hostname == src["domain"] or u.hostname.endswith("." + src["domain"]))
        or "\\" in url
    ):
        raise ValueError("Off-domain URL")
    query = urlencode(
        [
            (k, v)
            for k, v in parse_qsl(u.query, keep_blank_values=True)
            if not k.lower().startswith(("utm_", "fbclid", "gclid"))
        ]
    )
    return urlunsplit(("https", u.hostname, u.path, query, ""))


def stamp(raw, tz):
    if not raw:
        return None, "unknown"
    try:
        if not re.search(r"\d{1,2}:\d\d", raw):
            return parse(re.sub(r"\s+[+-]\d{4}$", "", raw)).date().isoformat(), "day"
        t = parse(raw)
        precision = "exact"
        if not t.tzinfo:
            t = t.replace(tzinfo=ZoneInfo(tz))
            if t.utcoffset() != t.replace(fold=1).utcoffset():
                return None, "ambiguous"
            precision = "source timezone assumed"
        return utc(t), precision
    except (OverflowError, ValueError):
        return None, "unknown"


def clean(v):
    return " ".join(re.sub("<[^>]*>", " ", html.unescape(v or "")).split())[:650]


def official_index(raw, src, received):
    from html.parser import HTMLParser

    class Index(HTMLParser):
        def __init__(self):
            super().__init__()
            self.result = []
            self.heading = False
            self.link = None
            self.title = ""

        def handle_starttag(self, tag, attrs):
            a = dict(attrs)
            if tag == "h2":
                self.heading = "wp-block-post-title" in a.get("class", "")
            if tag == "a" and self.heading and a.get("href"):
                self.link = safe(a["href"], src)
                self.title = ""
            if tag == "time" and self.link and self.title:
                rawtime = a.get("datetime")
                pub, prec = stamp(rawtime, src["timezone"])
                self.result.append(
                    dict(
                        source=src["id"],
                        url=self.link,
                        native=self.link,
                        headline=clean(self.title),
                        raw_time=rawtime,
                        source_published_at=pub,
                        source_updated_at=None,
                        time_precision=prec,
                        fetched_at=received,
                    )
                )
                self.link = None

        def handle_endtag(self, tag):
            if tag == "h2":
                self.heading = False

        def handle_data(self, text):
            if self.heading and self.link:
                self.title += text

    parser = Index()
    parser.feed(raw.decode("utf8"))
    if not parser.result:
        raise ValueError("Announcement page format changed")
    return parser.result, 0


def report_index(raw, src, received):
    from html.parser import HTMLParser

    class Report(HTMLParser):
        def __init__(self):
            super().__init__()
            self.items = []
            self.date = ""
            self.reading = False
            self.entry = False

        def handle_starttag(self, tag, attrs):
            attr = dict(attrs)
            if tag == "p" and "colorPrimary" in attr.get("class", ""):
                self.date = ""
                self.reading = True
            if tag == "h3":
                self.entry = "entry-title" in attr.get("class", "")
            if self.entry and tag == "a" and attr.get("href") and attr.get("title"):
                title = clean(attr["title"])
                link = safe(attr["href"], src)
                p, prec = stamp(self.date, src["timezone"])
                if title and p:
                    self.items.append(
                        dict(
                            source=src["id"],
                            native=link,
                            url=link,
                            headline=title,
                            fetched_at=received,
                            source_published_at=p,
                            time_precision=prec,
                            source_updated_at=None,
                            raw_time=self.date,
                        )
                    )
                self.date = ""

        def handle_endtag(self, tag):
            if tag == "p":
                self.reading = False
            if tag == "h3":
                self.entry = False

        def handle_data(self, v):
            if self.reading:
                self.date += v.strip()

    parser = Report()
    parser.feed(raw.decode("utf8"))
    if not parser.items:
        raise ValueError("News index layout changed")
    # Keep non-business desks focused on market-moving developments.
    if src["topic"] != "Business":
        import re
        from .config import REG

        topics = (
            "|".join(REG["sectors"].values())
            + r"|conflict|ceasefire|missile|blockade|war\b|earthquake|cyclone|export|import|invest|treaty"
        )
        return [
            row
            for row in parser.items
            if re.search(r"\b(?:" + topics + ")", row["headline"], re.I)
        ], 0
    return parser.items, 0


def parse_feed(raw, src, received):
    if src.get("method") == "News index":
        return report_index(raw, src, received)
    if src.get("method") == "Public HTML":
        return official_index(raw, src, received)
    root = ET.fromstring(raw, forbid_dtd=True)
    for e in root.iter():
        e.tag = e.tag.split("}")[-1].lower()
    if root.tag not in ("feed", "rss", "rdf"):
        raise ValueError("Expected RSS or Atom")
    result = []
    skipped = 0
    for el in (root.findall(".//item") + root.findall(".//entry"))[:250]:

        def field(*names):
            for n in names:
                a = el.find(n)
                if a is not None and a.text:
                    return a.text.strip()
            return ""

        title = clean(field("title"))
        href = field("link") or next(
            (
                a.get("href")
                for a in el.findall("link")
                if a.get("rel", "alternate") == "alternate"
            ),
            "",
        )
        if not title or not href:
            skipped += 1
            continue
        try:
            url = safe(href, src)
        except ValueError:
            skipped += 1
            continue
        native = field("guid", "id") or url
        if src["publisher"] == "PIB":
            from .pib import release_id

            rid = release_id(url)
            if rid:
                native = "pib:" + rid
        rawtime = field("pubdate", "published", "date")
        updated = field("updated")
        pub, prec = stamp(rawtime, src["timezone"])
        changed, _ = stamp(updated, src["timezone"])
        result.append(
            dict(
                source=src["id"],
                url=url,
                native=native,
                headline=title,
                raw_time=rawtime or None,
                source_published_at=pub,
                source_updated_at=changed,
                time_precision=prec,
                fetched_at=received,
            )
        )
    if skipped and not result:
        raise ValueError("No valid on-domain entries")
    return result, skipped


def retry_seconds(value):
    if not value:
        return 0
    if value.strip().isdigit():
        return int(value)
    try:
        return max(0, (parse(value) - now()).total_seconds())
    except Exception:
        return 0


def session():
    return aiohttp.ClientSession(
        connector=aiohttp.TCPConnector(
            resolver=PublicDNS(), ssl=ssl.create_default_context(), limit_per_host=1
        ),
        timeout=aiohttp.ClientTimeout(total=15),
        headers={
            "User-Agent": "Pulsewire/1.0 (personal RSS reader)",
            "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml, */*;q=0.1",
        },
    )


locks = defaultdict(asyncio.Lock)
last = defaultdict(float)
blocked_until = defaultdict(float)


async def fetch_page(client, s, previous):
    domain = s["domain"]
    async with locks[domain]:
        remaining = blocked_until[domain] - time.monotonic()
        if remaining > 0:
            return {"http": 429, "wait": remaining, "checked": utc()}, []
        await asyncio.sleep(max(0, 2 - (time.monotonic() - last[domain])))
        last[domain] = time.monotonic()
        url = safe(s["url"], s)
        headers = {
            k: previous[f]
            for k, f in [("If-None-Match", "etag"), ("If-Modified-Since", "modified")]
            if previous.get(f)
        }
        for _ in range(4):
            async with client.get(url, headers=headers, allow_redirects=False) as r:
                if r.status in (301, 302, 303, 307, 308):
                    url = safe(urljoin(url, r.headers["Location"]), s)
                    continue
                meta = {
                    "http": r.status,
                    "checked": utc(),
                    "wait": retry_seconds(r.headers.get("Retry-After")),
                }
                if r.status in (401, 403, 429) or meta["wait"]:
                    blocked_until[domain] = time.monotonic() + max(
                        meta["wait"], 86400 if r.status in (401, 403) else s["interval"]
                    )
                ttl = re.search(r"max-age=(\d+)", r.headers.get("Cache-Control", ""))
                meta["wait"] = max(meta["wait"], int(ttl[1]) if ttl else 0)
                if r.status == 304:
                    return meta, None
                if r.status != 200:
                    return {**meta, "count": 0}, []
                raw = bytearray()
                async for chunk in r.content.iter_chunked(65536):
                    raw.extend(chunk)
                    if len(raw) > 4_000_000:
                        raise ValueError("Oversize XML")
                received = utc()
                if s["method"] == "PIB decisions":
                    from .pib import index, detail

                    if s.get("release"):
                        meta.update(
                            etag=r.headers.get("ETag"),
                            modified=r.headers.get("Last-Modified"),
                        )
                        return meta, detail(bytes(raw), s, url, received)
                    return meta, index(bytes(raw), s)
                items, skipped = parse_feed(bytes(raw), s, received)
                meta.update(
                    skipped=skipped,
                    etag=r.headers.get("ETag"),
                    modified=r.headers.get("Last-Modified"),
                    wait=meta["wait"],
                    count=len(items),
                )
                return meta, items
        raise ValueError("Redirect limit")


async def fetch(client, s, previous, accept=None):
    """Await durable handling before fetching another detail. A probe has no sink."""
    meta, rows = await fetch_page(client, s, previous)
    if s["method"] != "PIB decisions" or meta["http"] != 200:
        if accept and rows:
            for doc in reversed(rows):
                if not await accept(doc):
                    meta.update(
                        etag=None, modified=None, skipped=meta.get("skipped", 0) + 1
                    )
            return meta, []
        return meta, rows
    from .engine import digest

    cache = previous.get("verified_links", {})
    checked = {rid: v for rid, v in cache.items() if rid in rows}
    validators = {
        rid: v for rid, v in previous.get("details", {}).items() if rid in rows
    }
    observed = utc()
    first = {rid: previous.get("index_seen", {}).get(rid, observed) for rid in rows}
    absent = {
        rid: previous.get("last_absent", {}).get(rid, previous.get("index_at"))
        for rid in rows
    }
    meta.update(index_seen=first, last_absent=absent, index_at=observed)
    items = []
    failed = 0
    requests = 0

    # Re-check changed titles and a bounded set of new links. Never enumerate IDs.
    def priority(pair):
        rid, title = pair
        return (cache.get(rid) == digest(title), validators.get(rid, {}).get("at", ""))

    for rid, title in sorted(list(rows.items())[:30], key=priority):
        title_hash = digest(title)
        info = validators.get(rid, {})
        if info.get("at") and age(info["at"]) < max(
            info.get("wait", 0), (900 if cache.get(rid) == title_hash else 0)
        ):
            continue
        if requests >= 6:
            if cache.get(rid) != title_hash:
                failed += 1
            continue
        requests += 1
        url = "https://www.pib.gov.in/PressReleasePage.aspx?PRID=" + rid
        try:
            result, doc = await fetch_page(
                client,
                {**s, "url": url, "release": True},
                info if rid in checked else {},
            )
            if result["http"] == 304 and rid in checked:
                validators[rid] = {**info, "at": utc(), "wait": result.get("wait", 0)}
                checked[rid] = title_hash
                continue
            if result["http"] != 200:
                if result["http"] in (401, 403, 429):
                    meta["wait"] = max(
                        meta.get("wait", 0),
                        result.get("wait", 0),
                        86400 if result["http"] != 429 else s["interval"] * 2,
                    )
                    failed += 1
                    break
                failed += 1
                continue
            doc.update(
                first_index_at=first[rid],
                last_absent_at=absent[rid],
                source_timezone=s["timezone"],
                precision_seconds=60,
            )
            if accept:
                if not await accept(doc):
                    failed += 1
                    continue
            else:
                items.append(doc)
            checked[rid] = title_hash
            validators[rid] = {**result, "at": utc()}
        except (ValueError, aiohttp.ClientError, asyncio.TimeoutError):
            failed += 1
    meta.update(
        verified_links=checked, details=validators, count=len(checked), skipped=failed
    )
    return meta, items


async def poll(client, key):
    from .db import get, put
    from .engine import ingest, decisions

    src = SOURCES[key]
    prev = get("source", key) or {}
    state = {**prev, "checked": utc(), "error": None, "wait": 0, "http": None}
    backfill = not prev.get("success") or age(prev.get("success")) > src["interval"] * 3
    fresh = 0

    async def persist(doc):
        nonlocal fresh
        success = True
        for item in decisions(doc):
            try:
                recovered = (
                    key.startswith("pib-")
                    and bool(item.get("source_published_at"))
                    and datetime.fromisoformat(item["source_published_at"])
                    .astimezone(ZoneInfo(src["timezone"]))
                    .date()
                    < now().astimezone(ZoneInfo(src["timezone"])).date()
                )
                fresh += int(
                    bool(await asyncio.to_thread(ingest, item, backfill or recovered))
                )
            except Exception as failure:
                from .engine import digest

                fid = digest(item["source"] + item["native"] + item["headline"])[:20]
                put(
                    "failed",
                    fid,
                    dict(id=fid, item=item, error=type(failure).__name__, at=utc()),
                )
                success = False
        return success

    try:
        meta, items = await fetch(client, src, prev, persist)
        state.update(meta)
        if meta["http"] not in (200, 304):
            raise ValueError("HTTP " + str(meta["http"]))
        if key == "pib" and not state.get("count"):
            state["gap"] = (
                "Daily index empty. Reconcile on next permitted archive check."
            )
        else:
            state.pop("gap", None)
        if fresh:
            state["last_new"] = utc()
        state.update(
            success=utc(),
            failures=0,
            status="delayed"
            if state.get("skipped")
            else ("healthy" if state.get("count") else "empty"),
            new=fresh,
        )
    except Exception as ex:
        state.update(
            status="blocked" if state["http"] in (403, 401, 429) else "failed",
            failures=prev.get("failures", 0) + 1,
            error=type(ex).__name__ + ": " + str(ex)[:120],
            new=0,
            etag=None,
            modified=None,
        )
        if state["http"] in (401, 403):
            state["wait"] = max(state["wait"], 86400)
    wait = max(
        state["wait"], min(src["interval"] * 2 ** min(state["failures"], 6), 21600)
    )
    state["next"] = utc(now() + timedelta(seconds=wait + random.uniform(0, 10)))
    put("source", key, state)
    return state


async def schedule():
    from .db import get

    tasks = {}
    async with session() as client:
        try:
            while True:
                from .ops import schedule as releases, timed

                priority = {
                    d["source"]
                    for d in releases
                    if abs(age(timed(d))) <= 1200 and not d.get("canceled")
                }
                if (get("source", "pib") or {}).get("gap"):
                    priority.update(["pib-ccea", "pib-cabinet"])
                for key, s in sorted(
                    SOURCES.items(), key=lambda pair: pair[0] not in priority
                ):
                    if not s["enabled"] or (key in tasks and not tasks[key].done()):
                        continue
                    prev = get("source", key) or {}
                    if not prev.get("next") or age(prev["next"]) >= 0:
                        if key in tasks:
                            try:
                                tasks[key].result()
                            except Exception as exc:
                                import logging

                                logging.warning(
                                    "Worker %s failed: %s", key, type(exc).__name__
                                )
                        tasks[key] = asyncio.create_task(poll(client, key))
                await asyncio.sleep(2)
        finally:
            for t in tasks.values():
                t.cancel()
            await asyncio.gather(*tasks.values(), return_exceptions=True)


async def probe(keys):
    if DEMO:
        raise SystemExit("Demo mode is offline")
    async with session() as client:
        for key in keys or SOURCES:
            if not SOURCES[key]["enabled"]:
                continue
            try:
                m, items = await fetch(client, SOURCES[key], {})
                print(
                    key, m["http"], len(items), items[0] if items else "-", flush=True
                )
            except Exception as e:
                print(key, str(e)[:180])


if __name__ == "__main__":
    import sys

    asyncio.run(probe(sys.argv[1:]))
