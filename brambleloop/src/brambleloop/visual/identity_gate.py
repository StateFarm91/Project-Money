"""Whole-person identity for a model-bearing frame: valid trial, review band, exact identity.

Wave-3 lane K12. Three requirements that sit on top of the existing Laura gate
(`visual.canonical.laura_verdict`, which is read-only here and is applied unchanged):

* **F-213 Identity Trial Validity.** A trial with missing reference bytes, unsupported
  provider conditioning, an expired reference, a missing judge pair or unmeasurable
  morphology is INVALID or UNMEASURED -- never a zero score and never evidence against a
  provider. `trial_validity` returns `score: None` and `counts_against_provider: False`
  for every such trial.
* **F-219 Human Review Escalation Band.** Obvious drift is auto-refused; anything that is
  not provably the same woman and not an obvious drift enters a review band, persisted in
  `visual_rnd_identity_reviews`. Ambiguous anatomy from obscured clothing or pose is never
  auto-approved.
* **F-732 Exact Identity, Not a Similar Person.** "A woman similar to Laura is not Laura."
  A pass needs every one of: the conditioning receipt proving the frame was made from her
  *current* canonical reference bytes (by sha256, `gateway.images.conditioning_receipt`),
  two independent judges who each read every locked face dimension as a match and the
  morphology floor as readable and matching, and a deterministic biometric floor (cosine
  similarity of face embeddings from a *qualified* embedder, computed here). ENG-VIS-IDENTITY
  built the method (`face_embedder`: YuNet + SFace ONNX on CPU, commercially licensed) and its
  calibration (`identity_calibration`), but production qualification needs >= 300 impostor
  faces and the owner's decision (IDENTITY_OWNER_DECISIONS.md), so `PRODUCTION_QUALIFICATIONS`
  is still empty, the floor is UNMEASURED and every non-drift frame HOLDs for review. That is
  the honest state, not a defect to route around.
* **V3 qualification (OA-V3-LAURA-QUALIFICATION, fixture-only).** An embedder becomes the
  biometric floor only through a validated qualification record (`validate_qualification`,
  `measure_biometric`). Production admits a record only from `PRODUCTION_QUALIFICATIONS`,
  which is empty, so production identity stays UNKNOWN. Fixture records are admitted only on
  explicit opt-in in shadow, and every result they touch carries `FIXTURE_LABEL`.

Nothing here generates, calls a model or spends. Nothing here approves an image for
publication: `visual.canonical.asset_status` remains the only publication status, and a
resolved review records what a reviewer saw rather than changing it.
"""
from __future__ import annotations

import hashlib
import json
import math
from datetime import datetime, timezone

from . import identity

GATE_VERSION = "identity-gate/1"

VALID, INVALID, UNMEASURED = "VALID", "INVALID", "UNMEASURED"
BAND_PASS, BAND_REVIEW, BAND_AUTO_REFUSE, BAND_INVALID = (
    "PASS", "REVIEW", "AUTO_REFUSE", "INVALID")

# Face-embedding models whose cosine similarity is admissible as the biometric floor, with
# the thresholds that model was qualified at: `match_at` and above is the same face,
# below `refuse_below` is a different face, between is borderline (review). Empty: no
# embedder has been installed or qualified (no face-embedding dependency in this build).
# Adding one is a qualification decision recorded here in code, never a caller argument.
# V3: the production wiring (`vision_judges.Adapters`) never reads this table; it admits an
# embedder only through a validated qualification record (`PRODUCTION_QUALIFICATIONS`,
# below, also empty). Kept for direct `assess` evidence; it stays empty in the build.
QUALIFIED_EMBEDDERS: dict[str, dict] = {}

REVIEW_DECISIONS = frozenset({"confirmed_same_person", "not_laura", "inconclusive"})


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _parse(ts) -> datetime | None:
    if isinstance(ts, datetime):
        return ts if ts.tzinfo else ts.replace(tzinfo=timezone.utc)
    try:
        d = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def _judges(evidence: dict) -> list[dict]:
    out, seen = [], set()
    for j in (evidence or {}).get("judges") or []:
        if not isinstance(j, dict):
            continue
        name = str(j.get("judge") or "").strip()
        scored = j.get("scored")
        if not name or not isinstance(scored, dict) or not scored or name in seen:
            continue
        seen.add(name)
        out.append({"judge": name, "scored": dict(scored)})
    return out


def _canon_hashes() -> tuple[set[str], set[str], str | None]:
    """(current reference hashes, superseded/forbidden hashes, error)."""
    from . import canonical

    current = {str(v).lower() for v in canonical.CURRENT_REFERENCE_HASHES.values()}
    try:
        forbidden = set(canonical.forbidden_hashes())
    except Exception as exc:  # noqa: BLE001 - an unreadable manifest vouches for nothing
        return current, set(), f"canon manifest unreadable ({type(exc).__name__})"
    return current, forbidden, None


# ---------------------------------------------------------------------------- F-213

