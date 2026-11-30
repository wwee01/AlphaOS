"""Claude audit mutations of a2c03ef: each mutant is applied to a scratch clone, the last30days tests run, then reverted."""
import json, subprocess, sys, pathlib
clone = pathlib.Path(sys.argv[1]); SP = "alphaos/research/last30days_source_policy.py"; WK = "alphaos/research/last30days_worker.py"; PT = "alphaos/research/last30days_partial.py"
LOCKED = "        with self._publication_lock:\n            self.emit(\"source_policy\", **self.summary(status))"
M = {
 "M1_publish_without_lock": [(SP, LOCKED, "        self.emit(\"source_policy\", **self.summary(status))")],
 "M2_jobs_site_unlocked": [(SP, "            self._scope_plan(plan)\n            self.publish(\"active\")", "            self._scope_plan(plan)\n            self.emit(\"source_policy\", **self.summary(\"active\"))")],
 "M3_retrieve_site_unlocked": [(SP, "                self.observed[source] += 1\n            self.publish(\"active\")", "                self.observed[source] += 1\n            self.emit(\"source_policy\", **self.summary(\"active\"))")],
 "M4_refusal_site_unlocked": [(SP, "        self.publish(\"incomplete\")", "        self.emit(\"source_policy\", **self.summary(\"incomplete\"))")],
 "M5_worker_installed_unlocked": [(WK, "            policy.publish(\"installed\")", "            telemetry.emit(\"source_policy\", **policy.summary(\"installed\"))")],
 "M6_worker_final_unlocked": [(WK, "                policy.publish(status)", "                telemetry.emit(\"source_policy\", **policy.summary(status))")],
 "M7_drop_retained_violation_rule": [(PT, "            e.get(\"event\") == \"source_policy\" and e.get(\"violations\") != 0", "            False")],
 "M8_drop_foreign_start_rule": [(PT, "            and e.get(\"source\") not in requested\n", "            and False\n")],
 "M9_foreign_rule_known_sources_only": [(PT, "            and e.get(\"source\") not in requested\n", "            and e.get(\"source\") not in requested and e.get(\"source\") != \"unknown\"\n")],
 "M10_violation_rule_allows_missing": [(PT, "e.get(\"violations\") != 0\n", "e.get(\"violations\") not in (0, None)\n")],
 "M12_lock_held_over_provider_work": [(SP, "            self.publish(\"active\")\n            return original_retrieve(*args, **kwargs)", "            with self._publication_lock:\n                self.emit(\"source_policy\", **self.summary(\"active\"))\n                return original_retrieve(*args, **kwargs)")],
}
tests = ["tests/test_last30days_policy_publication.py", "tests/test_last30days_source_policy.py", "tests/test_last30days_partial.py",
         "tests/test_last30days_partial_flow.py", "tests/test_last30days_reddit_deadline.py", "tests/test_last30days_provider.py", "tests/test_last30days_flow.py"]
only = sys.argv[2:]
res = {}
for name, edits in M.items():
    if only and name not in only: continue
    originals = {}
    for f, a, b in edits:
        p = clone / f; t = originals.setdefault(f, p.read_text()); cur = p.read_text()
        assert cur.count(a) == 1, (name, f, cur.count(a)); p.write_text(cur.replace(a, b))
    try:
        r = subprocess.run([str(clone / ".venv/bin/python"), "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "-o", "addopts=", *tests],
                           cwd=clone, env={"PYTHONPATH": str(clone), "PATH": "/usr/bin:/bin", "HOME": str(pathlib.Path.home())},
                           capture_output=True, text=True, timeout=240)
        tail = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr[-200:]
        failed = [l for l in r.stdout.splitlines() if l.startswith(("FAILED", "ERROR"))][:2]
        res[name] = {"caught": r.returncode != 0, "tail": tail, "first": failed}
    except subprocess.TimeoutExpired:
        res[name] = {"caught": True, "tail": "TIMEOUT 240s (deadlock)"}
    finally:
        for f, t in originals.items(): (clone / f).write_text(t)
    print(name, json.dumps(res[name]), flush=True)
assert subprocess.run(["git", "-C", str(clone), "diff", "--quiet"]).returncode == 0
print("caught", sum(v["caught"] for v in res.values()), "of", len(res))
