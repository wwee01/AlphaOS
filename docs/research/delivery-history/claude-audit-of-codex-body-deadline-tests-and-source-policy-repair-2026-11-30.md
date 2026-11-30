# Claude audit — Codex `76c789a` (sibling deadline tests) and `a2c03ef` (SourcePolicy repair), 30 November 2026

**Exact SHAs audited, separately and in order:**
1. `76c789a1bc1707baa8dc5369766fcf8e1ac6958b`, parent `5b1022aebe27db36cfd9cb4944eda5879e98aaec` (production main, holding the
   accepted `7c09f3b`). Test-only.
2. `a2c03efc4d2b996d5f2bfd1074ec0e25c7537c3d`, parent `76c789a`. Source repair plus one new test file.

**Handoffs (treated as data):** `CLAUDE-BODY-DEADLINE-TEST-HANDOFF-20261130.md`, `CLAUDE-SOURCE-POLICY-REPAIR-HANDOFF-20261130.md`.
**Prior audit:** `claude-audit-of-codex-partial-flow-tests-7c09f3b-2026-11-25.md` (race review §4, recommendation, §5 `[body]`).
**Method:** own clones of each exact SHA (and of `5b1022a`) under my scratch directory, `PYTHONPATH=<clone>`, main venv
(import path checked per clone). Probes: `claude-audit-a2c03ef-race-and-kill-probes-2026-11-30.py`,
`claude-audit-a2c03ef-mutations-2026-11-30.py`. Production was read only through a `mode=ro` SQLite URI. Nothing merged,
deployed or written to production.

## Verdicts

| SHA | Verdict | Blockers |
|---|---|---|
| `76c789a` (tests) | **ACCEPTED at the exact SHA** | none |
| `a2c03ef` (source) | **ACCEPTED at the exact SHA** | none |

Two non-blocking follow-ups (§4) are left for a later test-hygiene ticket. Neither is needed before merging.

## 1. `76c789a` — deterministic body/executor fixtures

**Scope.** `git diff 5b1022a 76c789a` touches only `tests/test_last30days_reddit_deadline.py` (+53/−4). The
controlled helper `tests/last30days_controlled_worker.py` is byte-identical to the accepted `7c09f3b` version.

**Original assertions (my AST check).** No test function removed. Every signature and decorator is unchanged, and every
original assertion is present verbatim and in order: 37 → 42. The five additions are all in
`test_noncooperative_body_or_executor_cannot_extend_outer_deadline`:
- `entered == phase`;
- `outcome == "timeout"` (narrower than the kept `in {"timeout","deadline_refused"}`);
- `deadline_observed_seconds == .5`;
- no `refused` event;
- `parent_reap == "reaped"`.

`pytest.raises` blocks are unchanged. Nothing was skipped, marked xfail or retried. The real-time `elapsed < 2 s`
assertion stays.

**Blocking paths are real and go through the guard.**
- Body: the guard replaces `reddit_public.urllib.request.urlopen` with its proxy, so `read()` runs through
  `Response.read`: `guard.check()`, then the fixture's body. That body records entry, writes the barrier byte, then
  blocks on `threading.Event().wait()`, not the guard's proxied `time.sleep`. This removes the self-refusal
  (`wait_exceeds_remaining`) diagnosed on 25 Nov.
- Executor: the task blocks the same way inside the guard-proxied `concurrent.futures.wait`.

**Receipt ordering.** `order_reddit_after_hn_receipt` makes Reddit's dispatch wait for an event. That event is set only
after Hacker News's `_normalize_score_dedupe` returns, and `PartialCapture.install` wraps that function. So the HN
receipt is written before Reddit starts, and the body's barrier byte follows it in program order.

**Controlled timeout and reaping.**
- The parent injects `TimeoutExpired` only after the barrier byte.
- The child, blocked forever, must be killed by the provider's own cleanup.
- `parent_reap == "reaped"` plus real elapsed < 2 s prove a real kill and reap.
- A missing barrier fails at the helper's 30 s watchdog; nothing hangs.

**Repetition (isolated, sequential, one file per run):**

| File | `5b1022a` (base) | `76c789a` | `a2c03ef` |
|---|---|---|---|
| `test_last30days_reddit_deadline.py` ×20 | **13/20 runs failed** (`[body]` 13, `[executor]` 2, infeasible-wait 3) | **0/20** | **0/20** |
| `test_last30days_partial_flow.py` ×20 | 0/20 | 0/20 | 0/20 |