def trial_validity(evidence: dict | None, *, now: datetime | None = None) -> dict:
    """Whether this identity trial is a measurement at all. Never a zero score."""
    now = now or _now()
    ev = dict(evidence or {})
    invalid: list[str] = []
    unmeasured: list[str] = []

    receipt = ev.get("conditioning") or {}
    refs = [r for r in (receipt.get("references") or []) if isinstance(r, dict)]
    if not receipt or not refs:
        invalid.append("missing_reference_bytes: no conditioning receipt names a reference")
    else:
        if any(not identity._is_sha256(r.get("sha256")) or not r.get("bytes") for r in refs):
            invalid.append("missing_reference_bytes: a reference has no hashed bytes")
        if not receipt.get("proven"):
            invalid.append("unsupported_conditioning: the provider request did not carry "
                           "every reference (gateway.images.conditioning_receipt)")
        current, forbidden, err = _canon_hashes()
        if err:
            invalid.append(f"reference_unverifiable: {err}")
        shas = {str(r.get("sha256") or "").lower() for r in refs}
        expired = sorted(s[:12] for s in shas if s in forbidden)
        # A product chart conditions the fabric, not the woman: declared by hash, it is
        # exempt from the "is this her reference" question (it must still be transmitted).
        product_refs = {str(x).lower() for x in ev.get("non_identity_references") or ()}
        foreign = sorted(s[:12] for s in shas if s and s not in forbidden
                         and s not in current and s not in product_refs)
        if expired:
            invalid.append(f"expired_reference: {expired} are superseded/historical canon "
                           f"assets, not her current references")
        if foreign:
            invalid.append(f"reference_not_canonical: {foreign} are not her current "
                           f"reference bytes")
        from . import canonical
        if canonical.FACE_SHA256 not in shas:
            invalid.append("missing_reference_bytes: the canonical face reference was not "
                           "among the conditioning references")
        # ENG-VIS-IDENTITY: every Laura image is conditioned on ALL THREE canonical references
        # (face, torso, full body; D-W4-LAURA-FLUX3). A frame made from fewer is not a trial.
        absent = sorted(f for f, h in canonical.CURRENT_REFERENCE_HASHES.items()
                        if h != canonical.FACE_SHA256 and h not in shas)
        if absent:
            invalid.append(f"missing_reference_bytes: canonical {absent} not among the "
                           f"conditioning references (all three are mandatory)")
    for meta in ev.get("references") or []:
        exp = _parse((meta or {}).get("expires_at")) if isinstance(meta, dict) else None
        if exp is not None and exp <= now:
            invalid.append(f"expired_reference: {str(meta.get('sha256') or '')[:12]} "
                           f"expired at {exp.isoformat()}")

    judges = _judges(ev)
    if len(judges) < 2:
        unmeasured.append(f"missing_judge_pair: {len(judges)} independent judge reading(s); "
                          f"two are required")
    for j in judges:
        g = identity._group_verdict(j["scored"], identity.MORPHOLOGY_DIMENSIONS,
                                    identity.MIN_MEASURABLE["morphology"],
                                    identity.REQUIRED_MEASURABLE["morphology"])
        if g["verdict"] == "unverifiable":
            unmeasured.append(f"unmeasurable_morphology: judge {j['judge']} could read "
                              f"{g['measurable']} (required {g['required']}, floor "
                              f"{g['floor']})")

    validity = INVALID if invalid else (UNMEASURED if unmeasured else VALID)
    return {"validity": validity, "reasons": invalid + unmeasured,
            "judges": [j["judge"] for j in judges],
            # Never a zero, never evidence against a provider unless the trial was valid.
            "score": None, "counts_against_provider": validity == VALID,
            "rule": "F-213: an invalid or unmeasured trial is not a score"}


# ---------------------------------------------------------------------------- F-732

def biometric_floor(bio: dict | None) -> dict:
    """Cosine similarity of two face embeddings from a qualified embedder, computed here."""
    bio = dict(bio or {})
    name = str(bio.get("embedder") or "")
    spec = QUALIFIED_EMBEDDERS.get(name)
    if spec is None:
        return {"status": UNMEASURED, "similarity": None,
                "why": (f"no qualified face-embedding model{' ' + repr(name) if name else ''}"
                        f"; the biometric floor is gated on installing and qualifying one")}
    return _cosine_floor(bio.get("reference"), bio.get("frame"), spec, name)


def _cosine_floor(a, b, spec: dict, name: str) -> dict:
    """The floor itself: cosine of two embeddings against the embedder's own thresholds."""
    a, b = a or [], b or []
    try:
        a, b = [float(x) for x in a], [float(x) for x in b]
    except (TypeError, ValueError):
        return {"status": UNMEASURED, "similarity": None, "why": "non-numeric embedding"}
    na, nb = math.sqrt(sum(x * x for x in a)), math.sqrt(sum(x * x for x in b))
    if not a or len(a) != len(b) or na == 0 or nb == 0:
        return {"status": UNMEASURED, "similarity": None,
                "why": "embeddings missing, empty or of different lengths"}
    sim = round(sum(x * y for x, y in zip(a, b)) / (na * nb), 6)
    if sim >= float(spec["match_at"]):
        status = "PASS"
    elif sim < float(spec["refuse_below"]):
        status = "FAIL"
    else:
        status = "BORDERLINE"
    return {"status": status, "similarity": sim, "embedder": name,
            "match_at": spec["match_at"], "refuse_below": spec["refuse_below"],
            "why": f"cosine {sim} under {name}"}


