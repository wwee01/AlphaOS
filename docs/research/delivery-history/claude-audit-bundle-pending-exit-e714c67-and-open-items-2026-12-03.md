# Claude audit bundle — 3 December 2026

**Handoff (treated as data):** `CLAUDE-PENDING-EXIT-AND-OPEN-AUDITS-20261203.md`.
**Method:** I used my own clones of each exact SHA in my scratch directory, with `PYTHONPATH=<clone>` and the main venv.
- Production was read only through a `mode=ro` SQLite URI, or a backup-API copy taken from it.
- Nothing was merged, deployed, reloaded, submitted or written to production.
- The 10 EXPLORE-1 registered-window trades were seen only as rows; their results were not examined.

| # | Item | Exact SHA | Verdict |
|---|---|---|---|
| 1 | Pending-exit follow-up | `e714c671dd7bd8ae70650276cc7218553d7a8635` | **ACCEPTED at exact SHA**; no blockers; one recommended follow-up ticket (§1.6) |
| 2 | SourcePolicy post-deployment | `9ee351f85e17b693301332d60f98f2ad156eb83b` | **VERIFIED** for the scheduled path; the repaired partial-evidence branch has still **not been exercised** in production |
| 3 | Evaluator failure status | `4274239c4b9f429746349695b47c7124e13f3002` | **NOT ACCEPTED for merge; hold retained**; three reproducible blockers and a successor specification (§3) |
| 4 | H1 exit-only calibration | `fbc204277a0e12847907fe88df8d7dc3ad639153` | **ACCEPTED as a correctly computed failed gate: STOP stands** (§4) |

There is no earlier final audit of items 3 or 4. The source audit behind item 2 is
`claude-audit-of-codex-body-deadline-tests-and-source-policy-repair-2026-11-30.md` (commit `7f0dcbb`), and it is not
repeated here.

## 1. `e714c67` — bounded pending-exit follow-up

**Scope:** `git diff 9ee351f e714c67` touches exactly five paths:
- `exit_followup.py` (new);
- `worker.py` (+16/−3);
- `time_exit_lifecycle.py` (+9/−3);
- the roadmap note;
- `tests/test_pending_exit_followup.py` (39 tests).

The base is current production main. There is no change to `orchestrator.py` (the producer digest is unaffected),
schema, configuration, strategy or risk.

### 1.1 Mechanics verified by reading the code
- **Discovery is GET-only.** `_probe` calls only `TimeExitLifecycle._lookup` (`get_order` or the client-id lookup) and
  the existing `_validate_close`. Every write in the follow-up goes through one of three paths:
  - the existing `incident()` path;
  - one ordinary `JobRunner(...).run_job("monitor")` per round;
  - one INFO system event at the end.
- **Progress test against committed fills.** A refresh is admitted when the broker's cumulative `filled_qty` exceeds
  `sum(paper_fills.qty)`, or the status is terminal. A saved broker response alone never counts as booked.
- **Rejected reads.** Cumulative regression, invalid identity, non-finite quantity and unrecognised or suspended status
  each raise. The result is a sanitised error and an `unknown` incident, never a refresh.
- **Per-invocation deduplication** uses the key `(order, status, cumulative, booked)`.
- **Ownership** is `monitor_ownership`, the same lock file as `worker_ownership(role="monitor")`, ordinary monitors and
  entry submission. It is held per round, and the sleep runs outside it and outside any SQLite transaction.
- **Admission checks** run before the first read, before constructing the orchestrator, before each GET and before
  each monitor dispatch: 240 s, at most 49 rounds, 5 s apart.
- **Blocking states.** The follow-up refuses to run (`blocked`) when the monitor is fused, has an in-flight `started`
  job or scheduler row, or its last run failed. It is skipped entirely after an initial job fault or when the worker
  owner is busy.

### 1.2 Required behaviours: probes and tests

