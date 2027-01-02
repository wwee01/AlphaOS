# Claude audit — campaign loss brake `8800d3f` and EXPLORE-1 evaluator `9744c85`, 2 January 2027

**Brief:** `docs/roadmap/codex-brief-loss-brake-and-explore1-evaluator-2026-12-30.md` at `58acc6a`.
**Base of both:** `62596cd`, one commit each. **Data:** constructed fixtures only. No production ledger, broker
or campaign result was read. Nothing here is a merge or deployment instruction.

| Item | Exact SHA | Verdict |
|---|---|---|
| Campaign loss brake | `8800d3f9076cef25beb91293656d8b3c580a1ef0` | **ACCEPTED** |
| EXPLORE-1 evaluator | `9744c85317786bd76eb1b8ad52e1b2a551bd62c9` | **NOT ACCEPTED** — E1 to E4 |

Common to both: `orchestrator.py` is unchanged (`0ad26c4d…`), as are `docs/`, the registrations and the legacy
guard. The two commits merge without conflict, and their own tests plus the mapping, tracker and refusal tests
pass on the combined tree.

## 1. Loss brake `8800d3f` — ACCEPTED

Checked by reading, by eight probes through the **real** `Orchestrator.run_monitor_once`, and by 19 mutations.

- 85,679.01 passes. 85,679.00 refuses the entry without latching, through the real exposure read, and the refusal
  is terminal rather than deferred.
- Two low passes in separate processes latch the existing switch and page once. An unverifiable pass breaks the
  run. A pass skipped because the monitor was busy is not counted as a pass.
- After a command release, two new low passes are needed. An existing manual reason is kept.
- A broken brake or a broker timeout leaves the monitor result unchanged, with no added errors.
- Broker reads happen outside the database transaction and use the existing 5 s / 20 s HTTP limits.
- Mutations: 16 of 19 caught. Of the three survivors, two do not change the outcome, and one
  (`"x"` to `"w"` in `engage_if_clear`) matters only in a race with a manual engage.

**Scope note.** `KillSwitch.release` changed, and a one-byte-per-release file `data/KILL_SWITCH.releases` was
added. That is how a release between two passes is detected. It is not a second latch. Justified.

**Not verified by me:** the 13 November broker equity. The code comment says Codex confirmed $95,198.89 on
30 December. CK should have that in the handoff before merging.

**Notes, none blocking**
- B-N1: deleting `data/KILL_SWITCH` by hand is not a recorded release, so **one** further low pass re-latches.
  Use the release command.
- B-N2: if the switch file cannot be written, nothing latches and CK is **not** paged; only the process log shows
  it. Each entry is still refused by the entry check. Paging on that failure would be a worthwhile follow-up.

## 2. Evaluator `9744c85` — NOT ACCEPTED

### What is right

- **Statistics.** A separate implementation, written from addendum section 2, agrees on all three fixture vectors,
  9 random bootstraps, about 3,000 rank correlations, 1,800 daily sums and 6,000 correction verdicts.
- **Blindness.** `evaluate` refuses before the first date without opening the database. `status` returns counts
  only. A failed commit prints no estimate.
- **One look.** One transaction, one result set, append-only; simultaneous runs write once. Registrations are
  unchanged and `compute_verdicts` is unaffected.
- **CK ruling.** Only usable arm-A decisions drive the trigger and floor: 40 matured with 39 usable does not trigger.
- **Maturity.** `r_5d` with SPY pending, and prices fetched after `T`, are excluded.
- **Lock time.** On 2,687 constructed outcomes and 8,064 history rows the write lock was held for 0.7 s.

### Expanded scope: the append-only history

The idea is sound and needed: the outcome table cannot say **when** a row became complete or was demoted. The
triggers record this at the point of change, the history cannot be edited in place, and a damaged history refuses
the look without stopping the monitor from opening the ledger. **The problem is what it does with uncertainty.**

### Required repairs

**E1 (HIGH) — a harmless event can make EXPLORE-1 permanently unreadable.** Three cases, each with a complete
40-on-20 cohort, refuse at **all seven** Saturdays from 16 January to 27 February:

