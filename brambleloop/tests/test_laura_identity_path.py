"""LAURA-IDENTITY-PATH (19i37).

Part 1, STALE-JUDGE-REVERIFY. Production 2026-11-28T20:40Z (19i36): hexagon-coaster-set frames
62-68 still read realism/anatomy "the vision judge (image_vision) is unfunded; nothing was
called" and motif_fidelity "... refused the comparison (not_activated_by_owner)". Those are
readings never made. A blocked run whose stored frames carry them is re-verified ONCE per
`stale_judge_version()`, only while a vision route is usable and its daily headroom covers
the frames. It generates nothing (`no_repair`), and MAX_RESTARTS binds.

Part 2, D-OWNER-LAURA-REVIEW: ruled by the owner on 2026-11-29 ("Yes"). Tests toggle it with `_Ruled`/`_Unruled`. With
the ruling absent, nothing changes. With it (set only inside these tests), a Laura frame whose
identity is HOLD only because the biometric floor is unqualified reads identity PASS only on
the owner's step-up review of those exact bytes, and that review satisfies her publication
gate.

Fixtures only; nothing generates, nothing is paid. Run:
cd brambleloop && PYTHONPATH=src:tests $PY tests/test_laura_identity_path.py
"""
from __future__ import annotations

import _tmp; _tmp.install()  # noqa: E702
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))

import test_image_method_redrive as T  # noqa: E402

from brambleloop.visual import identity_gate as IG  # noqa: E402
from brambleloop.visual import image_production as IP  # noqa: E402
from brambleloop.visual.image_records import ImageCandidate, ImageProductionRun  # noqa: E402

UNFUNDED = ("photographic realism not judged: the vision judge (image_vision) is unfunded; "
            "nothing was called")
UNACTIVATED = ("motif fidelity unmeasurable: the paid-provider gate refused the comparison "
               "(not_activated_by_owner), nothing was sent")
CARD_REASON = ("hero: FAIL (failed ['product_truth'], unknown ['realism']); detail: UNKNOWN "
               "(failed [], unknown ['realism', 'motif_fidelity'])")


# ---------------------------------------------------------------- part 1

def _stale_run(db, slug="hexagon-coaster-set", *, stage="owner_card", reason=CARD_REASON,
               why=UNFUNDED):
    key = IP.run_key(slug, "1.0.0", f"{slug}-release") + IP.ROUTE_SUFFIX
    with db.session() as s:
        s.add(ImageProductionRun(run_key=key, slug=slug, version="1.0.0",
                                 release=f"{slug}-release", listing=slug, stage=stage,
                                 status="blocked", blocked_reason=reason, stages={},
                                 generation_calls=9, spent_cad=1.27, attempts_exhausted=True))
        for i, role in enumerate(("hero", "detail")):
            s.add(ImageCandidate(
                sha256=f"{i + 7:064x}", run_key=key, method="autonomous",
                provenance_kind="ai_generated_autonomous", slug=slug, version="1.0.0",
                release=f"{slug}-release", listing=slug, role=role, stage="remaining_roles",
                attempt=1, technical_status="UNKNOWN", outcome="unverified",
                checks={"realism": {"status": "UNKNOWN", "why": why},
                        "motif_fidelity": {"status": "UNKNOWN", "why": UNACTIVATED}}))
    return key


class _Route:
    def __init__(self, usable=True, headroom=True):
        self.usable, self.headroom = usable, headroom

    def __enter__(self):
        self.saved = IP._vision_route_usable_read, IP._vision_headroom
        IP._vision_route_usable_read = lambda db: self.usable
        IP._vision_headroom = lambda db, n: (self.headroom, "" if self.headroom else
                                             "fixture: no headroom today")
        return self

    def __exit__(self, *exc):
        IP._vision_route_usable_read, IP._vision_headroom = self.saved


