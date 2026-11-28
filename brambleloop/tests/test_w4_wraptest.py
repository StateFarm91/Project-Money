"""W4-WRAPTEST: the uncertified wrap experiment, EXPERIMENT mode and its one-command harness.

Offline: no network, no key, no spend. The "live rehearsal" replaces the BFL transport and the
Anthropic HTTP send with local fakes (as test_w4_fluxapi does) so the --live code path runs
end to end without leaving the process.

Proves:
- gate.certify, run through the real queue and handler in a scratch SHADOW DB, refuses the
  wrap (UNCALIBRATED_PRIMITIVE cable2x2), and its content hash is the CIR's;
- the orchestrator refuses the uncertified release without EXPERIMENT mode, and EXPERIMENT
  mode is refused on a non-scratch DB, without an opened experiment, or without an install;
- an experiment never reaches store.publish, image export, the Etsy payload/images, the
  publication or activation grant, or listing approval; experiment candidates are never
  publishable and carry the label;
- the dry run produces an approval card unattended, every generated image a labelled STUB;
- --live without keys refuses before anything is opened; the live path, rehearsed, reserves
  before every call, caps attempts at 2 per role, stops early on a hard flat-lay failure, and
  stays inside CA$5.00.

Run: cd brambleloop && PYTHONPATH=src:tests python tests/test_w4_wraptest.py
"""
from __future__ import annotations

import _tmp; _tmp.install()  # W3-HYG: per-process temp sandbox, removed at exit
import importlib.util
import io
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
os.environ["BRAMBLELOOP_ARTIFACT_DIR"] = tempfile.mkdtemp(prefix="wraptest-art-")

from PIL import Image  # noqa: E402

from brambleloop.agents.registry import Registry  # noqa: E402
from brambleloop.core.db import Database  # noqa: E402
from brambleloop.visual import experiment as XP  # noqa: E402
import _owner_grant; _owner_grant.scoped_owner_approvals()  # noqa: E402,E702  (WS4-0a)

FAILED: list[str] = []
HARNESS = ROOT / "research" / "final_build" / "w4" / "experiment_wrap" / "run.py"


def check(name, cond, detail=""):
    print(("OK " if cond else "FAIL ") + name + (f" -- {str(detail)[:600]}" if not cond else ""))
    if not cond:
        FAILED.append(name)


def harness():
    spec = importlib.util.spec_from_file_location("wraptest_run", HARNESS)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


H = harness()


def scratch(name="s"):
    d = Path(tempfile.mkdtemp(prefix=f"wraptest-{name}-"))
    db = Database(f"sqlite:///{d / 'x.db'}", scratch=True)
    db.create_all()
    Registry(db).seed_defaults()
    return db, d


def raises(fn, exc=XP.ExperimentRefused):
    try:
        fn()
    except exc as e:
        return str(e)
    except Exception as e:  # noqa: BLE001
        return f"WRONG {type(e).__name__}: {e}"
    return None


_CERT = {}


def certified_reading():
    """gate.certify through the real handler, once per process."""
    if not _CERT:
        db, d = scratch("cert")
        tl = H.Timeline()
        cir, cert = H.certify(db, tl)
        pdfs = H.render_pdfs(db, cir, tl)
        _CERT.update(cir=cir, cert=cert, pdfs=pdfs)
    return _CERT["cir"], _CERT["cert"], _CERT["pdfs"]


def opened(db, *, live=False):
    import hashlib

    cir, cert, pdfs = certified_reading()
    return XP.open_experiment(db, cir=cir, certification=cert,
                              pdf_sha256={k: hashlib.sha256(v).hexdigest()
                                          for k, v in pdfs.items()},
                              released_on=H.RELEASED_ON, budget_cad=5.0, live=live)


# D-OWNER-NO-SAMPLE-SIZING (2026-11-22): the wrap's cable2x2/fpdc/bpdc now size from
# documented standard-gauge defaults, so in production it certifies. This suite tests
# EXPERIMENT mode, which exists only for a REFUSED release, so it withdraws those defaults
# for this process to keep a refused release to test against (fail-closed path: a primitive
# with no documented default is still UNCALIBRATED_PRIMITIVE).
from brambleloop.cir import stitches as _st  # noqa: E402

for _code in ("cable2x2", "cable1x1", "fpdc", "bpdc"):
    _st.STANDARD_GAUGE_DEFAULTS.pop(_code, None)

# ---- certification ------------------------------------------------------------------------

def test_certification_refuses_the_wrap_through_the_real_chain():
    from brambleloop.creative.pattern_refs import release_hash_of

    cir, cert, pdfs = certified_reading()
    check("cert_refused", cert["granted"] is False, cert)
    check("cert_reason_is_uncalibrated_cable2x2",
          any("UNCALIBRATED_PRIMITIVE" in r and "cable2x2" in r for r in cert["reasons"]),
          cert["reasons"])
    check("cert_only_that_reason", all("UNCALIBRATED_PRIMITIVE" in r for r in cert["reasons"]),
          cert["reasons"])
    check("cert_content_hash_is_the_cirs", cert["content_hash"] == release_hash_of(cir))
    check("cert_ran_as_a_queued_job", isinstance(cert["job_id"], int) and cert["job_id"] > 0)
    check("pdfs_us_and_uk", set(pdfs) == {"US", "UK"} and all(
        b[:5] == b"%PDF-" for b in pdfs.values()))


# ---- opening ------------------------------------------------------------------------------

