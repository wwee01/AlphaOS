"""Bounded discovery of fills on already-submitted time exits.

Discovery uses order GETs only. Progress requests the ordinary monitor, whose
existing accounting, watchdog, reduction/protection rules and readiness proof
remain authoritative. That monitor can also cancel stale entries or initiate
other due time exits; the complete worker is not a broker-read-only operation.

No new service: the dedicated monitor CLI stays for up to 240 seconds of
admissions, sleeping five seconds outside ownership. An admitted SDK call or
monitor pass may finish later. After exit/crash the existing five-minute launch
trigger discovers durable pending intents again; this is not continuous cover.
"""
from __future__ import annotations

import math
import time
from types import SimpleNamespace

from alphaos.constants import Severity
from alphaos.execution import ledger_ops
from alphaos.execution.time_exit_lifecycle import TimeExitLifecycle, TERMINAL, WORKING_CLOSE_STATUSES
from alphaos.journal.journal_store import JournalStore
from alphaos.scheduler import cadence
from alphaos.scheduler.job_runner import JobRunner
from alphaos.scheduler.monitor_health import monitor_health
from alphaos.scheduler.ownership import monitor_ownership
from alphaos.util.ids import new_id

POLL_SECONDS = 5.0
ADMISSION_SECONDS = 240.0
MAX_POLLS = 49


def pending_exits(journal) -> list[dict]:
    """Read durable intents; never use a lost in-memory submission response."""
    result = []
    for row in journal.query(
        "SELECT * FROM paper_orders WHERE execution_source='alpaca_paper' "
        "AND order_type='market' ORDER BY id"
    ):
        meta = ledger_ops.metadata(row)
        if meta.get("purpose") != "time_exit":
            continue
        pos = journal.position_by_id(meta.get("position_id"))
        if not pos:
            continue
        active = pos.get("status") == "open" and meta.get("phase") in {"working", "submitting", "unknown"}
        # A crash after the atomic close but before the watchdog must still
        # get the normal monitor's incident resolution and readiness proof.
        needs_sweep = pos.get("status") == "closed" and meta.get("phase") == "complete" and journal.one(
            "SELECT 1 FROM protection_checks WHERE position_id=? AND resolved_at_utc IS NULL "
            "AND protection_status IN ('unprotected','unverifiable','closed_mismatch') LIMIT 1",
            (pos["position_id"],),
        )
        if active or needs_sweep:
            result.append(row)
    return result


def _probe(orch, rows, deadline, clock, attempted) -> dict:
    lifecycle = TimeExitLifecycle(orch.orders)
    result: dict = {"refresh": False, "observations": [], "errors": [], "refresh_keys": []}
    for row in rows:
        if clock() >= deadline:
            break
        pos = orch.journal.position_by_id(ledger_ops.metadata(row).get("position_id"))
        if pos["status"] == "closed":
            sweep_key = (row["order_id"], "closed_incident")
            if sweep_key not in attempted:
                result["refresh"] = True
                result["refresh_keys"].append(sweep_key)
            continue
        try:
            if row.get("symbol") != pos.get("symbol"):
                raise ValueError("local order symbol mismatch")
            if clock() >= deadline:
                break
            norm = lifecycle._lookup(row)
            lifecycle._validate_close(pos, row, norm)
            booked = float(orch.journal.scalar(
                "SELECT coalesce(sum(qty),0) FROM paper_fills WHERE order_id=?", (row["order_id"],)
            ))
            if not math.isfinite(booked) or norm["filled_qty"] < booked - 1e-8:
                raise ValueError("cumulative fill moved behind committed accounting")
            status = (norm.get("status") or "").lower()
            if status not in TERMINAL | WORKING_CLOSE_STATUSES:
                raise ValueError("unrecognized or suspended closing order state")
            result["observations"].append({"order_id": row["order_id"], "status": status,
                                           "filled_qty": norm["filled_qty"], "booked_qty": booked})
            # Compare with committed fills, not the saved broker response:
            # an interrupted monitor may have saved a response before booking.
            key = (row["order_id"], status, norm["filled_qty"], booked)
            if norm["filled_qty"] > booked + 1e-8 or status in TERMINAL:
                if key not in attempted:
                    result["refresh"] = True
                    result["refresh_keys"].append(key)
            else:
                lifecycle.incident(pos, "tracked liquidation is awaiting broker fill; residual has no protective stop. "
                                   "New entries remain blocked; do not submit a duplicate exit.", awaiting_fill=True)
        except Exception as exc:
            error = {"order_id": row["order_id"], "error_type": type(exc).__name__}
            result["errors"].append(error)
            lifecycle.incident(pos, "pending-exit read could not be verified; no follow-up submission authorized",
                               unknown=True)
    return result


