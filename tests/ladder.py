"""Bounded, offline multi-tenant fanout and ledger reconciliation."""

from pathlib import Path
import time
import tempfile
import json
import platform
from concurrent.futures import ThreadPoolExecutor
from commercial.store import Store, utc
from commercial.accounts import create, rule, invoice
from commercial.intelligence import record
from commercial.worker import drain
from commercial.gateway import stream_page


def run():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "ladder.db"
        db = Store(path)
        report = dict(
            at=utc(),
            platform=platform.platform(),
            method="8 concurrent local worker threads. Each org receives one distinct matching rule per round. Three rounds per size. Stop on any error, p95 over one second or 200 tenants.",
            rows=[],
        )

        def cycle(org):
            start = time.perf_counter()
            with db.tx(org) as t:
                mark = t.mark("delivery")
                record(t, "board:" + str(turn), "rail" + str(turn), "approved", "1500")
            drain(db, org)
            with db.tx(org) as t:
                pos, msg = stream_page(t, mark, {})
                assert pos > mark and msg and invoice(t)["matched"]
            return round((time.perf_counter() - start) * 1000, 2)

        turn = len_orgs = 0
        for size in [10, 50, 100, 200]:
            for i in range(size):
                with db.tx(str(i), create=i >= len_orgs) as t:
                    if i >= len_orgs:
                        create(t)
                        rule(
                            t,
                            dict(
                                name="Minimum " + str(i),
                                filter=dict(
                                    amount={"min_inclusive": str(i * 10000000)}
                                ),
                                delivery=["sse"],
                            ),
                        )
            len_orgs = size
            elapsed = []
            start = time.perf_counter()
            for _ in range(3):
                turn += 1
                with ThreadPoolExecutor(8) as pool:
                    elapsed += list(pool.map(cycle, map(str, range(size))))
            seconds = time.perf_counter() - start
            elapsed.sort()
            row = dict(
                orgs=size,
                cycles=len(elapsed),
                perSecond=round(len(elapsed) / seconds, 2),
                p95_ms=elapsed[int(0.95 * len(elapsed))],
                max_ms=elapsed[-1],
                errors=0,
                sqlite_bytes=sum(p.stat().st_size for p in Path(tmp).glob("*.db*")),
            )
            print(row, flush=True)
            report["rows"].append(row)
            if row["p95_ms"] > 1000:
                break
        db.engine.dispose()
        Path("reports/ladder.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    run()