| Area | Evidence |
|---|---|
| Delayed fills (56 s, 95 s, 178 s) | Codex's parametrised test, and my probe: a fill at 56 s leads to 13 rounds, **one** normal monitor pass, `completed` at 60 s, and 14 order GETs plus 2 position lists |
| Partial fills | Partial then full gives two fill deltas and one exit. A terminal partial recovers only the verified residual protection |
| Restart, and a response saved before accounting | The intent survives a restart with no new submission. A crash after saving the response but before booking still refreshes (mutant F1 is caught) |
| Duplicate accounting | `assert_single_close`: one close call, one exit, one outcome, fills summing to qty. A competing worker cannot run a duplicate pass (F4 is caught) |
| Ownership released between polls | Sleep outside the lock is tested. The lock is shared with entry submission |
| Fresh readiness through ordinary monitoring | Readiness comes from `monitor_health` after a real monitor job. The worker cannot leave a stale `entry_ready` (F15 is caught). Nothing clears incidents by hand |
| Unknown or regressing identities | Never admit a monitor or a submission (F3, F6 and F7 are caught) |
| Bounded admissions | The deadline seams are tested (F5 and F14 are caught) |
| Notice severity and deduplication | A working liquidation is titled "exit awaiting broker fill"; an unknown read keeps "execution needs review" (F12 is caught). In my probe, **48 polls of a never-filling order sent 0 further alerts**. An `unknown` read after a known `unprotected` incident stays `unprotected`, so it does not re-page |

**Mutation testing:** I made 15 mutants and ran each against the new tests and both time-exit lifecycle files;
**13 were caught**. The two survivors are test gaps, not safety holes:
- **F9: the worker exits 0 instead of 1 while follow-up is pending.** Readiness is unaffected because health still
  reports not ready. Only the process exit code changes, and nothing consumes it.
- **F13: the fallback incident is removed for a pending close that has none.** My probe reached that branch, with the
  admission budget spent before the order's GET.
  - With the fallback, an incident opens and the incident gate blocks entries.
  - Without it, there is no incident, but `entry_ready` is still `False`. The second entry gate (the monitor-health
    readiness check in `orchestrator.py`, run just before each paper submission) still blocks.
  - It is defence in depth, untested. A test should cover it.

### 1.3 Production state today (copy of the production ledger)
- `pending_exits()` returns **0** rows.
- There are 12 time-exit intents, all `complete`; 10 open positions; and 0 unresolved protection incidents.
- On deployment, therefore, the follow-up finds nothing to do, and there is no leftover closed-position sweep loop.

### 1.4 Polling load (the explicit limitation)
- **Measured:** each pending order costs **48 discovery GETs and 48 `protection_checks` audit rows per invocation**
  (240 s). There are no extra alerts.
- **Configured headroom:** `MAX_OPEN_POSITIONS=20` and `MAX_PAPER_TRADES_PER_DAY=20`, so 20 time exits due in the same
  session is reachable. At that size, discovery alone is **960 GETs per 240 s (about 240 per minute)**. That is before:
  - normal monitor reads;
  - SDK retries: alpaca-py 0.43.4 retries HTTP 429 and 504 three times, 3 s apart.
- Alpaca's commonly published trading-API limit is about 200 requests per minute. I did not verify the current figure.
- **Failure mode (probed):** I made the triggered monitor's broker reads fail with 429-shaped errors.
  - The monitor job still **completes**, so the fuse does not grow.
  - The follow-up stays `pending`, entries stay blocked, and the next launch retries.
  - So throttling **fails closed**: accounting is delayed and other positions' protection reads may degrade. It does
    not unsafely release entries.
- On 1 December three exits were pending for 1–3 minutes. That is about 36 GETs per minute, well within limits.

### 1.5 Restart gap and deadman
- The monitor launch agent is `StartInterval` 300 (not resident). A worker running past 300 s makes launchd skip that
  interval. It never overlaps.
- Between invocations there can be a gap of up to about 60 s, or longer if the worker overruns. This is disclosed and
  acceptable, because pending state is durable.
- `MONITOR_DEADMAN_ENABLED` is not set in production `.env`, so the deadman is disabled and the "not refreshed after
  follow-up" limitation is moot today. If it is enabled later, only `run_role` pings, and only when the monitor is
  healthy.

