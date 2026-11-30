"""Test-only virtual deadline around the real CLI worker and receipt writer.

The child announces that normalization/receipt capture has returned. Only then
does the parent advance its clock and inject the subprocess timeout. A generous
real watchdog detects a broken fixture; it never decides a research outcome.
"""

from datetime import datetime, timedelta, timezone
import os
import select
import subprocess
from types import SimpleNamespace

from alphaos.research import last30days_partial


CHILD_CLOCK = '''from datetime import datetime, timedelta
import os
from types import SimpleNamespace

origin = datetime.fromisoformat(os.environ['ALPHAOS_L30_START_UTC'])
started = float(os.environ['ALPHAOS_L30_START_MONOTONIC'])
elapsed = 0.02
sequence = 0
def advance(seconds):
    global elapsed
    elapsed += seconds
def monotonic():
    return started + elapsed
def monotonic_ns():
    global sequence
    sequence += 1
    return int(monotonic() * 1e9) + sequence
class DateTime(datetime):
    @classmethod
    def now(cls, tz=None):
        return (origin + timedelta(seconds=elapsed)).astimezone(tz)
clock = SimpleNamespace(monotonic=monotonic, monotonic_ns=monotonic_ns,
                        advance=advance)
'''

BOOTSTRAP = '''import last30days_worker as worker
import last30days_partial as partial
import last30days_reddit_deadline as deadline
from partial_flow_clock import clock, DateTime

worker.time = partial.time = clock
partial.datetime = DateTime
RealDeadline = deadline.RedditDeadline
class VirtualDeadline(RealDeadline):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs, clock=clock.monotonic)
deadline.RedditDeadline = VirtualDeadline
worker.main()
'''


def install_controlled_worker(worker_dir, monkeypatch, provider_module):
    (worker_dir / "partial_flow_clock.py").write_text(CHILD_CLOCK)
    bootstrap = worker_dir / "controlled_worker.py"
    bootstrap.write_text(BOOTSTRAP)
    monkeypatch.setattr(provider_module, "_WORKER", str(bootstrap))
    elapsed = [0.0]
    origin = datetime(2026, 1, 2, tzinfo=timezone.utc)

    class DateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return (origin + timedelta(seconds=elapsed[0])).astimezone(tz)

    monkeypatch.setattr(provider_module, "time", SimpleNamespace(
        monotonic=lambda: 100.0 + elapsed[0]))
    monkeypatch.setattr(provider_module, "datetime", DateTime)
    monkeypatch.setattr(last30days_partial, "datetime", DateTime)

    class ControlledProcess:
        def __init__(self, cmd, **kwargs):
            self.cmd = cmd
            self.ready, send = os.pipe()
            kwargs["env"]["ALPHAOS_TEST_RECEIPT_READY_FD"] = str(send)
            kwargs["pass_fds"] += (send,)
            try:
                self.process = subprocess.Popen(cmd, **kwargs)
            except BaseException:
                os.close(self.ready)
                raise
            finally:
                os.close(send)
            self.first = True

        def __getattr__(self, name):
            return getattr(self.process, name)

        def communicate(self, *, timeout):
            if not self.first:
                return self.process.communicate(timeout=timeout)
            self.first = False
            try:
                readable, _, _ = select.select([self.ready], [], [], 30)
                ready = bool(readable) and os.read(self.ready, 1) == b"R"
            finally:
                os.close(self.ready)
            if not ready:
                self.process.kill()
                _, error = self.process.communicate(timeout=5)
                raise AssertionError("worker did not reach receipt barrier: " + error)
            elapsed[0] = timeout
            raise subprocess.TimeoutExpired(self.cmd, timeout)

    monkeypatch.setattr(provider_module, "subprocess", SimpleNamespace(
        Popen=ControlledProcess, PIPE=subprocess.PIPE,
        TimeoutExpired=subprocess.TimeoutExpired))
