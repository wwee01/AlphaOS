"""Central runtime safety guards.

All of v1's hard "no" lives here so it is auditable in one file:

* ``assert_no_real_trading`` — orders are impossible unless REAL_TRADING_ENABLED
  is exactly 'false'. There is no v1 path that flips this on.
* ``KillSwitch`` — a file-backed, restart-surviving emergency stop. When engaged
  new or increased exposure is blocked. Execution may still protect or reduce
  an existing position after fresh broker quantity, side, and order-lineage
  verification; uncertain or competing order state blocks those actions.

These guards are intentionally independent of the order manager so that no
single bug can quietly bypass them.
"""

from __future__ import annotations

import os
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Optional

from alphaos.config.settings import Settings
from alphaos.constants import REAL_TRADING_REQUIRED_VALUE, RuntimeMode


class RealTradingBlocked(Exception):
    """Raised if anything attempts to place a real-money order. Should be
    unreachable in v1, but we fail loudly rather than silently."""


class KillSwitchEngaged(Exception):
    """Raised when a new-exposure action is attempted while halted."""


@dataclass(frozen=True)
class SafetyVerdict:
    allowed: bool
    reason: str


def real_trading_guard(settings: Settings) -> SafetyVerdict:
    """Return whether real trading would be permitted. Always denies in v1."""
    if settings.real_trading_enabled_raw != REAL_TRADING_REQUIRED_VALUE:
        return SafetyVerdict(
            False,
            f"REAL_TRADING_ENABLED={settings.real_trading_enabled_raw!r} is not 'false'.",
        )
    # Even when the value is correct, v1 has no live broker path at all.
    return SafetyVerdict(True, "real trading disabled (paper/mock only in v1)")


def assert_paper_or_mock(settings: Settings) -> None:
    """Hard assertion that we are in a non-real mode. Live is unreachable."""
    if settings.mode not in (RuntimeMode.MOCK, RuntimeMode.PAPER):
        raise RealTradingBlocked(
            f"mode {settings.mode!r} is not an executable v1 mode (mock|paper only)."
        )


class KillSwitch:
    """File-backed emergency stop.

    The switch is a marker file. Its presence means 'engaged': block new or
    increased exposure, while allowing the execution layer's verified existing-
    position protection and reduction paths. Using a file makes the state
    survive restarts and lets the dashboard, CLI, and watchdog agree without a
    shared process. This marker alone does not verify a reducing order's safety.
    """

    def __init__(self, path: str = "data/KILL_SWITCH"):
        self.path = path

    def is_engaged(self) -> bool:
        return os.path.exists(self.path)

    def engage(self, reason: str = "manual") -> None:
        os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as fh:
            fh.write(reason)

    @contextmanager
    def release_record(self):
        """One byte per release, never a stop marker. Serialize release with auto-engage."""
        import fcntl
        os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
        with open(f"{self.path}.releases", "ab") as record:
            fcntl.flock(record, fcntl.LOCK_EX)
            yield record

    def engage_if_clear(self, reason: str) -> bool:
        try:
            with open(self.path, "x", encoding="utf-8") as fh:
                fh.write(reason)
            return True
        except FileExistsError:
            return False

    def release(self) -> None:
        # Before the first active campaign pass there is no streak to invalidate.
        if not os.path.exists(f"{self.path}.releases"):
            try:
                os.remove(self.path)
            except FileNotFoundError:
                pass
            return
        with self.release_record() as record:
            if self.is_engaged():
                record.write(b".")
                record.flush()
                os.fsync(record.fileno())
                os.remove(self.path)

    def reason(self) -> Optional[str]:
        if not self.is_engaged():
            return None
        try:
            with open(self.path, "r", encoding="utf-8") as fh:
                return fh.read().strip() or "engaged"
        except OSError:  # pragma: no cover
            return "engaged"


class ShadowLabelSuspendSwitch:
    """EXP-1 mechanism 13: file-backed, restart-surviving auto-suspend for
    shadow-tier AI labelling ONLY -- deliberately a SEPARATE switch from
    ``KillSwitch`` (engaging this must never touch core-book trading, and
    engaging the real kill switch already covers shadow calls too via its
    own, independent check). Same design as ``KillSwitch`` for the same
    reason: presence of the marker file means "engaged", survives restarts,
    and any process (scheduler/dashboard/CLI) agrees without shared state.

    Auto-suspend triggers on either of two arms (SUSP-1, docs/roadmap/
    alphaos-susp1-canary-aware-suspend-spec.md, audit-fixup round 2):
    trailing feed_coverage below the arming floor for 3 consecutive trading
    days; OR a recent CANARY trigger row (within
    ``SHADOW_SUSPEND_CANARY_WINDOW_DAYS``) whose confirmation status is not
    an explicit system-proven-transient all-clear -- a TIER_1 trigger
    latches on identity/confirmed/unconfirmed_page/legacy/unrecognized
    (only ``not_confirmed`` releases it), and a TIER_2 trigger latches ONLY
    when cross-class-confirmed by a TIER_1-severity same-day re-run. Engaged
    programmatically -- see ``alphaos.scheduler.shadow_label.
    check_auto_suspend`` and its own ``_canary_confirmation_latch`` for the
    exact, current per-tier semantics (this docstring intentionally does not
    re-derive them -- it went stale once already after SUSP-1's own
    confirmation filtering, before the cross-class arm even existed).
    Clearing it requires the audited shadow_recovery CLI; raw release is
    refused. A pending recovery sidecar also keeps it engaged. Release is
    never automatic: an auto-suspend is "force off + page, don't wait to
    finish the week," not a condition that should
    silently self-heal the moment the metric recovers for one good tick.
    """

    def __init__(self, path: str = "data/SHADOW_LABEL_SUSPENDED"):
        self.path = path

    def is_engaged(self) -> bool:
        from alphaos import shadow_marker
        return shadow_marker.is_engaged(self.path)

    def engage(self, reason: str = "auto-suspended") -> None:
        from alphaos import shadow_marker
        shadow_marker.engage(self.path, reason)

    def release(self) -> None:
        raise RuntimeError("shadow release requires preview-first audited shadow_recovery")

    def reason(self) -> Optional[str]:
        from alphaos import shadow_marker
        return shadow_marker.reason(self.path)
