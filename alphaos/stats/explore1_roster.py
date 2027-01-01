"""Count-only selection for the EXPLORE-1 single look. Never derive a return."""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
import hashlib
import json
import math

from alphaos.journal.explore1_history import instant, states, timeline
from alphaos.learning import close_ref_engine as engine
from alphaos.learning import close_ref_mapping as mapping
from alphaos.stats.explore1_math import A, IC, POOL

FIRST = datetime(2027, 1, 16, 1, tzinfo=timezone.utc)
LAST = datetime(2027, 2, 27, 1, tzinfo=timezone.utc)


def require(condition):
    if not condition:
        raise ValueError("EXPLORE-1 input identity or provenance mismatch")


# Project only identity and timing fields. In particular, no returns, close prices
# or current statuses enter the trigger. Eligibility comes from the as-of history.
_QUERY = """
SELECT o.outcome_id, o.population, o.arm, o.symbol, o.candidate_id, o.scan_batch_id,
       o.source_table, o.source_id, o.source_commit, o.basis, o.source_ordering_json,
       o.decision_instant_utc, o.lower_bound_utc, o.upper_bound_utc, o.decision_json,
       o.reference_session, o.endpoint_5d, o.calendar_version, o.method,
       o.provider, o.feed, o.adjustment,
       json_extract(o.candidate_5d_json,'$.leg.fetched_at_utc') AS asset_fetch,
       json_extract(o.benchmark_5d_json,'$.leg.fetched_at_utc') AS spy_fetch,
       c.id AS cid, c.symbol AS candidate_symbol, c.scan_batch_id AS candidate_scan,
       c.policy_version, c.direction, c.shadow_tier, c.arm AS candidate_arm,
       s.id AS sid, s.explore_draw_json, s.explore_routed_at_utc, s.completed_at_utc
FROM explore_close_outcomes o
LEFT JOIN candidates c ON c.candidate_id=o.candidate_id
LEFT JOIN scan_batches s ON s.scan_batch_id=o.scan_batch_id
WHERE o.method='close_ref_v1' AND o.population!='shadow'
ORDER BY o.reference_session,o.population,o.arm,o.symbol,o.outcome_id
"""


def _originals(db):
    originals: dict = {}
    for r in db.execute("""
        SELECT e.id,e.eval_id,e.candidate_id,e.symbol,e.created_at_utc,e.direction,
               e.decision,e.confidence,e.is_mock,e.validation_status,e.risk_flags_json
        FROM openai_evaluations e JOIN explore_close_outcomes o ON o.candidate_id=e.candidate_id
        WHERE o.method='close_ref_v1' AND o.population='evaluator'"""):
        key = r["candidate_id"]
        try:
            pair = (instant(r["created_at_utc"]), r["id"])
        except (TypeError, ValueError):
            # Never promote a later valid opinion over an unorderable original.
            # Already unavailable enrollments still contribute their reason.
            originals[key] = None
            continue
        if key not in originals or (originals[key] and pair < originals[key][0]):
            originals[key] = pair, dict(r)
    return originals


