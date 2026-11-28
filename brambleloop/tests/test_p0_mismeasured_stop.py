"""ENG-P0-PIPELINE: a watchlist arena is not stopped by radar slots that carry no concept.

Production readback (46908fe66, evidence 2026-11-28T06:04Z): factory_visibility.supply
last_admit {ready 7, admitted 0, waiting_on_research 7}; ready_by_pod garments 4 and hats 3,
both research `absent` / `gap_not_pursuing`; concepts_admitted 0 and cir.draft 0 every day
since 2026-11-22. The same two pods read `gap_not_pursuing` on 2026-11-21
(tests/test_supply_research.py docstring) and nothing reopened them.

Cause. `intel.watchlist.review` routes an open arena to the radar.score of the pool concepts
that match its pod, and stops the arena (`not_pursuing`, plus a creative_rejection lesson)
after MAX_FAILED_ATTEMPTS "measured" attempts without a promotion. For garments
(lattice-triangle-shawl, cropped-cardigan) and for hats (cloudline-baby-hat,
alpine-slouch-beanie) those matches are radar SLOTS that name a category and a price and
carry no concept at all, so #88 refuses them as "not a concept yet" before any other check
applies. `score_outcome` counted those refusals as measurements of the arena. Once stopped,
`concept_pool.research_status` (D-ENG-SUPPLY-FEED: `not_pursuing` closes the arena) withheld
the arena's research from the pool's own READY original concepts for good.

Fix. (1) `score_outcome` reads a #88 no-concept refusal (`preengineering.judged_no_concept`)
as `not_attempted`: the slot is still refused, the arena was not measured. (2)
`reopen_mismeasured_stops`, run by the daily comparison and by the review, re-judges a stop
this rule made from its attempts' own radar.score jobs; if fewer than MAX_FAILED_ATTEMPTS
are still measured failures, the gap moves `not_pursuing -> uncovered`, keeps only genuine
attempts and the stop's lesson is withdrawn with that evidence. No gate is changed: the
research floor, intake, originality and the pre-engineering gate judge everything after.

Every listing, shop, judgement and product here is a TEST FIXTURE.

Run: cd brambleloop && PYTHONPATH=src:tests python3 tests/test_p0_mismeasured_stop.py
"""
from __future__ import annotations

import _tmp; _tmp.install()  # noqa: E702 - per-process temp sandbox, removed at exit
import os
import sys
from datetime import timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))
os.environ.setdefault("BRAMBLELOOP_PHASE", "shadow")

import test_supply_feed as SF  # noqa: E402 - the nine-shop scan fixture and its comparisons
import test_w4_intelrec_watchlist as IW  # noqa: E402 - the enqueuer

from sqlalchemy import select  # noqa: E402
from sqlalchemy.orm.attributes import flag_modified  # noqa: E402

from brambleloop.core.models import CoverageGap, Job, JobStatus, Lesson  # noqa: E402
from brambleloop.creative import preengineering as PE  # noqa: E402
from brambleloop.intel import coverage  # noqa: E402
from brambleloop.intel import watchlist as W  # noqa: E402
from brambleloop.radar import concept_pool as P  # noqa: E402
from brambleloop.radar.opportunity import POOL, score_concept  # noqa: E402
from brambleloop.runtime.worker import Worker  # noqa: E402

NOW = SF.NOW
PLACEHOLDERS = ("lattice-triangle-shawl", "cropped-cardigan")   # the garments matches


def _gap(db, pod):
    with db.session() as s:
        g = s.scalar(select(CoverageGap).where(CoverageGap.benchmark_key == W.WATCHLIST_KEY,
                                               CoverageGap.pod == pod))
        return g.id, g.state, dict(g.evidence or {})


def _run_scores_and_settle(db):
    w = Worker(db, "p0-score", job_types=["radar.score"])
    while w.run_once():
        pass
    with db.session() as s:
        for j in s.scalars(select(Job).where(Job.job_type == "radar.score")):
            if j.finished_at is not None:
                j.finished_at = j.finished_at - W.SETTLE - timedelta(hours=1)