def test_experiment_is_scratch_only_and_content_bound():
    from brambleloop.core.models import AuditLog

    cir, cert, pdfs = certified_reading()
    d = Path(tempfile.mkdtemp(prefix="wraptest-prod-"))
    prod = Database(f"sqlite:///{d / 'p.db'}")          # explicit, NOT scratch
    prod.create_all()
    check("open_refused_on_non_scratch", raises(lambda: opened(prod)) is not None)
    # Even a forged row on a non-scratch database enables nothing.
    with prod.session() as s:
        s.add(AuditLog(actor="x", action=XP.ACTION_OPENED, artifact=f"{cir.slug}@{cir.version}",
                       detail={"release": cert["content_hash"], "slug": cir.slug}))
    check("registration_none_on_non_scratch",
          XP.registration(prod, cir.slug, cir.version) is None)
    check("context_refused_on_non_scratch",
          raises(lambda: XP.context_for(prod, cir.slug, cir.version, cert["content_hash"]))
          is not None)
    check("but_publication_still_refuses_the_forged_row",
          raises(lambda: XP.refuse_if_experiment(prod, cir.slug, cir.version, action="t"))
          is not None)

    db, _ = scratch("open")
    hashes = {k: __import__("hashlib").sha256(v).hexdigest() for k, v in pdfs.items()}
    base = dict(cir=cir, pdf_sha256=hashes, released_on=H.RELEASED_ON, budget_cad=5.0,
                live=False)
    check("open_refuses_a_granted_certificate",
          raises(lambda: XP.open_experiment(db, certification={**cert, "granted": True},
                                            **base)) is not None)
    check("open_refuses_another_content_hash",
          raises(lambda: XP.open_experiment(db, certification={**cert,
                                                               "content_hash": "0" * 64},
                                            **base)) is not None)
    check("open_refuses_a_missing_uk_pdf",
          raises(lambda: XP.open_experiment(db, certification=cert, **{
              **base, "pdf_sha256": {"US": hashes["US"]}})) is not None)
    check("open_refuses_a_budget_over_5",
          raises(lambda: XP.open_experiment(db, certification=cert,
                                            **{**base, "budget_cad": 5.01})) is not None)
    check("open_refuses_without_reasons",
          raises(lambda: XP.open_experiment(db, certification={**cert, "reasons": []},
                                            **base)) is not None)
    reg = opened(db)
    check("opened_is_uncertified_and_labelled",
          reg["certified"] is False and reg["label"] == XP.LABEL
          and reg["release"] == cert["content_hash"])
    check("open_is_idempotent", opened(db)["opened_at"] == reg["opened_at"])
    # Nothing certified was written.
    from sqlalchemy import select

    from brambleloop.core.models import PatternVersion

    with db.session() as s:
        pv = list(s.scalars(select(PatternVersion)))
    check("no_certificate_or_pattern_version_written", all(not p.certified for p in pv), pv)


# ---- the orchestrator ---------------------------------------------------------------------

def test_orchestrator_refuses_the_uncertified_release_without_experiment_mode():
    from brambleloop.visual import image_production as IP

    cir, cert, _ = certified_reading()
    db, _ = scratch("orch")
    inputs = {"slug": cir.slug, "version": cir.version, "release": cert["content_hash"],
              "stage": "retrieve_release", "round": 0}
    # D-OWNER-SALE-PIPELINE: a plain run first waits for for-sale admission (tested in
    # test_vis_gallery_e2e). Admit it so this test reaches the certification wait it checks.
    real_admission = IP.sale_admission
    IP.sale_admission = lambda *a, **k: {"admitted": True, "test_double": True,
                                         "why": "admitted for the wrap orchestrator test"}
    try:
        out = IP.run_stage(db, inputs, follow=lambda *a: None)
        check("plain_run_waits_for_certification", out.get("state") ==
              "awaiting_certified_pattern", out)
        exp_in = {**inputs, "experiment": True}
        check("experiment_flag_without_an_open_experiment_refused",
              raises(lambda: IP.run_stage(db, exp_in, follow=lambda *a: None)) is not None)
        reg = opened(db)
        out_plain = IP.run_stage(db, inputs, follow=lambda *a: None)
        check("plain_run_not_bound_by_an_open_experiment",
              out_plain.get("state") == "awaiting_certified_pattern", out_plain)
        check("open_but_not_installed_refused",
              raises(lambda: IP.run_stage(db, exp_in, follow=lambda *a: None)) is not None)
        rend = H.BudgetedRenderer(H.stub_renderer_class()(), XP.ExperimentBudget(cap_cad=5.0),
                                  live=False, per_role=2, log=[])
        XP.install(db, reg, judges_factory=H.StubJudges,
                   generator_factory=H.generator_factory(renderer=rend, live=False,
                                                         work_root=tempfile.mkdtemp()))
        sent = []
        out = IP.run_stage(db, exp_in, follow=lambda i, k: sent.append((i, k)))
        check("installed_experiment_passes_retrieve", out.get("next") == "prepare_references", out)
        check("next_stage_keeps_the_flag", sent and sent[0][0].get("experiment") is True, sent)
        rec = IP._stage_data(db, IP.run_key(cir.slug, cir.version, reg["release"]))
        r0 = rec["retrieve_release"]
        check("stage_record_stamped", r0.get("label") == XP.LABEL and r0["evidence"].get(
            "certified") is False and XP.LABEL in r0["evidence"]["why"], r0)
        XP.uninstall(reg)
    finally:
        IP.sale_admission = real_admission


