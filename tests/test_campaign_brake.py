"""No real accounts. Real SQLite ledger and real file-backed emergency stop."""
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from alphaos.journal.journal_store import JournalStore
from alphaos.risk import RiskEngine, campaign_brake
from alphaos.safety import KillSwitch
from alphaos.util import alerts, timeutils
from test_execution_lifecycle_repair import add_entry, restart, setup
from test_lifecycle_partial_recovery import fill_leg
from test_time_exit_enforcement import FakeTradingClient, _NOW, _paper_om


@pytest.fixture
def manager(tmp_path, monkeypatch):
    _, _, om = _paper_om(FakeTradingClient(), journal=JournalStore(str(tmp_path / "db")),
                         kill_switch=KillSwitch(str(tmp_path / "KILL_SWITCH")),
                         EXPLORE_1_ENABLED="true", PAPER_EQUITY="80000")
    monkeypatch.setattr(alerts, "send_alert", Mock(return_value=True))
    return om


def check(om, value):
    return RiskEngine(om.settings).assess(direction="long", entry=100, stop=97, equity=value)


@pytest.mark.parametrize("value,ok", [(85679.01, True), (85679, False), (85678.99, False), (None, True)])
def test_single_read_only_blocks_entry(manager, value, ok):
    d = check(manager, value)
    assert d.approved is ok
    assert [x["code"] for x in d.block_reasons] == ([] if ok else ["CAMPAIGN_LOSS_BRAKE"])
    assert not manager.kill_switch.is_engaged()
    assert not manager.journal.count_rows("campaign_equity_readings")


def run(om, value=85679, *, source="scheduled"):
    j = om.journal
    rid = str(j.count_rows("scheduler_runs"))
    j.insert("scheduler_runs", dict(scheduler_run_id=rid, run_type="monitor",
                                    status="started", trigger_source=source))
    om.alpaca.get_account = Mock(side_effect=value) if isinstance(value, Exception) else Mock(return_value={"equity": value})
    return om.reconcile()


def readings(om):
    return om.journal.query("SELECT * FROM campaign_equity_readings ORDER BY rowid")


def test_restart_duplicate_followup_release_and_page(manager, tmp_path):
    run(manager)
    manager.reconcile()
    assert len(readings(manager)) == manager.alpaca.get_account.call_count == 1
    assert not manager.kill_switch.is_engaged()
    _, om = restart(FakeTradingClient(), manager.settings, manager.journal, tmp_path)
    run(om, 85000, source="manual_cli")
    assert om.kill_switch.is_engaged()
    run(om, 84000, source="followup")
    assert len(readings(om)) == 3
    alerts.send_alert.assert_called_once()
    page = alerts.send_alert.call_args
    assert page.kwargs["priority"] == "urgent"
    assert all(t in page.args[2] for t in ["85,679.00", "85,000.00", "release", "halt again"] +
               [r["observed_at_utc"] for r in readings(om)[:2]])
    assert om.journal.one("SELECT severity FROM system_events WHERE category='campaign_brake'")["severity"].lower() == "critical"
    run(om, 90000)
    assert om.kill_switch.is_engaged()
    om.kill_switch.release()
    run(om)
    assert not om.kill_switch.is_engaged()
    run(om)
    assert om.kill_switch.is_engaged() and alerts.send_alert.call_count == 2


@pytest.mark.parametrize("middle", [85679.01, None, float("nan"), float("inf"), 0, -1, True, TimeoutError()])
def test_interruption(manager, middle):
    run(manager)
    run(manager, middle)
    run(manager)
    assert not manager.kill_switch.is_engaged()
    assert len(readings(manager)) == 3
    row = readings(manager)[1]
    assert row["verified"] == int(middle == 85679.01)
    assert row["equity"] == (85679.01 if middle == 85679.01 else None)


def test_release_even_between_passes_and_existing_reason(manager):
    run(manager)
    manager.kill_switch.engage("operator")
    manager.kill_switch.release()
    run(manager)
    assert not manager.kill_switch.is_engaged()
    manager.kill_switch.engage("operator")
    run(manager)
    assert manager.kill_switch.reason() == "operator"
    assert len(readings(manager)) == 3
    alerts.send_alert.assert_not_called()


def test_release_during_read(manager, monkeypatch):
    run(manager)
    def during_read(om):
        om.kill_switch.engage()
        om.kill_switch.release()
        return 85000
    with monkeypatch.context() as patch:
        patch.setattr(campaign_brake, "_equity", during_read)
        run(manager)
    run(manager)
    assert not manager.kill_switch.is_engaged()


def test_failure_isolated_and_missing_pass_breaks_streak(manager, monkeypatch):
    normal = run(manager)
    with monkeypatch.context() as patch:
        patch.setattr(campaign_brake, "_record", Mock(side_effect=OSError()))
        assert run(manager) == normal
    assert run(manager) == normal
    assert not manager.kill_switch.is_engaged()
    def fail(*args, **kw):
        assert manager.kill_switch.is_engaged()
        raise TimeoutError()
    alerts.send_alert.side_effect = fail
    assert run(manager) == normal
    assert manager.kill_switch.is_engaged()
    assert run(manager) == normal
    alerts.send_alert.assert_called_once()


@pytest.mark.parametrize("key,value", [("explore_1_enabled", False), ("execution_provider", "simulated_internal")])
def test_inactive(manager, key, value):
    object.__setattr__(manager.settings, key, value)
    manager.real_paper = manager.settings.real_paper_execution
    assert check(manager, 85000).approved
    run(manager)
    run(manager)
    manager.alpaca.get_account.assert_not_called()
    assert not readings(manager) and not manager.kill_switch.is_engaged()


@pytest.mark.parametrize("exit_kind", ["stop", "target", "expiry", "recovery"])
def test_halt_blocks_new_risk_but_allows_exit_and_recovery(tmp_path, monkeypatch, exit_kind):
    fake, settings, journal, om, pos, boid = setup(tmp_path)
    object.__setattr__(settings, "explore_1_enabled", True)
    monkeypatch.setattr(alerts, "send_alert", Mock(return_value=True))
    monkeypatch.setattr(timeutils, "now_utc", lambda: _NOW)
    with monkeypatch.context() as patch:
        patch.setattr(om, "enforce_time_exits", lambda: dict(closed=[], deferred=[], errors=[]))
        run(om)
        run(om)
    assert om.kill_switch.is_engaged()
    with monkeypatch.context() as patch:
        patch.setattr(om, "_blocked", lambda proposal, code, *_: code)
        assert om.execute_proposal(SimpleNamespace(proposal_id="new")) == "KILL_SWITCH_ACTIVE"
    if exit_kind in ("stop", "target"):
        add_entry(journal, pos, boid)
        fill_leg(fake, "take_profit" if exit_kind == "target" else "stop_loss",
                 10, status="filled", price=112 if exit_kind == "target" else 94)
        assert len(om.reconcile()["exits"]) == 1
    elif exit_kind == "expiry":
        assert len(om.enforce_time_exits(now=_NOW)["closed"]) == 1
    else:
        fake.raise_on_close_for.add("XLV")
        assert om.enforce_time_exits(now=_NOW)["deferred"][0]["reprotected"]
    assert om.kill_switch.is_engaged()