# ---------------------------------------------------------------------------- V3 qualification
#
# OA-V3-LAURA-QUALIFICATION (owner, fixture-only): an embedder is admissible as the biometric
# floor only through a *qualification record* -- which embedder, its version, the hash of its
# weights, the calibration evidence it was qualified on (against her current canonical
# references) and the owner decision that admitted it -- validated here, deterministically.
# A record is never a caller's say-so:
#
# * production admits only a record that is on `PRODUCTION_QUALIFICATIONS` (by its sha256),
#   is not fixture-only, carries an owner decision scoped to production, and matches the
#   embedder actually in use. That register is EMPTY: no embedder has been funded, run on
#   evidence or independently validated, so production identity stays UNKNOWN exactly as
#   before (provider choice and spend are an OWNER ACTION);
# * a fixture record (`fixture_only: True`) is admitted only where a caller explicitly opts
#   into fixtures *and* the phase is shadow, and every result it touches is labelled
#   `FIXTURE_LABEL`: a fixture PASS is a test of the wiring, never identity certification.
#
# The thresholds a record carries are the embedder's own `match_at` / `refuse_below`, applied
# by the same `_cosine_floor` as `QUALIFIED_EMBEDDERS`; nothing here relaxes any rule of
# `assess`. `QUALIFIED_EMBEDDERS` stays empty and the production wiring (`vision_judges`)
# never reads it: embeddings are computed here from the image bytes, never supplied.

QUALIFICATION_VERSION = "embedder-qualification/1"
FIXTURE_LABEL = ("FIXTURE ONLY: stand-in embedder and simulated judges "
                 "(OA-V3-LAURA-QUALIFICATION). Not identity certification; real identity "
                 "qualification remains UNKNOWN until validated with approved providers.")
CERT_FIXTURE, CERT_QUALIFIED = "fixture_only_not_certification", "qualified"
FIXTURE_DECISION_ID = "OA-V3-LAURA-QUALIFICATION"
SCOPE_PRODUCTION, SCOPE_FIXTURE = "production", "fixture_only"

# Owner-funded, independently validated qualification records admitted for production. EMPTY:
# adding one is an owner decision with calibration evidence, recorded here in code.
PRODUCTION_QUALIFICATIONS: tuple[dict, ...] = ()

# ---- D-OWNER-LAURA-REVIEW (prepared, OFF): an owner's step-up review in place of the floor ----
#
# Prepared so it is ready the moment the owner rules; it changes nothing until then. When the
# ruling id below is on `OWNER_RULINGS` (a reviewed code change made only on the owner's
# ruling), a Laura frame whose identity is HOLD ONLY because the biometric floor is not
# production-qualified -- a valid trial whose current canonical reference bytes are proven
# sent, no drift, no unread locked dimension, and two independent vendors both reading Laura --
# reads identity PASS when, and only when, the owner confirmed those exact bytes as the same
# person in a step-up review (`resolve(..., decision="confirmed_same_person", step_up=True)`).
# Nothing here lowers a threshold, fakes a biometric match or touches the canonical references.
LAURA_REVIEW_RULING = "D-OWNER-LAURA-REVIEW"
# Owner rulings this module recognises: id -> {"decided_at": datetime, "owner_words": str}.
# Adding an entry is the owner's decision, never a default.
#
# D-OWNER-LAURA-REVIEW (2026-11-29T03:20Z): the owner was asked, in the integrating session,
# whether a Laura frame held ONLY because the biometric method is not production-qualified --
# both independent vision vendors reading Laura, no drift -- may pass identity on the owner's
# own step-up review of those exact bytes, which also counts as their approval to publish them
# ("Reply 'yes, I'll confirm Laura myself'"). The owner answered, in their own words: "Yes".
OWNER_RULINGS: dict[str, dict] = {
    LAURA_REVIEW_RULING: {
        "decided_at": datetime(2026, 11, 29, 3, 20, tzinfo=timezone.utc),
        "owner_words": "Yes",
    },
}
REVIEW_BASIS = "owner_step_up_review"
BIOMETRIC_HOLD_PREFIX = "the biometric method is not production-qualified"


def laura_review_ruled(now: datetime | None = None) -> bool:
    """Whether D-OWNER-LAURA-REVIEW is in force (fail closed)."""
    try:
        r = OWNER_RULINGS.get(LAURA_REVIEW_RULING)
        if not r:
            return False
        at = r["decided_at"]
        at = at if at.tzinfo else at.replace(tzinfo=timezone.utc)
        return (now or _now()) >= at
    except Exception:  # noqa: BLE001 - an unreadable table rules nothing
        return False


def review_eligible(check: dict | None) -> tuple[bool, str]:
    """Whether a stored identity reading is HOLD only for the unqualified biometric floor."""
    c = dict(check or {})
    if c.get("fixture_only"):
        return False, "a fixture reading is never reviewed into a pass"
    if c.get("status") != "UNKNOWN" or c.get("verdict") != "HOLD":
        return False, f"identity is {c.get('status')}/{c.get('verdict')}, not a HOLD"
    if c.get("band") != BAND_REVIEW or c.get("validity") != VALID:
        return False, f"band {c.get('band')}, trial {c.get('validity')}: not a valid trial"
    if not c.get("conditioning_proven"):
        return False, "the canonical reference bytes are not proven sent"
    if c.get("failed"):
        return False, f"locked dimensions not read as a match: {c.get('failed')}"
    agree = c.get("judge_agreement") or {}
    if agree.get("state") != "agree" or agree.get("reading") != "laura":
        return False, "the independent judges do not both read Laura"
    from .vision_judges import _independence_key

    vendors = {_independence_key(j) for j in c.get("judges") or []}
    if len(vendors) < 2:
        return False, "fewer than two independent vendors read the frame"
    if (c.get("biometric") or {}).get("status") == "PASS":
        return False, "the biometric floor is not what holds this frame"
    holds = list(c.get("hold_reasons") or [])
    if not holds or any(not str(h).startswith(BIOMETRIC_HOLD_PREFIX) for h in holds):
        return False, f"held for more than the unqualified floor: {holds}"
    return True, ""


