"""Claude audit probes for 8800d3f: the real Orchestrator monitor pass, constructed broker only.

Run: copy to tests/test_br_probe.py in a checkout of 8800d3f, then pytest it.
"""
import os, threading, time
from unittest.mock import Mock
import pytest
from conftest import make_settings
from alphaos.broker.alpaca_client import AlpacaClient
from alphaos.journal.journal_store import JournalStore
from alphaos.orchestrator import Orchestrator
from alphaos.safety import KillSwitch
from alphaos.util import alerts
from test_time_exit_enforcement import FakeTradingClient

CFG={"ALPHAOS_MODE":"paper","EXECUTION_PROVIDER":"alpaca_paper","ALPACA_API_KEY":"k","ALPACA_SECRET_KEY":"s","ALPACA_PAPER":"true",
 "ALPACA_BASE_URL":"https://paper-api.alpaca.markets","REAL_TRADING_ENABLED":"false","TIME_EXIT_ENFORCEMENT_ENABLED":"true","EXPLORE_1_ENABLED":"true"}
@pytest.fixture
def mk(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path); page=Mock(return_value=True); monkeypatch.setattr(alerts,"send_alert",page)
    fake=FakeTradingClient(); fake.eq=90000.0
    def get_account():
        if isinstance(fake.eq,Exception): raise fake.eq
        return {"equity":fake.eq,"last_equity":90000.0,"status":"ACTIVE","trading_blocked":False,"cash":1.0}
    fake.get_account=get_account
    def new(**o):   # a fresh process each time
        s=make_settings(**{**CFG,**o}); j=JournalStore(str(tmp_path/"l.db")); orch=Orchestrator(settings=s,journal=j)
        orch.orders.alpaca=AlpacaClient(s,j,trading_client=fake); return orch
    new.fake=fake; new.page=page; return new
def go(mk, eq, **o):
    mk.fake.eq=eq; orch=mk(**o); r=orch.run_monitor_once(); return orch,r
R=lambda o:[(r["equity"],r["verified"],r["release_epoch"]) for r in o.journal.query("SELECT * FROM campaign_equity_readings ORDER BY rowid")]

def test_e2e_latch_across_processes(mk):
    o,r=go(mk,85679.01); assert R(o)
    o,r=go(mk,85679.00); assert not KillSwitch().is_engaged()
    o,r=go(mk,85000.0); print("\n",R(o),KillSwitch().reason(),r["errors"])
    assert KillSwitch().is_engaged() and mk.page.call_count==1 and not r["errors"]
    o,r=go(mk,85000.0); assert mk.page.call_count==1 and r["scheduler_run_id"]
    o.kill_switch.release(); o,_=go(mk,85000.0); assert not KillSwitch().is_engaged()
    o,_=go(mk,85000.0); assert KillSwitch().is_engaged() and mk.page.call_count==2

def test_skipped_pass_between(mk):
    """owner-busy pass writes no reading and is not a pass"""
    go(mk,85000.0); from alphaos.scheduler.ownership import monitor_ownership
    o=mk()
    res=[]
    with monitor_ownership(o.journal) as a:
        t=threading.Thread(target=lambda:res.append(mk().run_monitor_once()["status"])); t.start(); t.join()
    print("\nskipped:",res); go(mk,85000.0); assert KillSwitch().is_engaged()

def test_broker_down(mk):
    go(mk,85000.0); _,r=go(mk,TimeoutError("x")); assert r["errors"]==[]; go(mk,85000.0); assert not KillSwitch().is_engaged()

def test_monitor_identical_with_brake_broken(mk, monkeypatch):
    import alphaos.risk.campaign_brake as cb
    monkeypatch.setattr(cb,"_record",Mock(side_effect=RuntimeError())); _,r=go(mk,80000.0); assert r["errors"]==[] and r["scheduler_run_id"]

def test_manual_release_by_deleting_file(mk):
    for _ in range(2): go(mk,85000.0)
    os.remove("data/KILL_SWITCH"); go(mk,85000.0); a=KillSwitch().is_engaged(); go(mk,85000.0); print("\nrm-release: after1",a,"after2",KillSwitch().is_engaged())
    assert a and KillSwitch().is_engaged()   # note B-N1: deleting the file is not a recorded release

def test_entry_path_fresh_equity(mk):
    o=mk(); 
    for eq,ok in ((85679.01,True),(85679.0,False)):
        mk.fake.eq=eq; mk.fake.get_orders=lambda *a,**k:[]; 
        d=o._assess_current_risk(symbol="X",direction="long",entry=100,stop=97); print("\n",eq,d.approved,d.block_reasons)
        assert ("CAMPAIGN_LOSS_BRAKE" in str(d.block_reasons)) is (not ok)
        if not ok: assert not o._risk_can_defer(d)
    assert not KillSwitch().is_engaged()

def test_unwritable_switch_latch_failure(mk, monkeypatch):
    go(mk,85000.0); monkeypatch.setattr(KillSwitch,"engage_if_clear",Mock(side_effect=PermissionError())); _,r=go(mk,85000.0)
    print("\nlatch failed: errors",r["errors"],"pages",mk.page.call_count)

def test_latched_scan_skips_and_monitor_runs(mk):
    from alphaos.scheduler import jobs
    for _ in range(2): go(mk,85000.0)
    o=mk(); assert jobs.run_scan_job.__name__; print("\n",jobs.run_scan_job(o,None)["reason"])
