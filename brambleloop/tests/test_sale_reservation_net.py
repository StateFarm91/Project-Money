"""19I44-RESERVATION-NET: a held admission reservation counts only what its gallery has not
spent yet. The gallery's spend is in the month ledger already, so counting the full CA$6 cap
as well counted the same dollars twice (production 2026-11-29: CA$5.10 over three runs).

Pinned here:
1. A held run with CA$2 spent adds only cap - 2 to the held total.
2. Spend at or above the cap floors at 0 (never negative, never frees other budget).
3. An unreadable gallery run subtracts nothing (the stricter side).
4. With the net reading, a release that the double count refused is admitted, and one that
   would really cross the ceiling still is not.

Run: cd brambleloop && PYTHONPATH=src:tests $PY tests/test_sale_reservation_net.py
"""
from __future__ import annotations

import _tmp; _tmp.install()  # noqa: E702
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))

import test_sale_pipeline as T  # noqa: E402

from brambleloop.publish import sale_pipeline as SPL  # noqa: E402

V = T.VERSION


def _held(db, slug, rel):
    T._row(db, slug, rel, state=SPL.GALLERY, reservation="held",
           reserved_cad=SPL._per_listing_cap())


def _with_spend(spend: dict, fn):
    real = SPL.image_run
    SPL.image_run = lambda _db, slug, version, release: (
        spend[slug] if isinstance(spend.get(slug), dict) else
        (_ for _ in ()).throw(RuntimeError("unreadable")) if spend.get(slug) == "boom"
        else None)
    try:
        return fn()
    finally:
        SPL.image_run = real


def _net(db, spend):
    def go():
        sp = SPL._gallery_spend(db)
        with db.session() as s:
            return round(SPL._held_net(s, sp), 2)
    return _with_spend(spend, go)


def test_1_spent_dollars_are_not_counted_twice():
    db = T._db()
    cap = SPL._per_listing_cap()
    _held(db, "a", "r1")
    _held(db, "b", "r2")
    got = _net(db, {"a": {"spent_cad": 2.0}})
    assert got == round(2 * cap - 2.0, 2), got


def test_2_overspend_floors_at_zero():
    db = T._db()
    cap = SPL._per_listing_cap()
    _held(db, "a", "r1")
    _held(db, "b", "r2")
    got = _net(db, {"a": {"spent_cad": cap + 5}})
    assert got == round(cap, 2), got


def test_3_unreadable_subtracts_nothing():
    db = T._db()
    cap = SPL._per_listing_cap()
    _held(db, "a", "r1")
    assert _net(db, {"a": "boom"}) == round(cap, 2)
    with db.session() as s:
        assert round(SPL._held_reservations(s), 2) == round(cap, 2)


def test_4_admission_uses_the_net_reading():
    db = T._db()
    cap = SPL._per_listing_cap()
    _held(db, "a", "r1")
    T._row(db, "core-x", "r3", state=SPL.AWAITING_ADMISSION, core=True, ev_score=9.0)
    real = SPL._month_budget
    try:
        # spent 100 - 2cap + 1 (ledger includes a's CA$2): double count would refuse
        SPL._month_budget = lambda _db: (100.0 - 2 * cap + 1.0, 100.0, "")
        got = _with_spend({"a": {"spent_cad": 2.0}},
                          lambda: SPL.try_admit(db, SPL.run_key("core-x", V, "r3")))
        assert got["admitted"], got
        T._row(db, "core-y", "r4", state=SPL.AWAITING_ADMISSION, core=True, ev_score=9.0)
        SPL._month_budget = lambda _db: (100.0 - cap, 100.0, "")
        got = _with_spend({"a": {"spent_cad": 2.0}},
                          lambda: SPL.try_admit(db, SPL.run_key("core-y", V, "r4")))
        assert not got["admitted"] and got["blocker"] == "budget_ceiling", got
    finally:
        SPL._month_budget = real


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