def test_experiment_candidates_are_never_publishable():
    from brambleloop.visual import candidate_gates as CG

    cir, cert, _ = certified_reading()
    db, _ = scratch("cand")
    opened(db)
    buf = io.BytesIO()
    Image.new("RGB", (2048, 2048), (10, 80, 40)).save(buf, format="PNG")
    cand = {"data": buf.getvalue(), "slug": cir.slug, "version": cir.version,
            "release": cert["content_hash"], "role": "lifestyle", "provider": "stub",
            "model": "stub", "prompt": "p", "references": [], "laura_present": False,
            "experiment": True}
    v = CG.evaluate(db, cand, judges=H.StubJudges(db))
    check("experiment_binding_pass_is_content_identity_only",
          v["checks"]["binding"]["status"] == "PASS"
          and v["checks"]["binding"]["certified"] is False
          and XP.LABEL in v["checks"]["binding"]["why"], v["checks"]["binding"])
    check("never_publishable", v["publishable"] is False and v["publication"][
        "may_export"] is False)
    check("label_is_the_first_blocker", XP.LABEL in v["publication"]["blockers"][0])
    plain = CG.evaluate(db, {**cand, "experiment": False}, judges=H.StubJudges(db))
    check("without_the_flag_binding_fails", plain["checks"]["binding"]["status"] == "FAIL",
          plain["checks"]["binding"])


def test_publication_paths_refuse_an_experiment():
    from brambleloop.ops import activation_authority, publication_authority
    from brambleloop.publish import disclosed_listing
    from brambleloop.runtime import etsy_ops
    from brambleloop.visual import image_production as IP

    cir, cert, _ = certified_reading()
    db, _ = scratch("pub")
    reg = opened(db)
    for name, fn in (
            ("certified_payload", lambda: etsy_ops.certified_payload(db, cir.slug, cir.version)),
            ("certified_images", lambda: etsy_ops.certified_images(db, cir.slug, cir.version)),
            ("export_images", lambda: disclosed_listing.export_images(db, slug=cir.slug,
                                                                      description="")),
            ("publication_authority.approve", lambda: publication_authority.approve(
                db, authorization="x", slug=cir.slug, version=cir.version,
                release=reg["release"], expected_digest="d", reason="r")),
            ("activation_authority.approve", lambda: activation_authority.approve(
                db, authorization="x", slug=cir.slug, version=cir.version,
                expected_digest="d", reason="r"))):
        got = raises(fn)
        check(f"refused:{name}", got is not None and XP.LABEL in got, got)
    # store.publish through the real queue and handler, by the agent allowed to run it.
    try:
        H._publish_probe(db, reg)
        check("refused:store.publish", False, "probe returned")
    except XP.ExperimentRefused as exc:
        check("refused:store.publish", XP.LABEL in str(exc), exc)
    except Exception as exc:  # noqa: BLE001
        check("refused:store.publish", False, exc)
    # listing approval on an experiment run
    key = IP._ensure_run(db, cir.slug, cir.version, reg["release"])
    IP._update(db, key, stage="owner_card", status="ready_for_owner_review",
               card={"experiment": True, "label": XP.LABEL})
    got = raises(lambda: IP.approve(db, key, decided_by="owner"))
    check("refused:image_production.approve", got is not None and XP.LABEL in got, got)
    check("run_not_approved", IP.get_run(db, key)["state"] != "approved_for_publication")
    # A non-experiment product is untouched by the guard.
    check("guard_is_silent_for_other_products",
          raises(lambda: XP.refuse_if_experiment(db, "cloudline-baby-blanket", "1.2.0",
                                                 action="t")) is None)


# ---- budget, attempts, outfit -------------------------------------------------------------

def test_budget_reserves_before_every_call_and_caps_attempts():
    b = XP.ExperimentBudget(cap_cad=0.30)
    r = b.reserve(0.14, what="a")
    check("reserved_counts_against_headroom", abs(b.headroom() - 0.16) < 1e-9)
    check("over_cap_refused", raises(lambda: b.reserve(0.17, what="b"),
                                     XP.ExperimentBudgetStop) is not None)
    check("zero_price_refused", raises(lambda: b.reserve(0.0, what="c"),
                                       XP.ExperimentBudgetStop) is not None)
    b.settle(r, None)
    check("unknown_actual_billed_at_reservation", abs(b.spent_cad - 0.14) < 1e-9)

    log = []
    calls = []

    def inner(prompt, *, reference_urls, size, work_dir, purpose, agent, db=None, job_id=None):
        calls.append(purpose)
        p = Path(work_dir) / f"o{len(calls)}.png"
        p.parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGB", (1824, 2280)).save(p, format="PNG")
        return {"path": str(p), "sha256": "x", "cad": 0.1399}

    rend = H.BudgetedRenderer(inner, XP.ExperimentBudget(cap_cad=5.0), live=True, per_role=2,
                              log=log)
    rend.current_role = "product_anchor"
    w = tempfile.mkdtemp()
    rend("p", reference_urls=[], size="2048x2048", work_dir=w, purpose="x", agent="a")
    check("under_2000px_recorded_never_upscaled", log[0]["meets_2000px"] is False
          and log[0]["upscaled"] is False and log[0]["output_px"] == [1824, 2280], log[0])
    check("floor_failure_stops_further_calls",
          raises(lambda: rend("p", reference_urls=[], size="2048x2048", work_dir=w,
                              purpose="x", agent="a"), XP.ExperimentBudgetStop) is not None
          and len(calls) == 1)
    rend2 = H.BudgetedRenderer(lambda *a, **k: (_ for _ in ()).throw(RuntimeError("down")),
                               XP.ExperimentBudget(cap_cad=5.0), live=True, per_role=2,
                               log=[])
    rend2.current_role = "lifestyle"
    for _ in range(2):
        raises(lambda: rend2("p", reference_urls=[], size="2048x2048", work_dir=w,
                             purpose="x", agent="a"), RuntimeError)
    check("third_attempt_per_role_refused",
          raises(lambda: rend2("p", reference_urls=[], size="2048x2048", work_dir=w,
                               purpose="x", agent="a"), XP.ExperimentBudgetStop) is not None)
    # Each failed call is billed at its reservation: the 2k tier price at the repo FX rate
    # (core.fx; INTEG3 moved it to the Bank of Canada 2026-10-16 rate), never at zero.
    from brambleloop.gateway import images as _gi
    per_call = round(_gi.BFL3_TIER_USD[_gi.bfl3_tier("2048x2048")] * _gi.USD_TO_CAD, 6)
    check("failed_calls_billed_conservatively", per_call > 0.0 and
          abs(rend2.budget.spent_cad - 2 * per_call) < 1e-6,
          rend2.budget.to_dict())


