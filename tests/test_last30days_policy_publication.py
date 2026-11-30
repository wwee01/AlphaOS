"""Forced publication interleavings and fail-closed partial receipts; fully offline."""

from dataclasses import replace
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import threading
from types import SimpleNamespace

import pytest

from alphaos.research import last30days_provider as provider_module
from alphaos.research.last30days_partial import PartialCapture, read_partial
from alphaos.research.last30days_source_policy import (
    POLICY_VERSION, SourcePolicy, SourcePolicyError,
)
from alphaos.research.last30days_worker import Telemetry
from test_last30days_partial import sample
from test_last30days_partial_flow import default_fixture
from test_last30days_source_policy import upstream_fixture


class Rig:
    def __init__(self, tmp_path):
        self.telemetry_file = (tmp_path / "telemetry").open("w+b")
        self.receipt_file = (tmp_path / "receipts").open("w+b")
        self.utc = datetime.now(timezone.utc).isoformat()
        self.telemetry = Telemetry(self.telemetry_file.fileno())
        self.hold = None
        self.errors = []
        self.policy = SourcePolicy(["hackernews", "reddit"], self.emit)
        self.pipeline, planner, _ = upstream_fixture()

        def retrieve(*, source):
            return ([{"id": "one"}] if source == "hackernews" else []), {}

        def normalize(source, raw, *args, **kwargs):
            return [SimpleNamespace(item_id=r["id"], source=source, published_at=None,
                                    date_confidence="high", engagement={}) for r in raw]

        self.pipeline._retrieve_stream = retrieve
        self.pipeline._normalize_score_dedupe = normalize
        self.policy.install(self.pipeline, planner)
        self.capture = PartialCapture(
            self.receipt_file.fileno(), "nonce", self.policy.requested, POLICY_VERSION,
            self.utc, self.telemetry.started, 30,
        )
        self.capture.install(self.pipeline)
        self.telemetry.partial = self.capture
        self.policy.publish("installed")
        self.pipeline._retrieve_stream = self.telemetry.wrap(
            self.pipeline._retrieve_stream, "retrieval",
        )

    def emit(self, kind, **detail):
        if self.hold and threading.current_thread().name == "first":
            reached, release = self.hold
            reached.set()
            assert release.wait(5), "test failed to release first publication"
        return self.telemetry.emit(kind, **detail)

    def get(self, source):
        try:
            raw, _ = self.pipeline._retrieve_stream(source=source)
            self.pipeline._normalize_score_dedupe(source, raw)
        except SourcePolicyError as exc:
            self.errors.append(str(exc))
        except BaseException as exc:
            self.errors.append(exc)

    def read(self):
        diag = provider_module._read_telemetry(self.telemetry_file)
        partial = read_partial(
            self.receipt_file, nonce="nonce", requested=["hackernews", "reddit"],
            policy_version=POLICY_VERSION, started_utc=self.utc, deadline=30,
            diagnostics=diag,
        )
        return diag, partial

    def close(self):
        self.telemetry_file.close()
        self.receipt_file.close()


@pytest.fixture
def rig(tmp_path):
    value = Rig(tmp_path)
    yield value
    value.close()


@pytest.mark.parametrize("second", ["hackernews", "x"])
def test_snapshot_creation_and_emission_share_one_order(rig, second):
    # P1: count must not regress. P2: a later violation must not be hidden.
    # Events force the interleaving; timeout values are only deadlock bounds.
    first = "reddit" if second == "hackernews" else "hackernews"
    if second == "x":
        rig.get("reddit")
    reached, release, attempted = (threading.Event() for _ in range(3))
    rig.hold = reached, release
    lock = rig.policy._publication_lock

    class ObservedLock:
        def __enter__(self):
            if threading.current_thread().name == "second":
                attempted.set()
            lock.acquire()
        def __exit__(self, *args):
            lock.release()

    rig.policy._publication_lock = ObservedLock()
    summaries = []
    summary = rig.policy.summary

    def observed_summary(status):
        summaries.append(threading.current_thread().name)
        return summary(status)

    rig.policy.summary = observed_summary
    a = threading.Thread(target=rig.get, args=(first,), name="first")
    b = threading.Thread(target=rig.get, args=(second,), name="second")
    a.start()
    try:
        assert reached.wait(5)
        b.start()
        assert attempted.wait(5)
        # The second thread has attempted publication, but cannot take a stale
        # snapshot before it owns the publication lock.
        assert summaries == ["first"]
    finally:
        release.set()
        a.join(5)
        if b.ident is not None:
            b.join(5)
    assert not a.is_alive() and not b.is_alive()
    assert summaries == ["first", "second"]
    diag, partial = rig.read()
    snapshots = [e for e in diag["events"] if e["event"] == "source_policy"]
    for previous, current in zip(snapshots, snapshots[1:]):
        assert previous["violations"] <= current["violations"]
        for source, count in previous["dispatch_counts"].items():
            assert current["dispatch_counts"].get(source, 0) >= count
    if second == "x":
        assert rig.errors == ["last30days source dispatch outside explicit request"]
        assert partial["status"] == "unverified" and partial["items"] == []
    else:
        assert rig.errors == []
        assert partial["status"] == "incomplete_source_evidence"
        assert partial["retained_unique_item_count"] == 1
        assert diag["source_policy"]["dispatch_counts"] == {"hackernews": 1, "reddit": 1}
    assert not partial["research_complete"] and not partial["model_context_eligible"]