def _source(row, originals, calendar):
    d = json.loads(row["decision_json"])
    for k in ("population", "arm", "symbol", "candidate_id", "scan_batch_id", "source_table",
              "source_id", "source_commit", "basis", "calendar_version", "lower_bound_utc", "upper_bound_utc"):
        require(d[k] == row[k])
    identity = [row[k] for k in ("population", "arm", "candidate_id", "source_table", "source_id")]
    require(row["outcome_id"] == "close_" + hashlib.sha256(
        json.dumps(identity, separators=(",", ":")).encode()).hexdigest())
    require(d["status"] == "ready" and d["decision_at_utc"] == row["decision_instant_utc"]
            and d["candidate_row_id"] == row["cid"] and d["scan_row_id"] == row["sid"]
            and row["candidate_symbol"] == row["symbol"] and row["candidate_scan"] == row["scan_batch_id"]
            and row["shadow_tier"] == 0 and row["policy_version"] == "explore_1"
            and row["direction"] in ("long", "short") and row["completed_at_utc"]
            and row["calendar_version"] == calendar.sha256)
    exact = d["decision_at_utc"]
    start = instant(exact or d["lower_bound_utc"])
    require(start >= mapping.CAMPAIGN_START)
    window = engine.resolve_window(start, calendar)
    body = engine.window_to_dict(window)
    if not exact:
        end = instant(d["upper_bound_utc"])
        require(start <= end and engine.resolve_window(end, calendar).reference == window.reference)
        body["decision_at_utc"] = None
    require(body == d["window"] and row["reference_session"] == window.reference.date
            and row["endpoint_5d"] == window.endpoint_5.date)
    proof = json.loads(row["source_ordering_json"])
    if row["population"] == "evaluator":
        require(originals.get(row["candidate_id"]) is not None)
        _, op = originals[row["candidate_id"]]
        require(row["source_table"] == "openai_evaluations" and row["source_id"] == op["eval_id"]
                and row["basis"] == "exact_evaluation_v1" and row["arm"] == ""
                and op["symbol"] == row["symbol"] and instant(op["created_at_utc"]) == start)
        reason = mapping._ranking_reason(row, op, proof.get("verified") is True)
        require(d["ranking_eligible"] is (reason is None) and d["ranking_exclusion_reason"] == reason)
        if not reason:
            require(proof["commit"] == row["source_commit"])
        return op, reason
    require(row["source_table"] == "scan_batches" and row["source_id"] == row["scan_batch_id"])
    if exact:
        require(row["basis"] == "exact_routing_v1" and instant(row["explore_routed_at_utc"]) == start)
        if d["lower_bound_utc"] and d["upper_bound_utc"]:
            require(instant(d["lower_bound_utc"]) <= start <= instant(d["upper_bound_utc"]))
    else:
        require(row["basis"] == "bounded_routing_v1" and row["explore_routed_at_utc"] is None
                and proof["verified"] is True and proof["commit"] == row["source_commit"])
    draw = json.loads(row["explore_draw_json"])
    require(draw["policy_version"] == "explore_1")
    if row["population"] == "pool":
        require(isinstance(draw["eligible_ids"], list) and row["arm"] == ""
                and draw["scan_batch_id"] == row["scan_batch_id"]
                and draw["window_key"] is not None and draw["eligible_ids"].count(row["candidate_id"]) == 1)
    else:
        require(row["population"] == "arm" and row["arm"] == "A" and row["candidate_arm"] in ("A", "A+B"))
    return None, None


def _valid_day(db, roster):
    if len(roster) < 10:
        return "fewer_than_ten"
    if len({(r["opinion"], None if r["opinion"] == "watch" else r["confidence"]) for r in roster}) == 1:
        return "constant_scores"
    # Only a boolean crosses the database boundary. No scores, ranks, arithmetic
    # on returns, sign or effect size are needed to establish session validity.
    ids = json.dumps([r["outcome_id"] for r in roster])
    varied = db.execute("""SELECT COUNT(DISTINCT r_5d)>1 FROM explore_close_outcomes
                          WHERE outcome_id IN (SELECT value FROM json_each(?))""", (ids,)).fetchone()[0]
    return None if varied else "constant_returns"


