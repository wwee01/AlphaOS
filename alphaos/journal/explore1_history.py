"""Cutoff evidence only. No prices, estimates or scores enter the history."""
from __future__ import annotations

from datetime import datetime, timezone

TABLES = [
    ("explore1_history", """
        CREATE TABLE IF NOT EXISTS explore1_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kind TEXT NOT NULL CHECK(kind IN ('start','state','visible')),
            recorded_utc TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
            outcome_id TEXT,
            enrollment_status TEXT,
            unavailable_reason TEXT,
            status_5d TEXT,
            CHECK ((kind='state') = (outcome_id IS NOT NULL))
        )"""),
    ("explore1_results", """
        CREATE TABLE IF NOT EXISTS explore1_results (
            question TEXT PRIMARY KEY NOT NULL CHECK(question IN
                ('H-EXP1-A','H-EXP1-POOL','H-EXP1-IC-EVAL')),
            prereg_id TEXT NOT NULL,
            cutoff_utc TEXT NOT NULL,
            written_utc TEXT NOT NULL,
            code_sha TEXT NOT NULL,
            numpy_version TEXT NOT NULL,
            contracts_json TEXT NOT NULL,
            input_sha256 TEXT NOT NULL,
            inputs_json TEXT NOT NULL,
            counts_json TEXT NOT NULL,
            result_json TEXT NOT NULL
        ) WITHOUT ROWID"""),
]

_FIELDS = "outcome_id,enrollment_status,unavailable_reason,status_5d"
_TRIGGERS = {
    "exp1_enrolled": "AFTER INSERT ON explore_close_outcomes WHEN NEW.method='close_ref_v1'",
    "exp1_changed": """AFTER UPDATE OF enrollment_status,unavailable_reason,status_5d
        ON explore_close_outcomes WHEN NEW.method='close_ref_v1' AND
        (OLD.enrollment_status IS NOT NEW.enrollment_status OR
         OLD.unavailable_reason IS NOT NEW.unavailable_reason OR OLD.status_5d IS NOT NEW.status_5d)""",
}
for name in _TRIGGERS:
    _TRIGGERS[name] += f""" BEGIN INSERT INTO explore1_history(kind,{_FIELDS})
        VALUES('state',NEW.outcome_id,NEW.enrollment_status,NEW.unavailable_reason,NEW.status_5d); END"""
for table, key in (("explore1_history", "id"), ("explore1_results", "question")):
    for op in ("UPDATE", "DELETE", "INSERT"):
        condition = (f" WHEN EXISTS (SELECT 1 FROM {table} WHERE {key}=NEW.{key})"
                     if op == "INSERT" else "")
        _TRIGGERS[f"{table}_{op.lower()}"] = (
            f"BEFORE {op} ON {table}{condition} BEGIN SELECT RAISE(ABORT,'append only'); END")


def verify_triggers(db):
    actual = dict(db.execute("SELECT name,sql FROM sqlite_master WHERE type='trigger'"))
    if any(actual.get(name) != f"CREATE TRIGGER {name} {body}" for name, body in _TRIGGERS.items()):
        raise ValueError("EXPLORE-1 cutoff history protection missing or changed")


def witness(db):
    """An independent statement AFTER commit proves the preceding changes visible.

    Even after a crash the next writer can witness earlier commits. Never backdate
    a witness to the time of an uncommitted update.
    """
    if db.in_transaction:
        raise RuntimeError("visibility observation inside write transaction")
    with db:
        db.execute("""INSERT INTO explore1_history(kind) SELECT 'visible'
                      WHERE (SELECT kind FROM explore1_history ORDER BY id DESC LIMIT 1)!='visible'""")


def install(db):
    if db.execute("SELECT 1 FROM explore1_history LIMIT 1").fetchone():
        # Integrity failures must refuse the scientific look, never block
        # unrelated journal users such as protection or exit monitoring.
        return
    with db:
        db.execute("BEGIN IMMEDIATE")
        if not db.execute("SELECT 1 FROM explore1_history LIMIT 1").fetchone():
            for name, body in _TRIGGERS.items():
                db.execute(f"CREATE TRIGGER {name} {body}")
            db.execute("INSERT INTO explore1_history(kind) VALUES ('start')")
            db.execute(f"""INSERT INTO explore1_history(kind,{_FIELDS})
                           SELECT 'state',{_FIELDS} FROM explore_close_outcomes
                           WHERE method='close_ref_v1' ORDER BY id""")
    witness(db)


def instant(s: str) -> datetime:
    t = datetime.fromisoformat(s)
    if t.tzinfo is None:
        raise ValueError("timestamp without offset")
    return t.astimezone(timezone.utc)


def timeline(db):
    verify_triggers(db)
    events = [dict(r) for r in db.execute("SELECT * FROM explore1_history ORDER BY id")]
    if not events or events[0]["kind"] != "start":
        raise ValueError("missing history baseline")
    last = {}
    previous = None
    for i, e in enumerate(events, 1):
        t = instant(e["recorded_utc"])
        if e["id"] != i or (previous and t < previous) or (i > 1 and e["kind"] == "start"):
            raise ValueError("discontinuous cutoff history")
        previous = e["time"] = t
        if e["kind"] == "state":
            last[e["outcome_id"]] = tuple(e[k] for k in _FIELDS.split(",")[1:])
    current = {r[0]: tuple(r[1:]) for r in db.execute(
        f"SELECT {_FIELDS} FROM explore_close_outcomes WHERE method='close_ref_v1'")}
    if current != last:
        raise ValueError("incomplete cutoff history")
    return events


def states(events, cutoff, *, current=False):
    """A write before T and no visibility proof by T is ambiguous. Fail closed."""
    state = {}
    visible = False
    for e in events:
        if not current and e["time"] > cutoff:
            break
        # SQLite records milliseconds. A witness in the cutoff millisecond
        # cannot prove that the preceding commit was visible by its first instant.
        visible = e["kind"] == "visible" and e["time"] < cutoff
        if e["kind"] == "state":
            state[e["outcome_id"]] = e
    if not current and not visible:
        raise ValueError("cutoff visibility unproven")
    return state