### 1.6 Conditions
- **No blocker.** It merges cleanly, as a fast-forward of `9ee351f`, the current production main.
- No migration or service reload is needed; the next launchd tick picks it up.
- Do not combine it with `4274239`.
- **Recommended follow-up ticket** (CK's priority call; needed before 10 or more simultaneous due exits become routine):
  - Give discovery a request budget independent of the pending count. Either use one `list_orders` read per round, or
    stretch the round interval to `max(5 s, 1 s × pending)`.
  - Add tests for survivors F9 and F13.
  - Codex should confirm the account's current trading-API quota.
- **Note on audit rows:** each poll writes one audit row per pending order. A long broker outage with many pending
  exits adds rows to `protection_checks` at about 580 per hour per order. This is acceptable, but should be watched.

### 1.7 Full suite (mine, exact SHA)
**5,114 passed / 3 skipped / 0 failed, exit 0, 1,839 s**; the tree was clean apart from my `.venv` symlink. The three skips are the live-Alpaca gates. The cross-checkout cold-import proof ran and passed, so I have one more pass than Codex's 5,113 / 4. The producer-digest pin passed.

## 2. SourcePolicy post-deployment (production `9ee351f`)

Read-only, 3 December:
- Production `HEAD` is `9ee351f`, and `git diff a2c03ef 9ee351f -- alphaos tests pyproject.toml` is empty. There are no
  tracked changes under `alphaos/` or `tests/`.
- **68 scheduled attempts since the merge** (30 Nov 20:50Z – 2 Dec 20:50Z). Codex's 15 are the first of them.
  - All 68 have `outcome=returned`.
  - All 68 carry the six adapter hashes equal to the files on disk at `9ee351f`.
  - All 68 have only forward-moving snapshot sequences: 371 snapshots.
  - Reader rule 1 fired 0 times and rule 2 fired 0 times, and no telemetry was truncated.
- **Partial cases: 0.** The repaired timeout/partial branch has **not** been exercised in production. As Codex says, the
  unit tests and returned attempts are not a substitute.
- **Verdict: VERIFIED** for scheduled adoption. The caveat for the resident console and dashboard stands as Codex wrote
  it.

## 3. `4274239` — evaluator failure status (held)

**What it does (parent `3f1721c`):** the raw-call exception in `OpenAIClient.evaluate` now records
`validation_status="failed"`. `_reject_candidate` keeps `OPENAI_REJECT`, not `INVENTED_CATALYST`, for that combination.

**Reproducible blockers:**
- **B1 — producer digest.** I merged it onto current main (`9ee351f`) in a scratch clone.
  - `orchestrator.py` becomes `e2b8c3f491227d3e41a0287ebee0d32e990e1887a4e567d9bb1315631fe601c0`. That is not in
    `_APPROVED_PRODUCERS`, which holds `161329c3…` and `0ad26c4d…`.
  - `tests/test_close_ref_tracker.py::test_production_producer_pin_matches_candidate_ordering_bytes` **fails**.
  - Deployed as-is, every later scan's proof would be permanently `source_ordering_unreviewed`. Every genuine
    evaluator row would become `non_degraded_scan_unproven` (ranking-ineligible), even with exact routing stamps,
    because `evaluator_records` still depends on the scan proof.
- **B2 — half the scope.** The post-processing fail-safe (`_apply_atr_stop` raising after a paid call) still records
  `passed` with `OPENAI_REJECT`. My probe on the merged tree returns `passed ['OPENAI_REJECT'] 120 tokens`. Two
  fail-safe paths would then disagree.
- **B3 — stale base.** It was built on `3f1721c`, and main has since moved. Any merge is a new tree that needs a fresh
  suite and audit.

**Reconciling `failed` with my earlier `live_exception` suggestion** (a641b3c audit §4):
- The value matters less than the scope. `failed` is CK's approved value. It is in the evaluator's own vocabulary, and
  every consumer treats any non-`passed` value the same way. **I withdraw the `live_exception` preference.**
- The scope must still cover **both** paths with one value, as I wrote then.
- Consumer impact, which CK should know: future fail-safe rows leave the populations that require `passed`. Those are
  `hold10_enrollment` / `hold10_policy_binding`, `tqs`, `watch_advisory`, `origin_provenance`, the canary recovery
  evidence and the digest mix. EXPLORE-1 is unaffected, because `_ranking_reason` checks `OPENAI_REJECT` first.

**Recommendation: keep the hold.**
- The fix is not needed for any registered measurement.
- Credits are healthy: 286 evaluations since 21 Nov, with 0 `OPENAI_REJECT`.
- The fail-safe rows are already identified by their flag.

**If CK wants it, the audited successor must:**
1. Rebase on current main.
2. Set `failed` on both evaluator fail-safe paths.
3. Keep the `_reject_candidate` reason fix.
4. In the same commit, add the new orchestrator digest to `_APPROVED_PRODUCERS`, with a written chronology statement.
   An AST comparison must show that `run_scan_once` and `_route_campaign` are byte-identical, and only
   `_reject_candidate` changes.
5. Pass the producer-pin test.
6. Get CK's acknowledgement of the hold10 population effect.
7. Leave historical rows untouched.

## 4. `fbc2042` — H1 exit-only calibration (failed gate)

**Scope:** 54 files: scripts, tests, docs and evidence. **No `alphaos/` path changes.** Section 5 of addendum 1 is
identical at `9c7f0af` (on main) and at CK's contract `f7452f6`.

**Independent recomputation.**
- I wrote my own P0 exit replay from the registered §5 text alone, without reading Codex's engine, and ran it over
  Codex's retained raw IEX minute pages. The rules it applies:
  - stop/target fill at the level or the bar open;
  - an entry-minute touch or a double touch is ambiguous;
  - expiry at the open of the first bar at or after 09:35 ET on the due session;
  - regular session in America/New_York.
- **Result: 14/22 matched, and all 22 rows agree with Codex's CSV** on reason, exit price and match flag.
- The handoff's hashes reproduce: `result.json` `7aa5ab41…`, CSV `1fa6d580…`.
- **Recorded side, checked against production (read-only):** all 22 outcome IDs exist, and realized R, exit price and
  `exits.exit_reason` match exactly.
- The roster is every trade closed before the 16 Nov snapshot. The 10 later trades belong to the EXPLORE-1 registered
  window and are correctly excluded.

**The gate failed (14 < 18), and STOP stands.** What the 8 misses are (observed, not a cause claim beyond the record):

| Miss type | Trades | What the record shows |
|---|---|---|
| Mandatory manual exits | META 1 Jul, AMD 4 Aug, AAPL 28 Aug | By rule these cannot match |
| Live record did not follow the rule being modelled | AVGO 4 Aug | Due 7 Aug (P0); the live position was held until a stop on **18 Aug**, 11 days late |
| Timing of the 09:35 convention vs live | META 3 Sep (target at 09:39 on the due day, model expires at 09:35); AMD 21 Sep #1 (live exit 09:40, R off by 0.116) | Live time exits fired between 09:33 and 09:41 ET across the roster |
| Opening-gap price | AAPL 30 Jul (−2.046 vs −1.831), MSFT 4 Nov (−0.969 vs −1.249) | The model fills at IEX's first-minute open; the live fills differ |

So the gate measures how far the frozen convention is from how these 22 live trades actually exited, including one
live enforcement lapse. It is not only a test of data quality. Either way, the replay model is **not validated**, and
the 583-candidate study and P0–P5 must not run.

**Proposal for CK (separate; nothing here rewrites the result):**
- Close H1 as "replay model not validated".
- Do not re-run calibration on these 22 trades under any changed convention or data source. Any change chosen now
  would be fitted to known misses.
- A successor H1 would need a calibration roster that has never been seen. Today the only newer trades are in the
  EXPLORE-1 registered window, which H1 must not read. So there is no clean successor yet.
- Merging `fbc2042` to main as a research record is optional and harmless (no application code). It is CK's call.

## 5. Not audited (recorded separately)

These have no patch to audit and remain open:
- the test-hygiene ticket (replacement match counts, executor 0.48 s margin);
- the control-pool exclusion;
- the missed 28 November scorecard.

## Reproduction

- Probes and mutations: `claude-audit-e714c67-mutations-2026-12-03.py` and `claude-audit-h1-independent-replay-2026-12-03.py`.
- The load, rate-limit and F13 probes were scratch-only test files using Codex's `rig` fixture, as quoted above.
