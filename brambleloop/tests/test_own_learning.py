"""OWN-LEARN: lessons from our OWN outcomes, applied through safe levers, measured, retired.

Every row here is shaped like a production row: `image_candidates` with a product-truth
fidelity verdict (status, the gate's codes, the failing checks), the generation-method stamp,
attempts per run and role, and `learning_pattern_observations` from engineering jobs. Nothing is
a sale: commerce stays UNMEASURED.

Run: cd brambleloop && PYTHONPATH=src $PY tests/test_own_learning.py
"""
from __future__ import annotations

import _tmp; _tmp.install()  # noqa: E702  per-process temp sandbox
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT), str(ROOT / "tests")]

from sqlalchemy import func, select  # noqa: E402

from brambleloop.core.db import Database  # noqa: E402
from brambleloop.creative import failure_codes as FC  # noqa: E402
from brambleloop.learning import own_outcomes as OO  # noqa: E402
from brambleloop.learning import pattern_lessons, progress  # noqa: E402
from brambleloop.learning.store import DerivedLesson, ensure_tables  # noqa: E402
from brambleloop.visual import repair_routes as RR  # noqa: E402
from brambleloop.visual.image_records import ImageCandidate, ensure_tables as ensure_img  # noqa: E402

NOW = datetime(2026, 11, 28, 12, 0, tzinfo=timezone.utc)
METHOD = "flux3-prompt-builder/2.4.0|pattern-refs/9|pdf/3|owner_two_step/1|manual_method/1"
FAM = "basket"
ANCHOR = "product_anchor"


def fam(_slug: str) -> str:
    return FAM


def _db() -> Database:
    db = Database(f"sqlite:///{tempfile.mkdtemp()}/own.sqlite")
    db.create_all()
    ensure_tables(db)
    ensure_img(db)
    return db


def _checks(status: str, codes=(), check: str = "basket:wall_bands") -> dict:
    fid = {"status": status, "codes": list(codes),
           "checks": [{"check": check, "status": "FAIL", "code": c} for c in codes]}
    return {"product_truth": {"status": status, "fidelity": fid},
            "_generation_method": {"version": METHOD}}


def _cand(db, *, status, codes=(), role=ANCHOR, run="run:a", attempt=1, slug="woven-basket",
          days_ago=3, edit=False, check="basket:wall_bands") -> int:
    with db.session() as s:
        row = ImageCandidate(
            sha256=f"{run}{role}{attempt}{status}".ljust(64, "0")[:64], run_key=run,
            method="autonomous", provenance_kind="ai_generated_autonomous", slug=slug,
            version="1.0.0", role=role, stage="product_generation", attempt=attempt,
            prompt="p", references=([{"sha256": "b" * 64, "kind": "prior_candidate"}]
                                    if edit else [{"sha256": "c" * 64,
                                                   "kind": "pattern_derived"}]),
            checks=_checks(status, codes, check), technical_status=status,
            outcome={"PASS": "accepted", "FAIL": "rejected"}.get(status, "unverified"),
            failure_categories=(["product_fidelity", *codes] if codes else []),
            created_at=NOW - timedelta(days=days_ago))
        s.add(row)
        s.flush()
        return row.id


def _seed_wall_bands(db) -> tuple[list[int], list[int]]:
    """8 judged basket anchors (5 WRONG_COLOUR_LAYOUT, 3 PASS), 2 UNKNOWN, 2 OFF_PALETTE."""
    fails = [_cand(db, status="FAIL", codes=[FC.WRONG_COLOUR_LAYOUT], run=f"r{i}")
             for i in range(5)]
    passes = [_cand(db, status="PASS", run=f"p{i}") for i in range(3)]
    for i in range(2):
        _cand(db, status="UNKNOWN", run=f"u{i}")
    # A second code, too rare for a lesson (on frames already counted as judged above).
    with db.session() as s:
        for cid in passes[:2]:
            r = s.get(ImageCandidate, cid)
            r.checks = _checks("FAIL", [FC.OFF_PALETTE_COLOUR], "palette")
    return fails, passes


