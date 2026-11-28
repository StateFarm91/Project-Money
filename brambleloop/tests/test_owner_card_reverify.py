"""OWNER-CARD-REVERIFY (19i36): an owner-card block of UNKNOWN frames is re-read once the vision
judges that left them UNKNOWN can answer.

Production readback 2026-11-28T17:58Z (19i35 live): hexagon-coaster-set@1.2.1 and its ~gallery
are blocked at `owner_card`, exhausted; every not-ready frame reads UNKNOWN on motif_fidelity,
realism, anatomy, identity and outfit (the unfunded-vision bug, fixed by VISION-GATE-ROUTE).
`redrive_eligibility` read kind none / final_block: no later fix would ever re-read those frames.

The real `redrive_capability_blocked`, `restartable`, `restart` and readback run on rows in the
real tables (the fidelity-route harness). The vision route and its headroom are fixture reads;
nothing generates and nothing is paid.

Run: cd brambleloop && PYTHONPATH=src:tests $PY tests/test_owner_card_reverify.py
"""
from __future__ import annotations

import _tmp; _tmp.install()  # noqa: E702 - per-process temp sandbox, removed at exit
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))

import test_image_fidelity_route as R  # noqa: E402  (its harness refuses the network)

from sqlalchemy import select  # noqa: E402

from brambleloop.visual import image_production as IP  # noqa: E402
from brambleloop.visual.image_records import ImageCandidate, ImageProductionRun  # noqa: E402

# The stored blocked_reason of both production coaster runs (/api/readback/galleries,
# 2026-11-28T17:58Z), verbatim for the roles quoted; stage owner_card, no FAIL.
REASON = ("hero: UNKNOWN (failed [], unknown ['motif_fidelity', 'realism']); "
          "colour_context: UNKNOWN (failed [], unknown ['motif_fidelity', 'realism']); "
          "lifestyle: UNKNOWN (failed [], unknown ['anatomy', 'body_proportions', 'identity', "
          "'motif_fidelity', 'outfit_consistency', 'realism'])")


def _owner_card_run(db, **kw):
    key = R._blocked(db, **kw)
    with db.session() as s:
        r = s.scalar(select(ImageProductionRun).where(ImageProductionRun.run_key == key))
        r.stage, r.blocked_reason, r.attempts_exhausted = "owner_card", REASON, True
        for i, role in enumerate(("hero", "colour_context", "lifestyle")):
            c = R._cand(key, r.slug, 10 + i, "UNKNOWN")
            c.role, c.stage = role, "lifestyle_generation"
            s.add(c)
    return key


def _reblock(db, key):
    with db.session() as s:
        r = s.scalar(select(ImageProductionRun).where(ImageProductionRun.run_key == key))
        r.status, r.blocked_reason, r.stage = "blocked", REASON, "owner_card"


def _attempts(db, key):
    with db.session() as s:
        roles = sorted({x for (x,) in s.execute(select(ImageCandidate.role).where(
            ImageCandidate.run_key == key))})
    return {role: IP._attempts(db, key, role) for role in roles}


class _Route:
    """The sweep's read-only vision pre-checks (fixture): the vendor the routed judge would use
    now (None: no usable route) and the vision route's daily headroom."""

    def __init__(self, vendor, headroom=True):
        self.vendor, self.headroom = vendor, headroom

    def __enter__(self):
        self.saved = IP._vision_route_read, IP._vision_headroom
        IP._vision_route_read = lambda db: (self.vendor, "fixture-model")
        IP._vision_headroom = lambda db, frames: (
            (True, "") if self.headroom else (False, "fixture: no vision headroom today"))
        return self

    def __exit__(self, *exc):
        IP._vision_route_read, IP._vision_headroom = self.saved
        return False


def _sweep(db):
    calls: list = []
    out = IP.redrive_capability_blocked(db, follow=R._follow(calls))
    return out, calls


def _mine(items, key):
    return [x for x in items if x.get("run_key") == key]


def test_1_the_block_is_an_owner_card_reverify_not_a_final_block():
    assert IP._redrive_kind(REASON, "owner_card") == "owner_card_reverify"
    assert "owner_card_reverify" in IP.REDRIVE_KINDS
    # a FAILed frame is not this redrive's: its attempts were spent on a failure
    assert IP._redrive_kind(REASON.replace("hero: UNKNOWN", "hero: FAIL", 1),
                            "owner_card") == "none"
    # a set-check-only block (no frame listed) is not either
    assert IP._redrive_kind("[{'kind': 'laura_lifestyle_missing'}]", "owner_card") == "none"
    db = R._db()
    key = _owner_card_run(db)
    with db.session() as s:
        v = IP.redrive_readback(s)["runs"][key]
    assert v["kind"] == "owner_card_reverify" and v["eligible"] and v["refused"] is None, v
    print("OK 1 owner-card UNKNOWN block: kind owner_card_reverify, due (was none/final_block)")


