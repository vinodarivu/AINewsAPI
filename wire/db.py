"""Single-writer transactional ledger; SQLite for desktop, PostgreSQL for Compose."""

import threading
import json
from contextlib import contextmanager
from sqlalchemy import create_engine, text, event
from .config import DB

engine = create_engine(DB, pool_pre_ping=True)
sqlite = DB.startswith("sqlite")
lock = threading.RLock()
if sqlite:

    @event.listens_for(engine, "connect")
    def configure(conn, _):
        conn.execute("pragma busy_timeout=12000")
        conn.execute("pragma journal_mode=WAL")
        conn.execute("pragma synchronous=NORMAL")


def run(c, sql, **kw):
    return c.execute(text(sql), kw)


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def load(row):
    return json.loads(row) if row else None


@contextmanager
def write():
    with lock, engine.begin() as c:
        if sqlite:
            c.exec_driver_sql("begin immediate")
        else:
            run(c, "select pg_advisory_xact_lock(76261)")
        yield c


def migrate():
    from pathlib import Path

    with write() as c:
        run(c, "create table if not exists migrations(version text primary key)")
        for f in sorted((Path(__file__).parent / "migrations").glob("*.sql")):
            if run(c, "select 1 from migrations where version=:v", v=f.name).scalar():
                continue
            for sql in (
                f.read_text()
                .replace("IDTYPE", "integer" if sqlite else "bigserial")
                .split(";")
            ):
                if sql.strip():
                    run(c, sql)
            run(c, "insert into migrations values (:v)", v=f.name)
        if not sqlite:
            run(c, "create extension if not exists pg_trgm")
            run(
                c,
                "create index if not exists trigram on stories using gin (search gin_trgm_ops)",
            )
            run(
                c,
                "create index if not exists fulltext on stories using gin (to_tsvector('simple',search))",
            )


def get(k, id, c=None):
    if c is None:
        with engine.connect() as conn:
            return get(k, id, conn)
    return load(
        run(c, "select body from settings where kind=:k and id=:i", k=k, i=id).scalar()
    )


def put(k, id, data, c=None):
    if c is None:
        with write() as conn:
            return put(k, id, data, conn)
    run(
        c,
        "insert into settings values (:k,:i,:b) on conflict(kind,id) do update set body=excluded.body",
        k=k,
        i=id,
        b=dump(data),
    )


def listing(k, c=None):
    if c is None:
        with engine.connect() as conn:
            return listing(k, conn)
    return [
        load(r[0])
        for r in run(c, "select body from settings where kind=:k order by id", k=k)
    ]


def story(c, id):
    return load(run(c, "select body from stories where id=:id", id=id).scalar())


def watermark(c):
    return run(c, "select coalesce(max(seq),0) from changes").scalar()