def owner_confirmed_review(db, sha256: str) -> dict | None:
    """The newest resolved review of these exact bytes, if the owner confirmed them as the same
    person with a step-up; any later contrary decision wins (None), and an owner's step-up
    "not Laura" on these bytes is final (`owner_not_laura_review`)."""
    if db is None or not sha256:
        return None
    if owner_not_laura_review(db, sha256) is not None:
        return None
    from sqlalchemy import select

    from .rnd import models as M

    try:
        M.ensure_tables(db)
        with M.session(db) as s:
            row = s.scalar(select(M.VisualIdentityReview).where(
                M.VisualIdentityReview.image_sha256 == str(sha256).lower()[:64],
                M.VisualIdentityReview.state == "resolved")
                .order_by(M.VisualIdentityReview.id.desc()).limit(1))
            if row is None or row.decision != "confirmed_same_person":
                return None
            su = (row.evidence or {}).get("owner_step_up") or {}
            if su.get("step_up") is not True or not str(row.reviewer).startswith("owner:"):
                return None
            return {"review_id": row.id, "reviewer": row.reviewer,
                    "resolved_at": row.resolved_at.isoformat() if row.resolved_at else None,
                    "via": su.get("via")}
    except Exception:  # noqa: BLE001 - unreadable evidence confirms nothing
        return None


def owner_not_laura_review(db, sha256: str) -> dict | None:
    """The owner's newest step-up reading "not Laura" of these exact bytes (an answer on the
    Laura gallery card), if any. Such bytes read identity FAIL for good: no later review makes
    them count, and an owner's "not Laura" only ever tightens, ruling or no ruling."""
    if db is None or not sha256:
        return None
    from sqlalchemy import select

    from .rnd import models as M

    try:
        M.ensure_tables(db)
        with M.session(db) as s:
            for row in s.scalars(select(M.VisualIdentityReview).where(
                    M.VisualIdentityReview.image_sha256 == str(sha256).lower()[:64],
                    M.VisualIdentityReview.state == "resolved",
                    M.VisualIdentityReview.decision == "not_laura")
                    .order_by(M.VisualIdentityReview.id.desc())):
                su = (row.evidence or {}).get("owner_step_up") or {}
                if su.get("step_up") is not True or not str(row.reviewer).startswith("owner:"):
                    continue
                return {"review_id": row.id, "reviewer": row.reviewer,
                        "resolved_at": (row.resolved_at.isoformat() if row.resolved_at
                                        else None), "via": su.get("via")}
            return None
    except Exception:  # noqa: BLE001 - an unreadable record proves nothing either way
        return None


def owner_review_identity(db, sha256: str, check: dict | None, *,
                          now: datetime | None = None) -> dict | None:
    """Identity PASS from the owner's step-up review of these exact bytes, under the ruling;
    None in every other case (ruling absent, frame not eligible, no confirmed review)."""
    if not laura_review_ruled(now):
        return None
    ok, _why = review_eligible(check)
    if not ok:
        return None
    rev = owner_confirmed_review(db, sha256)
    if rev is None:
        return None
    return {"status": "PASS", "basis": REVIEW_BASIS, "ruling": LAURA_REVIEW_RULING, **rev,
            "why": (f"{LAURA_REVIEW_RULING}: the owner confirmed these exact bytes as Laura "
                    f"in step-up review {rev['review_id']}; two independent vendors read "
                    f"her, no drift; the biometric floor stays UNMEASURED")}


def checks_with_owner_review(db, sha256: str, checks: dict, technical: str | None = None
                             ) -> tuple[dict, str | None, dict | None]:
    """A frame's stored checks as a publication gate must read them, with the owner's step-up
    review of these exact bytes applied: "not Laura" makes identity FAIL (always); under the
    ruling, a confirmed review of an eligible HOLD makes it PASS. Returns (checks, technical
    status, review). The technical verdict is recomputed only where the review decided
    identity; the stored record is never rewritten."""
    out = dict(checks or {})
    rejected = owner_not_laura_review(db, sha256)
    if rejected is not None:
        out["identity"] = {"status": "FAIL", "basis": REVIEW_BASIS,
                           "why": f"the owner read these bytes as NOT Laura (review "
                                  f"{rejected['review_id']})"}
        return out, "FAIL", rejected
    review = owner_review_identity(db, sha256, out.get("identity"))
    if review is None:
        return out, technical, None
    out["identity"] = {"status": "PASS", "basis": REVIEW_BASIS, "why": review["why"]}
    from . import candidate_gates as CG

    tech = CG.technical_of({k: v for k, v in out.items()
                            if not str(k).startswith("_") and isinstance(v, dict)
                            and "status" in v})
    return out, tech, review


