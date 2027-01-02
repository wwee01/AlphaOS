"""Claude audit probes for 9744c85. Constructed data only.

Run: copy to tests/test_ev_probe.py in a checkout of 9744c85, then pytest -s -k "P1 or P2 or P3 or P4 or P5 or P6 or P7 or R1 or R2 or R3".
P1, P2 and P4 print the permanent refusals of finding E1.
"""
import json, sqlite3, time
from datetime import timedelta
import pytest
from test_explore1_v1 import *   # fixtures and builders
from test_explore1_v1 import BEFORE, close_ref_tracker, math, v
from test_explore1_v1 import j, add, fill, book, call, FIRST, SECOND, LAST, CAL
from alphaos.journal import explore1_history as history

SATS=[FIRST+timedelta(weeks=k) for k in range(7)]
def outcome(j, now):
    try: return call(j, now, "evaluate")[0]
    except Exception as e: return f"{type(e).__name__}: {e}"

def test_P1_irrelevant_shadow_row_straddle(j):
    """A complete 40/20 cohort; an unrelated shadow row's witness lands 1s after the cutoff."""
    book(j)
    cols=j.one("SELECT * FROM explore_close_outcomes LIMIT 1"); cols.pop("id")
    cols.update(outcome_id="shadow1",population="shadow",arm="",status_5d="pending",r_5d=None,b_5d=None)
    j.clock[0]=FIRST-timedelta(seconds=1)
    j.conn.execute(f"INSERT INTO explore_close_outcomes ({','.join(cols)}) VALUES ({','.join('?'*len(cols))})",tuple(cols.values())); j.conn.commit()
    j.clock[0]=FIRST+timedelta(seconds=1); history.witness(j.conn)
    print("\nP1", [outcome(j,t) for t in SATS])

def test_P2_clock_step_back(j):
    book(j)
    j.clock[0]=BEFORE-timedelta(milliseconds=5)   # a 5 ms backward clock step between two writes
    add(j,21,"AFTERSTEP"); fill(j)
    j.clock[0]=BEFORE+timedelta(minutes=5); add(j,22,"NORMAL"); fill(j)
    print("\nP2", [outcome(j,t) for t in SATS])

def test_P3_installed_after_first(j, tmp_path):
    """Same as a deployment after 16 Jan 01:00 UTC."""
    j.clock[0]=FIRST+timedelta(hours=1)
    from alphaos.journal.journal_store import JournalStore
    from test_explore1_v1 import registry
    import contextlib
    with JournalStore(str(tmp_path/"late.db")) as k:
        mp=pytest.MonkeyPatch(); registry(k,mp); k.clock=j.clock
        k.insert("lineage_snapshots", dict(lineage_id="lineage", git_commit_sha="a"*40, git_dirty=0))
        book(k); print("\nP3", [outcome(k,t) for t in SATS[1:]]); mp.undo()

def test_P4_crash_before_witness_then_hour_gap(j):
    """Writer dies between commit and witness at 00:30; next hourly pass recovers at 01:30."""
    book(j)
    add(j,21,"X"); from alphaos.learning import close_ref_tracker
    close_ref_tracker.enroll(j,provider="alpaca",feed="iex")
    j.clock[0]=FIRST-timedelta(minutes=30)
    j.conn.execute("UPDATE explore_close_outcomes SET status_5d='unavailable' WHERE symbol='X'"); j.conn.commit()
    j.clock[0]=FIRST+timedelta(minutes=30); close_ref_tracker.enroll(j,provider="alpaca",feed="iex")
    print("\nP4", [outcome(j,t) for t in SATS])