def _new_corroborator(db, gid, n):
    """A later daily comparison saw one more corroborating shop: the arena's fingerprint moves,
    so the next routed score is a new attempt, not a repeat measurement (N-3)."""
    with db.session() as s:
        row = s.get(CoverageGap, gid)
        ev = dict(row.evidence or {})
        ev["corroborated_by"] = list(ev.get("corroborated_by") or []) + [f"fixture-shop-{n}"]
        row.evidence = ev
        flag_modified(row, "evidence")


def _stop_garments_the_old_way(db):
    """The production state, made by the real review with the defect restored: placeholder
    refusals counted as measured attempts until the arena was stopped."""
    gid, state, _ev = _gap(db, "garments")
    assert state == coverage.UNCOVERED, state
    q = IW._enqueuer(db)
    real = PE.judged_no_concept
    PE.judged_no_concept = lambda gate: False
    try:
        for n in range(W.MAX_FAILED_ATTEMPTS + 1):
            W.review(db, enqueue=q, now=NOW)
            _run_scores_and_settle(db)
            if _gap(db, "garments")[1] == coverage.NOT_PURSUING:
                break
            _new_corroborator(db, gid, n)
        W.review(db, enqueue=q, now=NOW)
    finally:
        PE.judged_no_concept = real
    gid, state, ev = _gap(db, "garments")
    assert state == coverage.NOT_PURSUING, (state, ev.get("failed_attempts"))
    assert W._decision(db, gid)["last"] == "stopped_after_failures"
    return gid


def _state():
    db, _ev = SF._production_state()
    W.record_comparison(db, now=NOW)       # today's comparison: research fresh for the pool
    return db


# ---- the classification ----------------------------------------------------------------------

def test_a_placeholder_slot_is_judged_no_concept_and_a_real_concept_is_not():
    by = {s.slug: s for s in POOL}
    for slug in PLACEHOLDERS:
        gate = PE.gate_concept(None, score_concept(by[slug], NOW.date()).to_dict(),
                               today=NOW.date())
        assert gate["decision"] == PE.REFUSED and gate["failed"] == ["premise_thumbnail"]
        assert PE.judged_no_concept(gate), gate["reasons"]
        # the stored radar.score output keeps only failed/reasons, and is judged the same
        assert PE.judged_no_concept({k: gate[k] for k in ("failed", "reasons")})
    # a built concept refused on another check, or a #88 refusal of a concept that exists,
    # is a real judgement and is never read as "no concept"
    assert not PE.judged_no_concept({"failed": ["premise_thumbnail", "novelty"],
                                     "reasons": ["#88 premise_thumbnail: x is not a concept "
                                                 "yet", "#87 novelty: a near-duplicate"]})
    assert not PE.judged_no_concept({"failed": ["premise_thumbnail"],
                                     "reasons": ["#88 premise_thumbnail: the premise does "
                                                 "not read at thumbnail size"]})
    assert not PE.judged_no_concept({"failed": [], "reasons": []})
    assert not PE.judged_no_concept(None)


def test_placeholder_refusals_are_not_attempts_and_never_stop_an_arena():
    db = _state()
    gid, _s, _e = _gap(db, "garments")
    q = IW._enqueuer(db)
    decisions = []
    for n in range(W.MAX_FAILED_ATTEMPTS + 1):
        out = W.review(db, enqueue=q, now=NOW)
        decisions += [d["last"] for d in out["decisions"] if d.get("gap") == gid]
        _run_scores_and_settle(db)
        _new_corroborator(db, gid, n)
    out = W.review(db, enqueue=q, now=NOW)
    decisions += [d["last"] for d in out["decisions"] if d.get("gap") == gid]
    gid, state, ev = _gap(db, "garments")
    assert state == coverage.UNCOVERED, (state, decisions)
    assert not ev.get("failed_attempts"), ev.get("failed_attempts")
    assert "route_refused" in decisions, decisions
    with db.session() as s:
        assert s.scalar(select(Lesson).where(
            Lesson.evidence_ref == f"watchlist_gap:{gid}")) is None
        # the slots themselves are still refused by #88: no gate was relaxed
        for j in s.scalars(select(Job).where(Job.job_type == "radar.score",
                                             Job.idempotency_key.like(f"watchlist_score:{gid}:%"))):
            assert j.status == JobStatus.DONE and (j.outputs or {}).get("promoted") is False
            assert ((j.outputs or {}).get("gate") or {}).get("failed") == ["premise_thumbnail"]