def _lessons(db, loop=None) -> list[DerivedLesson]:
    with db.session() as s:
        q = select(DerivedLesson).where(DerivedLesson.loop.in_(OO.LOOPS))
        if loop:
            q = q.where(DerivedLesson.loop == loop)
        rows = list(s.scalars(q))
        s.expunge_all()
    return rows


# ---- 1. real rows produce lessons that cite their evidence -------------------------------------

def test_seeded_rejections_produce_a_lesson_that_cites_its_evidence():
    db = _db()
    fails, _ = _seed_wall_bands(db)
    out = OO.learn_image(db, now=NOW, family_for=fam)
    assert out["status"] == "lessons" and out["lessons_found"] == 1, out
    (les,) = _lessons(db, OO.LOOP_IMAGE)
    ev = les.evidence
    assert ev["code"] == FC.WRONG_COLOUR_LAYOUT and ev["family"] == FAM and ev["role"] == ANCHOR
    assert sorted(ev["candidate_ids"]) == sorted(fails)
    assert ev["k"] == 5 and ev["n"] == 8 and ev["unknown"] == 2, ev
    assert ev["methods"] == {METHOD: 5}
    assert ev["checks"] == {"basket:wall_bands": 5}
    assert ev["window"]["from"] == (NOW - timedelta(days=OO.WINDOW_DAYS)).isoformat()
    assert ev["window"]["to"] == NOW.isoformat()
    assert ev["lever"] == OO.HOOK_EMPHASIS
    assert ev["negatives"] == RR.ROUTES[FC.WRONG_COLOUR_LAYOUT]["negatives"]
    assert "5 of 8" in les.statement and "basket:wall_bands" in les.statement, les.statement
    assert les.active and len(les.key) <= 80
    # OFF_PALETTE_COLOUR: 2 of 8 is below the minimum evidence; reported, not written.
    assert any(i["code"] == FC.OFF_PALETTE_COLOUR for i in out["insufficient"])
    # Idempotent: the same rows are the same lesson, its provenance untouched.
    again = OO.learn_image(db, now=NOW + timedelta(hours=6), family_for=fam)
    assert again["new"] == [] and len(_lessons(db)) == 1
    assert _lessons(db)[0].evidence == ev


# ---- 2. below the threshold nothing is written ---------------------------------------------------

def test_below_the_threshold_nothing_is_written():
    db = _db()
    out = OO.learn_image(db, now=NOW, family_for=fam)
    assert out["status"] == OO.INSUFFICIENT and out["lessons_found"] == 0
    # 3 of 4 judged: too few judged frames.
    for i in range(3):
        _cand(db, status="FAIL", codes=[FC.WRONG_REPEAT_COUNT], run=f"f{i}")
    _cand(db, status="PASS", run="ok")
    assert OO.learn_image(db, now=NOW, family_for=fam)["status"] == OO.INSUFFICIENT
    # 2 of 10: enough frames, too few failures.
    db2 = _db()
    for i in range(2):
        _cand(db2, status="FAIL", codes=[FC.WRONG_REPEAT_COUNT], run=f"f{i}")
    for i in range(8):
        _cand(db2, status="PASS", run=f"ok{i}")
    # UNKNOWN frames are never counted as failures.
    for i in range(6):
        _cand(db2, status="UNKNOWN", run=f"u{i}")
    # Outside the window: real rows, but not evidence for today.
    for i in range(6):
        _cand(db2, status="FAIL", codes=[FC.WRONG_REPEAT_COUNT], run=f"old{i}",
              days_ago=OO.WINDOW_DAYS + 5)
    out2 = OO.learn_image(db2, now=NOW, family_for=fam)
    assert out2["status"] == OO.INSUFFICIENT, out2
    assert OO.learn_repair(db2, now=NOW, family_for=fam)["status"] == OO.INSUFFICIENT
    assert OO.learn_pattern(db2, now=NOW)["status"] == OO.INSUFFICIENT
    assert _lessons(db) == [] and _lessons(db2) == []
    rb = OO.readback(db2)
    assert rb["image"]["lessons"] == 0 and rb["pattern"]["lessons"] == 0


# ---- 3. applying a lesson changes the next prompt build, deterministically -----------------------