def test_unmade_readings_are_recognised_and_verdicts_are_not():
    assert IP.stale_reading({"status": "UNKNOWN", "why": UNFUNDED})
    assert IP.stale_reading({"status": "UNKNOWN", "why": UNACTIVATED})
    assert not IP.stale_reading({"status": "FAIL", "why": UNFUNDED})
    assert not IP.stale_reading({"status": "UNKNOWN", "why": "craft texture unclear"})
    db = T._db()
    key = _stale_run(db)
    with db.session() as s:
        assert IP.stale_judge_roles(s, key) == ["detail", "hero"]


def test_a_blocked_run_is_re_verified_once_and_generates_nothing():
    db = T._db()
    key = _stale_run(db)
    calls = []
    with _Route():
        out = IP.redrive_capability_blocked(db, follow=T._follow(calls))
    assert len(calls) == 1, out
    inputs = calls[0][0]
    assert inputs["stage"] == "verification" and inputs["reverify"] and inputs["no_repair"]
    row = T._row(db, key)
    assert row["calls"] == 9 and abs(row["spent"] - 1.27) < 1e-9          # nothing generated
    h = row["stages"][IP.RESTART_KEY]["history"][-1]
    assert h["by"] == IP.STALE_JUDGE_BY and h["verify_version"] == IP.stale_judge_version()
    # the readback names it while blocked, and once done it is not due again
    T._reblock(db, key, CARD_REASON)
    with db.session() as s:
        r = s.get(ImageProductionRun, 1)
        r.stage = "owner_card"
    with _Route():
        IP.redrive_capability_blocked(db, follow=T._follow(calls))
    assert len(calls) == 1, "once per version"
    ev = IP.redrive_readback(db.session().__enter__())
    v = ev["runs"][key]
    assert v["kind"] == "stale_judge_reverify" and v["refused"] == "already_redriven", v


def test_no_usable_route_or_no_headroom_waits_and_spends_nothing():
    for route in (_Route(usable=False), _Route(headroom=False)):
        db = T._db()
        _stale_run(db)
        calls = []
        with route:
            out = IP.redrive_capability_blocked(db, follow=T._follow(calls))
        assert calls == [] and out["waiting"], out


def test_max_restarts_binds_and_other_blocks_are_not_taken():
    db = T._db()
    key = _stale_run(db)
    with db.session() as s:
        r = s.get(ImageProductionRun, 1)
        r.stages = {IP.RESTART_KEY: {"epoch": IP.MAX_RESTARTS, "history": [
            {"epoch": i + 1, "at": datetime.now(timezone.utc).isoformat(), "by": "x",
             IP.HISTORY_METHOD_KEY: IP.current_method_version()}
            for i in range(IP.MAX_RESTARTS)]}}
        r.restarts = IP.MAX_RESTARTS
    calls = []
    with _Route():
        IP.redrive_capability_blocked(db, follow=T._follow(calls))
    assert calls == []
    # a budget stop, a structural block and an anchor stage are never this redrive's
    for reason, stage in (("budget stop: something", "owner_card"),
                          (CARD_REASON, "fidelity_gate")):
        db = T._db()
        _stale_run(db, stage=stage, reason=reason)
        assert not IP._stale_judge_candidate(db, IP.run_key("hexagon-coaster-set", "1.0.0",
                                             "hexagon-coaster-set-release") + IP.ROUTE_SUFFIX,
                                             reason)


def test_the_verification_stage_buys_no_repair_on_this_redrive():
    import inspect

    src = inspect.getsource(IP._run_stage)
    assert 'failing and round_ < MAX_REPAIR_ROUNDS and not inputs.get("no_repair")' in src


# ---------------------------------------------------------------- part 2

ELIGIBLE = {"status": "UNKNOWN", "verdict": "HOLD", "band": IG.BAND_REVIEW,
            "validity": IG.VALID, "conditioning_proven": True, "failed": [],
            "judge_agreement": {"state": "agree", "reading": "laura", "judges": 2},
            "judges": ["image_vision:claude-sonnet", "image_vision_openai:gpt-4.1-2025-04-14"],
            "biometric": {"status": "UNMEASURED"},
            "hold_reasons": ["the biometric method is not production-qualified "
                             "(certification None)"],
            "why": "borderline -- held for human review"}