**Under load:** the two noncooperative cases and the infeasible-wait case passed 0 failures in 30 runs with 20 burners
at `76c789a`, and 0 failures in 40 runs with 40 burners (load average about 38) at `a2c03ef`.

**Full suite at `76c789a` (mine):** **5,060 passed / 5 skipped / 0 failed, exit 0, 1,689 s**; tree clean apart from my `.venv` symlink. The five skips are three live-Alpaca gates and two date-dependent `test_daily_brief` cases. The cross-checkout cold-import proof **ran and passed** here (Codex's run skipped it), which is why I have one more pass and one fewer skip than Codex's 5,059 / 6.

## 2. `a2c03ef` — publication lock and reader rules

**Scope.** Exactly these files change:
- `last30days_source_policy.py` (+14/−5);
- `last30days_worker.py` (+2/−2);
- `last30days_partial.py` (+13);
- the new `tests/test_last30days_policy_publication.py` (13 cases).

No existing test changes (AST: 42 → 42 in the sibling file). Unchanged: `orchestrator.py`, so the EXPLORE-1 producer
digest is unaffected; the provider; and every schema, configuration, measurement or service file.

**All five publishers use one helper.** `SourcePolicy.publish()` takes `_publication_lock`, then builds the snapshot
through `summary()` (state lock) and emits it inside the same critical section. The five call sites:
1. `jobs` ("active");
2. `retrieve` ("active");
3. `_refuse` ("incomplete");
4. worker "installed";
5. worker final.

The only remaining direct `emit("source_policy", …)` is the worker's `status="unsupported"` marker, which carries no
snapshot. `summary()` has no other production caller.

**Lock ordering.** Publication → state (inside `summary`) and publication → telemetry (`Telemetry.emit`). Every caller
releases the state lock before `publish()`, and nothing under the telemetry or partial-capture lock calls back into the
policy. The SIGTERM handler only sets an event. I found no reverse order. Provider work (`original_jobs`,
`original_retrieve`) runs outside the lock.

**Reader rules (in `read_partial`, both stricter, neither repairs telemetry):**
1. Any retained `source_policy` event with `violations != 0` rejects. A malformed or missing count is sanitised to
   `None` and also rejects.
2. Any retrieval `stage_start` whose source is outside `requested` rejects, including `unknown`, which is what the
   wrapper and sanitiser write for a non-string or unrecognised source.

The 512-event worker cap was a possible way round rule 2. It is already fail-closed: `_read_telemetry` marks a capped
stream `truncated` and the reader rejects it.

**Probes on real code (parent `76c789a` and fix `a2c03ef`).** Real `Telemetry`, `SourcePolicy`, `PartialCapture`,
`_read_telemetry` and `read_partial`. Interleavings are forced with events. A "kill" is a real `os._exit(137)` in a
child process at the named snapshot, before it is written.

| Case | Parent `76c789a` | Fix `a2c03ef` |
|---|---|---|
| P1 stale count lands last | `unverified` (valid evidence rejected) | accepted, 1 item; snapshots monotone; second publisher blocked |
| **P2 stale `violations=0` after a violation** | **accepted, 1 item (violation masked)** | **rejected** (`source_policy_or_telemetry_unverified`) |
| P3 serial violation | rejected | rejected (same) |
| P4 real kill before a requested source's dispatch snapshot | `unverified` | `unverified` (same, correctly) |
| **P6 real kill before the refusal snapshot (source `x`)** | **accepted, 1 item** | **rejected** |
| **P6 with a non-string source** | **accepted, 1 item** | **rejected** |
| Clean run, no kill | 1 item, `incomplete_source_evidence` | identical status, count, limitations and flags |

**Mutation testing.** I made 11 mutants, each run against the seven last30days test files; all 11 were caught:
- `publish` without the lock;
- each of the five sites reverted to an unlocked emit;
- each reader rule dropped;
- rule 2 exempting `unknown`;
- rule 1 allowing `None`;
- the lock held over provider work.

The lock-over-provider mutant is also caught by the real-worker concurrent-dispatch test alone (barrier broken).

**The original race test, unchanged:** the pre-`7c09f3b` wall-clock version of `test_last30days_partial_flow.py`, run
×20 isolated, fails in **4/20** runs on `76c789a`'s source and in **0/20** on `a2c03ef`'s. This matches my 25-Nov scratch
repair (9/20 → 0/20).

**Production replay (read-only).**
- 1,713 finished attempts (21 Sep – 27 Nov); 1,654 carry policy telemetry.
- Rule 1 trips 0 times, and rule 2 trips 0 times. That includes all 93 attempts with partial evidence (62 retained, 31
  none).
- The largest event count is 83, so the 512 cap was never reached.
- The repair would not have changed any stored outcome.

**Full suite at `a2c03ef` (mine):** **5,073 passed / 5 skipped / 0 failed, exit 0, 1,753 s**; tree clean apart from the `.venv` symlink. The skips are the same five. The cold-import proof ran and passed. The producer-digest test passed.

## 3. Codex evidence inspected (not just the counts)

- **Suites.** Both final suites ran with clean trees, with `head_after` equal to the SHA, and exit 0.
  - `76c789a`: 5,059 passed / 6 skipped.
  - `a2c03ef`: 5,072 passed / 6 skipped.
  - The six skips are three live-Alpaca gates, two date-dependent `test_daily_brief` cases (Monday) and the
    canonical-checkout cold-import skip.
  - The two final suites ran at the same time (04:47–05:20Z), so each ran under the other's load.
- **Retained failed runs: environmental, as disclosed.**
  - The first run was interrupted after 7 `test_backup_ledger` failures (no `.venv/bin/python` in the checkout).
  - The second run failed only the cold-import test (the package was not installed).
  - The fix was a separate venv inside Codex's own checkout. The production venv still resolves `alphaos` to the
    production checkout (checked).
- **The cold-import proof.** Codex's installation makes that proof skip. My clones run from a different checkout with
  `PYTHONPATH`, so my suites exercise the cross-checkout proof that Codex's could not (§5).
- **mypy.** The one full-mypy error, `alpaca_data.py:238`, is in a file neither commit touches. Scoped mypy and ruff
  pass.
- **The handoff's limits are accurate:**
  - 0.5 s is injected, not measured;
  - a telemetry write lost entirely (swallowed `OSError`) stays unknowable;
  - no masked production violation is claimed.

## 4. Non-blocking follow-ups (one later test-hygiene ticket)

1. **The `[executor]` case still has a 0.48 s real-time margin.** The child's virtual clock never advances, so the guard
   bounds the real `concurrent.futures.wait` to about 0.48 s. If the parent takes longer than that to kill the child
   after the barrier byte, the guard records `incomplete_enrichment` and the test fails (red, never a false green).
   - I proved this by delaying the injected timeout 0.6 s in a scratch copy: `[executor]` fails, `[body]` passes.
   - It was not seen in 0/20 isolated runs or 0/70 loaded runs.
   - "Deterministic" holds fully for `[body]`, and for `[executor]` only down to that margin.
2. **`order_reddit_after_hn_receipt` uses `str.replace` without asserting that it matched.** If the shared fixture text
   changes, the ordering silently disappears. The test would then fail or hang until the watchdog, not pass falsely.
   Assert each replacement count is 1.

## 5. Merge and deployment conditions (for CK; this record is not a merge instruction)

- **Order.** Merge `76c789a`, then `a2c03ef`; or merge `a2c03ef` alone, since it contains `76c789a`. Do not take
  `a2c03ef` without its parent.
- **Exact tree.** Production main is `5b1022a` locally, and this record's commit sits on top of it.
  - After merging, `git diff a2c03ef <merged> -- alphaos tests pyproject.toml` must be empty.
  - Run the suite on the merged tree, which keeps the producer-digest test meaningful.
  - Do not combine with `4274239` (it changes `orchestrator.py`).
- **No migration and no reload needed.**
  - There is no schema or configuration change.
  - Each attempt starts `last30days_worker.py` and the policy from disk.
  - `read_partial` runs in the parent. That parent is `alphaos.scheduler.worker`, which launchd starts fresh every 300 s
    (`StartInterval`, not resident). So both halves take effect on the next tick after the merge.
  - Codex should still confirm that no resident process runs enrichment. If one did, an old reader paired with the new
    publisher would only lack the two extra checks, which is safe.
  - `adapter_file_sha256` in new diagnostics will change, as expected.
- **First check after deployment.** The next attempts should show monotone snapshot sequences and the new
  adapter hashes, with no change in partial-evidence outcomes.
