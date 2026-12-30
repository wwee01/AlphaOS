# Codex brief — campaign loss brake and EXPLORE-1 evaluator, 30 December 2026 SGT

**Status: ready for CK to send to Codex.** Drafted by Claude. CK ruled on the one open question on
30 December (section 5). Nothing here is built, merged or deployed.

**Base:** `main` = `62596cd`. Application code is unchanged since `96a0b23` (`e714c67` merged).

**Governing text.** Build to these exactly. If something cannot be built as written, stop and report.
- Brake: `docs/research/explore1-governor-and-registration-v1-2026-11-16.md`, section 5.
- Evaluator: the contract at commit `f7452f6` (v1 section 2, and section 4 as amended by
  `explore1-rule-addendum-1-2026-11-17.md`, sections 1–4), read with
  `explore1-decision-time-mapping-2026-11-18.md` section 7 and
  `explore1-measurement-rulings-2026-11-20.md`. This brief summarises them; they win any conflict.

## Why now

- **The brake is not on `main`.** CK approved it on 16 November. Nothing in the application engages
  the main kill switch automatically; only the CLI, the console API and the dashboard do. The 3 %
  daily loss limit does not stop a slow decline.
- **The evaluator is not on `main` either, and is due before 9 January 2027.** The legacy evaluator
  correctly refuses the three registrations, so today nothing can score them.

If either already exists on an unpushed branch, report its SHA and its differences from this brief
before writing more code.

## Order and delivery

| # | Item | Delivery |
|---|---|---|
| 1 | Loss brake | Own branch and SHA. Hand off first |
| 2 | Evaluator | Own branch and SHA. Hand off by **Tuesday 5 January**, so an audit and one repair fit before 9 January |

Do not combine them with each other or with anything else, including the held `4274239`. Each handoff:
one commit range, full-suite totals, one page. Then as usual: Claude audits the exact SHA, CK gives the
merge instruction, Codex merges and deploys, Claude verifies read-only.

## Hard constraint for both: do not change `alphaos/orchestrator.py`

`close_ref_lineage._APPROVED_PRODUCERS` pins the SHA-256 of that file (currently `0ad26c4d…`). Any
byte change makes later scans `source_ordering_unreviewed`. Their evaluator rows are then **permanently**
excluded from the ranking test, because an enrolled exclusion is never revived. That would damage the
experiment while it is running. Both items fit without touching the file. Do not add a new digest to
make a change pass; if you believe the file must change, stop and report.

---

## 1. Campaign loss brake

**Rule**

| Element | Required |
|---|---|
| Baseline | 95,198.89: broker equity at the 13 November 2026 close, currently marked provisional |
| Trip level | equity at or below **85,679.00** |
| Entry check | one fresh reading at or below the level refuses that entry; no latch |
| Latch | two consecutive monitor passes at or below the level engage the **existing** kill switch |
| Page | CK, critical, with both readings and their times |
| Release | CK only, with the existing kill-switch command. Never automatic |
| Unverifiable reading | not a trip; existing failure handling applies |

**Baseline first.** Read-only, confirm the 13 November closing equity against the broker and report it.
If it differs from 95,198.89, stop: CK decides the figure. Put the confirmed baseline and level in code
as constants, not in `.env`, so that no setting can loosen them.

**Suggested placement** (verify it; propose better if you find it)
- *Entry check:* `RiskEngine.assess`, beside the daily-loss check, with its own reason code. It already
  receives fresh broker equity for real paper entries. Act only when a broker reading was passed in;
  the `PAPER_EQUITY` fallback is a configured number, not a reading.
- *Monitor check:* a small module called as the last step of `OrderManager.reconcile()`, after fills,
  stale-entry cancels and time exits. That covers scheduled, manual and follow-up monitor passes, all
  under monitor ownership.
- *Scope:* active when `EXPLORE_1_ENABLED` is true and execution is real Alpaca paper. No separate
  off switch.

**Details that are easy to get wrong**
1. **The count must survive restarts.** Each monitor launch is a new process. Store each reading in the
   ledger (time, equity, level, pass identity, verified or not) in a small additive table. This is
   evidence, not a second latch.
2. **Consecutive means consecutive passes.** Every pass counts, including follow-up and out-of-hours
   passes. A verified reading above the level, or an unverifiable one, breaks the run. The same pass
   can never count twice.
3. **The brake must never harm the monitor.** Any failure in it is contained and logged. It must not
   raise, add to `errors`, open a protection incident, or delay an exit.