# ---- production's state, reproduced and repaired --------------------------------------------

def test_reproduces_production_ready_garments_wait_on_a_stopped_arena():
    db = _state()
    _stop_garments_the_old_way(db)
    out = P.replenish(db, now=NOW, unit_cad=0.12)
    e = out["result"]["ready_by_pod"]["garments"]
    assert e["ready"] > 0 and e["research"] == P.RESEARCH_ABSENT, e
    assert e["why"] == "gap_not_pursuing", e
    assert not [r for r in P_rows(db) if r.state == P.ADMITTED and r.pod == "garments"]


def test_the_daily_comparison_reopens_the_mismeasured_stop_and_the_pool_admits():
    db = _state()
    gid = _stop_garments_the_old_way(db)
    with db.session() as s:
        lessons = [l.id for l in s.scalars(select(Lesson).where(
            Lesson.evidence_ref == f"watchlist_gap:{gid}",
            Lesson.subject == "creative_rejection"))]
    assert lessons, "the stop published its lesson"
    got = W.record_comparison(db, now=NOW)
    assert {"gap": gid, "pod": "garments"} in got["reopened"], got["reopened"]
    gid, state, ev = _gap(db, "garments")
    assert state == coverage.UNCOVERED, state
    assert ev["failed_attempts"] == [] and len(ev["mismeasured_attempts"]) >= 2, ev
    d = W._decision(db, gid)
    assert d["last"] == W.REOPENED_DECISION, d
    assert d["history"][-1]["lessons_withdrawn"] == lessons, d["history"][-1]
    with db.session() as s:
        assert all(s.get(Lesson, i).withdrawn_at is not None for i in lessons)
    st = P.research_status(db, "garments", today=NOW.date(), now=NOW)
    assert st["status"] == P.RESEARCH_PRESENT, st
    # The allowance is unchanged (5 per run, highest priority first): successive pool passes
    # reach the garments concepts once the higher-ranked pods are admitted.
    for _ in range(12):
        out = P.replenish(db, now=NOW, unit_cad=0.12)
        assert len(out["admitted"]) <= out["allowance"]["units"] <= P.ADMIT_PER_RUN
        admitted = [r for r in P_rows(db) if r.state == P.ADMITTED and r.pod == "garments"]
        if admitted or not out["admitted"]:
            break
    assert admitted, (out["result"]["ready_by_pod"], out["allowance"])
    assert all(r.research_task_id == st["research"]["task"] for r in admitted)
    # idempotent: a second pass reopens nothing and withdraws nothing again
    assert W.reopen_mismeasured_stops(db, now=NOW) == []


def P_rows(db):
    with db.session() as s:
        rows = list(s.scalars(select(P.ConceptPoolEntry)))
        s.expunge_all()
        return rows


def test_genuine_failures_and_other_decisions_stay_stopped():
    db = _state()
    gid = _stop_garments_the_old_way(db)
    # (a) the concepts the attempts measured are still measured failures today (a built
    # concept refused on its merits): the stop stands and the readback says why
    real = W.slug_verdict_today
    W.slug_verdict_today = lambda db, slug, today: "measured_failure"
    try:
        assert W.reopen_mismeasured_stops(db, now=NOW) == []
    finally:
        W.slug_verdict_today = real
    assert _gap(db, "garments")[1] == coverage.NOT_PURSUING
    seen = _stopped(db, "garments")
    assert seen["verdict"] == "genuine_failures" and seen["standing"] >= W.MAX_FAILED_ATTEMPTS
    # (b) an unreadable verdict proves nothing: the stop stands
    W.slug_verdict_today = lambda db, slug, today: "unreadable"
    try:
        assert W.reopen_mismeasured_stops(db, now=NOW) == []
    finally:
        W.slug_verdict_today = real
    # (c) a stop this rule did not make (an owner or other decision) is never touched
    W._record_decision(db, gid, "owner_stopped", today=NOW.date())
    assert W.reopen_mismeasured_stops(db, now=NOW) == []
    assert _gap(db, "garments")[1] == coverage.NOT_PURSUING
    assert _stopped(db, "garments")["verdict"] == "not_this_rules_stop"
    # and with the rule's own stop restored, the repair applies (the cases above were real)
    W._record_decision(db, gid, W.STOP_DECISION, today=NOW.date())
    assert [r["gap"] for r in W.reopen_mismeasured_stops(db, now=NOW)] == [gid]