def _cohort(db, rows, history, calendar, originals, cutoff, *, current=False, trigger=False):
    state = states(history, cutoff, current=current)
    ends = {s.date: s.close for s in calendar.sessions}
    days, seen = set(), set()
    excluded: Counter[str] = Counter()
    arms, pool = [], []
    rankings = defaultdict(list)
    for row in rows:
        oid = row["outcome_id"]
        if oid not in state:
            continue
        event = state[oid]
        pop, day = row["population"], row["reference_session"]
        if row["endpoint_5d"] and ends[row["endpoint_5d"]] >= cutoff:
            excluded["endpoint_not_closed"] += 1
            continue
        if event["enrollment_status"] != "ready":
            excluded[event["unavailable_reason"] or event["enrollment_status"]] += 1
            continue
        require(day in ends and row["endpoint_5d"] in ends)
        days.add(day)
        if pop == "arm" and row["arm"] != "A":
            require(row["arm"] in ("B", "C"))
            continue
        if trigger and pop == "evaluator":
            continue
        op, reason = _source(row, originals, calendar)
        if reason:
            excluded[reason] += 1
            continue
        key = (pop, row["symbol"], day)
        require(key not in seen)
        seen.add(key)
        if event["status_5d"] != "complete":
            excluded[event["status_5d"]] += 1
            continue
        if max(instant(row["asset_fetch"]), instant(row["spy_fetch"])) > cutoff:
            excluded["late_fetch"] += 1
            continue
        item = dict(outcome_id=oid, D=day, symbol=row["symbol"], candidate_id=row["candidate_id"],
                    direction=row["direction"], source_id=row["source_id"], scan_batch_id=row["scan_batch_id"],
                    source_table=row["source_table"], endpoint=row["endpoint_5d"], history_id=event["id"],
                    candidate_fetched=row["asset_fetch"], benchmark_fetched=row["spy_fetch"],
                    provider=row["provider"], feed=row["feed"], adjustment=row["adjustment"])
        if op:
            item.update(question=IC, opinion=op["decision"], confidence=op["confidence"])
            rankings[day].append(item)
        elif pop == "arm":
            item.update(question=A)
            arms.append(item)
        else:
            item.update(question=POOL)
            pool.append(item)
    matched = {r["D"] for r in pool}
    usable = [r for r in arms if r["D"] in matched]
    n_days = len({r["D"] for r in usable})
    if trigger:
        return len(usable) >= 40 and n_days >= 20
    excluded["empty_matured_pool"] += len(arms) - len(usable)
    valid = []
    invalid: Counter[str] = Counter()
    for roster in rankings.values():
        problem = _valid_day(db, roster)
        if problem:
            invalid[problem] += 1
        else:
            valid.extend(roster)
    counts = dict(matured_a=len(arms), matured_a_sessions=len({r["D"] for r in arms}),
                  usable_a=len(usable), usable_a_sessions=n_days, pool=len(pool), pool_sessions=len(matched),
                  valid_ranking_sessions=len(rankings)-sum(invalid.values()), exclusions=dict(excluded),
                  invalid_ranking_sessions=dict(invalid))
    sessions = [s.date for s in calendar.sessions if days and min(days) <= s.date <= max(days)]
    selected = sorted(usable + pool + valid, key=lambda r: (r["D"], r["question"], r["symbol"], r["outcome_id"]))
    return counts, sessions, selected


def select(db, now):
    history = timeline(db)
    calendar = engine.pinned_calendar()
    rows = [dict(row) for row in db.execute(_QUERY)]
    originals = _originals(db)
    args = db, rows, history, calendar, originals
    t = FIRST
    while t <= now:
        if _cohort(*args, t, trigger=True) or t == LAST:
            return t, _cohort(*args, t)
        t += timedelta(days=7)
    return None, _cohort(*args, now, current=True)


def priced(db, selected):
    """Load the frozen unsigned fractions only after the one-look gate."""
    result = []
    closes = {s.date: s.close for s in engine.pinned_calendar().sessions}
    for item in selected:
        row = db.execute("""SELECT candidate_5d_json,benchmark_5d_json,r_5d,b_5d
                           FROM explore_close_outcomes WHERE outcome_id=?""", (item["outcome_id"],)).fetchone()
        require(item["adjustment"] == "split" and item["feed"] and item["provider"])
        for i, symbol in enumerate((item["symbol"], "SPY")):
            leg = engine.PriceLeg(**json.loads(row[i])["leg"])
            require(leg.method == engine.METHOD and leg.status == "complete" and leg.symbol == symbol
                    and leg.horizon == 5 and leg.reference_date == item["D"] and leg.endpoint_date == item["endpoint"]
                    and leg.calendar_sha256 == engine.PINNED_CALENDAR_SHA256
                    and (leg.provider, leg.feed, leg.adjustment) == (item["provider"], item["feed"], "split")
                    and closes[item["endpoint"]] <= instant(leg.requested_at_utc) <= instant(leg.fetched_at_utc)
                    and all(type(p) is float and math.isfinite(p) and p > 0
                            for p in (leg.reference_close, leg.endpoint_close))
                    and leg.return_fraction == row[i+2] and math.isfinite(row[i+2]))
        result.append(dict(item, r=row[2], b=row[3]))
    return result