def test_outfit_is_automatic_and_distinct():
    db, _ = scratch("outfit")
    st = H.select_outfit(db, "reading-nook-cable-wrap")
    o = st.get("outfit") or {}
    check("outfit_selected", bool(o.get("garments")), st)
    check("outfit_distinct", H.outfit_problems(o.get("garments") or {}) == [], o)
    check("no_outerwear_over_the_wrap", (o.get("garments") or {}).get("outerwear") == "none")
    check("canonical_clothing_rejected", H.outfit_problems(
        {"top_or_dress": "ivory tank", "lower": "beige trousers", "shoes": "flats"}) != [])
    check("owner_prior_wrap_outfit_rejected", len(H.outfit_problems(
        {"top_or_dress": "brown fitted long-sleeve top", "lower": "cream tailored trousers",
         "shoes": "tan leather ankle boots", "accessories": "gold pendant necklace"})) >= 4)
    check("deterministic", H.select_outfit(db, "reading-nook-cable-wrap")["outfit"] == o)


# ---- the whole run ------------------------------------------------------------------------

def test_dry_run_reaches_the_approval_card_unattended():
    out = Path(tempfile.mkdtemp(prefix="wraptest-dry-")) / "run"
    s = H.run(live=False, out=out)
    check("dry_no_orchestrator_errors", s["orchestrator_errors"] == [], s["orchestrator_errors"])
    check("dry_outfit_distinct_from_canonical_and_owner_wrap_outfit",
          s["outfit"] and not any(w in s["outfit"] for w in (
              "brown fitted", "brown top", "beige", "ivory", "cream", "tan leather",
              "gold pendant", "gold chain")), s["outfit"])
    # Main 6712715069 (b): since V1 (fbddf746) a lifestyle or angle frame is generated only
    # from a W-FIDELITY-verified product-only anchor (`candidate_gates._anchor_of`). The dry
    # run's anchor is a stub placeholder its stub judges call PASS without measuring it, so
    # there is no verified anchor and the next roles are refused BY NAME. That block is
    # correct: forging a fidelity record in the harness would be fabricated evidence.
    check("dry_blocks_on_the_unverified_stub_anchor", s["run_state"] == "blocked" and all(
        r in (s["run_status"] or "") for r in ("lifestyle", "angle")), s)
    check("dry_card_through_command_center", XP.LABEL in (s.get("card_title") or ""), s)
    check("dry_no_spend", s["spent_cad"] == 0.0 and s["vision_calls"] == 0)
    check("dry_one_flux_call_the_anchor", s["flux_calls"] == 1, s["flux_calls"])
    by_name = {g["name"]: g for g in s["gallery"]}
    check("dry_gallery_seven_in_order", [g["position"] for g in s["gallery"]] ==
          [1, 2, 3, 4, 5, 6, 7] and by_name["product_flat_lay"]["sha256"]
          and not by_name["hero"]["sha256"] and not by_name["laura_back_drape"]["sha256"]
          and all(g["sha256"] for g in s["gallery"] if g["source"] != "flux"), s["gallery"])
    check("dry_every_publication_path_refused",
          all(v.startswith("refused:") for v in s["refusals"].values()), s["refusals"])
    check("dry_owner_does_nothing", s["owner_actions_between_start_and_card"] == 0)
    ev = json.loads((Path(s["package"]).parent / "evidence.json").read_text())
    cands = ev["candidates"]
    made = [c for c in cands if c.get("sha256")]
    refused = [c for c in cands if not c.get("sha256")]
    check("dry_refused_roles_name_the_missing_verified_anchor", sorted(
        c["role"] for c in refused) == ["angle", "lifestyle"] and all(
        "no product-only flat lay for this release" in str(
            (c["checks"].get("provider") or {}).get("why", "")) for c in refused), refused)
    check("dry_stub_anchor_is_not_a_fidelity_anchor", made and all(
        not ((c["checks"].get("product_truth") or {}).get("fidelity") or {}).get("checker")
        for c in made), made)
    check("dry_stub_images_are_labelled", made and all(c["provider"] == "stub" for c in made)
          and all(f.endswith("_STUB.png") for f in os.listdir(Path(s["package"]).parent /
                                                               "images") if "0" in f and (
              "hero" in f or "flat_lay" in f or "back_drape" in f)), cands)
    check("dry_stub_judges_say_so", made and all(
        "STUB" in (c["checks"].get("product_truth") or {}).get("why", "") for c in made))
    html = Path(s["package"]).read_text()
    check("dry_package_stamped_and_separated", XP.LABEL in html and "STUB" in html and
          "Visual approval" in html and "Technical certification" in html and
          "Publication authorization" in html)
    check("dry_listing_is_a_digital_pattern",
          ev["listing"]["is_digital_pattern"] and ev["listing"]["claims_check"]["ok"]
          and any("DIGITAL PATTERN" in d for d in ev["listing"]["disclosures"])
          and any("AI-generated" in d for d in ev["listing"]["disclosures"]))
    check("dry_taxonomy_blocked_not_guessed",
          ev["listing"]["category"]["taxonomy"]["status"] == "BLOCKED")
    tl = ev["timeline"]
    check("dry_timeline_has_job_ids_and_keys",
          sum(1 for e in tl if e.get("job_id") and e.get("idempotency_key")) >= 12, len(tl))
    check("dry_timeline_in_time_order", [e["at"] for e in tl] == sorted(e["at"] for e in tl))
    check("dry_pdf_hashes_bound", ev["listing"]["pdfs"]["US"]["sha256"] ==
          ev["experiment"]["pdf_sha256_by_terminology"]["US"])


