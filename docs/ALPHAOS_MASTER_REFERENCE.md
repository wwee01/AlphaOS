# ALPHAOS MASTER REFERENCE — The Founding Team's Handoff

**Version 1.7 · 2026-07-12 · The retiring team: founder/architect (Fable 5), quant
researcher, senior software engineer, ML engineer, head quant trader, infra/DevOps,
chief risk officer.** *(v1.7, 2026-07-12 second founder pass (the team's extension
day): the 2026-07-12 PM block appended at the end of §5 — HOLD-1/B2/B3/M1/B4 struck
as merged; the ND console migration decision recorded (Streamlit feature-frozen,
PR-UI-B5 CANCELLED — `docs/roadmap/console-migration-nd.md` is authoritative); the
THROUGHPUT AGENDA added at the end of §5 (CF-1, PROMPT-AB-1, CAL-1, EXP-2,
EVENT-SCAN-1, SHORT-1, plus ops items PREFLIGHT-1, CI-1, DD-1) with floors and
sequencing; §9 gains the ND-architecture and B5-cancellation rows. Baseline at this
stamp: `main` @ `1f83faf`, 1853 tests collected, suite/ruff/mypy clean.
v1.6, 2026-07-09 overnight autonomous session continued:
EVAL-1 struck as merged in §5 (item 14); §9 gains the labeller-vs-evaluator scope
decision + the per-item-isolation-must-wrap-the-whole-chain lesson. v1.5, 2026-07-09:
TEXT-0 struck as merged in §5 (item 13c); §9 gains the TEXT_ARCHIVE_ENABLED-default
+ once-daily-lock-key decision rows. v1.4, 2026-07-09: REG-1 struck
as merged in §5 (item 13b); §9 gains the stale-regime-refusal + REGIME_ENABLED-default
decision rows. v1.3, 2026-07-09: OPS-A and EXP-0 struck as merged in §5
(items 13/13a); §9 gains the EXP-0 override-path guard decision row. v1.2, 2026-07-08
late: the operator+Fable regime/text-archive specs reconciled into Lane A — REG-1 at
13b, TEXT-0 at 13c, UNIV-1 superseded (salvage into EXP-0; UNIV-D later), EXP-1's own
classifier deleted, item-20 "Regime Engine v1" renamed REG-2; §9 decision rows added.
v1.1, the team's last night: T5 resolved; §3.5
final-review record added — learning-loop audit + partners' verdicts; §5 punch list
reordered to the two-lane ruling incl. EXP-0; §7 loop-closure law; §9 decision rows.
v1.0: 2026-07-06.)*

This is the root document of AlphaOS. If you read one file before touching anything —
human or AI, this year or in five — read this one. It consolidates what we built, what
we found when we audited ourselves on the way out, what we decided and why, and what
you must do next. Everything here was verified against the running system on
2026-07-06, not recalled from memory.

---

## 0. Document authority hierarchy

When documents disagree, the LOWER number wins. When any document disagrees with the
code and its tests, the code is the truth and the document has a bug — fix the doc.

1. **This file** — mission, law pointers, the exit review, the operating knowledge.
2. **`HANDOVER.md`** (repo root) — *current state*, refreshed every working session.
   Answers "where are we right now." Always read it second.
3. **`docs/roadmap/alphaos-master-build-plan.md`** — strategy: Prime Directives,
   autonomy ladder, six phases, Never-List, failure playbook. Answers "where are we
   going and why."
4. **`docs/roadmap/alphaos-pr-implementation-specs.md`** — machine drawings: full
   specs for the next PRs, T1–T4 process templates, the house-patterns appendix (§H —
   the tribal knowledge, paid for in bugs).
5. **`docs/roadmap/alphaos-ui-ux-design.md`** — operator-console design.
6. `docs/incidents/` — dated incident and drill records. Append-only.