4. **`KillSwitch.engage` overwrites the file.** If the switch is already engaged, keep the original
   reason, and still record the reading.
5. **Latch before paging.** `send_alert` can fail; the switch must already be on. Page once per latch,
   not once per pass.
6. **After CK releases it,** require two new readings before it latches again. If equity is still at or
   below the level, it will latch again. That is intended; say so in the page text.

**Prove offline**
- 85,679.01 passes; 85,679.00 and 85,678.99 refuse the entry, without latching.
- Low, low latches. Low, high, low does not. Low, unverifiable, low does not.
- Low, process restart, low latches.
- Missing, NaN, zero and negative equity, and a broker timeout, are never trips.
- While latched: entries are refused; stops, targets, time exits and protection recovery still work.
- Nothing automatic releases it; an existing manual engagement keeps its reason; a failed page still
  leaves the switch engaged; an exception inside the brake leaves the monitor result unchanged.
- With `EXPLORE_1_ENABLED=false`, behaviour is as today.

**Size:** about 60 application lines plus the table. Report if it grows well beyond that.

---

## 2. EXPLORE-1 evaluator

A narrow, versioned evaluator for exactly three registrations. Not a framework, and not an extension of
`evaluate_hypothesis`, `compute_verdicts` or the existing bootstrap helpers: they use different
resampling, p-values and family rules.

| Test | Registration | Seed | Sides | Floor |
|---|---|---|---|---|
| `H-EXP1-A` | `prereg_c1b61ea18ba4` | 20261116 | one | 40 **usable** decisions on 20 sessions |
| `H-EXP1-POOL` | `prereg_33d3f0c7ea57` | 20261117 | two | 300 matured decisions on 20 sessions |
| `H-EXP1-IC-EVAL` | `prereg_699b00b2a9b9` | 20261118 | one | 20 valid sessions |

### Blindness — the first requirement

- **Before `T`, no real result may be computed, printed, logged or stored**: no return, mean,
  correlation, p-value or sign, on production or on any copy of it. This binds Codex and Claude too.
- Build and test on **constructed fixtures only**. Do not rehearse on a production copy.
- Provide two commands. `status` works any time and shows **counts only**: matured and usable arm-A
  decisions and sessions, pool decisions, valid ranking sessions, exclusions by reason, and whether `T` is reached.
  `evaluate` refuses before `T`, whichever database path it is given.

### When it runs

`T` is the first Saturday 01:00 UTC on or after **16 January 2027** at which arm A has at least 40
**usable** decisions on at least 20 sessions; otherwise **27 February 2027 01:00 UTC**. Decide `T` from
counts alone.

**Usable** (CK ruling, 30 December): matured, and its reference session has at least one matured pool
decision. The same count decides the trigger and the `H-EXP1-A` floor. Sessions are counted the same way:
distinct reference sessions with at least one usable arm-A decision.

If the command runs late, `T` does not move. Use only results whose candidate and SPY price legs both
have `fetched_at_utc` (inside `candidate_5d_json` and `benchmark_5d_json`) at or before `T`, for the
trigger and for the tests.

No scheduler change. `evaluate` is run by hand, once, on CK's instruction.

### Data

Read `explore_close_outcomes` rows with `method = close_ref_v1`, `enrollment_status = ready` and a
5-day endpoint closed before `T`. Matured means `status_5d = 'complete'`.

- **Do not use `r_5d IS NOT NULL` as the test for matured.** The tracker writes each leg's return as it
  arrives, so a row can hold `r_5d` while its SPY leg is still pending.
- Arm A is `population = 'arm'`, `arm = 'A'`. The mapping already splits `A+B` into both arms, so do
  not add `A+B` again.
- Stored returns are unsigned fractions. Apply direction `s` once. The outcome row does not store
  direction or the evaluator's opinion; join them from the source rows and refuse on any mismatch.
- The ranking roster also needs `ranking_eligible = true` in `decision_json`. Take the decision and
  confidence from the exact `openai_evaluations` row in `source_id`, never a later evaluation.
- Read everything in one database snapshot.

### Statistics

**Series.** Sessions `1..G` are every scheduled session from the first to the last reference session in
the cohort, from the pinned calendar. A session with nothing contributes `(0, 0)`; outage days stay in.
The three tests share the same `G`.

| Test | `S_d` | `n_d` |
|---|---|---|
| A | sum of `s(r − b) − (p − b)`, where `p` is that session's matured pool mean of `r` | count |
| POOL | sum of `r − b` | count |
| IC-EVAL | the session's Spearman correlation if valid, else 0 | 1 if valid, else 0 |

