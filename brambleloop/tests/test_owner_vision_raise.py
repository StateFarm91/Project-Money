"""D-OWNER-VISION-RAISE: the owner's 2026-11-29 "Raise" (answering "raise vision to 5":
both vision vendors CA$2 -> CA$5/day).

Pinned here (`ops.owner_directives`):
1. A live CA$2/day row of each vision vendor is amended to CA$5/day once, after the decision,
   audited as `owner_directive.amended` naming D-OWNER-VISION-RAISE.
2. Before the decision time nothing is amended.
3. Monthly (CA$10) and per gallery (CA$1) are untouched; the row still authorises.
4. Nothing wider than CA$5/day authorises; FLUX is unchanged.

Run: cd brambleloop && python3 tests/test_owner_vision_raise.py
"""
from __future__ import annotations

import _tmp; _tmp.install()  # noqa: E702
import os
import sys
import tempfile
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from brambleloop.gateway import paid_provider_gate as G  # noqa: E402
from brambleloop.ops import owner_directives as D  # noqa: E402

DECIDED = datetime(2026, 11, 29, 16, 15, tzinfo=timezone.utc)
VISION = (("openai-vision", "vision"), ("anthropic-vision", "vision"))


def _db():
    from brambleloop.core.db import Database

    d = tempfile.mkdtemp(prefix="bl-vr-")
    db = Database(f"sqlite:///{d}/t.db")
    db.create_all()
    G.ensure_tables(db)
    return db


def _seed_old(db):
    """The rows as production wrote them: CA$2/day each."""
    from sqlalchemy import select

    D.apply(db, now=datetime(2026, 11, 28, 17, 0, tzinfo=timezone.utc))
    with db.session() as s:
        for r in s.scalars(select(G.PaidProviderActivation)):
            if (r.provider, r.scope) in VISION:
                r.daily_ceiling_cad = 2.0


def _rows(db):
    from sqlalchemy import select

    with db.session() as s:
        return {(r.provider, r.scope): (float(r.daily_ceiling_cad),
                                        float(r.monthly_ceiling_cad),
                                        float(r.per_gallery_cad), D.authorises(r))
                for r in s.scalars(select(G.PaidProviderActivation))}


def _amends(db):
    from sqlalchemy import select

    from brambleloop.core.models import AuditLog

    with db.session() as s:
        return [(a.artifact, dict(a.detail or {}).get("decision")) for a in s.scalars(
            select(AuditLog).where(AuditLog.action == D.AMEND_ACTION))]


def test_1_amended_once_after_the_decision():
    db = _db()
    _seed_old(db)
    out = D.apply(db, now=DECIDED + timedelta(minutes=5))
    got = {a["activation"] for a in out.get("amended", [])}
    assert got == {"openai-vision:vision", "anthropic-vision:vision"}, out
    rows = _rows(db)
    for t in VISION:
        assert rows[t] == (5.0, 10.0, 1.0, True), rows[t]
    again = D.apply(db, now=DECIDED + timedelta(hours=1))
    assert not again.get("amended"), again
    am = _amends(db)
    assert sorted(a for a, _ in am if a.endswith(":vision")) == [
        "anthropic-vision:vision", "openai-vision:vision"], am
    assert all(d == "D-OWNER-VISION-RAISE" for a, d in am if a.endswith(":vision")), am


def test_2_nothing_before_the_decision():
    db = _db()
    _seed_old(db)
    D.apply(db, now=DECIDED - timedelta(minutes=5))
    rows = _rows(db)
    for t in VISION:
        assert rows[t][0] == 2.0, rows[t]


def test_3_monthly_and_gallery_untouched_and_flux_unchanged():
    assert D.ACTIVATIONS[("openai-vision", "vision")] == {
        "daily_ceiling_cad": 5.0, "monthly_ceiling_cad": 10.0, "per_gallery_cad": 1.0}
    assert D.ACTIVATIONS[("anthropic-vision", "vision")] == {
        "daily_ceiling_cad": 5.0, "monthly_ceiling_cad": 10.0, "per_gallery_cad": 1.0}
    assert D.ACTIVATIONS[("flux-3-image", "generation")] == {
        "daily_ceiling_cad": 10.0, "monthly_ceiling_cad": 40.0, "per_gallery_cad": 6.0}
    for t in VISION:
        assert D.AMENDMENTS[t]["fields"] == ("daily_ceiling_cad",)


def test_4_wider_than_five_authorises_nothing():
    db = _db()
    _seed_old(db)
    from sqlalchemy import select

    with db.session() as s:
        for r in s.scalars(select(G.PaidProviderActivation)):
            if (r.provider, r.scope) in VISION:
                r.daily_ceiling_cad = 5.5
    for t in VISION:
        assert _rows(db)[t][3] is False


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
