"""Learning from Brambleloop's OWN outcomes: judged image frames, repairs and pattern releases
(OWN-LEARN).

The P0 condition "real learning" read 0 lessons from our own outcomes while production held real
rows: image candidates with deterministic fidelity verdicts (rejected frames by code), repair
attempts with their results, and certified pattern releases with their validator findings. The
older loops (`image_lessons`, `pattern_lessons`) look for feature/parameter differences with
strict significance tests that need 20-40 frames per arm; at production's size they correctly
find nothing. This module asks a narrower question those rows CAN answer: does one named
failure keep happening in one scope?

**Learners.** Each reads real rows only, inside a rolling `WINDOW_DAYS` window:

* `learn_image`: per (product family, frame role, failure code), the frames whose product-truth
  fidelity verdict was judged (PASS or FAIL; UNKNOWN is counted apart and never as either),
  and how many FAILed with the code. Codes are the gate's own (`creative.failure_codes`).
* `learn_repair`: per failure code on the product anchor, the repair attempts (attempt n FAILed
  with the code; attempt n+1 of the same run and role is the repair) by strategy: a targeted
  edit of the failed frame (`correction_base` prior reference) or a regeneration. A repair
  *cleared* the code when the next verdict is judged and no longer carries it.
* `learn_pattern`: per (construction family, stage, defect code), the designs observed at that
  stage (`learning_pattern_observations`, harvested from the engineering jobs) and how many
  carried the code.

**Minimum evidence.** A lesson is written only when a scope has at least `MIN_JUDGED` judged
observations, at least `MIN_FAILS` of them carry the code, and the rate is at least `MIN_RATE`
(for a repair lesson: `REPAIR_MIN_N` attempts of the strategy, cleared at most `REPAIR_MAX_RATE`
of the time). Below that, the scope is reported as "insufficient evidence" and nothing is
written. A lesson's evidence (candidate or job ids, counts, window, method versions) is fixed at
creation: it is the provenance of the decision, not a running total.

**Levers.** Each lesson acts only through an existing, safe lever; none is a gate, cap or
threshold, and none changes what a gate accepts:

* image failure lesson -> PROMPT EMPHASIS: the code's own repair negatives
  (`visual.repair_routes.ROUTES`) are added to every generation of that family and role from
  the first attempt, not only after a failure (`prompt_emphasis`, read by
  `creative.flux3_generator`). Deterministic: lessons in key order, duplicates dropped.
* repair lesson -> REPAIR STRATEGY: a targeted edit that keeps failing to clear a code is
  replaced by a regeneration with the same routed negatives (`repair_strategy`, read by
  `visual.image_production` where the correction references are chosen). Same attempt cap.
* pattern lesson -> REPAIR STRATEGY: a compile code that a deterministic revision rule answers
  (`runtime.engineering_ops.RULES`) and that keeps recurring in a family has that rule applied
  at draft time instead of after a failed compile (`pre_compile_repair`). The compiler and the
  certificate still decide; the revision is exactly the existing `cir.revise` rule. A pattern
  lesson whose code no rule answers is recorded with `lever: None` and is never counted as
  applied.

**Measurement.** Every application is a `learning_lesson_effects` row (`kind == "own_applied"`,
its subject: the run, role and attempt of the frame; or the design). `measure` reads the
outcomes of exactly those subjects (patterns: every design of the family drafted after the
lesson) and compares the targeted failure rate with the lesson's own baseline:

* fewer than `MEASURE_MIN_N` outcomes under the lesson: `measuring`;
* the failure rate fell by at least `MIN_DROP` (a repair lesson: the clear rate rose by at
  least `MIN_DROP`): `helped`, the lesson stays;
* otherwise: `no_improvement`, and the lesson is RETIRED (inactive, with the measurement). A
  retired lesson stays retired; it is not re-derived from the same key.

Commerce is not learned here: with no real orders there is no outcome, and nothing is simulated.
"""
from __future__ import annotations

import hashlib
from datetime import datetime, timedelta, timezone

