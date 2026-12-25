"""Read-only structural check of the most recent native backup."""

from .config import DATA
import sqlite3
from tempfile import TemporaryDirectory
from shutil import copyfile
from pathlib import Path

with TemporaryDirectory() as tmp:
    target = Path(tmp) / "restored.db"
    copyfile(max(DATA.glob("backup-*.db"), key=lambda f: f.stat().st_mtime), target)
    c = sqlite3.connect(target.as_uri() + "?mode=ro", uri=True)
    try:
        if c.execute("pragma integrity_check").fetchone()[0] != "ok":
            raise RuntimeError("Database integrity check failed")
        total = c.execute("select count(*) from stories").fetchone()[0]
        orphan = c.execute(
            "select count(*) from observations where event_id not in (select id from stories)"
        ).fetchone()[0]
        if orphan:
            raise RuntimeError("Missing observation targets")
        print("Snapshot integrity OK.", total, "stories. No orphan observations.")
    finally:
        c.close()
