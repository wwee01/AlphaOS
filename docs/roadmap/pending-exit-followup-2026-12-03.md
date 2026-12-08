# Pending paper exits: bounded follow-up

CK authorized this repair after the 1 December AVGO/QCOM/ORCL notices. Those
closing orders filled about 56/95/178 seconds after submission. The initial
confirmation loop admitted only four half-second waits/reads, and normal
supervision then waited for its routine cadence. A separate authorized normal
monitor already reconciled that incident; this patch does not replay it.

## Behavior

After the dedicated `--role monitor` CLI finishes its normal role and releases
ownership, it checks durable pending time-exit intents. If there are none it
does not construct another orchestrator or broker client. A failed/fused/blocked
initial job does not enter follow-up. A completed monitor with a domain incident
does: pending exposure is the reason to check, not a reason to disable checking.

Each polling round holds the same monitor ownership used by ordinary monitors
and entry submission. Sleeps are outside that ownership and SQLite transactions.
The discovery path only reads existing broker orders, validates exact identity
and finite quantities, and compares cumulative fill quantity to committed local
fills. Saved response quantity alone cannot prove accounting finished.

New fills or a terminal state admit one normal monitor job for the whole round.
That existing monitor performs fill accounting, incident resolution, protection
checks and durable readiness reporting. It retains all its existing authority:
stale-entry cancellation, other already-due time exits, and verified residual
protection recovery. **The discovery polls are GET-only; the triggered normal
monitor is not.** There is no second order-submission or accounting implementation.

Unknown/absent/mismatched/regressing/suspended responses never authorize a refresh
on their own. They keep blocking incidents, with sanitized diagnostics. A normal
monitor that cannot progress a particular observation is not retriggered for the
same `(order, status, cumulative quantity, booked quantity)` in that invocation;
other orders continue to be checked. A later launch can re-observe it. Fuses and
ambiguous unfinished ownership still require the existing recovery procedure.

## Bounds and limitations

- Five seconds between rounds; up to 49 rounds and 240 seconds for admitting
  new work, checked before each GET, client construction and monitor dispatch.
  Network latency and existing SDK retries are additional. An already-admitted
  call or normal monitor finishes safely; this is not a hard wall-clock timeout.
- Pending state survives restart. The existing five-minute launchd trigger
  starts another check after expiry/crash. There can be a gap between workers;
  this does not promise continuous five-second supervision or faster broker fills.
- The fast path covers submitted/ambiguous time-exit intents and complete closes
  still awaiting an incident sweep. Canceling protective legs and other order
  types retain their existing normal supervision paths.
- Legacy closed positions with unfinished intents remain explicit review cases.
  A targeted close finishing does not clear an unrelated incident or prove the
  whole account ready. Readiness comes from the normal monitor and current health.
- Applies to the dedicated monitor CLI. A direct library/manual `run_role` call
  retains its single-pass behavior. No service, schema, configuration, strategy,
  risk limit, observer or `orchestrator.py` changes are included.

## Notifications and evidence

A verified working liquidation uses **“AlphaOS: exit awaiting broker fill”**.
Priority remains high, its residual remains unprotected, and new entries remain
blocked. Unknown or failed reconciliation retains **“execution needs review”**.
The existing position-closed notice confirms the recorded exit; it does not claim
account-wide readiness. Existing per-incident deduplication is unchanged.

The worker output and `pending_exit_followup` system event retain poll observations,
triggered job results, remaining order IDs and final health. If ownership cannot
be reacquired to record the final summary, output says `summary_recorded=false`.
No synthetic scheduler success or manual incident acknowledgement is written.

## Validation and delivery

`tests/test_pending_exit_followup.py` uses injected time, SDK-shaped offline
responses, real JobRunner/monitor orchestration, real cumulative accounting and
the watchdog. It covers the observed delays, partial fills, interruption, competing
workers, deadline seams, invalid reads, residual protection and entry-blocking
conditions. Existing lifecycle/ownership tests remain unchanged.

The full-suite totals and exact source SHA belong in the accompanying Claude
handoff after the frozen-tree run completes. Claude audits that SHA; CK instructs
any merge/deployment separately. No production action is performed by this patch.
