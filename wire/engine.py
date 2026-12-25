"""Evidence-led classification and transactional revision handling."""

import hashlib
import re
import uuid
import os
from datetime import datetime, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo
from .config import utc, age, now, SOURCES, REG, DEMO
from .db import write, run, dump, load, story, listing


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


def norm(s):
    s = re.sub(r"\b(basis points?|bps)\b", "bps", s.casefold())
    s = re.sub(r"\b(reduces|reduced|cuts|cut)\b", "cut", s)
    s = re.sub(r"\b(raises|raised|hikes|hiked)\b", "raise", s)
    return " ".join(re.findall(r"\d+(?:\.\d+)?%?|[^\W\d_]+|[%$€₹+-]", s))


def infer(title, s, stamp):
    t = title.lower()
    tags = [k for k, v in REG["sectors"].items() if re.search(r"\b(?:" + v + ")", t)]
    if s["publisher"] == "EIA" and "Energy" not in tags:
        tags.insert(0, "Energy")
    if "government securities" in t and "Equities" in tags:
        tags.remove("Equities")
    tags = tags or [s["sector"]]
    symbols = [k for k, v in REG["symbols"].items() if v.casefold() in t]
    entities = [s["owner"]] + [REG["symbols"][sym] for sym in symbols]
    speaker = None
    if s["topic"] == "Speeches" or re.search(r"interview with|speech by|remarks by", t):
        m = re.match(r"([\w .'-]{3,42})[:,]", title)
        if m:
            speaker = m[1]
    action = next(
        (
            act
            for act, pat in [
                ("denied", "denies|denied|no plans"),
                ("withdrawn", "withdraw|retract|rescind"),
                ("stayed", "stayed|suspended by"),
                (
                    "proposed",
                    r"propos|consultation|draft |consider|may |could |plans? to",
                ),
                ("signed", "signed|signs "),
                ("effective", "takes effect|now effective"),
                (
                    "announced",
                    "announc|reduc|cuts?|hikes?|raises?|hold|maintain|unchanged|no change|issues|decision|imposes|approves",
                ),
                ("discussed", "speech|interview|remarks|discuss|meeting"),
            ]
            if re.search(pat, t)
        ),
        "unknown",
    )
    statement = (
        s["topic"] in ("Prime Minister", "Speeches", "Briefings and statements")
        or speaker
        or re.search("speech|remarks|interview|minister|president", t)
    )
    facts = dict(
        previous=None,
        current=None,
        unit=None,
        change_bps=None,
        period=None,
        effective_at=None,
        amount=None,
        currency=None,
        speaker=speaker,
        scope=s["country"],
        organization=s["owner"],
        location="Index headline"
        if s.get("method") in ("News index", "Public HTML")
        else "Feed headline",
    )
    if s.get("method") == "PIB decisions":
        facts["location"] = "PIB release heading and subtitle"
    m = re.search(
        r"from (\d+(?:\.\d+)?)\s*(?:%|per cent|percent) to (\d+(?:\.\d+)?)\s*(?:%|per cent|percent)",
        t,
    )
    suspect = bool(
        re.search(r"rumou?r|alleged|leaked|unconfirmed|unverified|reportedly", t)
    )
    if m:
        a, b = map(Decimal, m.groups())
        facts.update(previous=m[1], current=m[2], unit="%")
        if re.search(r"\brate\b", t):
            delta = (
                int((b - a) * 100)
                if (b - a) * 100 == int((b - a) * 100)
                else float((b - a) * 100)
            )
            facts.update(change_bps=delta)
            suspect |= (
                abs(delta) > 500
                or (delta > 0 and bool(re.search("cut|reduc|lower", t)))
                or (delta < 0 and bool(re.search("raise|hik|increase", t)))
            )
            stated = re.search(r"(\d+)\s*(bps|basis points)", t)
            if stated and int(stated[1]) != abs(delta):
                suspect = True
    if stamp and "effective tomorrow" in t:
        facts["effective_at"] = (
            datetime.fromisoformat(stamp).astimezone(ZoneInfo(s["timezone"])).date()
            + timedelta(days=1)
        ).isoformat()
    period = re.search(
        r"\b(?:q[1-4]\s*(?:fy)?\s*\d{2,4}|fy\s*\d{2,4}(?:-\d{2,4})?)\b", t
    )
    if period:
        facts["period"] = period[0]
    money = re.search(
        r"(₹|USD|INR|Rs\.?|\$|€)\s*([\d,.]+)\s*(crore|lakh|million|billion)?",
        title,
        re.I,
    )
    if money:
        facts.update(amount=money[0], currency=money[1])
        multiplier = {
            "crore": 10000000,
            "lakh": 100000,
            "million": 1000000,
            "billion": 1000000000,
        }
        if re.fullmatch(r"[\d,]+(?:\.\d+)?", money[2]):
            facts["base_amount"] = str(
                Decimal(money[2].replace(",", ""))
                * multiplier.get((money[3] or "").lower(), 1)
            )
    material = bool(
        re.search(
            r"policy rate|repo rate|federal funds rate|monetary policy decision|interest rate decision|tariff|sanctions|moratorium|default|merger|bankruptcy|cash reserve ratio",
            t,
        )
    )
    if (
        s["publisher"] == "PIB"
        and re.search(r"\bcabinet\s+approves\b", t)
        and "Infrastructure" in tags
    ):
        material = True
    return dict(
        action=action,
        facts=facts,
        sectors=tags,
        symbols=symbols,
        entities=entities,
        evidence="publisher report"
        if s["publisher"] == "AIR"
        else "verified statement"
        if statement
        else "official record",
        material=material,
        suspect=suspect,
    )