def production_calibration_refusals(cal: dict) -> list[str]:
    """ENG-VIS-IDENTITY: a production record must cite calibration that meets the floors in
    `identity_calibration` (sample sizes, the false-accept upper bound, the false-reject rate)
    and that calibration itself declared production-ready. A record cannot claim less."""
    from . import identity_calibration as C

    out = []
    gen, imp = cal.get("genuine_pairs"), cal.get("impostor_pairs")
    if not isinstance(gen, int) or isinstance(gen, bool) or gen < C.MIN_GENUINE_PRODUCTION:
        out.append(f"production calibration needs >= {C.MIN_GENUINE_PRODUCTION} genuine "
                   f"samples (has {gen})")
    if not isinstance(imp, int) or isinstance(imp, bool) or imp < C.MIN_IMPOSTOR_PRODUCTION:
        out.append(f"production calibration needs >= {C.MIN_IMPOSTOR_PRODUCTION} impostor "
                   f"faces (has {imp})")
    for k, cap in (("far_upper_95", C.MAX_FAR_UPPER_95), ("frr", C.MAX_FRR)):
        v = cal.get(k)
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 <= v <= cap:
            out.append(f"production calibration {k} {v!r} is unmeasured or above {cap}")
    if cal.get("production_ready") is not True:
        out.append("the calibration evidence did not declare itself production_ready")
    # F2: the rates (and the counts the floors apply to) must come from a held-out subset
    # disjoint from the one that set the thresholds; in-sample FAR is 0 by construction.
    if cal.get("evaluation") != C.HELD_OUT or cal.get("calibration_version") != \
            C.CALIBRATION_VERSION or cal.get("split_method") != C.SPLIT_METHOD:
        out.append("production calibration must measure FAR/FRR on a held-out subset "
                   f"({C.CALIBRATION_VERSION}, {C.SPLIT_METHOD}); in-sample evidence refused")
    return out


_RECORD_FIELDS = ("version", "embedder", "embedder_version", "weights_sha256", "calibration",
                  "owner_decision", "fixture_only")


def _is_hex64(v) -> bool:
    s = str(v or "")
    return len(s) == 64 and all(c in "0123456789abcdef" for c in s)


def record_sha256(record: dict) -> str:
    """The content hash of a qualification record (every field but its own hash)."""
    body = {k: (record or {}).get(k) for k in _RECORD_FIELDS}
    return hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":"),
                                     default=str).encode()).hexdigest()


def qualification_record(*, embedder: str, embedder_version: str, weights_sha256: str,
                         calibration: dict, owner_decision: dict,
                         fixture_only: bool) -> dict:
    """A qualification record with its content hash. Building one admits nothing."""
    rec = {"version": QUALIFICATION_VERSION, "embedder": embedder,
           "embedder_version": embedder_version, "weights_sha256": weights_sha256,
           "calibration": dict(calibration or {}), "owner_decision": dict(owner_decision or {}),
           "fixture_only": fixture_only}
    rec["record_sha256"] = record_sha256(rec)
    return rec


def _phase() -> str:
    import os

    return (os.environ.get("BRAMBLELOOP_PHASE") or "shadow").strip().lower() or "shadow"