from .store import DerivedLesson, LessonEffect, ensure_tables

VERSION = "own-outcomes/1"
LOOP_IMAGE = "own_image"
LOOP_REPAIR = "own_repair"
LOOP_PATTERN = "own_pattern"
LOOPS = (LOOP_IMAGE, LOOP_REPAIR, LOOP_PATTERN)

WINDOW_DAYS = 30
MIN_JUDGED = 5            # judged observations in the scope
MIN_FAILS = 3             # carrying the code
MIN_RATE = 0.25           # share of judged observations carrying the code
REPAIR_MIN_N = 4          # repair attempts of one strategy for one code
REPAIR_MAX_RATE = 0.25    # cleared at most this share -> avoid the strategy
MEASURE_MIN_N = 5         # outcomes under the lesson before a verdict
MIN_DROP = 0.15           # absolute improvement a lesson must show to stay
MAX_IDS = 50              # provenance ids kept per lesson

APPLIED = "own_applied"   # LessonEffect.kind; distinct from the benchmark hooks' "applied"
HOOK_EMPHASIS = "own_prompt_emphasis"
HOOK_REPAIR = "own_repair_strategy"
HOOK_PRE_COMPILE = "own_pre_compile_repair"
DEPT_OF_LOOP = {LOOP_IMAGE: "creative_assets", LOOP_REPAIR: "creative_assets",
                LOOP_PATTERN: "pattern_engineering"}
HOOK_OF_LOOP = {LOOP_IMAGE: HOOK_EMPHASIS, LOOP_REPAIR: HOOK_REPAIR,
                LOOP_PATTERN: HOOK_PRE_COMPILE}

ANCHOR_ROLES = ("product_anchor", "product_anchor_side")
TARGETED_EDIT, REGENERATE = "targeted_edit", "regenerate"
INSUFFICIENT = "insufficient_evidence"


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _aware(v: datetime | None) -> datetime | None:
    if v is not None and v.tzinfo is None:
        return v.replace(tzinfo=timezone.utc)
    return v


def _short(*parts: str) -> str:
    return hashlib.sha256("|".join(parts).encode()).hexdigest()[:12]


def lesson_key(loop: str, *parts: str) -> str:
    """At most 80 characters (`LessonEffect.lesson_key`); readable head, hashed tail."""
    head = ":".join(str(p)[:24] for p in parts)
    return f"{loop}:{head}"[:66] + ":" + _short(loop, *parts)


def _window(now: datetime) -> tuple[datetime, datetime]:
    return now - timedelta(days=WINDOW_DAYS), now


# ---- reading verdicts --------------------------------------------------------------------------

def fidelity_of(checks) -> tuple[str, list[str], list[str]]:
    """(status, codes, failing check names) of a candidate's product-truth fidelity verdict.
    The same place the production readback counts rejected frames by code."""
    from ..creative import failure_codes as FC

    pt = checks.get("product_truth") if isinstance(checks, dict) else None
    fid = pt.get("fidelity") if isinstance(pt, dict) else None
    if not isinstance(fid, dict) or fid.get("status") not in ("PASS", "FAIL", "UNKNOWN"):
        return "NONE", [], []
    codes = sorted({c for c in fid.get("codes") or [] if c in FC.ALL_CODES})
    names = sorted({str(c.get("check"))[:60] for c in fid.get("checks") or []
                    if isinstance(c, dict) and c.get("status") == "FAIL" and c.get("check")})
    return fid["status"], codes, names


def _family(slug: str, cache: dict, family_for) -> str:
    if slug not in cache:
        cache[slug] = family_for(slug)
    return cache[slug]


def _default_family(slug: str) -> str:
    from .image_lessons import family_of

    return family_of(slug)


def _candidates(db, since: datetime):
    from sqlalchemy import select

    from ..visual.image_records import ImageCandidate, ensure_tables as ensure_img

    ensure_img(db)
    with db.session() as s:
        rows = [(r.id, r.slug, r.role or "", r.run_key or "", int(r.attempt or 1),
                 _aware(r.created_at), dict(r.checks or {}), list(r.references or []),
                 r.outcome) for r in s.scalars(select(ImageCandidate).order_by(ImageCandidate.id))]
    return [r for r in rows if r[5] is None or r[5] >= since]