def _blanket_rules():
    from brambleloop.creative import pattern_refs as PR
    from brambleloop.products import launch0

    return PR.technical_rules(launch0.cir_for("cloudline_blanket"), release_hash="f" * 64)


def test_applying_a_lesson_changes_the_next_prompt_build_deterministically():
    from brambleloop.creative import flux_prompt as FP

    db = _db()
    _seed_wall_bands(db)
    rules = _blanket_rules()
    roles = ("product_layout", "product_texture", "product_detail", "product_rules")
    before = FP.build(rules=rules, roles=roles, role=ANCHOR)
    # No lesson for this scope yet: nothing changes and nothing is recorded.
    same = OO.apply_emphasis(db, rules, family=FAM, role=ANCHOR,
                             subject={"run_key": "next", "role": ANCHOR, "attempt": 1})
    assert same is rules
    OO.learn_image(db, now=NOW, family_for=fam)
    subj = {"run_key": "next", "role": ANCHOR, "attempt": 1}
    r1 = OO.apply_emphasis(db, rules, family=FAM, role=ANCHOR, subject=subj)
    r2 = OO.apply_emphasis(db, rules, family=FAM, role=ANCHOR, subject=subj)
    a, b = FP.build(rules=r1, roles=roles, role=ANCHOR), FP.build(rules=r2, roles=roles,
                                                                  role=ANCHOR)
    assert a.text == b.text and a.text != before.text
    for neg in RR.ROUTES[FC.WRONG_COLOUR_LAYOUT]["negatives"]:
        assert neg in a.text and neg not in before.text
    # The release's own negatives stay first and whole; the builder version is unchanged.
    assert r1["negatives"][:len(rules["negatives"])] == rules["negatives"]
    assert a.receipt()["builder_version"] == FP.BUILDER_VERSION
    # Another role, or another family, is untouched.
    assert OO.apply_emphasis(db, rules, family=FAM, role="hero", subject=subj) is rules
    assert OO.apply_emphasis(db, rules, family="blanket", role=ANCHOR, subject=subj) is rules
    rb = OO.readback(db)
    assert rb["image_failures"]["applied"] == 1, rb
    assert rb["image_failures"]["applications"] == 1      # one subject, recorded once


def test_the_generator_applies_the_lesson_to_the_rules_it_renders():
    from brambleloop.creative import flux3_generator as G
    from brambleloop.creative import image_stages as S
    from brambleloop.learning import image_lessons

    db = _db()
    rules = _blanket_rules()
    family = image_lessons.family_of(rules["slug"])
    for i in range(5):
        _cand(db, status="FAIL", codes=[FC.WRONG_PIECE_COUNT], run=f"g{i}",
              slug=rules["slug"])
    OO.learn_image(db, now=NOW)       # the real family lookup
    gen = G.Flux3Generator(db, renderer=S.StubRenderer())
    rel = S.Release(slug=rules["slug"], version=rules["version"], release_hash="f" * 64,
                    title=rules["title"], rules=rules, pattern_refs=())
    gen.current_run_key = "run:gen"
    out = gen._own_lessons(rel, slug=rules["slug"], role=ANCHOR, attempt=1)
    assert out is not rel and family
    for neg in RR.ROUTES[FC.WRONG_PIECE_COUNT]["negatives"]:
        assert neg in out.rules["negatives"]
    assert gen._own_lessons(rel, slug=rules["slug"], role="hero", attempt=1) is rel


# ---- 4. a lesson with no measured improvement is retired ------------------------------------------

