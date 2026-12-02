"""Offline pending-exit integration: real ledger, jobs, accounting and watchdog.

The SDK fixture alone supplies broker responses. Only startup, the empty local
simulated-position monitor, alerts and time are replaced. No provider is built.
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
import json
from types import SimpleNamespace

import pytest

from alphaos.execution import protection_watchdog, time_exit_lifecycle
from alphaos.execution.time_exit_lifecycle import TimeExitLifecycle
from alphaos.journal.journal_store import JournalStore
from alphaos.orchestrator import Orchestrator
from alphaos.scheduler import exit_followup, worker
from alphaos.scheduler.ownership import monitor_ownership
from alphaos.util import alerts, timeutils
from test_execution_lifecycle_repair import setup, restart
from test_time_exit_enforcement import _NOW, _NOW_DATE, _open_broker_position, _opened_date_for


class Clock:
    def __init__(self):
        self.value = 0.0
        self.actions = []
        self.sleeps = []
        self.on_sleep = None

    def __call__(self):
        return self.value

    def sleep(self, seconds):
        assert 0 < seconds <= 5
        if self.on_sleep:
            self.on_sleep()
        self.sleeps.append(seconds)
        self.value += seconds
        for at, action in list(self.actions):
            if self.value >= at:
                self.actions.remove((at, action))
                action()


class Rig:
    def __init__(self, tmp_path, monkeypatch):
        self.tmp_path = tmp_path
        self.clock = Clock()
        monkeypatch.setattr(timeutils, "now_utc", lambda: _NOW + timedelta(seconds=self.clock()))
        monkeypatch.setattr(time_exit_lifecycle, "sleep", lambda seconds: None)
        monkeypatch.setattr(alerts, "send_alert", lambda *args, **kwargs: {"sent": False})
        self.fake, self.settings, self.journal, self.manager, self.pos, _ = setup(tmp_path, persistent=True)
        object.__setattr__(self.settings, "db_path", self.journal.db_path)
        self.fake.close_fill_price["XLV"] = None
        first = self.manager.enforce_time_exits(now=_NOW)
        self.close_id = first["errors"][0]["pending_close_order"]
        self.path = self.journal.db_path
        self.passes = []
        self.factories = 0
        self.make_orch()

    def make_orch(self):
        # Use actual monitor orchestration and JobRunner, without construction
        # side effects or data clients. There are no simulated positions.
        orch = object.__new__(Orchestrator)
        orch.settings, orch.journal, orch.orders = self.settings, self.journal, self.manager
        orch._ensure_startup = lambda: None
        orch.positions = SimpleNamespace(monitor=lambda **kwargs: [])
        orch.close = self.journal.close
        run = orch.run_monitor_once

        def monitor(**kwargs):
            self.passes.append(self.clock())
            return run(**kwargs)

        orch.run_monitor_once = monitor
        self.orch = orch

    def factory(self):
        self.factories += 1
        return self.orch

    def fill(self, qty=10, price=106, at=None, terminal=False):
        order = self.fake.orders[self.close_id]
        order.status = "filled" if qty == 10 else ("canceled" if terminal else "partially_filled")
        order.filled_qty, order.filled_avg_price = qty, price
        order.filled_at = (_NOW + timedelta(seconds=self.clock() if at is None else at)).isoformat()
        self.fake.set_broker_qty("XLV", 10 - qty)

    def reboot(self):
        self.journal, self.manager = restart(self.fake, self.settings, self.journal, self.tmp_path)
        self.make_orch()

    def follow(self, **overrides):
        return exit_followup.follow_pending_exits(
            self.settings, clock=self.clock, sleep=self.clock.sleep,
            orch_factory=overrides.get("orch_factory", self.factory),
        )

    def saved(self):
        journal = JournalStore(self.path, read_only=True)
        try:
            return {name: journal.query(f"SELECT * FROM {name} ORDER BY id") for name in
                    ("positions", "paper_orders", "paper_fills", "exits", "trade_outcomes",
                     "job_runs", "scheduler_runs", "protection_checks")}
        finally:
            journal.close()


@pytest.fixture
def rig(tmp_path, monkeypatch):
    value = Rig(tmp_path, monkeypatch)
    yield value
    try:
        value.journal.close()
    except Exception:
        pass


def assert_single_close(rig, fills=1, passes=1):
    saved = rig.saved()
    assert saved["positions"][0]["status"] == "closed"
    assert len(saved["paper_fills"]) == fills
    assert sum(row["qty"] for row in saved["paper_fills"]) == 10
    assert len(saved["exits"]) == len(saved["trade_outcomes"]) == 1
    assert saved["trade_outcomes"][0]["gross_pnl"] == pytest.approx(60)
    assert len([row for row in saved["paper_orders"] if row["order_type"] == "market"]) == 1
    assert sum(op == "close" for op, _ in rig.fake.call_log) == 1
    assert len(saved["job_runs"]) == len(saved["scheduler_runs"]) == passes
    assert all(row["status"] == "completed" for row in saved["job_runs"] + saved["scheduler_runs"])
    assert json.loads(saved["job_runs"][-1]["result_summary_json"])["worker_role"] == "monitor"
    return saved


@pytest.mark.parametrize("delay,observed", [(56, 60), (95, 95), (178, 180)])
def test_delayed_fill_runs_real_monitor_and_accounts_once(rig, delay, observed):
    rig.clock.actions.append((delay, lambda: rig.fill(at=delay)))
    result = rig.follow()
    assert result["status"] == "completed"
    assert rig.passes == [observed]
    saved = assert_single_close(rig)
    assert saved["trade_outcomes"][0]["created_at_utc"] == (_NOW + timedelta(seconds=delay)).isoformat()
    assert result["monitor_health"]["entry_ready"] is True


def test_partial_then_full_has_two_fill_deltas_one_exit(rig):
    rig.clock.actions.extend([(56, lambda: rig.fill(6, 105, at=56)), (95, lambda: rig.fill(at=95))])
    result = rig.follow()
    assert result["status"] == "completed"
    assert rig.passes == [60, 95]
    saved = assert_single_close(rig, fills=2, passes=2)
    assert [(r["qty"], r["price"]) for r in saved["paper_fills"]] == [(6, 105), (4, 107.5)]
    assert result["monitor_health"]["entry_ready"] is True


def test_response_saved_before_accounting_crash_still_refreshes(rig, monkeypatch):
    rig.fill()
    original = rig.manager._record_broker_exit

    def crash(*args, **kwargs):
        raise SystemExit("synthetic crash after response, before accounting")

    monkeypatch.setattr(rig.manager, "_record_broker_exit", crash)
    with pytest.raises(SystemExit):
        rig.manager.enforce_time_exits(now=_NOW)
    row = rig.journal.one("SELECT * FROM paper_orders WHERE order_type='market'")
    assert json.loads(row["raw_response_json"])["filled_qty"] == 10
    assert rig.journal.scalar("SELECT count(*) FROM paper_fills") == 0
    monkeypatch.setattr(rig.manager, "_record_broker_exit", original)
    rig.reboot()
    result = rig.follow()
    assert result["status"] == "completed"
    assert rig.passes == [0]
    assert_single_close(rig)


def test_pending_intent_survives_process_restart_without_new_submission(rig):
    rig.reboot()
    object.__setattr__(rig.settings, "time_exit_enforcement_enabled", False)
    rig.clock.actions.append((95, lambda: rig.fill(at=95)))
    assert rig.follow()["status"] == "completed"
    assert_single_close(rig)


@pytest.mark.parametrize("failure", ["unknown", "404", "wrong_symbol", "wrong_client_id", "regressing_fill", "unknown_status"])
def test_unverified_probe_does_not_admit_monitor_or_submission(rig, monkeypatch, failure):
    if failure == "regressing_fill":
        rig.fill(6, 105)
        rig.manager.enforce_time_exits(now=_NOW)
        assert rig.journal.scalar("SELECT sum(qty) FROM paper_fills") == 6
        rig.fill(5, 105)
    elif failure in {"wrong_symbol", "wrong_client_id", "unknown_status"}:
        rig.fill()
        field = {"wrong_symbol": "symbol", "wrong_client_id": "client_order_id", "unknown_status": "status"}[failure]
        setattr(rig.fake.orders[rig.close_id], field, "foreign")
    else:
        def failed(oid):
            error = TimeoutError("offline uncertain read") if failure == "unknown" else RuntimeError("offline missing")
            if failure == "404":
                error.status_code = 404
            raise error
        monkeypatch.setattr(rig.fake, "get_order_by_id", failed)
    monkeypatch.setattr(exit_followup, "ADMISSION_SECONDS", 10)
    result = rig.follow()
    assert result["status"] == "pending"
    assert result["polls"] and all(p["errors"] and not p["refresh"] for p in result["polls"])
    assert rig.passes == []
    assert len(rig.saved()["exits"]) == 0
    assert len(rig.saved()["trade_outcomes"]) == 0
    assert sum(op == "close" for op, _ in rig.fake.call_log) == 1
    assert result["monitor_health"]["entry_ready"] is False


def test_terminal_partial_only_recovers_verified_residual_protection(rig):
    rig.fill(6, 105, terminal=True)
    result = rig.follow()
    saved = rig.saved()
    assert result["status"] == "completed"
    assert rig.passes == [0]
    assert saved["positions"][0]["status"] == "open" and saved["positions"][0]["qty"] == 4
    assert len(saved["paper_fills"]) == 1 and saved["paper_fills"][0]["qty"] == 6
    assert not saved["exits"] and not saved["trade_outcomes"]
    assert sum(op == "close" for op, _ in rig.fake.call_log) == 1
    assert sum(op == "oco" for op, _ in rig.fake.call_log) == 1
    assert rig.fake._by_symbol["XLV"].qty == 4


def test_crash_after_atomic_close_before_watchdog_gets_real_sweep(rig):
    rig.fill()
    assert len(rig.manager.enforce_time_exits(now=_NOW)["closed"]) == 1
    assert rig.journal.position_by_id(rig.pos["position_id"])["status"] == "closed"
    assert protection_watchdog.has_blocking_incident(rig.journal)
    rig.reboot()
    result = rig.follow()
    assert result["status"] == "completed" and rig.passes == [0]
    assert result["monitor_health"]["entry_ready"] is True
    assert_single_close(rig)


def test_pending_without_original_incident_still_blocks_entry(rig, monkeypatch):
    # Reproduce a crash boundary after persisting pending state but before the
    # initial incident. This removes only fixture incident records.
    rig.journal.conn.execute("DELETE FROM protection_checks")
    rig.journal.conn.commit()
    monkeypatch.setattr(exit_followup, "ADMISSION_SECONDS", 5)
    result = rig.follow()
    assert result["status"] == "pending" and rig.passes == []
    assert result["monitor_health"]["protection_blocking"] is True
    assert result["monitor_health"]["entry_ready"] is False
    assert rig.saved()["protection_checks"]


@pytest.mark.parametrize("unknown,title", [(False, "AlphaOS: exit awaiting broker fill"),
                                           (True, "AlphaOS: execution needs review")])
def test_pending_and_unknown_alerts_are_distinct_and_deduplicated(rig, monkeypatch, unknown, title):
    rig.journal.conn.execute("DELETE FROM protection_checks")
    rig.journal.conn.commit()
    sent = []
    monkeypatch.setattr(alerts, "send_alert", lambda *args, **kwargs: sent.append((args[1], kwargs["priority"])))
    monkeypatch.setattr(exit_followup, "ADMISSION_SECONDS", 10)
    if unknown:
        def failed(oid):
            raise TimeoutError("fixture uncertain broker read")
        monkeypatch.setattr(rig.fake, "get_order_by_id", failed)
    result = rig.follow()
    assert len(result["polls"]) == 2
    assert sent == [(title, "high")]
    checks = rig.saved()["protection_checks"]
    assert len(checks) >= 2 and all(row["severity"] == "critical" for row in checks)
    assert result["monitor_health"]["entry_ready"] is False


@pytest.mark.parametrize("qty", [True, float("nan"), 11.0])
def test_malformed_normalized_fill_quantity_never_admits_monitor(rig, monkeypatch, qty):
    norm = rig.manager.alpaca.get_order(rig.close_id)
    norm["filled_qty"] = qty
    monkeypatch.setattr(rig.manager.alpaca, "get_order", lambda oid: norm)
    monkeypatch.setattr(exit_followup, "ADMISSION_SECONDS", 5)
    result = rig.follow()
    assert result["polls"][0]["errors"] and not result["polls"][0]["refresh"]
    assert rig.passes == [] and not rig.saved()["paper_fills"]


def test_no_progress_terminal_does_not_starve_later_fill(rig, monkeypatch):
    _open_broker_position(rig.journal, rig.fake, symbol="OTHER", qty=10,
                         opened_market_date=_opened_date_for(_NOW_DATE, 5))
    rig.fake.close_fill_price["OTHER"] = None
    rig.manager.enforce_time_exits(now=_NOW)
    other = rig.journal.one("SELECT * FROM paper_orders WHERE order_type='market' AND symbol='OTHER'")
    rig.fill()
    record = rig.manager._record_broker_exit

    def accounting(pos, *args, **kwargs):
        if pos["symbol"] == "XLV":
            raise RuntimeError("fixture accounting failure")
        return record(pos, *args, **kwargs)

    monkeypatch.setattr(rig.manager, "_record_broker_exit", accounting)
    monkeypatch.setattr(exit_followup, "ADMISSION_SECONDS", 20)

    def later():
        order = rig.fake.orders[other["broker_order_id"]]
        order.status, order.filled_qty, order.filled_avg_price = "filled", 10, 106
        order.filled_at = (_NOW + timedelta(seconds=10)).isoformat()
        rig.fake.set_broker_qty("OTHER", 0)

    rig.clock.actions.append((10, later))
    result = rig.follow()
    assert rig.passes == [0, 10]
    assert result["status"] == "pending" and result["monitor_health"]["entry_ready"] is False
    saved = rig.saved()
    assert len(saved["exits"]) == len(saved["trade_outcomes"]) == 1
    assert saved["trade_outcomes"][0]["symbol"] == "OTHER"
    assert len(saved["job_runs"]) == 2


def test_unrelated_open_position_incident_is_not_cleared(rig):
    other, _ = _open_broker_position(rig.journal, rig.fake, symbol="OTHER", qty=3,
                                    opened_market_date=_opened_date_for(_NOW_DATE, 1))
    rig.fake.leg("OTHER", "stop_loss").status = "canceled"
    TimeExitLifecycle(rig.manager).incident(other, "fixture unrelated lost protection")
    rig.fill()
    result = rig.follow()
    assert result["status"] == "completed"
    assert result["monitor_health"]["entry_ready"] is False
    assert result["monitor_health"]["protection_blocking"] is True
    assert any(r["position_id"] == other["position_id"] and r["resolved_at_utc"] is None
               for r in rig.saved()["protection_checks"])


def test_sleep_releases_lock_and_concurrent_worker_cannot_duplicate_pass(rig):
    seen = []

    def try_owner():
        with monitor_ownership(SimpleNamespace(db_path=rig.path)) as acquired:
            return acquired

    def check_sleep():
        with ThreadPoolExecutor(max_workers=1) as pool:
            seen.append(pool.submit(try_owner).result(timeout=3))

    original = rig.orch.run_monitor_once
    contenders = []

    def monitor(**kwargs):
        def contender():
            return exit_followup.follow_pending_exits(
                rig.settings, clock=rig.clock, sleep=rig.clock.sleep,
                orch_factory=lambda: pytest.fail("busy worker must not construct"))
        with ThreadPoolExecutor(max_workers=1) as pool:
            contenders.append(pool.submit(contender).result(timeout=3))
        return original(**kwargs)

    rig.orch.run_monitor_once = monitor
    rig.clock.on_sleep = check_sleep
    rig.clock.actions.append((10, lambda: rig.fill(at=10)))
    assert rig.follow()["status"] == "completed"
    assert seen == [True, True]
    assert contenders[0]["reason"] == "monitor_owner_busy"
    assert_single_close(rig)


@pytest.mark.parametrize("second_pending", [False, True])
def test_slow_get_finishing_after_deadline_does_not_admit_monitor_or_more_gets(rig, monkeypatch, second_pending):
    if second_pending:
        _open_broker_position(rig.journal, rig.fake, symbol="OTHER", qty=10,
                             opened_market_date=_opened_date_for(_NOW_DATE, 5))
        rig.fake.close_fill_price["OTHER"] = None
        rig.manager.enforce_time_exits(now=_NOW)
        assert len(exit_followup.pending_exits(rig.journal)) == 2
    get = rig.fake.get_order_by_id
    requests = []

    def slow(oid):
        requests.append((rig.clock(), oid))
        rig.fill()
        rig.clock.value = 241
        return get(oid)

    monkeypatch.setattr(rig.fake, "get_order_by_id", slow)
    result = rig.follow()
    assert result["status"] == "pending"
    assert len(requests) == 1 and rig.passes == []
    assert not rig.clock.sleeps
    assert not rig.saved()["paper_fills"]


def test_exact_admission_deadline_prevents_get_and_pass(rig, monkeypatch):
    monkeypatch.setattr(exit_followup, "ADMISSION_SECONDS", 0)
    before = list(rig.fake.call_log)
    assert rig.follow()["status"] == "pending"
    assert rig.factories == 0 and rig.fake.call_log == before and rig.passes == []


def test_slow_initial_local_lookup_prevents_constructor(rig, monkeypatch):
    pending = exit_followup.pending_exits

    def slow(journal):
        rows = pending(journal)
        rig.clock.value = 240
        return rows

    monkeypatch.setattr(exit_followup, "pending_exits", slow)
    before = list(rig.fake.call_log)
    result = rig.follow()
    assert result["status"] == "pending"
    assert rig.factories == 0 and rig.fake.call_log == before and rig.passes == []


def test_slow_local_probe_preparation_prevents_order_get(rig, monkeypatch):
    rows = exit_followup.pending_exits(rig.journal)
    lookup = rig.journal.position_by_id

    def slow(pid):
        position = lookup(pid)
        rig.clock.value = 240
        return position

    monkeypatch.setattr(rig.journal, "position_by_id", slow)
    before = list(rig.fake.call_log)
    probe = exit_followup._probe(rig.orch, rows, 240, rig.clock, set())
    assert not probe["observations"] and not probe["refresh"]
    assert rig.fake.call_log == before


def test_pending_polling_stops_at_240_without_get_at_boundary(rig):
    before = len([1 for op, _ in rig.fake.call_log if op == "get_order"])
    result = rig.follow()
    after = len([1 for op, _ in rig.fake.call_log if op == "get_order"])
    assert result["status"] == "pending" and rig.clock() == 240
    assert len(result["polls"]) == after - before == 48
    assert len(rig.clock.sleeps) == 48 and rig.passes == []


@pytest.mark.parametrize("state", ["fused", "failed", "inflight_job", "inflight_pass"])
def test_followup_preserves_existing_fuse_and_unfinished_ownership(rig, state):
    if state in {"fused", "failed"}:
        for index in range(rig.settings.scheduler_max_consecutive_failures if state == "fused" else 1):
            rig.journal.insert("job_runs", {"job_run_id": f"old_{index}", "job_type": "monitor",
                "lock_key": f"old:{index}", "status": "failed", "started_at_utc": _NOW.isoformat(),
                "started_at_sgt": timeutils.stamp().local_sgt,
                "finished_at_utc": _NOW.isoformat()})
    elif state == "inflight_job":
        rig.journal.insert("job_runs", {"job_run_id": "old", "job_type": "monitor",
            "lock_key": "old", "status": "started", "started_at_utc": _NOW.isoformat(),
            "started_at_sgt": timeutils.stamp().local_sgt})
    else:
        rig.journal.insert("scheduler_runs", {"scheduler_run_id": "old", "run_type": "monitor",
            "trigger_source": "manual_cli", "status": "started", "started_at_utc": _NOW.isoformat()})
    rig.fill()
    before = list(rig.fake.call_log)
    result = rig.follow()
    assert result["status"] == "blocked"
    assert result["reason"] == {"fused": "monitor_fused", "failed": "monitor_failed"}.get(state, "monitor_inflight_requires_review")
    assert rig.passes == [] and rig.fake.call_log == before


def test_no_pending_intent_never_constructs_orchestrator(tmp_path):
    path = str(tmp_path / "empty.db")
    JournalStore(path).close()
    result = exit_followup.follow_pending_exits(
        SimpleNamespace(db_path=path), orch_factory=lambda: pytest.fail("no-work constructor"))
    assert result["status"] == "not_needed"


def test_worker_domain_code_one_can_follow_real_progress(monkeypatch, capsys):
    monkeypatch.setattr(worker, "load_settings", lambda: SimpleNamespace())
    original = {"role": "monitor", "entry_ready": False, "monitor_health": {"ok": False},
                "results": [{"job_type": "monitor", "status": "completed", "completed_with_incidents": True}]}
    monkeypatch.setattr(worker, "run_role", lambda *args: (original, 1))
    calls = []

    def follow(settings):
        calls.append(settings)
        return {"status": "completed", "monitor_health": {"ok": True, "entry_ready": True}}

    monkeypatch.setattr(exit_followup, "follow_pending_exits", follow)
    assert worker.main(["--role", "monitor"]) == 0
    assert len(calls) == 1
    assert json.loads(capsys.readouterr().out)["entry_ready"] is True


@pytest.mark.parametrize("status", ["failed", "fused", "blocked"])
def test_worker_initial_job_failure_never_bypassed(monkeypatch, capsys, status):
    monkeypatch.setattr(worker, "load_settings", lambda: SimpleNamespace())
    initial = {"role": "monitor", "results": [{"job_type": "monitor", "status": status}],
               "monitor_health": {"ok": False}, "entry_ready": False}
    monkeypatch.setattr(worker, "run_role", lambda *args: (initial, 1))
    monkeypatch.setattr(exit_followup, "follow_pending_exits", lambda *args: pytest.fail("failed initial job admitted followup"))
    assert worker.main(["--role", "monitor"]) == 1
    assert json.loads(capsys.readouterr().out)["entry_ready"] is False


def test_worker_blocked_followup_without_health_cannot_leave_stale_ready(monkeypatch, capsys):
    monkeypatch.setattr(worker, "load_settings", lambda: SimpleNamespace())
    monkeypatch.setattr(worker, "run_role", lambda *args: ({"results": [], "entry_ready": True,
        "monitor_health": {"ok": True, "entry_ready": True}}, 0))
    monkeypatch.setattr(exit_followup, "follow_pending_exits", lambda *args: {"status": "blocked", "reason": "monitor_fused"})
    assert worker.main(["--role", "monitor"]) == 1
    assert json.loads(capsys.readouterr().out)["entry_ready"] is False
