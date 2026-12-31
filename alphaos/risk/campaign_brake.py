"""EXPLORE-1 paper campaign. The kill switch alone owns the halt."""
from __future__ import annotations

import logging
import math
import os

from alphaos.constants import CAMPAIGN_TRIP as TRIP, Severity
from alphaos.execution.ledger_ops import atomic
from alphaos.util import alerts, timeutils

log = logging.getLogger(__name__)


def _equity(manager):
    try:
        raw = manager.alpaca.get_account()["equity"]
        value = float(raw)
        if not isinstance(raw, bool) and math.isfinite(value) and value > 0:
            return value
    except Exception as exc:
        log.warning("Campaign equity unavailable (%s)", type(exc).__name__)
    return None


def observe(manager):
    """Called last under monitor ownership. No broker IO in a transaction."""
    try:
        if manager.real_paper and manager.settings.explore_1_enabled:
            _record(manager)
    except Exception:
        log.exception("Campaign brake check failed")


def _record(manager):
    journal, switch = manager.journal, manager.kill_switch
    # Use actual adjacent monitor IDs. A crashed or missing reading breaks the pair.
    passes = journal.query("""
        SELECT s.scheduler_run_id, s.status, r.verified, r.equity, r.observed_at_utc, r.release_epoch
        FROM scheduler_runs s LEFT JOIN campaign_equity_readings r USING (scheduler_run_id)
        WHERE s.run_type='monitor' ORDER BY s.id DESC LIMIT 2""")
    if not passes or passes[0]["status"] != "started" or passes[0]["verified"] is not None:
        return
    with switch.release_record() as record:
        before = os.fstat(record.fileno()).st_size
    value = _equity(manager)
    when = timeutils.stamp().utc
    with switch.release_record() as record:
        epoch = os.fstat(record.fileno()).st_size
        # A release during the request makes its side of the release uncertain.
        eligible = epoch == before and not switch.is_engaged()
        with atomic(journal) as tx:
            tx.insert("campaign_equity_readings", {
                "scheduler_run_id": passes[0]["scheduler_run_id"], "observed_at_utc": when,
                "equity": value, "level": TRIP, "verified": int(value is not None),
                "release_epoch": epoch if eligible else None,
            })
        if not eligible or value is None or value > TRIP or len(passes) < 2:
            return
        prev = passes[1]
        if not prev["verified"] or prev["release_epoch"] != epoch or prev["equity"] > TRIP:
            return
        reason = (f"EXPLORE-1 campaign loss brake at ${TRIP:,.2f}: "
                  f"${prev['equity']:,.2f} at {prev['observed_at_utc']}, ${value:,.2f} at {when}. "
                  "Entries and scans halted. After manual release two more low readings will halt again.")
        if not switch.engage_if_clear(reason):
            return
    try:
        journal.log_system_event(Severity.CRITICAL, "campaign_brake", reason)
    finally:
        if not alerts.send_alert(manager.settings, "CRITICAL: AlphaOS campaign brake", reason,
                                 priority="urgent", journal=journal):
            log.error("Campaign brake engaged but alert not delivered")