def _method(checks: dict) -> str:
    from ..visual.image_production import candidate_method_version

    return candidate_method_version(checks)[:120]


# ---- the store ---------------------------------------------------------------------------------

def _existing(db) -> dict[str, DerivedLesson]:
    from sqlalchemy import select

    with db.session() as s:
        rows = list(s.scalars(select(DerivedLesson).where(DerivedLesson.loop.in_(LOOPS))))
        s.expunge_all()
    return {r.key: r for r in rows}


def _write(db, found: list[dict], now: datetime) -> list[str]:
    """Create lessons not stored before. An existing key (active or retired) is left alone:
    its evidence is the provenance of a decision already taken."""
    existing = _existing(db)
    made = []
    with db.session() as s:
        for f in found:
            if f["key"] in existing:
                continue
            s.add(DerivedLesson(loop=f["loop"], key=f["key"], at=now, scope=f["scope"][:100],
                                direction=-1, statement=f["statement"],
                                evidence={**f["evidence"], "version": VERSION,
                                          "lever": f["lever"], "measurement": {
                                              "status": "not_applied"}},
                                active=True, applied=0))
            made.append(f["key"])
    return made


# ---- learners ----------------------------------------------------------------------------------

def learn_image(db, *, now: datetime | None = None, family_for=None) -> dict:
    """Repeated fidelity failure codes per (family, role), from judged candidate rows."""
    from ..visual import repair_routes as RR

    ensure_tables(db)
    now = now or _now()
    lo, hi = _window(now)
    family_for = family_for or _default_family
    cache: dict[str, str] = {}
    scopes: dict[tuple[str, str], dict] = {}
    for cid, slug, role, _run, _att, at, checks, _refs, _oc in _candidates(db, lo):
        status, codes, names = fidelity_of(checks)
        if status == "NONE":
            continue
        sc = scopes.setdefault((_family(slug, cache, family_for), role or "unstated"),
                               {"judged": [], "unknown": 0, "by_code": {}, "checks": {},
                                "methods": {}, "first": at, "last": at})
        if at is not None:
            sc["first"] = min(x for x in (sc["first"], at) if x is not None)
            sc["last"] = max(x for x in (sc["last"], at) if x is not None)
        if status == "UNKNOWN":
            sc["unknown"] += 1
            continue
        sc["judged"].append(cid)
        m = _method(checks)
        for code in codes if status == "FAIL" else ():
            sc["by_code"].setdefault(code, []).append(cid)
            sc["checks"].setdefault(code, {})
            for n in names:
                sc["checks"][code][n] = sc["checks"][code].get(n, 0) + 1
            sc["methods"].setdefault(code, {})
            sc["methods"][code][m] = sc["methods"][code].get(m, 0) + 1
    found, insufficient = [], []
    for (fam, role), sc in sorted(scopes.items()):
        n = len(sc["judged"])
        for code, ids in sorted(sc["by_code"].items()):
            k = len(ids)
            route = RR.ROUTES.get(code) or {}
            ok = n >= MIN_JUDGED and k >= MIN_FAILS and k / n >= MIN_RATE
            if not ok:
                insufficient.append({"scope": f"{fam}:{role}", "code": code, "k": k, "n": n})
                continue
            top = sorted(sc["checks"].get(code, {}).items(), key=lambda x: (-x[1], x[0]))[:3]
            methods = dict(sorted(sc["methods"].get(code, {}).items()))
            where = f" (checks {', '.join(c for c, _ in top)})" if top else ""
            method_txt = ", ".join(f"{m} {c}" for m, c in methods.items())
            found.append({
                "loop": LOOP_IMAGE, "key": lesson_key(LOOP_IMAGE, fam, role, code),
                "scope": f"{fam}:{role}",
                "lever": HOOK_EMPHASIS if route.get("negatives") else None,
                "statement": (f"{fam} {role} frames failed {code}{where} in {k} of {n} judged "
                              f"frames, {lo.date().isoformat()}..{hi.date().isoformat()}, "
                              f"under method {method_txt}."),
                "evidence": {"family": fam, "role": role, "code": code, "k": k, "n": n,
                             "rate": round(k / n, 4), "unknown": sc["unknown"],
                             "candidate_ids": ids[:MAX_IDS],
                             "judged_ids": sc["judged"][:MAX_IDS],
                             "checks": dict(top), "methods": methods,
                             "window": {"from": lo.isoformat(), "to": hi.isoformat(),
                                        "first": sc["first"].isoformat() if sc["first"] else None,
                                        "last": sc["last"].isoformat() if sc["last"] else None},
                             "negatives": list(route.get("negatives") or [])}})
    made = _write(db, found, now)
    return {"lessons_found": len(found), "new": made, "insufficient": insufficient,
            "scopes": len(scopes),
            "status": "lessons" if found else INSUFFICIENT}


