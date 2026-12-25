"""Run offline desk and v2 checks and retain only test names and aggregate outcomes."""

import json
from pathlib import Path
import os
import tempfile
import time
import unittest
from datetime import datetime, timezone
from contextlib import redirect_stdout
import io


def run():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        os.environ.update(
            WIRE_DEMO="1", WIRE_OFFLINE="1", WIRE_DATA=tmp, PYTHON_DOTENV_DISABLED="1"
        )
        os.environ.pop("WIRE_DB", None)
        os.environ.pop("PULSE_PG", None)
        start = time.perf_counter()
        suite = unittest.defaultTestLoader.loadTestsFromNames(
            [
                "tests.test_desk",
                "tests.test_v2",
                "tests.test_commercial",
                "tests.test_private",
                "tests.test_score",
            ]
        )
        passed = []

        class Result(unittest.TextTestResult):
            def addSuccess(self, test):
                passed.append(test.id())
                super().addSuccess(test)

        output = io.StringIO()
        with redirect_stdout(output):
            result = unittest.TextTestRunner(verbosity=2, resultclass=Result).run(suite)
        print(output.getvalue())
        report = dict(
            at=datetime.now(timezone.utc).isoformat(),
            seconds=time.perf_counter() - start,
            tests=result.testsRun,
            passed=passed,
            failed=[t.id() for t, _ in result.errors + result.failures],
            skipped=len(result.skipped),
            observations=output.getvalue().splitlines(),
        )
        Path("reports/acceptance-v2.json").write_text(
            json.dumps(report, indent=2) + "\n", encoding="utf8"
        )
        if not result.wasSuccessful():
            raise SystemExit(1)


if __name__ == "__main__":
    run()