def test_a_lesson_with_no_measured_improvement_is_retired():
    db = _db()
    _seed_wall_bands(db)
    OO.learn_image(db, now=NOW, family_for=fam)
    (les,) = _lessons(db, OO.LOOP_IMAGE)
    rules = {"negatives": ["knitting"]}
    subjects = [{"run_key": f"after{i}", "role": ANCHOR, "attempt": 1} for i in range(5)]
    for sj in subjects[:4]:
        OO.apply_emphasis(db, rules, family=FAM, role=ANCHOR, subject=sj)
    # Not enough outcomes under the lesson yet: measuring, still active.
    for sj in subjects[:4]:
        _cand(db, status="FAIL", codes=[FC.WRONG_COLOUR_LAYOUT], run=sj["run_key"],
              days_ago=0)
    m = OO.measure(db, now=NOW)
    assert m["measuring"] == 1 and m["retired"] == [] and _lessons(db)[0].active
    # Fifth outcome: 4 of 5 failed with the code (0.8) against the lesson's 5 of 8: no
    # improvement -> retired, with the measurement on the row.
    OO.apply_emphasis(db, rules, family=FAM, role=ANCHOR, subject=subjects[4])
    _cand(db, status="PASS", run=subjects[4]["run_key"], days_ago=0)
    m = OO.measure(db, now=NOW)
    assert m["retired"] == [les.key], m
    (les,) = _lessons(db, OO.LOOP_IMAGE)
    assert not les.active and les.evidence["retired"]["why"] == "no measured improvement"
    assert les.evidence["measurement"]["after"] == [4, 5]
    # Retired means no lever: the next prompt is the release's own again.
    assert OO.apply_emphasis(db, rules, family=FAM, role=ANCHOR,
                             subject={"run_key": "later", "role": ANCHOR,
                                      "attempt": 1}) is rules
    # And the same evidence never resurrects it.
    OO.learn_image(db, now=NOW, family_for=fam)
    assert not _lessons(db, OO.LOOP_IMAGE)[0].active


def test_a_lesson_that_helps_stays_active():
    db = _db()
    _seed_wall_bands(db)
    OO.learn_image(db, now=NOW, family_for=fam)
    for i in range(5):
        sj = {"run_key": f"good{i}", "role": ANCHOR, "attempt": 1}
        OO.apply_emphasis(db, {"negatives": []}, family=FAM, role=ANCHOR, subject=sj)
        _cand(db, status="PASS" if i else "FAIL",
              codes=() if i else [FC.WRONG_COLOUR_LAYOUT], run=sj["run_key"], days_ago=0)
    m = OO.measure(db, now=NOW)
    assert m["helped"] == 1 and m["retired"] == [], m
    (les,) = _lessons(db, OO.LOOP_IMAGE)
    assert les.active and les.evidence["measurement"]["status"] == "helped"
    assert les.evidence["measurement"]["after"] == [1, 5]


# ---- repair strategy ----------------------------------------------------------------------------

def test_repair_by_targeted_edit_that_keeps_failing_switches_to_regeneration():
    from brambleloop.visual import image_production as IP

    db = _db()
    for i in range(4):
        _cand(db, status="FAIL", codes=[FC.WRONG_SIDE_COUNT], run=f"rep{i}", attempt=1)
        _cand(db, status="FAIL", codes=[FC.WRONG_SIDE_COUNT], run=f"rep{i}", attempt=2,
              edit=True, check="coaster:sides")
    # One edit that did clear the code keeps the lesson honest about its count.
    _cand(db, status="FAIL", codes=[FC.WRONG_SIDE_COUNT], run="rep9", attempt=1)
    _cand(db, status="PASS", run="rep9", attempt=2, edit=True)
    assert OO.repair_strategy(db, codes=[FC.WRONG_SIDE_COUNT])["strategy"] == OO.TARGETED_EDIT
    out = OO.learn_repair(db, now=NOW, family_for=fam)
    assert out["lessons_found"] == 1, out
    (les,) = _lessons(db, OO.LOOP_REPAIR)
    assert les.evidence["k"] == 1 and les.evidence["n"] == 5
    assert "cleared it 1 of 5" in les.statement and "untried" in les.statement
    assert len(les.evidence["repair_ids"]) == 5
    pick = OO.repair_strategy(db, codes=[FC.WRONG_SIDE_COUNT])
    assert pick == {"strategy": OO.REGENERATE, "lessons": [les.key]}
    assert OO.repair_strategy(db, codes=[FC.INVENTED_EDGING])["strategy"] == OO.TARGETED_EDIT
    # The production hook: the correction references are dropped, the repair is kept.
    fix = {"anchor": [{"kind": "prior_candidate", "label": "correction_base"}]}
    repair = {"codes": [FC.WRONG_SIDE_COUNT], "directives": []}
    assert IP._own_repair_strategy(db, "run:new", repair, fix, attempt=2) == {}
    assert IP._own_repair_strategy(db, "run:new", {"codes": [FC.INVENTED_EDGING]}, fix,
                                   attempt=2) == fix
    # Measured on the regenerations it caused: 4 of 5 cleared (0.8) vs the edit's 0.2.
    for i in range(5):
        run = "run:new" if i == 0 else f"new{i}"
        if i:
            OO.record_applied(db, les.key, loop=OO.LOOP_REPAIR,
                              subject={"run_key": run, "role": ANCHOR, "attempt": 2})
        _cand(db, status="FAIL", codes=[FC.WRONG_SIDE_COUNT], run=run, attempt=1, days_ago=0)
        _cand(db, status="FAIL" if i == 4 else "PASS",
              codes=[FC.WRONG_SIDE_COUNT] if i == 4 else (), run=run, attempt=2, days_ago=0)
    m = OO.measure(db, now=NOW)
    assert m["helped"] == 1, m
    assert _lessons(db, OO.LOOP_REPAIR)[0].evidence["measurement"]["after"] == [4, 5]