def repair_attempts(db, *, since: datetime, family_for=None) -> list[dict]:
    """Every anchor repair: the FAILed attempt, the next attempt, its strategy and result."""
    family_for = family_for or _default_family
    cache: dict[str, str] = {}
    by: dict[tuple[str, str, int], tuple] = {}
    for row in _candidates(db, since):
        cid, slug, role, run, att = row[:5]
        if role in ANCHOR_ROLES and run:
            by.setdefault((run, role, att), row)
    out = []
    for (run, role, att), prior in sorted(by.items()):
        nxt = by.get((run, role, att + 1))
        if nxt is None:
            continue
        p_status, p_codes, _ = fidelity_of(prior[6])
        if p_status != "FAIL" or not p_codes:
            continue
        n_status, n_codes, _ = fidelity_of(nxt[6])
        strategy = (TARGETED_EDIT if any(isinstance(r, dict) and r.get("kind") ==
                                         "prior_candidate" for r in nxt[7]) else REGENERATE)
        for code in p_codes:
            out.append({"code": code, "family": _family(prior[1], cache, family_for),
                        "role": role, "run_key": run, "attempt": att + 1,
                        "prior_id": prior[0], "repair_id": nxt[0], "strategy": strategy,
                        "judged": n_status in ("PASS", "FAIL"),
                        "cleared": n_status in ("PASS", "FAIL") and code not in n_codes,
                        "passed": n_status == "PASS", "at": nxt[5]})
    return out


def learn_repair(db, *, now: datetime | None = None, family_for=None) -> dict:
    """A targeted edit that keeps failing to clear a code is a lesson to regenerate instead."""
    ensure_tables(db)
    now = now or _now()
    lo, hi = _window(now)
    rows = [r for r in repair_attempts(db, since=lo, family_for=family_for) if r["judged"]]
    by: dict[tuple[str, str], list[dict]] = {}
    for r in rows:
        by.setdefault((r["code"], r["strategy"]), []).append(r)
    found, insufficient, readings = [], [], []
    for (code, strategy), rs in sorted(by.items()):
        k, n = sum(1 for r in rs if r["cleared"]), len(rs)
        readings.append({"code": code, "strategy": strategy, "cleared": k, "n": n})
        if strategy != TARGETED_EDIT:
            continue       # regeneration is the fallback; there is nothing to switch it to
        other = by.get((code, REGENERATE)) or []
        ko, no = sum(1 for r in other if r["cleared"]), len(other)
        worse = not no or (ko / no) > (k / n)
        if not (n >= REPAIR_MIN_N and k / n <= REPAIR_MAX_RATE and worse):
            insufficient.append({"code": code, "strategy": strategy, "k": k, "n": n})
            continue
        found.append({
            "loop": LOOP_REPAIR, "key": lesson_key(LOOP_REPAIR, code, TARGETED_EDIT),
            "scope": f"repair:{code}", "lever": HOOK_REPAIR,
            "statement": (f"repair of {code} by targeted edit cleared it {k} of {n} times "
                          f"({lo.date().isoformat()}..{hi.date().isoformat()}); regeneration "
                          f"with the routed negatives " + (f"cleared it {ko} of {no}."
                                                           if no else "is untried.")),
            "evidence": {"code": code, "avoid": TARGETED_EDIT, "prefer": REGENERATE,
                         "k": k, "n": n, "rate": round(k / n, 4),
                         "alternative": {"k": ko, "n": no},
                         "repair_ids": [r["repair_id"] for r in rs][:MAX_IDS],
                         "prior_ids": [r["prior_id"] for r in rs][:MAX_IDS],
                         "window": {"from": lo.isoformat(), "to": hi.isoformat()}}})
    made = _write(db, found, now)
    return {"lessons_found": len(found), "new": made, "insufficient": insufficient,
            "readings": readings, "status": "lessons" if found else INSUFFICIENT}