def test_2_with_no_usable_vision_route_it_waits_and_nothing_is_restarted():
    db = R._db()
    key = _owner_card_run(db)
    with _Route(None):
        out, calls = _sweep(db)
    assert calls == [] and _mine(out["restarted"], key) == [], out
    assert _mine(out["waiting"], key) and "UNKNOWN again" in _mine(out["waiting"], key)[0]["why"]
    with _Route("openai", headroom=False):
        out, calls = _sweep(db)
    assert calls == [] and "headroom" in _mine(out["waiting"], key)[0]["why"], out
    assert R._row(db, key)["status"] == "blocked"
    print("OK 2 no route / no headroom: waits, 0 restarts")


def test_3_once_the_route_answers_the_stored_frames_are_reverified_and_nothing_is_reset():
    db = R._db()
    key = _owner_card_run(db, calls=9, spent=0.63)
    before = _attempts(db, key)
    with _Route("openai"):
        out, calls = _sweep(db)
    got = _mine(out["restarted"], key)
    assert len(calls) == 1 and got and got[0]["resume_at"] == "verification", out
    assert got[0]["reverify"] is True and calls[0][0].get("reverify") is True, (got, calls)
    row = R._row(db, key)
    assert row["calls"] == 9 and abs(row["spent"] - 0.63) < 1e-9, "calls and spend carry over"
    assert _attempts(db, key) == before, "no attempt is reset or added"
    h = row["stages"][IP.RESTART_KEY]["history"][-1]
    assert h["by"] == IP.OWNER_CARD_REVERIFY_BY and h["resume_at"] == "verification", h
    assert h["verify_version"] == IP.owner_card_reverify_version("openai"), h
    assert IP.verify_redrive_version() in h["verify_version"]       # fidelity-checks/5 etc.
    print("OK 3 route usable: one reverify at verification; calls, spend, attempts unchanged")


def test_4_once_per_vision_key_and_again_when_the_vendor_changes():
    db = R._db()
    key = _owner_card_run(db)
    with _Route("openai"):
        _sweep(db)
    _reblock(db, key)
    with _Route("openai"):
        out, calls = _sweep(db)
    assert calls == [] and "already re-verified" in _mine(out["refused"], key)[0]["why"], out
    with db.session() as s:
        v = IP.redrive_readback(s)["runs"][key]
    assert v["refused"] == "already_redriven", v
    # D-OWNER-PHOTO-VISION: Anthropic vision becomes the routed judge -> one more re-read
    with _Route("anthropic"):
        out, calls = _sweep(db)
    assert len(calls) == 1 and _mine(out["restarted"], key), out
    _reblock(db, key)
    with _Route("anthropic"):
        out, calls = _sweep(db)
    assert calls == [], out
    print("OK 4 once per vision key; once more when the routed vendor changes")


def test_5_the_restart_cap_still_binds():
    db = R._db()
    key = _owner_card_run(db)
    with db.session() as s:
        r = s.scalar(select(ImageProductionRun).where(ImageProductionRun.run_key == key))
        st = dict(r.stages or {})
        st[IP.RESTART_KEY] = {"epoch": IP.MAX_RESTARTS, "history": [
            {"epoch": i + 1, "by": "owner:test", "reason": "earlier restart",
             IP.HISTORY_METHOD_KEY: IP.current_method_version()}
            for i in range(IP.MAX_RESTARTS)]}
        r.stages = st
    with _Route("openai"):
        out, calls = _sweep(db)
    assert calls == [] and not _mine(out["restarted"], key), out
    with db.session() as s:
        v = IP.redrive_readback(s)["runs"][key]
    assert v["refused"] == "max_restarts", v
    print("OK 5 MAX_RESTARTS binds")


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    tests.sort(key=lambda f: int(f.__name__.split("_")[1]))
    failures = 0
    for t in tests:
        try:
            t()
        except Exception as exc:  # noqa: BLE001
            failures += 1
            print(f"FAIL {t.__name__}: {type(exc).__name__}: {exc}"[:600])
    print(f"{len(tests) - failures} passed, {failures} failed")
    sys.exit(1 if failures else 0)
