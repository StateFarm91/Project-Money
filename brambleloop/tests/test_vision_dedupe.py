"""19I46-VISION-DEDUPE: an identical vision request from a later gallery-analysis or regate job
is served from the earlier job's paid answer and bills nothing.

Production 4ba702466 (2026-11-29 18:41Z): `paid_call_dedupe` read 27 repeated billed requests,
nearly all `anthropic.vision` from intel.gallery_analysis (the same fingerprint billed in jobs
97100, 97477, 97742, 100674) and creative.regate, spending the vision daily ceiling that the
product photography needed.
"""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import _tmp; _tmp.install()  # noqa: E402,E702

from r2_autonomy_harness import boot  # noqa: E402

from brambleloop.gateway import paid_calls as PC  # noqa: E402


def _job(db, job_type: str, n: int) -> int:
    from brambleloop.queue.durable import JobQueue

    return JobQueue(db).enqueue("intel", job_type, {}, idempotency_key=f"visdd:{n}").id


def _ask(db, n: int, job_type: str, sent: list, fp: str = "f" * 64):
    job_id = _job(db, job_type, n)
    job = SimpleNamespace(id=job_id, job_type=job_type, agent="a", attempts=1,
                          lease_token=None, leased_by="w")

    def call():
        sent.append(n)
        return {"verdict": "pass", "asked_by": n}

    with PC.job_scope(db, job):
        return PC.guarded("anthropic.vision", fp, call, encode=dict, decode=dict,
                          classify=lambda exc: PC.DECLINED)


def _two_jobs(job_type: str):
    db = boot("visdd-")
    sent: list = []
    first = _ask(db, 1, job_type, sent)
    second = _ask(db, 2, job_type, sent)
    return sent, first, second


def test_gallery_analysis_reads_the_same_gallery_once():
    sent, first, second = _two_jobs("intel.gallery_analysis")
    assert sent == [1] and second == first


def test_regate_does_not_rebuy_the_same_verdict():
    sent, first, second = _two_jobs("creative.regate")
    assert sent == [1] and second == first


def test_a_different_request_is_still_asked():
    db = boot("visdd-")
    sent: list = []
    _ask(db, 1, "intel.gallery_analysis", sent, fp="a" * 64)
    _ask(db, 2, "intel.gallery_analysis", sent, fp="b" * 64)
    assert sent == [1, 2]


def test_a_job_type_outside_the_list_is_unchanged():
    sent, _first, _second = _two_jobs("some.other_job")
    assert sent == [1, 2]


def test_mutation_without_the_window_rebills():
    saved = dict(PC.CROSS_JOB_REPLAY)
    PC.CROSS_JOB_REPLAY.pop("intel.gallery_analysis")
    try:
        sent, _f, _s = _two_jobs("intel.gallery_analysis")
        assert sent == [1, 2]
    finally:
        PC.CROSS_JOB_REPLAY.clear()
        PC.CROSS_JOB_REPLAY.update(saved)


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
