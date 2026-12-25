import os
import json
import secrets
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urlsplit
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
DATA = Path(os.getenv("WIRE_DATA", ROOT / "data"))
DATA.mkdir(exist_ok=True, parents=True)
DEMO = os.getenv("WIRE_DEMO") == "1"
DB = (
    os.getenv("WIRE_DB")
    or "sqlite:///" + (DATA / ("demo.db" if DEMO else "desk.db")).as_posix()
)
if DEMO and os.getenv("WIRE_DB"):
    raise RuntimeError("Demo requires isolated file storage")
TOKEN = DATA / "operator.key"
if not TOKEN.exists():
    TOKEN.write_text(secrets.token_urlsafe(24))
KEY = TOKEN.read_text().strip()
REG = json.loads((ROOT / "registry.json").read_text(encoding="utf8"))
SOURCES = {}
for key, (pub, topic, url, interval) in REG["feeds"].items():
    owner, country, tz, discovery, sector = REG["publishers"][pub]
    SOURCES[key] = {
        **REG["defaults"],
        "id": key,
        "publisher": pub,
        "owner": owner,
        "country": country,
        "timezone": tz,
        "discovery": discovery,
        "sector": sector,
        "topic": topic,
        "url": url,
        "interval": interval,
        "domain": urlsplit(url).hostname.removeprefix("www."),
        "enabled": key not in os.getenv("WIRE_DISABLE", "").split(","),
    }

for src in SOURCES.values():
    if src["id"] in ("pib-ccea", "pib-cabinet"):
        src.update(
            method="PIB decisions",
            discovery=src["url"],
            access="Public government release index and posting metadata",
        )
    if src["publisher"] == "AIR":
        src.update(
            method="News index",
            discovery=src["url"],
            access="Personal index of public report links · no body, audio or images",
        )
        if src["topic"] == "International":
            src["country"] = "Global"
    if src["publisher"] == "WH":
        src.update(
            method="Public HTML",
            discovery=src["url"],
            access="Public presidential announcements · metadata only",
        )


def now():
    return datetime.now(timezone.utc)


def utc(dt=None):
    return (
        (dt or now())
        .astimezone(timezone.utc)
        .isoformat(timespec="milliseconds")
        .replace("+00:00", "Z")
    )


def age(s):
    return (now() - datetime.fromisoformat(s)).total_seconds() if s else None