def _pattern_rows(db, since: datetime) -> list:
    from sqlalchemy import select

    from .store import PatternObservation

    with db.session() as s:
        rows = [(r.id, r.source_key, r.slug, r.version, r.stage, bool(r.passed), r.family,
                 [c.get("code") for c in r.codes or [] if isinstance(c, dict)], _aware(r.at),
                 int(r.revision or 0))
                for r in s.scalars(select(PatternObservation).order_by(PatternObservation.id))]
    return [r for r in rows if r[8] is None or r[8] >= since]


def _rule_codes() -> set[str]:
    from ..runtime.engineering_ops import RULES

    return {c for _n, answers, _f in RULES for c in answers}


def learn_pattern(db, *, now: datetime | None = None) -> dict:
    """Repeated defect codes per (construction family, stage), per design."""
    ensure_tables(db)
    now = now or _now()
    lo, hi = _window(now)
    designs: dict[tuple[str, str], dict[str, dict]] = {}
    for rid, src, slug, ver, stage, passed, fam, codes, at, rev in _pattern_rows(db, lo):
        if rev:
            continue      # a revision is the repair, not a new design's first outcome
        d = designs.setdefault((fam or "unknown", stage), {})
        rec = d.setdefault(f"{slug}@{ver}", {"codes": set(), "sources": []})
        rec["codes"].update(c for c in codes if c)
        rec["sources"].append(src)
    answered = _rule_codes()
    found, insufficient = [], []
    for (fam, stage), per in sorted(designs.items()):
        n = len(per)
        codes = sorted({c for v in per.values() for c in v["codes"]})
        for code in codes:
            hits = sorted(k for k, v in per.items() if code in v["codes"])
            k = len(hits)
            if not (n >= MIN_JUDGED and k >= MIN_FAILS and k / n >= MIN_RATE):
                insufficient.append({"scope": f"{fam}:{stage}", "code": code, "k": k, "n": n})
                continue
            lever = HOOK_PRE_COMPILE if stage == "compile" and code in answered else None
            found.append({
                "loop": LOOP_PATTERN, "key": lesson_key(LOOP_PATTERN, fam, stage, code),
                "scope": f"{fam}:{stage}", "lever": lever,
                "statement": (f"{fam} designs carried {code} at {stage} in {k} of {n} designs, "
                              f"{lo.date().isoformat()}..{hi.date().isoformat()}."),
                "evidence": {"family": fam, "stage": stage, "code": code, "k": k, "n": n,
                             "rate": round(k / n, 4), "designs": hits[:MAX_IDS],
                             "sources": [s for h in hits for s in per[h]["sources"]][:MAX_IDS],
                             "window": {"from": lo.isoformat(), "to": hi.isoformat()}}})
    made = _write(db, found, now)
    return {"lessons_found": len(found), "new": made, "insufficient": insufficient,
            "families": len({f for f, _ in designs}),
            "status": "lessons" if found else INSUFFICIENT}


# ---- levers ------------------------------------------------------------------------------------