def test_live_refuses_without_keys():
    out = Path(tempfile.mkdtemp(prefix="wraptest-nokey-")) / "run"
    saved = {k: os.environ.pop(k, None) for k in H.KEY_VARS}
    try:
        got = raises(lambda: H.run(live=True, out=out), H.Refused)
    finally:
        for k, v in saved.items():
            if v is not None:
                os.environ[k] = v
    check("live_without_keys_refused", got is not None and "no spend" in got, got)
    check("live_without_keys_opened_nothing", not out.exists())
    code = H.main(["--live", "--out", str(out)]) if not any(os.environ.get(k) for k in
                                                             H.KEY_VARS) else 2
    check("cli_exit_code_2", code == 2)


def _wrap_cir():
    from brambleloop.products import moment_candidates as mc

    return mc.reading_nook_cable_wrap()


class FakeNetwork:
    """BFL and Anthropic, locally. Every FLUX call returns `image`; vision answers by prompt."""

    def __init__(self, image: bytes, *, craft: dict | None = None, same: bool = True):
        import numpy as np

        self.posts, self.vision = [], []
        self.png = image
        # The rehearsal serves test_w4_fidelity's synthetic flat lay of the wrap, which shows
        # its declared plain end bands and every edge unobscured. V1 asks the judge where any
        # visible edge treatment sits (`edge_placement`, `all_edges_visible`); this is the
        # answer that image gives, as V1's own PASSING_BANDS_JUDGE fixture records it.
        self.craft = craft or {"craft": "crochet", "ribbing_visible": "false",
                               "border_or_edging_visible": "true",
                               "edge_placement": "ends_only", "all_edges_visible": "true",
                               "cable_style": "crochet_post_stitch_crossings",
                               "fabric_visible_clearly": "true"}
        self.same = same
        arr = np.asarray(Image.open(io.BytesIO(image)).convert("RGB")).astype(int)
        bg = arr[5, 5]
        ys, xs = np.where(np.abs(arr - bg).sum(axis=2) > 40)
        h, w = arr.shape[:2]
        self.box = [round(xs.min() / w + 0.01, 4), round(ys.min() / h + 0.01, 4),
                    round(xs.max() / w - 0.01, 4), round(ys.max() / h - 0.01, 4)]

    def delivery(self) -> bytes:
        """Each FLUX delivery is its own file: the same pixels, a distinct PNG text chunk.

        A real provider never returns byte-identical files for different frames, and V1 holds
        any image whose bytes match a rejected record (`_image_has_negative_decision`). Serving
        one file for every call would let a rejected lifestyle frame hold the accepted product
        anchor through that duplicate-bytes rule, which is not what the rehearsal tests."""
        from PIL.PngImagePlugin import PngInfo

        self.downloads = getattr(self, "downloads", 0) + 1
        info = PngInfo()
        info.add_text("rehearsal-delivery", str(self.downloads))
        buf = io.BytesIO()
        Image.open(io.BytesIO(self.png)).save(buf, format="PNG", pnginfo=info)
        return buf.getvalue()

    def reading_for(self, text: str) -> dict:
        if "craft: one of" in text:
            return self.craft
        if "Task: item_description" in text:
            # W-VISNEXT: the blind anchor-consistency question describes each image on its
            # own; a recorded answer consistent with `same`.
            item = {"item_visible": "yes", "craft": "crochet",
                    "border_or_edging_visible": "no", "plain_end_bands_visible": "yes",
                    "raised_cables_visible": "yes", "distinct_yarn_colours": 2}
            return {"image_1": item, "image_2": item if self.same else
                    {**item, "border_or_edging_visible": "yes"}}
        if "same_item" in text:
            return {"same_item": "true" if self.same else "false",
                    "differences": [] if self.same else ["a ribbed border along the edges"]}
        return {"same_person_as_reference": "yes", "anatomy_ok": True, "hands_ok": True,
                "photorealistic": True, "body_proportions_consistent": "yes",
                "wrap_visible": True, "wrap_box": self.box,
                "outfit_matches_description": "yes", "clothing_copied_from_reference": False,
                "notes": "fake"}

    def __enter__(self):
        import urllib.request

        from brambleloop.gateway import anthropic as A
        from brambleloop.gateway import images as I
        from brambleloop.gateway.model_gateway import ModelResponse

        net = self

        def post(url, headers, payload, *, label, timeout):
            net.posts.append(json.loads(payload))
            n = len(net.posts)
            return {"id": f"task-{n}", "polling_url": f"https://api.bfl.ai/v1/get_result?id={n}",
                    "cost": 10.0, "input_mp": 4.0, "output_mp": 4.19}

        def get(url, headers, *, label, timeout):
            return {"id": "t", "status": "Ready", "result": {
                "sample": "https://delivery.eu.bfl.ai/x.png", "prompt": "e", "duration": 1.0}}

        def urlopen(url, timeout=None):
            class _R(io.BytesIO):
                headers = {"content-type": "image/png"}

                def __enter__(self):
                    return self

                def __exit__(self, *a):
                    return False
            return _R(net.delivery())

        def send(self_, payload, key, **_kw):  # CLOSE5: `_send` takes timeout=
            body = json.loads(payload)
            text = body["messages"][0]["content"][-1]["text"]
            net.vision.append(text[:60])
            return ModelResponse(text=json.dumps(net.reading_for(text)), provider="anthropic",
                                 model=self_.model, input_tokens=6000, output_tokens=300,
                                 latency_ms=1.0, stop_reason="end_turn")

        self._saved = (I._post, I._get, urllib.request.urlopen, I.BFL_POLL_SECONDS,
                       A.AnthropicProvider._send)
        I._post, I._get, urllib.request.urlopen, I.BFL_POLL_SECONDS = post, get, urlopen, 0.0
        A.AnthropicProvider._send = send
        # Main 6712715069 item 2 (V0): the live path's first FLUX call needs the owner's
        # activation of flux-3-image for generation. The rehearsal activates it in the
        # harness's own scratch DB the way the owner would (step-up session, finite
        # ceilings), as test_w3_k12_model_photography does; the transports stay fakes.
        self._scratch = H.scratch_db

        def scratch_db(out_):
            db_ = self._scratch(out_)
            from brambleloop.gateway import paid_provider_gate as G

            _owner_activates_generation(db_, "flux-3-image")
            # ... and the vision judge the live path reads with (anthropic-vision), likewise.
            _owner_activates_generation(db_, G.ANTHROPIC_VISION, G.VISION)
            return db_
        H.scratch_db = scratch_db
        self._env = {k: os.environ.get(k) for k in H.KEY_VARS}
        for k in H.KEY_VARS:
            os.environ[k] = "stand-in-not-a-key"
        return self

    def __exit__(self, *exc):
        import urllib.request

        from brambleloop.gateway import anthropic as A
        from brambleloop.gateway import images as I

        (I._post, I._get, urllib.request.urlopen, I.BFL_POLL_SECONDS,
         A.AnthropicProvider._send) = self._saved
        H.scratch_db = self._scratch
        for k, v in self._env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        return False