def validate_qualification(record: dict | None, *, embedder=None,
                           allow_fixture: bool = False) -> dict:
    """Whether this record admits its embedder as the biometric floor, and why not."""
    from . import canonical

    rec = record if isinstance(record, dict) else {}
    refused: list[str] = []
    if not rec:
        return {"admitted": False, "reasons": ["no qualification record"], "spec": None,
                "fixture_only": None, "certification": None}
    if rec.get("version") != QUALIFICATION_VERSION:
        refused.append(f"record version {rec.get('version')!r} is not {QUALIFICATION_VERSION}")
    if not _is_hex64(rec.get("record_sha256")) or rec.get("record_sha256") != record_sha256(rec):
        refused.append("record_sha256 does not match the record's content")
    name, ver = str(rec.get("embedder") or ""), str(rec.get("embedder_version") or "")
    if not name or not ver:
        refused.append("the record does not name the embedder and its version")
    if not _is_hex64(rec.get("weights_sha256")):
        refused.append("weights_sha256 is not a sha256")
    fixture = rec.get("fixture_only")
    if not isinstance(fixture, bool):
        refused.append("fixture_only must be declared true or false")
    cal = rec.get("calibration") if isinstance(rec.get("calibration"), dict) else {}
    spec = None
    try:
        match_at, refuse_below = float(cal["match_at"]), float(cal["refuse_below"])
        if not (0.0 < refuse_below < match_at <= 1.0):
            refused.append(f"thresholds out of order (refuse_below {refuse_below}, "
                           f"match_at {match_at})")
        else:
            spec = {"match_at": match_at, "refuse_below": refuse_below}
    except (KeyError, TypeError, ValueError):
        refused.append("calibration carries no numeric match_at / refuse_below")
    if not _is_hex64(cal.get("evidence_sha256")):
        refused.append("calibration evidence is not hashed (evidence_sha256)")
    for k in ("genuine_pairs", "impostor_pairs"):
        n = cal.get(k)
        if isinstance(n, bool) or not isinstance(n, int) or n <= 0:
            refused.append(f"calibration {k} must be a positive count")
    if rec.get("fixture_only") is False:
        refused += production_calibration_refusals(cal)
    current = {str(v).lower() for v in canonical.CURRENT_REFERENCE_HASHES.values()}
    named = {str(v).lower() for v in cal.get("canonical_references") or ()}
    if named != current:
        refused.append("calibration was not measured against her current canonical "
                       "references (canonical.CURRENT_REFERENCE_HASHES)")
    frames = list(cal.get("reference_frames") or ())
    if not frames or any(f not in canonical.CURRENT_REFERENCE_HASHES for f in frames):
        refused.append("calibration names no valid canonical reference frame to compare against")
    dec = rec.get("owner_decision") if isinstance(rec.get("owner_decision"), dict) else {}
    if not str(dec.get("decision_id") or "").strip() or not str(dec.get("decided_by") or
                                                                "").strip():
        refused.append("no owner decision (decision_id and decided_by) admits this embedder")
    elif dec.get("decision") != "approved":
        refused.append(f"owner decision {dec.get('decision_id')} is not 'approved'")
    if _parse(dec.get("decided_at")) is None:
        refused.append("the owner decision has no valid decided_at")
    scope = dec.get("scope")
    if fixture is True:
        if scope != SCOPE_FIXTURE:
            refused.append("a fixture record's decision must be scoped fixture_only")
        if not allow_fixture:
            refused.append("fixture-only record refused: production never admits a fixture "
                           "embedder")
        elif _phase() != "shadow":
            refused.append(f"fixture-only record refused outside shadow (phase {_phase()})")
    elif fixture is False:
        if scope != SCOPE_PRODUCTION:
            refused.append("the owner decision is not scoped to production")
        if rec.get("record_sha256") not in {r.get("record_sha256")
                                            for r in PRODUCTION_QUALIFICATIONS}:
            refused.append("not on the owner-funded production register "
                           "(identity_gate.PRODUCTION_QUALIFICATIONS is empty: no embedder "
                           "is qualified; OWNER ACTION)")
    if embedder is not None:
        got = (str(getattr(embedder, "name", "") or ""),
               str(getattr(embedder, "version", "") or ""))
        if got != (name, ver):
            refused.append(f"the embedder in use {got} is not the qualified one {(name, ver)}")
        w = str(getattr(embedder, "weights_sha256", "") or "")
        if w != rec.get("weights_sha256"):
            refused.append("the embedder in use does not carry the qualified weights hash")
    admitted = not refused
    return {"admitted": admitted, "reasons": refused, "spec": spec if admitted else None,
            "fixture_only": fixture if isinstance(fixture, bool) else None,
            "embedder": name, "embedder_version": ver,
            "record_sha256": rec.get("record_sha256"),
            "certification": ((CERT_FIXTURE if fixture else CERT_QUALIFIED) if admitted
                              else None)}


def _embed(embedder, data: bytes):
    try:
        vec = embedder.embed(data)
    except Exception as exc:  # noqa: BLE001 - an embedding that was not made is UNMEASURED
        return None, f"{type(exc).__name__}: {str(exc)[:160]}"
    return vec, ""


def measure_biometric(embedder, record: dict | None, frame: bytes, references: dict, *,
                      allow_fixture: bool = False) -> dict:
    """The biometric floor computed here: the embedder's similarity of the frame to each of
    her canonical reference frames the record was calibrated on (verified by sha256). The
    worst similarity counts. Any refusal is UNMEASURED, so `assess` can never PASS on it."""
    from . import canonical

    q = validate_qualification(record, embedder=embedder, allow_fixture=allow_fixture)
    base = {"qualification": {k: q.get(k) for k in ("admitted", "embedder", "embedder_version",
                                                     "record_sha256", "fixture_only",
                                                     "certification", "reasons")}}
    if q.get("fixture_only") is True:
        base["certification"] = FIXTURE_LABEL
    if embedder is None:
        return {**base, "status": UNMEASURED, "similarity": None,
                "why": "no face-embedding model is configured"}
    if not q["admitted"]:
        return {**base, "status": UNMEASURED, "similarity": None,
                "why": "embedder not qualified: " + "; ".join(q["reasons"])}
    if not frame:
        return {**base, "status": UNMEASURED, "similarity": None, "why": "no frame bytes"}
    fvec, err = _embed(embedder, frame)
    if err:
        return {**base, "status": UNMEASURED, "similarity": None, "why": err}
    frames = list(record["calibration"]["reference_frames"])
    results = []
    for f in frames:
        data = (references or {}).get(f) or b""
        if not data or hashlib.sha256(data).hexdigest() != canonical.CURRENT_REFERENCE_HASHES[f]:
            return {**base, "status": UNMEASURED, "similarity": None,
                    "why": f"canonical reference {f} unreadable by its recorded sha256"}
        rvec, err = _embed(embedder, data)
        if err:
            return {**base, "status": UNMEASURED, "similarity": None, "why": err}
        r = _cosine_floor(rvec, fvec, q["spec"], q["embedder"])
        if r["status"] == UNMEASURED:
            return {**base, **r}
        results.append({"frame": f, **r})
    worst = min(results, key=lambda r: r["similarity"])
    return {**base, **{k: v for k, v in worst.items() if k != "frame"},
            "against": [{"frame": r["frame"], "similarity": r["similarity"]} for r in results],
            "why": f"{worst['why']} (worst of {len(results)} canonical reference frame(s))"}