def test_serial_violation_still_refuses_without_exposing_items(rig):
    for source in ("reddit", "hackernews", "x"):
        rig.get(source)
    diag, partial = rig.read()
    assert rig.errors == ["last30days source dispatch outside explicit request"]
    assert diag["source_policy"]["status"] == "incomplete"
    assert diag["source_policy"]["violations"] == 1
    assert partial["status"] == "unverified" and partial["items"] == []


@pytest.mark.parametrize("value", [1, 2, None, "missing"])
def test_prior_violation_cannot_be_erased_by_last_clean_snapshot(tmp_path, value):
    data, args = sample(tmp_path)
    bad = {"event": "source_policy", **args["diagnostics"]["source_policy"]}
    if value == "missing":
        del bad["violations"]
    else:
        bad["violations"] = value
    clean = {"event": "source_policy", **args["diagnostics"]["source_policy"]}
    args["diagnostics"]["events"] += [bad, clean]
    result = read_partial(io.BytesIO(data), **args)
    assert result["status"] == "unverified" and result["items"] == []
    assert result["limitations"] == ["source_policy_or_telemetry_unverified"]


@pytest.mark.parametrize("source", ["x", "unknown"])
def test_foreign_start_before_refusal_snapshot_is_already_invalid(rig, source):
    for requested in ("reddit", "hackernews"):
        rig.get(requested)
    rig.telemetry.emit("stage_start", stage="retrieval", source=source, call_id="99:1")
    # P6: state changed but the process was killed before the next snapshot.
    with rig.policy.lock:
        rig.policy.violations += 1
    diag, partial = rig.read()
    assert diag["source_policy"]["violations"] == 0
    assert partial["status"] == "unverified" and partial["items"] == []
    assert partial["limitations"] == ["source_policy_or_telemetry_unverified"]


def test_requested_start_without_dispatch_snapshot_stays_unverified(rig):
    rig.get("hackernews")
    rig.telemetry.emit("stage_start", stage="retrieval", source="reddit", call_id="99:2")
    _, partial = rig.read()
    assert partial["status"] == "unverified" and partial["items"] == []
    assert partial["limitations"] == ["malformed_or_unbound_partial_receipt"]


def test_clean_history_and_nonretrieval_unknown_do_not_refuse(tmp_path):
    data, args = sample(tmp_path)
    args["diagnostics"]["events"] += [
        {"event": "source_policy", **args["diagnostics"]["source_policy"]},
        {"event": "stage_start", "stage": "planner", "source": "unknown"},
    ]
    partial = read_partial(io.BytesIO(data), **args)
    assert partial["status"] == "incomplete_source_evidence"
    assert partial["retained_unique_item_count"] == 2
    assert not partial["research_complete"] and not partial["model_context_eligible"]


def test_jobs_retrieve_and_refusal_release_state_lock_before_publishing():
    pipeline, planner, _ = upstream_fixture()
    policy = SourcePolicy(["reddit"])
    calls = []
    publish = policy.publish

    def observed(status):
        assert policy.lock.acquire(blocking=False), "state -> publication inversion"
        policy.lock.release()
        calls.append(status)
        return publish(status)

    policy.publish = observed
    policy.install(pipeline, planner)
    pipeline.run(requested_sources=["reddit"], topic="test")
    with pytest.raises(SourcePolicyError, match="outside explicit request"):
        pipeline._retrieve_stream(source="x")
    assert calls == ["active", "active", "incomplete"]
    assert policy.completed_runs == 1 and policy.violations == 1


def test_real_worker_uses_helper_and_keeps_provider_calls_concurrent(tmp_path, monkeypatch):
    provider, _ = default_fixture(tmp_path, monkeypatch, hang=False, planner_delay=0)
    scripts = tmp_path / "upstream" / "scripts"
    pipeline = scripts / "lib" / "pipeline.py"
    pipeline.write_text(pipeline.read_text().replace(
        "import time", "import time, threading\nprovider_barrier=threading.Barrier(2)"
    ).replace(
        "def _retrieve_stream(*,source):",
        "def _retrieve_stream(*,source):\n provider_barrier.wait(timeout=10)"
    ))
    adapter = Path(provider_module._WORKER).parent
    marker = tmp_path / "publish-calls.jsonl"
    policy_file = adapter / "last30days_source_policy.py"
    hashes = {n: hashlib.sha256((scripts / n).read_bytes()).hexdigest()
              for n in ("last30days.py", "lib/pipeline.py", "lib/planner.py")}
    # Only the temporary fixture is repinned. A call trace proves worker install
    # and final publication use the helper, while two provider calls must meet
    # concurrently (holding the publication lock over provider work deadlocks).
    with policy_file.open("a") as f:
        f.write("\nSUPPORTED_FILES=" + repr(hashes) + "\n")
        f.write("import json as _json\n_original_publish=SourcePolicy.publish\n")
        f.write("def _tracked_publish(self,status):\n")
        f.write(" with open(" + repr(str(marker)) + ",'a') as trace:\n")
        f.write("  trace.write(_json.dumps(status)+'\\n')\n")
        f.write(" return _original_publish(self,status)\nSourcePolicy.publish=_tracked_publish\n")
    provider.s = replace(provider.s, last30days_timeout_seconds=15)
    result = provider.get_research_for_symbol("TEST", "TEST stock")
    calls = [json.loads(line) for line in marker.read_text().splitlines()]
    assert calls == ["installed", "active", "active", "active", "completed"]
    diag = result.raw_meta["diagnostics"]
    assert diag["outcome"] == "returned"
    assert diag["source_policy"]["status"] == "completed"
    assert diag["source_policy"]["dispatch_counts"] == {"hackernews": 1, "reddit": 1}
    assert diag["source_policy"]["completed_runs"] == 1
    assert diag["source_policy"]["violations"] == 0
    assert "partial_evidence" not in diag