SHA = "ab" * 32


class _Ruled:
    """The ruling in force (as shipped since 2026-11-29); restores the shipped table after."""
    def __enter__(self):
        self._saved = dict(IG.OWNER_RULINGS)
        IG.OWNER_RULINGS[IG.LAURA_REVIEW_RULING] = {
            "decided_at": datetime(2026, 11, 28, tzinfo=timezone.utc),
            "owner_words": "TEST FIXTURE: not the owner's ruling"}
        return self

    def __exit__(self, *exc):
        IG.OWNER_RULINGS.clear()
        IG.OWNER_RULINGS.update(self._saved)


class _Unruled:
    """No ruling in force (the behaviour before the owner ruled); restores the shipped table."""
    def __enter__(self):
        self._saved = dict(IG.OWNER_RULINGS)
        IG.OWNER_RULINGS.pop(IG.LAURA_REVIEW_RULING, None)
        return self

    def __exit__(self, *exc):
        IG.OWNER_RULINGS.clear()
        IG.OWNER_RULINGS.update(self._saved)


def _review(db, sha=SHA, *, decision="confirmed_same_person", step_up=True,
            reviewer="owner:test"):
    rid = IG.open_review(db, product_class="laura_generated_frame", subject=f"run#{sha[:12]}",
                         gate={"review_required": True, "band": IG.BAND_REVIEW, "why": "x"},
                         image_sha256=sha)
    IG.resolve(db, rid, decision=decision, reviewer=reviewer, step_up=step_up, via="test")
    return rid


def test_the_shipped_table_carries_exactly_the_owners_ruling():
    # D-OWNER-LAURA-REVIEW: the owner answered "Yes" on 2026-11-29; in force from then, not before.
    assert set(IG.OWNER_RULINGS) == {IG.LAURA_REVIEW_RULING}
    r = IG.OWNER_RULINGS[IG.LAURA_REVIEW_RULING]
    assert r["owner_words"] == "Yes"
    assert r["decided_at"] == datetime(2026, 11, 29, 3, 20, tzinfo=timezone.utc)
    assert IG.laura_review_ruled(datetime(2026, 11, 29, 4, 0, tzinfo=timezone.utc))
    assert not IG.laura_review_ruled(datetime(2026, 11, 29, 3, 0, tzinfo=timezone.utc))


def test_without_the_ruling_nothing_changes_even_with_a_confirmed_step_up_review():
    db = T._db()
    _review(db)
    assert IG.review_eligible(ELIGIBLE)[0]
    with _Unruled():
        assert IG.owner_review_identity(db, SHA, ELIGIBLE) is None


def test_on_only_with_the_ruling_and_a_step_up_review_of_these_exact_bytes():
    db = T._db()
    with _Ruled():
        assert IG.owner_review_identity(db, SHA, ELIGIBLE) is None        # no review yet
        _review(db, step_up=False, reviewer="owner:test")
        assert IG.owner_review_identity(db, SHA, ELIGIBLE) is None        # no step-up
        _review(db, sha="cd" * 32)
        assert IG.owner_review_identity(db, SHA, ELIGIBLE) is None        # other bytes
        _review(db)
        got = IG.owner_review_identity(db, SHA, ELIGIBLE)
        assert got and got["status"] == "PASS" and got["ruling"] == IG.LAURA_REVIEW_RULING
        _review(db, decision="not_laura")                                # a later "no" wins
        assert IG.owner_review_identity(db, SHA, ELIGIBLE) is None