def _stopped(db, pod):
    from datetime import datetime, timezone

    from brambleloop.ops import production_evidence as pe

    v = pe.factory_visibility(db, now=datetime.now(timezone.utc))["supply"]["stopped_arenas"]
    got = [g for g in v["gaps"] if g["pod"] == pod]
    assert len(got) == 1, v
    assert set(got[0]["slug_verdicts"]) <= set(W.SLUG_VERDICTS), got
    return got[0]


# ---- ENG-P0-PIPELINE-2: production after adf600eb3 (19i34/19i35) still read the stop -------

def _legacy_stop(db, pod, *, attempts, decision=True):
    """A stop as old production rows hold it: the radar.score jobs are pruned (retention),
    the attempts recorded slugs scored under the old bar (no gate: `score below threshold`),
    or no attempts at all, and possibly no decision memory (recorded before it existed)."""
    from brambleloop.improve import bus

    gid, _st, _ev = _gap(db, pod)
    coverage.advance(db, gid, coverage.NOT_PURSUING,
                     reason=f"{max(2, len(attempts))} measured attempts without a promoted "
                            f"concept (lesson 0)")
    with db.session() as s:
        row = s.get(CoverageGap, gid)
        ev = dict(row.evidence or {})
        ev["failed_attempts"] = attempts
        row.evidence = ev
        flag_modified(row, "evidence")
    bus.publish(db, origin_cell="product_creativity", subject="creative_rejection",
                statement=W._lesson_statement(pod, 2), evidence_ref=f"watchlist_gap:{gid}",
                confidence="observed")
    if decision:
        W._record_decision(db, gid, W.STOP_DECISION, today=NOW.date(), attempts=2)
    return gid


def _old_attempt(slugs, ids, on):
    return {"job_ids": ids, "on": on, "signature": {"fingerprint": [], "scores": []},
            "measured": [{"job_id": i, "slug": sl, "score": 0.31, "discount": 0.8}
                         for i, sl in zip(ids, slugs)]}


def test_a_pruned_legacy_stop_is_rejudged_under_todays_rules_and_reopens():
    """adf600eb3 skipped this stop (its jobs were gone); production kept `gap_not_pursuing`.
    Re-asked today, both slugs are placeholders refused by #88: nothing measured the arena."""
    db = _state()
    gone = [990001, 990002, 990003, 990004]
    gid = _legacy_stop(db, "garments", attempts=[
        _old_attempt(PLACEHOLDERS, gone[:2], "2026-10-28"),
        _old_attempt(PLACEHOLDERS, gone[2:], "2026-11-04")])
    with db.session() as s:
        assert not list(s.scalars(select(Job.id).where(Job.id.in_(gone))))
    assert P.research_status(db, "garments", today=NOW.date(), now=NOW)["why"] == \
        "gap_not_pursuing"
    got = W.record_comparison(db, now=NOW)
    assert {"gap": gid, "pod": "garments"} in got["reopened"], got["reopened"]
    assert _gap(db, "garments")[1] == coverage.UNCOVERED
    seen = _stopped(db, "garments")
    assert seen["verdict"] == "reopened" and seen["basis"] == "attempts", seen
    assert seen["slug_verdicts"] == {"no_concept": 2}, seen
    assert P.research_status(db, "garments", today=NOW.date(), now=NOW)["status"] == \
        P.RESEARCH_PRESENT
    with db.session() as s:
        assert s.scalar(select(Lesson).where(Lesson.evidence_ref == f"watchlist_gap:{gid}")
                        ).withdrawn_at is not None