def _owner_activates_generation(db, provider: str, scope: str | None = None) -> None:
    """V0: a paid provider runs only after the owner activates it (step-up, ceilings)."""
    import secrets
    from datetime import datetime, timedelta, timezone

    from brambleloop.app.command_center.models import OwnerSession
    from brambleloop.gateway import paid_provider_gate as G

    now = datetime.now(timezone.utc)
    pid = "s_" + secrets.token_hex(8)
    with db.session() as s:
        s.add(OwnerSession(public_id=pid, token_hash=secrets.token_hex(32), created_at=now,
                           last_seen_at=now, expires_at=now + timedelta(days=1),
                           stepup_until=now + timedelta(minutes=5)))
    G.activate(db, provider=provider, scope=scope or G.GENERATION, by="owner:test",
               session_public_id=pid, daily_ceiling_cad=5.0, monthly_ceiling_cad=20.0,
               per_gallery_cad=5.0)


def _flat(cir) -> bytes:
    import test_w4_fidelity as TF

    return TF.flat_lay(cir)


def _per_role(ev) -> dict:
    out = {}
    for f in ev["flux_calls"]:
        out[f["role"]] = out.get(f["role"], 0) + 1
    return out


def test_live_path_rehearsed_offline():
    out = Path(tempfile.mkdtemp(prefix="wraptest-live-")) / "run"
    with FakeNetwork(_flat(_wrap_cir())) as net:
        s = H.run(live=True, out=out)
    ev = json.loads((Path(s["package"]).parent / "evidence.json").read_text())
    anchor = [c for c in ev["candidates"] if c["role"] == "product_anchor"]
    check("live_anchor_verified_by_w_fidelity_pass", anchor and anchor[0][
        "technical_status"] == "PASS" and anchor[0]["checks"]["product_truth"]["fidelity"][
        "checker"], [(c["role"], c["technical_status"],
                      (c["checks"].get("product_truth") or c["checks"].get("provider")
                       or {}).get("why")) for c in ev["candidates"]])
    check("live_card_through_command_center", XP.LABEL in (s["card_title"] or ""), s)
    check("live_flux_posts_at_2k", net.posts and all(
        p.get("resolution") == "2k" for p in net.posts), [p.get("resolution")
                                                          for p in net.posts])
    check("live_no_reroll_of_an_unroutable_failure", len(net.posts) == 3, _per_role(ev))
    check("live_at_most_two_per_role", all(n <= 2 for n in _per_role(ev).values())
          and len(net.posts) <= 6, _per_role(ev))
    check("live_every_flux_call_reserved_first", all(
        f["reserved_cad"] > 0 for f in ev["flux_calls"]) and len(ev["flux_calls"]) ==
        len(net.posts))
    check("live_lifestyle_sent_laura_and_product_refs", all(
        len(p.get("images") or []) == 8 for p in net.posts[1:]), [len(p.get("images") or [])
                                                                   for p in net.posts])
    # W-VISNEXT: the generator can now carry an outfit's approved reference image, but the
    # experiment's freshly chosen outfit has none (an approved reference needs a stored image
    # the vision judge read as that outfit, set explicitly), so no 9th image is sent and the
    # experiment never feeds its own unverified hero back in as a clothing reference.
    from brambleloop.creative.flux3_generator import Flux3Generator as _F3

    check("live_no_outfit_reference_without_an_approved_one",
          _F3.accepts_outfit_reference is True and all(
              len(p.get("images") or []) <= 8 for p in net.posts),
          [len(p.get("images") or []) for p in net.posts])
    check("live_vision_reserved_and_counted", s["vision_calls"] == len(net.vision) >= 2
          and all(v.get("cost_cad") for v in ev["vision_calls"]), ev["vision_calls"][:2])
    check("live_inside_budget", 0 < s["spent_cad"] <= 5.0, s["spent_cad"])
    check("live_still_never_publishable", all(not c["publishable"] for c in ev["candidates"]))
    check("live_basis_labelled", all("EXPERIMENT ONLY" in (c["checks"]["product_truth"].get(
        "basis") or "") for c in ev["candidates"] if c["sha256"]))
    check("live_refusals", all(v.startswith("refused:") for v in s["refusals"].values()),
          s["refusals"])
    print("   live rehearsal:", s["run_status"][:300], _per_role(ev), s["spent_cad"])