**Maintenance protocol for this file:** update it at every phase gate, at every
autonomy-level change, whenever a §3 finding is resolved (mark it, don't delete it),
and at least quarterly. Changes are commits with rationale. If this file is more than
a quarter stale, treat its state claims as suspect and re-verify before relying on them.

---

## 1. The mission, and its honest physics

**North star:** beat the S&P 500 consistently; pursue ≥10% month-on-month growth. A
self-learning system that improves itself continuously — survivable and auditable
above all.

The founding team's last obligation is to hand you the arithmetic without romance:

- 10% MoM ≈ 3.14×/year. `monthly growth ≈ expectancy(R) × trades/month × risk-per-trade`.
  At 0.5–1% risk and a good swing card's 0.2–0.4R net expectancy, you need **25–100
  trades/month**.
- **The configuration we are handing you cannot produce that.** Verified 2026-07-06:
  20-symbol megacap universe × 3 scan windows × 5-position cap × ~5-day holds gives a
  hard ceiling of ~21 trades/month at *perfect* operation, realistically 4–8 once
  manual approval and 30-minute TTLs bite. That is 1–6% MoM **even if** paper
  expectancy survives cost calibration — and our trader's honest prior is that the
  current signal (no-news momentum continuation on AAPL/SPY-class names) is
  zero-to-negative after costs, because short-horizon megacap behavior is
  reversal-dominated and maximally arbitraged. At 4–8 trades/month, statistical
  significance takes ~2 years: **the current book cannot even validate its own
  hypothesis on a useful timeline.**
- Therefore: the megacap book is the **control group**, never the fund. The fund is
  what Phase 3 builds — breadth (hundreds of shadow-ranked names), the small/mid-cap
  catalyst niche institutions can't enter, more holding-period classes, machine
  cadence. The moonshot is reached through **frequency and edge-stacking**, never
  through sizing. Prime Directive #1 stands forever: *the target sizes the roadmap,
  never the trade.*
- Expectation ladder, in order, each gated on evidence: (1) survive and measure
  honestly → (2) positive net expectancy after calibrated costs → (3) beat SPX
  after costs → (4) 2–5% MoM in capacity niches → (5) 10% MoM as the stretch state
  when frequency × edge compounds. Do not let anyone — including the operator on a
  good week — skip rungs.
- **"Beat the S&P" is currently unmeasurable** — the system records no equity curve
  and no benchmark series (§3, researcher CRITICAL). Fixing that is in the punch
  list's first week, because the first months of data are irreplaceable.

---

## 2. The system as built (verified 2026-07-06)

Fifteen days old (first commit 2026-06-21). One pipeline, paper-only, on a Mac mini,
Python 3.12, stdlib-first, SQLite source of truth (`data/alphaos.db`, WAL), 100%
offline-testable. ~804 tests, CI on GitHub Actions (py3.11/3.12).

**Pipeline:** Scheduler (LaunchAgent tick 300s → `JobRunner.run_due_jobs()`) → Scanner
(`alphaos/scanner/`, 20-symbol `DEFAULT_UNIVERSE`, interest scoring) → Candidate
Packet (whitelisted evidence, `candidate_packets.packet_json`) → AI Labeller +
enrichment (catalyst / last30days / polarity / earnings-proximity — all advisory) →
decision combine + Armed Watch (`orchestrator._resolve_decision`) → deterministic
gates (see §4 table) → manual approval (`approval.py`) → sim/Alpaca-paper execution
through the single `_execute()` chokepoint → monitor/reconcile/exits
(`position_manager`, `exit_rules`) → protection watchdog (detect+block only) →
journal (append-only) → counterfactual outcomes (`alphaos/learning/`) → TQS v0 shadow
score (`alphaos/tqs/`) → Attribution v2 ΔR ledger (`alphaos/attribution/`) → daily
digest.

**PR ledger:** PR1–2.8 (skeleton, execution, watchdog + hardening, measurement
foundation, enrichment chain, armed watch, user override — GitHub PRs #13–25) · PR3
Scheduler cadence · PR4 Decision lineage · PR5 Earnings proximity · PR6 Proposal TTL
(the one hard-gate PR) · PR7 TQS v0 · PR8 Attribution v2 · PR9 Turn It On (unattended
LaunchAgents + fuse + heartbeat + alerts; **activated 2026-07-06**) · PR9.1 prompt-leak
hotfix · PR9.5 Ops & Measurement (backups, benchmark spine, cost true-up) · PR10 Setup
Cards v1 + exit-first invariant · PR11 Daily Brief + Portfolio Health · SC ScanContext
structural refactor (typed context, `_*` side-channel dead, ruff+mypy CI; 2026-07-08)
· UI-PR-A Operator Console v1 (annunciator strip, Tonight tab, position health cards,
hindsight ΔR column; 2026-07-08 — the dashboard now leads with Tonight/Positions and
the permanent annunciator; kill switch moved from sidebar to strip). Every PR since
PR3: spec → build → independent review agents → Opus audit → explicit-instruction
merge (T4). Suite ~959 collected as of 2026-07-08.

**Data assets at handoff — the number that matters:** 7 real candidates, 7 real
evaluations, **1 closed trade (−1.35R, the META incident trade)**, 1 attribution
event, 0 TQS-scored scans, 197 system events. The instrument is complete; the data is
approximately zero. PR9 turned the tap on **today**. Protect the tap (§5) before
adding intelligence.

**Live config truth** (`.env` overrides code defaults — always check it): paper mode,
`alpaca_paper` execution, manual approval, real trading unreachable, last30days +
polarity ON (each real scan costs OpenAI calls), `gpt-5.4-mini` primary+review,
NTFY_TOPIC **now set** (operator's own topic, subscribed 2026-07-06 — see §3),
MAX_PAPER_TRADES_PER_DAY **1000000, deliberate** (operator's own inline `.env`
comment: "removed per operator request" — NOT a bug; confirmed with the operator
2026-07-06 after an earlier draft of this review wrongly called it drift).

---

## 3. The exit review (2026-07-06) — what six specialists found

Full agent reports are preserved in this session's transcript; the durable findings
are here. **Every item was verified against code or the live journal unless marked
(read).** Status keys: 🔴 open · 🟡 fix-in-flight · ✅ resolved (date).

### Convergent themes — what multiple lenses found independently

**T1 · The system cannot page a human. (infra CRITICAL + CRO CRITICAL)** 🔴
`NTFY_TOPIC` is empty, so job-failure alerts, fuse alerts, and the dead-man heartbeat
all silently no-op (`alphaos/util/alerts.py` returns False without logging on unset
topic; launchd ignores `scheduler_health`'s exit 1). The expected failure mode of the
unattended system is a **silent halt**. The daily digest's delivery channel is also
ntfy. *Fix: operator sets a topic + subscribes their phone (user-only input), then
run the drill suite. One line of config activates every alert path already built.*

**T2 · The ledger dies with one disk.** ✅ **Backup automation shipped 2026-07-06**
(PR9.5): `deploy/backup_ledger.sh` + `com.ck.alphaos.backup` LaunchAgent (05:30 SGT
daily) — SQLite's own `.backup` API (WAL-safe, never `cp`) → `PRAGMA
integrity_check` gate (never rotates in a bad backup) → gzip → copy to iCloud
Drive (`~/Library/Mobile Documents/com~apple~CloudDocs/AlphaOS-backups/`) →
rotate 30 daily / 12 monthly (monthly slot self-heals if the 1st is missed) →
any failure alerts priority=high. 10 tests (integrity, restore-roundtrip,
rotation math, corrupt-DB rejection, missing-source rejection). `pmset
autorestart` ✅ already fixed (§2). **Residual, honestly stated**: this protects
against logical failure (corruption, accidental deletion, a bad migration) —
NOT physical disk failure, since the backup still lives on the same physical
Mac mini (iCloud Drive sync gives genuine off-machine redundancy IF it's
working, but that wasn't independently verified end-to-end for a real
LaunchAgent — do the quarterly restore drill, and see the Week-2 punch-list
item for a true second physical layer, e.g. Time Machine to an external
drive).

**T3 · The strategy is aimed where the signal can't win, at a frequency that can't
learn. (trader CRITICAL + researcher CRITICAL)** 🔴 See §1. Additionally the
plumbing is megacap-calibrated: `rel_volume` = today-cumulative ÷ yesterday-full-day
(no time-of-day normalization — reads 0.1–0.3 every morning, so the volume trigger is
effectively dead and proposes require ~5% moves); the 1bps slippage model and $2M
liquidity floor are fantasy in the $5–50M-ADV niche the master plan §7 names as the
winnable habitat. *Fix path (after PR10/11): 20-day time-of-day-normalized relative
volume; ATR-scaled stops (a fixed 3% stop is ~4 daily sigma on SPY, <1 on TSLA —
"1R" currently means different trades); real earnings provider as a HARD gate for
the niche book; shadow small/mid universe behind the existing gates. Keep the megacap
book running as the control it is.*

**T4 · "Beat the S&P" is unmeasurable, and the clock is running. (researcher
CRITICAL)** 🔴 No daily equity snapshot, no SPY total-return series, no relative
return / rolling beta, no per-trade benchmark-adjusted R — while 8 of 20 universe
symbols are index ETFs, so returns will be beta-dominated and benchmark adjustment
*is* the question. *Fix: the benchmark spine, week 1 (PR9.5) — contemporaneous data
cannot be reconstructed later.*

**T5 · The `cand["_*"]` side-channel seam is a defect factory. (ML CRITICAL + SWE
HIGH, found independently)** ✅ **RESOLVED in full 2026-07-08** — the hotfix (PR9.1,
prompt-strip + regression tests) closed the leak 2026-07-06; the structural fix (SC,
merged `5e39f6f`) replaced the side-channel with a typed `ScanContext` whose
`__setitem__` refuses `_`-prefixed keys — the bug class is now structurally
impossible, with the prompt-builder strip retained as defense in depth. Original
finding preserved below for lineage: 🟡 The scanner/orchestrator stash private objects
(`_snapshot`, `_interest`, `_catalyst`, `_last30`, `_polarity`, `_earnings`) on the
candidate dict; `build_no_news_user_prompt` does `json.dumps(candidate)` — **so the
"no-news" eval prompt has been leaking catalyst/narrative text into the model while
instructing it that no news exists** (reproduced by execution; founder re-verified at
all four code sites). The July-1 baseline data is contaminated and cannot be
relabeled. Mock mode never builds prompts, so no test caught it. *Fix tonight (PR9.1
hotfix, before the first unattended scan): strip `_`-prefixed keys at prompt
construction + a live-prompt-composition regression test. Fix structurally (before
PR12): replace the side-channel with a typed `ScanContext` — the SWE's #1
recommendation; every next PR presses on this exact seam.*

### Remaining findings by lens (condensed)

**Quant researcher** — measurement engines verified SOUND (decision-time anchoring,
refuse-to-guess ambiguity handling, one-replay-engine, floor/caveat discipline; no
look-ahead found; 122 core tests + own probes). Open: 🔴 HIGH floors count rows, not
independent observations — same-symbol/overlapping-window/correlated-universe rows
inflate effective N; no FDR/holdout discipline planned for future card/regime slicing
(false edges near-guaranteed at n≈30 floors). 🔴 MED attribution aggregates condition
on bracket-touch resolution (overweights high-vol paths; caveat text doesn't say so).
🔴 MED candidate-level `max_favorable_*_r` isn't 0-anchored like trade-level MFE
(probe: "max favorable" = −0.6) — silent inconsistency for future comparisons. 🔴 MED
gross (replay) vs net (realized) asymmetry across attribution types — labeled, never
mixed, but cross-type narratives will overstate rejection costs. LOW: same-evening
blind window on 15:45 decisions; TQS confidence-scaling ≡ imputing 0 for missing
components (tension with unknown≠zero; visible, not silent).

**Software engineer** — no CRITICALs; institutional memory in code verified
excellent (rationale-dense comments with incident lineage; invariants enforced
structurally: chokepoint, partial unique indexes, import-graph test, additive
migrations). Open: 🟡 HIGH **suite is date-flaky and red on today's seed** — 2
`test_decision_override.py` tests assert on the organic mock scan (third occurrence
of the banned §H.1 class; fix in PR9.1). 🔴 HIGH scan-pipeline accretion (see T5).
🔴 MED enum drift (raw status strings at ~10 sites; `"AUTO_APPROVED"` hardcoded);
`config_versions.config_hash` uses builtin `hash()` (PYTHONHASHSEED-randomized —
one-line fix to `stable_hash`); no ruff/mypy gate in CI; per-row autocommit leaves
benign partial state on crash (no janitor for stuck `scan_batches`). LOW: dead line
`orchestrator.py:158`; JSONL mirror path is CWD-relative; PR2.6 watchdog cosmetics
still open.

**ML engineer** — output-handling discipline verified better than most production
LLM systems (whitelist coercion, downgrade-only authority, deterministic arming,
named failsafe reasons with health grading). The prompt→completion→outcome triple is
joinable by design — the training-data substrate exists. Open: 🟡 CRITICAL prompt
leak (T5). 🔴 HIGH zero production lineage rows — the only real scan (07-01)
predates PR4; nothing real has ever been stamped. 🔴 HIGH failed/truncated
completions are discarded (`raw={"fail_safe": reason}`) — precisely the examples an
eval harness needs most. 🔴 MED cost cap undercounts 2–3× (counts `openai_evaluations`
only; labeller + polarity calls invisible; no token/dollar accounting). **The
self-learning verdict:** no eval harness exists — a prompt change today ships blind.
Data accumulates at ~20 label-outcome pairs/day → eval corpus in 1–3 months,
fine-tune scale 6+ months, trade-level reward signal in years. Right order: **eval
harness → prompt iteration → few-shot from own ledger → distillation (not
cost-justified for years at ~$5–15/month spend) → PR13 promotion loops.** Fine-tuning
talk before ~5k clean triples is premature; PR12–15 *is* the self-learning system.

**Quant trader** — safety plumbing rated institutional-grade; audit/lineage
discipline "you can actually do attribution on this book"; honest epistemics. Open:
🔴 CRIT/HIGH universe + rel_volume + earnings (T3). 🔴 HIGH **no portfolio-level
risk** (verified by reproduction): 1% risk ÷ 3% stop = 33% notional/position, 5
concurrent = 166% gross on $100k — "no leverage" is per-position only; daily-loss
gate counts *realized* only (five positions −1% underwater gate nothing); no
sector/correlation caps on a universe that is one beta cluster (QQQ/XLK/SMH/NVDA/AVGO
≈ one trade); **sizing uses the static `paper_equity=100k` constant — the
orchestrator never passes actual account equity.** 🔴 MED calendar-second time stops
(weekends eat horizon); time-expiry exits classified by P&L sign (muddies
attribution); sim fills at last price (no half-spread); relvol≥3 + 0% change scores
exactly the 0.40 propose bar → OPEX-day index-ETF trap. LOW: `trend_quality` is
|change|×10 relabeled; shorts margin-gated → book long-only in practice; no
breakeven-after-1R stop management.

**Infra/DevOps** — launchd architecture verified correct (dumb tick, disjoint
heartbeat failure domain, plists lint clean, deploy/ ≡ installed); git secrets
hygiene verified clean history-wide. Open: T1, T2, plus 🔴 HIGH irreproducible venv
(only pytest/tzdata pinned; openai/alpaca-py/streamlit/numpy live in the venv
unpinned — commit a `pip freeze` lockfile). 🔴 MED fragile path chain (plists
hardcode the spaced repo path + uv-symlinked python; repo move or `uv python` GC =
silent 300s exec failures); LaunchAgents need an Aqua session — safe only because
auto-login=ck + FileVault off: **enabling FileVault or logging out stops the fund**
(document, don't "fix"). 🔴 MED `.env` mode 644 with all keys (`chmod 600`). LOW:
logs in `/tmp` (purged on reboot/periodically) → move to `~/Library/Logs/alphaos/`;
installer doesn't validate the python path; `data/demo-*.db` clutter.

**Chief Risk Officer** — 243 tests across 20 safety files run green; **real money
unreachable via 4 independent locks** (settings startup check · order_manager guard ·
alpaca_client refusal · safety.assert_paper_or_mock); the full gate inventory below
verified at file:line. Open: T1/T2, 🔴 HIGH drills never run (0 kill-switch events in
the journal, ever). ~~`MAX_PAPER_TRADES_PER_DAY=1000000` config drift~~ — RETRACTED
2026-07-06: this was flagged as drift without reading the `.env` comment directly
above it ("removed per operator request") — it is a deliberate operator choice, not
a bug. Left standing as a lesson: even an empirically-minded review can miss
recorded intent it didn't think to look for; see the memory file
`feedback_check_env_comments_before_correcting.md`. MED: kill-switch engage
doesn't cancel existing broker GTC legs (flatten stays manual — acceptable,
documented here); fused monitor pauses detection (residual ≈0 today: broker-side
brackets hold). **Not built, risk-ranked for Phase 4:** drawdown governor (nothing
tracks MTD drawdown) → gap-aware sizing (5 positions gapping 10% ≈ −8% vs the 3%
realized-only check) → concentration caps → regime filter → real earnings calendar →
monthly loss accounting.

**Worst case tonight, bounded (CRO, verified):** trades without a human: **0**
(manual approval double-locked; operator absence → proposals TTL-expire benignly).
Real-money orders: **0** (4 locks). Proposal spam: ≤~60 rows/day, all self-expiring.
OpenAI: ≤~180 calls/day ≈ $1–3, hard-capped 2000/30d. **Residual worst case is
operational, not financial: a silent outage plus un-backed-up ledger loss — exactly
T1 + T2.**

### The gate inventory (CRO-verified, keep current)

| Gate | Enforced at |
|---|---|
| Freshness (session-aware age) | `data/freshness_guard.py:assess`; re-checked `orchestrator.py:616` |
| Market session (closed ⇒ no entry) | `freshness_guard.py:119`; closed-session TTL=0 `orchestrator.py:488` |
| Price drift (50bps re-check at approval) | `freshness_guard.py:155`; `orchestrator.py:626` |
| Crossed/invalid quote | `risk/risk_engine.py:165` |
| Spread ≤1% / dollar-liquidity floor | `risk_engine.py:173` / `:181` |
| Stop sanity + risk sizing + no-leverage notional cap | `risk_engine.py:102/:61/:67` |
| Target sanity (min R:R) | `ai/openai_client.py:131` |
| Max open positions / daily trade cap / daily loss | `risk_engine.py:136/:143/:152` |
| Margin/short explicit approval | `risk_engine.py:191`; `order_manager.py:97`; `orchestrator.py:600` |
| Kill switch (every job entry + execution) | `safety.py:58`; `order_manager.py:83`; `orchestrator.py:592`; `scheduler/jobs.py:34` |
| Proposal TTL | `orchestrator.py:574` (approve) + `:1256` (`_execute()` backstop) |
| Protection-incident block (watchdog detect+block only) | `protection_watchdog.py:395` → `order_manager.py:89/:105` |
| Manual approval non-bypass (auto capped 1/day) | `approval.py:52/:68` |
| AI cost cap | `scheduler/cost_guard.py:29` → `jobs.py:42` |
| Scheduler self-halt fuse + dead-man heartbeat (PR9) | `cadence.is_fused` → `job_runner.run_due_jobs`; `job_runner.heartbeat_check` |

---

## 3.5 The final review (2026-07-08) — the learning-loop audit + the partners' debate

The founding team's last working night. Two instruments ran in parallel — an
adversarial Opus audit of the self-learning loop as designed (PR12–15 skeletons + the
exit-review addendum), and a four-partner strategy debate (PM/quant/trader/CRO) on
where the alpha actually comes from. Every finding is integrated into the specs doc
(v1.1) with a paste-ready fix; the durable headlines live here. Status keys as §3.

**Audit verdict, one sentence:** *the measurement rails are trustworthy, but the loop
as previously drawn could not legally change a card's behavior from evidence, and
would have promoted on noise if it could.* Both joints are now specified closed.

**The three CRITICALs (all now specified into PORT-1/PR12/PR13/PR13.5):**
- 🔴→spec'd **A1 — floors count rows, not independent observations.** Every floor
  gates on `len(rows)` (`reports/attribution.py:212–231`) over a one-beta-cluster
  universe where 30 rows ≈ 3–5 independent bets. Fix: ONE shared `effective_n()`
  (symbol-day dedup + overlapping-window clustering) consumed identically by reports
  AND the PR13 promotion gate — the one-floor law. PORT-1, hard prereq of PR12.
- 🔴→spec'd **A2 — optional stopping.** A rolling nightly floor check crosses any
  threshold eventually. Fix: one-shot evaluation (`evaluated_at_utc` set exactly
  once, at/after `analysis_not_before`); demotion stays rolling (safe direction) but
  requires ≥2 consecutive breached windows.
- 🔴→spec'd **B1 — the loop didn't close.** PR12 proposes diffs, PR13 toggles state,
  but nothing turned a promoted diff into a new card VERSION — no spec said who
  writes `catalyst_momentum_v2.yaml`. Fix: PR13.5 — **PR12 proposes diffs; PR13
  toggles state; only an operator-committed YAML version changes card behavior; no
  job ever writes `cards/*.yaml`.**

**HIGHs, condensed (fixes in specs doc):** A3 naive paired-ΔR CIs are 2–4× too
narrow under day-clustering → day-block bootstrap / effective-N SE (BASELINE §5) ·
A4 survivorship in card retirement → required `preregistration_id` FK + full-family
denominator in any system-edge claim · A5 BH-FDR family defined as the cumulative
evaluated preregistrations, never per-render · B3 demoted card versions are terminal
(`STALE_DATA_REUSE` guard) · C1 replay_r idealizes fills, zero gap risk → COST-1 gap
haircut, "gross, gap-free upper bound" caveat until then · C2 the shadow baseline's
control arm is confounded by interest_score → three-arm design (AI / threshold /
propose-all), honest conditional claim · D1 no label ground truth → operator-
adjudicated golden labels in EVAL-1 · D2 nothing owned execution-cost calibration →
COST-1, gates expectancy-ladder rung 2. **MEDs:** regime tag v0 (EXP-1) · LLM never
authors its own test rigor (PR12) · candidate max-favorable anchoring (PORT-1
ride-along) · 🔴 **C4 — live reporting-law violation: the daily brief renders
per-event ΔR with no floor/caveat** (`daily_brief.py:121–139`) → BRIEF-FIX-1, small,
Lane B · per-card capacity fields (COST-1 ride-along) · ΔR must segment by
model/prompt hash and refuse aggregation across a canary Tier-1 boundary (CANARY §7).

**The partners' verdicts (full debate in the session record; decision rows in §9):**
- **V1 — highest-leverage 90-day change:** pull the shadow small/mid catalyst
  universe forward from Phase 3 to pre-PR12 (EXP-1), shipped only behind the
  honest-instruments stack (EVAL-1, PORT-1, INSTR-1, EARN-1, CANARY live) — because
  learnable trade flow is the binding constraint, but archiving niche data through
  megacap-calibrated, mis-ranked instruments would be irreversible contamination
  (T5's lesson at universe scale). *PM dissent: would ship behind rel_volume+PORT-1
  only.*
- **V2 — PR12 inverted to registry-first:** v1 = preregistration registry + resolver
  seeded with 8 named hypotheses (H-TQS-1 · H-CAT-1 · H-INT-1 · H-WIN-1 · H-TTL-1 ·
  H-REJ-1 · H-POL-1 · H-AI-1); the LLM generator is v1.1, gated on the registry
  resolving anything at all.
- **V3 — cards v2–v5 named:** `earnings_reaction_drift_v1` ·
  `catalyst_continuation_pullback_v1` · `no_news_gap_fade_long_v1` ·
  `polarity_divergence_reclaim_v1` — sketches in the specs doc; all Class B, born in
  shadow, exit-first, ATR stops.
- **V4 — the weakest link is the actuator:** measured facts terminate in the brief's
  prose; nothing changes any card, threshold, or prompt. Fix: the per-card
  scoreboard + auto-demotion (PR13 slice 1, demotion-first — the safe half under
  PD#3, shippable early).
- **V5 — the final two-lane order** — now the authoritative §5 punch list.

---

## 4. The law

The constitution lives in the master build plan: **§1 Prime Directives (10)**, **§5
Autonomy Ladder L0–L5 with automatic rollback triggers**, **§8 Never-List (10 hard
invariants)**, plus HANDOVER §10's per-layer invariants. Do not paraphrase them from
memory — open the file. The ones violated most often by well-meaning newcomers:

- Shadow-first, always. Nothing new influences a decision until promoted on evidence.
- Unknown ≠ zero. Missing ≠ safe. Mock ≠ real. Paper expectancy = upper bound.
- Demotion automatic, promotion never. Pre-register before testing.
- The target sizes the roadmap, never the trade.
- One replay engine, one sizing formula, one kill switch.
- Merges to `main` happen only on explicit human instruction (T4). Docs may be
  pushed directly; code may not.

**New law from this review (CRO directive, adopted):** *No autonomy-ladder promotion
and no Phase-4 planning until every alert path has fired once for real (drill) and a
backup has been restored once (drill).* You cannot supervise what cannot page you.

---

## 5. The punch list (ordered; owner in brackets; struck when done)

> **STATUS CORRECTION — founder review, 2026-07-12.** Every "committed, not
> yet merged / holding for explicit operator merge instruction" phrase below
> items 14–24 and Lane B is SUPERSEDED: on 2026-07-11 the operator ordered
> and completed the merge of all nine held branches (BASELINE, EARN-1, PR12,
> PR13 slices 1–2, PR13.5, PR14, CANARY, OPS-B, BRIEF-FIX-1), and later the
> same day the hypothesis-resolution alert, immediate proposal/fill alerts,
> unattended close-window auto-approval, NYSE trading-day calendar, HGEN-1,
> and PR-UI-B1 console theme. The per-item prose is kept as historical
> record; **main is the single source of truth for what is live.** See the
> "2026-07-11/12 session" block appended at the end of Lane B for everything
> that session added, and HANDOVER.md for the running checkpoint.

**Tonight — before the first unattended scan (Mon 09:35 ET / 21:35 SGT):**
1. ✅ **PR9.1 hotfix** — merged `b70ff2e` 2026-07-06, 810/3/0 post-merge. Done.

**Day 1 (operator-only inputs):**
2. ✅ `NTFY_TOPIC` set (operator's own topic) + subscribed on the ntfy app. Done 2026-07-06.
3. ✅ `MAX_PAPER_TRADES_PER_DAY` — kept at `1000000`, confirmed deliberate by the
   operator (see §2's live-config-truth note; this is NOT the drift it was
   first flagged as). Resolved, no code change needed.
4. ✅ `sudo pmset -a autorestart 1` (operator ran it, verified `autorestart 1`)
   · ✅ `chmod 600 .env` (done). Done.
5. ✅ All three drills PASS, operator-confirmed 2026-07-06 (`docs/incidents/2026-07-06-pr9-acceptance-drills.md`):
   kill-switch engage→verify scan skipped (zero AI cost, monitor kept running)→release;
   forced job failure → phone notification received; stale heartbeat (forced clock
   offset — literal 2h wait wasn't practical) → phone notification received. **PR9 is
   now complete except the passive 10-consecutive-trading-day streak** (started
   2026-07-06; does not block PR9.5/PR10).

**Week 1 — PR9.5 "Ops & Measurement Hardening" (small, spec in the specs doc):**
6. ✅ Backup LaunchAgent built, merged, **activated and verified 2026-07-07**
   (`.backup` → integrity_check → gzip → iCloud → 30d/12m rotation → alert on
   failure, 10 tests). Hit a real macOS Full Disk Access wall on first install
   (repo lives under `~/Documents`; see specs doc §H.13) — operator granted FDA
   to `/bin/bash`, re-verified end-to-end (real gzip files, matching
   integrity-check-passed timestamps). **Still open**: the operator's own
   quarterly restore-test drill (README has the exact 3-step command) — the
   automation writing backups isn't the same claim as a human having confirmed
   one restores.
7. ✅ **Benchmark spine** (T4): daily paper-equity snapshot + SPY total-return
   series + relative-return/rolling-beta report block. Merged `e075adb`. The
   irreplaceable dataset starts accumulating 2026-07-07.
8. ✅ Cost-cap true-up: now counts labeller + polarity calls too (was
   undercounting real spend 2-3x); captures `resp.usage` tokens on all 3 call
   sites. Merged `e075adb`.
9. ✅ Logs → `~/Library/Logs/alphaos/`; `requirements-lock.txt` committed;
   `config_versions` now `stable_hash` (SHA256, deterministic across processes
   — re-verified with real `PYTHONHASHSEED` runs). Merged `e075adb`.

PR9.5 full audit: verdict APPROVE, no HIGH findings; one MEDIUM (benchmark-bars
pagination truncation past ~200 trading days) fixed and adversarially
re-verified (315-business-day gap closes in one call); isolation, schema
additivity, config-hash determinism and cost-guard sums all independently
re-confirmed by a second audit pass. Suite 884/3/0. Full as-built deltas: specs
doc's PR9.5 SHIPPED banner.

**Then, in order:**
10. ✅ PR10 Setup Cards v1 — merged `0e5b3fa` 2026-07-07, Opus-audited APPROVE.
    The versioned join key is live: every candidate/proposal stamped with its
    setup card, exit-first invariant ("no entry without a written exit")
    enforced at `_execute()`, attribution/digest gain floor-gated by_card
    slices. v1 = one card (`catalyst_momentum_v1`), a behavior-neutral
    transcription. Suite 909/3/0.
11. ✅ **PR11 Daily Brief + Portfolio Health + Moonshot Gap** — merged `1656b3b`
    2026-07-07, Opus-audited APPROVE (two subagent passes + a direct Opus
    verification; 3 real issues found and fixed). The daily human interface is
    live: `alphaos brief` CLI, per-position health (thesis INTACT/AT_RISK/BROKEN,
    verdict HOLD/ATTENTION/EXIT_REVIEW — never auto-exits), moonshot-gap
    arithmetic vs the 10% target (now measurable thanks to #7's benchmark spine),
    a compact digest-job alert, and a digest position_health summary. **Backend
    only — UI-PR-A (dashboard annunciator/Tonight tab) deferred as the next UI
    item**, consuming the same brief dict. Suite 946/3/0.
12. ✅ **Structural PR before PR12 (SC)** — merged `5e39f6f` 2026-07-08: typed
    `ScanContext` (side-channel structurally dead, `__setitem__` refuses `_`-keys),
    `CandidateStatus` enum, ruff + loose mypy in CI.
12a. ✅ **UI-PR-A Operator Console v1** — merged `c3eeefb` 2026-07-08: annunciator
    strip, Tonight tab (brief dict), position health cards, approvals TTL-sort +
    verbatim exit plan, hindsight ΔR column (mock-tagged, never-zero). +67 tests.

**From here the authoritative order is the 2026-07-08 two-lane ruling (§3.5 V5;
item specs under their canonical names in the specs doc):**

**Lane A — critical path, one build session at a time:**
13. ✅ **OPS-A** — dashboard loopback bind + non-loopback action-disable guard,
    merged `de92be7` 2026-07-08 (+ a post-merge false-lockout fix, `b0ce043`:
    the server's own bind address is now the authoritative loopback signal,
    `st.context.ip_address` only actionable when it positively contradicts a
    safe bind, never on mere absence — see specs doc OPS-A SHIPPED banner).
13a. ✅ **EXP-0** — shadow-tier deterministic universe capture, merged `ec92c55`
    2026-07-09 (branch commits `329584b`+`d394361`). ~300+ small/mid names
    ($5–50M ADV, price $5–100), `alphaos universe_build` CLI (Alpaca assets +
    historical bars, committed/git-versioned JSON, operator reviews +
    commits — never auto-armed), batched snapshot fetch, same 3-window
    pipeline as core, **zero AI calls, structurally no proposals** (both the
    AI-evaluation and proposal-creation chokepoints refuse `shadow_tier=1`).
    `universe_days` survivorship table (append-only, one row/symbol/trading
    day regardless of candidate outcome). As amended 2026-07-08 late (UNIV-1
    salvage): floor/flags (leveraged-ETF/SPAC/recent-IPO best-effort), + the
    survivorship journaling itself. **Two independent Opus audits (APPROVE
    WITH NOTES)** converged on the same HIGH finding — the user-override path
    had no shadow_tier guard (a stale docstring wrongly claimed full
    coverage) — reproduced by both, fixed with a dedicated graceful-refusal
    guard + regression test before merge. +41 tests, suite 1009/3/0.
    `SHADOW_TIER_ENABLED=false` by default — **the dataset has not started
    accumulating yet**; an operator still needs to run `universe_build`,
    review the symbol list, commit it, and flip the setting. Spec: specs doc
    EXP-0 + reconciliation deltas.
13b. ✅ **REG-1** — regime classifier + packet stamping, merged `548f484`
    2026-07-09 (branch commits `ebdd074`+`daca21c`, overnight autonomous
    session). Frozen four-state classifier (CRISIS/CHOP/TREND_UP/TREND_DN)
    from SPY daily bars (via `benchmark_bars`, no second data vendor),
    computed once per scan and stamped onto every `candidate_packets` row;
    new append-only `regime_days` table; `backfill_regime_days` CLI (one-off,
    deep history); daily brief regime header + caveat; shadow arming-map
    scorer (pre-registered v1 map, CRISIS hard-coded never armed regardless
    of map, floor-gated on distinct regime episodes — the earn-its-existence
    instrument for REG-2). `REGIME_ENABLED` defaults true (no human-review
    gate needed, unlike EXP-0's shadow tier). **Two independent Opus audits**:
    correctness APPROVE (zero bugs after independently reimplementing the
    classifier math and diffing); scope/safety APPROVE WITH NOTES (safety-
    critical paths SHA-256-confirmed untouched, a poisoned regime label
    proven to produce zero decision impact; one MEDIUM — stale-benchmark-
    spine data could be silently stamped as fresh — found, reproduced, and
    fixed pre-merge). +40 tests, suite 1048/3/0. **Not yet done**: no
    operator has run the one-off backfill yet, so `regime_days` only has
    same-day-forward coverage until then. Spec:
    `docs/roadmap/alphaos-regime-and-text-archive-specs.md` REG-1 + the
    specs doc's reconciliation deltas.
13c. ✅ **TEXT-0** — point-in-time EDGAR text archive, merged `1b70a85`
    2026-07-09 (branch commits `3ddc70e`+`cfe3930`, overnight autonomous
    session). Collect only (no strategy, no AI, no trades); every
    `text_documents` row stamps both `published_at` (source) and `seen_at`
    (wall-clock fetch) — all future backtests may only ever condition on
    `seen_at`. Raw `urllib` REST client (no SDK), rate-limited at 4 req/s
    (below SEC's own 10/s ceiling), refuses to fetch live without an
    operator-configured contact email (SEC fair-access policy). Form catalog
    v1 (`EDGAR_FORMS_V1`, exact + prefix families). `cik_map` from EXP-0's
    universe ∪ current book ("once archived-for, always archived-for", never
    deleted). Gzip write-then-verify round-trip check before any row is
    journaled. Scheduler job (`text_archive_pull`, once-daily), backup script
    extended to mirror the archive + sha256 spot-verify, daily brief health
    line (`docs last night · total · fetch errors · oldest gap`).
    `TEXT_ARCHIVE_ENABLED` defaults **false** (unlike REG-1's true) — this
    makes real outbound requests under the operator's own identity, so it
    stays opt-in. **Two independent Opus audits**, both APPROVE WITH NOTES:
    correctness (one MEDIUM — a gzip write/read-back exception, not just a
    hash mismatch, aborted the whole run and orphaned the file; three LOW —
    non-numeric-CIK abort, an already-fully-archived day false-triggering the
    "fetcher is broken" alert, a ragged forms-array silently dropping
    entries); scope/safety (one MEDIUM, reproduced — the scheduler's
    once-daily lock key had no stable per-day branch for this job, so it
    would have re-dispatched, and re-fetched from SEC, on every tick all day
    instead of once; one LOW/MEDIUM, reproduced — an unsanitized
    `accession_no` from SEC's own response could write outside
    `storage_root`, defense-in-depth now closed with a format check).
    Byte-identical-decisions proof (enabled vs. disabled) repeated from
    REG-1's own playbook. All reproduced findings fixed pre-merge; +12 tests
    for the fixes (incl. the daily-brief health line's own coverage gap the
    audit flagged). Suite 1107/3/0, ruff + mypy clean. Spec: same archived
    file, TEXT-0 + deltas.
14. ✅ **EVAL-1** — offline eval harness, merged `28578e5` 2026-07-09
    (branch commits `a271000`+`53ac99b`+`af4ae1f`, overnight autonomous
    session continued). Replays the frozen golden corpus through the
    CURRENT `PlaybookClassifier.classify()` -- the exact production
    labeller call, never a reimplementation ("one replay engine, one
    truth"). **Scope call, made explicitly and logged for review, not
    relitigated here**: replays the LABELLER path, not the primary trade
    evaluator -- `packet_json`/`CandidatePacket` is definitionally "the
    ONLY thing sent to the AI category labeller" per its own docstring,
    and the evaluator's own `snapshot` input is never journaled anywhere,
    so it couldn't be replayed from stored data even if scope had gone the
    other way. Corpus: git-committed JSON fixtures + `MANIFEST.json`
    (sha256 per file), mirroring CANARY's own spec'd layout; additive,
    idempotent writes that never clobber an operator's hand-adjudicated
    `ground_truth_label` (which always starts `None` -- never fabricated,
    an operator fills it in by hand with hindsight). New `eval_runs`/
    `eval_results` tables; every result stored including fail-safe ones.
    Report: parse rate, label agreement vs ground truth (honest N/A until
    adjudicated), categorical stability across repeats. `cost_guard` now
    also counts real eval-replay calls (closing the same undercount bug
    class already fixed once for the labeller/polarity sites). CLI:
    `eval_corpus_build` / `eval` / `eval_report`; daily brief gains an
    "Eval harness" section. **Two independent Opus audits**, both
    **APPROVE WITH NOTES**: correctness found one MEDIUM -- a per-packet
    isolation fix I'd *just* made (self-caught, before either audit even
    started) still had a gap, wrapping packet reconstruction but not the
    `classify()` call itself, so a wrong-*type* (not missing) hand-edited
    fixture field could still escape and abort the whole run; scope/safety
    independently corroborated the same gap via a docstring-accuracy
    finding and confirmed every other standing law holds (ground truth
    never fabricated at any of 3 checkpoints, replay never touches the
    real `candidate_labels` ledger, zero decision surface proven both
    structurally and via a byte-identical mock-scan A/B, live cost cap
    refuses before spending anything). Also fixed: a reproduced (but not
    production-reachable) path-traversal write in the corpus builder,
    hardened to the same standard TEXT-0 already set for external-input-
    into-a-path; a cost-cap pre-flight magnitude check (EVAL-1's overshoot
    potential is `packets x repeats`, operator-tunable far beyond a scan's
    bounded shortlist); a latent seed-selection dedup gap; `--repeats<=0`
    validation; a weak test strengthened after mutation-testing showed it
    would pass a wrong implementation. +36 tests. Suite 1138/3/0, ruff +
    mypy clean. Spec: same archived file, EVAL-1 section.
15. ✅ **PORT-1** — merged `18b563e` 2026-07-09 (branch `685ea60`+`08cdb04`,
    overnight session continued). New `alphaos/stats/` package: `effective_n()`
    (symbol + overlapping-holding-window clustering, dedup to one obs per
    `(symbol, decision_date)`), clustered bootstrap CI + one-sided p, BH-FDR
    step-up + running-minimum q-values + Bonferroni cross-check,
    `compute_verdicts()` (the ONE always-fresh three-way verdict function --
    never cached, never recomputed over an ad-hoc slice), `preregistrations`
    table (evidence frozen exactly once via a DB-level `WHERE evaluated_at_utc
    IS NULL` guard). Ported from NightDesk's real repo (not the compressed
    spec) via `docs/roadmap/ported/nightdesk-stats-contract.md`. **Deliberate,
    documented divergence from the compressed spec's "q_value stored,
    immutable" wording**: NightDesk's own battle-tested implementation stores
    NO verdict at all, always recomputed fresh so a hypothesis can be
    correctly demoted as the family grows -- adopted as the real precedent,
    evidence immutability kept exactly as specified. Switched `attribution.py`'s
    floor from `len(rows)` to `effective_n()` (closes audit A1's false-edge
    risk). `daily_brief.py` gains the survivorship-denominator caveat. **Two
    Opus audits**: correctness found+fixed one HIGH (`r.get(...) or 1.0`
    silently corrupted a legitimate `p=0.0` -- the strongest possible
    bootstrap result -- into 1.0, since 0.0 is falsy in Python) and one
    MEDIUM (`benjamini_hochberg`/`bh_q_values` could disagree at an exact
    float64 boundary tie, verified via brute-force exact-fraction sweep);
    scope/safety confirmed zero decision surface empirically (table has zero
    production writers -- PR12 is the future writer) and one LOW doc-fix.
    +50 tests. Suite green, ruff/mypy clean. **Unblocks BASELINE and EXP-1.**
16. ✅ **INSTR-1** — merged `7219a08` 2026-07-09 (branch `a656c17`+`55a1288`,
    overnight session continued). Class A/B (real trade-decision math, not
    shadow). Part 1: `alphaos/data/intraday_volume_curve.py` -- curve-
    normalized rel_volume (cumulative-to-now ÷ previous-full-day-volume ×
    a market-typical time-of-day curve, a single versioned code constant, no
    new data pipeline) replaces the structurally-dead cumulative-vs-
    yesterday-full-day formula. Part 2: `Stop = entry ∓ k×ATR(14)`, `k=2.0`
    pre-registered, as new default card `catalyst_momentum_v2` (v1 stays
    registered, byte-identical, per PD#7). **Corrected a false premise found
    while building**: the prior mapping's "daily bars already available" was
    wrong -- built a disciplined once-daily scheduler job
    (`alphaos/reports/atr_service.py`, new `atr_history` table) reusing the
    existing `get_daily_bars()`, core-book universe only. Live-path-only
    override (mock untouched); missing ATR data fails safe to reject
    (`NO_ATR_DATA`), never a silent fallback. **Found+fixed a real
    integration gap**: REG-1's regime arming-map was keyed by literal
    card_id string and would have silently treated v2 as never-armed in any
    regime. **Two Opus audits**: correctness APPROVE (zero bugs, 112
    independent adversarial checks incl. DST correctness and hand-derived
    ATR/stop-sign math); scope/safety APPROVE WITH NOTES (one MEDIUM --
    ATR-capture failures were invisible to the operator and the rejection
    reason got flattened downstream -- fixed pre-merge; a dedicated ATR-
    coverage brief line explicitly deferred as KIV, not a safety gap).
    +42 tests. Suite green, ruff/mypy clean. **This was the last item in
    the operator's last explicit instruction — the full REG-1→TEXT-0→
    EVAL-1→PORT-1→INSTR-1 chain is now done.**
17. ✅ **BASELINE** — merged `1af4e3a` (2026-07-09, branch commits `a1fd3b0`+`bb9d934`),
    Opus-audited (two independent audits, both APPROVE WITH NOTES, zero
    BLOCKER/HIGH/MEDIUM). Deterministic shadow baseline: two frozen rules
    (`threshold_v1`, `propose_all_v1`) journaled 2:1 with every AI evaluation,
    resolved via the ONE replay engine, measured with a new day-block BCa
    bootstrap (10k resamples, normal-approx fallback). `entry_fill_status` +
    the verbatim gross/gap-free caveat added pre-merge per audit finding.
    `preregistrations` row #1 registerable via `alphaos baseline_register`
    (idempotent). **Q-value/FDR reporting explicitly deferred as KIV** — it
    requires a FROZEN evaluated-preregistration family that doesn't exist
    until an operator runs the (not-yet-built) evaluate CLI after
    `analysis_not_before` (2026-09-07); premature today, not a safety gap.
    Bundled with 4 small follow-ups from a Fable strategy review of the
    prior overnight session's reversible decisions (REG-1 floor now requires
    BOTH its own episode count AND PORT-1 `effective_n()`; attribution.py's
    `max_holding_days` join via a correlated subquery; ATR-coverage daily-
    brief line; the audit-agent tool-scope lesson codified in the specs doc
    §H.14/§T3). +68 tests. Full suite green, ruff/mypy clean. **Not yet
    done**: no operator has run `baseline_register` against the real
    production DB yet, so the pre-registration hasn't been created there;
    the shadow ledger starts accumulating forward-only from merge time.
18. 🟡 **EARN-1** — real earnings provider behind the PR5 factory (defines
    "catalyst" for the niche; hard gate for card v2). Built + audit-fixed
    2026-07-09/10 (branch `feat/earn-1-alpha-vantage-provider` @ `2d5a0a2`,
    vendor Alpha Vantage, two independent Opus audits both APPROVE/APPROVE
    WITH NOTES) — **committed, not yet merged**, holding for explicit
    operator merge instruction.
19. 🟡 **EXP-1** — shadow small/mid catalyst universe (300–500 names, $5–50M ADV),
    cost-tiered scanning (deterministic pre-rank → AI top-K), effective-N
    floors from day one. The payload. **CANARY gate update (2026-07-12
    founder review): CANARY is now ARMED** — corpus seeded (20 clean
    post-PR9.1 packets, 17 symbols, git-committed with sha256 MANIFEST),
    baseline pinned same day against the operator's new primary model
    gpt-5.6-luna (`canaryrun_de5814877cc1`, 20/20 replayed, 0 fail-safe,
    mean confidence 0.7115), `CANARY_ENABLED=true`. The gate is now purely
    a clock: 2 consecutive clean real weekly runs (≈2026-07-19 and
    ≈2026-07-26) open the EXP-1 build window ≈2026-07-27, assuming no
    drift alarm. **Full build-ready spec written 2026-07-10** (seven-lens
    Fable synthesis — see `docs/roadmap/alphaos-pr-implementation-specs.md`'s
    EXP-1 section), so the build session starts from a real spec, not a
    blank page. **Not yet built.**
20. 🟡 **PR12** (registry-first, 8 seeded hypotheses) — built + audit-fixed
    2026-07-10, branch `feat/pr12-hypothesis-engine` @ `0a96a86` (build
    `fec2945` + audit-fixup `0a96a86`). Two independent Opus audits:
    correctness **REQUEST CHANGES** → fixed (a real HIGH: `candidate_outcomes`
    fan-out via parallel `user_override` rows corrupted every reference-arm
    mean; `h_ttl_1_rows` additionally leaked the same row into both arms via
    re-propose-after-expiry — both fixed with a uniform per-candidate dedup
    + regression tests verified to fail pre-fix/pass post-fix), scope/safety
    **APPROVE WITH NOTES** (zero BLOCKER/HIGH/MEDIUM). 31 tests, full suite
    green (1392 passed), ruff/mypy clean. **COMMITTED, NOT YET MERGED**,
    holding for explicit operator merge instruction. → **PR13 slice 1** 🟡
    (scoreboard + auto-demotion) — built + audit-fixed 2026-07-10, branch
    `feat/pr13-scoreboard-demotion` @ `d809575` (build `1a6add1` +
    audit-fixup `d809575`). Two independent Opus audits, both **APPROVE
    WITH NOTES**, zero BLOCKER/HIGH from either: correctness found one LOW
    (demotion alert fired before the DB insert, a narrow CLI-vs-scheduler
    race could double-page — fixed by reordering to insert-then-alert) and
    a NIT; scope/safety found one MEDIUM (a demoted card vanished silently
    from the scoreboard report with no standing marker — fixed, now shows
    a "Demoted (terminal)" section) and confirmed all other hard invariants
    (Prime Directive 7 never touched, zero promotion scope creep, zero
    decision-surface leakage, floor reused verbatim from `attribution.py`,
    complete scheduler wiring). 22 tests, full suite green (1383 passed),
    ruff/mypy clean. **COMMITTED, NOT YET MERGED**, holding for explicit
    operator merge instruction. → **PR13 slice 2** 🟡 (card promotion/
    graduation + manual demotion) — built + audit-fixed 2026-07-10, branch
    `feat/pr13-slice2-promotion` @ `23e539e` (merge `297b71e` + build
    `f251797` + audit-fixup `23e539e`). A focused Fable5 consult (not full-
    panel) drew the "graduation vs. mutation" distinction before this was
    built: v0 ships graduation ONLY (an existing shadow card version's
    state moves to live_eligible, content untouched, no version minted) —
    mutation (a real content diff via PR13.5's own ceremony) has no
    producer today (PR12 proposes no diff content; PD#4 defers a generator
    to v1.1) and was explicitly ruled out of scope. Gates on operator-set
    `MET` (new `mark_hypothesis_status()`, the only writer of MET/FAILED/
    WITHDRAWN) via a new `check_promotion_preconditions()` (~10 named
    reason codes) + new `promotion_decisions` table, kept deliberately
    separate from slice 1's own `card_demotions`. Never touches
    `setup_cards`/card YAML (Prime Directive 7). Two independent Opus
    audits, both **APPROVE WITH NOTES**, zero BLOCKER/MEDIUM from either —
    scope/safety confirmed via whole-repo grep that a card's registered
    state/content is provably untouched and no automatic path can reach
    promotion; correctness found + fixed 2 real **HIGH**s (a
    `mark_hypothesis_status()` race: the DB-level `WHERE status='resolved'`
    guard was correct, but a losing racer's own call never checked
    `cursor.rowcount` and silently reported the WINNER's row as its own
    success — fixed to match the sibling `evaluate_hypothesis()`'s own
    correct pattern; and a `sqlite3.IntegrityError` catch in
    `promote_card()`/`demote_card()` that was dead code because the index
    it relied on was non-unique — a real concurrent double-promote would
    have silently inserted two rows — fixed by making the index UNIQUE)
    plus a LOW (`Q_VALUE_FLOOR` was a duplicated literal, now a genuine
    import from `alphaos.stats.fdr.DEFAULT_FDR_Q`); scope/safety found one
    LOW (`card_demote`'s CLI dry-run skipped precondition checks entirely,
    unlike `card_promote`'s own dry-run — fixed with a shared
    `check_demotion_preconditions()`). Every fix verified with a regression
    test confirmed to fail pre-fix/pass post-fix. 40 tests, full suite
    green (1454 passed), ruff/mypy clean. **COMMITTED, NOT YET MERGED**,
    holding for explicit operator merge instruction. → **PR13.5** ✅
    (diff-to-version materialization ceremony) — built + audit-fixed
    2026-07-10, branch `feat/pr13-5-diff-version-materialization`
    (build `389e9c5` + audit-fixup `bebe6e0`, merged `0eecd6f`).
    **Correction (this entry was stale until 2026-07-11):** an earlier
    draft of this punch list said PR13.5's ceremony was "explicitly NOT
    built (no producer of real diff content exists yet)" — that described
    a moment BEFORE this slice landed, and was never updated after it did.
    PR13.5 is a VERSIONING CEREMONY over hand-authored content, not a diff
    generator: `alphaos/cards/materialize.py`'s own module docstring is
    explicit that the original spec's `proposed_diff_json` artifact never
    existed anywhere in this codebase, and that no automated mechanism
    proposes *what* should change in a new card version — `prepare_
    materialization()` stages a scaffold (a verbatim copy of the current
    version, version field bumped) + an evidence packet to a staging dir;
    the OPERATOR authors the real content by hand; `confirm_
    materialization()` verifies that a git-tracked, content-actually-
    changed, `state: shadow` version was born before registering it. No
    structured diff schema exists, and none is planned until CDIFF-1 (see
    below) has a real MET hypothesis with a desired card-linked change to
    design against — designing one earlier would be speculative, the exact
    over-eager mistake PR12's own two-arm-hypothesis scope cut already
    taught this project once. → cards v2–v3 (blocked on real shadow
    evidence for H-CAT-1/H-POL-1 — not yet buildable) →
    **PR14** 🟡 (Red-Team Debate v0, shadow bear-only) — built out of strict
    roadmap order ahead of cards v2–v3 since it has no evidence gate (a
    registry/mechanism-only shadow feature, same "ship mechanism now,
    evidence-gated items wait for real data" precedent as EXP-1/PR13.5);
    built + audit-fixed 2026-07-10, branch `feat/pr14-red-team-debate` @
    `c7e7741` (build `8dc4087` + audit-fixup `c7e7741`). Adversarial "bear"
    LLM agent votes on trade proposals strictly after a scan batch's
    decisions are committed, mirroring TQS's own post-commit call-site
    guarantee. New `agent_votes` table (role-parameterized for a future
    triad); new `alphaos/ai/bear_debater.py` (mock-path convention modeled
    on `OpenAIClient`, not `ClaudeReviewer`'s manual-only/no-mock
    convention, since this runs automatically and every test here is
    offline); new `alphaos/debate/batch.py` scoped via `candidates.status
    ='proposed'` — NOT `trade_proposals.status`, which never actually
    persists `'proposed'` for a real propose decision (a real bug
    self-caught pre-audit, empirically proven via swap-test-restore: the
    naive filter would have voted on zero real proposals in production).
    `debate_max_calls_per_day` (default 10) nests inside the existing
    shared 30-day AI cost cap; `debate_shadow_enabled` defaults **False**
    (a genuinely paid LLM call, follows CANARY's cost posture not TQS's
    zero-cost default-True). New CLI `cmd_debate_register()` pre-registers
    the bear-debate hypothesis (`oppose_high_conviction_v1`). Two
    independent Opus audits, zero BLOCKER: scope/safety found + fixed a
    real **HIGH** (the daily sub-cap's own bound was never validated
    against the shared 30-day cap it nests inside — a legal config could
    let debate alone exhaust the entire shared budget in one day, exactly
    what the nested-cap design was supposed to prevent; fixed via a joint
    25%-of-pool bound, reusing EXP-1's own established ratio) + a MEDIUM
    (independently also flagged by correctness: `agent_votes.lineage_id`
    was always NULL, unlike every other AI-producing table — fixed to
    match `tqs/batch.py`'s own pattern); correctness found only NITs (same
    lineage gap; a concurrent-race edge case logged noisier than TQS's own
    silent-no-op convention — fixed to match). 28 PR14-specific tests
    (25 + 1 settings-validation test), every fix's regression test
    empirically verified to fail pre-fix/pass post-fix, full suite green
    both times, ruff/mypy clean. **COMMITTED, NOT YET MERGED**, holding for
    explicit operator merge instruction.
    → **REG-2** (regime as allocator — what "Regime Engine v1" was;
    renamed 2026-07-08 late since REG-1, its measurement half, now lands at
    13b; evidence-gated on REG-1's shadow arming-map scorer reaching its
    pre-registered floors) + **COST-1** (gates ladder rung 2) →
    portfolio-risk gates (Class C: gross-notional/sector caps, live-equity sizing
    — kill the static 100k) → **PR15/L3** (evidence-gated; also blocked on the
    CRO restore-drill law). **Note:** a narrower, already-shipped mechanism
    exists today — `UNATTENDED_APPROVE_WINDOWS`/`MAX_UNATTENDED_APPROVALS_PER_DAY`
    (branch `feat/unattended-close-window-auto-approval`), a second door into
    the existing `APPROVAL_MODE=auto` gate stack scoped to specific scan
    windows the operator is asleep for, paper-only. It deliberately does NOT
    claim `APPROVAL_MODE=auto_within_bounds` and is NOT PR15/L3 — if/when PR15
    ships, it should **subsume** this mechanism rather than grow a second
    parallel one (see `Settings.unattended_approve_windows`'s docstring).
20a. 🔴 **UNIV-D** (floats, non-blocking, post-TEXT-0): retroactive market-cap
    tier derivation (U1/U2/U3) by date-join once TEXT-0's SEC company-facts
    data exists. UNIV-1 as originally drafted is SUPERSEDED — see §9 and the
    specs doc reconciliation subsection. **Standing gate regardless of tiering
    scheme: nothing outside the current book becomes execution-eligible until
    COST-1 ships + calibration covers that liquidity band + per-card shadow
    evidence clears the calibrated-cost bar at effective-N floor.**

**Lane B — parallel, any session's slack:**
21. ✅ **TASK-R** retro-relabel — run 2026-07-10 against the real 7-packet
    contaminated baseline (a date-frame discrepancy between the spec's
    US-market/UTC date and the CLI's SGT filter was found and resolved via
    Fable consult; see specs doc's TASK-R erratum). Feeds CANARY's/EVAL-1's
    future corpus-building. · 🟡 **CANARY** model-drift canary — built +
    audit-fixed 2026-07-10 (branch `feat/canary-model-drift` @ `f44ac93`,
    two independent Opus audits both APPROVE WITH NOTES) — **committed, not
    yet merged**, holding for explicit operator merge instruction; **not
    yet LIVE** (needs corpus population + 2 consecutive real weekly runs
    after merge — this is what still gates EXP-1) · 🟡 **OPS-B**
    off-ecosystem backup + `env.enc` — built + audit-fixed 2026-07-10
    (branch `feat/ops-b-offsite-backup` @ `e1eb3be`, two independent Opus
    audits both APPROVE WITH NOTES; correctness audit caught + fixed a real
    HIGH — the offsite DB copy shipped as plaintext, now properly
    encrypted) — **committed, not yet merged**, holding for explicit
    operator merge instruction · 🟡 **BRIEF-FIX-1** (audit C4: floor-gate
    the brief's per-event ΔR) — built + audit-fixed 2026-07-10 (branch
    `feat/brief-fix-1-reporting-law` @ `2f057b9`, two independent Opus
    audits both APPROVE WITH NOTES) — **committed, not yet merged**,
    holding for explicit operator merge instruction · 🟡 **HGEN-1** (the
    Hypothesis Proposer, shadow + registry-first) — built 2026-07-11
    following a Fable5 strategy consult the same day; branch
    `feat/hgen-1-hypothesis-proposer`. Ruled explicitly as an EXTENSION of
    PR12's registry, never a second one: a generated (or manually
    authored) candidate lands in a NEW `hypothesis_drafts` quarantine
    table first and ONLY there — it never appears in
    `compute_verdicts()`'s family, `hypothesis_proposals`, or
    `preregistrations` until an operator explicitly runs
    `hypothesis_accept`, which calls the SAME `propose_hypothesis()` every
    one of the 8 seeded hypotheses already goes through (never a second,
    separately-tuned registration path) — this is the load-bearing safety
    property of the whole build, since PORT-1's BH-FDR family is "every
    EVALUATED preregistration" and a quarantined draft touches none of
    that. New `alphaos/hypotheses/proposer.py` (deterministic substrate:
    strict candidate schema validation, hard-block duplicate detection
    against both `hypothesis_proposals` and existing drafts, mechanical
    risk classification that always defaults UP a class on ambiguity and
    always wins over a candidate's own proposed class) built and tested
    BEFORE any LLM code; new `alphaos/hypotheses/generator.py`
    (`HypothesisGenerator`, mock-path convention modeled on
    `OpenAIClient` since it stamps `openai_primary_model`, not
    `BearDebater`'s Anthropic-keyed convention) is thin, default-off
    (`HYPOTHESIS_GEN_SHADOW_ENABLED`), and operator-triggered only — no
    scheduler job, no cron wiring. Runtime gate G1 (re-checked EVERY run,
    CANARY's "the flag alone is never enough" convention) refuses
    generation until >= 1 hypothesis has actually resolved with a verdict
    — zero have as of this build, so the feature is INERT-BY-DATA even
    with the flag on, which is correct and intended. `HYPOTHESIS_GEN_MAX_
    CALLS_PER_DAY` (default 5) nests inside the same shared 30-day AI cost
    cap via the identical 25%-of-pool joint validation PR14's
    `debate_max_calls_per_day` established (reused verbatim, not a new
    ratio); a separate unreviewed-draft ceiling (10) and concurrent-
    testing acceptance cap (4) bound operator review load and registry
    growth independently of cost. Also fixes `record_config_version()`'s
    safe snapshot (previously captured only `has_openai_key`/
    `has_anthropic_key`, not WHICH model those keys drove) to include
    `openai_primary_model`/`openai_review_model` + the new HGEN flags/caps
    — an operator-directed fixup for the exact fingerprint gap that would
    have hidden today's own `gpt-5.6-luna` model switch from
    `config_hash`. **Gate-arming dates:** G1 (arm manual `hypothesis_
    generate`, re-checked every run, not just at settings-load) = the
    first resolver-written resolution — earliest 2026-08-07 (H-WIN-1's own
    `analysis_not_before`, PR12's Class A floor). G2 (arm
    `HYPOTHESIS_GEN_RECURRING_ENABLED`'s eventual scheduler wiring, not
    built in this release) = >= 3 resolved hypotheses spanning >= 2
    distinct verdicts (met/failed/inconclusive), re-checked at run time —
    the same "a flag is never enough on its own" posture as G1. **Not yet
    audited / not yet merged.** · 🔴 **CDIFF-1** (the card-diff generator) — NOT
    built. Explicitly out of scope for HGEN-1, which generates HYPOTHESES
    ONLY (see `alphaos/cards/materialize.py`'s own module docstring, freshly
    corrected above): no diff-schema, no card-content generation, no
    automated "what should this card become" mechanism. Gated on the FIRST
    real MET hypothesis resolution with a desired card-linked change
    (earliest 2026-08-21, PR13.5's own reasoning for why designing a diff
    schema before that evidence exists would be speculative) — designing
    this earlier would repeat PR12's own "don't build the two-arm
    generalization before you have a reason to" lesson a second time. When
    eventually built, it must include a scaffold-renderer CONSUME side
    (materialize.py's own `prepare_materialization()` currently renders a
    verbatim scaffold; CDIFF-1 would need to feed it real proposed content)
    plus a round-trip test (propose → render → operator edits → confirm →
    re-parse matches). Neither HGEN-1 nor CDIFF-1 is PR15 or PR16 — PR15 is
    already claimed by the L3 autonomy promotion (see the punch-list entry
    above referencing `PR15/L3`); these names are reserved separately.
    · 🔴 the operator's
    quarterly restore drill (user-only; blocks L3).
22. 🟡 **HOLD-1** (trading-day holding-period semantics) — built 2026-07-12,
    operator-reported: `max_holding_days` was enforced in CALENDAR days
    (`PositionManager._check_exit`) while the replay engine that gives the
    number its meaning (`outcomes_engine.replay_bracket`/
    `outcomes_tracker`'s 1/3/5-day forward returns) has always indexed over
    TRADING-day bars — a live 3-day swing entered Thursday could force-expire
    Sunday against a stale weekend price (the monitor runs on weekends), and
    the same gap silently biased attribution ΔR against live holds
    (live got N calendar days of exposure, its counterfactual twin got N
    trading days). **Ruling: `max_holding_days` means TRADING days,
    matching the replay engine — live enforcement now equals replay
    horizon semantics exactly**, verified by construction: the new
    `market_calendar.trading_days_between(start, end)` counts the
    half-open interval `(start, end]` on the identical convention
    `replay_bracket`'s `bars[:max_days]` already uses (bars are pre-filtered
    to strictly after the decision day, so `bars[0]`/day-1 lines up with
    `trading_days_between()`'s first day-after-start), plus a same-calendar
    cross-check test asserting both derive the identical expiry session.
    `_check_exit` now fires `time_expiry` only when the current ET date is
    itself a trading day (never a weekend/holiday fake fill against a stale
    price) AND `trading_days_between(opened, now) >= max_days`. Additive
    `trade_outcomes.holding_trading_days` column journaled alongside the
    pre-existing `holding_days` (left calendar, unchanged, for continuity) —
    **NULL on every row journaled before HOLD-1; never backfilled**, same
    honesty convention as every other additive column in this codebase.
    `earnings_enricher.compute_proximity_flags` now derives the hold-window
    end date as the `max_holding_days`-th TRADING date after today
    (`market_calendar.nth_trading_day_after`) rather than a calendar-day
    cutoff — a Thursday entry with a 3-trading-day hold now correctly
    flags a Monday earnings date (calendar day 4, but trading day 2) as
    inside the hold window; `days_until_earnings`/the warning-window flag
    stay calendar (informational only, not an enforcement boundary).
    `position_health.assess_positions()`/the dashboard Positions card/the
    daily-brief line now show trading days held as the PRIMARY number
    (`trading_days_held`, labeled explicitly), calendar age retained as
    secondary detail (`days_held`, unchanged field). Frozen hypothesis
    definitions (H-TTL-1/H-WIN-1 etc.), proposal TTLs (seconds-based,
    intraday, untouched), and stop/target checks (a stale weekend price
    cannot newly cross a stop Friday's live price didn't) were explicitly
    NOT touched — this is a holding-period-only fix.

**2026-07-11/12 session block (founder review, appended 2026-07-12):**

*Shipped and merged to main this session:* hypothesis-resolution alert
(daily digest pings when a hypothesis first resolves, prompting the
LLM-generator go-ahead) · immediate proposal-pending + fill alerts (the
only two `send_alert` call sites were previously the daily digest and an
EDGAR check; now every new pending_approval batch and every real entry/
exit fill pushes immediately) · scan-window shift (2nd window now
11:30–12:00 ET = 23:30–00:00 SGT, operator-awake) · unattended
close-window auto-approval (**ARMED**: `UNATTENDED_APPROVE_WINDOWS=
15:45-16:00`, cap 1/day, paper-only, NOT PR15/L3 — a second door into the
existing auto gate stack; PR15 must subsume it) · NYSE trading-day
calendar (`alphaos/util/market_calendar.py`, stdlib-computed weekends +
full closures wired into `market_session()` + `_scan_due()` — no more
weekend scans; half-days deliberately not modeled, see HOL-2 below) ·
HGEN-1 hypothesis proposer (draft-quarantined, G1-gated inert-by-data
until the first real resolution ≈2026-08-07; recurring gate G2 = 3
resolutions/2 verdicts; CDIFF-1 stays build-gated on the first MET,
earliest ≈2026-08-21) · PR-UI-B1 console theme (styling-only, system
fonts, zero behavior change) · config fingerprint now captures
`OPENAI_PRIMARY_MODEL`/`OPENAI_REVIEW_MODEL` (operator switched to
**gpt-5.6-luna** 2026-07-11 — hypothesis evidence now spans two models;
August resolution analysis must slice pre/post-luna via lineage stamps) ·
CANARY **ARMED** with luna baseline (see item 19) · hermetic-test fix for
the Alpaca data path (operator-initiated background task).

*In flight at review close:* **HOLD-1** — trading-day holding-period
semantics (operator-caught: `max_holding_days` enforced in CALENDAR days
while the replay engine measures TRADING days; a Thursday 3-day swing
died Sunday at a stale weekend price with ~1.6 sessions of exposure, and
every weekend-spanning live position got less thesis time than its
replayed counterfactual twin — live-vs-replay asymmetry, instrument-
contamination class; fix also corrects the earnings hold-window flag and
journals `holding_trading_days` additively) · **PR-UI-B2** Learning tab ·
**PR-UI-B3** Autonomy & Risk tab (queued after B2) · **PR-UI-M1** mobile
responsive pass (queued; design at `alphaos-ui-ux-design.md` §16).

*New Lane-B items from the founder review (2026-07-12):*
- 🔴 **SLIP-1** — stop-overshoot / implementation-shortfall report. The
  first real closed trade (META) realized **−1.35R on a −1R plan** (gapped
  through the stop, MFE 0.0). Realized-R-vs-planned distribution is a
  first-class execution metric; the data is already journaled
  (`realized_r` vs −1.0). Floor-gated like every report; build when ~10
  closed trades exist.
- 🔴 **REJ-SEG-1** — segregate shadow-tier rejects in reporting. 430/434
  distinct LOW_LIQUIDITY reject symbols last week were shadow-tier
  small/mids (expected measurement noise); they inflate operator-facing
  funnel counts in the digest/dashboard. Tag or split them so core-funnel
  signal stays readable. Small, reporting-only.
- 🔴 **HOL-2** — early-close (half-day) awareness. `market_calendar.py`
  deliberately models full closures only; a half-day still reads as a
  full trading day (documented). Deadline: before 2026-11-27 (day after
  Thanksgiving, the next 1pm ET close), else the close-window scan and
  the unattended door would run 13:45–14:00 into a closed market.
- 🔴 the operator's quarterly restore drill — unchanged, user-only,
  still the human gate on PR15/L3, now ALSO the only non-clock blocker
  ahead of the autonomy ladder once EXP-1's data starts flowing.

**2026-07-12 PM block (second founder pass — the team's extension day; appended
same day, full team present):**

*Struck as merged since the AM block:* **HOLD-1** (trading-day holding-period
semantics — `max_holding_days` now counts NYSE trading days via
`market_calendar.py`, aligned to the replay engine's bar convention;
`holding_trading_days` journaled additively; merged before the NVDA Sunday
expiry it was racing) · **PR-UI-B2** (Learning tab) · **PR-UI-B3** (Autonomy &
Risk read-only governance console) · **PR-UI-M1** (mobile pass, §16) ·
**PR-UI-B4** (instrument-block visual overhaul — the honest ceiling of the
Streamlit substrate, ~65–70% of the Stitch reference; both audits PASS; the
one finding — a section-order change contradicting the PR's own "same order"
claim — was fixed, not waived).

*The console ruling (operator-approved, same day):* the human interface
migrates to a NightDesk-pattern console — React+Vite frontend, **FastAPI (not
Express)** API wrapping the SAME audited Python view/gate functions, read-only
first, PIN-gated writes phased least-dangerous-first, approve/reject LAST,
Streamlit kept as break-glass fallback. **`docs/roadmap/console-migration-nd.md`
is the authoritative phased plan (ND-1…ND-5) — read it before touching any UI.**
Consequences recorded here so no successor re-litigates them: **PR-UI-B5 is
CANCELLED** (its 7-view IA ships as ND-2); **the Streamlit dashboard is
feature-frozen** (bugfixes only) as of 2026-07-12; ND-1 (read-only Tonight
cockpit) was in build at this stamp.

*THE THROUGHPUT AGENDA (new Lane-B items, founder review continued).* The
team's shared diagnosis on the way out, stated bluntly: the binding constraint
on everything — expectancy honesty, hypothesis resolution, calibration, the
autonomy ladder, the moonshot arithmetic itself — is **resolved observations
per week**, and at n=1 real closed trades (META, −1.35R) every downstream
ambition is starved. The items below attack observation throughput and
learning-per-observation from six angles. All are shadow/paper, all obey
PD#2/#3/#4 (shadow-first, no auto-promotion, pre-registration), and none
touches the live path. IDs are canonical; specs get written fresh at build
time per house rule:

- 🔴 **CF-1 — counterfactual gate ledger** [quant researcher; report-only].
  Every REJECTED / BLOCKED / EXPIRED proposal gets its hypothetical outcome
  replayed (entry at proposal price, existing replay engine, existing
  instrument stack) into a `counterfactuals` table → per-gate cost/benefit:
  "the freshness gate saved/cost X R over N rejects." Extends REJ-SEG-1's
  segregation into outcome measurement. Floor: no per-gate verdict below 20
  resolved counterfactuals. **Never auto-loosens a gate** — gates tighten
  automatically, loosen only by operator decision reading this report.
- 🔴 **PROMPT-AB-1 — labeller champion/challenger in shadow** [ML engineer].
  Run a challenger labeller prompt-version against the incumbent on the same
  packets (CANARY's corpus/runner infra reused), score both against
  resolutions via EVAL-1. Pre-registered promotion criteria BEFORE the first
  A/B night. This is the system's own self-improvement loop applied to its AI
  layer — the most leveraged learning-per-dollar item on this list. Gated on:
  EXP-1 live + ≥30 resolved labels.
- 🔴 **CAL-1 — confidence calibration report** [ML engineer; report-only].
  Predicted-confidence vs realized-outcome curve per model version + per
  label class. Deliverable: the `LABELLER_DECISION_OVERRIDE` min-confidence
  (hand-set 0.55 today) gets an evidence-derived value. Floor: n≥30 resolved.
- 🔴 **EXP-2 — parallel paper sleeves** [head quant trader + CRO joint].
  2–3 concurrently-journaled paper books with distinct parameterizations
  (e.g. base momentum · wider-stop variant · earnings-drift probe), every
  row sleeve-tagged, shared kill switch, per-sleeve caps. Multiplies
  observations per market-day without touching cadence. **CRO conditions,
  non-negotiable:** gated on EXP-1 stable ≥2 weeks AND PORT-1's effective-N
  correlation handling proven on real data first (sleeves trading the same
  symbols are correlated observations — counting them as independent would
  poison every downstream floor); primary-book learning provenance stays
  uncontaminated (sleeve id in every join).
- 🔴 **EVENT-SCAN-1 — event-triggered opportunistic scan** [head quant
  trader]. A 4th scan trigger fired by deterministic events (gap ≥ threshold
  at open on universe names; earnings-day names at open), not by clock. Max 1
  extra scan/day, identical gate stack, identical caps — attacks the
  trade-count binding constraint the Moonshot Gap Report keeps naming, at
  zero new decision surface.
- 🔴 **SHORT-1 — bear book, paper** [head quant trader]. A small short-side
  card pairing PR14's bear-debate data with the existing `requires_margin`
  short flow — symmetric learning across regimes instead of long-only
  blindness. Gate: PR14 bear votes joined to ≥20 outcomes first. CRO cap:
  short-sleeve risk ≤ half the long book until n≥30 shorts resolved.
- 🔴 **PREFLIGHT-1 — pre-open self-test** [infra/DevOps; small]. One nightly
  check before the first scan window: providers reachable, data freshness,
  canary staleness, disk, backup age, LaunchAgent liveness → one digest line;
  alert on any fail. Turns silent degradation into a ping.
- 🔴 **CI-1 — GitHub Actions gate** [senior software engineer; small]. Push-
  to-main runs suite+ruff+mypy in a clean env. Direct response to the
  false-green lesson (a cadence-dependent flake shipped to main on a lucky
  local run, 2026-07-07) — a second, environment-independent set of eyes.
- 🔴 **DD-1 — monthly paper drawdown breaker** [CRO; small]. −10% month-to-
  date on the paper book pauses NEW entries until operator ack (existing
  daily-loss gate is the pattern; NightDesk's −10%/−20% discipline is the
  precedent). Paper governance should rehearse live governance.

*Founder's sequencing ruling (so nobody re-derives it):* Lane A's critical
path is UNCHANGED — CANARY's 2 real weekly runs gate EXP-1; nothing above
jumps that queue. After EXP-1: measurement first (PROMPT-AB-1, CAL-1), then
CF-1 (uses data already flowing), then throughput (EXP-2, EVENT-SCAN-1), then
SHORT-1. PREFLIGHT-1 / CI-1 / DD-1 are small and slot into any idle session.
The ND console track (ND-1…ND-5) runs in parallel throughout — it shares no
code surface with the trading path. **What we deliberately did NOT add:**
more agents (PR14's expansion rule stands — bear must earn the triad), more
models, more universes (EXP-0's tier is still accruing), or any relaxation of
approval gates — aggression here means MORE HONEST OBSERVATIONS FASTER, never
looser control.

---

## 6. Operating manual

**Daily (≤5 min):** read the 18:00 SGT digest (arrives via ntfy — live since 2026-07-06).
Check `python -m alphaos scheduler_status` if anything looks off. Approve/reject any
pending proposals *only* through CLI/dashboard — never raw SQL.

**Weekly:** `pytest` green · `git fetch && git status` clean · glance at
`~/Library/Logs/alphaos/*-error.log` · fuse check: any `scheduler_fused`
system_events? · backup verified current (`ls -la ~/Library/Mobile\ Documents/com~apple~CloudDocs/AlphaOS-backups/daily/ | tail -3`).

**Monthly:** Moonshot Gap line (after PR11): `expectancy × frequency × risk vs 10% —
binding constraint named`. Restore-test a backup quarterly. Re-read §3 of this file;
strike resolved items.

**Drills (log every one in `docs/incidents/`):** kill-switch (engage → next scan
window skips, monitor keeps running → release); failure-alert (break the venv path
in a *copy* of the plist or monkeypatch a job to raise once → page arrives → restore);
heartbeat (stop the scheduler agent for >2h in market hours → page arrives → reload).

**Recovery:**
- *Machine died/replaced:* clone repo → `uv venv && uv pip install --python
  .venv/bin/python -r requirements-lock.txt && uv pip install --python
  .venv/bin/python -e .` → restore newest backup from iCloud Drive to
  `data/alphaos.db` (README has the exact restore commands) → copy `.env`
  from your password manager (it is NOT in git) → `deploy/install_launchagent.sh` →
  verify `scheduler_status` + a heartbeat page.
- *Fused job:* root-cause via `job_runs.error` + logs, fix, then one manual
  `python -m alphaos scheduler_run_job <type>` — success clears the fuse.
- *Protection incident:* the system already blocks new entries; resolve only via
  `protection_resolve` / `protection_ack`. Never raw SQL. Never let an AI session
  "helpfully" clear one without broker-side verification.
- *Suspected data corruption:* stop agents (`deploy/uninstall_launchagent.sh`),
  `PRAGMA integrity_check`, restore from backup, replay nothing — the journal is
  append-only truth, gaps are honest.
- *Operator vacation:* do nothing. Proposals TTL-expire; monitor/outcomes/digest
  continue; worst case is missed opportunities, never unattended positions.

**Stopping the fund (always the easiest action, by design):**
`python -m alphaos kill engage` stops all new entries system-wide (monitor keeps
running; broker GTC protective legs stay live). `deploy/uninstall_launchagent.sh`
stops the unattended cadence entirely. Neither touches positions — flattening is
`python -m alphaos flatten`, deliberate and manual, paper-only.

---

## 7. The self-learning roadmap (what "continuously improves itself" actually means here)

Be precise, because vague "self-learning" talk is how systems get unsafe. AlphaOS
improves itself through **evidence-gated promotion loops**, not weight updates:

- **Loop 0 (live today):** unattended measurement. Every decision — taken or not —
  gets counterfactual outcomes, TQS quality scores, attribution ΔR. The system
  learns *facts*; nothing acts on them.
- **Loop 1 (PR12–13.5):** pre-registered hypotheses over its own ledger (registry
  first — the LLM generator is v1.1, not the point) → one-shot forward tests under
  effective-N floors and cumulative FDR (PORT-1) → automatic demotion via the
  per-card scoreboard / human-acknowledged promotion of setup cards. This is the
  first true self-improvement, governed by pre-registration (PD#4) and promotion
  asymmetry (PD#3). **The closure law (2026-07-08, audit B1): PR12 proposes diffs;
  PR13 toggles state; only an operator-committed YAML version changes card behavior;
  no job ever writes `cards/*.yaml`.** The demotion half (scoreboard +
  auto_floor_breach) is the safe half and ships first — it is the smallest mechanism
  that converts measurement into changed behavior without any promotion risk.
- **Loop 2 (PR14–15, L3):** adversarial red-team votes joined to attribution;
  bounded auto-approval earned on evidence.
- **Loop 3 (Phase 6):** champion-challenger model governance — new prompts/models/
  fine-tunes run in shadow against the champion, judged by attribution over
  pre-registered windows. **Prerequisite discovered in this review: an offline eval
  harness (punch-list #13). Today a prompt change ships blind.** Order of ML
  sophistication: eval harness → prompt iteration → few-shot from own ledger →
  distillation to a small local model (not cost-justified before ~5k clean
  prompt/completion/outcome triples and years of $5–15/month spend) → only then talk
  about fine-tuning. The ledger's joinable triple (packet_json → raw completion →
  forward outcome) is the future training set — which is why T5's contamination fix
  and #13's raw-completion retention matter more than any model choice.
- Data reality: ~20 label-outcome pairs/day at current cadence/universe; ~1
  trade-level reward/day at best. Universe breadth (Phase 3) is therefore also the
  ML-data strategy, not just the trading strategy.

---

## 8. Working with AI builders (the successors are sessions, not staff)

The working protocol that built PR1–PR9, preserved: **Spec (architect/Fable) → Build
(Sonnet) → Review (3–6 parallel independent agents) → Audit (Opus, T3 rubric, own
empirical probes, never testimony) → Merge (only on explicit human instruction) →
post-merge full suite on main.** Templates T1–T4 in the specs doc; house patterns in
§H — an AI session that hasn't read §H will re-pay for lessons already bought (mock
date-seeding, NULL-uniqueness, additive migrations, the chokepoint rule, shadow-proof
kit).

Session hygiene: read HANDOVER.md first, this file second; verify state before
trusting it (§8 of HANDOVER has the commands); `git fetch` before pushing (two
concurrent-session incidents on record); refresh HANDOVER at every checkpoint; one
lesson per memory file. The operator switches models by role deliberately — match
the role you were given. Auto-memory lives outside the repo; durable *project* truth
belongs in these documents, not in any session's memory.

---

## 9. Decision log (why it is the way it is — don't relitigate without new evidence)

| Decision | Why | Revisit when |
|---|---|---|
| **2026-11-20 SGT, CK approves EXPLORE-1 fail-safe ranking exclusion and split-only prices** | Existing OPENAI_REJECT predicate applies to historical and future evaluator originals: keep measurement/source rows, record and count evaluator_failsafe, consume no ranking key. Candidate and SPY request split-adjusted closes, cash dividends unadjusted; no raw fallback. Three production registrations and contract f7452f6 are unchanged. This records CK's direct answers before any campaign return exists; see docs/research/explore1-measurement-rulings-2026-11-20.md. | Successor must repair Claude D1/D2 and receive exact-SHA audit plus CK merge/deploy instruction. This row is not deployment approval. |
| **EXP-1 build starts 2026-07-16 without waiting for CANARY's 2 clean weekly runs** — **operator override** of the spec's own go-live order (§EXP-1 mechanism 13). CANARY's first scheduled run hadn't even fired yet (~07-19) at override time. | Operator's explicit instruction ("we don't need to wait for canary confirmation"), given full authority over sequencing risk they've been briefed on. | If CANARY's first live run (whenever it fires) shows a Tier-1 drift event — mechanism 13's own auto-suspend law still applies retroactively: force `SHADOW_LABELLING_ENABLED=false` immediately, page, don't wait to "finish the week." |
| EXP-1 build proceeds now; **`SHADOW_LABELLING_ENABLED` stays false at merge** — arming is a SEPARATE, later, explicit operator action | The spec's OWN go-live order also requires "≥2-4 weeks instr1 accumulation" before the mechanism-3 saturation audit can set real `interest_score_shadow_v1` literals — at override time only **4 distinct trading days** of shadow data existed (started 2026-07-10). The spec is explicit that these literals come from data ("this spec doesn't guess"), which the operator did NOT ask to override — only the CANARY wait was named. Building the machinery and arming it are independent per the spec's own flag design; separating them lets "proceed immediately" (build) and "don't fabricate a calibration from 4 days of data" (arm) both hold at once. | Once ~2-4 weeks of instr1 shadow data has accumulated (~end of July) and a real saturation audit can be run — operator makes the explicit flip decision then, informed by real numbers, not a deadline. |
| **2026-07-16, real saturation audit run against production `data/alphaos.db` (1273 rows, 6 distinct trading days) — operator explicitly held, did NOT apply the measured percentiles to `candidate_scanner.py`'s `SHADOW_V1_*` placeholders** (`CHANGE_SCALE`/`REL_VOL_SCALE`/`DAY_RANGE_MIN`/momentum caps) | Reaffirms the row above with real numbers now in hand: 6 trading days is still far short of the spec's own 2-4 week bar and is a small enough sample to be noisy (one earnings cluster or a volatile day could dominate it). Applying mid-accumulation would also mean the top-K + explore selection mechanism (mechanism 2) — which decides *which* shadow candidates get AI-labelled each day — runs under two different calibrations during the one window meant to produce a clean dataset, and a day's selection can't be redone retroactively once missed. The explore arm already hedges against a stale/generic placeholder in the meantime, so holding costs less than switching mid-stream. | Once the spec's 2-4 week accumulation bar is actually met — recompute the saturation audit fresh (don't reuse these 6-day numbers) and apply then, per the row above. |
| **2026-07-16, EVID-1 (first Edge Lab build slice) built on explicit operator go-ahead** — per-candidate market-adjusted returns + time-to-excursion + a generalized per-setup-version evidence report (`docs/roadmap/edge-lab-stage1-audit.md`'s own #1 recommendation) | Operator's explicit instruction ("start with EVID-1 as you recommended") following the read-only Stage-1 capability audit, which found ~70% of the proposed Edge Lab foundation already existed. T4-audited: 2 parallel Opus audits found 2 HIGH (null-metric rows inflating the evidence floor; a render crash on an unresolved point estimate) + 2 MED (benchmark bars aligned by position instead of date; the market-adjusted gate missing the candidate's own resolution check) + 1 MED scope gap (missing the house-standard decision-path isolation test) — all fixed, regression-tested, and swap-tested. | Remaining Edge Lab slices (EVID-2, SETUP-1, SECT-1, INTRA-1) each need their own explicit go-ahead — this entry does not pre-authorize them. EIG-V1 stays ruled out as specced (no fundamentals data) pending the separately-tracked rescope-vs-defer decision. |
| launchd (never cron) | macOS-native, session-aware, house pattern proven in sibling project | Platform change |
| Dumb 300s tick; brains in `run_due_jobs` | Idempotent, testable, no daemon state to corrupt | Never, ideally |
| No-news v1 baseline | Kill hallucinated catalysts; enrichment added later as *labeled advisory* layers | It worked — keep the principle |
| Manual approval default | The human is the throttle until L3 evidence exists | PR15, evidence-gated |
| One replay engine | Two implementations = two truths (PR8 fought this) | Never |
| Additive-only migrations, SCHEMA_VERSION pinned | Old DBs must always open; history is append-only | Never |
| Mock prices date-seeded + direct-construction tests | Organic-scan assertions broke merged tests 3× | Never — it's §H.1 law |
| GTC protective legs for multi-day holds | META incident 2026-07-02: day-TIF legs expired, position naked overnight | Never weaken silently |
| TTL enforced at `_execute()` chokepoint | PR6 audit caught an auto-approval bypass; the chokepoint is the only honest place | Never |
| ntfy for alerts (single channel) | Zero-dep stdlib POST; one channel until it hurts | When it hurts |
| Streamlit dashboard, read-only render | UI must never do what the CLI cannot; same orchestrator, same gates | When it demonstrably hurts |
| Console migrates to NightDesk pattern; API is **FastAPI, never Express** (2026-07-12) | Streamlit's fidelity ceiling is structural (~65–70%); operator wants glance-and-check for near-autonomous ops. Python API wraps the SAME audited gate/view functions — a Node API would fork exactly the logic that must never fork. Frontend displays; it computes nothing business-critical | Never re-litigate the language split; phasing per `console-migration-nd.md` |
| PR-UI-B5 cancelled; Streamlit feature-frozen (2026-07-12) | The 7-view IA ships once, in ND-2, not twice; the fallback stays stable by being untouched | ND-5 retirement criteria met |
| Writes migrate least-dangerous-first; approve/reject LAST; kill-switch ENGAGE early but DISENGAGE late (ND-3/ND-4 split) | False engage = system pauses = safe; false disengage or false approve = the two failure modes that matter. Order the migration by failure-mode severity, not by convenience | Never |
| Aggression = observation throughput, never looser gates (2026-07-12 throughput agenda) | At n=1 real closed trades every ambition is starved; the fix is CF-1/EXP-2/EVENT-SCAN-1-style honest-observation multipliers under unchanged gates, with PORT-1 effective-N guarding against correlated-observation double-counting | If a floor is met and a gate provably costs more R than it saves (CF-1 evidence, operator decision) |
| gpt-5.4-mini both roles | Cost floor while N≈0; quality upgrades are champion-challenger material later | Eval harness exists + floors met |
| Megacap 20-name universe v1 | Deliberate training wheels: liquid, cheap data, low blowup risk while plumbing matured | NOW — it's the control group; Phase 3 builds the real habitat (§3 T3) |
| `MAX_PAPER_TRADES_PER_DAY=1000000` (uncapped) | **Operator's deliberate choice** ("removed per operator request", per the `.env` comment) — manual approval on every trade already bounds real action; a daily proposal-count cap adds no safety here, only friction. Confirmed 2026-07-06 after an AI session mis-flagged it as drift and briefly "corrected" it to 5 before being told to revert — see the memory lesson `feedback_check_env_comments_before_correcting.md`. **Do not re-flag this without new evidence from the operator.** | If proposal volume ever becomes operationally overwhelming to review daily |
| Shadow small/mid universe pulled forward to pre-PR12 (EXP-1), behind the honest-instruments stack | Partners' verdict V1 (2026-07-08): learnable flow is the binding constraint and shadow expansion is a ~10× learning-velocity multiplier at zero decision risk — but archiving niche data through megacap-calibrated instruments (dead intraday rel_volume, non-ATR "R") is irreversible contamination. Instruments first, then the payload. | If EXP-1's cost-tiered scan budget proves unworkable under the AI cap |
| Universe expansion staged: EXP-0 deterministic capture NOW, EXP-1 AI labelling after instruments | Operator-directed 2026-07-08 late session ("the current universe is way too small"). The contamination objection covered AI labels ranked by broken instruments, never deterministic collection — snapshot+interest capture is the benchmark-spine argument again (cannot be backfilled). Pre-INSTR-1 rows carry `instrument_version='pre_instr1'`, labeled never mixed. Shadow tier structurally cannot create proposals or invoke the labeller. | If IEX `feed_coverage` proves the free feed unusable for the band (then decide on SIP data — measure first, spend on evidence) |
| Free IEX feed for the shadow tier until `feed_coverage` says otherwise | Small/mid quotes are sparse on IEX (~3% of tape); rather than pre-paying ~$99/mo for SIP, EXP-0's digest line measures usable-quote coverage empirically. Freshness guard already marks sparse data honestly. | `feed_coverage` materially low after 2 weeks of capture, or EXP-1 needs quote-fresh data the free feed can't give |
| PR12 is registry-first; the LLM hypothesis generator is v1.1 | Partners' verdict V2: pre-registration is the load-bearing part (PD#4); at current N a generator fills the registry with unresolvable zombies. Seeded with 8 named human hypotheses (H-TQS-1 … H-AI-1). | Generator earns v1.1 when the registry demonstrates resolutions |
| Diff→version closure law: only an operator-committed YAML changes card behavior; no job writes `cards/*.yaml` | Audit B1 (2026-07-08): without this joint the loop toggles cards on/off but can never change what a card does — and with it automated, PD#3 would be violated structurally. `card_promote` renders the diff; the operator commits it. | Never |
| One floor law: `effective_n()` shared by reports AND promotion gates; BH-FDR family = cumulative evaluated preregistrations | Audit A1/A5: row-count floors on a one-beta-cluster book ≈ 3–5 independent bets per 30 rows; per-render FDR controls nothing across 365 nightly runs. Mirror of the one-replay-engine rule. | Never |
| BASELINE runs three arms (AI / interest-threshold / propose-all) — **shipped** `1af4e3a` | Audit C2: both original arms conditioned on interest_score — two arms measure selection inherited from the scanner, not AI value. The bracket separates them; the claim stays honest-conditional. | Rule v2+ arms are new pre-registrations |
| BASELINE's deterministic target uses `settings.min_reward_risk` as the target ratio, not a separate "identical live function" | 2026-07-09 build: the live AI path has no formulaic target (the model picks it narratively) — the only thing resembling "the identical live function" is the reward:risk FLOOR every live PROPOSE must already clear. Reusing that same number as BASELINE's own deterministic target ratio satisfies the spec's "one sizing formula law" as literally as possible without inventing a new unregistered constant. The STOP genuinely does reuse a real shared function (`alphaos.data.atr.atr_stop_price`, extracted from the live path's own `_apply_atr_stop`). | If a future card version gives the live path its own formulaic target, revisit whether BASELINE should track that instead |
| BASELINE's q-value/FDR reporting deferred as KIV, not built at merge | 2026-07-09 scope/safety audit (LOW-1): `compute_verdicts()` needs a FROZEN family of EVALUATED preregistrations; BASELINE's own hypothesis can't be evaluated before `analysis_not_before` (2026-09-07). Building a "q" display against a family that doesn't include this hypothesis yet would be statistically incoherent, not just early — the live report's own `one_sided_p_below_zero` stays a descriptive bootstrap diagnostic, never mistaken for the formal test. | When an operator first runs `evaluate_hypothesis()` on BASELINE's row (after 2026-09-07) — wire `compute_verdicts()` into whatever surface displays the result then |
| CANARY + BASELINE + PORT-1 ported by contract from NightDesk #81/#85 | Port the contract, never the code (method note in the specs doc PORT-1 section) — copying modules imports NightDesk's assumptions and none of AlphaOS's tests. | — |
| REG-1 pulled forward to A2.5 (was item 20's "Regime Engine v1" measurement half) | 2026-07-08 late reconciliation: the PORT-1 gate was about trusting sliced *claims*, never collecting labels. REG-1's urgency is epistemic — the classifier must be frozen BEFORE anyone examines regime-conditional outcomes, or every later regime definition is contaminated by peeking. Backfill is a deterministic derivation from vendor daily bars, so stamp-at-birth is recoverable — which is also why EXP-0 (unrecoverable snapshots) keeps the front slot. One classifier, one truth: EXP-1's own "regime tag v0" deleted, consumes `regime_days`. | Never relabel v1 rows in place; threshold changes = `regime_rules_v2`, new rows |
| UNIV-1 (market-cap tiers) superseded by EXP-0's ADV-band screen + UNIV-D later derivation | The capacity niche is liquidity-defined, not cap-defined — ADV is the direct measure, cap a proxy needing reference data that didn't exist. UNIV-1's salvaged parts (survivorship `universe_days` law, floor/flags, non-executability of widened names) are in EXP-0 amended; cap tiers become a retroactive date-join once TEXT-0's SEC data exists. Operator-reviewed committed universe file beats an automated monthly rebalance (human-in-loop, versioned like a card). | If the ADV band systematically misses names the thesis wants (then UNIV-D graduates from derivation to screen input) |
| TEXT-0 ships early (A2.7); reference data = SEC only, free, official | Archive value compounds strictly with calendar time and is pure collection — zero contamination risk. The seen-at law (backtests may only condition on `seen_at`, never `published_at`) is the single fact that makes the archive worth anything. SEC company-facts doubles as UNIV-D's reference source — one source, no new vendors, no scraping. Pre-inception backfill rows are never valid for point-in-time tests. Paid sources (transcripts, news wires) stay gated behind the paired-comparison law. | Never weaken the seen-at law; new free sources only if official-primary-publisher + stable API |
| EXP-0's `_override_open_trade` gets its own `shadow_tier` guard, separate from `_handle_proposal`'s | 2026-07-09, two independent Opus audits (correctness + scope/safety) both reproduced a real gap: `_handle_proposal`'s guard comment claimed it was the one true proposal-creation chokepoint, but `_override_open_trade` builds and inserts its own `trade_proposals` row independently and never calls it — a shadow-tier candidate with a stored eval (harmless today; exactly what EXP-1 is specced to add) could become a real approvable proposal via `alphaos override`. Fixed with a dedicated guard returning a graceful `OverrideBlockedReason.SHADOW_TIER_EXCLUDED` (not a RuntimeError — unlike the scan-loop backstops, this path is reachable by an ordinary user action, not an internal-logic bug). | Any future PR adding a new candidate-to-proposal path must independently verify shadow-tier isolation — do not trust a prior PR's "single chokepoint" comment without re-checking the actual call graph |
| **2026-07-24, prompt v2 CUTOVER — operator decision (CK): `OPENAI_PROMPT_VERSION=v2` set in `.env`, live from the next scan** | INSTR-2's four-arm proof gate passed on run `abrun_ec8085b50775` (2026-07-24): RR_FLOOR downgrades on raw proposes 100%→0% for BOTH models, zero anti-coaching reject→propose flips, NO_ATR unchanged, 240/240 rows. v2 is strictly more honest than v1 regardless of model — v1 asks the evaluator to set targets against a stop it will never get. Known consequence accepted: with luna as primary, near-zero live proposes short-term (luna v2 raw-propose rate 1/60 on the frozen corpus); the throughput fix is INSTR-3 (evidence enrichment), never a floor change. All openai_evaluations rows stamp `prompt_template_version`, so pre/post-cutover populations are cleanly separable for every downstream floor and analysis. | Revert only by explicit operator decision. If INSTR-3's proof gate passes its own Q-gates, the v3 cutover decision supersedes this row's ruler (again operator-only, again logged). |
| **2026-07-26, prompt v3 CUTOVER — operator decision (CK): `OPENAI_PROMPT_VERSION=v3` set in `.env`, live from the next scan; supersedes the v2 cutover row above as the active ruler** | INSTR-3's four-arm proof gate PASSED on run `abrun_3ac89bac0ca5` (2026-07-26), all Q-gates evaluated from the ledger: **Q0 validity** — v2 control arms reproduced the `abrun_ec8085b50775` anchor (mini 30 raw-proposes vs 33, luna 2 vs 1), RR_FLOOR 0% on every arm, 240/240 rows, 0 corpus errors. **Q1 primary (the gate INSTR-3 exists to pass)** — luna rejections citing missing history ("multi-bar"/"multi-session"/"snapshot lacks"/"single snapshot"/"structure is supplied") fell from **10 of 41 rejects (24%) under v2 to 1 of 52 (2%) under v3 — a 92% drop**, far past the pre-registered ≥50% bar. The information gap the ticket was built to close is closed. **Q2 propose movement (reported, never targeted)** — mini 30→33, luna 2→3; within noise, and deliberately not a gate. **Q3 anti-coaching** — **ZERO** v2-reject→v3-propose flips; luna's 3 v3 proposes came from 1 prior propose (NVDA) + 2 prior watches (XLE, NFLX), the gentlest possible direction, each citing concrete multi-day structure ("remains near the 214.39 ten-session high", "advancing within a broader higher-high structure"). **Q4** — NO_ATR downgrades unchanged at zero. Qualitative finding worth preserving: luna did not become more permissive, it became more *specific* — v3 rejections now cite real levels ("near the 10-day high but no confirmed breakout above 527.885") instead of complaining about blindness. Reading caveat carried from the INSTR-3 audits (convergent A-LOW/B-MEDIUM): replayed v3 context is recomputed from CURRENT `daily_bars`, so a level cited in a replay flip may postdate that packet's original decision date; the four-arm run is still valid because all arms replayed against identical same-day bars. | Revert only by explicit operator decision. v1 and v2 are retained ONLY as frozen replay control arms — do not treat either as a fallback ruler. |
| **2026-08-02, `LABEL_MAX_OUTPUT_TOKENS` raised 800 → 1200** (operator-instructed, CK, after a live TIER_1 canary page) | CANARY run `canaryrun_f607c73a2589` fired **TIER_1** — but NOT an identity change: configured model was `gpt-5.6-luna` on both sides. Cause was `failsafe_rate_change 0.0 → 0.05`: one packet (COST) hit `finish_reason=length` at the 800-token ceiling and fell back to `truncated_output`. Baseline had zero fail-safes, so any fail-safe trips Tier 1 by design. **Production was never affected** — every `candidate_labels` row for the prior two weeks shows `validation_status='passed'`, zero truncations; the failure was confined to the canary corpus. Evidence for the raise, not just the symptom: the 800 default's own comment claimed "the model stops ~260" completion tokens, but measured canary usage is **~448–510 tokens/packet on every run back to 2026-07-12** — the model drifted roughly 2× more verbose while the ceiling stayed fixed. Costs nothing extra (billed on actual tokens; a higher ceiling only lets a long answer finish instead of being destroyed). Re-run after the raise (`canaryrun_1f386eb1d820`): **drift_tier `none`, 0 fail-safes**, COST classifies cleanly (Momentum, conf 0.72). | If truncation recurs, raise again AND check whether verbosity is still climbing — a moving ceiling is a symptom, not the disease. A sustained verbosity trend is itself a model-drift signal worth its own investigation. |
| **2026-08-02, TIER_2 label-drift flags are NOT yet trustworthy as drift evidence — threshold sits inside the noise band (finding, no change made)** | The same TIER_1 run ALSO carried 4/20 = 20% label mismatches vs baseline, exactly meeting the TIER_2 threshold of 0.2 — masked at report time because `_compute_drift` short-circuits on Tier 1 before computing Tier 2 (correct when Tier 1 is an identity change that would explain label movement; **misleading when Tier 1 is a truncation, which explains nothing about why unrelated packets re-classify**). Re-running four hours later on the same corpus, same model, same baseline gave **1/20 = 5%**: MSFT, DIA and QQQ all snapped back to their baseline labels with nothing changed but the token ceiling. So the labeller is run-to-run **nondeterministic**, a single run's mismatch count is a noisy estimate, and the 0.2 threshold sits at the edge of that noise. This plausibly explains the whole TIER_2 history (07-19 fired, 07-26 clean, 08-02 fired, re-run clean) as one instrument sampling a noisy signal, not four drift events. **Explicitly not proven** — n=2 same-day runs is not a variance characterization. | Characterize the natural mismatch spread over several consecutive runs on an unchanged model. If it routinely reaches 0.2, either move the threshold or make the comparison multi-run rather than single-run. Until then, treat an isolated TIER_2 as a prompt to re-run, not as evidence of drift. Separately unresolved and unrelated: `system_fingerprint` is NULL on all 100+ canary results ever recorded, so a silent provider-side model swap behind the same model name remains undetectable — the identity check has only the name string to work with. |
| **2027-01-02, Claude audit: campaign loss brake `8800d3f` ACCEPTED at exact SHA; EXPLORE-1 evaluator `9744c85` NOT ACCEPTED** | Constructed data only. Brake: real monitor passes across processes, 16/19 mutations caught, survivors benign; the 13 November equity was confirmed by Codex, not by Claude. Evaluator: statistics match a separate implementation; blindness, one-look write and CK's usable-only rule hold. Blocking: E1, one unrelated row straddling a cutoff, a writer crash, or a 5 ms backward clock step makes the look refuse permanently at all seven Saturdays; E2, the `H-EXP1-IC-EVAL` row-hash pin disagrees by one character with the 18 November audit note and must be recomputed; E3, five new mypy errors; E4, tests miss the floors, the 0.05 level and pre-cutoff demotion. Neither commit adds a full-suite failure over `62596cd`. Record: `docs/research/delivery-history/claude-audit-of-codex-loss-brake-8800d3f-and-evaluator-9744c85-2027-01-02.md`. | CK to rule: an unproven change at a cutoff counts as not yet available. Evaluator must be deployed before 2027-01-16 01:00 UTC or the look can never run. Not a merge instruction. |
| **2026-12-30, CK RULING on EXPLORE-1: only usable arm-A decisions count toward the 40-on-20 trigger and floor** ("Count usable picks only") | Usable = matured, and the reference session has at least one matured pool decision; sessions counted the same way. The contract excludes decisions with an empty matured pool but did not say whether they still count. Ruled before any campaign result was read. Interprets contract `f7452f6`; claims, seeds, floors, dates and registrations unchanged; addendum bytes not edited. Brief for Codex (campaign loss brake, then the versioned evaluator, both without changing `orchestrator.py`): `docs/roadmap/codex-brief-loss-brake-and-explore1-evaluator-2026-12-30.md`. On that date neither the loss brake approved on 16 November nor the evaluator was on `main`. | Evaluator due before 9 January 2027. Not a merge or deployment instruction. |
| **2026-12-03, Claude audit bundle: pending-exit follow-up `e714c67` ACCEPTED at exact SHA; SourcePolicy post-deploy VERIFIED; evaluator status `4274239` NOT ACCEPTED (hold retained); H1 `fbc2042` failed gate confirmed (STOP stands)** | e714c67: GET-only discovery, progress measured against committed fills, ownership per round with sleep outside it, real monitor for accounting and readiness; 13 of 15 mutants caught (the two survivors are test gaps; entry still blocked by the health gate); 48 GETs and 48 audit rows per pending order per 240 s, 0 repeat alerts; a rate-limited monitor fails closed (no fuse growth); at the configured 20-exit headroom discovery reaches about 240 GETs/min, so a request-budget follow-up ticket is recommended; production has 0 pending exits today; suite 5,114/3/0. SourcePolicy: 68/68 scheduled attempts since the merge show the adapter hashes and only forward-moving snapshots, 0 rule trips, 0 partial cases (branch still not exercised in production). 4274239: blockers are the producer digest after a merge (e2b8c3f4…, pin test fails), the post-process fail-safe still `passed`, and a stale base; `failed` is accepted as the value (live_exception preference withdrawn) but must cover both paths; keep the hold. H1: an independent replay reproduces 14/22, with all 22 rows agreeing; recorded values match production; misses = 3 manual, 1 live rule lapse (AVGO held 11 days late), 2 timing at 09:35, 2 opening gaps; proposal: close H1 as not validated, no re-run on these 22. Record: docs/research/delivery-history/claude-audit-bundle-pending-exit-e714c67-and-open-items-2026-12-03.md. Not a merge instruction. |
| **2026-11-30, Claude audit of Codex `76c789a` (sibling deadline tests) and `a2c03ef` (SourcePolicy publication lock + reader rules): BOTH ACCEPTED at exact SHA** | 76c789a: one test file only; all 37 original assertions verbatim and in order (+5 stricter); body/executor fixtures really block (Event.wait, through the guard), HN receipt ordered first, real kill and reap; reddit_deadline ×20 isolated: base 13/20 failing → 0/20; 0/70 under load; suite 5,060/5/0. a2c03ef: all five publishers through one lock (publication → state → telemetry, no reverse order, provider work outside); reader rejects any retained violation≠0/None and any non-requested or unknown retrieval start. Probes on real code: P2 masked violation and P6 real kill before refusal snapshot were ACCEPTED on the parent and are REJECTED on the fix; P1 fixed; P3/P4/clean output unchanged. 11/11 mutants caught. Original wall-clock race test 4/20 → 0/20. Production replay: 0 of 1,654 attempts (93 partial) would change. Suite 5,073/5/0 (cross-checkout cold-import proof exercised). Non-blocking: [executor] keeps a 0.48 s real-time margin (fails red only); fixture str.replace unasserted. No migration or reload needed (scheduler is not resident). Record: docs/research/delivery-history/claude-audit-of-codex-body-deadline-tests-and-source-policy-repair-2026-11-30.md. Not a merge instruction. |
| **2026-11-25, Claude audit of Codex test-only fix `7c09f3b`: ACCEPTED at exact SHA; SourcePolicy publication race is real and wider than reported** | Two test files only; original assertions verbatim and in order; 13/14 mutations caught (1 equivalent); suite 5,044 passed / 3 skipped / 0 failed; isolated ×20: tip 0/20, base 9/20. Race: besides rejecting valid evidence (fail-closed), a stale snapshot can MASK a recorded violation (P2), and a violation can be lost when the worker is killed before its snapshot (P6): both fail-open, partial evidence only (never model-eligible). Production: 6/1,579 reordered, 0 effects, 0 violations. Recommendation, pending CK: publication lock as proposed PLUS two reader rules (any snapshot violations≠0; any retrieval start outside requested); replay rejects 0/1,579. Sibling test_last30days_reddit_deadline.py still flaky (base 13/20, tip 14/20 and 9/20); `[body]` never reaches its outer deadline and needs its own test ticket. Corrects the 20-Nov 'timing flakes' wording. Record: docs/research/delivery-history/claude-audit-of-codex-partial-flow-tests-7c09f3b-2026-11-25.md. Not a merge instruction. |
| **2026-11-22, Claude post-deploy verification of `049d8bc` (mapping fe23346 + O1 guard e351a15): VERIFIED** | Code equals the audited SHAs exactly (mapping diff empty; guard delta byte-identical; 4274239 absent; approved producer digest 0ad26c4d). 18 registrations byte-identical to the pre-deploy snapshot. explore_close_outcomes 229 rows (215 ready / 14 dup), all split/alpaca/iex, no price fetched yet. Evaluator ranking: 11 eligible (3 on D=16 Nov, 8 on D=20 Nov), 105 evaluator_failsafe. API credits confirmed restored: 0 OPENAI_REJECT since 19 Nov 20:56Z; first post-deploy scan 23/23 genuine with tokens, exact routing stamp 20:58:13Z mapped to D=20 Nov, proof verified. Next: confirm D=16 Nov D+5 legs complete after 23 Nov 21:00Z (expiry 3 Dec 21:00Z). Record: docs/research/delivery-history/claude-postdeploy-verification-049d8bc-2026-11-22.md. |
| **2026-11-20, Claude audit of Codex mapping repair `fe23346`: ACCEPTED at exact SHA** | D1 repaired (OPENAI_REJECT originals → `evaluator_failsafe`, measured, never ranked, no key consumed; 105/105 on a fresh 20-Nov snapshot, 3 genuine ranking-eligible rows remain, all D=16 Nov). D2 repaired (timeout / git exit / any proof exception defers the whole scan; healthy retry with no cache clear reproduces a single healthy run exactly; unreviewed digest still freezes as specified). O1 closed per CK ruling (split-only both legs, one response per leg, raw refused). Rebase of a641b3c byte-identical, so prior confirmations transfer. Preservation re-proved on a fresh copy. Suite (mine) 5,044 passed / 3 skipped / 0 failed; Codex's 2 last30days partial-flow failures are pre-existing timing flakes (base 3/5, tip 2/5 isolated). Deploy conditions: exact fe23346 tree, not combined with 4274239 (orchestrator digest); migrate before reloading services; deploy before ~1 Dec (16-Nov legs expire 3 Dec 21:00Z). Credits still exhausted (80/80 fail-safe since 18 Nov) — enrollment now safe without them, evidence is not. Record: docs/research/delivery-history/claude-audit-of-codex-mapping-repair-fe23346-2026-11-20.md. Not a merge/deploy instruction. |
| **2026-11-19, Claude audit of Codex decision-time mapping `a641b3c`: NOT ACCEPTED as delivered (two small defects)** | Confirmed against the spec: write-once routing stamp in the draw UPDATE (owner/copier/off-window), event time not commit time, all 13 §6 examples, bounded/boundary/order rules, pinned calendar (155 sessions, 27 Nov and 24 Dec at 13:00 ET), legacy bounds and producer-byte proof, nine campaign scans enrol with the spec's L/U/D, preservation on Claude's own snapshot (only an added column, one migration event, the new table). Full suite on Claude's clone 4,997 passed / 3 skipped / 0 failed; Codex's one failure is a pre-existing flake (base 2/5, tip 0/5). **D1:** quota-failure fallbacks (`OPENAI_REJECT`, stored as `passed`) enter the ranking roster — five 18 Nov rows ranking-ready. **D2:** one transient `git show` failure permanently marks legacy arm/pool records unavailable and all evaluator rows ranking-ineligible (reproduced). Both freeze at the first production enrollment; fix before deploy. Recommended treatment of fallbacks: no rewrite; existing `OPENAI_REJECT` predicate applied to all rows; additive `evaluator_failsafe` ranking exclusion, counted — needs CK's ruling before any result exists. O1: raw prices freeze splits as returns — recommend split-adjusted legs, CK to decide before 23 Nov 21:00Z. Quota diagnosis agreed (credits exhausted since 16 Nov 20:57Z; Claude's spec §8 corrected); Codex's future status fix not needed for EXPLORE-1, conditions listed if wanted. Record: `docs/research/delivery-history/claude-audit-of-codex-decision-mapping-a641b3c-2026-11-19.md` (Claude, audit only.) |
| **2026-11-18 (later), CK RULINGS on the decision-time mapping: both recommendations APPROVED** ("go with both reco") | (1) The EXPLORE-1 decision key's unit is the reference session D (not the ET trading day), so a decision at or after a close and the next morning's decision on the same symbol and arm are one decision, not two; (2) the control pool comes only from the `eligible_ids` of owning, in-window draws; off-window scans and non-owner copies contribute no pool members. Interpretations of v1 §2 under contract `f7452f6`; registered claims, floors, seeds and look unchanged; no registration rewritten. Recorded in `docs/research/explore1-decision-time-mapping-2026-11-18.md` §7. Codex implements the mapping on its own SHA for Claude's audit. |
| **2026-11-18 (later), Claude: EXPLORE-1 decision-time mapping specified (CK request; for Codex to implement)** | Defines which stored instant is the decision timestamp under `close_ref_v1` (contract `f7452f6` unchanged): arm decisions A/B/A+B/C and the control pool (drawn and undrawn) use one per-scan routing instant, a new additive `scan_batches.explore_routed_at_utc` stamped in the draw's own UPDATE; evaluator results use `openai_evaluations.created_at_utc` (earliest row); labelled shadow candidates use `candidate_labels.label_frozen_at_utc` (original row). `candidate_outcomes.decision_at_utc` is never used (mixed meanings). Older scans: bounded interval from the scan's last evaluator stamp to the earlier of completion / first campaign proposal, accepted only when both ends give the same D, ordering and the 16 Nov boundary are proven; otherwise permanently unavailable with a reason. All six campaign scans so far prove a unique D. Pinned NYSE early closes 27 Nov and 24 Dec 2026 (system calendar has none). For CK: dedupe unit = reference session D (vs v1 'ET trading day'); pool = owning in-window draws only. Urgent operational finding: classifier `live_exception` on every label since 2026-11-16 20:57:55Z, so arm B, arm C and the pool produced nothing on 17 Nov. Record: `docs/research/explore1-decision-time-mapping-2026-11-18.md` (Claude, specification only.) |
| **2026-11-18 (later), Claude: production registration VERIFIED; legacy-refusal guard `e351a15` CONFIRMED** | Production rows `prereg_c1b61ea18ba4` / `prereg_33d3f0c7ea57` / `prereg_699b00b2a9b9` (ids 16–18, 07:22:05 UTC) re-hashed read-only: all three row hashes and five receipt hashes match Codex's record; payloads equal audited `0a7cafe` output from `f7452f6`; unevaluated, unlinked; 15 prior registrations and all proposals identical to Claude's pre-run snapshot. Guard `e351a15` (parent `fc08f73`): a direct legacy `evaluate_hypothesis` on all three rows is refused (`VERSIONED_EVALUATOR_REQUIRED`, nothing written) where the parent spends the look; linked-resolver path refused before metric computation; 15 existing quarantine classifications unchanged; ordinary registrations still evaluate. Full suite on Claude's clone: 4,870 passed / 3 skipped / 1 failed; failures confined to the known flaky `test_last30days_reddit_deadline.py`, which fails 4 of 5 isolated runs on both guard and parent. Not merged or deployed; O1 remains live until CK instructs Codex to deploy. Record: `docs/research/delivery-history/claude-audit-of-codex-legacy-guard-e351a15-2026-11-18.md` (Claude, audit only.) |
| **2026-11-18 (later), Claude audit of Codex registration script `0a7cafe`: CONFIRMED** | Exact SHA `0a7cafe6` (script sha256 `159ad237…07e`) confirmed against contract `f7452f6`: payloads byte-checked (claims, seeds, floors, sidedness, family, `analysis_not_before` 2027-01-16T01:00Z, legacy floors 1,000,000, both documents embedded verbatim with hashes); copy rehearsal on a fresh production snapshot changes only 3 registry rows + sequence 15→18 across 69 tables; 16/16 failure-injection probes pass (mid-family rollback, deadline edges incl. in-transaction crossing, WAL lock contention, triggers, symlink/hardlink, duplicates, receipts); scheduled seed+resolve after the analysis floor leaves the rows untouched (unlinked). Observation O1: a direct legacy `evaluate_hypothesis` call is not refused today and would spend the look (reproduced) — recommend bringing the refusal guard forward. Codex may perform the single CK-authorised production run before 2026-11-20 21:00 UTC under the run conditions in the audit. Record: `docs/research/delivery-history/claude-audit-of-codex-registration-0a7cafe-2026-11-18.md` (Claude, audit only.) |
| **2026-11-18 (later), STATUS CORRECTION to the row below + answers to Codex's three registration questions** | (1) The ruling table's row 1 said the reference starts at "the first session after the decision"; section 1 of the addendum, which governs and which CK approved ("priced at the close of the decision day"), starts at the close of the first session whose close is after the decision — the decision day itself for an intraday decision. Table corrected with a dated note. (2) Registration deadline is the US close on **Friday** 20 November 2026 (05:00 SGT Saturday 21 November); Claude's message to CK misnamed the weekday. Script handoff to Claude stays Thursday 19 November 22:00 SGT. (3) Legacy floor columns get 1,000,000 as unused placeholders (fail-closed; 0 would let any legacy evaluation pass), real floors in the parameters, no resolver links; nothing may call the legacy evaluator on these records before the refusal guard is deployed. Nothing registered or built. |
| **2026-11-18, CK RULINGS on rule addendum 1: all five recommendations APPROVED** ("let's go with your recommendation") | (1) reference convention `close_ref_v1` — candidate and SPY both from the close of the first session after the decision to the close of the 5th/10th session after it; (2) `H-EXP1-IC-LABEL` dropped — registered family is three: `H-EXP1-A`, `H-EXP1-POOL`, `H-EXP1-IC-EVAL`; (3) evaluator ranking score: propose by confidence descending, watch tied, reject by confidence ascending; (4) single look at the first Saturday 01:00 UTC on or after 16 Jan 2027 with arm A at 40 matured decisions on 20 sessions, 27 Feb 2027 at the latest; (5) registration records before the 20 Nov US close via the existing registry (Codex, on CK's instruction), versioned evaluator before 9 Jan 2027. Recorded in `docs/research/explore1-rule-addendum-1-2026-11-17.md`; this commit is the contract the registration hashes. Nothing registered or built yet. |
| **2026-11-17, EXPLORE-1 rule addendum 1 (measurement, test and H1 conventions) — FIVE DECISIONS PENDING CK; nothing registered, nothing built** | `docs/research/explore1-rule-addendum-1-2026-11-17.md`, answering Codex's clarification request against `ea036e1`. Codex's diagnosis confirmed: the legacy updater finalises a candidate's 5-day outcome before SPY's fifth bar and never revisits it; shadow rows have no reference price; no adjusted 10-day field; stored returns are direction-signed fractions. Corrections to v1 (Claude's errors): the 1,135 candidates are 583 long / 552 short; within-day deviation is 5.1 % on complete long rows; counted per symbol-day, arm A long is 0.72/day on 12 of 32 days (not 0.94), the pool 10.7/day (not 16), long candidates median 10/day (not 35). Consequences: `H-EXP1-A` probably misses its 20-day floor on 15 January without early shorts; the ranking test detects about 0.17, not 0.07; `H-EXP1-IC-LABEL` is untestable (classifier says watch on 343 of 351 long symbol-days). Frozen by the addendum: circular 5-session block bootstrap, ratio statistics, p-value formulas, seeds, roster and validity rules, family verdict, one-look rule, governor edge cases, H1 fill/ambiguity/expiry conventions. Pending CK: (1) matched decision-day close as the reference price; (2) drop the label ranking test; (3) corrected evaluator ranking score; (4) count-triggered look with a 27 February deadline; (5) registration records now, evaluator later. Claims, cohort start, floors and the 18-of-22 gate unchanged. |
| **2026-11-16, CK RULINGS: arm governor APPROVED (automatic weekly slot caps, no approval step); campaign loss brake at −10 %; ALL WORK RUNS THROUGH CODEX — Claude supplies instructions, strategy and audits only** | Rule text (governor, primary-question registration, loss brake): `docs/research/explore1-governor-and-registration-v1-2026-11-16.md`. Codex brief: `docs/roadmap/codex-brief-automated-learning-2026-11-16.md`. Governor: one cap per arm (A 9 [3–13], B 3 [1–5], C 8 [2–12], sum ≤ 20), weekly, on matured campaign decisions, step at day-clustered t beyond ±1.5 against the same-day scanner pool, drift back toward start otherwise, off by default. Registration: `H-EXP1-A` (primary), `H-EXP1-POOL`, `H-EXP1-IC-EVAL`, `H-EXP1-IC-LABEL`; window 16 Nov 2026 – 7 Jan 2027; one look not before 15 Jan 2027; to be entered before the 20 Nov close. Stated power: arm A can confirm only a large edge (about 2 points per 5-day decision); arm B is not testable in the window. Brake: baseline 95,198.89 (13 Nov close, provisional), trip at 90 %, latches the existing kill switch, CK-only release. Found read-only while writing the rule: `market_adjusted_return_5d_pct` not written since 2026-09-03 and no forward returns on shadow-tier rows since 1 Oct — first item in the brief. The historical-bar study (exits, overnight gaps) is now Codex's to run to Claude's specification (Study H1 in the brief). From this row on Codex merges and deploys after Claude's audit and CK's instruction. No code or configuration changed by this row. |
| **2026-11-16, DEPLOYED F1 (same-pass fill booking) on CK's instruction ("Yes merge F1")** | Merge `d78ad87` (`--no-ff` of audited `13b5645` onto `beca1ae`); application and tests byte-identical to the audited commit. Code only: no schema, `.env` or service-definition change. Deployed 13:35 SGT with a flat book and the US market closed; scheduler/monitor/heartbeat paused about 20 s and reloaded one at a time; console and dashboard restarted. After: six services enabled, last exit 0; readiness entry-ready; 156 affected tests and 14 audit probes pass on the deployed tree. Not yet exercised by a real fill. Record appended to `docs/research/delivery-history/claude-audit-of-codex-f1-2026-11-16.md`. |
| **2026-11-16, AUDIT of Codex F1 (same-pass fill booking) at `13b5645` — NO DEFECT FOUND; mergeable on CK's instruction; NOT merged, NOT deployed** | Record: `docs/research/delivery-history/claude-audit-of-codex-f1-2026-11-16.md`; probes `claude-audit-13b5645-f1-probes-2026-11-16.py` (14 passed). One commit on `main` `378a282`, 122 changed application lines in `orchestrator.py`, `order_manager.py`, `account_exposure.py`; no schema, setting or service change. The dispatch pass may book its own acknowledged, fully filled, fully protected entry under the existing entry lock and monitor ownership, then repeats the whole exposure read. Verified: the reproduction that gives 1 submission of 3 on `1c3d3ea` gives 3 of 3; resulting ledger identical field-by-field to the monitor-only path; later monitor passes add nothing; open-position and daily caps bind after booking; no booking of another pass's fill, a partial fill or unexplained broker quantity; failed booking rolls back whole. Suite 4,849 passed / 5 skipped / 2 failed — both in the timing-dependent Reddit deadline file, byte-identical to `main` (Codex's run failed a different 3; isolated reruns 1 pass, 2 fail). ruff 0; mypy the one existing error. Residuals (low): R1 deferrals for other reasons still expire unretried; R2 a failed booking blocks the next proposal instead of deferring it; R3 broker read volume grows with the book (38 GETs for a three-entry pass on an empty book). |
| **2026-11-15 (later), CK RULINGS on the EXPLORE-1 follow-ups** | (1) F1 (deferred entries never retried): build now, first, on its own SHA. (2) F3: exclude held/pending symbols from the control pool before the draw; filtered pool and exclusions persisted; still no redraw. (3) Paper observer: left to Claude's judgement — KEEPS RUNNING as a read-only record (5-minute broker-vs-ledger position and order reconciliation files; alerts off; no effect on exit codes; its 10 standing incidents are old findings on closed trades and are not a live signal); stays frozen. (4) External heartbeat: stays disabled until CK supplies an endpoint. All four are in `docs/roadmap/codex-brief-explore1-followups-2026-11-15.md`. No code or configuration changed by this row. |
| **2026-11-15, DEPLOYED P0 + EXPLORE-1 on CK's instruction ("Deploy now"); CK RULINGS: paper shorts allowed in arm A (NOT built — shorts still blocked); frozen swing audit STOPPED** | Record: `docs/research/delivery-history/claude-deployment-explore1-2026-11-15.md`. Merge `cc117ee` (`--no-ff` of Codex `319003d` onto `04b88ff`); application byte-identical to the audited `1c3d3ea`. Audit finding F4 fixed test-only in `96dc7a1`. `.env` (not in git): `EXPLORE_1_ENABLED=true`, `MAX_OPEN_POSITIONS` 5→20, `MAX_RISK_PER_TRADE_PCT` 0.01→0.0025, `MAX_AUTO_APPROVALS_PER_DAY` 5→20, `MAX_UNATTENDED_APPROVALS_PER_DAY` 1→20, `MAX_PAPER_TRADES_PER_DAY` 1000000→20, `SCHEDULER_AI_COST_CAP_CALLS_PER_30D` 5000→7200, `SHADOW_LABEL_TOP_K` 20, `SHADOW_AI_CAP_CALLS_PER_DAY` 60, `SHADOW_AI_CAP_CALLS_PER_30D` 1800. Unchanged: 3 % daily-loss limit, unattended window, shadow latch (fresh all-gates preview still required), external heartbeat disabled. Deployed Sunday 14:21–14:23 SGT with a flat book and the US market closed; services out about one minute; pre-deploy ledger/`.env`/overlay backup in `~/Library/Application Support/alphaos/deploy-preservation/explore1-20261115T061639Z/`. Post-deploy: 12 ledger tables identical in original columns, 15 nullable columns added, 193 affected tests + 9 audit probes pass on the deployed tree, all services exit 0. One fault: the scheduler's first tick after reload exited 2 (`RuntimeError`, no traceback kept) — most likely five processes racing the additive migration; not proven; not repeated. Swing audit stopped by renaming `data/swing-audit-activation.json` → `.stopped-2026-11-15` (paper observer still runs). Shorts: never executed in this system; needs router, entry-check, margin-grant and broker-shortability changes — brief for Codex at `docs/roadmap/codex-brief-explore1-followups-2026-11-15.md` (also carries F1, small items). Open: F1, F3 (CK ruling), 28 Nov scorecard, historical study, primary-question registration. |
| **2026-11-15, AUDIT of Codex P0 + EXPLORE-1 (CK-requested): application `1c3d3ea`, settings record `319003d` — NO SAFETY DEFECT; NOT YET MERGEABLE (one test broken by the branch); NOT merged, NOT deployed** | Record: `docs/research/delivery-history/claude-audit-of-codex-p0-explore1-2026-11-15.md` (+ probes, route replay, exit replay beside it). Suite on `1c3d3ea`: 4,827 passed / 4 skipped / 3 failed — 1 deterministic, introduced by `bbbe8cf` (`test_swing_audit.py::test_existing_research_hook_never_runs_for_monitor`, fixture lacks `monitor_deadman_enabled`; no runtime effect), 2 in the known timing-dependent Reddit deadline file (also intermittent on the production tree). ruff 0; mypy 1 typing error in the retained overlay (disclosed). Verified: 25 overlay files byte-identical to production; health exit codes replayed over recorded logs (65 scheduler skips and 7,331 observer-only heartbeat failures → 0, every real fault still 1); per-symbol cap on the real exposure read; hard refusals unchanged; arm routing, single seeded control draw, fairness, legacy/flag transitions, degraded scans, lineage through exit and learning; schema migration on a scratch ledger copy (15 nullable columns, no original value changed); approved settings load on production's environment (3 % daily loss and 25 % shadow guard intact); merge dry-run onto `8e7730c` clean. **F1 (MEDIUM, fails safe):** deferred entries are never retried — only scans retry, TTL 1,800 s, shortest scan gap 105 min; later arms in a pass expire when the first fills quickly (est. 5–10 % of proposals, from 10 fills). **F2 (MEDIUM, error in Claude's brief):** arm A long-only is 0.94 proposals/day, not 1.8 (B 0.25, control 2.94; ≈4.1/day) — the 19 Dec read can judge the control and the whole, not A or B alone. **F3 (LOW):** control draw precedes the per-symbol cap and is not redrawn. **F4 (MEDIUM, process):** the broken test above. | CK decisions open: fix F4 then merge (Claude re-verifies the delta); F1 before or after go-live; paper shorts in arm A; whether the frozen swing audit/observer should stop running. Shadow latch, heartbeat-disabled and paper limits unchanged until CK's merge instruction and the reviewed deployment. |
| **2026-11-14, CK RULING on the checkpoint audit: recommendations ACCEPTED; the evaluator/classifier combination policy is RETIRED and replaced by an arm-tagged paper experiment (EXPLORE-1). Brief for Codex: `docs/roadmap/codex-brief-edge-campaign-2026-11-14.md`** | CK's direction: the paper account exists to learn — trade more, include the 50-50 cases, do not wait until January to act on a policy already shown not to work. Design: arm A = evaluator-propose, arm B = classifier-propose, arm C = seeded random control drawn from evaluated candidates neither model proposed; every proposal/order/outcome tagged by arm. Paper limits for the experiment, effective when CK sends the brief: `MAX_OPEN_POSITIONS` 5 → 20, `MAX_RISK_PER_TRADE_PCT` 0.01 → 0.0025 (total heat 5 % and max notional unchanged), `MAX_AUTO_APPROVALS_PER_DAY` 5 → 20, per-symbol cap 1, daily loss 3 % unchanged; shadow latch to be lifted via the existing preview-first recovery, shadow label cap 15 → 60/day. Frozen: collection store, observer, provenance and further execution hardening. Claude owns the historical-bar study, the primary-question registration and the audit of P0/E2. | Four-week read 2026-12-19 (drop clearly negative arms); final decision per arm no later than 2027-01-15. |
| **2026-11-14, CHECKPOINT AUDIT (CK-requested): infrastructure, failsafes, strategy direction, and the work of both AI seats — `docs/roadmap/alphaos-checkpoint-audit-2026-11-14.md`. Verdict: THE MACHINE WORKS, THE STRATEGY DOES NOT, AND FOR TWO MONTHS NOBODY HAS WORKED ON THE STRATEGY** | **Measured (read-only):** equity $95,198.89 from $100,000 (−4.80 %) vs SPY +1.01 % since 06-18; 22 closed trades, net −$4,886, mean −0.226 R (SE 0.21); post-09-14 repairs 12 trades, +$7, −0.010 R, every one opened/protected/closed with no manual step or incident (6/6 time exits clean, monitor 1,388/1,388 passes in 14 d). 8 of 9 stop-outs fired within ≈30 min of an open, 4 of 9 gapped through the stop; targets hit 4 of 22. **No layer shows selection edge** (live universe, 1 row per symbol-day, day-clustered): evaluator-propose +0.8 % ± 0.9 over 10 d (n=123) vs reject 0.0 ± 0.4 (n=1,163); final-propose −1.5 % ± 1.2 (n=32). **19 of 22 live trades were entered against the primary evaluator** (13 reject, 6 watch) via the classifier override; the classifier vetoes ≈92 % of evaluator proposals — an emergent design nobody chose. Evidence program stopped: 15 preregs quarantined, 0 successors in two months; shadow latch in place since 08-06 with 39,923 unlabelled shadow rows although coverage (82.6 %) and canary (20/20) now pass. At ≈5 trades/month, proving +0.2 R needs 2.5–3 years of live trading. **Failsafe gaps:** no per-symbol/correlation cap (three concurrent AMD positions in Sept); stops do not bound gap risk (worst −2.05 R); 4 of 18 post-repair proposals (22 %) permanently blocked by `ExposureUnavailable` after a same-pass entry (Claude rated this class LOW in round two — wrong); uncommitted code running in production (2 modified files + 5 untracked modules imported by the research worker); heartbeat and scheduler permanently exit 1 (observer false findings, alerts disabled); dead-man switch on the same Mac. **Work audit:** Codex's September repairs were correct and are proven by the live record, but its stream since October (provenance audits, observer, an undeployed collection store whose 61-capture qualification failed at 48) builds storage for an undefined experiment; Claude's rounds 2–4 chased entry-failure states that have occurred zero times live, never delivered Decision 4, and never built the power-derived floors called for on 09-10. | **Full suite on the audited tree (`29b7b85` + the uncommitted production edits), main session:** 4,696 passed, 5 skipped, **2 failed**, EXITCODE=1 — both in `tests/test_last30days_reddit_deadline.py::test_noncooperative_body_or_executor_cannot_extend_outer_deadline` (`[body]`, `[executor]`). The file passes 20/20 three times running in isolation, so the failure is timing- or order-dependent, not yet determined which; it is in the enrichment deadline path, not execution. Owner: Codex (its `d140584` change), to be characterised before any claim of a green suite. CK to rule on six decisions in §8 of the audit: freeze infrastructure and redirect to an edge study (historical-bar tests of scanner/exit geometry + lift the shadow latch + one registered primary question with a kill date, proposed 2027-01-15); per-symbol cap = 1 and deferral instead of terminal block; no real money. |
| **2026-09-14 00:02 SGT, CODEX ROUND-FOUR REPAIR `208544b` DEPLOYED BY CK — closes Claude's N3/N4 from round three; 3 commits, 12 files. Adds a request-bound broker-rejection proof captured on the real transport (`AlpacaSubmissionRejected`; 400/403/422 with reviewed Alpaca code+message, response sha256, no text persisted), `entry_intent_resolve` now releases such intents as `abandoned_rejected`, and read-only held-symbol attribution (`execution/entry_recovery_exposure.py`: origin order + fills + fresh broker qty + verified protection lineage, atomic fingerprint recheck) so a rejected add-on in a held symbol can clear via reconciliation or the audited command. Claude's verification: `docs/research/delivery-history/claude-verification-of-codex-round4-2026-09-14.md` (+ `claude-verify-208544b-*.py`)** | **Verified on the deployed checkout:** full suite 3,284 passed / 6 skipped / 0 failed (EXITCODE=0, main session); ruff + mypy clean (209 modules); ledger original columns byte-unchanged vs the round-four backup (SHA `e0c2b49a…`) on 13 tables; quarantine/safety/risk/replay-provenance/WATCH/orchestrator/scheduler/`deploy/` files have no diff; `.env`, caps, latch untouched; six services independently read `enabled` via native `launchctl print-disabled`; readiness true; 0 intents, 0 incidents. **N3 VERIFIED** through the real alpaca-py HTTP path (403 wash-trade → proof bound to the exact sent body → preview → audited apply → `abandoned_rejected`, identity/approvals preserved, only its own incident cleared, 0 re-POSTs; 429-then-403 / unknown message / duplicate-id / non-JSON stay gated; tamper, late order, audit failure refuse or roll back). **N4 VERIFIED** (ordinary holding + rejected zero-fill add-on clears via reconcile with holding/fills/protection untouched; 403 add-on while holding clears via the operator command; unknown order / extra qty / changing snapshot / related fill refuse) and — decisive — **the attribution accepts the ACTUAL META and AVGO holdings** in a read-only run on a scratch ledger copy against the live broker. Archived N3/N4 probes remain refused (correct negative controls). N2/D5 unchanged. **No new application defect.** Two conservative proof boundaries recorded: B1 the rejection-message whitelist is exact and unverified against a live Alpaca response — any unreviewed wording reproduces the round-three halt (manual SQL the only exit; message visible in the incident); B2 held-symbol recovery needs complete fresh protection. Deployment-tool limitation recorded: the pinned helper mis-parsed native `enabled/disabled` words; final state independently confirmed, original manifest not to be cited for prior-state preservation. | B1 is CK's call (breadth of accepted messages vs manual-SQL risk); META's natural exit Tue 2026-09-15 is the first live exercise of the exit lifecycle; no edit needed before the first live entry. |
| **2026-09-13 (night), CODEX ROUND-THREE REPAIR `8c23a53` DEPLOYED BY CK — closes Claude's N1/N2 from round two; 6 commits, 16 files. Adds durable prepared→submitting dispatch claim + narrow real-transport no-send proof (`AlpacaSubmissionNotSent`, `broker/alpaca_client.py`), operator `entry_intent_resolve` (preview default, audited apply; `execution/entry_intent_resolution.py`), terminal-zero (rejected/cancelled/expired, zero fill, no children) recovery via normal reconciliation, and bounded 10 s monitor-ownership wait with approval recorded only at final submission (`orchestrator._execute_owned`, `approval.consider(record=False)`). Claude's verification: `docs/research/delivery-history/claude-verification-of-codex-round3-2026-09-13.md` (+ `claude-verify-8c23a53-*.py`, 15 probes)** | **Verified on the deployed checkout:** full suite 3,148 passed / 6 skipped / 0 failed (EXITCODE=0, main session); ruff + mypy clean (207 modules); ledger original columns byte-unchanged vs the round-three backup (SHA `9b2f5985…`) on 12 tables; quarantine/safety/risk-engine/replay-provenance/WATCH/research-inbox/`deploy/` files have no diff; `.env`, both approval caps, latch, six services (plists match repo) untouched; readiness true, 0 pending intents, 0 incidents. **N1 VERIFIED** with the real alpaca-py transport (socket refused → proof → preview → audited apply → gate released, identity preserved, 0 re-POSTs; generic ConnectionError stays ambiguous by design; crash-before-claim provable, after-claim not; abandonment revokes a paused sender; audit failure rolls back). **Terminal-zero VERIFIED** (matching rejected parent without children recovers once; mismatched limit/partial/active/child-fill stay closed). **N2 VERIFIED** (4 s hold → one submission + one receipt; timeout → pending, no receipt, no cap use, fresh retry works once; entry-lock contention defers). **D5 unchanged.** **Two remaining defects, not fixed:** N3 HIGH — a definitive synchronous broker rejection (HTTP 4xx `APIError`, order never created; e.g. Alpaca 403 wash-trade when adding to a held symbol whose take-profit leg is open — reachable, cf. XLK `prop_768a75bce2d2` proposed while held) is classified 'uncertain' → 404 forever → gate closed and `entry_intent_resolve` refuses (no transport proof) — the N1 class on the most likely real path; N4 MEDIUM — terminal-zero recovery is impossible for a held symbol because the held position/its protective leg count as contradictory exposure, while the operator command defers back to reconciliation (deadlock). | N3 before the first live entry (broker-confirmed-rejection proof released through the same audited command); N4 with it; META's natural exit Tue 2026-09-15 remains the first live exercise. |
| **2026-09-13 (evening), CODEX ROUND-TWO REPAIR `742312f` DEPLOYED BY CK — incorporates Claude's D1–D6 review (`1a16f03`); 15 commits, 38 files. Adds durable entry intents (`execution/entry_submission.py`), bounded post-cancel verification, transition-only incident paging, partial-fill recovery, process-isolated monitor/research/health launchd workers (`scheduler/worker.py`, `ownership.py`, `monitor_health.py`, `monitor_notifications.py`; six services now), bounded broker HTTP timeouts, and the WATCH-1 measurement-only diagnostic (`research/watch_advisory.py`). Claude's verification: `docs/research/delivery-history/claude-verification-of-codex-round2-2026-09-13.md` (+ three `claude-verify-742312f-*.py` probe files)** | **D1–D6 status on the deployed tree, each re-run from its ORIGINAL trigger:** D1 FIXED with provenance preserved (legacy pending replays continue; `replay_method_version` stays NULL; excluded from the prospective cohort — the version-stamp backfill was correctly NOT applied and is not needed); D2 FIXED (working partial → cancel/close residual; terminal partial → re-protect; fill during cancel shrinks the intent; no oversell; restart-safe); D3 FIXED-bounded (5 reads × 0.5 s; short `pending_cancel` closes in the same pass; persistent one is a single CRITICAL); D4 FIXED (one page per episode, every pass still audited, watchdog interleave handled); D5 UNCHANGED as instructed (rejection kept, no downsizing); D6 FIXED (`time_exits_errors` + persisted `error_count`). The five round-one probes that pinned the broken behaviour now fail in the direction of the fix. **Verified on the deployed checkout:** full suite 3,063 passed / 6 skipped / 0 failed (EXITCODE=0, main session); ruff + mypy clean (206 modules); ledger original columns byte-unchanged vs the round-two backup (SHA `eedc5caf…`); quarantine/safety/risk-engine/research-inbox files have no diff; `.env` and latch untouched; `EntrySubmission.validate()` passes against the live META/AVGO bracket shapes; dedicated monitor observed completing in ~4 s while the 14.5-min outcomes job ran concurrently. **Two new defects, not fixed (coordinate with Codex):** N1 MEDIUM — a POST that never reached the broker (connection refused / crash before POST) leaves the entry intent `unknown` forever: all new entries halted, `protection_resolve` does not lift it, no CLI exit (only manual SQL); N2 LOW — an entry colliding with the ~4 s monitor pass is BLOCKED permanently rather than deferred to the next tick. | N1 before the first live entry (operator `entry_intent_resolve` requiring a fresh 404 + no exposure); N2 when convenient; META's natural exit Tue 2026-09-15 is the first live exercise of D2–D4/D6. |
| **2026-09-13, CODEX REPAIR `cd1cb2c` DEPLOYED BY CK OUTSIDE THE STANDING CEREMONY — 20 commits, 72 files (+4,464/−1,174): time-exit lifecycle rewritten into `execution/time_exit_lifecycle.py` + `ledger_ops.py` + `protection_contract.py`; fresh-account entry gate `risk/account_exposure.py`; ALL 15 preregistrations quarantined by code (`stats/research_validity.py`, no allow flag — incl. hold10 `prereg_35bbce762e7f`, both Sept-14 shadow preregs, SETUP-1 v2 pair); `replay_recompute --apply` retired; replay maturity rule `bracket_maturity_v2`; 1,065 inert sidecar corrections. Claude's after-the-fact blind audit: `docs/research/delivery-history/claude-review-of-codex-repair-2026-09-13.md` (+ two probe files beside it)** | **Why this row exists:** the spec → build → dual-blind-audit → operator-merge ceremony was bypassed by operator decision; the record must say so, and say what the audit found. **Verified on the deployed checkout:** full suite 2,857 passed / 6 skipped / 0 failed (EXITCODE=0, main session); ruff + mypy clean; ledger original columns byte-unchanged vs Codex's pre-deploy backup (SHA `f8007aed…`) on every evidence table; research-inbox boundary, research-contract quarantine, `SHADOW_LABEL_SUSPENDED` latch, `.env` (mtime 09-04) and the 5-slot / 1 % / 3 % limits all preserved (limit *semantics* tightened: live equity sizes trades, daily-loss gate is mark-to-market, qty mismatch now blocks entries); kill switch = block entries / allow verified reduce+re-protect, per CK's 09-04 ruling. **Six defects reproduced on the repo's own offline fakes, none fixed (edits await instruction, to be coordinated against `cd1cb2c`):** D1 HIGH research — `update_pending_outcomes` never stamps `replay_method_version`, so every pre-deploy row whose 5-day family completes before its 10-day replay matures is dropped from the selector forever (2,055 legacy rows exposed, decisions 08-31→09-11 = the hold10 accrual window; 35 already on the path; first stranding on the next outcomes pass that completes a 5-day family). D2 HIGH execution — `advance()` returns `stale_view` for ANY protective leg with `filled_qty>0`: a partially-filled take-profit defeats the time exit indefinitely, and a partial-fill-then-cancel residual is never re-protected or exited (naked, incident only). D3 MEDIUM — single immediate post-cancel re-read: `pending_cancel` → CRITICAL page + stop already cancelled for one monitor interval (15 min); expect this on META's first natural exit **Tue 2026-09-15 ≈21:30 SGT** (AVGO 09-22). D4 MEDIUM — lifecycle `incident()` pushes + logs CRITICAL on every 15-min pass 24/7 while a state is stuck (AAPL-style night ≈64 pages). D5 LOW — fresh-limit re-check rejects instead of downsizing when equity drifts between sizing and submission (silent WARNING; material only under manual approval). D6 LOW — CRITICAL lifecycle outcomes are returned under `time_exits_deferred`, `time_exits_errors` stays empty. Live read-only broker check also recorded: Alpaca `status=open,nested=true` lists bracket take-profit legs as TOP-LEVEL orders and omits `held` stops — the deployed code copes via allowed-ids; the fake never exercises this shape. | D1 before Monday's outcomes job; D2–D4 before or after META's Tuesday exit (CK's call — D3 is safe, just noisy); D5 needs a ruling; successor research contract is CK's decision — until then the pre-registered evidence program is paused, not merely repaired. |
| **2026-09-10, H-AI-1 READ (pre-registered 2026-07-09, `prereg_e4900d5ee489`, due 2026-09-07): FLOORS MET, RESULT **INCONCLUSIVE** — and the study was structurally UNABLE to answer its own question** | The claim: *"AI adds >= +0.05R mean paired ai_delta_r over threshold_v1 on proposed candidates."* First baseline analysis in this project's life to reach its floor and produce a real interval. **Floors cleared:** 36 day-blocks vs the 30 required, 54.0-day span vs 28.0, 950 paired rows per arm. **Result:** `threshold_v1` mean **−0.0177**, 90% BCa CI **[−0.1037, +0.0666]**; `propose_all_v1` mean **+0.0318**, CI **[−0.0223, +0.0954]**. **The verdict is INCONCLUSIVE, and the precise reason matters more than the numbers:** both intervals contain **zero AND the +0.05 target**. The data is simultaneously consistent with the AI adding nothing, adding the claimed amount, and doing harm. It is NOT a refutation — writing "the AI adds no value" would misstate this result. **THE REAL FINDING — the floor measured the wrong thing.** `FLOOR_DAY_BLOCKS=30` / `FLOOR_SPAN_DAYS=28` were set as accumulation proxies, never derived from the precision needed to detect a +0.05R effect. Observed CI half-widths are 0.085 (threshold) and 0.059 (propose_all); resolving 0.05 needs a half-width below it, i.e. roughly **104 day-blocks for the threshold arm** and ~50 for propose_all, against the 36 in hand. **The experiment was underpowered by ~3x at the exact moment it was declared ready to read.** At current accrual (~36 blocks per 54 days) the threshold arm needs ~5 more months. **Caveats that make the true picture worse, not better:** every ΔR here is a GROSS, GAP-FREE CEILING — replay idealises fills at the exact level with no slippage and no gap risk, while live stops have filled at −1.15R to −2.05R against replay's assumed −1.0R, so realised added-R is below these figures. This read also sits on the AILEG-1 recompute applied hours earlier (§9 2026-09-04), whose own row records that the operator had seen post-fix numbers before ruling. | **Do NOT re-read this hypothesis to get a better answer** — it is a one-shot and it has been read. A sharper test is a NEW pre-registration, and this time the floor must be derived from a POWER CALCULATION against the target effect, not from day-block and span convenience. That correction applies to every floor now standing: the same proxy-floor error is presumably in all of them (the hold10 arm `prereg_35bbce762e7f`, due 2026-10-05, currently sits at 15 blocks / 25.0d and will hit the same wall). Two structural notes for whoever reads next: (1) H-AI-1 carries `metric_fn_name = NULL`, so `hypothesis_resolve` skips it BY DESIGN and nothing will ever surface this result automatically — it must be read via `baseline_report`, and it went 3 days past its date unnoticed for exactly that reason; (2) `hypothesis_proposals.analysis_not_before` for H-AI-1 says 2026-10-08 while its prereg says 2026-09-07 — pre-existing drift, flagged by the 2026-08-13 review, still unfixed and now demonstrably capable of hiding a due date. |
| **2026-09-04, AILEG-1 RECOMPUTE APPLIED to ~1,523 historical replay rows (operator decision, CK) — written BEFORE the apply, deliberately** | The AI leg replayed a hardcoded 5-day bracket while the baseline leg used each row's own `max_holding_days`, so H-AI-1's paired metric was comparing different horizons. AILEG-1 (merged `efd23ff`) fixed it for NEW rows and shipped the repair for old ones behind an explicit `--apply`. **Dry-run measured before any write:** AI leg 647 eligible / **284 values change**, mean `replay_r` 0.0028 → 0.0265; baseline leg 876 eligible / **728 change**, mean −0.0264 → −0.0371. (Note the baseline count is far higher than the ~0/135 the builder measured for `threshold_v1` alone — that earlier figure covered one arm; this covers all arms including `propose_all_v1` and the hold10 rows, whose `or 5` fallback WAS firing.) **Legitimacy rests on determinism, not on the direction:** `replay_r` is a pure function of (levels, bars, window) and all three are held, so recomputation is a repair that returns the same answer every time and cannot be steered by knowing the result. **Recorded limitation, stated because it is real:** the operator had ALREADY SEEN the post-fix numbers when ruling, because the coordinator fetched the dry-run to inform the decision — a sequencing error by the coordinator, not the operator. The ruling therefore rests on the stated principle (a 5-day-vs-3-day comparison does not measure what H-AI-1 claims, whichever way the correction moves it) and NOT on the observed improvement. A future reader should weigh it accordingly. Pre-apply snapshot kept at `/tmp/pre_recompute_backup.db`. | H-AI-1's analysis (`prereg_e4900d5ee489`) is due **2026-09-07**, three days out — this repair is what lets it read one coherent instrument instead of two rulers. The hold10 arm (`prereg_35bbce762e7f`, 2026-10-05) benefits identically. Any FUTURE change to a replay window is a new pre-registration, never an in-place edit — same law as the baseline arms. The `replay_window_days` column now stamps every row, so "which horizon produced this number" is answerable from the data rather than inferred from a commit date. |
| **2026-08-28, TIME-2 MERGED DARK @ `0a5a288` — `max_holding_days` can finally close a live position (operator-instructed merge, CK)** | Completes TIME-1 part 3. Until now the window has closed **zero** positions in the system's history: `PositionManager` skips broker-managed positions (it must never fight the OCO) and an Alpaca bracket has a stop leg and a target leg but **no time leg**, so the clock was nobody's job. Enforcement lives in `OrderManager`, which holds ENTRY-TTL-1's narrow broker exemption; `PositionManager` still contains none of the three banned broker strings, and neither ratchet test was modified. **Operator ruling (CK):** enforcement uses each position's **OWN stamped `max_holding_days`** — the evaluator's per-trade 1–10 choice under prompt v4 (live: XLV=10, PLTR=5, MU=5) — never a forced constant; a legacy row stamped 3 exits at 3. Verified 9/9 including weekends and an observed market holiday, using the *same* helper objects `_check_exit` uses (identity-asserted, so the arithmetic cannot drift into a second definition). **Sequence:** `list_positions()` precondition → re-read legs → cancel both → **VERIFY** re-read → close → record via the shared exit path. Every failure leaves the position open and protected; an unverified cancel never closes, because a live leg plus a market close is how a long becomes a naked short. **What the ceremony caught, all invisible to a green suite:** round 1 REQUEST-CHANGES on two BLOCKERs — a retry after re-protect ORPHANED the replaced OCO (resting stop+limit with no position behind them), and the recovery path submitted an **unhedged OCO onto a symbol the broker was already flat in** (an opening order, not protection); round 2 found a third instance of the same shape reached through a **local DB write failure** rather than a broker one. **All three traced to ONE omitted spec line** — "the broker still reports the position open this pass" — the only staleness guard inspected the parent order's legs, which cannot see a position closed by any other route. Also fixed: a partial liquidation recorded as a full close leaving the residue naked *and invisible* to the watchdog; a kill-switch bypass on the protective re-submit; a monitor-job docstring still asserting a law the code had stopped obeying; and "never raises" being false, where one position's failure aborted the whole pass. | **DARK: `TIME_EXIT_ENFORCEMENT_ENABLED=false`**, flag-off proven byte-identical to base (matching state AND broker-call-sequence hashes, zero broker calls). **DO NOT ARM until the kill-switch ruling is recorded.** With the switch ENGAGED, enforcement still cancels a filled position's protection and liquidates at market; only the protective re-submit is blocked. Auditor's read, which the strategist shares: the exposure-reducing argument that carries ENTRY-TTL-1's cancel does NOT transfer — that cancels an *unfilled* order which cannot move the book, whereas this cancels a *filled* position's protection and then sells, with a real if brief unprotected interval, at precisely the moment an operator has signalled they do not trust the system to trade. **Recommendation: gate it**; if the ruling is to leave it ungated, that belongs in the Never-List explicitly. Accepted boundary: a failed OCO-id persist opens a BLOCKING critical incident carrying the abandoned order id for manual cleanup — it does not auto-cancel that orphan on a later pass. Spec obligation 8 (stale-data refusal) formally WITHDRAWN in the spec's STATUS CORRECTION: a time exit is a calendar-conditional market liquidation that reads no price, so there is nothing to guard; zero market-data coupling is the honest substitute proof. First position enforcement would ever touch: XLV (167 sh, stamped 10, opened 2026-08-21), due ~2026-09-04. |
| **2026-08-25, AUTO-APPROVAL ARMED across ALL scan windows (operator decision, CK): `APPROVAL_MODE=auto` + `REQUIRE_MANUAL_APPROVAL=false` + `MAX_AUTO_APPROVALS_PER_DAY` 1 → 5** | Ruled while still PAPER, deliberately. `effective_approval_mode` requires BOTH flags — setting only one silently keeps manual mode, so both moved together. **The cap had to move too, and this is the part that would have silently defeated the instruction:** at `MAX_AUTO_APPROVALS_PER_DAY=1` only the FIRST proposal of the day could auto-approve, so two of the three `SCHEDULER_SCAN_WINDOWS` would still have queued for a human. Raised to **5 = `MAX_OPEN_POSITIONS`**, chosen so the cap can at most fill the book once per day: still a runaway fuse, never a target. **Auto skips NO gate.** `approval.py::consider` enforces the identical stack either way — risk gate, freshness gate, day-trade-experiment bar, and margin bar all still deny, and a denial is recorded with its reason code exactly as before; auto removes the human click, nothing else. Money locks verified unchanged after the edit: `mode=paper`, `allow_real_orders=False`, `real_trading_enabled='false'`, base url pinned to `paper-api.alpaca.markets`, and `alphaos status` reports `real_money_trading: "unreachable"`. Risk envelope unchanged (5 slots × 1% risk, 3% daily loss). Prior behavior for reference: the `UNATTENDED_APPROVE_WINDOWS=15:45-16:00` second door already auto-approved the close window under its own cap of 1; that door is now redundant but harmless (the two caps intersect, never add). | Revert = set `APPROVAL_MODE=manual` OR `REQUIRE_MANUAL_APPROVAL=true` (either alone is sufficient — the AND is the safety property). **Watch for:** proposal→fill latency collapsing to near zero, so a bad evaluation now reaches the broker without a human pause; the day's first 5 qualifying proposals filling the book faster than outcomes resolve; and — because TIME-1 part 3 is still unbuilt — nothing closes a position on its clock, so a faster-filling book raises the number of positions that can outlive their window with only an alert. Re-examine the cap if fills routinely reach 5/day, which would mean the fuse is being sized by routine usage rather than bounding a runaway. |
| **2026-08-17, POST-REVIEW REMEDIATION MERGED (operator-instructed, CK): PRE-1 + TIME-1 + VOCAB-1 + GREEN-1 @ `f5fa25b` / `3faf5a7`, plus a post-merge integration fix @ `0f959c6`** | Items 2–5 of the seven-lens review's action list (item 1, OpenAI credits, was operator-restored and verified live 2026-08-13). Ceremony: 2 Sonnet builds + 3 blind Opus audits + 4 fix rounds. **What the audits caught, each of which would have RE-CREATED P0-A's desensitization failure:** (a) the new preflight passed `max_tokens` to a gpt-5.x model, which rejects it — it would have paged high-priority **every day on a healthy provider**; this repo had already learned that exact lesson twice, with the fix written in comments in two other modules; (b) `ALPHAOS_MODE=paper` with a blank `OPENAI_API_KEY` silently degrades the evaluator to MOCK, and **both** new instruments graded that healthy — the ticket's own thesis turned against it; (c) the starvation guard added to fix "an instrument that measures only rows that exist cannot see the absence of rows" itself false-paged **every Monday** (the digest runs 18:00 SGT = 06:00 ET, so Monday's trailing-24h window contains no US session while `is_trading_day` says True) — the same defect shape the same ticket had already fixed once in the preflight, re-introduced one function over by inventing a wall-clock proxy instead of reading the existing session source of truth. **Post-merge on main caught a fourth, integration-only defect invisible to BOTH branches:** Group B's new `.env`-divergence diagnostic printed to **stdout**, and `deploy/backup_ledger.sh` parses the stdout of a `load_settings()` probe POSITIONALLY (`sed -n '1p'` → `BACKUP2_METHOD`) — so an UNCONFIGURED offsite backup read as "configured but unencrypted" and the nightly backup would have fired a false alert every night while the genuine `NOT ARMED` warning vanished. Green in both worktrees because a worktree has no `.env` at all; it required a real `.env` to exist, and Group B's own `.env.example` additions are what created the divergence. Fixed to stderr with a revert-proofed regression test pinning the contract the shell script depends on. **Delivered:** provider-health rung (replaying the REAL August rows: would have paged 2026-08-08, five days before discovery), the once-daily preflight self-test (§5's PREFLIGHT-1, specced 2026-07-12), honest `time_stop_status` + a Needs-you line for past-window positions (always on), the VOCAB-1 pairing fix recovering ~1,126 paired observations, `main` greened, and CI collecting a suite for the first time since 2026-07-12 — plus a clock-shift detector that immediately found four further latent date-rot bugs. | **NOT delivered, deliberately:** TIME-1 part 3, broker-side time-exit enforcement — `PositionManager` is architecturally barred from calling the broker, so the flag (renamed `TIME_EXIT_BREACH_ALERT_ENABLED`, default off, because a flag must not claim a power it lacks) detects and alerts, never closes. Real enforcement needs an `OrderManager`-routed follow-up ticket. Round 3 of Group B was self-verified by the coordinator (targeted tests + an independent revert-proof) rather than independently audited — a proportionality call on a detect-only visibility feature, recorded so no one assumes full independent coverage. Two judgment calls made without escalation, both reversible: `.env.example` reverted to an offline-bootable `mock`/`simulated_internal` default (a template must `cp` and boot with zero credentials, and a safety switch's documented default must not drift toward live), and the preflight's daily probe stays CHECKED against rather than COUNTED toward the cost cap (counting it would mean writing a synthetic row into the very evaluations table the pre-registrations read — polluting evidence to fix a ~1% accounting gap). |
| **2026-08-14, BASELINE PAIRING POPULATION FROZEN at `outcome_status='complete'` — mandatory record of a mid-flight instrument repair (VOCAB-1, both Group A auditors' merge condition)** | **What was broken:** `reports/baseline_report.py` and `reports/regime_arming_scorer.py` filtered `outcome_status='resolved'`, a literal the writer NEVER emits (real vocabulary: pending/partial/complete/unavailable). So from **2026-07-09 (BASELINE v1 arms registered) to 2026-08-14** the paired population was **exactly 0** while the digest printed `n_shadow_resolved=1370` — an instrument reading empty and reporting healthy for 35 days. Six test fixtures wrote the phantom literal, which is why ~2,500 green tests never caught it. **State at the moment of repair** (auditor-measured on a `.backup` copy, so a future reader can distinguish *evidence accrued* from *evidence became visible*): `threshold_v1` goes 0 → **563 paired rows / 20 day-blocks / 27.0 span-days**; both arms pooled 0 → **1,126**. Floors are `FLOOR_DAY_BLOCKS=30` AND `FLOOR_SPAN_DAYS=28.0`, so the report still prints `below_sample_floor` today — H-AI-1 (`prereg_e4900d5ee489`, `analysis_not_before` **2026-09-07**) moves from *structurally unevaluable* to *evaluable* purely because of this commit. **THE RULING (frozen here, before any result is visible):** the pairing population is **`outcome_status='complete'` ONLY; `partial` is deliberately EXCLUDED** — partial rows carry a truncated mark-to-market `replay_r` that a later pass overwrites, so pairing on them would freeze a value that changes under the analyst's feet. This is not cosmetic: `'complete'` vs `'complete'+'partial'` moves span **27.0 → 28.0, i.e. across the 28.0 floor**, and day-blocks 20 → 21. That degree of freedom is now pinned by an executable test (`test_build_baseline_report_never_pairs_a_partial_outcome_row` + the regime twin; auditor mutated both call sites to `IN ('complete','partial')` and confirmed red). **No HARKing risk:** n was literally 0, so no one could have seen a result and chosen a filter to suit it — and this row is written before the floors are met. Survivorship cleared by probe: the completeness gate is `bars_used >= 5`, a pure bar-count condition orthogonal to outcome, so fast winners and slow losers are censored identically; and `replay_r` is frozen once a row reaches `complete` (the 10d family pass writes only 10d columns), which is the one-shot stability a pre-registered metric requires. | Any future change to this filter is a NEW pre-registration, never an edit — same law as the baseline arms themselves. Two related items were found by the same audit and are explicitly NOT fixed here, each needing its own ticket: (1) **the AI leg and baseline leg replay DIFFERENT windows** — AI always 5 days (`outcomes_engine` default, `max_days` never passed) vs baseline using each row's own `max_holding_days` (3 for most rows); measured `threshold_v1` mean ΔR is **+0.0461 matched vs −0.1219 mismatched, pooling to +0.0163** against a **+0.05R** target, so this materially decides what 2026-09-07 can conclude — **operator ruling required BEFORE that date**; (2) `regime_arming_scorer` still returns 0 rows in production because `regime_days` is empty (all 780 `candidate_packets.regime` NULL) — a second silent-zero instrument of the same class, convergent with the seven-lens trader finding. Also unfixed and known: readers with NO status filter at all (`cards/scoreboard.py` → promotion/demotion, `hypotheses/queries.py`) consume censored `partial` rows (20/620 = 3.2% today). |
| **2026-08-13, SEVEN-LENS STRATEGIC REVIEW (founder/PM · quant researcher · quant trader · software eng · ML eng · infra/DevOps · CRO — independent, blind, probe-based). FOUR CONVERGENT P0s. The system has produced NOTHING since 2026-08-07 and every health signal read green.** | **P0-A — THE OPENAI ACCOUNT HAS NO CREDITS since 2026-08-07T23:40 SGT** (`429 insufficient_quota`, still firing 2026-08-13; found independently by the founder, infra and ML lenses). Verified: every `openai_evaluations` row since 08-08 has `prompt_hash IS NULL` (0 real calls), **0 proposals in 6 days**, and `candidate_outcomes.replay_r` accrual is **0 since 08-07** — the evidence stream is dead, not just the trading. Nothing paged because four guards each pass it through: the self-halt fuse counts `job_runs.status='failed'` (scans return `completed` — the failure is caught and converted to a rejection), the dead-man heartbeat only asks "how old is the last completed job", the cost cap counts *successful* calls, and `_one_action`'s ladder has no rung for provider health. **This is the second instance of the identical class** — the same "Nothing needs you" headline hid silent backup failures 2026-07-12→16, fixed then by adding one rung for one subsystem instead of treating it as a class. PREFLIGHT-1 (§5, tagged "small", written 2026-07-12) is the unbuilt item that would have caught it. **P0-B — `max_holding_days` HAS NEVER BEEN ENFORCED ON A LIVE POSITION** (trader + CRO lenses, independently probe-proven): `position_manager` skips `_check_exit` entirely for `execution_source='alpaca_paper'` (all 7 positions ever), and an Alpaca bracket OCO has a stop leg and a target leg but **no time leg**. `time_expiry` exits in production history: **0**. AMD and AVGO are open now at 7 trading days against a stamped 3-day window, while `monitoring_snapshots` records `time_stop_status='active'` on every tick. **HOLD-2 therefore moved a number that governs the prompt, the earnings window and the replay window — but no live exit.** Root cause of the miss: `.env.example` still says `EXECUTION_PROVIDER=simulated_internal`; the spec reasoned against a fictional deployment. **P0-C — BASELINE's paired evidence has been structurally EMPTY for 35 days** (quant lens): `baseline_report.py:186` and `regime_arming_scorer.py:212` filter `outcome_status='resolved'`, a literal **production never writes** (real vocabulary: complete/partial/pending/unavailable — verified 0 rows vs 10,509 `complete`). `n_paired_total = 0` while the digest prints `n_shadow_resolved = 1370`. Six test fixtures insert the phantom literal, which is why the suite never caught it. ~1,126 pairable observations discarded; H-AI-1 (analysis 2026-09-07) currently has zero. **P0-D — `main` HAS BEEN RED SINCE 2026-08-08 AND CI HAS BEEN DARK SINCE 2026-07-12** (SWE lens, reproduced): two §H.1 date-rot tests (`test_canary.py`, `test_eval.py`) seeded at a hardcoded `2026-07-09` fell outside the 30-day cost-cap window on 08-08 — deterministic, permanent, confirmed by clock-shift bisect. Separately `ci.yml` installs `.[test]` but the API tests import `fastapi` (in the `api` extra), so **collection aborts and the whole suite never runs** in CI; `ruff` (2 F401) and `mypy` (5 errors, 4 from HOLD-2) are also red. The last recorded green — HOLD-2's pre-merge run — was 2026-08-07, the day before the rot boundary. | **Operator-only first action: add OpenAI credits.** Nothing else on this list matters until real evaluations resume — and every day of delay is permanently lost `replay_r` span for four hypotheses (rejected rows since 08-10 carry no `would_be_entry`/`would_be_stop`, so those days can never be back-filled). Then, in order: (1) PREFLIGHT-1 + a provider-health rung in `_one_action` — the class fix, not another per-subsystem patch; (2) rule on P0-B (enforce the time stop on the broker path, or strike the claim from the card and stop reporting `time_stop_status='active'`) — CRO's same-day stopgap is a `## Needs you` line when `trading_days_held >= max_holding_days`; (3) the one-word P0-C fix + purge the phantom literal from fixtures + an AST vocabulary test; (4) fix the two rotted tests and repair CI. **Contamination ruling needed BEFORE 2026-09-07:** 6 days of `label_source='fail_safe'` rejections sit in the prereg populations as if they were model judgments — decide the exclusion NOW, while the result is unknown, or it is peeking. Also void: all live v4 evidence (the cutover landed the same day the credits ran out, so v4 has never made a real call) and the 2026-08-09 canary TIER_1 (total_tokens=0 — a billing artifact, not drift; it now holds the suspend latch until 08-23, so the clear task was moved 08-17 → 08-24 with that context written in). Full lens reports are in this session's transcript; convergent findings are marked as such. |
| **2026-08-07, EXP-1 suspend clear DEFERRED to 2026-08-17 (operator instruction executed via scheduled task; timing nuance discovered, probe-proven)** | CK instructed the D2 one-time clear of `data/SHADOW_LABEL_SUSPENDED` today. HELD after a live probe: `check_auto_suspend` re-scans `canary_runs` every tick with NO memory of clears, and the legacy row `canaryrun_f607c73a2589` stays inside the 14-day window until **2026-08-16 ~10:06 SGT** — clearing before then re-latches AND RE-PAGES on the next market-hours tick (probe returned `True [legacy-conservative]` against the live DB at clear-time). The D2/EXP-1 rows' "one manual clear" is therefore correct ONLY after age-out; a clear before it buys ~one tick of labels per page. Nuance not spotted at ruling time — appended here rather than rewriting those rows. Scheduled task `clear-shadow-label-suspend` fires 2026-08-17 09:30 SGT: probes first (stop-and-report if ANY row still latches — a non-legacy run_id at that point is a REAL event per the standing rule), then deletes the file, re-probes, reports. Deterministic shadow CAPTURE continues throughout the suspension (only AI labels pause); the lost label days 08-06→08-17 shift SETUP-1's evidence accrual, `analysis_not_before` 2026-10-15 unchanged. Second scheduled task `hgen-rerun-after-aug21-resolutions` (2026-08-21 10:00 SGT): after H-TQS-1/H-CAT-1/H-INT-1/H-POL-1 resolve, summarize verdicts, one bounded `hypothesis_generate` run, strategist assessment of drafts (claim-metric semantic fit, floors, epoch confounds), then WAIT for CK's accept/reject. | If a future SUSP-2-style ticket ever adds latch memory ("don't re-latch a row the operator already cleared through"), weigh it against D2's no-silent-erasure principle — an acknowledged-row marker is a record, not an erasure, but it is also a disarm mechanism of exactly the kind TRIP-1 refuses; the honest default remains age-out. Both scheduled tasks run only while the desktop app is open — if the machine/app is down at fire time they run on next launch. |
| **2026-08-07, H-WIN-1 FIRST-EVER REGISTRY RESOLUTION (verdict: inconclusive) → G1 OPENED → HGEN-1 ARMED (operator decision, CK) + first real generation run** | The notification CK received was `hypothesis_resolve` resolving **H-WIN-1** (morning-vs-afternoon rel_volume performance difference, PR12 seed, Class A) exactly on its own `analysis_not_before` (2026-08-07): **verdict `inconclusive`, q=0.118** — "does not meet the rejection or discovery bar" — the registry's FIRST resolution ever, on schedule. Its designed consequence: HGEN-1's gate G1 ("no LLM generation until ≥1 hypothesis has resolved with a verdict", built 2026-07-11, inert-by-data for 27 days) now PASSES. On CK's instruction the LLM hypothesis generator was armed (`HYPOTHESIS_GEN_SHADOW_ENABLED=true`, dated comment; recurring generation stays unbuilt/inert; daily sub-cap 5 calls nested in the 5000/30d pool; drafts-only — nothing self-registers, unreviewed-draft ceiling 10) and the **first real generation ran**: 3 candidates generated, 1 auto-rejected by the dedupe layer (metric+direction match against H-TQS-1 — the quarantine machinery catching a real duplicate on its first outing), **2 drafts now quarantined awaiting operator review**: `hdraft_7c7e7ae2a16e` (PER candidates show positive polarity-metric association vs Catalyst Momentum, Class B) and `hdraft_221bff26dbea` (card v3 produces lower rejection-metric values than v1, Class B/C — note the generator already reasons about TODAY's card v3). | Review flow (operator-only authorship): `hypothesis_drafts` (read), then `hypothesis_accept <draft_id> --decided-by CK` or `hypothesis_reject <draft_id> --decided-by CK --reason "..."`. H-WIN-1 itself: inconclusive is a terminal verdict for this registration — a sharper re-test would be a NEW pre-registration; 7 seeds remain testing. Watch the unreviewed-draft ceiling: at 10 unreviewed, generation hard-blocks by design. |
| **2026-08-07, HOLD-2 CUTOVER EXECUTED (operator decision, CK): `OPENAI_PROMPT_VERSION=v4` + `ACTIVE_CARD_ID=catalyst_momentum_v3` in ONE `.env` edit; `baseline_register_hold10` REGISTERED (`prereg_35bbce762e7f`)** | Ruled with the proof gate's Q1 recorded as UNMEASURABLE (see the gate row below) — the operator accepted that the extension's evidence base is HOLD-1's pre-registered shadow measurement, and the gate's safety half (Q0/Q2/Q3/Q4) passed clean. Verified live post-edit: settings load `v4`/`catalyst_momentum_v3`, `get_default_card` resolves card v3 (mhd=10), rendered system prompt reads **"swing horizon 1-10 trading days"** — interpolated from the card, no hardcoded horizon anywhere in the live path. From the next scan: proposals stamp card v3, the evaluator may choose 1–10 trading days (enforced 1..10 by the v4 validator with integer write-back), time-exit enforces the AI's chosen value in TRADING days, candidate-stage earnings window looks 10 days out. BASELINE v1 arms remain pinned at 3 (2026-09-07 prereg untouched); hold10 arm accrues since merge, its claim now formally registered: "AI adds >= +0.05R mean paired ai_delta_r over threshold_v1_hold10 on proposed candidates", floor n=30/span 28d, `analysis_not_before` **2026-10-05**. Prompt v3 becomes a frozen replay control arm (golden test armed since the merge). Expected next-startup artifacts, NOT faults: one new `config_versions` row (both axes moved), card v3's first nonzero scoreboard eligibility. | Post-v3-era outcomes are the arena where "geometry reachable" either becomes "expectancy improved" or doesn't — segmented by card version, readable via per-card ΔR attribution; no analysis before the floors. Revert = the same one-edit pair back to `v3`/`catalyst_momentum_v2`, an operator decision with its own row. Watch for: earnings-flagged candidate share rising (expected, conservative direction), slower closed-observation turnover on the 5-slot book (accepted in D1). |
| **2026-08-07, HOLD-2 §3.5 PROOF GATE RUN `abrun_c601557c62b9` — safety half PASSED; primary question Q1 UNMEASURABLE (corpus decay); cutover decision pending with CK** | 2-arm frozen-corpus replay, luna:v3 vs luna:v4, `ACTIVE_CARD_ID=catalyst_momentum_v3` process-override (recorded in run metadata — the provenance field working as built). **Q0 PASS**: v3 control arm 3/53/4 (propose/reject/watch) vs anchor `abrun_3ac89bac0ca5` 3/52/5 — reproduces within replay noise. **Q4 PASS**: 0 corpus errors, 120/120 rows, 0 RR_FLOOR/NO_ATR downgrades either arm. **Q2**: v4 propose 2/60 vs v3 3/60 — reported, not targeted. **Q3 PASS (anti-coaching)**: 7 flips, NONE coached — no flip cites the longer horizon, no generic-optimism flip; the single reject→propose (NFLX) is timestamp-noise swapping sides (v3 rejected it as unverifiable; v4's rationale is a standalone 1.29R setup case). **Q1 UNMEASURABLE, honestly**: horizon-reachability rejections = 0 in BOTH arms (the lone regex hit is "5.48% advance", a price move, not target arithmetic; all "10-day" mentions in both arms are the price-structure lookback phrase). The motivating rejection mode did not fail to drop — it is ABSENT from replay, masked by **timestamp-conflict rejections in 45/60 packets** (17 in both arms): the corpus's frozen July quotes now conflict visibly with the live-fetched August daily bars that v3/v4's MULTI_DAY_CONTEXT appends, and luna rightly refuses stale-looking data. **The frozen corpus has decayed as an instrument for horizon-behavior questions** — a known INSTR-3-era caveat, now dominant. | The extension's evidence base was never this replay — it is HOLD-1's pre-registered shadow measurement (floor met 2026-08-05). This gate's job was safety (no regression, no coaching, control reproduces): it did that. Recommendation to CK: cut over, recording Q1 as unmeasurable-not-passed; real efficacy evidence accrues LIVE, segmented by card version. Separately: if future prompt gates are to answer behavior questions, the corpus needs a v2 re-freeze (own registration, own decision) — flagged, not urgent. |
| **2026-08-07, HOLD-2 MERGED DARK @ `c34b903` (operator-instructed merge, CK — this merge IS the operator commit of card `catalyst_momentum_v3` per the card law)** | Ceremony: Sonnet build + two blind Opus audits, round 1 both REQUEST-CHANGES **converging on the same BLOCKER** (`selector.py:283` un-threaded `get_default_card` — the S1c-active PRODUCTION stamping path would have split-brained candidates=v2 vs proposals=v3 at cutover, silently poisoning per-card ΔR attribution; the spec's own out-of-scope list caused it, corrected via dated STATUS CORRECTION @ `31dbefe`); fix round `554a48e` (selector threading, hold10 30-day give-up vs the censoring 15, SQL-layer `rule_version` segmentation so hold10 rows cannot dilute the pre-registered v1 report, `MAX_HOLDING_DAYS_OUT_OF_RANGE` reason-code routing, `ACTIVE_CARD_ID` state+field validation gate rejecting the shadow PER card, validator integrality+write-back, candidate-stage earnings window threaded from the active card, hold10 register CLI `baseline_register_hold10` + segmented report); re-audits both **APPROVE-WITH-FINDINGS (merge-ready)** with negative-control probe discipline; round-2 micro-fixup `5cecd9a` (per-scan card-lookup hoist ~75ms/scan, resolver orphan-rule_version WARNING guard, `.env.example` solo-blast-radius accuracy). Full suite green pre-merge (2539/2536/0/3, EXITCODE=0). **Merge is DARK**: unchanged `.env` keeps card v2 + prompt v3 byte-for-byte (audit-proven twice). **Recorded consequences at merge:** (1) one-time `config_hash` shift from the new `active_card_id` snapshot key — pre-HOLD-2 hashes are not byte-comparable (same accepted shift class as INSTR-2's `openai_prompt_version` and the 2026-07-28 removal); (2) baseline rows' write-only `setup_card_id` column now stamps each arm's PINNING card (v1→`catalyst_momentum_v2`, hold10→`catalyst_momentum_v3`) instead of the candidate's card — read by nothing, more correct, but a pre/post meaning change; (3) card v3 gets a daily zero-count scoreboard row; (4) hold10 resolver doubles worst-case daily-bars fetches; (5) hold10 numbers are CLI-only (`baseline_report`) — NOT in the daily digest, deferred as its own decision. **Post-merge catch:** one worktree-shaped test (`test_10_cold_import_fails_loudly...`) asserted the unpinned import resolves OUTSIDE the tree — true in every worktree, structurally false on main; red only on the canonical checkout, fixed `db0bf8c` (skip-with-reason on the editable-install target, armed in worktrees). | NEXT (in order): (1) operator runs the §3.5 proof gate — `luna:v3` vs `luna:v4`, ~120 calls, with `ACTIVE_CARD_ID=catalyst_momentum_v3` as a process-level override on the replay command only; (2) on a reviewed pass, cutover = ONE `.env` edit (`OPENAI_PROMPT_VERSION=v4` + `ACTIVE_CARD_ID=catalyst_momentum_v3`) + §9 row; (3) `baseline_register_hold10` (idempotent, `analysis_not_before` 2026-10-05) + §9 row. hold10 rows accrue from THIS merge either way. A future baseline arm label needs the resolver's arm-sets extended — the orphan WARNING is the tripwire. |
| **2026-08-05, HOLD-2 RULED (operator, CK): live holding window extends 3 → 10 trading days via card `catalyst_momentum_v3` + prompt v4; BASELINE takes the "third option" — v1 arms PINNED at 3, NEW 10-day arm as a fresh pre-registration. Spec: `docs/roadmap/alphaos-hold2-10day-window-spec.md`; build not started** | This closes the question the 2026-07-24 row deferred, on the evidence it demanded: HOLD-1's floor was MET 2026-08-05 (n=57 scoped vs ≥30) and the pre-registered question answered — of setups NOT at the 2.4×ATR target distance by day 5: proposed 1/4 (25%), watch 16/49 (33%), rejected 8/20 (40%) reached it by day 10. CK ruled with the 3.3× extension explicitly acknowledged (the live card value is 3, not the prompt's "1-5"). Investigation found the true blast radius, which is why this is a ticket and not a YAML edit: the evaluator prompt HARD-CODES "1-5" in shared, golden-test-frozen text (the AI cannot choose >5 regardless of any card), so the change ships as **prompt v4 with the horizon INTERPOLATED from the active card** (the INSTR-2 prompt-must-not-lie cure — no hardcoded policy number survives); card selection becomes a validated `.env` axis `ACTIVE_CARD_ID` (default v2 = merge-dark) so cutover is ONE atomic edit of both axes and no state ever exists where card and prompt disagree. **BASELINE ruling rationale:** pinning-only confounds the AI-vs-rules comparison (horizon differs), following-only pools the 2026-09-07 pre-registration across two rulers; the third option protects the existing series AND starts a matched-horizon comparator at ~zero cost (deterministic, no API calls) — sanctioned by the existing "v2+ arms are new pre-registrations" law. Proof gate pre-registered: 2-arm luna:v3 vs luna:v4 replay (~120 calls), Q1 = horizon-citation rejections drop, Q3 = every reject→propose flip must cite a specific newly-reachable target, propose-rate reported never targeted. Honest caveat carried into the card notes: the REJECTED cohort completed most often (40%) — this makes geometry reachable, it does not promise expectancy; that resolves from post-v3 outcomes segmented by card version. | Cutover only after the gate: `OPENAI_PROMPT_VERSION=v4` + `ACTIVE_CARD_ID=catalyst_momentum_v3` in one edit, then register the baseline-10 pre-registration (`analysis_not_before` 2026-10-05). Expect more earnings-flagged candidates (10-day lookahead) and slower observation turnover on the 5-slot book — both accepted in the ruling. The 2026-07-24 row's "likely 8-10 days" landed at 10. |
| **2026-08-05, EXP-1 ARMED — `SHADOW_LABELLING_ENABLED=true` (operator decision, CK)** | The gate SUSP-1 existed to clear (merged `c2807c3`) is clear, so shadow labelling goes live: the AI now labels the ~500-name shadow universe for RESEARCH ONLY. **Creates no orders and no new risk** — shadow-tier candidates are structurally barred from becoming proposals, a guard two independent audits verified including the `_override_open_trade` path. Bounded by its own `SHADOW_AI_CAP_CALLS_PER_30D=500`, separate from the 5000 pool. Armed BEFORE the stale 2026-08-02 canary row ages out (~2026-08-16) deliberately: **expected on the first tick, that row latches the suspend once** (in-window, legacy-shaped) — shadow labelling suspends, pages, and needs ONE manual clear of `data/SHADOW_LABEL_SUSPENDED`. That is D2 working as designed, not a fault, and it doubles as a live end-to-end test of the suspend machinery. Traded against ~11 days of observations that **cannot be back-filled** and feed the pre-registered SETUP-1 analysis (`analysis_not_before` 2026-10-15). | If the suspend re-engages after the manual clear, that is NOT the legacy row — investigate as a real drift or a defect. Once past ~2026-08-16 the legacy arm can no longer fire at all. Still open and now LIVE-relevant: whether a same-tier confirmed TIER_2 (label drift, no identity change) should ever suspend — currently it does not. |
| **2026-08-05, SUSP-1 D1–D3 RULED (operator, CK): all three as recommended — build unblocked** | The three gating decisions in `docs/roadmap/alphaos-susp1-canary-aware-suspend-spec.md`, ruled together: **D1 — recency window = 14 days** (bounds [7, 90]). Rationale accepted: the canary runs weekly, so genuine drift REFRESHES the window with a new TIER_1 row every cycle and can never age out, while an operator-resolved event stops generating rows and self-releases after two weeks — this is what removes the need for any bespoke un-arm mechanism. 14 days = two missed weekly cycles of margin. **D2 — the already-armed legacy row `canaryrun_f607c73a2589` (2026-08-02 truncation artifact, root-caused and fixed same day in `f448412`) latches conservatively until it ages out ~2026-08-16.** If `SHADOW_LABELLING_ENABLED` is flipped before then, the first tick suspends and the operator clears the switch once, knowingly. Explicitly REJECTED: code that reaches in and deletes/dismisses that specific row — software that silently erases a safety record is a worse precedent than one manual clear; dismissing a record is a human decision, not a side effect. **D3 — an explicit `not_confirmed` verdict RELEASES the latch** (shadow labelling keeps running). This is the one arm where SUSP-1 trusts CANARY-2's own re-run verdict over raw conservatism, and it is the point of having built the confirmation machinery — otherwise canary noise would still cost something, just through a side door instead of a page. Everything else stays conservative and latches: identity changes, confirmed drift, **`unconfirmed_page` (confirmation could not execute — fail toward suspension)**, and legacy/malformed rows. | If forward experience shows `not_confirmed` releasing too readily (a real drift slipping through because one re-run came back clean), tighten D3 to require two consecutive clean confirmations — its own evidence-gated decision. The window number is cheap to revisit; the no-silent-erasure principle behind D2 is not. |
| **2026-08-04, `SCHEDULER_AI_COST_CAP_CALLS_PER_30D` raised 3000 → 5000 — operator decision (CK)** | The cap is a runaway-loop fuse, not a budget statement — it was never calibrated as "the right amount of AI," and the pressure on it was almost entirely deliberate measurement spend: the AB-EVAL proof gates, the CANARY variance characterization, and CANARY-2's confirmation re-runs together dwarfed the ~1,500/30d organic pipeline burn, leaving ~1,500/month of campaign headroom at the 3000 ceiling. 5000 roughly doubles campaign capacity while still fusing a runaway at ~2.3× normal monthly usage. Behavior at the cap is unchanged and remains the deliberate degrade (scan continues in deterministic-capture-only mode; AI evaluation/labelling skipped; monitor/exits/protection unaffected — the 2026-07-16 degrade-law). Sub-caps deliberately unchanged: `SHADOW_AI_CAP_CALLS_PER_30D` (500) and `DEBATE_MAX_CALLS_PER_DAY` keep their own numbers; raising the pool loosens their ≤25% joint-validation constraint but raises neither. | Revisit when EXP-1 arms (shadow labelling adds its own sustained draw), or if the ND-8 90%-of-cap alert fires under organic-only load — either would mean the fuse is being sized by routine usage again. |
| **2026-08-03, CANARY variance characterized; CANARY-2 ruled (operator, CK): confirmation-before-paging + stable/boundary split; thresholds UNCHANGED** | The characterization the 08-02 finding row called for, now done: 9 non-baseline runs (incl. 4 same-day back-to-back on an unchanged model/corpus/baseline) show label mismatches of **1, 4, 1, 4, 1, 1, 1, 2, 1** — noise floor 1–2/20, occasional 4/20 exactly at the TIER_2 threshold. Structure: 13/20 packets NEVER flipped in any run; baseline-`Other/Unclassified` packets are 75% unstable vs 9% for `Momentum`; 10/16 flips are the same O/U→Mean-Reversion boundary wobble, and correlated boundary flips move together (1→4 in one step — the PORT-1 correlated-observations error in miniature). Ruling: adopt **CANARY-2** (spec `docs/roadmap/alphaos-canary2-drift-confirmation-spec.md`): sampled trips (TIER_2, failsafe-TIER_1) page only after a same-day confirmation re-run confirms; identity-TIER_1 (deterministic) still pages immediately; drift reports gain a frozen `canary_stability_v1` stable/boundary split. **Fail direction: any confirmation-machinery failure pages the ORIGINAL trip immediately (unconfirmed-marked) — never silence.** REJECTED, with reasons: excluding boundary packets (they are the most sensitive sensors — real drift appears first at decision boundaries; excluding them deletes the early-warning zone); re-pinning the baseline (instability is in the model's sampling, not the baseline's labels; a fresh baseline wobbles identically and breaks 9 runs of anchored history); leaving it (2 false-ish pages in 4 weekly runs is a desensitization rate — the operator learning to shrug IS the failure mode, per the TRIP-1 no-ack rationale). | Threshold recalibration only after several weekly cycles under CANARY-2 semantics, as its own evidence-gated decision. `canary_stability_v1` membership changes = v2, a new frozen registration, never an in-place edit. |
| **2026-07-28, `OPENAI_REVIEW_MODEL` DELETED and the prompt-version allowlist single-sourced** (operator-instructed cleanup, CK; both items surfaced as advisories by the TRIP-1 audits) | (1) **`openai_review_model` removed.** Grep-verified across the whole tree: no call path ever read it — the only reviewer is Claude's, which reads `claude_review_model`. It was config that could not affect behavior. **This partially reverses the operator-directed HGEN-1 fixup of 2026-07-11**, which deliberately added BOTH `openai_primary_model` and `openai_review_model` to the config fingerprint so that "which model those keys drive" would move `config_hash`. That rationale holds for the primary model (which genuinely drives every verdict) and is retained; it never held for the review model, whose presence let a no-op edit move the fingerprint — a false "config changed" signal in the provenance record. **Accepted consequence:** `config_hash` values computed before 2026-07-28 are not byte-comparable with later ones — the same one-time shift INSTR-2 caused when it ADDED `openai_prompt_version` to the same snapshot. The historical §-entries describing the 2026-07-11 fixup are left untouched (append-never-rewrite). (2) **Prompt-version allowlist single-sourced** to `constants.PROMPT_VERSIONS`; it was duplicated as a literal in `settings.py` validation and `__main__.py`'s `--arms` parser, and the CLI is exactly the site TRIP-1's alert text tells a woken operator to run — a drifted parser would reject the remediation command the pager just handed them. Both changes pinned by mutation-tested guards in `tests/test_config_validation.py`. | Re-add an OpenAI review-model setting only when an OpenAI reviewer actually exists — it would bring its own setting and, per TRIP-1's own scope rule, would join the tripwire the day it stamps rows. A future `v4` is added to `PROMPT_VERSIONS` once, in `constants.py`. |
| **2026-07-26, EVALUATOR MODEL RULING — operator decision (CK): KEEP `gpt-5.6-luna` as `OPENAI_PRIMARY_MODEL`; the mini→luna swap of 2026-07-13 is hereby ratified retroactively, closing the keep-vs-revert question opened by AB-EVAL-1** | Decided on OUTCOMES and evidence quality, never on propose-rate — the explicit standard set when the question was opened. Two independent strands both favor luna: (1) **outcome evidence** — on the frozen 60-packet corpus (n=36 with full 5-day data, bracket-replay semantics), mini's 17 v2-era proposes netted ≈ **−2.6R** while the 19 packets both models declined netted **−9.2R**; luna's near-total rejection was the more profitable verdict that week. (2) **reasoning quality** — under v3 luna's rejections are evidence-grounded and level-specific rather than data-starved (Q1: 92% drop in missing-evidence citations), i.e. its caution survives *after* the information gap was closed, which is the only version of caution worth keeping. Standing caveats recorded honestly: n is small, the corpus is deliberately kill-zone-weighted (2026-07-09/10 selloff days), and one adverse week is not an edge claim — this ruling is "keep, and keep measuring", not "luna is proven better". | Re-open if forward-looking live outcomes under v3 contradict the corpus finding (luna's live proposes materially underperforming mini's replayed counterfactuals), or if CF-1/AB-EVAL evidence at a real floor (≥20 independent clusters) reverses the sign. A future model change remains a STRATEGY change: TRIP-1 (unbuilt) is the tripwire, and any swap needs a replay + logged decision BEFORE cutover, never after. |
| **2026-07-24, holding-window extension APPROVED IN PRINCIPLE but DEFERRED — operator decision (CK): 1–5 day `max_holding_days` stays; build a 10-trading-day SHADOW measurement horizon first (HOLD-1)** | The geometry argument is real (a 2.4×ATR minimum target at ~0.3–0.5 ATR/day net trend progress needs 5–8 sessions; luna's "not reachable within the swing horizon" rejections are arithmetic, not temperament), and the operator is explicitly open to extending. But extending live holds halves closed-observations-per-week on a 5-slot book (the campaign's binding constraint), roughly doubles earnings-inside-window collisions, and changes strategy identity mid-accumulation. So: measurement first. HOLD-1 extends outcome tracking to a 10-day shadow horizon (additive columns, zero live-path change). Pre-registered revisit question, stated BEFORE data is examined: "what fraction of quality setups reach the 2.4×ATR favorable-excursion distance in days 6–10, having failed to reach it by day 5?" | When ≥30 resolved 10-day observations exist (independent-cluster counting per PORT-1 effective-N law). If the day-6–10 completion fraction is material, the operator rules on extension (likely to 8–10 trading days) as its own pre-registered regime change with before/after segmentation; if thin, the window stays and this question closes with evidence. |
| `ensure_regime_for_today()` refuses (returns None) rather than returning a stale day's regime | 2026-07-09, scope/safety Opus audit reproduced: on a benchmark-spine gap of several days, the function's fallback took "the most recently computable day" and returned it unconditionally — silently stamping a stale label onto TODAY's packets with no marker distinguishing it from a fresh one. The `regime_days` table itself was never wrong (each row keeps its true date); only what the ongoing per-scan lookup handed back as "today's" answer was. Fixed: an explicit today-date equality check routes a stale gap through the same NULL-stamp + one-alert path already built for insufficient history. | Any function claiming to answer "as of today" from a cached/derived data source must verify the answer's own timestamp actually matches today, not just that AN answer exists |
| `REGIME_ENABLED` defaults true (unlike EXP-0's `shadow_tier_enabled=False`) | REG-1 is pure computation from data already being captured (`benchmark_bars`), shadow/measurement only, with no human-reviewed artifact to wait for (unlike EXP-0's committed universe file) — both Opus audits independently agreed this default is safe, and the scope/safety audit specifically proved a poisoned/wrong regime label produces zero decision impact by direct comparison of scan output with regime enabled vs. disabled. | If a future regime-conditional report or gate is ever built that DOES trust `candidate_packets.regime` as more than descriptive, re-examine whether the default should gate behind a review step the way EXP-0's does |
| `TEXT_ARCHIVE_ENABLED` defaults **false**, unlike REG-1's true | Unlike REG-1 (pure computation over already-captured data), TEXT-0 makes real outbound HTTP requests to sec.gov under the operator's own identifying contact email the moment it runs — a genuinely new external side effect, not just a new computation over existing data. Stays opt-in until an operator deliberately configures `SEC_EDGAR_CONTACT_EMAIL` and flips the flag, mirroring EXP-0's "ship the mechanism, operator arms it" pattern rather than REG-1's "safe by construction, default on" one. | If a future PR adds a similarly real-outbound-request feature, default to false and require the same explicit two-step arming (contact/identity config + enable flag), not REG-1's precedent |
| `default_lock_key`'s once-daily jobs (daily_digest, benchmark_spine, text_archive_pull) MUST share the same stable-per-SGT-day branch | 2026-07-09, scope/safety Opus audit reproduced: TEXT-0 was built without adding it to that branch, so `_once_daily_due`'s "already ran today" dedup (which keys purely off `default_lock_key`) never matched — the job re-dispatched, and re-fetched from SEC, on every scheduler tick all day instead of once. Fixed by adding it to the existing tuple. | Any FUTURE once-daily job type must be added to this exact tuple in `cadence.default_lock_key` — falling through to the generic per-instant key is the failure mode, and it is silent (the job still "works," it just runs far more often than intended) |
| EVAL-1 replays the playbook LABELLER, not the primary trade evaluator | `CandidatePacket`/`packet_json` is, by its own docstring, "the ONLY thing sent to the AI category labeller" — the primary evaluator (`OpenAIClient.evaluate()`) takes a raw `ScanContext` plus a separate `snapshot` dict that is never journaled anywhere, so it structurally cannot be replayed from stored data regardless of scope choice. The spec's "label agreement"/"categorical stability" language also matches the labeller's fixed categorical taxonomy far better than the evaluator's PROPOSE/WATCH/REJECT + continuous entry/stop/target fields. | Extending replay to the primary evaluator is a natural v2, but requires the evaluator to start persisting its `snapshot` input first — not a small addition, a prerequisite |
| A per-item isolation guard must wrap the ENTIRE per-item body, not just the step that seemed riskiest | 2026-07-09: EVAL-1's own per-packet isolation (added to fix a TEXT-0-class bug) wrapped only `_reconstruct_packet()`; a wrong-*type* (not missing) fixture field sailed through reconstruction (Python dataclasses don't enforce field types at construction) and only raised once `classify()` tried to use it — escaping the guard anyway. Caught by the very next Opus audit, minutes after the narrower fix was committed. Widened to wrap reconstruction AND the classify() call together. | Any future "isolate one bad item in a loop" fix must wrap the WHOLE per-item processing chain, not just the first step that can obviously fail — a downstream step can just as easily be the one that actually raises on malformed input |

---

## 10. Failure playbook

The master plan §11 table is authoritative (governor/fuse/floor/heartbeat/protection/
cost-cap/outage rows, each with its automatic response and human follow-up). This
review adds three operational rows:

| Trigger | First move (system) | Second move (human only) |
|---|---|---|
| Silent halt (no digest by 19:00 SGT, no page) | none — this is T1's blind spot until fixed | Assume down: check `launchctl list \| grep alphaos`, logs, `scheduler_status` |
| Torn/corrupt DB suspected | Gates fail toward not-trading | Stop agents → integrity_check → restore backup (§6) |
| AI session proposes editing safety/gates "for cleanliness" | — | Refuse absent a spec + audit; Never-List §8 items need no defense |

---

## 11. Glossary (house terms)

**Armed Watch** — polarity-armed near-action state; can arm, never execute. ·
**candidate packet** — whitelisted evidence bundle sent to the labeller; the future
training input. · **chokepoint** — `Orchestrator._execute()`, the single door to the
broker. · **ΔR (delta_r)** — actual-path R minus AlphaOS-path R on divergence events.
· **fuse** — per-job-type consecutive-failure self-halt (PR9). · **floors** — minimum
n + span before any aggregate is shown. · **lineage** — code/config/model/prompt
provenance stamped per decision (PR4). · **Never-List** — the 10 forever-invariants
(master plan §8). · **replay_r** — frozen-bracket counterfactual R from the one
replay engine. · **shadow** — measurement-only; written, never read by decisions. ·
**TQS** — Trade Quality Score v0, 7-component shadow score. · **TTL** — proposal
time-to-live; hard gate. · **watchdog** — broker protection checker; detect+block
only.

---

## 12. Pivot criteria (pre-registered now, so nobody re-argues them under stress)

Write the post-mortem *before* the funeral. If, after cost-calibration (Phase 3) and
≥6 months of unattended data:

- no card shows positive net expectancy after calibrated costs, **and** the
  hypothesis engine has produced no promotable edge for 2 consecutive quarters →
  the *edge thesis* is wrong: pivot strategy content (new setup families, different
  holding classes, different universes) — **the OS, measurement rails, and safety
  substrate carry over unchanged. That optionality is the real asset we built.**
- expectancy is positive but frequency can't scale past ~2%/mo compounding → accept
  the honest ceiling or expand capacity surface (more niches, more holding classes) —
  never risk-per-trade escalation (PD#1, Never-List #2).
- the operator stops reading the brief for >2 weeks → the system is unsupervised in
  spirit: drop to L0 cadence-off until attention returns. Unwatched autonomy is not
  autonomy, it's abandonment.

---

*Signed out 2026-07-06. The instrument is sound; the law is written; the tap is
open. Feed it data, hold the law, promote nothing without proof — and the version of
this fund that exists in five years will be one we'd have been proud to run
ourselves. — the founding team*