# ---- pattern outcomes ---------------------------------------------------------------------------

def _bad_panel(slug="own-fixture", width=50):
    from brambleloop.runtime.pipeline import Concept, concept_to_cir

    return concept_to_cir(Concept(slug=slug, title="Own Fixture Panel", category="coaster",
                                  stitch_repeat=[("sc", 2), ("dc", 2)], width_stitches=width,
                                  rows=8, colors={"A": "cream", "B": "sage"}))


def _seed_patterns(db, *, with_code: int, total: int, code="COUNT_MISMATCH", fam_="flat_panel",
                   days_ago=3):
    for i in range(total):
        pattern_lessons.record(
            db, stage="compile", cir={"slug": f"d{i}-{days_ago}", "version": "1.0.0"},
            passed=i >= with_code, codes=[code] if i < with_code else [],
            source_key=f"job:seed{i}-{days_ago}", family=fam_,
            at=NOW - timedelta(days=days_ago))


def test_pattern_outcomes_become_a_lesson_and_repair_the_next_draft_before_compile():
    from brambleloop.cir.compiler import compile_cir

    db = _db()
    _seed_patterns(db, with_code=2, total=8)
    assert OO.learn_pattern(db, now=NOW)["status"] == OO.INSUFFICIENT
    _seed_patterns(db, with_code=4, total=6, days_ago=4)
    out = OO.learn_pattern(db, now=NOW)
    assert out["lessons_found"] == 1, out
    (les,) = _lessons(db, OO.LOOP_PATTERN)
    ev = les.evidence
    assert ev["k"] == 6 and ev["n"] == 14 and ev["lever"] == OO.HOOK_PRE_COMPILE
    assert len(ev["designs"]) == 6 and len(ev["sources"]) == 6
    bad = _bad_panel()
    assert not compile_cir(bad).ok
    fixed, keys = OO.pre_compile_repair(db, bad, family="flat_panel")
    assert keys == [les.key] and compile_cir(fixed).ok
    # Another family, or a CIR that already compiles, is left exactly as drafted.
    assert OO.pre_compile_repair(db, bad, family="vessel") == (bad, [])
    good = _bad_panel(width=52)
    assert OO.pre_compile_repair(db, good, family="flat_panel") == (good, [])
    # A code no revision rule answers is recorded with no lever and never applied.
    db2 = _db()
    _seed_patterns(db2, with_code=4, total=6, code="PDF_CHART_MISSING")
    OO.learn_pattern(db2, now=NOW)
    (other,) = _lessons(db2, OO.LOOP_PATTERN)
    assert other.evidence["lever"] is None
    assert OO.readback(db2)["pattern"] == {**OO.readback(db2)["pattern"], "lessons": 1,
                                           "with_lever": 0, "applied": 0}