| Probe | Event | Result |
|---|---|---|
| P1 | One unrelated **shadow** row committed 1 s before the cutoff, its "visible" record 1 s after | `cutoff visibility unproven`, for good |
| P4 | Writer dies between the two commits at 00:30 UTC; the next hourly pass recovers at 01:30 | the same |
| P2 | The Mac's clock steps back 5 ms between two writes, at any time before the look | `discontinuous cutoff history`, for good |

Each is unlikely. But the history cannot be edited, so none can be repaired afterwards, and the whole experiment is
lost. Codex's `test_straddled_commit_refuses_without_moving_look` asserts this as intended.

*Repair.* (a) At each Saturday, use the history up to the **last "visible" record strictly before the cutoff**. A
later, unproven change counts as not yet available. Report how many changes were set aside. (b) Row order is commit
order, so treat an event's time as the later of its own stamp and the previous one; a backward clock step can then
delay a change but never advance it. (c) Keep refusing when there is **no** earlier visible record, when row ids
have gaps, or when the history disagrees with the table. I prototyped (a) and (b): P1, P2 and P4 then give one look
at 16 January and refuse afterwards, and 43 of Codex's 44 tests pass. The exception is the test named above, whose
expectation must change. **(a) interprets "available at `T`", so it needs CK's ruling.**

**E2 (must resolve before merge) — one pinned hash disagrees with my November record.** The code pins the
`H-EXP1-IC-EVAL` row hash ending `…73c1338ce`. My 18 November audit recorded `85ea8965…4c1338ce`. The other two pins
match. Either my note has a typing error or the pin is wrong; a wrong pin refuses for ever. Codex: recompute it from
the original registration receipt or the three registry rows (no campaign data) and quote the full value.

**E3 (LOW) — five new type errors** in `explore1_math.py` lines 96–101. CI lint runs mypy. `main` already fails it
with one older error, so this does not turn a green check red, but it should not add to it.

**E4 (LOW) — tests that would not notice a broken rule.** 28 of 37 mutations were caught. These survived, and each
changes a frozen rule: floors of 39 / 299; 19 sessions; significance at 0.10 instead of 0.05; counting a decision
that was demoted **before** the cutoff. The code is right on all of them: I checked the floors and demotion directly,
and the 0.05 boundary in the statistics comparison. Add the tests. Also cover a history that disagrees with the table.

### Recommended, not required

- E-N1: one mismatched row refuses the whole family, even if it is pending and would not be used (Q3). Failing
  closed is right, but the output is only `ValueError`. Print a fixed reason code and the outcome ID, never a value,
  so that it can be diagnosed on the day.

### Deployment conditions, once a repaired SHA is accepted

1. **It must be deployed before Saturday 16 January 2027, 09:00 SGT (01:00 UTC).** The history starts when it is
   installed. Installed later, the first cutoff can never be proven and the look refuses for good (P3). E1's repair
   does not change this.
2. After deployment run `status` on production. It shows counts only, and it exercises the row hashes and source
   checks. Repeat it weekly until the look, so that a refusal is found early.
3. Run `evaluate` from a clean checkout; it refuses if `alphaos/` has uncommitted changes.

## 3. Full suite

Run on Linux, Python 3.12, locked packages, in two halves per commit. **Neither commit adds a failure.** Every
failure also occurs on unchanged `62596cd`:

- the eight S1b tests Codex reported. They pass with the clock moved back five days, so the cause is the date;
- `test_daily_brief…oldest_eligible_boundary_day` and `test_last30days_supervision…detached_descendants…`;
- in this container only as far as I know: `test_backup_ledger.py` and one `test_hold2_10day_window.py` cold-import
  test. The backup script targets macOS, so **backup with the new tables is not verified here**. Codex should quote
  the backup tests from the Mac in the next handoff.

GitHub CI has not run on either commit.

## 4. Reproduction

- `claude-audit-8800d3f-loss-brake-probes-2027-01-02.py`
- `claude-audit-9744c85-evaluator-probes-2027-01-02.py`
- `claude-audit-9744c85-independent-statistics-2027-01-02.py`