def follow_pending_exits(settings, *, clock=time.monotonic, sleep=time.sleep, orch_factory=None) -> dict:
    """Called after run_role releases ownership. No sleep holds that lock."""
    deadline = clock() + ADMISSION_SECONDS
    result: dict = {"status": "not_needed", "polls": [], "monitor_results": []}
    attempted: set[tuple] = set()
    orch = None
    try:
        for _ in range(MAX_POLLS):
            if clock() >= deadline:
                result["status"] = "pending"
                break
            with monitor_ownership(SimpleNamespace(db_path=settings.db_path)) as acquired:
                if not acquired:
                    result.update(status="pending", reason="monitor_owner_busy")
                    break
                if orch is None:
                    # Do not construct clients or migrate on a no-work tick.
                    journal = JournalStore(settings.db_path, read_only=True)
                    try:
                        rows = pending_exits(journal)
                    finally:
                        journal.close()
                    if not rows:
                        return result
                    if clock() >= deadline:
                        result.update(status="pending", reason="admission_deadline")
                        break
                    if orch_factory is None:
                        from alphaos.orchestrator import Orchestrator
                        orch = Orchestrator(settings=settings)
                    else:
                        orch = orch_factory()
                if not orch.orders.real_paper:
                    result.update(status="blocked", reason="not_paper_execution")
                    break
                fused, _, _ = cadence.is_fused("monitor", settings.scheduler_max_consecutive_failures, orch.journal)
                last = orch.journal.one("SELECT status FROM job_runs WHERE job_type='monitor' ORDER BY id DESC LIMIT 1")
                inflight = orch.journal.one("SELECT 1 FROM job_runs WHERE job_type='monitor' AND status='started'")
                inflight = inflight or orch.journal.one(
                    "SELECT 1 FROM scheduler_runs WHERE run_type='monitor' AND status='started'"
                )
                if fused or inflight or (last and last["status"] == "failed"):
                    reason = "monitor_fused" if fused else ("monitor_inflight_requires_review" if inflight else "monitor_failed")
                    result.update(status="blocked", reason=reason)
                    break
                rows = pending_exits(orch.journal)
                if not rows:
                    result["status"] = "completed"
                    result["monitor_health"] = monitor_health(orch.journal, settings)
                    result["remaining_order_ids"] = []
                    break
                probe = _probe(orch, rows, deadline, clock, attempted)
                result["polls"].append(probe)
                if probe["refresh"] and clock() < deadline:
                    # A real normal job provides durable accounting + watchdog
                    # + health evidence. Never manually clear an entry gate.
                    refreshed = JobRunner(orch, role="monitor").run_job(
                        "monitor", "monitor:exit-followup:" + new_id("poll"), allow_monitor_recovery=False,
                    )
                    result["monitor_results"].append(refreshed)
                    attempted.update(probe["refresh_keys"])
                    if refreshed.get("status") != "completed":
                        result.update(status="blocked", reason="monitor_refresh_incomplete")
                        break
                remaining_rows = pending_exits(orch.journal)
                for row in remaining_rows:
                    pos = orch.journal.position_by_id(ledger_ops.metadata(row).get("position_id"))
                    if pos is None:
                        raise ValueError("pending close origin disappeared during owned follow-up")
                    if pos["status"] == "open" and not orch.journal.one(
                        "SELECT 1 FROM protection_checks WHERE position_id=? AND resolved_at_utc IS NULL "
                        "AND protection_status IN ('unprotected','unverifiable','closed_mismatch') LIMIT 1",
                        (pos["position_id"],),
                    ):
                        # Covers a crash before the original incident and a
                        # GET that used the entire admission budget. Pending
                        # state never silently releases entries between polls.
                        TimeExitLifecycle(orch.orders).incident(
                            pos, "durable pending close requires reconciliation; protective stop is not confirmed", unknown=True,
                        )
                result["monitor_health"] = monitor_health(orch.journal, settings)
                result["remaining_order_ids"] = [r["order_id"] for r in remaining_rows]
                if not result["remaining_order_ids"]:
                    result["status"] = "completed"
                    break
                result["status"] = "pending"
            remaining = deadline - clock()
            if remaining > 0:
                sleep(min(POLL_SECONDS, remaining))
        if orch is not None:
            # A durable, sanitized observation record, not an invented job
            # success. The ordinary monitor alone supplies supervision proof.
            with monitor_ownership(orch.journal) as acquired:
                if acquired:
                    result["monitor_health"] = monitor_health(orch.journal, settings)
                    result["summary_recorded"] = True
                    orch.journal.log_system_event(Severity.INFO, "pending_exit_followup",
                                                  "Bounded pending-exit follow-up ended", result)
                else:
                    result["summary_recorded"] = False
        return result
    finally:
        if orch is not None:
            orch.close()