def test_draft_handler_applies_the_pattern_lesson():
    from brambleloop.runtime import pipeline

    db = _db()
    _seed_patterns(db, with_code=4, total=6)
    OO.learn_pattern(db, now=NOW)

    class Ctx:
        pass

    ctx = Ctx()
    ctx.db = db
    revised, keys = pipeline._own_pre_compile(ctx, _bad_panel(), family="flat_panel")
    assert keys and revised.fingerprint != _bad_panel().fingerprint


# ---- 5. the readback counts ----------------------------------------------------------------------

def test_readback_counts_are_correct():
    db = _db()
    _seed_wall_bands(db)
    _seed_patterns(db, with_code=4, total=6)
    out = OO.cycle(db, now=NOW, family_for=fam)
    assert out["image"]["lessons_found"] == 1 and out["pattern"]["lessons_found"] == 1, out
    assert out["commerce"]["status"] == "UNMEASURED"
    for i in range(5):
        sj = {"run_key": f"m{i}", "role": ANCHOR, "attempt": 1}
        OO.apply_emphasis(db, {"negatives": []}, family=FAM, role=ANCHOR, subject=sj)
        _cand(db, status="FAIL", codes=[FC.WRONG_COLOUR_LAYOUT], run=sj["run_key"], days_ago=0)
    OO.measure(db, now=NOW)
    rb = progress.readback(db, now=NOW)["own_outcomes"]
    assert rb["readable"] is True
    assert rb["image"] == {"lessons": 1, "active": 0, "with_lever": 1, "applied": 1,
                           "applications": 5, "measured": 1, "helped": 0, "retired": 1}, rb
    assert rb["pattern"] == {"lessons": 1, "active": 1, "with_lever": 1, "applied": 0,
                             "applications": 0, "measured": 0, "helped": 0, "retired": 0}, rb
    assert rb["commerce"]["status"] == "UNMEASURED" and rb["commerce"]["lessons"] == 0
    # Counts only: no statement, key, slug or id reaches the readback.
    flat = repr(rb)
    assert "basket" not in flat and "WRONG_" not in flat and "m0" not in flat
    from brambleloop.ops.production_evidence import evidence

    ev = evidence(db, now=NOW)
    assert ev["learning"]["own_outcomes"]["image"]["lessons"] == 1
    # The benchmark readback does not count own-lesson applications as its own.
    bench = ev["learning"]["benchmark_lessons"]
    assert all(not isinstance(d.get("applied"), int) or d["applied"] == 0
               for d in bench["departments"].values()), bench


def test_empty_company_reads_zero_lessons_and_unmeasured_commerce():
    db = _db()
    out = OO.cycle(db, now=NOW, family_for=fam)
    assert out["image"]["status"] == out["pattern"]["status"] == OO.INSUFFICIENT
    assert out["work_done"] == 0
    rb = progress.readback(db, now=NOW)["own_outcomes"]
    assert rb["image"]["lessons"] == 0 and rb["pattern"]["lessons"] == 0
    with db.session() as s:
        assert s.scalar(select(func.count(DerivedLesson.id))) == 0


# ---- wiring ---------------------------------------------------------------------------------------

def test_the_learner_is_scheduled_free_and_registered():
    from brambleloop.authority import classes
    from brambleloop.runtime import pipeline  # noqa: F401  (registers every handler)
    from brambleloop.runtime.worker import CADENCES, handlers
    from brambleloop.swarm import orchestrate as O

    jt = "learning.own_outcomes"
    assert jt in handlers._handlers
    assert any(c[2] == jt and c[1] == "analyst" for c in CADENCES)
    assert jt in O.FREE_JOB_TYPES
    assert pipeline.WORK_KEYS[jt] == ("work_done",)
    assert jt in O.UPSTREAM_INPUTS
    assert "learning.own_outcomes" in open(classes.__file__).read()
    from brambleloop.agents.registry import Registry

    db = _db()
    Registry(db).seed_defaults()
    Registry(db).authorize("analyst", jt)


if __name__ == "__main__":
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print("OK  ", name)
            except Exception as e:  # noqa: BLE001
                import traceback

                traceback.print_exc()
                fails += 1
                print("FAIL", name, repr(e))
    print(f"{'FAILED' if fails else 'PASSED'}: {fails} failing")
    sys.exit(1 if fails else 0)