def test_a_legacy_stop_with_no_attempts_or_decision_is_judged_on_todays_routing():
    """Hats: no attempt on record and no decision memory; the concepts review routes today
    are two #88 placeholders and one that promotes today -- none measures a failure."""
    db = _state()
    gid = _legacy_stop(db, "hats", attempts=[], decision=False)
    W.reopen_mismeasured_stops(db, now=NOW)
    assert _gap(db, "hats")[1] == coverage.UNCOVERED
    seen = _stopped(db, "hats")
    assert seen["verdict"] == "reopened" and seen["basis"] == "routed_today", seen
    assert seen["slug_verdicts"].get("no_concept") == 2, seen
    assert set(seen["slug_verdicts"]) <= {"no_concept", "promotes_today"}, seen
    assert W._decision(db, gid)["last"] == W.REOPENED_DECISION
    assert P.research_status(db, "hats", today=NOW.date(), now=NOW)["status"] == \
        P.RESEARCH_PRESENT


def test_mutation_the_adf600eb3_repair_leaves_the_pruned_stop_closed():
    """The defect restored: re-judging only from surviving job rows. The pruned stop stays."""
    db = _state()
    _legacy_stop(db, "garments", attempts=[
        _old_attempt(PLACEHOLDERS, [990011, 990012], "2026-10-28"),
        _old_attempt(PLACEHOLDERS, [990013, 990014], "2026-11-04")])
    real = W._attempt_slugs
    W._attempt_slugs = lambda db, a: []          # no re-judgement from the attempt record
    try:
        W.reopen_mismeasured_stops(db, now=NOW)
    finally:
        W._attempt_slugs = real
    assert _gap(db, "garments")[1] == coverage.NOT_PURSUING
    assert P.research_status(db, "garments", today=NOW.date(), now=NOW)["why"] == \
        "gap_not_pursuing"


def test_slug_verdicts_today_are_the_radar_rule():
    db = _state()
    for slug in PLACEHOLDERS:
        assert W.slug_verdict_today(db, slug, NOW.date()) == "no_concept"
    assert W.slug_verdict_today(db, "no-such-concept", NOW.date()) == "unknown_concept"


def test_end_to_end_reopened_arenas_feed_cir_draft_through_the_cadence_jobs():
    """Production's two stops (garments: pruned attempts; hats: none on record), then only the
    cadence jobs: the boot/daily comparison reopens both, the pool admits, intake approves,
    radar.score and supply.admit enqueue `cir.draft` for garments and hats concepts."""
    from collections import Counter

    import test_supply_lane as LANE

    from brambleloop.products import supply

    db = _state()
    _legacy_stop(db, "garments", attempts=[
        _old_attempt(PLACEHOLDERS, [990021, 990022], "2026-10-28"),
        _old_attempt(PLACEHOLDERS, [990023, 990024], "2026-11-04")])
    _legacy_stop(db, "hats", attempts=[], decision=False)
    judge, restore = LANE._with_judge()
    try:
        SF._drain(db, cycles=4)
    finally:
        restore()
    rows = {r.slug: r for r in P_rows(db)}
    drafted = Counter(rows[sl].pod for sl in SF._drafts(db) if sl in rows)
    assert drafted["garments"] >= 1 and drafted["hats"] >= 1, drafted
    admitted = {a for a, _d in SF._rows(db, supply.ADMITTED)}
    assert {sl for sl in SF._drafts(db) if rows.get(sl) and rows[sl].pod in
            ("garments", "hats")} <= admitted        # only through the one door
    assert LANE._systemic_open(db)                    # nothing was published


TESTS = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]

if __name__ == "__main__":
    failed = 0
    assert TESTS
    for t in TESTS:
        try:
            t()
            print(f"OK   {t.__name__}")
        except Exception as exc:  # noqa: BLE001
            import traceback

            failed += 1
            print(f"FAIL {t.__name__}: {type(exc).__name__}: {str(exc)[:1500]}")
            traceback.print_exc(limit=4)
    print(f"{len(TESTS) - failed} passed, {failed} failed")
    sys.exit(1 if failed else 0)
