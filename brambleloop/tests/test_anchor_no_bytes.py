"""19I44-ANCHOR-NO-BYTES: a provider-error product anchor (no image) is never the anchor the
fidelity gate judges. Production 2026-11-29 (market-basket-small, campaign route): the only
anchor was a provider error, `_best` ranked it (UNKNOWN before FAIL) and the run blocked as
"product fidelity cannot be verified ... UNKNOWN on ?. Unknown: []".

Pinned here (`visual.image_production.run_stage`, stage `fidelity_gate`):
1. Only imageless anchors and attempts left: back to product_generation, not blocked.
2. Only imageless anchors and no attempts left: blocked, exhausted, naming provider errors.
3. A judged FAIL anchor next to an imageless one: the FAIL is what is judged (the repair
   loop continues as before), never "UNKNOWN on ?".
4. `_imageless_anchor_ids` names exactly the byte-less provider errors.

Run: cd brambleloop && PYTHONPATH=src:tests $PY tests/test_anchor_no_bytes.py
"""
from __future__ import annotations

import _tmp; _tmp.install()  # noqa: E702
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))

import test_image_fidelity_2 as T  # noqa: E402

from brambleloop.visual import image_production as IP  # noqa: E402
from brambleloop.visual.image_records import ImageCandidate, ImageProductionRun  # noqa: E402

SLUG = T.COASTERS
REL = f"{SLUG}-83b5db1f2cb4"


def _setup(n_fail=0, n_empty=1):
    db = T._db()
    T._vision(db)
    key = IP.run_key(SLUG, "1.2.1", REL, route=IP.SP.FLUX_ROUTE)
    with db.session() as s:
        s.add(ImageProductionRun(run_key=key, slug=SLUG, version="1.2.1", release=REL,
                                 listing=SLUG, stage="fidelity_gate", status="running",
                                 stages={}, generation_calls=n_fail + n_empty, spent_cad=0.1))
        a = 0
        for _ in range(n_fail):
            a += 1
            s.add(ImageCandidate(
                sha256=f"{a:064x}", run_key=key, method="autonomous",
                provenance_kind="ai_generated_autonomous", slug=SLUG, version="1.2.1",
                release=REL, listing=SLUG, role=IP.ANCHOR_ROLE, stage="product_generation",
                attempt=a, checks={"product_truth": {"status": "FAIL", "fidelity": {
                    "status": "FAIL", "failed": ["coaster:sides"], "codes": ["X"]}}},
                technical_status="FAIL", outcome="rejected"))
        for _ in range(n_empty):
            a += 1
            s.add(ImageCandidate(
                sha256="", run_key=key, method="autonomous",
                provenance_kind="ai_generated_autonomous", slug=SLUG, version="1.2.1",
                release=REL, listing=SLUG, role=IP.ANCHOR_ROLE, stage="product_generation",
                attempt=a, checks={"provider": {"why": "flux poll 500: upstream"}},
                technical_status="UNKNOWN", outcome="provider_error",
                failure_categories=["provider_error"]))
    return db, key


def _stage(db):
    saved = (IP._spend_admitted, IP._sale_owned, IP.sale_admission)
    IP._spend_admitted = lambda *a, **k: True
    IP._sale_owned = lambda *a, **k: False
    IP.sale_admission = lambda *a, **k: {"admitted": True}
    nxt = []
    try:
        IP.run_stage(db, {"slug": SLUG, "version": "1.2.1", "release": REL,
                          "stage": "fidelity_gate", "round": 0, "route": IP.SP.FLUX_ROUTE},
                     follow=T._follow(nxt), generator=None, judges=object())
    finally:
        IP._spend_admitted, IP._sale_owned, IP.sale_admission = saved
    return nxt


def test_1_imageless_only_with_attempts_left_regenerates():
    db, key = _setup(n_fail=0, n_empty=1)
    nxt = _stage(db)
    run = IP.get_run(db, key)
    assert run["state"] != "blocked", run
    assert nxt and nxt[0][0]["stage"] == "product_generation", nxt


def test_2_imageless_only_and_no_attempts_left_blocks_honestly():
    db, key = _setup(n_fail=0, n_empty=3)
    nxt = _stage(db)
    run = IP.get_run(db, key)
    assert run["state"] == "blocked" and nxt == [], (run, nxt)
    assert "provider error" in (run.get("blocked_reason") or ""), run
    assert "UNKNOWN on ?" not in (run.get("blocked_reason") or "")


def test_3_a_judged_fail_is_what_is_judged():
    db, key = _setup(n_fail=1, n_empty=1)
    nxt = _stage(db)
    run = IP.get_run(db, key)
    assert "UNKNOWN on ?" not in str(run.get("blocked_reason") or ""), run
    if run["state"] != "blocked":
        assert nxt and nxt[0][0]["stage"] == "product_generation", nxt


def test_4_imageless_ids():
    db, key = _setup(n_fail=2, n_empty=2)
    ids = IP._imageless_anchor_ids(db, key)
    assert len(ids) == 2, ids
    with db.session() as s:
        for i in ids:
            r = s.get(ImageCandidate, i)
            assert r.outcome == "provider_error" and not r.sha256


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
            import traceback

            traceback.print_exc()
            print(f"FAIL {t.__name__} {exc!r}")
    print(f"{len(tests) - failed}/{len(tests)} passing")
    sys.exit(1 if failed else 0)
