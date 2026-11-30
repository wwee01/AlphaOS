"""Claude audit probes for a2c03ef vs its parent 76c789a (offline). Real Telemetry, SourcePolicy, PartialCapture,
provider._read_telemetry and read_partial; only the upstream pipeline is synthetic. Interleavings forced with events;
'kill' is a real os._exit in a child process at the named snapshot, before it is written."""
import json, os, subprocess, sys, tempfile, threading, time
from datetime import datetime, timezone
from types import SimpleNamespace
from alphaos.research import last30days_provider as prov, last30days_source_policy as sp, last30days_partial as part
from alphaos.research.last30days_worker import Telemetry
REQ = ["hackernews", "reddit"]

def pipeline():
    def run(*, requested_sources, topic): pass
    def _ensure_jobs_in_plan(plan, available, *, explicit, topic): pass
    def _retrieve_stream(*, source): return ([{"id": "one"}] if source == "hackernews" else []), {}
    def _run_supplemental_searches(*, depth, mock): pass
    def _retry_thin_sources(*, plan): pass
    def _normalize_score_dedupe(source, raw, *a, **k):
        return [SimpleNamespace(item_id=r["id"], source=source, published_at=None, date_confidence="high", engagement={}) for r in raw]
    def plan_query(*, available_sources, requested_sources): pass
    return (SimpleNamespace(run=run, _ensure_jobs_in_plan=_ensure_jobs_in_plan, _retrieve_stream=_retrieve_stream,
            _run_supplemental_searches=_run_supplemental_searches, _retry_thin_sources=_retry_thin_sources,
            _normalize_score_dedupe=_normalize_score_dedupe, normalize_requested_sources=lambda s: s),
            SimpleNamespace(plan_query=plan_query))

class Rig:
    def __init__(self, tf, pf, utc, kill_status=None):
        self.tf, self.pf, self.utc = tf, pf, utc
        self.tel = Telemetry(tf.fileno()); self.hold = None; self.kill_status = kill_status
        seen = {}
        def emit(kind, **d):
            if kind == "source_policy" and self.kill_status:
                st, n = self.kill_status.split("#"); seen[d.get("status")] = seen.get(d.get("status"), 0) + 1
                if d.get("status") == st and seen[st] == int(n): os._exit(137)   # killed before this snapshot is written
            h = self.hold
            if h and threading.current_thread().name == h[0]: h[1].set(); h[2].wait(10)
            return self.tel.emit(kind, **d)
        self.policy = sp.SourcePolicy(REQ, emit)
        self.p, planner = pipeline(); self.policy.install(self.p, planner)
        self.cap = part.PartialCapture(pf.fileno(), "n", self.policy.requested, sp.POLICY_VERSION, utc, self.tel.started, 30.0)
        self.cap.install(self.p); self.tel.partial = self.cap
        if hasattr(self.policy, "publish"): self.policy.publish("installed")
        else: self.policy.emit("source_policy", **self.policy.summary("installed"))
        self.p._retrieve_stream = self.tel.wrap(self.p._retrieve_stream, "retrieval")
    def get(self, source, err):
        try:
            raw, _ = self.p._retrieve_stream(source=source); self.p._normalize_score_dedupe(source, raw)
        except sp.SourcePolicyError as e: err.append("refused")

def read(tf, pf, utc):
    diag = prov._read_telemetry(tf)
    pe = part.read_partial(pf, nonce="n", requested=REQ, policy_version=sp.POLICY_VERSION, started_utc=utc, deadline=30.0, diagnostics=diag)
    snaps = [(e["status"], e["dispatch_counts"], e["violations"]) for e in diag["events"] if e["event"] == "source_policy"]
    return {"status": pe["status"], "limitations": pe["limitations"], "items": len(pe["items"]), "snapshots": snaps}, pe

def interleave(first, second, prelude=()):
    tf, pf = tempfile.TemporaryFile(), tempfile.TemporaryFile(); utc = datetime.now(timezone.utc).isoformat()
    r = Rig(tf, pf, utc); err = []
    for s in prelude: r.get(s, err)
    reached, release = threading.Event(), threading.Event(); r.hold = ("A", reached, release)
    a = threading.Thread(target=r.get, args=(first, err), name="A"); a.start(); assert reached.wait(5)
    b = threading.Thread(target=r.get, args=(second, err), name="B"); b.start(); b.join(0.5); blocked = b.is_alive()
    release.set(); a.join(5); b.join(5); assert not a.is_alive() and not b.is_alive()
    return {**read(tf, pf, utc)[0], "second_blocked_by_first": blocked, "refusals": err}

def child(kill_status, script):
    tf = open(os.environ["TF"], "w+b"); pf = open(os.environ["PF"], "w+b")
    r = Rig(tf, pf, os.environ["UTC"], kill_status); err = []
    for s in script: r.get(None if s == "None" else s, err)
    os._exit(0)

def killed(kill_status, script):
    d = tempfile.mkdtemp(); env = dict(os.environ, TF=d + "/t", PF=d + "/p", UTC=datetime.now(timezone.utc).isoformat())
    rc = subprocess.run([sys.executable, __file__, "child", kill_status or "-", *script], env=env).returncode
    out, pe = read(open(d + "/t", "rb"), open(d + "/p", "rb"), env["UTC"])
    return {**out, "child_rc": rc}, pe

if __name__ == "__main__" and sys.argv[1:2] == ["child"]:
    child(None if sys.argv[2] == "-" else sys.argv[2], sys.argv[3:])
out = {"lock_present": hasattr(sp.SourcePolicy, "publish")}
out["P1_stale_count"] = interleave("reddit", "hackernews")
out["P2_stale_violation"] = interleave("hackernews", "x", prelude=["reddit"])
out["P6_kill_before_refusal_snapshot_x"] = killed("incomplete#1", ["reddit", "hackernews", "x"])[0]
out["P6_kill_before_refusal_snapshot_nonstring"] = killed("incomplete#1", ["reddit", "hackernews", "None"])[0]
out["P4_kill_before_requested_dispatch_snapshot"] = killed("active#2", ["hackernews", "reddit"])[0]  # HN done; killed before reddit dispatch snapshot
clean, pe = killed(None, ["reddit", "hackernews"]); out["clean_no_kill"] = clean
out["clean_partial_shape"] = {k: pe.get(k) for k in ("status", "retained_unique_item_count", "research_complete", "model_context_eligible", "limitations")} | {"calls": len(pe["calls"]), "item_ids": [i.get("item_id") for i in pe["items"]]}
s3, _ = killed(None, ["reddit", "hackernews", "x"]); out["P3_serial_violation_no_kill"] = s3
print(json.dumps(out, indent=1, default=str))
