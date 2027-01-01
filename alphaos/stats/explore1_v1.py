"""Manual EXPLORE-1 v1. Only CK may instruct the one evaluate invocation.

python -m alphaos.stats.explore1_v1 status --db PATH
python -m alphaos.stats.explore1_v1 evaluate --db PATH

No scheduled entry point, alternate contract, time override or preview of effects.
"""
from __future__ import annotations

import argparse
from contextlib import closing
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess

import numpy as np

from alphaos.journal.explore1_history import instant
from alphaos.learning.close_ref_engine import PINNED_CALENDAR_SHA256
from alphaos.stats import explore1_roster as roster
from alphaos.stats.explore1_math import A, IC, POOL, SEEDS, family, series

CONTRACT = "f7452f6d994b1f1edeb49633d1f1805798a8bfc6"
DOCUMENTS = {
    "docs/research/explore1-governor-and-registration-v1-2026-11-16.md":
        "a73369d4c1ef173b88a5de12fa1bbafa4a633dca211d90642934986a8e04c6a6",
    "docs/research/explore1-rule-addendum-1-2026-11-17.md":
        "bc00419d200ed2f92ac62b8398efdf002b8fd0875cf5882600d5995717f7187e",
}
IDS = {A: "prereg_c1b61ea18ba4", POOL: "prereg_33d3f0c7ea57", IC: "prereg_699b00b2a9b9"}
# Canonical full rows from the audited November 18 production readback.
PINS = {
    A: "624810fb30b18b21a1fe6552641966220056056cb35e68683966ca576dbed9e9",
    POOL: "b801059fda14e075c4575dfbcf59b84a5bd032f7bdcbe97da9149cbd6265ab6f",
    IC: "85ea8965b3f975945b9224e9d32df0c28b5d9de3753706e51f85acd73c1338ce",
}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def check_contracts(db):
    for q, pid in IDS.items():
        row = db.execute("SELECT * FROM preregistrations WHERE prereg_id=?", (pid,)).fetchone()
        if not row or digest(dict(row)) != PINS[q] or row["evaluated_at_utc"] is not None:
            raise ValueError("registration changed")
        params = json.loads(row["params_json"])
        contract = params["contract"]
        docs = contract["documents"]
        if (contract["commit_sha"] != CONTRACT or digest(contract) != params["contract_sha256"]
                or set(docs) != set(DOCUMENTS) or params["hypothesis_id"] != q
                or params["seed"] != SEEDS[q] or params["family"] != list(IDS)):
            raise ValueError("registration contract changed")
        for name, pin in DOCUMENTS.items():
            if docs[name]["sha256"] != pin or hashlib.sha256(docs[name]["utf8"].encode()).hexdigest() != pin:
                raise ValueError("embedded document changed")


def _revision():
    root = Path(__file__).resolve().parents[2]

    def git(*args):
        return subprocess.check_output(["git", *args], cwd=root, timeout=10, text=True).strip()

    sha = git("rev-parse", "HEAD")
    if (len(sha) != 40 or git("status", "--porcelain", "--", "alphaos", "pyproject.toml")
            or git("rev-parse", "HEAD") != sha):
        raise ValueError("unverified application revision")
    return sha


def _now():
    return datetime.now(timezone.utc)


def _write(db, t, counts, days, selected):
    sha = _revision()
    inputs = roster.priced(db, selected)
    receipts = dict(commit=CONTRACT, registrations=PINS, documents=DOCUMENTS,
                    calendar=PINNED_CALENDAR_SHA256)
    results = family(series(days, inputs))
    written = _now().isoformat()
    if _revision() != sha:
        raise ValueError("changed application revision")
    payload = (t.isoformat(), written, sha, np.__version__, canonical(receipts), digest(inputs),
               canonical(inputs), canonical(counts))
    for q, result in results.items():
        db.execute("""INSERT INTO explore1_results
            (question,prereg_id,cutoff_utc,written_utc,code_sha,numpy_version,
             contracts_json,input_sha256,inputs_json,counts_json,result_json)
             VALUES(?,?,?,?,?,?,?,?,?,?,?)""", (q, IDS[q], *payload, canonical(result)))
    if db.execute("SELECT COUNT(*) FROM explore1_results").fetchone()[0] != 3:
        raise ValueError("incomplete family write")
    check_contracts(db)
    return {"cutoff_utc": t.isoformat(), "results": results, "counts": counts, "input_sha256": digest(inputs)}


def run(command: str, path: Path):
    if command not in ("status", "evaluate"):
        raise ValueError("unknown command")
    write = command == "evaluate"
    if write and _now() < roster.FIRST:
        return 2, {"refused": "look not reached"}
    mode = "rw" if write else "ro"
    uri = path.resolve(strict=True).as_uri() + "?mode=" + mode
    with closing(sqlite3.connect(uri, uri=True, timeout=30)) as db, db:
        db.row_factory = sqlite3.Row
        if not write:
            db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        check_contracts(db)
        now = _now()
        if write:
            prior = db.execute("SELECT question,cutoff_utc FROM explore1_results").fetchall()
            if prior:
                if ({r["question"] for r in prior} != set(IDS)
                        or len({r["cutoff_utc"] for r in prior}) != 1):
                    raise ValueError("family closed with inconsistent records")
                cutoff = instant(prior[0]["cutoff_utc"])
                if now < cutoff or now < roster.FIRST:
                    return 2, {"refused": "look not reached"}
                saved = {q: json.loads(body) for q, body in
                         db.execute("SELECT question,result_json FROM explore1_results")}
                return 3, {"refused": "already evaluated", "cutoff_utc": cutoff.isoformat(), "results": saved}
        t, (counts, days, selected) = roster.select(db, now)
        if not write:
            return 0, dict(counts, look_reached=t is not None)
        if t is None or now < t:
            return 2, {"refused": "look not reached"}
        return 0, _write(db, t, counts, days, selected)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("status", "evaluate"))
    parser.add_argument("--db", type=Path, required=True)
    args = parser.parse_args()
    try:
        code, response = run(args.command, args.db)
        print(canonical(response))
        return code
    except Exception as exc:
        # Never echo source rows, JSON errors, SQL values or tentative estimates.
        print(canonical({"refused": "verification or storage failed", "error_type": type(exc).__name__}))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