def assess(evidence: dict | None, *, now: datetime | None = None,
           biometric: dict | None = None) -> dict:
    """The identity gate for one frame, with the consumer-facing `verdict` (ENG-VIS-IDENTITY).

    `verdict` is what every consumer (the gallery certificate, the FLUX provider's retry loop)
    reads: PASS, HOLD or REFUSE. PASS needs `status` PASS *and* a biometric floor computed by a
    method admitted with production qualification (`certification == "qualified"`); a fixture
    floor, the legacy `QUALIFIED_EMBEDDERS` table or anything unmeasured is HOLD. UNKNOWN is
    never PASS. `judge_agreement` records whether the independent judges agreed; disagreement
    is never a PASS and its reason is stated."""
    g = _assess(evidence, now=now, biometric=biometric)
    verdicts = g.get("judges") or []
    kinds = sorted({v.get("verdict") for v in verdicts})
    if len(verdicts) < 2:
        agreement = {"state": "insufficient", "judges": len(verdicts),
                     "why": f"{len(verdicts)} independent judge reading(s); two must agree"}
    elif len(kinds) == 1:
        agreement = {"state": "agree", "reading": kinds[0], "judges": len(verdicts)}
    else:
        agreement = {"state": "disagree", "judges": len(verdicts),
                     "readings": {v["judge"]: v.get("verdict") for v in verdicts},
                     "why": "judges disagree: " + "; ".join(
                         f"{v['judge']} read {v.get('verdict')}" for v in verdicts)}
    cert = ((g.get("biometric") or {}).get("qualification") or {}).get("certification")
    hold = []
    if agreement["state"] != "agree":
        hold.append(agreement["why"])
    if cert != CERT_QUALIFIED:
        hold.append("the biometric method is not production-qualified "
                    f"(certification {cert!r})")
    if g["status"] == "FAIL":
        verdict = "REFUSE"
    elif g["status"] == "PASS" and not hold:
        verdict = "PASS"
    else:
        verdict = "HOLD"
    out = {**g, "verdict": verdict, "judge_agreement": agreement,
           "hold_reasons": hold if verdict == "HOLD" else []}
    if agreement["state"] == "disagree" and agreement["why"] not in g["why"]:
        out["why"] = g["why"] + f" [{agreement['why']}]"
    return out


def _assess(evidence: dict | None, *, now: datetime | None = None,
            biometric: dict | None = None) -> dict:
    """The identity gate for one model-bearing frame: PASS, FAIL or UNKNOWN, with its band.

    Order: any drift read by any judge is auto-refused (FAIL) -- the existing rule, kept;
    an invalid trial is UNKNOWN (fix the trial, no review); everything else that is not
    provably her enters the REVIEW band (UNKNOWN, blocks); PASS needs a valid trial, both
    judges reading Laura with a matching morphology floor, and the biometric floor PASS.

    `biometric`: a floor already computed here (`measure_biometric`, from a validated
    qualification record); otherwise the evidence's embeddings are read against
    `QUALIFIED_EMBEDDERS`. A fixture floor labels the whole result as not certification.
    """
    from . import canonical

    ev = dict(evidence or {})
    validity = trial_validity(ev, now=now)
    judges = _judges(ev)
    verdicts = [{"judge": j["judge"], **canonical.laura_verdict(j["scored"])}
                for j in judges]
    drifted = sorted({d for v in verdicts for d in v["drifted"]})
    bio = (dict(biometric) if isinstance(biometric, dict)
           else biometric_floor(ev.get("biometric")))
    base = {"gate_version": GATE_VERSION, "validity": validity, "judges": verdicts,
            "biometric": bio, "rule": canonical.IDENTITY_RULE, "score": None,
            "publication_approved": False}
    if bio.get("certification") == FIXTURE_LABEL:
        base.update(certification=FIXTURE_LABEL, fixture_only=True)

    if not judges:
        return {**base, "status": "UNKNOWN", "band": BAND_INVALID,
                "why": "no identity reading: an unconfirmed likeness is not Laura",
                "failed": [], "review_required": False}
    if drifted or bio["status"] == "FAIL":
        why = (f"drift on {drifted}" if drifted else
               f"biometric floor below refusal threshold ({bio['similarity']})")
        return {**base, "status": "FAIL", "band": BAND_AUTO_REFUSE,
                "why": f"{why}. {canonical.IDENTITY_RULE}", "failed": drifted or ["biometric"],
                "review_required": False}
    if validity["validity"] == INVALID:
        return {**base, "status": "UNKNOWN", "band": BAND_INVALID,
                "why": "invalid trial: " + "; ".join(validity["reasons"]),
                "failed": [], "review_required": False}
    reasons = []
    if validity["validity"] == UNMEASURED:
        reasons += validity["reasons"]
    unread = sorted({d for v in verdicts for d in v["unread_locked"]})
    if unread:
        reasons.append(f"locked face dimensions not read as a match: {unread}")
    if bio["status"] != "PASS":
        reasons.append(f"biometric floor {bio['status']}: {bio['why']}")
    if reasons:
        return {**base, "status": "UNKNOWN", "band": BAND_REVIEW,
                "why": "borderline -- held for human review: " + "; ".join(reasons),
                "failed": unread, "review_required": True}
    return {**base, "status": "PASS", "band": BAND_PASS,
            "why": (f"Laura ({canonical.IDENTITY_ID}): current reference bytes proven sent, "
                    f"two judges read every locked dimension and morphology as a match, "
                    f"biometric {bio['similarity']} >= {bio['match_at']}"),
            "failed": [], "review_required": False}


