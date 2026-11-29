"""19I44-STALE-HALT: a gallery parked by the for-sale admission only on a halt that has since
resolved gets a fresh listing package within the hour (production 2026-11-29: three releases
waited for the 6-hourly package sweep after their halt had cleared).

Pinned here (`publish.sale_pipeline.stale_halt_repackages`):
1. Parked only on "halted (#173)" / "rebuild outstanding (#172)" and staleness now clear:
   one `listing.package` event for exactly that release, keyed per release and hour.
2. The halt still open: nothing is enqueued.
3. Any other non-image blocker (e.g. missed window #297): nothing is enqueued.
4. A run that is not parked, or an admitted release: nothing is enqueued.
5. Unreadable admission: nothing is enqueued, no exception escapes.
6. The hourly sweep handler calls it (wiring, asserted on the source).

Run: cd brambleloop && PYTHONPATH=src:tests $PY tests/test_sale_stale_halt.py
"""
from __future__ import annotations

import inspect
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from brambleloop.publish import release_gates as RG  # noqa: E402
from brambleloop.publish import sale_pipeline as SPL  # noqa: E402
from brambleloop.visual import image_production as IP  # noqa: E402

REL = "a" * 64
HALT = {"source": "release_gates.for_publish",
        "why": "halted (#173): 1 open publication-halting incident(s): stale"}
REBUILD = {"source": "release_gates.for_publish", "why": "rebuild outstanding (#172): x"}
MISSED = {"source": "release_gates.for_publish", "why": "missed window (#297): late"}


def _run(*, state=IP.SALE_WAITING, adm=None, stale=(), boom=False):
    saved = (SPL.candidates, IP.get_run, IP.sale_admission, RG.staleness)
    SPL.candidates = lambda db: [("slug-a", "1.0.0", REL)]
    IP.get_run = lambda db, key: {"state": state}

    def admission(db, slug, version, release):
        if boom:
            raise RuntimeError("unreadable")
        return adm
    IP.sale_admission = admission
    RG.staleness = lambda db, slug: {"reasons": list(stale)}
    sent = []
    try:
        out = SPL.stale_halt_repackages(None, lambda *a: sent.append(a), hour="2026112915")
    finally:
        SPL.candidates, IP.get_run, IP.sale_admission, RG.staleness = saved
    return out, sent


def _no(blockers):
    return {"admitted": False, "why": "x", "non_image_blockers": blockers}


def test_1_a_resolved_halt_repackages_once_per_hour():
    out, sent = _run(adm=_no([HALT, REBUILD]))
    assert len(sent) == 1, sent
    agent, jt, inputs, key = sent[0]
    assert (agent, jt) == ("listing", "listing.package")
    assert inputs == {"slug": "slug-a", "version": "1.0.0", "release": REL}
    assert key.endswith(":h2026112915") and "slug-a@1.0.0" in key
    assert out and out[0]["key"] == key


def test_2_a_halt_still_open_enqueues_nothing():
    _, sent = _run(adm=_no([HALT]), stale=[HALT["why"]])
    assert not sent


def test_3_any_other_blocker_enqueues_nothing():
    _, sent = _run(adm=_no([HALT, MISSED]))
    assert not sent
    _, sent = _run(adm=_no([{"source": "listing.copy", "why": "halted (#173) lookalike"}]))
    assert not sent


def test_4_not_parked_or_admitted_enqueues_nothing():
    _, sent = _run(state="reference_preparation", adm=_no([HALT]))
    assert not sent
    _, sent = _run(adm={"admitted": True})
    assert not sent


def test_5_unreadable_enqueues_nothing():
    out, sent = _run(boom=True)
    assert not sent and out == []


def test_6_the_hourly_sweep_calls_it():
    from brambleloop.runtime import sale_pipeline_ops as OPS

    src = inspect.getsource(OPS.handle_sale_pipeline_sweep)
    assert "stale_halt_repackages" in src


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