def fingerprint(title, s, dt, info):
    facts = info["facts"]
    key = norm(title)
    if (
        facts["change_bps"] is not None
        and re.search("policy rate|repo rate", title, re.I)
        and not info["suspect"]
    ):
        key = "|".join(
            map(
                str,
                [
                    s["publisher"],
                    key,
                    info["action"],
                    facts["period"],
                    facts["effective_at"],
                ],
            )
        )
    return digest(s["country"] + "|" + (dt or "")[:10] + "|" + key)


def eligible(d):
    p = d.get("source_published_at")
    return bool(
        p
        and "T" in p
        and 0 <= age(p) <= int(os.getenv("WIRE_FRESH", "120"))
        and d["evidence"] in ("official record", "verified statement")
        and not d["backfill"]
        and d["editorial"] in ("published", "updated")
        and not d["suspect"]
    )


def matches(d, rule):
    return all(
        not rule.get(f)
        or (rule[f] in d["sectors"] if f == "sector" else rule[f] == d[f])
        for f in ("country", "sector", "publisher", "priority")
    ) and all(word in d["search"] for word in rule.get("q", "").lower().split())


def notify(c, d):
    for r in listing("alerts", c):
        correction = (
            d["editorial"] in ("corrected", "retracted")
            and run(
                c,
                "select 1 from deliveries where rule=:r and event_id=:e",
                r=r["id"],
                e=d["event_id"],
            ).first()
        )
        if not correction and not (eligible(d) and matches(d, r)):
            continue
        h = now().astimezone(ZoneInfo(r.get("timezone", "Asia/Kolkata"))).hour
        a, b = r.get("quiet_start", 0), r.get("quiet_end", 0)
        silent = (a <= h < b if a <= b else (h >= a or h < b)) and not correction
        msg = dict(
            rule=r["id"],
            name=r["name"],
            event_id=d["event_id"],
            revision=d["revision"],
            headline=d["headline"],
            editorial=d["editorial"],
            created=utc(),
            silent=bool(silent),
            desktop=r.get("desktop", False),
        )
        run(
            c,
            "insert into deliveries values(:rule,:event_id,:revision,'desk',:created,:body) on conflict do nothing",
            **msg,
            body=dump(msg),
        )


def save(c, d, reason, actor="system"):
    d["revision"] += 1
    d["validated_at"] = utc()
    d["search"] = " ".join(
        [d["headline"], d["publisher"], *d["sectors"], *d["entities"], *d["symbols"]]
    ).lower()
    d["summary"] = d["publisher"] + " • " + d["headline"]
    if d["facts"]["change_bps"] is not None and d["action"] in (
        "announced",
        "effective",
        "signed",
    ):
        d["summary"] += f" ({d['facts']['change_bps']:+} bps)"
    d["emitted_at"] = utc()
    payload = dump(d)
    run(
        c,
        """insert into stories values (:id,:t,:seen,:fp,:search,:state,:b)
 on conflict(id) do update set sort_time=excluded.sort_time,fingerprint=excluded.fingerprint,search=excluded.search,state=excluded.state,body=excluded.body""",
        id=d["event_id"],
        t=d["sort_time"],
        seen=d["first_seen_at"],
        fp=d["fingerprint"],
        search=d["search"],
        state=d["editorial"],
        b=payload,
    )
    run(
        c,
        "insert into changes(event_id,revision,kind,created,reason,actor,body) values (:i,:r,:k,:t,:reason,:a,:b)",
        i=d["event_id"],
        r=d["revision"],
        k=d["editorial"],
        t=d["emitted_at"],
        reason=reason,
        a=actor,
        b=payload,
    )
    notify(c, d)
    return d


def decisions(item):
    # Split only independently intelligible, explicitly separated decisions.
    parts = re.split(r"\s*;\s*", item["headline"])
    if len(parts) < 2 or not all(
        re.search(
            r"\b(?:cuts?|raises?|approves?|announces?|withdraws?|imposes?|reduces?|holds?)\b",
            p,
            re.I,
        )
        and len(p.split()) >= 4
        for p in parts
    ):
        return [item]
    return [
        {
            **item,
            "native": item["native"] + "#action-" + str(n),
            "headline": p,
            "document_headline": item["headline"],
            "part": n,
        }
        for n, p in enumerate(parts)
    ]


