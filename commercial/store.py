"""Serialize allocation and outbox work per organization. SQLite has one writer."""

import hashlib
import json
import os
import secrets
import sqlite3
import threading
from contextlib import nullcontext
from datetime import datetime, timezone, timedelta
from contextlib import contextmanager
from pathlib import Path
from sqlalchemy import create_engine, event, text
from fastapi import HTTPException

ROOT = Path(__file__).resolve().parent
HOME = (
    Path.home()
    / ("AppData/Local" if os.name == "nt" else ".local/share")
    / "Pulsewire"
    / "sandbox"
)


def utc(dt=None):
    return (
        (dt or datetime.now(timezone.utc))
        .astimezone(timezone.utc)
        .isoformat(timespec="microseconds")
        .replace("+00:00", "Z")
    )


def later(at, seconds):
    return utc(datetime.fromisoformat(at) + timedelta(seconds=seconds))


def canonical(d):
    return json.dumps(
        d, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    )


def hashof(value):
    return hashlib.sha256(value.encode()).hexdigest()


def uid():
    return secrets.token_hex(12)


def require(condition, status=404, detail="unavailable"):
    if not condition:
        raise HTTPException(status, detail)


class Tenant:
    def __init__(self, c, org, at):
        self.c, self.org, self.at = c, org, at
        self.permissions = {}

    def sql(self, q, **kw):
        return self.c.execute(text(q), {**kw, "o": self.org})

    def get(self, b, key, default=None):
        if b == "rights" and key in self.permissions:
            return self.permissions[key]
        value = self.sql(
            "select body from records where org=:o and bucket=:b and name=:n",
            b=b,
            n=key,
        ).scalar()
        d = json.loads(value) if value else default
        if b == "rights" and value:
            self.permissions[key] = d
        return d

    def put(self, b, key, d, tag="", immutable=False):
        if b == "rights":
            self.permissions.pop(key, None)
        suffix = (
            ""
            if immutable
            else " on conflict(org,bucket,name) do update set body=excluded.body,tag=excluded.tag,at=excluded.at"
        )
        self.sql(
            "insert into records(org,bucket,name,body,tag,at) values(:o,:b,:n,:d,:t,:a)"
            + suffix,
            b=b,
            n=key,
            d=canonical(d),
            t=tag,
            a=self.at,
        )
        return d

    def delete(self, b, key):
        if b == "rights":
            self.permissions.pop(key, None)
        self.sql(
            "delete from records where org=:o and bucket=:b and name=:n", b=b, n=key
        )

    def rows(self, b, tag=None, after=0, limit=None, before=None, reverse=False):
        query = (
            "select pos,name,body from records where org=:o and bucket=:b and pos>:p"
        )
        if tag is not None:
            query += " and tag=:t"
        if before is not None:
            query += " and pos<=:end"
        query += " order by pos" + (" desc" if reverse else "")
        if limit:
            query += " limit :lim"
        return [
            (i, k, json.loads(v))
            for i, k, v in self.sql(query, b=b, p=after, t=tag, end=before, lim=limit)
        ]

    def all(self, b, tag=None, **options):
        return [d for i, k, d in self.rows(b, tag, **options)]

    def mark(self, b):
        return self.sql(
            "select coalesce(max(pos),0) from records where org=:o and bucket=:b", b=b
        ).scalar()

    def audit(self, kind, **fields):
        self.put("audit", uid(), {"at": self.at, "kind": kind, **fields}, kind, True)


class Store:
    def __init__(self, path=None, clock=utc):
        self.clock = clock
        self.writer = threading.Lock()
        url = os.getenv("PULSE_PG") if path is None else None
        if url and not url.startswith("postgresql+psycopg://"):
            raise ValueError("Dedicated PostgreSQL URL required")
        self.pg = bool(url)
        if not self.pg:
            path = Path(path or HOME / "sandbox.db").resolve()
            if path.is_relative_to(ROOT.parent) or path.name == "desk.db":
                raise ValueError("Use isolated unsynced storage")
            path.parent.mkdir(parents=True, exist_ok=True)
            url = "sqlite:///" + path.as_posix()
        self.engine = create_engine(url, pool_pre_ping=self.pg, hide_parameters=True)
        if not self.pg:

            @event.listens_for(self.engine, "connect")
            def setup(c, _):
                c.execute("pragma busy_timeout=30000")
                c.execute("pragma foreign_keys=on")
                c.execute("pragma journal_mode=WAL")
                c.execute("pragma synchronous=FULL")

        with self.engine.begin() as c:
            if self.pg:
                c.exec_driver_sql("select pg_advisory_xact_lock(672910)")
            else:
                c.exec_driver_sql("begin immediate")
            for file in ["001.sql"] + (["tenant.pg"] if self.pg else []):
                for stmt in (
                    (ROOT / "migrations" / file)
                    .read_text()
                    .replace("IDTYPE", "bigserial" if self.pg else "integer")
                    .split(";")
                ):
                    if stmt.strip():
                        c.exec_driver_sql(stmt)

    @contextmanager
    def tx(self, org, create=False, read=False):
        # Queue before checkout. Avoid SQLite busy-handler backoff and connection pool starvation.
        with (
            nullcontext() if self.pg or read else self.writer,
            self.engine.begin() as c,
        ):
            if self.pg:
                c.execute(text("select set_config('pulse.org',:o,true)"), {"o": org})
                if not read:
                    c.execute(
                        text("select org from tenants where org=:o for update"),
                        {"o": org},
                    )
            else:
                c.exec_driver_sql("begin" if read else "begin immediate")
            t = Tenant(c, org, self.clock())
            if create:
                t.sql("insert into tenants values(:o,:at)", at=t.at)
            yield t

    def pending(self):
        with self.engine.connect() as c:
            sql = (
                "select org from tenants"
                if self.pg
                else "select distinct org from records where bucket in ('outbox','hook_job')"
            )
            return list(c.exec_driver_sql(sql).scalars())

    def backup(self, target):
        if self.pg:
            raise ValueError("Use pg_dump")
        if Path(target).exists():
            raise FileExistsError(target)
        with self.engine.connect() as s, sqlite3.connect(target) as dst:
            s.connection.driver_connection.backup(dst)
            assert dst.execute("pragma integrity_check").fetchone() == ("ok",)
        dst.close()