def _small(png: bytes, px: int = 1800) -> bytes:
    im = Image.open(io.BytesIO(png)).convert("RGB").resize((px, px))
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def test_live_stops_early_on_a_hard_flat_lay_failure():
    import test_w4_fidelity as TF

    # An unroutable hard FAIL: the 2k tier delivers under 2000 px (quality), nothing to correct.
    out = Path(tempfile.mkdtemp(prefix="wraptest-stop-")) / "run"
    with FakeNetwork(_small(_flat(_wrap_cir()))) as net:
        s = H.run(live=True, out=out)
    check("stop_blocked_after_one_flat_lay", s["run_state"] == "blocked"
          and len(net.posts) == 1, (s["run_status"], len(net.posts)))
    check("stop_says_why", "no bounded correction" in s["run_status"], s["run_status"])
    check("stop_card_still_reaches_command_center", XP.LABEL in (s["card_title"] or ""), s)
    ev = json.loads((Path(s["package"]).parent / "evidence.json").read_text())
    check("stop_records_px_never_upscaled", ev["flux_calls"][0]["output_px"] == [1800, 1800]
          and ev["flux_calls"][0]["upscaled"] is False)
    # The wrong product (another CIR's flat lay): W-FIDELITY's measured codes are now routed,
    # so it gets exactly one bounded correction carrying their negatives, then stops.
    out1 = Path(tempfile.mkdtemp(prefix="wraptest-wrong-")) / "run"
    with FakeNetwork(_flat(TF._cir("cloudline-baby-blanket"))) as net1:
        s1 = H.run(live=True, out=out1)
    check("wrong_product_corrected_once_then_stopped",
          len(net1.posts) == 2 and s1["run_state"] == "blocked", (len(net1.posts),
                                                                    s1["run_status"]))
    # TOPVIEW-FIX (manual_method/2): a release without certified PDF pages keeps the manual
    # method, so the retry is its targeted correction naming the measured defect
    # (`manual_method.defects_for`); before it, the diagram-led route's prompt negatives.
    retry1 = json.dumps(net1.posts[1])
    check("wrong_product_retry_carries_measured_code_negatives",
          "no colour that is not in the certified palette" in retry1
          or ("Edit image 1 only, to fix:" in retry1
              and any(d in retry1 for d in ("a yarn colour outside the palette",
                                            "the colour layout; it must read exactly",
                                            "the number of pieces; there are exactly",
                                            "the proportions; the item is"))), retry1[:600])
    # A routable failure (knitted texture) gets exactly one bounded correction, then stops.
    out2 = Path(tempfile.mkdtemp(prefix="wraptest-fix-")) / "run"
    knit = {"craft": "knitting", "ribbing_visible": "false",
            "border_or_edging_visible": "false", "cable_style": "knitted_rope",
            "fabric_visible_clearly": "true"}
    with FakeNetwork(_flat(_wrap_cir()), craft=knit) as net2:
        s2 = H.run(live=True, out=out2)
    check("routable_failure_retried_once_then_stopped",
          len(net2.posts) == 2 and s2["run_state"] == "blocked", (len(net2.posts), s2[
              "run_status"]))
    retry2 = json.dumps(net2.posts[1])
    check("retry_carries_the_repair_negatives", "not knitting" in retry2
          or ("Edit image 1 only, to fix:" in retry2 and "never knitting" in retry2),
          retry2[:600])


# ---- FIDELITY follow-ups -----------------------------------------------------------------

MEASURED = ("WRONG_ASPECT_RATIO", "OFF_PALETTE_COLOUR", "WRONG_COLOUR_LAYOUT",
            "WRONG_REPEAT_COUNT", "WRONG_PIECE_COUNT",
            # ENG-COASTER-SIDES (19i35): visual.piece_sides
            "WRONG_SIDE_COUNT",
            # TOPVIEW-FIX (19i37): a vessel top view's camera
            "WRONG_CAMERA_VIEW")


def test_measured_fidelity_codes_are_shared_routed_and_accepted():
    from brambleloop.creative import failure_codes as FC
    from brambleloop.creative import image_stages as S
    from brambleloop.visual import fidelity as F
    from brambleloop.visual import repair_routes as RR

    check("measured_codes_in_the_one_constant",
          set(MEASURED) <= set(FC.PRODUCT_TRUTH_CODES) and set(MEASURED) <= FC.ALL_CODES)
    check("fidelity_local_codes_are_views", set(F.LOCAL_CODES) == set(MEASURED)
          and F.ALL_CODES == FC.ALL_CODES and F.WRONG_PIECE_COUNT is FC.WRONG_PIECE_COUNT)
    got = RR.route(list(MEASURED))
    check("measured_codes_routed_as_prompt_negatives", got["repairable"] and all(
        d["kind"] == RR.PROMPT_NEGATIVE and d["negatives"] for d in got["directives"])
          and len(got["directives"]) == len(MEASURED), got)
    cand = S.Candidate(stage="product_only", role="product_flat_lay", path="x", sha256="a" * 64,
                       release_hash="b" * 64, receipt={})
    for code in MEASURED:
        v = S.fidelity_verdict(cand, status="FAIL", checker="t", failures=[code])
        check(f"fidelity_verdict_accepts:{code}", v["failures"] == [code])
    check("unknown_code_still_refused",
          raises(lambda: S.fidelity_verdict(cand, status="FAIL", checker="t",
                                            failures=["LOOKS_OFF"]), S.StageRefused)
          is not None)


