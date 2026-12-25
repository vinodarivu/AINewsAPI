"""Recompute derived labels from evidence. Source observations and editor decisions stay immutable."""

from .db import migrate, write, dump, load, run, put, get
from .config import SOURCES, REG
from .engine import infer, digest


def reindex():
    version = digest(dump(REG["sectors"]) + dump(REG["symbols"]) + "2")
    with write() as c:
        if get("system", "taxonomy", c) == version:
            return
        rows = run(c, "select id,body from stories").fetchall()
        for i, row in rows:
            d = load(row)
            if d["source"] not in SOURCES:
                continue
            info = infer(d["headline"], SOURCES[d["source"]], d["source_published_at"])
            for key in ["symbols", "entities", "sectors"]:
                d[key] = info[key]
            d["search"] = " ".join(
                [
                    d["headline"],
                    d["publisher"],
                    *d["sectors"],
                    *d["entities"],
                    *d["symbols"],
                ]
            ).lower()
            run(
                c,
                "update stories set search=:q,body=:b where id=:i",
                q=d["search"],
                b=dump(d),
                i=i,
            )
        put("system", "taxonomy", version, c)


if __name__ == "__main__":
    import argparse
    import sqlite3
    from .config import DATA, DB, now

    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["migrate", "backup", "reindex"])
    args = parser.parse_args()
    migrate()
    if args.action == "backup":
        if not DB.startswith("sqlite:///"):
            raise SystemExit("Use pg_dump for PostgreSQL")
        path = DATA / ("backup-" + now().strftime("%Y%m%d-%H%M%S") + ".db")
        with sqlite3.connect(DB[10:]) as src, sqlite3.connect(path) as dest:
            src.backup(dest)
        print(path)
    else:
        reindex()