def test_P5_scale_and_lock(j, monkeypatch):
    for d in range(65):
        for k in range(30):
            add(j,d,f"T{k}","A" if (k==0 and d%3==0) else None,pool=k<11,opinion="reject",confidence=(k+1)/40)
    fill(j)
    n=j.one("SELECT COUNT(*) n FROM explore_close_outcomes")["n"]; h=j.one("SELECT COUNT(*) n FROM explore1_history")["n"]
    j.clock[0]=LAST
    import threading
    waits=[]; stop=threading.Event()
    def monitor():
        c=sqlite3.connect(j.db_path,timeout=0,check_same_thread=False)
        held=None
        while not stop.is_set():
            try:
                c.execute("BEGIN IMMEDIATE"); c.rollback()
                if held: waits.append(time.time()-held); held=None
            except sqlite3.OperationalError: held=held or time.time()
            time.sleep(.01)
    th=threading.Thread(target=monitor); th.start(); t=time.time()
    r=call(j,LAST,"evaluate"); el=time.time()-t; time.sleep(.1); stop.set(); th.join()
    print(f"\nP5 rows={n} history={h} code={r[0]} cutoff={r[1].get('cutoff_utc')} seconds={el:.1f} longest_write_lock={max(waits or [0]):.1f}")

def test_P6_open_survives_damage(j):
    """Monitor-side journal opens must survive a damaged history."""
    from alphaos.journal.journal_store import JournalStore
    book(j,2,1)
    for s in ("DROP TRIGGER exp1_changed","DROP TRIGGER explore1_history_delete"): j.conn.execute(s)
    j.conn.commit()
    with JournalStore(j.db_path) as k: k.log_system_event("info","probe","ok")
    print("\nP6 open ok; evaluate ->", outcome(j,FIRST))

def test_P7_status_has_no_effect_fields(j):
    book(j); code,s=call(j,FIRST); txt=json.dumps(s)
    print("\nP7", code, sorted(s)); assert not any(w in txt for w in ("theta","\"p\"","verdict","r_5d","direction"))

def test_R1_demoted_before_cutoff_not_counted(j):
    book(j); assert call(j,BEFORE)[1]["usable_a"]==40
    j.conn.execute("UPDATE explore_close_outcomes SET enrollment_status='duplicate_in_session',unavailable_reason='duplicate_in_session' WHERE symbol='A5' AND population='arm'"); j.conn.commit(); history.witness(j.conn)
    s=call(j,FIRST)[1]; assert s["usable_a"]==39 and not s["look_reached"] and s["exclusions"]["duplicate_in_session"]==1
def test_R2_floors():
    for q,n,sess,ok in ((math.A,40,20,1),(math.A,39,20,0),(math.A,40,19,0),(math.POOL,300,20,1),(math.POOL,299,20,0),(math.POOL,300,19,0),(math.IC,20,20,1),(math.IC,19,19,0)):
        k=[n//sess+(i<n%sess) for i in range(sess)]
        d={x:[(0.,0)]*(20) for x in math.SEEDS}; d[q]=[(c*.1,c) for c in k]+[(0.,0)]*(20-sess)
        r=math.family(d)[q]; assert (r["p"] is not None)==bool(ok),(q,n,sess); assert ok or (r["theta"] is None and r["verdict"]=="inconclusive" and r["family_p"]==1)
def test_R3_tampered_state_refuses(j):
    book(j); j.conn.execute("PRAGMA recursive_triggers=OFF")
    sql=j.scalar("SELECT sql FROM sqlite_master WHERE name='exp1_changed'")
    j.conn.execute("DROP TRIGGER exp1_changed"); j.conn.execute("UPDATE explore_close_outcomes SET status_5d='unavailable' WHERE symbol='A5'"); j.conn.execute(sql); j.conn.commit()
    with pytest.raises(ValueError,match="incomplete"): call(j,FIRST,"evaluate")

def test_Q3_one_bad_row_blocks_family(j):
    """One unrelated, pending, never-matured pick with a source mismatch."""
    book(j); add(j,22,"ODD","A"); close_ref_tracker.enroll(j,provider="alpaca",feed="iex",limit=5000)
    j.conn.execute("UPDATE candidates SET direction=NULL WHERE symbol='ODD'"); j.conn.commit()
    print("\nQ3 evaluate",outcome(j,FIRST))
    try: call(j,FIRST); print("status ok")
    except Exception as e: print("status also refuses:",type(e).__name__)

