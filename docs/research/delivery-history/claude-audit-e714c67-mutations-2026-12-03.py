"""Claude audit mutations of e714c67 (pending-exit follow-up); each applied to a scratch clone, tests run, reverted."""
import json, subprocess, sys, pathlib
clone = pathlib.Path(sys.argv[1]); F = "alphaos/scheduler/exit_followup.py"; W = "alphaos/scheduler/worker.py"; L = "alphaos/execution/time_exit_lifecycle.py"
M = {
 "F1_compare_saved_response_not_booked_fills": [(F, 'booked = float(orch.journal.scalar(\n                "SELECT coalesce(sum(qty),0) FROM paper_fills WHERE order_id=?", (row["order_id"],)\n            ))',
                                                 'booked = float(norm["filled_qty"])')],
 "F2_retrigger_same_observation": [(F, "                if key not in attempted:\n", "                if True:\n")],
 "F3_errors_admit_monitor": [(F, '            result["errors"].append(error)\n', '            result["errors"].append(error)\n            result["refresh"] = True\n')],
 "F4_sleep_inside_ownership": [(F, "            remaining = deadline - clock()\n            if remaining > 0:\n                sleep(min(POLL_SECONDS, remaining))\n",
                                "                remaining = deadline - clock()\n                if remaining > 0:\n                    sleep(min(POLL_SECONDS, remaining))\n")],
 "F5_no_deadline_check_before_get": [(F, "            if clock() >= deadline:\n                break\n            norm = lifecycle._lookup(row)", "            norm = lifecycle._lookup(row)")],
 "F6_allow_cumulative_regression": [(F, ' or norm["filled_qty"] < booked - 1e-8', '')],
 "F7_accept_unrecognized_status": [(F, "            if status not in TERMINAL | WORKING_CLOSE_STATUSES:\n", "            if False:\n")],
 "F8_followup_after_faulted_job": [(W, '                and not any(_job_fault(r) for r in result.get("results", []))):', '                ):')],
 "F9_pending_exits_zero": [(W, '            if followup["status"] in ("blocked", "pending"):\n                code = 1\n', '            if followup["status"] in ("blocked",):\n                code = 1\n')],
 "F10_ignore_fuse_and_inflight": [(F, "                if fused or inflight or (last and last[\"status\"] == \"failed\"):", "                if False:")],
 "F11_no_closed_incident_sweep": [(F, "        if active or needs_sweep:", "        if active:")],
 "F12_awaiting_fill_title_lost": [(L, 'title = "AlphaOS: exit awaiting broker fill" if awaiting_fill else', 'title = "AlphaOS: execution needs review" if awaiting_fill else')],
 "F13_no_incident_for_unmarked_pending": [(F, "                        TimeExitLifecycle(orch.orders).incident(\n", "                        (lambda *a, **k: None)(\n")],
 "F14_admission_300s": [(F, "ADMISSION_SECONDS = 240.0", "ADMISSION_SECONDS = 300.0"), (F, "MAX_POLLS = 49", "MAX_POLLS = 61")],
 "F15_stale_ready_after_blocked": [(W, '                code = 1\n                result["entry_ready"] = False\n', '                code = 1\n')],
}
tests = ["tests/test_pending_exit_followup.py", "tests/test_time_exit_enforcement.py", "tests/test_execution_lifecycle_repair.py"]
res = {}
for name, edits in M.items():
    originals = {}
    for f, a, b in edits:
        p = clone / f; originals.setdefault(f, p.read_text()); cur = p.read_text()
        assert cur.count(a) == 1, (name, f, cur.count(a)); p.write_text(cur.replace(a, b))
    try:
        r = subprocess.run([str(clone / ".venv/bin/python"), "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "-o", "addopts=", *tests],
                           cwd=clone, env={"PYTHONPATH": str(clone), "PATH": "/usr/bin:/bin", "HOME": str(pathlib.Path.home())},
                           capture_output=True, text=True, timeout=300)
        tail = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr[-200:]
        first = [l for l in r.stdout.splitlines() if l.startswith(("FAILED", "ERROR"))][:1]
        res[name] = {"caught": r.returncode != 0, "tail": tail, "first": first}
    except subprocess.TimeoutExpired:
        res[name] = {"caught": True, "tail": "TIMEOUT"}
    finally:
        for f, t in originals.items(): (clone / f).write_text(t)
    print(name, json.dumps(res[name]), flush=True)
assert subprocess.run(["git", "-C", str(clone), "diff", "--quiet"]).returncode == 0
print("caught", sum(v["caught"] for v in res.values()), "of", len(res))