# ---------------------------------------------------------------------------- production wiring

def production_floor(model_dir=None) -> dict:
    """The production biometric method: the installed embedder and the register record that
    qualifies it, or why there is none. Never raises; a missing piece means UNMEASURED.

    Returns {"embedder", "qualification", "why"}. `embedder` may be loaded while
    `qualification` is None (installed but not qualified): `measure_biometric` then reads
    UNMEASURED, and identity holds."""
    from . import face_embedder

    emb, why = face_embedder.try_load(model_dir)
    if emb is None:
        return {"embedder": None, "qualification": None, "why": why}
    for rec in PRODUCTION_QUALIFICATIONS:
        if (rec.get("embedder"), rec.get("embedder_version"), rec.get("weights_sha256")) == \
                (emb.name, emb.version, emb.weights_sha256):
            return {"embedder": emb, "qualification": rec, "why": ""}
    return {"embedder": emb, "qualification": None,
            "why": (f"{emb.name} is installed but no record on PRODUCTION_QUALIFICATIONS "
                    f"qualifies it (OWNER DECISION: IDENTITY_OWNER_DECISIONS.md)")}


def single_reading(scored: dict | None) -> dict:
    """Evidence for a caller that has one judge's per-dimension reading and nothing else."""
    return {"judges": ([{"judge": "single_reading", "scored": dict(scored)}]
                       if scored else [])}


# ---------------------------------------------------------------------------- F-219 queue

def open_review(db, *, product_class: str, subject: str, gate: dict,
                image_sha256: str = "", judgement_id: int | None = None) -> int | None:
    """Persist a REVIEW-band result. Idempotent per (subject, image) while open."""
    if not gate.get("review_required"):
        return None
    from sqlalchemy import select

    from .rnd import models as M

    M.ensure_tables(db)
    with M.session(db) as s:
        existing = s.scalar(select(M.VisualIdentityReview).where(
            M.VisualIdentityReview.subject == subject[:160],
            M.VisualIdentityReview.image_sha256 == (image_sha256 or "")[:64],
            M.VisualIdentityReview.state == "open"))
        if existing is not None:
            return existing.id
        row = M.VisualIdentityReview(
            product_class=product_class[:48], subject=subject[:160],
            image_sha256=(image_sha256 or "")[:64], judgement_id=judgement_id,
            band=gate.get("band") or BAND_REVIEW,
            reasons=[gate.get("why", "")[:2000]],
            evidence={k: gate.get(k) for k in ("validity", "biometric", "judges")})
        s.add(row)
        s.flush()
        return row.id


def resolve(db, review_id: int, *, decision: str, reviewer: str, note: str = "",
            step_up: bool = False, via: str = "") -> dict:
    """Record a human's reading. Does not approve anything for publication by itself.

    `step_up=True` records that the owner made this reading behind a fresh step-up (the caller
    enforces it, as `laura_approval.decide` does); only an `owner:` reviewer may claim one.
    Under D-OWNER-LAURA-REVIEW (off until the owner rules) such a confirmation is what
    `owner_review_identity` reads."""
    if decision not in REVIEW_DECISIONS:
        raise ValueError(f"decision must be one of {sorted(REVIEW_DECISIONS)}")
    if not str(reviewer or "").strip():
        raise ValueError("a review names its reviewer")
    if step_up and not str(reviewer).startswith("owner:"):
        raise ValueError("only an owner session can record a step-up review")
    from .rnd import models as M

    with M.session(db) as s:
        row = s.get(M.VisualIdentityReview, review_id)
        if row is None:
            raise LookupError(f"no identity review {review_id}")
        if row.state != "open":
            raise ValueError(f"identity review {review_id} is already {row.state}")
        row.state, row.decision = "resolved", decision
        row.reviewer, row.note = str(reviewer).strip()[:64], str(note)[:4000]
        row.resolved_at = _now()
        if step_up:
            row.evidence = {**dict(row.evidence or {}),
                            "owner_step_up": {"step_up": True, "via": str(via)[:40],
                                              "at": row.resolved_at.isoformat()}}
    return {"review": review_id, "decision": decision, "publication_approved": False,
            "why": ("a review records what was seen; publication status is only ever "
                    "`visual.canonical.asset_status`")}


def queue(db, *, state: str = "open", limit: int = 50) -> list[dict]:
    from sqlalchemy import desc, select

    from .rnd import models as M

    if not M.tables_exist(db):
        return []
    with M.session(db) as s:
        rows = s.scalars(select(M.VisualIdentityReview)
                         .where(M.VisualIdentityReview.state == state)
                         .order_by(desc(M.VisualIdentityReview.id)).limit(limit))
        return [{"id": r.id, "subject": r.subject, "product_class": r.product_class,
                 "image_sha256": r.image_sha256, "band": r.band, "reasons": r.reasons,
                 "opened_at": r.opened_at.isoformat() if r.opened_at else None,
                 "decision": r.decision or None} for r in rows]