def ingest(item, backfill=False, verified=True):
    src = SOURCES[item["source"]]
    title = item["headline"]
    p = item["source_published_at"]
    instant = p if p and "T" in p else None
    info = infer(title, src, instant)
    if not verified:
        info.update(suspect=True, evidence="unverified")
    if instant and age(instant) < -60:
        info["suspect"] = True
    ts = item.get("source_updated_at") or p
    if ts and len(ts) > 10 and age(ts) < -60:
        ts = None
    fp = fingerprint(title, src, ts, info)
    h = digest(
        title
        + "|"
        + str(item.get("source_updated_at"))
        + "|"
        + str(p)
        + (item.get("content_digest") or "")
    )
    args = dict(s=src["id"], n=item["native"], u=item["url"], h=h, t=item["fetched_at"])
    with write() as c:
        if run(
            c,
            "update observations set last_seen=:t where source=:s and native=:n and hash=:h",
            **args,
        ).rowcount:
            return
        lookup = "native=:n" if "part" in item else "(native=:n or url=:u)"
        prior = run(
            c,
            "select event_id,body from observations where source=:s and "
            + lookup
            + " order by seen_at desc limit 1",
            **args,
        ).first()
        # Same release may appear in the daily feed and an archive with a different caption.
        if (
            not prior
            and src["publisher"] == "PIB"
            and item["native"].startswith("pib:")
        ):
            same = run(
                c,
                "select event_id,body from observations where native=:n and source in ('pib','pib-ccea','pib-cabinet') order by seen_at desc limit 1",
                n=item["native"],
            ).first()
            if same:
                prior = same
        old = story(c, prior[0]) if prior else None
        pib = src["publisher"] == "PIB" and item["native"].startswith("pib:")
        richer = (
            pib
            and old
            and src["id"] != "pib"
            and (
                old["source"] == "pib"
                or old.get("content_digest") != item.get("content_digest")
            )
        )
        dup = None
        if not old and ts and not info["suspect"] and not pib:
            dup = run(
                c,
                "select id from stories where fingerprint=:fp and state not in ('merged','in review','retracted') limit 1",
                fp=fp,
            ).scalar()
        if old and old["editorial"] == "merged":
            dup = old["merged_into"]
        if prior and (
            (old["headline"] == title and not richer)
            or old["editorial"] == "retracted"
            or (pib and src["id"] == "pib" and old["source"] != "pib")
        ):
            dup = prior[0]
        older = (
            prior
            and item.get("source_updated_at")
            and load(prior[1]).get("source_updated_at")
            and item["source_updated_at"] < load(prior[1])["source_updated_at"]
        )
        if older:
            dup = prior[0]
        if (
            old
            and old["facts"]["change_bps"] is not None
            and old["facts"]["change_bps"] != info["facts"]["change_bps"]
            and not re.search(
                r"correct|erratum|corrigendum|withdraw|retract", title, re.I
            )
        ):
            info.update(
                suspect=True, evidence="disputed", conflict_with=old["event_id"]
            )
        if old and info["suspect"] and not old["suspect"]:
            old = None
        eid = dup or (old and old["event_id"]) or uuid.uuid4().hex[:16]
        run(
            c,
            "insert into observations values (:s,:n,:u,:h,:id,:t,:t,:b)",
            **args,
            id=eid,
            b=dump(item),
        )
        if dup:
            return
        editorial = "published"
        reason = "First observation"
        if old:
            prev = old["facts"].get("change_bps")
            change = info["facts"].get("change_bps")
            editorial = (
                "retracted"
                if re.search(r"retract|withdrawn", title, re.I)
                else "corrected"
                if re.search(r"correct|erratum|corrigendum", title, re.I)
                or (
                    richer
                    and old["facts"].get("base_amount")
                    and old["facts"].get("base_amount")
                    != info["facts"].get("base_amount")
                )
                or (prev is not None and change != prev)
                else "updated"
            )
            reason = "Source revision · previously " + old["headline"]
            if prev is not None:
                reason += f" ({prev:+} bps)"
        if info["suspect"]:
            editorial = "in review"
        if old and old["editorial"] == "in review":
            editorial = "in review"
        d = {
            **item,
            **info,
            "event_id": eid,
            "revision": old["revision"] if old else 0,
            "first_seen_at": old["first_seen_at"] if old else item["fetched_at"],
            "editorial": editorial,
            "publisher": src["publisher"],
            "country": src["country"],
            "language": src["language"],
            "backfill": backfill,
            "is_demo": DEMO,
            "fingerprint": fp,
            "sort_time": ts or item["fetched_at"],
            "media": None,
            "occurred_at": None,
            "why_flagged": [src["topic"]],
        }
        if old and not older:
            d["sort_time"] = item.get("source_updated_at") or item["fetched_at"]
        if info["material"]:
            d["why_flagged"].append("Material policy or corporate event")
        if info["suspect"]:
            d["why_flagged"].append("Evidence requires review")
        flash = (
            info["material"]
            and not richer
            and eligible(d)
            and info["action"] in ("announced", "signed", "effective")
            and d["evidence"] == "official record"
        )
        d["priority"] = (
            "flash"
            if flash
            else "bulletin"
            if info["material"] or len(d["sectors"]) >= 2
            else "standard"
        )
        return save(c, d, reason)
