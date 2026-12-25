"""PIB's daily RSS may clear after midnight. Follow linked Cabinet releases by PRID."""

from datetime import datetime
from html.parser import HTMLParser
import re
from urllib.parse import parse_qs, urlsplit
from zoneinfo import ZoneInfo

from .config import utc
from .feeds import clean, safe


def release_id(url):
    u = urlsplit(url)
    if not re.fullmatch(
        r"/(?:PressRel(?:ease|ese)Detailm?|PressReleasePage)\.aspx", u.path, re.I
    ):
        return None
    for name, values in parse_qs(u.query).items():
        if (
            name.lower() == "prid"
            and len(values) == 1
            and re.fullmatch(r"\d{5,10}", values[0])
        ):
            return values[0]
    return None


class Decisions(HTMLParser):
    def __init__(self, src):
        super().__init__()
        self.src = src
        self.links = {}
        self.empty = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag != "a" or not a.get("href") or not a.get("title"):
            return
        rid = release_id(a["href"])
        if not rid:
            return
        try:
            safe(a["href"], self.src)
        except ValueError:
            return
        self.links[rid] = clean(a["title"])

    def handle_data(self, text):
        if "no release found" in text.lower():
            self.empty = True


def index(raw, src):
    parser = Decisions(src)
    parser.feed(raw.decode("utf-8-sig"))
    if not parser.links and not parser.empty:
        raise ValueError("PIB decision index changed")
    return parser.links


class Release(HTMLParser):
    fields = {"titleh2", "prdatetime", "ltrsubtitle", "releaseid", "ltrdescription"}

    def __init__(self):
        super().__init__()
        self.parts = {key: [] for key in self.fields}
        self.active = None

    def handle_starttag(self, tag, attrs):
        key = (dict(attrs).get("id") or "").lower().split("_")[-1]
        if key in self.fields:
            self.active = (tag, key)

    def handle_endtag(self, tag):
        if self.active and tag == self.active[0]:
            self.active = None

    def handle_data(self, data):
        if self.active:
            self.parts[self.active[1]].append(data)


def detail(raw, src, url, arrived):
    parser = Release()
    parser.feed(raw.decode("utf-8-sig"))
    parts = {k: clean(" ".join(v)) for k, v in parser.parts.items()}
    rid = release_id(url)
    if (
        not rid
        or not re.search(r"\b" + rid + r"\b", parts["releaseid"])
        or not parts["titleh2"]
    ):
        raise ValueError("PIB release identity mismatch")
    match = re.search(
        r"Posted On:\s*(\d{1,2} [A-Z]{3} \d{4} \d{1,2}:\d\d\s*[AP]M)\s+by PIB",
        parts["prdatetime"],
        re.I,
    )
    if not match:
        raise ValueError("PIB publication time not found")
    raw_time = match[1]
    clock = re.sub(r"\s+([AP]M)$", r"\1", raw_time, flags=re.I)
    published = datetime.strptime(clock, "%d %b %Y %I:%M%p").replace(
        tzinfo=ZoneInfo(src["timezone"])
    )
    headline = parts["titleh2"]
    # Keep the cost qualifier, never assign a cost from a caption to another project.
    costs = re.findall(
        r"(?:total (?:estimated )?capital cost|total project cost|total outlay)[^.]{0,70}?(?:Rs\.?|₹|INR)\s*([\d,]+(?:\.\d+)?)\s*crore\b",
        parts["ltrsubtitle"] + " " + parts["ltrdescription"],
        re.I,
    )
    if len(set(costs)) == 1 and "crore" not in headline.lower():
        headline += " · Estimated total ₹" + costs[0] + " crore"
    from .engine import digest

    material = (
        " ".join((parts["ltrsubtitle"], parts["ltrdescription"])).casefold().strip()
    )
    return dict(
        source=src["id"],
        url=url,
        native="pib:" + rid,
        headline=headline,
        content_digest=digest(material) if material else None,
        checked_scope="heading, subtitle and identified description"
        if parts["ltrdescription"]
        else "heading and subtitle only",
        raw_time=raw_time,
        source_published_at=utc(published),
        source_updated_at=None,
        time_precision="source timezone assumed",
        fetched_at=arrived,
    )


def earlier_decisions(c, report):
    """Related links only. A round-up can cover several distinct Cabinet votes."""
    from .db import run, load

    when = report.get("source_published_at")
    if report["publisher"] != "AIR" or not when or "T" not in when:
        return []

    def terms(title):
        text = title.lower().replace("railway", "rail")
        if not re.search(r"\bcabinet\b.*\bapprov(?:es|ed|al)\b", text):
            return set()
        stop = {
            "cabinet",
            "approves",
            "approval",
            "approved",
            "under",
            "state",
            "from",
            "total",
            "crore",
            "section",
            "project",
            "projects",
            "government",
            "india",
            "indian",
            "with",
            "over",
            "about",
            "union",
            "estimated",
            "capital",
            "cost",
        }
        return set(re.findall(r"\b[a-z]{4,}\b|\bnh[- ]?\d+\b", text)) - stop

    keys = terms(report["headline"])
    if len(keys) < 2:
        return []
    start = utc(
        datetime.fromisoformat(when)
        .astimezone(ZoneInfo("Asia/Kolkata"))
        .replace(hour=0, minute=0, second=0, microsecond=0)
    )
    links = []
    for (b,) in run(
        c,
        "select body from stories where sort_time between :start and :end and state not in ('merged','in review','retracted') order by sort_time",
        start=start,
        end=when,
    ):
        d = load(b)
        t = d.get("source_published_at")
        if d["publisher"] != "PIB" or not t or not start <= t < when:
            continue
        common = terms(d["headline"]) & keys
        if len(common) >= 2 and (
            len(common) >= 3
            or common - {"rail", "lines", "laning", "highway", "road", "development"}
        ):
            links.append(
                {
                    k: d[k]
                    for k in [
                        "event_id",
                        "publisher",
                        "headline",
                        "url",
                        "source_published_at",
                        "first_seen_at",
                    ]
                }
            )
            links[-1]["relationship"] = "candidate"
    return links