def _active(db, loop: str, scope: str | None = None) -> list[DerivedLesson]:
    from sqlalchemy import select

    ensure_tables(db)
    q = select(DerivedLesson).where(DerivedLesson.loop == loop,
                                    DerivedLesson.active == True)  # noqa: E712
    if scope is not None:
        q = q.where(DerivedLesson.scope == scope)
    with db.session() as s:
        rows = sorted(s.scalars(q), key=lambda r: r.key)
        s.expunge_all()
    return rows


def record_applied(db, lesson_key_: str, *, loop: str, subject: dict,
                   now: datetime | None = None) -> bool:
    """One application of a lesson to one subject. Idempotent per (lesson, subject)."""
    from sqlalchemy import select

    ensure_tables(db)
    now = now or _now()
    subj = "|".join(f"{k}={subject[k]}" for k in sorted(subject))
    key = f"{APPLIED}:{lesson_key_}:{_short(subj)}"
    with db.session() as s:
        row = s.scalar(select(LessonEffect).where(LessonEffect.key == key))
        if row is not None:
            row.count, row.last_at = int(row.count or 0) + 1, now
            return False
        s.add(LessonEffect(key=key, kind=APPLIED, lesson_key=lesson_key_,
                           department=DEPT_OF_LOOP[loop], hook=HOOK_OF_LOOP[loop],
                           subject=subj[:200], count=1, first_at=now, last_at=now,
                           detail=dict(subject)))
        les = s.scalar(select(DerivedLesson).where(DerivedLesson.key == lesson_key_))
        if les is not None:
            les.applied = int(les.applied or 0) + 1
    return True


def prompt_emphasis(db, *, family: str, role: str) -> dict:
    """The learned negatives for one family and role: {negatives, lessons}. Deterministic."""
    negs: list[str] = []
    keys: list[str] = []
    for les in _active(db, LOOP_IMAGE, f"{family}:{role}"):
        ev = les.evidence or {}
        if ev.get("lever") != HOOK_EMPHASIS:
            continue
        keys.append(les.key)
        for n in ev.get("negatives") or []:
            if isinstance(n, str) and n not in negs:
                negs.append(n)
    return {"negatives": negs, "lessons": keys}


def apply_emphasis(db, rules: dict, *, family: str, role: str, subject: dict) -> dict:
    """`rules` with the learned negatives appended after its own (and a repair's). Records
    an application per lesson only when the prompt actually changed."""
    em = prompt_emphasis(db, family=family, role=role)
    have = list(rules.get("negatives") or [])
    add = [n for n in em["negatives"] if n not in have]
    if not add:
        return rules
    for k in em["lessons"]:
        record_applied(db, k, loop=LOOP_IMAGE, subject=subject)
    return {**rules, "negatives": have + add}


def repair_strategy(db, *, codes) -> dict:
    """{strategy, lessons}: REGENERATE when an active lesson says the targeted edit keeps
    failing for one of these codes; otherwise TARGETED_EDIT (the default, unchanged)."""
    want = set(codes or ())
    keys = [les.key for les in _active(db, LOOP_REPAIR)
            if (les.evidence or {}).get("code") in want
            and (les.evidence or {}).get("lever") == HOOK_REPAIR]
    return {"strategy": REGENERATE if keys else TARGETED_EDIT, "lessons": keys}


def pre_compile_repair(db, cir, *, family: str):
    """(cir, lessons applied). The family's active compile lessons whose codes a revision rule
    answers: when the draft fails compile with those codes, the rule is applied now, as
    `cir.revise` would after the failure; the revision is kept only if it compiles."""
    from ..cir.compiler import compile_cir
    from ..runtime.engineering_ops import RULES

    lessons = [les for les in _active(db, LOOP_PATTERN, f"{family}:compile")
               if (les.evidence or {}).get("lever") == HOOK_PRE_COMPILE]
    if not lessons:
        return cir, []
    result = compile_cir(cir)
    if result.ok:
        return cir, []
    failing = {f.code for f in result.errors}
    for _name, answers, rule in RULES:
        hit = [les.key for les in lessons if (les.evidence or {}).get("code") in answers
               and (les.evidence or {}).get("code") in failing]
        if not hit:
            continue
        revised, _what = rule(cir)
        if revised is None or not compile_cir(revised).ok:
            continue
        for k in hit:
            record_applied(db, k, loop=LOOP_PATTERN,
                           subject={"design": f"{cir.slug}@{cir.version}"})
        return revised, hit
    return cir, []


