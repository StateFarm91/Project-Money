"""19I43-PHASE-PREVIEW: the Phase page's readiness verdict is evaluated off the request thread.

The 19i42 record measured GET /api/cc/phase/preview at 86 s (the whole launch assessment,
pattern PDF build and read-back included, on every open). Pinned here:

1. A slow evaluation answers at once with NOT ready and "being evaluated", never ready.
2. Exactly one evaluation runs however many opens arrive meanwhile (single-flight).
3. Once evaluated, the verdict is served with its age and TTL.
4. An owner write (page-snapshot generation bump) discards it: the next open re-evaluates.
5. Direct callers (wait_s=None) are evaluated now, nothing kept.
6. The press path is untouched: `press` still evaluates readiness live through
   core.phase.record_transition (asserted on the source, so no cache can reach it).

Run: cd brambleloop && python3 tests/test_phase_preview_background.py
"""
from __future__ import annotations

import os
import sys
import threading
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from brambleloop.app.command_center import page_cache  # noqa: E402
from brambleloop.app.command_center import phase_control as PC  # noqa: E402
from brambleloop.core import phase as P  # noqa: E402

_REAL = P.live_readiness


class _Slow:
    def __init__(self, ready: bool, delay: float):
        self.ready, self.delay, self.calls = ready, delay, 0
        self.go = threading.Event()

    def __call__(self, _db, to):
        self.calls += 1
        self.go.wait(self.delay)
        return {"ready": self.ready, "assessed_at_phase": to, "failing": [] if self.ready
                else ["q1_safe_to_sell:hard_gate:etsy_connected"]}


def _wait_idle(timeout=10.0):
    end = time.monotonic() + timeout
    while PC._inflight and time.monotonic() < end:
        time.sleep(0.02)
    assert not PC._inflight, "the background evaluation did not finish"


def _with(fn):
    PC.reset_verdicts()
    try:
        fn()
    finally:
        P.live_readiness = _REAL
        _wait_idle()
        PC.reset_verdicts()


def test_1_2_a_slow_evaluation_answers_at_once_not_ready_and_runs_once():
    def body():
        slow = _Slow(ready=True, delay=30)
        P.live_readiness = slow
        db = object()
        seen = []
        for _ in range(3):
            t0 = time.monotonic()
            v, meta = PC.verdict_for(db, "staging", wait_s=0.05)
            seen.append(time.monotonic() - t0)
            assert v is None and meta["evaluating"] is True, (v, meta)
        assert seen and max(seen) < 2.0, seen
        assert slow.calls == 1, slow.calls
        slow.go.set()
    _with(body)


def test_3_the_evaluated_verdict_is_served_with_its_age():
    def body():
        slow = _Slow(ready=False, delay=0)
        P.live_readiness = slow
        db = object()
        PC.verdict_for(db, "staging", wait_s=5)
        v, meta = PC.verdict_for(db, "staging", wait_s=0.05)
        assert v is not None and v["ready"] is False, v
        assert meta["evaluating"] is False and meta["age_s"] >= 0 and meta["ttl_s"] > 0, meta
        assert slow.calls == 1, slow.calls
    _with(body)


def test_4_an_owner_write_discards_the_verdict():
    def body():
        slow = _Slow(ready=False, delay=0)
        P.live_readiness = slow
        db = object()
        PC.verdict_for(db, "staging", wait_s=5)
        page_cache.invalidate("owner wrote")
        PC.verdict_for(db, "staging", wait_s=5)
        assert slow.calls == 2, slow.calls
    _with(body)


def test_5_direct_callers_are_evaluated_now_and_nothing_is_kept():
    def body():
        slow = _Slow(ready=True, delay=0)
        P.live_readiness = slow
        db = object()
        v, meta = PC.verdict_for(db, "staging")
        assert v["ready"] is True and meta["evaluating"] is False
        PC.verdict_for(db, "staging")
        assert slow.calls == 2 and not PC._verdicts, (slow.calls, PC._verdicts)
    _with(body)


def test_6_the_press_still_evaluates_live():
    import inspect

    src = inspect.getsource(PC.press)
    assert "verdict_for" not in src and "_verdicts" not in src, "the press reads the cache"
    assert "record_transition" in src
    rt = inspect.getsource(P.record_transition)
    assert "_readiness_at_transition" in rt


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    assert tests, "no tests collected"
    failed = 0
    for t in tests:
        try:
            t()
            print(f"OK   {t.__name__}")
        except Exception as exc:  # noqa: BLE001
            failed += 1
            print(f"FAIL {t.__name__} {exc!r}")
    print(f"{len(tests) - failed}/{len(tests)} passing")
    sys.exit(1 if failed else 0)