def _band_fraction(png: bytes, cir) -> tuple[float, float]:
    """(measured, compiled) share of the piece's height taken by the first colour band."""
    import numpy as np

    from brambleloop.cir.compiler import compile_cir
    from brambleloop.cir.twin import build_twin
    from brambleloop.publish import charts
    from brambleloop.visual.render_verification import expected_model

    comp = cir.components[0]
    twin = build_twin(cir, compile_cir(cir), component=comp.name)
    colours = twin.color_grid()
    n = 0
    for row in colours:
        if len(set(row)) == 1 and row[0] == colours[0][0]:
            n += 1
        else:
            break
    heights = [r["height_cm"] for r in expected_model(cir, comp.name, shape=False)["rows"]]
    a = np.asarray(Image.open(io.BytesIO(png)).convert("RGB")).astype(int)
    bg = a[2, 2]
    ys, xs = np.where(np.abs(a - bg).sum(axis=2) > 30)
    keys = list(cir.colors)
    pal = np.stack([np.array(charts._hex_to_rgb(cir.colors[k])) for k in keys])
    band = 0
    for y in range(ys.max(), ys.min() - 1, -1):
        row = a[y, xs.min():xs.max() + 1]
        lab = np.array(keys)[np.abs(row[:, None, :] - pal[None]).sum(axis=2).argmin(axis=1)]
        if (lab == colours[0][0]).mean() > 0.5:
            band += 1
        else:
            break
    return band / (ys.max() - ys.min() + 1), sum(heights[:n]) / sum(heights)


def test_layout_reference_draws_rows_at_compiled_heights():
    import test_w4_fidelity as TF

    from brambleloop.creative import pattern_refs as P

    check("pattern_refs_version_bumped", P.VERSION.startswith("pattern-refs/3.1"), P.VERSION)
    for slug in ("cloudline-baby-blanket", "reading-nook-cable-wrap"):
        cir = TF._cir(slug) if slug != "reading-nook-cable-wrap" else _wrap_cir()
        img, _ = P._render_layout(cir, P._components(cir))
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        got, want = _band_fraction(buf.getvalue(), cir)
        ref, _ = _band_fraction(TF.flat_lay(cir, texture=False, shadow=False), cir)
        check(f"layout_band_matches_fidelity_model:{slug}", abs(got - ref) <= 0.25 * ref,
              (got, ref, want))
        check(f"layout_band_not_too_tall:{slug}", got <= 1.15 * want, (got, want))
        if slug == "cloudline-baby-blanket":
            check("cloudline_band_within_15pct_of_compiled", 0.85 * want <= got <= 1.15 * want,
                  (got, want))


def test_flat_lay_surface_is_mid_tone_and_separable():
    from brambleloop.creative import image_stages as S

    wrap = S.flat_lay_surface(["#FAF6EB", "#22473A"])
    check("wrap_surface_is_taupe", wrap["hex"] == "#7A746C" and wrap["min_delta_e"] >= 25, wrap)
    other = S.flat_lay_surface(["#7A746C", "#FAF6EB"])
    check("taupe_product_gets_another_surface", other["hex"] != "#7A746C"
          and other["min_delta_e"] >= 25, other)
    check("no_separable_surface_refused", raises(lambda: S.flat_lay_surface(
        [h for _, h in S.FLAT_LAY_SURFACES]), S.StageRefused) is not None)
    cir = _wrap_cir()
    from brambleloop.creative.pattern_refs import release_hash_of

    rel = S.release_from_cir(cir, release_hash=release_hash_of(cir),
                             out_dir=tempfile.mkdtemp(prefix="wraptest-surf-"))
    stub = S.StubRenderer()
    S.product_only(rel, renderer=stub, work_dir=tempfile.mkdtemp(prefix="wraptest-surfw-"))
    prompt = stub.calls[-1]["prompt"]
    check("flat_lay_prompt_names_the_surface", "#7A746C" in prompt and "colour-distance" in
          prompt and "neutral surface" not in prompt, prompt[:400])


if __name__ == "__main__":
    test_certification_refuses_the_wrap_through_the_real_chain()
    test_experiment_is_scratch_only_and_content_bound()
    test_orchestrator_refuses_the_uncertified_release_without_experiment_mode()
    test_experiment_candidates_are_never_publishable()
    test_publication_paths_refuse_an_experiment()
    test_budget_reserves_before_every_call_and_caps_attempts()
    test_outfit_is_automatic_and_distinct()
    test_live_refuses_without_keys()
    test_dry_run_reaches_the_approval_card_unattended()
    test_live_path_rehearsed_offline()
    test_live_stops_early_on_a_hard_flat_lay_failure()
    test_measured_fidelity_codes_are_shared_routed_and_accepted()
    test_layout_reference_draws_rows_at_compiled_heights()
    test_flat_lay_surface_is_mid_tone_and_separable()
    print(f"{'FAIL' if FAILED else 'OK'} test_w4_wraptest ({len(FAILED)} failed)")
    sys.exit(1 if FAILED else 0)