- `θ = Σ S_d / Σ n_d`. An arm-A decision with no matured pool that session is excluded and counted.
- **Ranking score, high to low:** propose by confidence descending; all watch, tied; reject by
  confidence ascending. Spearman uses average ranks.
- **A valid ranking session** has at least 10 matured roster rows, and neither the scores nor the
  returns are all equal.
- **Bootstrap:** circular blocks of 5 sessions; `K = ceil(G/5)`; one draw of
  `numpy.random.Generator(PCG64(seed)).integers(0, G, size=(10000, K))` per test; keep the first `G`
  sessions of each resample. Resamples with `Σ n = 0` are invalid; fewer than 9,500 valid makes the
  test inconclusive.
- **p-values:** one-sided `(1 + #{θ* − θ ≥ θ}) / (valid + 1)`; two-sided
  `(1 + #{|θ* − θ| ≥ |θ|}) / (valid + 1)`.
- **Family:** Benjamini–Hochberg over these three only. An inconclusive test, including any below its
  floor, enters as `p = 1`. Compare unrounded values.
- **Supported** only if the floor is met, `p ≤ 0.05` and adjusted `p ≤ 0.10`. Otherwise say **not
  supported** or **inconclusive**; never "no edge". The pool result also states its direction.

`numpy` is pinned in `requirements-lock.txt` but not declared in `pyproject.toml`, and CI installs from
the latter. Declare it so CI has it, and record the version with the result.

### Writing the result once

- Write all three results in **one transaction** to a new append-only table, with a database constraint
  that allows this family only one result set. Store estimates, p-values, adjusted p-values, counts,
  exclusions, `G`, `T`, seeds, numpy version, code SHA, contract hashes, and the ordered input rows with
  their hash.
- A run that fails before writing may be repeated. After a write, every later run refuses and shows the
  stored result.
- **Leave the three `preregistrations` rows byte-identical.** Setting `evaluated_at_utc` would pull them
  into `compute_verdicts`, which corrects over every evaluated registration and reads a one-sided
  p-value. That would create a second, wrong verdict and shift other hypotheses' q-values.
- Before evaluating, check the three rows and both embedded contract documents against their recorded
  hashes. Refuse on any difference. Implement from the embedded documents, not the `look_rule` summary.
- Leave the legacy refusal guard and the September quarantine unchanged.

### Prove on fixtures

- Fixture vectors for each test: input series, first bootstrap indices, `θ`, p-value. Claude will check
  them with a separate implementation.
- Planted positive, planted negative and null cases give the expected verdicts.
- `T`: 39 and 40 usable decisions; 40 matured but 39 usable does not trigger; 19 and 20 sessions; first reached on a later Saturday; never reached; a
  late run gives the same `T` and the same inputs.
- `r_5d` present with SPY pending is not matured; a price fetched after `T` is not used.
- Empty pool session, `A+B`, short direction, tied watches, constant scores, 9 and 10 row sessions.
- One second before `T` refuses and reveals no result; `status` never reveals one.
- Second run refuses; two simultaneous runs write one result set; a failure on the third insert leaves
  nothing.
- Registrations unchanged; `compute_verdicts` output unchanged before and after.

---

## 3. Deployment notes

Both items add a table. Follow the 15 November sequence: back up the ledger and `.env`, stop scheduler,
monitor and heartbeat, merge, open the ledger once by hand and confirm the migration, then start services
one at a time. Deploy with the US market closed. After each deployment confirm that the
`orchestrator.py` digest is still `0ad26c4d…` and that new scans enrol with `verified = true`.

## 4. Not in this brief

Arm governor, paper shorts, scorecard, control-pool exclusion, the `4274239` repair and the
request-budget ticket. All stay open. Do not start them here. No change to strategy, limits, prompts,
routing, registrations or historical rows. Paper only.

## 5. CK ruling, 30 December 2026

**Only usable arm-A decisions count toward 40 on 20 sessions** ("Count usable picks only").

The contract excludes a decision whose session has no matured pool, but did not say whether it still
counts toward the trigger and floor. It does not. This was ruled before any campaign result was read. It
interprets contract `f7452f6`; it does not change the claims, seeds, floors, dates or registrations. **Do
not edit the addendum or v1:** the registrations embed their exact bytes. `T` may come later as a result,
but never after 27 February.

**Know before approving the brake.** An engaged kill switch also **skips scans**. If the brake latches,
EXPLORE-1 stops collecting new decisions until you release it; outcomes for existing decisions keep
filling in. That is today's kill-switch behaviour, and this brief does not change it.