# ---- measurement -------------------------------------------------------------------------------

def _applications(db) -> dict[str, list[dict]]:
    from sqlalchemy import select

    ensure_tables(db)
    with db.session() as s:
        rows = [(r.lesson_key, dict(r.detail or {}), _aware(r.first_at)) for r in
                s.scalars(select(LessonEffect).where(LessonEffect.kind == APPLIED))]
    out: dict[str, list[dict]] = {}
    for k, d, at in rows:
        out.setdefault(k, []).append({**d, "_at": at})
    return out


def _verdict(before: float, after_k: int, after_n: int, *, higher_is_better: bool) -> dict:
    if after_n < MEASURE_MIN_N:
        return {"status": "measuring", "after": [after_k, after_n],
                "needs": MEASURE_MIN_N}
    after = after_k / after_n
    helped = (after >= before + MIN_DROP) if higher_is_better else (after <= before - MIN_DROP)
    return {"status": "helped" if helped else "no_improvement", "before": round(before, 4),
            "after": [after_k, after_n], "after_rate": round(after, 4),
            "min_change": MIN_DROP}


def measure(db, *, now: datetime | None = None) -> dict:
    """Did the targeted failure fall under each applied lesson? Retire the ones that did not."""
    from sqlalchemy import select

    ensure_tables(db)
    now = now or _now()
    apps = _applications(db)
    cands = {(r[3], r[2], r[4]): r for r in _candidates(db, datetime(1970, 1, 1,
                                                                    tzinfo=timezone.utc))}
    repairs = None
    designs = None
    out = {"measured": 0, "helped": 0, "retired": [], "measuring": 0, "work_done": 0}
    with db.session() as s:
        rows = list(s.scalars(select(DerivedLesson).where(
            DerivedLesson.loop.in_(LOOPS), DerivedLesson.active == True)))  # noqa: E712
        for les in sorted(rows, key=lambda r: r.key):
            ev = dict(les.evidence or {})
            used = apps.get(les.key) or []
            if not used:
                continue
            code = ev.get("code")
            if les.loop == LOOP_IMAGE:
                k = n = 0
                for a in used:
                    r = cands.get((a.get("run_key"), a.get("role"), a.get("attempt")))
                    if r is None:
                        continue
                    status, codes, _ = fidelity_of(r[6])
                    if status in ("PASS", "FAIL"):
                        n += 1
                        k += 1 if status == "FAIL" and code in codes else 0
                v = _verdict(float(ev.get("rate") or 0), k, n, higher_is_better=False)
            elif les.loop == LOOP_REPAIR:
                if repairs is None:
                    repairs = {(r["run_key"], r["role"], r["attempt"], r["code"]): r
                               for r in repair_attempts(db, since=datetime(
                                   1970, 1, 1, tzinfo=timezone.utc))}
                k = n = 0
                for a in used:
                    r = repairs.get((a.get("run_key"), a.get("role"), a.get("attempt"), code))
                    if r is None or not r["judged"]:
                        continue
                    n += 1
                    k += 1 if r["cleared"] else 0
                v = _verdict(float(ev.get("rate") or 0), k, n, higher_is_better=True)
            else:
                # Every design of the family first observed at the stage after the lesson.
                if designs is None:
                    designs = _pattern_rows(db, datetime(1970, 1, 1, tzinfo=timezone.utc))
                since = _aware(les.at)
                first: dict[str, tuple] = {}      # design -> its first outcome at the stage
                for _id, _src, slug, ver, stage, _p, fam, codes, at, rev in designs:
                    d = f"{slug}@{ver}"
                    if (fam == ev.get("family") and stage == ev.get("stage") and not rev
                            and d not in first):
                        first[d] = (at, code in codes)
                after = [hit for at, hit in first.values()
                         if at is not None and since is not None and at >= since]
                v = _verdict(float(ev.get("rate") or 0), sum(after), len(after),
                             higher_is_better=False)
            v["at"] = now.isoformat()
            if ev.get("measurement") != v:
                ev["measurement"] = v
                out["work_done"] += 1
            if v["status"] == "measuring":
                out["measuring"] += 1
            else:
                out["measured"] += 1
                if v["status"] == "helped":
                    out["helped"] += 1
                else:
                    les.active = False
                    ev["retired"] = {"at": now.isoformat(), "why": "no measured improvement",
                                     "measurement": v}
                    out["retired"].append(les.key)
            les.evidence = ev
    return out


