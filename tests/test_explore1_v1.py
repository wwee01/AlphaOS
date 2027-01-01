"""Constructed data only. No external journal paths, broker, provider or real outcomes."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from datetime import timedelta
import json
from pathlib import Path
import sqlite3
from threading import Barrier

import pytest

from alphaos.journal import explore1_history as history
from alphaos.journal.journal_store import JournalStore
from alphaos.learning import close_ref_engine as engine, close_ref_lineage, close_ref_tracker
from alphaos.stats import explore1_math as math, explore1_roster as roster, explore1_v1 as v
from alphaos.stats.fdr import compute_verdicts
from test_close_ref_tracker import scan, sources, Bars
from alphaos.util import timeutils

FIRST, LAST = roster.FIRST, roster.LAST
SECOND = FIRST + timedelta(weeks=1)
BEFORE = FIRST - timedelta(days=1)
ROOT = Path(__file__).resolve().parents[1]
CAL = engine.pinned_calendar()


def registry(j, monkeypatch):
    docs = {name: {"utf8": (ROOT / name).read_text(), "sha256": sha} for name, sha in v.DOCUMENTS.items()}
    bound = {"documents": docs, "commit_sha": v.CONTRACT}
    for q, pid in v.IDS.items():
        params = {"hypothesis_id": q, "contract": bound, "contract_sha256": v.digest(bound),
                  "seed": math.SEEDS[q], "family": list(v.IDS), "look_rule": "unused synthetic summary"}
        j.insert("preregistrations", dict(prereg_id=pid, hypothesis=q, metric="fixture",
                 floor_effective_n=1000000, floor_span_days=1000000., analysis_not_before=FIRST.isoformat(),
                 registered_at_utc="2026-11-18", registered_at_sgt="2026-11-18", params_json=params))
    j.insert("preregistrations", dict(prereg_id="old", hypothesis="legacy synthetic", metric="fixture",
             floor_effective_n=1, floor_span_days=1., analysis_not_before="2026-01-01",
             registered_at_utc="2026-01-01", registered_at_sgt="2026-01-01", evaluated_at_utc="2026-01-02",
             ci_low=0.1, ci_high=0.3, one_sided_p_below_zero=0.02, evidence_status="ok"))
    # Only this test process trusts the constructed row hashes.
    monkeypatch.setattr(v, "PINS", {q: v.digest(j.one("SELECT * FROM preregistrations WHERE prereg_id=?", (pid,)))
                                   for q, pid in v.IDS.items()})


@pytest.fixture
def j(tmp_path, monkeypatch):
    path = tmp_path / "constructed.db"
    clock = [BEFORE]
    real_connect = sqlite3.connect

    def connect(*args, **kwargs):
        db = real_connect(*args, **kwargs)
        db.create_function("strftime", 2, lambda *_: clock[0].isoformat())
        return db

    monkeypatch.setattr(sqlite3, "connect", connect)
    monkeypatch.setattr(timeutils, "now_utc", lambda: clock[0])
    monkeypatch.setattr(v, "_now", lambda: clock[0])
    monkeypatch.setattr(v, "_revision", lambda: "b"*40)
    monkeypatch.setattr(close_ref_lineage, "committed_ordering", lambda sha: {"verified": True, "commit": sha})
    with JournalStore(str(path)) as journal:
        registry(journal, monkeypatch)
        journal.insert("lineage_snapshots", dict(lineage_id="lineage", git_commit_sha="a"*40, git_dirty=0))
        journal.clock = clock
        yield journal


def add(j, i, name, arm=None, pool=False, direction="long", opinion="watch", confidence=.5, exact=True):
    at = CAL.sessions[i].open_at_utc
    sid = f"s{i}_{name}"
    cid = scan(j, sid, name, arm, at, exact=exact)
    draw = dict(scan_batch_id=sid, window_key=sid, eligible_ids=[cid] if pool else [],
                chosen_id=cid if pool else None, policy_version="explore_1")
    j.conn.execute("UPDATE scan_batches SET explore_draw_json=? WHERE scan_batch_id=?", (json.dumps(draw), sid))
    j.conn.execute("UPDATE candidates SET direction=? WHERE candidate_id=?", (direction, cid))
    j.conn.execute("UPDATE openai_evaluations SET confidence=?,decision=?,direction=? WHERE candidate_id=?",
                   (confidence, opinion, direction, cid))
    j.conn.commit()
    return cid


def fill(j, *, fetched=None):
    close_ref_tracker.enroll(j, provider="alpaca", feed="iex", limit=5000)
    for row in j.query("SELECT * FROM explore_close_outcomes WHERE status_5d='pending'"):
        window = engine.window_from_dict(json.loads(row["decision_json"])["window"])
        when = (fetched or window.endpoint_5.close + timedelta(seconds=1)).isoformat()
        legs = []
        for symbol in (row["symbol"], "SPY"):
            r = 0. if symbol == "SPY" else (1+sum(map(ord, symbol)) % 20)/128
            leg = engine.PriceLeg(engine.METHOD, symbol, 5, window.reference.date, window.endpoint_5.date,
                                  "alpaca", "iex", "split", when, when, CAL.sha256, "complete", None,
                                  128., 128.*(1+r), r)
            legs.append(leg)
        j.conn.execute("""UPDATE explore_close_outcomes SET status_5d='complete',candidate_5d_json=?,
                       benchmark_5d_json=?,r_5d=?,b_5d=? WHERE id=?""",
                       (*(json.dumps({"leg": asdict(x)}) for x in legs), *(x.return_fraction for x in legs), row["id"]))
    j.conn.commit()
    history.witness(j.conn)


def book(j, n=40, days=20, no_pool=()):
    for i in range(days):
        if i not in no_pool:
            add(j, i, "POOL", pool=True)
    for k in range(n):
        add(j, k % days, "A"+str(k), "A+B" if k == 0 else "A", direction="short" if k == 1 else "long")
    fill(j)


def call(j, now, cmd="status"):
    j.clock[0] = now
    return v.run(cmd, Path(j.db_path))


@pytest.mark.parametrize("n,days,missing,usable,reached", [
    (39, 20, (), 39, False), (40, 19, (), 40, False), (40, 20, (), 40, True),
    (40, 21, (20,), 39, False),
])
def test_count_only(j, n, days, missing, usable, reached, monkeypatch):
    book(j, n, days, missing)
    monkeypatch.setattr(v, "family", lambda *_: pytest.fail("early effect"))
    monkeypatch.setattr(roster, "priced", lambda *_: pytest.fail("early scalar read"))
    assert call(j, FIRST-timedelta(seconds=1), "evaluate") == (2, {"refused": "look not reached"})
    code, s = call(j, FIRST)
    assert code == 0 and s["look_reached"] is reached
    assert s["matured_a"] == n and s["usable_a"] == usable and s["usable_a_sessions"] == days-len(missing)
    assert s["pool"] == days-len(missing) and s["exclusions"]["empty_matured_pool"] == n-usable
    assert set(s) == {"matured_a","matured_a_sessions","usable_a","usable_a_sessions","pool","pool_sessions",
                      "valid_ranking_sessions","exclusions","invalid_ranking_sessions","look_reached"}
    if not reached:
        assert call(j, FIRST, "evaluate")[0] == 2
    assert not j.count_rows("explore1_results")


def test_late_look_and_demotion(j):
    book(j, 39)
    j.clock[0] = FIRST + timedelta(seconds=1)
    add(j, 19, "FORTIETH", "A")
    fill(j)
    assert call(j, SECOND - timedelta(seconds=1), "evaluate")[0] == 2
    t, (counts, days, selected) = roster.select(j.conn, SECOND)
    assert t == SECOND and counts["usable_a"] == 40
    expected = v.digest(roster.priced(j.conn, selected))
    j.clock[0] = SECOND + timedelta(hours=1)
    j.conn.execute("""UPDATE explore_close_outcomes SET enrollment_status='duplicate_in_session',
                   unavailable_reason='duplicate_in_session' WHERE symbol='FORTIETH'""")
    j.conn.commit()
    history.witness(j.conn)
    add(j, 22, "LATER", "A")
    fill(j)
    code, result = call(j, LAST + timedelta(days=2), "evaluate")
    assert code == 0 and result["cutoff_utc"] == SECOND.isoformat() and result["input_sha256"] == expected
    assert result["counts"] == counts


def test_no_look_before_first_on_any_path(tmp_path, monkeypatch):
    monkeypatch.setattr(v, "_now", lambda: FIRST - timedelta(seconds=1))
    assert v.run("evaluate", tmp_path/"absent")[0] == 2
    assert not (tmp_path/"absent").exists()


def test_last_saturday_empty_and_no_previous_effect(j):
    assert call(j, LAST - timedelta(seconds=1), "evaluate")[0] == 2
    code, result = call(j, LAST, "evaluate")
    assert code == 0 and result["cutoff_utc"] == LAST.isoformat()
    assert all(r["verdict"] == "inconclusive" and r["family_p"] == 1. for r in result["results"].values())


@pytest.mark.parametrize("leg", ["candidate", "benchmark"])
def test_fetch_cutoff_and_incomplete_spy(j, leg):
    add(j, 0, "EARLY", "A")
    add(j, 0, "PARTIAL", "A")
    add(j, 0, "POOL", pool=True)
    fill(j, fetched=FIRST)
    j.conn.execute("""UPDATE explore_close_outcomes SET status_5d='pending',b_5d=NULL,
                    benchmark_5d_json=NULL WHERE symbol='PARTIAL'""")
    j.conn.execute(f"""UPDATE explore_close_outcomes SET {leg}_5d_json=json_set({leg}_5d_json,
                  '$.leg.fetched_at_utc',?) WHERE symbol='EARLY'""", ((FIRST+timedelta(microseconds=1)).isoformat(),))
    j.conn.commit()
    history.witness(j.conn)
    assert j.one("SELECT r_5d FROM explore_close_outcomes WHERE symbol='PARTIAL'")["r_5d"] is not None
    s = call(j, FIRST)[1]
    assert s["matured_a"] == 0 and s["pool"] == 1
    assert s["exclusions"]["pending"] == 2 and s["exclusions"]["late_fetch"] == 2


def test_real_writer_separates_leg_arrival_from_combined_completion(j):
    add(j, 0, "ONLY", "A", exact=False)
    close_ref_tracker.enroll(j, provider="alpaca", feed="iex")
    db = j.conn
    class Interrupted:
        def __getattr__(self, name):
            return getattr(db, name)

        def commit(self):
            db.commit()
            if db.execute("SELECT benchmark_5d_json FROM explore_close_outcomes ORDER BY id LIMIT 1").fetchone()[0]:
                raise RuntimeError("between commits")
    j.conn = Interrupted()
    try:
        with pytest.raises(RuntimeError, match="between commits"):
            close_ref_tracker.update(j, sources(Bars()), limit=1)
    finally:
        j.conn = db
    j.clock[0] = FIRST + timedelta(seconds=3)
    close_ref_tracker.update(j, sources(Bars()))
    events = history.timeline(db)
    oid = j.one("SELECT outcome_id FROM explore_close_outcomes WHERE population='arm'")["outcome_id"]
    assert history.states(events, FIRST)[oid]["status_5d"] == "pending"
    assert history.states(events, SECOND)[oid]["status_5d"] == "complete"
    assert call(j, SECOND)[1]["matured_a"] == 1


def test_straddled_commit_refuses_without_moving_look(j):
    add(j, 0, "P", pool=True)
    close_ref_tracker.enroll(j, provider="alpaca", feed="iex")
    j.clock[0] = FIRST - timedelta(seconds=1)
    j.conn.execute("UPDATE explore_close_outcomes SET status_5d='unavailable'")
    j.clock[0] = FIRST + timedelta(seconds=1)
    j.conn.commit()
    history.witness(j.conn)
    with pytest.raises(ValueError, match="visibility unproven"):
        call(j, LAST, "evaluate")
    assert not j.count_rows("explore1_results")


@pytest.mark.parametrize("n,mode,valid", [(9,"normal",0),(10,"normal",1),(10,"watch",0),(10,"flat",0)])
def test_ranking_roster(j, n, mode, valid):
    for k in range(n):
        add(j, 0, f"T{k}", opinion="propose" if k == 0 and mode != "watch" else "watch",
            confidence=k/10)
    fill(j)
    if mode == "flat":
        j.conn.execute("UPDATE explore_close_outcomes SET r_5d=0.1")
        j.conn.commit()
    j.insert("openai_evaluations", dict(candidate_id="cand_s0_T0", symbol="T0", eval_id="later",
             decision="reject", direction="long", confidence=.99, validation_status="passed"))
    assert call(j, FIRST)[1]["valid_ranking_sessions"] == valid
    if valid:
        rows = roster.select(j.conn, FIRST)[1][2]
        assert len(rows) == 10 and rows[0]["opinion"] == "propose" and rows[0]["confidence"] == 0


def test_failsafe_and_nonfinite_excluded(j):
    add(j, 0, "BAD")
    add(j, 0, "NAN")
    j.conn.execute("""UPDATE openai_evaluations SET risk_flags_json='["OPENAI_REJECT"]' WHERE symbol='BAD'""")
    j.conn.execute("UPDATE openai_evaluations SET confidence=NULL WHERE symbol='NAN'")
    j.conn.commit()
    fill(j)
    counts = call(j, FIRST)[1]["exclusions"]
    assert counts["evaluator_failsafe"] == counts["nonfinite_confidence"] == 1


def test_atomic_family_rollback_retry_repeat_and_legacy(j, monkeypatch):
    book(j)
    original = j.query("SELECT * FROM preregistrations ORDER BY id")
    before = compute_verdicts([r for r in original if r["evaluated_at_utc"]])
    assert before
    j.conn.execute("""CREATE TRIGGER abort_third BEFORE INSERT ON explore1_results
                   WHEN (SELECT count(*) FROM explore1_results)=2 BEGIN SELECT RAISE(ABORT,'third'); END""")
    with pytest.raises(sqlite3.IntegrityError, match="third"):
        call(j, FIRST, "evaluate")
    assert j.count_rows("explore1_results") == 0
    j.conn.execute("DROP TRIGGER abort_third")
    code, result = call(j, FIRST, "evaluate")
    assert code == 0
    rows = j.query("SELECT * FROM explore1_results")
    assert len(rows) == 3 and {r["question"] for r in rows} == set(v.IDS)
    for r in rows:
        assert r["code_sha"] == "b"*40 and r["numpy_version"] == v.np.__version__
        assert v.digest(json.loads(r["inputs_json"])) == r["input_sha256"] == result["input_sha256"]
        assert json.loads(r["contracts_json"])["registrations"] == v.PINS
    monkeypatch.setattr(v, "family", lambda *_: pytest.fail("second look"))
    code, saved = call(j, SECOND, "evaluate")
    assert code == 3 and saved["results"] == result["results"]
    assert "results" not in call(j, SECOND)[1]
    after = j.query("SELECT * FROM preregistrations ORDER BY id")
    assert original == after and compute_verdicts([r for r in after if r["evaluated_at_utc"]]) == before
    for table in ("explore1_results", "explore1_history"):
        for statement in (f"DELETE FROM {table}", f"INSERT OR REPLACE INTO {table} SELECT * FROM {table}",
                          f"UPDATE {table} SET "+("code_sha=code_sha" if table=="explore1_results" else "id=id")):
            with pytest.raises(sqlite3.IntegrityError, match="append only"):
                j.conn.execute(statement)
            j.conn.rollback()


def test_simultaneous(j):
    book(j)
    j.clock[0] = FIRST
    barrier = Barrier(2)
    def attempt(_):
        barrier.wait(timeout=10)
        return v.run("evaluate", Path(j.db_path))
    with ThreadPoolExecutor(max_workers=2) as pool:
        answers = list(pool.map(attempt, range(2)))
    assert sorted(x[0] for x in answers) == [0, 3]
    assert answers[0][1]["results"] == answers[1][1]["results"]
    assert j.count_rows("explore1_results") == 3


@pytest.mark.parametrize("which", ["row", *v.DOCUMENTS])
def test_registration_and_embedded_document_pins(j, which, monkeypatch):
    if which == "row":
        j.conn.execute("UPDATE preregistrations SET hypothesis='different' WHERE prereg_id=?", (v.IDS[v.IC],))
    else:
        row = j.one("SELECT * FROM preregistrations WHERE prereg_id=?", (v.IDS[v.A],))
        p = json.loads(row["params_json"])
        p["contract"]["documents"][which]["utf8"] += " "
        p["contract_sha256"] = v.digest(p["contract"])
        row["params_json"] = v.canonical(p)
        j.conn.execute("UPDATE preregistrations SET params_json=? WHERE prereg_id=?", (row["params_json"], row["prereg_id"]))
        monkeypatch.setitem(v.PINS, v.A, v.digest(row))
    j.conn.commit()
    with pytest.raises(ValueError, match="changed"):
        call(j, LAST, "evaluate")
    assert not j.count_rows("explore1_results")


@pytest.mark.parametrize("sql", [
    "UPDATE candidates SET symbol='WRONG'",
    "UPDATE candidates SET arm='B' WHERE arm='A'",
    "UPDATE openai_evaluations SET candidate_id='different'",
    "UPDATE openai_evaluations SET direction='short'",
    "UPDATE scan_batches SET explore_draw_json=json_set(explore_draw_json,'$.scan_batch_id','copy')",
    "UPDATE explore_close_outcomes SET source_id='wrong' WHERE population='evaluator'",
    "UPDATE explore_close_outcomes SET b_5d=.9",
    "UPDATE explore_close_outcomes SET endpoint_5d='2026-11-24'",
    "UPDATE explore_close_outcomes SET decision_json=json_set(decision_json,'$.ranking_eligible',0) WHERE population='evaluator'",
])
def test_source_or_price_mismatch_refuses(j, sql):
    add(j, 0, "ABC", "A")
    add(j, 0, "XYZ", pool=True)
    fill(j)
    j.conn.execute(sql)
    j.conn.commit()
    with pytest.raises((ValueError, KeyError)):
        call(j, LAST, "evaluate")
    assert not j.count_rows("explore1_results")


def test_immutable_history_baseline_and_gap(j):
    add(j, 0, "ABC", "A")
    fill(j)
    prior = j.query("SELECT * FROM explore_close_outcomes")
    j.conn.execute("DROP TRIGGER exp1_changed")
    with pytest.raises(ValueError, match="protection"):
        call(j, LAST, "evaluate")
    assert prior == j.query("SELECT * FROM explore_close_outcomes")


def test_first_install_on_constructed_existing_ledger(tmp_path):
    # Recreate the old schema without any EXPLORE-1 history or result objects.
    from alphaos.journal.schema import SCHEMA
    path = tmp_path / "prior.db"
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    for name, ddl in SCHEMA:
        if not name.startswith("explore1_"):
            db.execute(ddl)
    db.execute("""INSERT INTO explore_close_outcomes
        (outcome_id,method,population,arm,candidate_id,symbol,source_table,source_id,basis,
        calendar_version,enrollment_status,decision_json,provider,feed,adjustment,created_at_utc,created_at_sgt)
        VALUES ('synthetic','close_ref_v1','arm','A','candidate','XYZ','scan_batches','s','exact_routing_v1',
        'calendar','ready','{}','alpaca','iex','split','2026-12-10','2026-12-10')""")
    db.commit()
    before = list(db.execute("SELECT * FROM explore_close_outcomes"))
    db.close()
    for _ in range(2):
        with JournalStore(str(path)) as journal:
            assert list(journal.conn.execute("SELECT * FROM explore_close_outcomes")) == before
            assert [e["kind"] for e in history.timeline(journal.conn)] == ["start", "state", "visible"]
            assert not journal.count_rows("explore1_results")


def test_endpoint_and_shared_calendar_gaps(j):
    add(j, 0, "A", "A")
    add(j, 2, "B", pool=True)
    fill(j)
    _, (_, days, rows) = roster.select(j.conn, BEFORE)
    assert days == [s.date for s in CAL.sessions[:3]]
    daily = math.series(days, roster.priced(j.conn, rows))
    assert all(len(s)==3 and s[1]==(0.,0) for s in daily.values())
    _, (early, _, _) = roster.select(j.conn, CAL.sessions[5].close)
    assert early["matured_a"] == 0


def test_rank_and_sign_once():
    assert math.ranks([0,3,3,1]) == [1,3.5,3.5,2]
    opinions = [("reject",.9),("reject",.2),("watch",.9),("watch",.1),("propose",.1),("propose",.8)]
    rows = [dict(opinion=o, confidence=c, r=r) for (o,c),r in zip(opinions, [0,1,2,2,3,4])]
    assert math.spearman(rows) == pytest.approx(1)
    daily = math.series(["D"], [
        dict(question=math.A, D="D", direction="short", r=.04, b=.01),
        dict(question=math.POOL, D="D", direction="long", r=.02, b=.01),
        dict(question=math.POOL, D="D", direction="short", r=.04, b=.01)])
    assert daily[math.A][0] == pytest.approx((-.05,1))
    assert daily[math.POOL][0] == pytest.approx((.04,2))


@pytest.mark.parametrize("effect", [-1, 0, 1])
def test_planted_family(effect):
    results = math.family({q: [(effect*n,n)]*20 for q,n in zip(math.SEEDS,[2,15,1])})
    for q, r in results.items():
        expected = effect>0 or (q==math.POOL and effect<0)
        assert r["verdict"] == ("supported" if expected else "not supported")
        assert r["theta"] == effect
    assert results[math.POOL]["direction"] == {-1:"negative",0:"zero",1:"positive"}[effect]


def test_floors_invalid_blocks_and_bh(monkeypatch):
    from unittest.mock import Mock
    # Invalid denominators occur when all blocks miss the sole nonempty session.
    _, _, n = math.bootstrap([(1.,1)]+[(0.,0)]*59, math.A)
    assert 0 < n < 9500
    bootstrap = Mock(side_effect=[(.2,.04,9500),(.1,.02,9499)])
    monkeypatch.setattr(math,"bootstrap",bootstrap)
    results = math.family({math.A:[(1,2)]*20,math.POOL:[(1,14)]*20,math.IC:[(.3,1)]*20})
    assert results[math.A]["adjusted_p"] == pytest.approx(.12)
    assert results[math.A]["verdict"] == "not supported"
    assert results[math.POOL]["reason"] == "insufficient sample"
    assert results[math.IC]["reason"] == "bootstrap failed"
    assert results[math.IC]["family_p"] == results[math.POOL]["family_p"] == 1
    assert bootstrap.call_count == 2


def test_fixed_vectors():
    data = json.loads((ROOT / "tests/fixtures/explore1_vectors.json").read_text())
    for q, seed in math.SEEDS.items():
        fixture = data[q]
        pairs = fixture["pairs"]
        assert math.blocks(len(pairs), seed)[:2].tolist() == fixture["first_indices"]
        assert math.bootstrap(pairs,q) == pytest.approx((fixture["theta"],fixture["p"],fixture["valid"]))


def test_all_three_full_floors_and_unchanged_status_after_write(j):
    for day in range(20):
        for k in range(15):
            add(j, day, f"P{k}", pool=True, opinion="reject", confidence=(k+1)/16)
        add(j, day, "X", "A+B", opinion="propose", confidence=.9)
        add(j, day, "Y", "A", opinion="propose", confidence=.8)
    fill(j)
    before = call(j, FIRST)
    assert before[1]["usable_a"] == 40 and before[1]["pool"] == 300
    assert before[1]["valid_ranking_sessions"] == 20
    code, result = call(j, SECOND, "evaluate")
    assert code == 0 and result["cutoff_utc"] == FIRST.isoformat()
    assert [result["results"][q]["n"] for q in v.IDS] == [40,300,20]
    assert all(x["G"] == 20 and x["valid"] == 10000 for x in result["results"].values())
    assert call(j, SECOND) == before


def test_fortieth_combined_completion_after_cutoff(j):
    book(j,39)
    add(j, 19, "DELAY", "A")
    close_ref_tracker.enroll(j, provider="alpaca", feed="iex")
    # Both legs can already be in the pending row, one transaction before the
    # combined completion. Its first proven complete state is on the later side.
    j.conn.execute("""UPDATE explore_close_outcomes SET
        (candidate_5d_json,benchmark_5d_json,r_5d,b_5d) =
        (SELECT json_set(candidate_5d_json,'$.leg.symbol','DELAY'),benchmark_5d_json,r_5d,b_5d
         FROM explore_close_outcomes WHERE symbol='A19' AND population='arm') WHERE symbol='DELAY'""")
    j.conn.commit()
    assert call(j,FIRST,"evaluate")[0] == 2
    j.clock[0] = FIRST + timedelta(seconds=1)
    j.conn.execute("UPDATE explore_close_outcomes SET status_5d='complete' WHERE symbol='DELAY'")
    j.conn.commit()
    history.witness(j.conn)
    code, outcome = call(j,LAST,"evaluate")
    assert code == 0 and outcome["cutoff_utc"] == SECOND.isoformat()


def test_late_baseline_never_fabricates_earlier_look(j):
    with pytest.raises(ValueError,match="visibility unproven"):
        history.states(history.timeline(j.conn), BEFORE - timedelta(seconds=1))


def test_fresh_receipt_after_interrupted_writer(j):
    add(j, 0, "RECOVER", "A")
    close_ref_tracker.enroll(j, provider="alpaca", feed="iex")
    j.conn.execute("UPDATE explore_close_outcomes SET status_5d='unavailable'")
    j.conn.commit()
    assert history.timeline(j.conn)[-1]["kind"] == "state"
    j.clock[0] += timedelta(minutes=10)
    assert close_ref_tracker.enroll(j,provider="alpaca",feed="iex")["inserted"] == 0
    latest = history.timeline(j.conn)[-1]
    assert latest["kind"] == "visible" and latest["time"] == j.clock[0]


def test_count_cli_blind_and_no_time_override(j, monkeypatch, capsys):
    import sys
    add(j,0,"COUNT", "A")
    fill(j)
    monkeypatch.setattr(sys,"argv",["explore1_v1","status","--db",j.db_path])
    assert v.main()==0
    counts=json.loads(capsys.readouterr().out)
    assert counts["matured_a"]==1 and not counts["look_reached"]
    assert "COUNT" not in str(counts)
    monkeypatch.setattr(sys,"argv",["explore1_v1","evaluate","--db",j.db_path,"--as-of",LAST.isoformat()])
    with pytest.raises(SystemExit):
        v.main()
