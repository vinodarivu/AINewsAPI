"""Private, file-only extraction workspace. Never imported by the API."""

import argparse
import json
import sys
import subprocess
from datetime import datetime
from pathlib import Path
from urllib.parse import quote
from .extract import facts
from .store import ROOT, require, utc, hashof


def authorize(p):
    try:
        deadline = datetime.fromisoformat(p["expires"])
        valid = deadline.tzinfo is not None and utc(deadline) > utc()
    except (ValueError, KeyError, TypeError, OverflowError):
        valid = False
    require(
        valid
        and all(
            isinstance(p.get(k), str) and p[k].strip()
            for k in ("source", "reference", "reviewer")
        )
        and all(
            p.get(k) is True
            for k in (
                "customer_authorized",
                "software_reviewed",
                "local_processing",
                "local_storage",
            )
        ),
        403,
        "review_required",
    )


def semantic(v):
    if isinstance(v, list):
        return [semantic(x) for x in v]
    if isinstance(v, dict):
        return {k: semantic(x) for k, x in v.items() if k != "span"}
    return v


def analyze(pack):
    p = pack["approval"]
    authorize(p)
    require(0 < len(pack["documents"]) <= 1000, 413, "document_count")
    result = {}
    for doc in pack["documents"]:
        require(doc["source"] == p["source"], 403, "source_mismatch")
        require(
            all(
                isinstance(doc.get(k), str) and doc[k].strip()
                for k in ("authority", "reference")
            ),
            422,
            "identity_required",
        )
        key = "/".join(
            quote(doc[k].strip(), safe="") for k in ("authority", "reference")
        )
        values = facts(doc["text"])
        versions = result.setdefault(key, [])
        previous = semantic(versions[-1]["extracted"]) if versions else {}
        updated = semantic(values)
        if previous == updated:
            continue
        versions.append(
            dict(
                version=len(versions) + 1,
                recorded_at=utc(),
                approval_reference=p["reference"],
                expires=utc(datetime.fromisoformat(p["expires"])),
                changed_fields=[k for k in updated if previous.get(k) != updated[k]],
                extracted=values,
                digest=hashof(doc["text"]),
                review=True,
            )
        )
    return result


def isolated(raw):
    """One bounded batch. Private text travels through pipes, never command arguments."""
    require(len(raw) < 4_000_000, 413, "size")
    approval = json.loads(raw)["approval"]
    authorize(approval)
    try:
        job = subprocess.run(
            [sys.executable, "-E", "-s", "-B", "-m", "commercial.private", "--worker"],
            cwd=ROOT.parent,
            input=raw,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=20,
            check=False,
        )
    except subprocess.TimeoutExpired:
        require(False, 408, "extraction_timeout")
    require(job.returncode == 0, 422, "batch_rejected")
    authorize(approval)
    return json.loads(job.stdout)


def main():
    if sys.argv[1:] == ["--worker"]:
        raw = sys.stdin.buffer.read(4_000_000)
        require(len(raw) < 4_000_000, 413, "size")
        result = analyze(json.loads(raw))
        sys.stdout.buffer.write(json.dumps(result).encode("ascii"))
        return
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    a = parser.parse_args()
    for file in (a.input, a.output):
        require(
            not file.resolve().is_relative_to(ROOT.parent)
            and "onedrive" not in str(file.resolve()).casefold(),
            400,
            "use_private_directory",
        )
    require(a.input.stat().st_size < 4000000, 413, "size")
    with a.input.open("rb") as f:
        result = isolated(f.read(4_000_000))
    with a.output.open("x", encoding="utf8") as f:
        json.dump(result, f, indent=2)


if __name__ == "__main__":
    main()