def test_only_a_hold_on_the_unqualified_floor_is_eligible():
    bad = [
        {**ELIGIBLE, "status": "FAIL", "verdict": "REFUSE"},                # drift
        {**ELIGIBLE, "failed": ["eyes"]},                                    # unread locked dim
        {**ELIGIBLE, "judges": ["image_vision_openai:gpt-4.1-2025-04-14",
                                "image_vision_openai:gpt-4.1-2025-04-14"]},  # one vendor
        {**ELIGIBLE, "judge_agreement": {"state": "disagree"}},
        {**ELIGIBLE, "hold_reasons": ELIGIBLE["hold_reasons"] + ["judges disagree"]},
        {**ELIGIBLE, "validity": IG.UNMEASURED},
        {**ELIGIBLE, "conditioning_proven": False},
        {**ELIGIBLE, "fixture_only": True},
    ]
    assert len(bad) == 8
    for c in bad:
        assert not IG.review_eligible(c)[0], c
    db = T._db()
    with _Ruled():
        _review(db)
        assert bad
        for c in bad:
            assert IG.owner_review_identity(db, SHA, c) is None, c


def test_a_step_up_review_needs_an_owner():
    db = T._db()
    rid = IG.open_review(db, product_class="x", subject="s",
                         gate={"review_required": True, "why": "x"}, image_sha256=SHA)
    try:
        IG.resolve(db, rid, decision="confirmed_same_person", reviewer="agent:bot",
                   step_up=True)
        raise AssertionError("a non-owner claimed a step-up review")
    except ValueError:
        pass


def test_the_gallery_card_approval_records_the_review_only_under_the_ruling():
    from brambleloop.visual import laura_approval as LA

    db = T._db()
    key = "imgprod:laura-run"
    with db.session() as s:
        s.add(ImageCandidate(sha256=SHA, run_key=key, method="autonomous",
                             provenance_kind="ai_generated_autonomous", slug="x", version="1",
                             release="r", listing="x", role="lifestyle", stage="s", attempt=1,
                             technical_status="UNKNOWN", outcome="unverified",
                             laura_present=True, checks={"identity": dict(ELIGIBLE)}))
    decided = {"run_key": key, "frames": [SHA]}
    with _Unruled():
        assert LA._record_identity_reviews(db, decided, actor="owner:test", via="route") == []
    assert IG.owner_confirmed_review(db, SHA) is None
    with _Ruled():
        got = LA._record_identity_reviews(db, decided, actor="owner:test", via="route")
        assert got and got[0]["recorded"], got
        assert IG.owner_review_identity(db, SHA, ELIGIBLE)["status"] == "PASS"


def test_the_gallery_matrix_reads_identity_and_publication_from_the_review_only_when_ruled():
    from brambleloop.visual import gallery_persist as GP

    db = T._db()
    with db.session() as s:
        s.add(ImageCandidate(sha256=SHA, run_key="imgprod:laura-run", method="autonomous",
                             provenance_kind="ai_generated_autonomous", slug="x", version="1",
                             release="r", listing="x", role="lifestyle", stage="s", attempt=1,
                             technical_status="UNKNOWN", outcome="unverified",
                             laura_present=True, checks={"identity": dict(ELIGIBLE)}))
    row = GP._row_of(db, 1)
    _review(db)
    with _Unruled():
        off = GP.frame_matrix(db, row, job="LIFESTYLE", laura_expected=True)["gates"]
    assert off["identity"]["status"] == GP.UNMEASURED, off["identity"]
    assert off["laura_publication"]["status"] == GP.UNMEASURED
    with _Ruled():
        on = GP.frame_matrix(db, row, job="LIFESTYLE", laura_expected=True)["gates"]
    assert on["identity"]["status"] == GP.PASS and on["identity"]["basis"] == IG.REVIEW_BASIS
    assert on["laura_publication"]["status"] == GP.PASS
    # every other gate is untouched by the review
    assert {k: v["status"] for k, v in on.items() if k not in ("identity",
            "laura_publication", "exception_route")} == \
        {k: v["status"] for k, v in off.items() if k not in ("identity",
         "laura_publication", "exception_route")}


if __name__ == "__main__":
    failed = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn) and fn.__module__ == __name__:
            try:
                fn()
                print(f"OK   {name}")
            except Exception:  # noqa: BLE001
                import traceback

                failed += 1
                print(f"FAIL {name}")
                traceback.print_exc()
    print(f"{failed} failed")
    sys.exit(1 if failed else 0)