# ---- the job and the readback ------------------------------------------------------------------

def cycle(db, *, now: datetime | None = None, family_for=None) -> dict:
    """One pass: refresh pattern observations, learn from each source, measure, retire."""
    from . import pattern_lessons

    now = now or _now()
    harvested = pattern_lessons.harvest(db)["observed"]
    img = learn_image(db, now=now, family_for=family_for)
    rep = learn_repair(db, now=now, family_for=family_for)
    pat = learn_pattern(db, now=now)
    m = measure(db, now=now)
    new = len(img["new"]) + len(rep["new"]) + len(pat["new"])
    return {"version": VERSION, "pattern_observed": harvested,
            "image": {k: img[k] for k in ("status", "lessons_found", "new", "scopes")},
            "repair": {k: rep[k] for k in ("status", "lessons_found", "new")},
            "pattern": {k: pat[k] for k in ("status", "lessons_found", "new", "families")},
            "insufficient": {"image": len(img["insufficient"]),
                             "repair": len(rep["insufficient"]),
                             "pattern": len(pat["insufficient"])},
            "measure": m, "commerce": {"status": "UNMEASURED",
                                       "why": "no real orders; nothing is simulated"},
            "work_done": new + m["work_done"] + harvested}


def readback(db) -> dict:
    """Counts only: lessons from own image and pattern outcomes, applied, measured, retired."""
    from sqlalchemy import select

    ensure_tables(db)
    with db.session() as s:
        rows = [(r.loop, r.key, bool(r.active), dict(r.evidence or {}))
                for r in s.scalars(select(DerivedLesson).where(DerivedLesson.loop.in_(LOOPS)))]
    apps = _applications(db)

    def block(loops: tuple[str, ...]) -> dict:
        mine = [r for r in rows if r[0] in loops]
        meas = [r for r in mine if (r[3].get("measurement") or {}).get("status")
                in ("helped", "no_improvement")]
        return {"lessons": len(mine), "active": sum(1 for r in mine if r[2]),
                "with_lever": sum(1 for r in mine if r[3].get("lever")),
                "applied": sum(1 for r in mine if apps.get(r[1])),
                "applications": sum(len(apps.get(r[1]) or []) for r in mine),
                "measured": len(meas),
                "helped": sum(1 for r in meas
                              if r[3]["measurement"]["status"] == "helped"),
                "retired": sum(1 for r in mine if r[3].get("retired"))}

    try:
        from .commerce_lessons import readings

        orders = sum(int(r.get("orders") or 0) for r in readings(db).values())
    except Exception:  # noqa: BLE001 - unreadable commerce is unmeasured, never zero orders
        orders = None
    return {"version": VERSION, "image": block((LOOP_IMAGE, LOOP_REPAIR)),
            "image_failures": block((LOOP_IMAGE,)), "image_repairs": block((LOOP_REPAIR,)),
            "pattern": block((LOOP_PATTERN,)),
            # Commerce is not learned from here, and never from simulated orders.
            "commerce": {"status": "MEASURED" if orders else "UNMEASURED",
                         "real_orders": orders if orders is not None else "UNKNOWN",
                         "lessons": 0}}
