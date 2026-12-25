"""Exercise the eight desk screens in an offline scratch directory on a copy of a verified snapshot."""

import os
import sys
import tempfile
import subprocess
import threading
import time
import shutil
from pathlib import Path
import uvicorn

root = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(
            WIRE_DATA=tmp,
            WIRE_OFFLINE="1",
            WIRE_URL="http://127.0.0.1:8876",
            PYTHON_DOTENV_DISABLED="1",
        )
        os.environ.update(env)
        os.environ.pop("WIRE_DEMO", None)
        os.environ.pop("WIRE_DB", None)
        shutil.copyfile(Path(sys.argv[1]), Path(tmp) / "desk.db")
        from wire.api import app, engine

        server = uvicorn.Server(
            uvicorn.Config(
                app,
                host="127.0.0.1",
                port=8876,
                access_log=False,
                timeout_graceful_shutdown=2,
            )
        )
        thread = threading.Thread(target=server.run)
        thread.start()
        try:
            for _ in range(60):
                if server.started:
                    break
                time.sleep(0.2)
            assert server.started
            result = subprocess.run(
                ["node", str(root / "tests/browser.mjs")],
                cwd=tmp,
                capture_output=True,
                timeout=80,
            )
            if result.returncode:
                raise RuntimeError(
                    "Smoke check failed at "
                    + str(result.stderr.decode(errors="replace")[-480:])
                )
            assert b"Browser smoke checks passed" in result.stdout
            print(
                "Offline personal browser checks passed. Saved screenshots stayed in scratch storage."
            )
        finally:
            server.should_exit = True
            thread.join()
            engine.dispose()
