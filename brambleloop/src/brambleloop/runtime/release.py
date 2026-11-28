"""The second half of the release chain: assets, pricing, listing, launch, support.

`pipeline.py` carries a concept as far as a Quality Release Certificate. This carries the
certified pattern the rest of the way to something that could actually be sold: the PDF and
charts a customer downloads, a price that survives Etsy's fees, a listing whose every claim
is checkable, a launch plan anchored on the buying window, and a support surface that can
answer from the released version without being able to change it.

The ordering is not cosmetic. Assets are rendered from the certified CIR, the listing's
claims are taken from the rendered assets, and the policy check runs on what was actually
written. Nothing downstream is allowed to assert something nothing upstream computed.
"""
from __future__ import annotations

import hashlib
import json
from datetime import date

from ..cir.compiler import compile_cir
from ..cir.model import CIR
from ..cir.twin import build_twin
from ..cir.writer import collapses_rows
from ..quality.physical import calibration_from_db
from ..commerce import launch as launch_mod
from ..commerce import pricing as pricing_mod
from ..commerce import pricing_intel as pricing_mod_intel
from ..commerce import search as search_mod
from ..commerce import seo as seo_mod
from ..commerce import thumbnail as thumb_mod
from ..core.artifacts import ArtifactStore
from ..core.models import PatternVersion, Product
from ..gates.policy import ListingDraft, check_listing
from ..core.models import ListingAsset
from ..gates.asset_truth import check_assets
from ..publish.charts import render_legend
from ..publish.listing_assets import build_frames, check_frame_plan
from ..products import launch0 as products_launch0
from ..publish.pdf import (
    TERMINOLOGIES, build_pattern_pdf, chart_image, childrens_statements, pattern_filename,
)
from ..radar.market import shopping_window
from ..radar.opportunity import POOL, _event
from .worker import JobContext, handlers

# ==== PDF LAYOUT SWITCH (ENG-PDF-TEMPLATE, D-OWNER-PDF-TEMPLATE) ==============================
# Which renderer builds the customer pattern PDFs: "engine" (publish.pdf.build_pattern_pdf) or
# "template" (publish.pdf_template.build_template_pdf, the owner's master layout). Read by
# `publish.pdf_template.build_customer_pdf`, which every build/re-render site calls, so the
# certified file and every re-render come from the same layout.
#
# IMAGE-AD: the template is the production layout. A release whose gallery is certified gets
# the template document (the certified gallery and the canonical logo embedded), accepted
# only when it is customer-ready and passes PremiumStandard and the sale checker
# (`pdf_template.audit`); `assets.illustrate` rebuilds and re-certifies both editions as
# soon as the gallery is certified. Until then the engine PDF is the INTERIM deliverable
# (`pdf_template.INTERIM`), and it never makes a listing package READY
# (D-OWNER-PDF-STANDARD: "The PDFs have images").
PDF_LAYOUT = "template"
# ==============================================================================================

# The release chain's own version, stamped into every downstream idempotency key.
#
# Without it a pipeline upgrade cannot reach products that already shipped. Production proved
# this: fifteen products were certified before listing imagery, search coverage and the
# content ecosystem existed, and the next cycle silently collapsed every downstream job
# against keys like "assets:slug:1.0.0" that were already taken. The cycle reported success
# and produced nothing.
#
# "Build assets for slug@1.0.0 with chain v2" is genuinely different work from doing it with
# v1, so it gets a different key. Bump this whenever a stage after certification changes what
# it produces.
CHAIN_VERSION = "10"  # 10: D-GENERATED-IMAGERY-TRUE generated_imagery disclosure wording in listing copy (B-053); 9: D-OWNER-ESTIMATE-CLAIMS estimate wording in PDF and listing copy; 8: hero kept out of the title-safe band (C-58), size-card labels (#60)

# How much of an owner action's opening clause identifies it, for adopting rows queued
# before `OwnerAction.requirement_key` existed. Long enough to be unambiguous, short enough
# that no action's derived figure reaches it. A test asserts the prefixes are distinct.
ADOPT_PREFIX = 40


def chain_key(stage: str, slug: str, version: str, release: str = "",
              token: str = "") -> str:
    """The idempotency key for one post-certification stage.

    Three things identify the work, and leaving any of them out has cost a delivery:

    - `slug` and `version` say which product. Alone they meant a code change could never
      reach a product that had already shipped, which is what CHAIN_VERSION fixed.
    - `release` says *what was certified*. Without it a re-engineered design re-certifies
      and then finds every downstream key taken, so production issued new certificates and
      kept serving the old listings.
    - `token` says which rebuild asked. A rebuild exists precisely for the case where the
      work already ran and its result is no longer right, so the trigger has to be part of
      the key or the rebuild cannot re-drive a single stage of the chain. It rides the whole
      chain in the job inputs, so every stage re-runs once for that rebuild and not once per
      cadence.
    """
    parts = [stage, slug, version]
    if release:
        parts.append(release[:12])
    if token:
        # PF-CHAIN-KEY-TOKEN-TRUNCATION: a token longer than 12 characters is kept distinct
        # (prefix + hash) instead of cut. Cut, `deadend:<commit>` kept only 4 hex of the
        # commit and `parity-escalation:<state>` became the constant "parity-escal", so two
        # different triggers for one release shared every downstream key. Tokens of 12 or
        # fewer characters (the 12-hex hashes the chain mints) keep their key.
        parts.append(token if len(token) <= 12 else
                     token[:4] + hashlib.sha256(token.encode()).hexdigest()[:8])
    parts.append(f"c{CHAIN_VERSION}")
    return ":".join(parts)


CATEGORY_BANDS_CAD: dict[str, tuple[float, float]] = {
    "mosaic_blanket": (8.50, 14.00),
    "blanket": (8.50, 14.00),
    "graphghan": (7.50, 12.00),
    "baby": (6.00, 10.00),
    "seasonal_decor": (4.00, 9.00),
    "ornament": (4.00, 7.50),
    "basket": (4.50, 8.00),
    "runner": (5.00, 9.00),
    "flower": (4.00, 8.00),
    "pet": (4.00, 7.50),
}
DEFAULT_BAND = (4.50, 9.50)


def _load_cir(ctx: JobContext, slug: str, version: str) -> CIR:
    from sqlalchemy import select

    with ctx.db.session() as s:
        product = s.scalar(select(Product).where(Product.slug == slug))
        if product is None:
            raise ValueError(f"no product {slug!r}: assets cannot precede certification")
        pv = s.scalar(select(PatternVersion).where(
            PatternVersion.product_id == product.id, PatternVersion.version == version))
        if pv is None or not pv.certified:
            raise ValueError(
                f"{slug}@{version} has no certified release; refusing to render customer "
                f"assets for a pattern that did not pass the gates")
        return CIR.from_dict(pv.cir_json)


def _content_hash_of(cir: CIR) -> str:
    """The content hash `gates.certificate.certify` names for this CIR (US text, F-078)."""
    from ..cir.writer import write_pattern
    from ..gates.certificate import _release_hash

    return _release_hash(cir, write_pattern(cir, compile_cir(cir), "US"))


def _load_examined_cir(ctx: JobContext, slug: str, version: str, *,
                       content_hash: str | None = None) -> tuple[CIR, str, bool]:
    """The CIR the chain examined for slug@version, certified or not, and its content hash.

    Candidates are the stored release (any certification state) and every CIR `gate.certify`
    was handed for slug@version. The content is the one the caller names (`content_hash`,
    what the tester was handed) or, absent that, the content the chain most recently
    examined for this release -- read from the append-only `gate.certified`/`gate.blocked`
    audit, falling back to the stored release's hash. A slug/version the chain never
    examined, or a named hash none of its content has, is refused: a sample of unknown text
    binds to nothing and is not recorded as if it did.
    """
    from sqlalchemy import desc, select

    from ..core.models import AuditLog, Job
    from .pipeline import CERTIFY_ACTIONS

    candidates: list[CIR] = []
    certified, stored_hash = False, ""
    with ctx.db.session() as s:
        product = s.scalar(select(Product).where(Product.slug == slug))
        pv = (s.scalar(select(PatternVersion).where(PatternVersion.product_id == product.id,
                                                    PatternVersion.version == version))
              if product is not None else None)
        if pv is not None and pv.cir_json:
            candidates.append(CIR.from_dict(pv.cir_json))
            certified, stored_hash = bool(pv.certified), pv.release_hash or ""
        for job in s.scalars(select(Job).where(Job.job_type == "gate.certify")
                             .order_by(desc(Job.id))):
            raw = (job.inputs or {}).get("cir")
            if (isinstance(raw, dict) and raw.get("slug") == slug
                    and raw.get("version") == version):
                try:
                    candidates.append(CIR.from_dict(raw))
                except Exception:  # noqa: BLE001 - an unparseable input is no candidate
                    continue
        examined = None
        if not content_hash:
            for row in s.scalars(select(AuditLog).where(
                    AuditLog.artifact == f"{slug}@{version}",
                    AuditLog.action.in_(CERTIFY_ACTIONS)).order_by(desc(AuditLog.id))):
                examined = (row.detail or {}).get("content_hash")
                if examined:
                    break
    if not candidates:
        raise ValueError(f"no release {slug}@{version} has been examined by the chain; a "
                         f"sample cannot be recorded against a pattern that does not exist")
    target = content_hash or examined or stored_hash
    if not target:
        raise ValueError(f"{slug}@{version} has no examined content hash; which text the "
                         f"tester worked is unknown, so the sample is not recorded")
    seen: set[str] = set()
    for cir in candidates:
        key = json.dumps(cir.to_dict(), sort_keys=True, default=str)
        if key in seen:      # the same CIR handed to gate.certify again hashes the same
            continue
        seen.add(key)
        h = _content_hash_of(cir)
        if h == target:
            return cir, h, certified and h == stored_hash
    raise ValueError(f"{slug}@{version}: content {target[:12]} is not content the chain "
                     f"examined for this release; the sample is refused rather than bound "
                     f"to a text nobody can produce")


def _released_on(ctx: JobContext, slug: str, version: str):
    """The date this release was created, so the PDF does not read the wall clock.

    `build_pattern_pdf` prints a release date, and left to itself it prints `date.today()`.
    That makes the rendered bytes a function of when somebody happened to render them -- and
    artifact bytes are not durable, so a purchased file is re-rendered on demand and the
    store's publish handler renders it again at upload time. A hash recorded here and a file
    downloaded next month would then differ for no reason connected to the pattern, which is
    exactly the property `assets.build` claims its hash proves.

    The release row already knows when it was made, so the document is pinned to that.
    """
    from sqlalchemy import select

    with ctx.db.session() as s:
        product = s.scalar(select(Product).where(Product.slug == slug))
        pv = s.scalar(select(PatternVersion).where(
            PatternVersion.product_id == product.id,
            PatternVersion.version == version)) if product else None
        created = getattr(pv, "created_at", None)
        return created.date() if created else None


def _seed_for(slug: str, db=None):
    # F5 (review 933bf74): exact match only. The prefix match this replaced gave any slug that
    # merely began with a POOL slug that POOL seed's category, price and season; the one
    # catalogue product that relied on it (nordic-forest-mosaic-throw-baby) resolves through
    # its declared Launch-0 alias below.
    seed = next((s for s in POOL if s.slug == slug), None)
    if seed is None:
        # D-W5-7: a Launch-0 product the radar scored under a retired alias.
        alias = products_launch0.radar_concept_for(slug)
        seed = next((s for s in POOL if s.slug == alias), None) if alias else None
    if seed is None:
        # W5-INTEG1 RC1: F5 named the baby size as the only catalogue product the prefix
        # match served; the flagship's other released sizes (`nordic_forest.build(size)`,
        # pinned in tests/data/release_fingerprints.tsv: nordic-forest-mosaic-throw-throw and
        # -large) relied on it too, and pricing.position refused them as UNKNOWN_PRODUCT.
        # Resolved exactly, by the builder's own declared size slugs -- no prefix inheritance.
        from ..products import nordic_forest

        if slug in {nordic_forest.size_slug(size) for size in nordic_forest.SIZES}:
            seed = next((s for s in POOL if s.slug == nordic_forest.CONCEPT_SLUG), None)
    if seed is None and db is not None:
        # W5-CONCEPT: an approved intake concept (exact slug only; POOL always wins).
        from ..radar import intake

        seed = intake.seed_for(db, slug)
    return seed


UNKNOWN_PRODUCT = "UNKNOWN_PRODUCT"

# Radar categories that name a colourwork technique, and the plain category of the object.
_COLOURWORK_CATEGORIES = {"mosaic_blanket": "blanket", "graphghan": "blanket"}


def _truthful_category(slug: str, category: str) -> str:
    """The seed's category, unless it names colourwork the product's own title no longer
    claims (W4-PIPE): a design renamed to the relief it actually works ("Nordic Forest Fir and
    Star Relief Throw") must not be tagged and filed as a "mosaic blanket" by the concept it
    started from. The title is the CIR's, built now; colourwork_findings still refuse a claim
    the fabric cannot make if one gets through."""
    plain = _COLOURWORK_CATEGORIES.get(category)
    if plain is None:
        return category
    try:
        from .pipeline import _engineered_cir

        cir = _engineered_cir(slug)
    except Exception:  # noqa: BLE001 - no design to read: keep the seed's word
        return category
    title = (getattr(cir, "title", "") or "").lower()
    technique = "mosaic" if category == "mosaic_blanket" else "graphghan"
    return category if (cir is None or technique in title) else plain


# W4-PIPE3: catalogue designs retitled to what they make (W4-PIPE 1.3.0) whose radar seed still
# names what they do not. "pressed-flower-motifs" is twelve heart appliques: its seed category
# "flower" put "flower crochet" / "Pressed Flower" back into the listing, which name truth
# refuses (the heart-row motif depicts no flower). The seed is the concept's history; the
# correction is what the released product is filed and described as.
SEED_CORRECTIONS: dict[str, dict] = {
    "pressed-flower-motifs": {"category": "applique", "not_motifs": ("pressed",)},
}


def _product_record(slug: str, inputs: dict | None = None, db=None) -> dict | None:
    """What this product IS, read from its own record -- never a default (PT-01).

    A Launch-0 product answers from `products.launch0.listing_identity`: its kind, its Etsy
    category intent and its listing vocabulary, keyed exactly on the CIR slug. Anything else
    answers from its radar seed, or from a category the job was explicitly handed. None means
    nobody has said what this product is, and the caller refuses: this used to fall back to
    `mosaic_blanket`, which is how a basket was titled, tagged, priced and filed as a blanket.
    """
    identity = products_launch0.listing_identity(slug)
    if identity is not None:
        cand = products_launch0.candidate_for_cir(slug)
        return {"category": identity.etsy_category, "kind": identity.kind,
                "nouns": list(identity.nouns), "motifs": list(identity.qualifiers),
                "techniques": list(identity.techniques), "season": None,
                "launch0": slug in products_launch0.launch_scope_slugs(),
                "source": f"products.launch0:{cand.slug if cand else slug}"}
    seed = _seed_for(slug, db)      # W5-CONCEPT: an approved intake concept answers too
    if seed is not None:
        category = _truthful_category(seed.slug, seed.category)
        category = SEED_CORRECTIONS.get(slug, {}).get("category", category)
        return {"category": category, "kind": category, "nouns": [],
                "motifs": _motifs_for(slug), "techniques": None, "season": seed.season,
                "launch0": False, "source": seed.origin or f"radar.pool:{seed.slug}"}
    category = (inputs or {}).get("category")
    if category:
        return {"category": str(category), "kind": str(category), "nouns": [],
                "motifs": _motifs_for(slug), "techniques": None, "season": None,
                "launch0": False, "source": "job inputs"}
    return None


ILLUSTRATE_INPUT = "illustrate"     # assets.build input: rebuild the PDFs with this gallery


def illustration_binding(db, slug: str, version: str, pdf_layout: dict,
                         release: str = "") -> dict | None:
    """IMAGE-AD: what an illustrated build is bound to -- the valid listing-set certificate
    record and its frames, in order -- or None when any edition is not the template
    document (the interim engine PDF binds no gallery)."""
    if not pdf_layout or any((v or {}).get("layout") != "template"
                             for v in pdf_layout.values()):
        return None
    from . import etsy_ops

    framed = etsy_ops.certified_frames(db, slug, version, release=release)
    if framed.get("problems") or not framed.get("record_id"):
        return None
    galleries = {t: [g.get("frame_sha256") for g in (v or {}).get("gallery") or []]
                 for t, v in pdf_layout.items()}
    return {"certificate_record": int(framed["record_id"]),
            "frames": [f.get("sha256") for f in framed.get("frames") or []],
            "embedded_frames": galleries,
            "renditions": {t: [g.get("rendition_sha256") for g in (v or {}).get("gallery") or []]
                           for t, v in pdf_layout.items()}}


def _illustrate(ctx: JobContext, slug: str, version: str) -> dict:
    """IMAGE-AD: rebuild both premium PDFs in the template layout with the release's
    certified gallery embedded, and re-certify them (PremiumStandard and the sale checker,
    both run on the built bytes inside `build_customer_pdf_with_layout`).

    Only the two PDFs: the listing frames, the disclosed set and the price chain are not
    touched (a rebuild of those could disturb the certificate the PDFs embed). The new
    `assets.built` row makes these the release's certified files, so `store.publish` and
    `commerce.deliverables` (same switch, same certified gallery) re-render the same bytes.
    A refusal records why and leaves the interim engine PDF in place; the listing package
    stays not READY (`listing_package.pdf_illustration_blockers`)."""
    from ..commerce import deliverables as deliverables_mod
    from ..learn.service import pdf_help_links
    from ..ops import artefacts as provenance
    from ..publish.pdf_template import build_customer_pdf_with_layout
    from . import etsy_ops

    release = ctx.job.inputs.get("release", "")
    record = int(ctx.job.inputs.get(ILLUSTRATE_INPUT) or 0)
    framed = etsy_ops.certified_frames(ctx.db, slug, version, release=release)
    if framed.get("problems") or int(framed.get("record_id") or 0) != record:
        why = ("the gallery certificate this rebuild was asked for is no longer the valid "
               f"one (asked {record}, valid {framed.get('record_id')}): "
               + "; ".join(str(p) for p in framed.get("problems") or [])[:300])
        ctx.audit("assets.illustration_refused", artifact=f"{slug}@{version}",
                  detail={"release": release, "certificate_record": record, "why": why})
        return {"slug": slug, "version": version, "release": release,
                "illustrated": False, "why": why}
    cir = _load_cir(ctx, slug, version)
    result = compile_cir(cir)
    twin = build_twin(cir, result, calibration=calibration_from_db(ctx.db, cir))
    released_on = _released_on(ctx, slug, version)
    lesson_links = pdf_help_links(ctx.db, cir.to_dict())
    built = {t: build_customer_pdf_with_layout(cir, twin=twin, terminology=t,
                                               released_on=released_on,
                                               lesson_links=lesson_links, db=ctx.db)
             for t in TERMINOLOGIES}
    pdf_layout = {t: info for t, (_d, info) in built.items()}
    interim = {t: info.get("why") for t, info in pdf_layout.items()
               if info.get("layout") != "template"}
    if interim:
        ctx.audit("assets.illustration_refused", artifact=f"{slug}@{version}",
                  detail={"release": release, "certificate_record": record,
                          "why": interim})
        return {"slug": slug, "version": version, "release": release,
                "illustrated": False, "why": interim}
    binding = illustration_binding(ctx.db, slug, version, pdf_layout, release=release)
    if binding is None or binding["certificate_record"] != record or any(
            e != binding["frames"] for e in binding["embedded_frames"].values()):
        why = "the embedded frames are not the certified gallery's frames, in order"
        ctx.audit("assets.illustration_refused", artifact=f"{slug}@{version}",
                  detail={"release": release, "certificate_record": record, "why": why,
                          "binding": binding})
        return {"slug": slug, "version": version, "release": release,
                "illustrated": False, "why": why}
    docs = {t: d for t, (d, _i) in built.items()}
    # The gallery's CONTENTS frame is a preview of the certified PDF, and the PDF embeds the
    # gallery. Storing PDFs whose preview is not the certified CONTENTS frame would leave a
    # gallery that no longer exports (`launch_imagery._check_contents`), a publish re-render
    # that falls back to the interim PDF (PDF_HASH_DRIFT) and a listing image that shows a
    # document the buyer does not get. So that is refused here, by name, and the interim PDF
    # stays the certified one until the CONTENTS frame is re-made from the illustrated PDF
    # and the gallery re-certified (open: IMAGE-AD finding G).
    contents_why = _contents_preview_mismatch(slug, framed, docs)
    if contents_why:
        ctx.audit("assets.illustration_refused", artifact=f"{slug}@{version}",
                  detail={"release": release, "certificate_record": record,
                          "why": contents_why, "binding": binding,
                          "built_sha256_by_terminology": {
                              t: hashlib.sha256(d.pdf_bytes).hexdigest()
                              for t, d in sorted(docs.items())}})
        return {"slug": slug, "version": version, "release": release,
                "illustrated": False, "why": contents_why}
    with ctx.db.session() as s:
        design = provenance.design_inputs(s, slug, version)
    lineage = _lineage(ctx)
    certificate_ref = f"certificate:{provenance.release_key(slug, version)}"
    store = ArtifactStore(ctx.job.inputs.get("artifact_dir"))
    pdfs = {t: store.put(f"{slug}/{version}/{pattern_filename(t)}", d.pdf_bytes,
                         "application/pdf", artefact_class="pdf", lineage=lineage,
                         db=ctx.db, keep=deliverables_mod.keep_why(slug, version, f"pdf:{t}"))
            for t, d in docs.items()}
    with ctx.db.session() as s:
        for terminology, stored in sorted(pdfs.items()):
            provenance.record_lineage(
                s, artefact_class="pdf",
                artefact_key=provenance.pdf_key(slug, version, terminology),
                product_slug=slug, inputs=design, chain_version=CHAIN_VERSION,
                lineage=lineage.for_file(stored.sha256).under(certificate_ref).validated(
                    "problems" if docs[terminology].problems else "passed"))
    prior = _prior_built_detail(ctx.db, slug, version)
    doc = docs["US"]
    ctx.audit("assets.built", artifact=f"{slug}@{version}", detail={
        **{k: prior[k] for k in ("chart", "legend") if k in prior},
        "pdf": pdfs["US"].to_dict(),
        "pdfs": {t: stored.to_dict() for t, stored in sorted(pdfs.items())},
        "pdf_sha256_by_terminology": {t: stored.sha256 for t, stored in sorted(pdfs.items())},
        "pages": doc.pages, "size_label": doc.size_label(),
        "storage_durable": pdfs["US"].durable, "release": release,
        "pdf_layout": pdf_layout, "illustrated": binding})
    # the package re-reads the files at once (READY needs the illustrated PDFs)
    ctx.enqueue("listing", "listing.package",
                {"slug": slug, "version": version, "release": release},
                idempotency_key=f"listing.package:illustrated:{slug}:{version}:{release}"
                                f":{record}")
    return {"slug": slug, "version": version, "release": release, "illustrated": True,
            "certificate_record": record, "pages": doc.pages, "size_label": doc.size_label(),
            "finished_size_cm": list(doc.finished_size_cm) if doc.finished_size_cm else None,
            "calibrated": doc.calibrated,
            "illustrated_pdf_sha256_by_terminology": {t: stored.sha256
                                                      for t, stored in sorted(pdfs.items())}}


def _contents_preview_mismatch(slug: str, framed: dict, docs: dict) -> str | None:
    """Why the certified CONTENTS frame is not the preview of these PDFs, or None."""
    from ..visual import contents_frame as CF

    return contents_preview_mismatch(slug, framed, docs[CF.TERMINOLOGY].pdf_bytes,
                                     sorted(docs))


def contents_preview_mismatch(slug: str, framed: dict | None, pdf_bytes: bytes,
                              editions) -> str | None:
    """Why the certified CONTENTS frame is not the preview of `pdf_bytes` (the previewed
    edition), or None. Used by the layout decision itself
    (`pdf_template.build_customer_pdf_with_layout`), so every build and re-render site makes
    the same choice."""
    from ..visual import contents_frame as CF
    from ..visual import launch_imagery

    contents = [f for f in (framed or {}).get("frames") or []
                if f.get("job") == "CONTENTS" or f.get("role") == "whats_included"]
    if not contents:
        return None
    found = launch_imagery._primary_for(slug)
    if found is None:
        return "CONTENTS frame cannot be re-checked: no primary CIR for this listing"
    primary = found[2]
    try:
        fr = CF.render(pdf_bytes, slug=primary.slug,
                       version=primary.version, title=primary.title or primary.slug,
                       editions=list(editions))
    except Exception as exc:  # noqa: BLE001 - an unrenderable preview is a refusal
        return f"CONTENTS preview of the illustrated PDF failed: {type(exc).__name__}"
    if fr.manifest["image_sha256"] != contents[0].get("sha256"):
        return ("CONTENTS_PREVIEW_STALE: the certified gallery's CONTENTS frame "
                f"({str(contents[0].get('sha256'))[:12]}) previews the interim PDF, not the "
                f"illustrated one ({fr.manifest['image_sha256'][:12]}); the CONTENTS frame "
                "must be re-made from the illustrated PDF and the gallery re-certified first")
    return None


def _prior_built_detail(db, slug: str, version: str) -> dict:
    from sqlalchemy import desc, select

    from ..core.models import AuditLog

    with db.session() as s:
        row = s.scalar(select(AuditLog).where(
            AuditLog.action == "assets.built", AuditLog.artifact == f"{slug}@{version}")
            .order_by(desc(AuditLog.id)).limit(1))
        return dict(row.detail or {}) if row is not None else {}


@handlers.register("assets.build")
def handle_assets_build(ctx: JobContext) -> dict:
    """Render the customer PDF and charts from the certified CIR, and record their hashes.

    The hash is the point. A PDF is the only artefact the customer ever sees, so the system
    has to be able to prove that the file it is about to ship is the one that was certified
    and not a re-render that drifted.

    With the `illustrate` input (IMAGE-AD) only the two PDFs are rebuilt, with the release's
    certified gallery embedded (`_illustrate`).
    """
    slug = ctx.job.inputs["slug"]
    version = ctx.job.inputs["version"]
    if ctx.job.inputs.get(ILLUSTRATE_INPUT):
        return _illustrate(ctx, slug, version)
    cir = _load_cir(ctx, slug, version)
    result = compile_cir(cir)
    twin = build_twin(cir, result, calibration=calibration_from_db(ctx.db, cir))

    # Both terminologies, because both are sold.
    #
    # This rendered `pattern-us.pdf` alone while the listing title said "US and UK Terms", the
    # description said "US and UK terminology", the content FAQ said "the UK equivalent for
    # every stitch in the key" and a Pinterest pin said "US and UK terms". One file shipped.
    # That is a live customer-facing falsehood, and the honest end of it is to ship what is
    # claimed rather than to quietly narrow the claim -- a UK maker translating a US pattern
    # in their head is exactly the buyer this catalogue is for.
    #
    # It could only be done once UK localisation was correct, which it now is:
    # `cir.stitches.UK_TERMS` is the single terminology table, `cir.writer` delegates to it,
    # and `build_pattern_pdf` refuses a terminology whose stitches it cannot name truthfully.
    # The refusal is load-bearing here: a gap in the table stops this handler rather than
    # shipping a UK document that instructs the wrong stitch.
    released_on = _released_on(ctx, slug, version)
    from ..learn.service import pdf_help_links
    lesson_links = pdf_help_links(ctx.db, cir.to_dict())
    from ..publish.pdf_template import build_customer_pdf_with_layout
    built_docs = {t: build_customer_pdf_with_layout(
        cir, twin=twin, terminology=t, released_on=released_on, lesson_links=lesson_links,
        db=ctx.db) for t in TERMINOLOGIES}
    docs = {t: d for t, (d, _info) in built_docs.items()}
    # IMAGE-AD: which layout each edition is (template = illustrated, engine_interim = the
    # stand-in until the gallery is certified), bound into the build record below.
    pdf_layout = {t: info for t, (_d, info) in built_docs.items()}
    doc = docs["US"]
    # Every file this handler stores is a derived artefact the provenance sentinel watches,
    # so the store is told which class each one is and refuses the write without lineage
    # (#171). The upstream fingerprints come from the stored release, not the CIR in hand.
    from ..ops import artefacts as provenance

    with ctx.db.session() as s:
        design = provenance.design_inputs(s, slug, version)
    lineage = _lineage(ctx)
    certificate_ref = f"certificate:{provenance.release_key(slug, version)}"
    store = ArtifactStore(ctx.job.inputs.get("artifact_dir"))
    # W4-FIRSTSALE (B5): the customer's documents are kept in Postgres as well as on the
    # ephemeral disk, so a paid download outlives a redeploy (`commerce.deliverables`).
    from ..commerce import deliverables as deliverables_mod

    pdfs = {t: store.put(f"{slug}/{version}/{pattern_filename(t)}", d.pdf_bytes,
                         "application/pdf", artefact_class="pdf", lineage=lineage,
                         db=ctx.db, keep=deliverables_mod.keep_why(slug, version, f"pdf:{t}"))
            for t, d in docs.items()}
    pdf = pdfs["US"]

    # What is wrong with the document the customer receives, measured on the document. These
    # are recorded whether or not they block, because a finding nobody records is a finding
    # nobody acts on -- the same failure as a severity comparison that is always false.
    #
    # Per terminology, because the two documents are not the same document: the UK render had
    # its own defects -- a gauge line still in US terms, a special-stitch method telling a UK
    # maker to finish a post stitch as a double crochet -- and a US-only audit could not have
    # seen either.
    for terminology, rendered in sorted(docs.items()):
        if rendered.problems:
            ctx.audit("assets.deliverable_problems", artifact=f"{slug}@{version}",
                      detail={"terminology": terminology, "problems": rendered.problems})

    import io

    chart_png = io.BytesIO()
    # The chart the customer's document prints, not a second one.
    #
    # This stored `render_any_chart` at the default spec: the whole piece, which for a
    # seventy-round nesting basket is 1.21 mm per ring and 2.1 pt round numbers. So one
    # release produced two charts of the same product -- the legible one inside the PDF and
    # an illegible one with a URL on it. `publish.pdf.chart_image` chooses on the size a ring
    # or cell actually lands at on the page, and it is the one the buyer sees.
    chart_image(cir, twin).save(chart_png, format="PNG")
    chart = store.put(f"{slug}/{version}/chart.png", chart_png.getvalue(), "image/png",
                      artefact_class="chart", lineage=lineage)

    legend_png = io.BytesIO()
    render_legend(cir, twin).save(legend_png, format="PNG")
    legend = store.put(f"{slug}/{version}/legend.png", legend_png.getvalue(), "image/png",
                       artefact_class="chart", lineage=lineage)

    with ctx.db.session() as s:
        for terminology, stored in sorted(pdfs.items()):
            provenance.record_lineage(
                s, artefact_class="pdf",
                artefact_key=provenance.pdf_key(slug, version, terminology),
                product_slug=slug, inputs=design, chain_version=CHAIN_VERSION,
                lineage=lineage.for_file(stored.sha256).under(certificate_ref).validated(
                    "problems" if docs[terminology].problems else "passed"))
        for which, stored in (("chart", chart), ("legend", legend)):
            provenance.record_lineage(
                s, artefact_class="chart",
                artefact_key=provenance.chart_key(slug, version, which),
                product_slug=slug, inputs=design, chain_version=CHAIN_VERSION,
                lineage=lineage.for_file(stored.sha256).under(certificate_ref).validated(
                    "passed"))

    ctx.audit("assets.built", artifact=f"{slug}@{version}", detail={
        "pdf": pdf.to_dict(), "chart": chart.to_dict(), "legend": legend.to_dict(),
        # One hash per file the customer receives. `pdf` above is the US document and is kept
        # under its old key so nothing downstream has to change its mind about what that means;
        # `pdfs` is the complete set, and a reader that finds only one entry in it is looking
        # at a release that shipped one terminology.
        "pdfs": {t: stored.to_dict() for t, stored in sorted(pdfs.items())},
        "pages": doc.pages, "size_label": doc.size_label(),
        "storage_durable": pdf.durable,
        "pdf_layout": pdf_layout,
        "illustrated": illustration_binding(ctx.db, slug, version, pdf_layout),
    })
    # INTEG4: since W4-FIRSTSALE the customer PDFs are kept in Postgres (durable), but the
    # chart and legend files still live only on the ephemeral disk. The announcement names
    # every file of this build that a restart would lose, so a durable PDF never reads as a
    # durable store.
    ephemeral = sorted(name for name, stored in (
        [("chart", chart), ("legend", legend)]
        + [(f"pdf:{t}", stored) for t, stored in sorted(pdfs.items())]) if not stored.durable)
    if ephemeral:
        ctx.audit("assets.storage_not_durable", artifact=f"{slug}@{version}", detail={
            "reason": "no object storage is provisioned; these files do not survive a "
                      "container restart: " + ", ".join(ephemeral) + ". Hashes are durable "
                      "and assets re-render from the certified CIR.",
            "ephemeral": ephemeral, "pdfs_kept_in_postgres": pdf.durable})

    # Listing imagery is part of the release, not an afterthought bolted on before publish.
    # It is rendered from the same twin as the PDF, so no frame can assert something the
    # pattern does not produce, and then checked by Asset Truth like any other asset.
    from ..cir.writer import write_pattern

    siblings = _collection_siblings(slug, ctx.db)
    # #63: the creative brief is derived from the engineering evidence *before* the
    # conversion creative exists, so it constrains the frames rather than captioning them.
    from ..publish import brief as brief_mod

    creative_brief = brief_mod.brief_for_release(
        cir, twin, evidence_ref=f"chart:{chart.sha256}",
        deliverables=tuple(f"pdf:{t}" for t in sorted(pdfs)) + ("chart", "legend"))
    frames = build_frames(cir, twin, pattern_text=write_pattern(cir, result),
                          difficulty=_difficulty(twin, cir), pages=doc.pages,
                          siblings=siblings)
    structural = check_frame_plan(frames)
    # F-028: hero text/collage restraint is lifted only by a remembered, measured listing
    # test (`publish.hero_exception`); every other frame-plan finding still blocks.
    from ..publish import hero_exception as _hero_exc

    restraint = _hero_exc.apply(structural, _hero_exc.measured_exception(ctx.db))
    structural = restraint["blocking"]
    if restraint["excepted"]:
        ctx.audit("assets.hero_restraint_excepted", artifact=f"{slug}@{version}",
                  detail={"excepted": restraint["excepted"],
                          "evidence": restraint["exception"]})
    truth = check_assets([f.to_asset(slug) for f in frames], cir, twin)
    # A hero is judged at the size a shopper actually sees it, not in the editor.
    aspect = ((twin.width_cm / twin.height_cm)
              if twin.width_cm and twin.height_cm else None)
    hero = thumb_mod.evaluate_thumbnail(frames[0].image, text_pt_on_canvas=0.056 * 2000,
                                        canvas_px=2000, subject_aspect=aspect)
    # #201: a model-bearing frame whose identity cannot be verified does not ship. Today no
    # frame carries the model, so this is `not_applicable` and changes nothing -- which is
    # the point of wiring it now rather than on the day the first model frame is built, when
    # the temptation to let it through is at its highest.
    from ..visual import model_registry

    identity_gate = model_registry.gate_frames(ctx.db, [
        {"role": f.role, "has_model": bool(getattr(f, "has_model", False)),
         "image_ref": ""} for f in frames])

    blocking = (structural + [str(f) for f in truth if f.is_error] + hero.problems
                + list(identity_gate["blocking"]))

    # #63: CIR -> twin -> evidence -> brief -> creative -> independent asset truth -> gates,
    # walked in order. Creative that shows a motif, size or texture the truth does not
    # contain is refused here, and the product goes back to the brief.
    flow = brief_mod.walk(creative_brief, brief_mod.produced_by_frames(frames),
                          produced_by="publishing:listing_assets",
                          compared_by="gates.asset_truth", gates_ok=not blocking)
    if not flow["creative"]["ok"]:
        blocking.append("CREATIVE_INVENTED: the listing frames depict what the truth does "
                        f"not contain: {flow['creative']['invented']}"[:400])
    ctx.audit(brief_mod.FLOW_ACTION, artifact=f"{slug}@{version}",
              detail={k: flow[k] for k in ("steps", "reached", "blocked_at", "restart",
                                           "export_ready", "creative", "independence")}
              | {"brief": flow["brief"]})

    stored_frames = []
    frame_paths: dict[int, str] = {}
    for frame in frames:
        art = store.put(f"{slug}/{version}/frame-{frame.position}.png", frame.png(),
                        "image/png", artefact_class="visual_truth", lineage=lineage,
                        db=ctx.db, keep=deliverables_mod.keep_why(slug, version, "frame"))
        stored_frames.append({"position": frame.position, "role": frame.role,
                              "asset_class": frame.asset_class.value,
                              "sha256": art.sha256})
        frame_paths[frame.position] = str(art.path)

    # #61 (C-69): independent visual review of every listing frame -- the finished-result
    # frame, the size card, the chart preview and the rest -- not only the hero. A model that
    # never sees the caption describes each frame and deterministic code compares that with
    # what the frame's role claims. It runs when the vision gate is open; otherwise every
    # frame is recorded UNREVIEWED, which the publish path reads as not passed. A frame the
    # review blocks stops the chain here.
    from ..visual.inspect import product_families

    from ..visual.frame_role import expected_labels

    # W4-LISTREADY (D-W4-LAUNCH-VISION-BATCH): on a job the owner's launch image-review batch
    # enqueued, the review's calls are that batch's -- its caps, its frame scope, its expiry
    # (`finance.launch_review`). The review itself, and the gate that reads it, are unchanged.
    from contextlib import nullcontext

    from ..finance import launch_review

    batch_frames = (launch_review.scoped_frames(ctx.db, slug, version)
                    if ctx.job.inputs.get(launch_review.INPUT_KEY) else None)
    review_scope = nullcontext()
    if batch_frames is not None:
        launch_review.review_started(ctx.db, slug, version)
        review_scope = launch_review.reviewing(
            str(ctx.job.inputs[launch_review.INPUT_KEY]), f"{slug}@{version}",
            [{"position": f["position"], "role": f["role"], "sha256": f["sha256"]}
             for f in stored_frames])
    with review_scope:
        review = _review_frames(ctx, slug, version, frames, frame_paths,
                                shas={f["position"]: f["sha256"] for f in stored_frames},
                                families=product_families(cir), truth=truth,
                                plan_findings=list(structural),
                                labels=expected_labels(frames, cir, twin))
    if batch_frames is not None:
        launch_review.review_finished(
            ctx.db, slug, version,
            unreviewed=[k for k, v in review["verdicts"].items()
                        if v.get("verdict") != "clear"])
    blocking.extend(review["blocking"])

    # #36: every listing image is stored with its provenance -- kind, physical or
    # simulated, AI-assisted or not, the pattern version it depicts and its colourway.
    from ..commerce import buyer_trust

    try:
        provenance_row = buyer_trust.record_gallery(
            ctx.db, slug=slug, version=version, job_id=ctx.job.id,
            records=buyer_trust.records_for_frames(
                stored_frames, slug=slug, version=version,
                colourway=", ".join(sorted(c for c in twin.colors_used if c))))
    except buyer_trust.TrustRefused as exc:
        provenance_row = None
        blocking.append(f"IMAGE_PROVENANCE_REFUSED: {exc}"[:400])

    # #68: every visual defect found here becomes a regression fixture (or, in a class that
    # already has one, a recorded fixture bug), and this product's fixtures are replayed.
    from ..publish import defects as defects_mod

    replayed = defects_mod.replay(ctx.db, blocking, slug=slug)
    captured = None
    if blocking:
        captured = defects_mod.capture(
            ctx.db, blocking, slug=slug, version=version, job_id=ctx.job.id,
            reproduces_with=(f"assets.build {slug}@{version} release "
                             f"{ctx.job.inputs.get('release', '') or '-'} chain "
                             f"{CHAIN_VERSION}; hero sha256 "
                             f"{stored_frames[0]['sha256'] if stored_frames else '-'}"))
    placed = _persist_frames(ctx, slug, version, frames, stored_frames, blocking)
    # D-FB-7: the product's customer imagery when no qualified photograph exists -- the
    # disclosed deterministic render set, drawn from this certified CIR, verified from its
    # pixels and filed where the parity and eligibility readers find it.
    # Review 494066fa LOW-2: a fix-only candidate for a LIVE listing writes no disclosed
    # record either -- local readers would otherwise certify images Etsy does not show.
    disclosed = (None if placed["live_candidate"]
                 else _disclosed_render_set(ctx, cir, slug, version, store, lineage))

    ctx.audit("assets.listing_images_built" if not blocking else "assets.listing_images_blocked",
              artifact=f"{slug}@{version}",
              detail={"frames": len(frames), "blocking": blocking[:5],
                      "identity_gate": {k: identity_gate[k]
                                        for k in ("checked", "verdict") if k in identity_gate},
                      "hero_thumbnail": hero.to_dict(),
                      "evidence_flow": {"blocked_at": flow["blocked_at"],
                                        "export_ready": flow["export_ready"]},
                      "image_provenance": (provenance_row or {}).get("audit_id"),
                      "defect_fixtures": ({"first": captured["first"],
                                           "recurrences": captured["recurrences"]}
                                          if captured else None),
                      "fixture_replay": {"fixtures": replayed["fixtures"],
                                         "failed": replayed["failed"][:5]},
                      "disclosed_render": disclosed})
    if blocking:
        # A listing whose imagery misrepresents the pattern does not proceed to pricing. The
        # chain stops here rather than producing a price for something that cannot ship.
        return {"slug": slug, "version": version, "ok": False,
                "blocking_image_problems": blocking}

    release = ctx.job.inputs.get("release", "")
    token = ctx.job.inputs.get("rebuild", "")
    payload = {"slug": slug, "version": version, "release": release, "rebuild": token,
               "pages": doc.pages,
               "size_label": doc.size_label(),
               "finished_size_cm": list(doc.finished_size_cm) if doc.finished_size_cm else None,
               "yardage": doc.yardage_by_color, "tolerance": doc.yardage_tolerance,
               "calibrated": doc.calibrated,
               "pdf_sha256": pdf.sha256, "chart_sha256": chart.sha256,
               "legend_sha256": legend.sha256,
               # Both documents' hashes, so a later step can prove the file it is handling is
               # one of the two this release certified rather than only the US one.
               "pdf_sha256_by_terminology": {t: stored.sha256
                                             for t, stored in sorted(pdfs.items())},
               # Review 494066fa MED-1 / afd98e88 B-MED-1, B-MED-2: the frames handed on are
               # the renders this build actually placed. A kept photograph's slot is left
               # OUT: its sha never enters a render build's outputs (the provenance backfill
               # indexes them as renders), and classification never reads a photo as one.
               # Review 6817652112 N2: at the positions they were actually placed (after
               # any photograph), so later stages compare like with like.
               "frames": [{**f, "position": placed["positions"].get(f["position"],
                                                                    f["position"])}
                          for f in stored_frames if f["position"] not in placed["kept"]]}
    if placed["live_candidate"]:
        payload["candidate_only"] = True
    # W6 FIX-ONLY: the bound is passed to the next stage only, never stored in this job's
    # outputs, which ordinary re-prices and targeted rebuilds copy (review 6cbc08e6 F1).
    ctx.enqueue("pricing", "pricing.position",
                {**payload, **({"fix_only": True} if ctx.job.inputs.get("fix_only") else {})},
                idempotency_key=chain_key("price", slug, version, release, token))
    # W-OWNERIMG: a certified release whose disclosed set is usable starts autonomous
    # image production once per slug@version@release (idempotency key). It is shadow-safe:
    # with no generator wired, the run stops at `blocked(no image generator is wired)`.
    if release and (disclosed or {}).get("usable"):
        try:
            from ..visual import image_production

            image_production.trigger(
                lambda inputs, key: ctx.enqueue("publishing", "visual.image_production",
                                                inputs, idempotency_key=key),
                slug=slug, version=version, release=release)
            # D-OWNER-FLUX-GALLERY / b17-c A3 (D-OWNER-SPEND-ORDER): the paid seven-frame
            # FLUX campaign is NOT started here. At build time no price, listing copy or
            # non-image listing gate has run, so a release later rejected or parked would
            # still buy a gallery. It is enqueued only from the for-sale admission point,
            # `listing.package` -> `image_production.admit_for_sale`.
        except Exception as exc:  # noqa: BLE001 - imagery never blocks the price chain
            ctx.audit("visual.image_production_trigger_failed", artifact=f"{slug}@{version}",
                      detail={"error": f"{type(exc).__name__}: {str(exc)[:300]}"})
    return payload


def _review_reused_hero(ctx: JobContext, slug: str, version: str, rec: dict, store) -> None:
    """Describe a reused disclosed hero that has no successful blind review on file."""
    from ..visual import hero_review

    hero = next((f for f in rec.get("frames") or [] if f.get("role") == "hero"), None)
    sha = ((hero or {}).get("image") or {}).get("sha256") or ""
    if not sha or not rec.get("usable_as_listing_asset"):
        return
    filed = hero_review.latest_for(ctx.db, slug, sha)
    if filed and filed.get("described") is True:
        return
    try:
        reviewed = hero_review.review_disclosed_hero(ctx.db, slug, store=store)
    except Exception as exc:  # noqa: BLE001 - an unmade review leaves HERO unjudged
        reviewed = {"reviewed": False, "why": f"{type(exc).__name__}: {exc}"[:200]}
    ctx.audit("assets.disclosed_hero_review", artifact=f"{slug}@{version}",
              detail={k: reviewed.get(k) for k in ("reviewed", "why", "sha256")}
              | {"reused_set": True})


def _disclosed_render_set(ctx: JobContext, cir, slug: str, version: str, store,
                          lineage) -> dict | None:
    """Render, verify, QA and file the disclosed listing set for a Launch-0 release.

    Skipped when a photograph that clears every floor is on file, and reused when this exact
    design already has a set. Returns a summary for the build's audit row; the full record
    (frames, manifests, verification, QA) is its own audit row, which `listing_asset.last`
    reads for the parity and eligibility gates.
    """
    from ..publish import disclosed_listing, listing_asset

    if not listing_asset.has_render_authority(slug):
        return None
    current = listing_asset.last(ctx.db, slug=slug)
    if current and current.get("kind") != "disclosed_render" and listing_asset.usable(current):
        return {"skipped": "a qualified photograph is on file"}
    if (current and current.get("kind") == "disclosed_render"
            and current.get("version") == version
            and current.get("cir_fingerprint") == cir.fingerprint):
        # W4-HEROVISION follow-up: a reused set whose hero was never described (built while
        # image_vision was closed, or the call failed) is described now, once per build, so
        # parity HERO is not left unjudged for the life of the release. A hero already
        # described for these exact bytes is never re-bought.
        _review_reused_hero(ctx, slug, version, current, store)
        return {"reused": True, "usable": current.get("usable_as_listing_asset"),
                "frames": [f["image"]["sha256"] for f in current.get("frames") or []]}
    try:
        rec = disclosed_listing.build(cir, store=store, db=ctx.db, lineage=lineage)
    except Exception as exc:  # noqa: BLE001 - imagery that could not be made is recorded,
        # never allowed to take the PDF and chart build down with it.
        ctx.audit("assets.disclosed_render_failed", artifact=f"{slug}@{version}",
                  detail={"why": f"{type(exc).__name__}: {str(exc)[:300]}"})
        return {"made": False, "why": f"{type(exc).__name__}: {str(exc)[:200]}"}
    if rec.get("made"):
        disclosed_listing.record(ctx.db, rec)
        # W4-HEROVISION (F-253): with image_vision open, the usable hero is described blind
        # (budgeted) so parity HERO can be judged; closed, nothing is called.
        try:
            from ..visual import hero_review

            reviewed = hero_review.review_disclosed_hero(ctx.db, slug, store=store)
        except Exception as exc:  # noqa: BLE001 - an unmade review leaves HERO unjudged
            reviewed = {"reviewed": False, "why": f"{type(exc).__name__}: {exc}"[:200]}
        ctx.audit("assets.disclosed_hero_review", artifact=f"{slug}@{version}",
                  detail={k: reviewed.get(k) for k in ("reviewed", "why", "sha256")})
    return {"made": rec.get("made"), "usable": rec.get("usable_as_listing_asset"),
            "launch_blocked": rec.get("launch_blocked", [])[:5],
            "frames": [{"view": f["view"], "sha256": f["image"]["sha256"],
                        "structural_truth": f["structural_truth"]["status"]}
                       for f in rec.get("frames") or []]}


def _pricing_net_inputs(db, slug: str) -> dict:
    """What `decide_price` needs to decide on net contribution, read from rows (#269)."""
    from sqlalchemy import select

    from ..core.models import Order, PriceObservation
    from ..finance import currency

    from ..commerce import orders_ingest as _oi

    with db.session() as s:
        orders = _oi.countable_orders(s)  # rc1-ORD2: the one countable predicate
        points = [{"price_cad": float(p.price_cad or 0.0), "visits": int(p.visits or 0),
                   "contribution_cad": float(p.contribution_cad or 0.0)}
                  for p in s.scalars(select(PriceObservation).where(
                      PriceObservation.product_slug == slug, PriceObservation.on_sale.is_(False)))]
    foreign = None
    rate = None
    if orders:
        foreign = sum(1 for o in orders if (o.currency or "CAD") != "CAD") / len(orders)
        measured = [o for o in orders if o.fx_measured and o.fx_usd_per_cad]
        if measured:
            last = max(measured, key=lambda o: o.fx_taken_on or "")
            from datetime import date as _d

            rate = currency.Rate(float(last.fx_usd_per_cad),
                                 _d.fromisoformat(last.fx_taken_on) if last.fx_taken_on
                                 else _d.today(), measured=True, source="settlement")
    return {"foreign_share": foreign, "rate": rate, "price_points": points}


@handlers.register("pricing.position")
def handle_pricing_position(ctx: JobContext) -> dict:
    i = dict(ctx.job.inputs)
    slug = i["slug"]
    record = _product_record(slug, i, ctx.db)
    if record is None:
        # PT-01: no default product type, so no default price band either.
        ctx.audit("pricing.refused", artifact=slug, detail={
            "code": UNKNOWN_PRODUCT, "stopped": "listing.seo not enqueued",
            "why": "no product record names what this product is (no Launch-0 identity, no "
                   "radar seed, no category in the job): it is not priced from another "
                   "product's band"})
        return {"slug": slug, "refused": True, "code": UNKNOWN_PRODUCT, "stopped": True}
    launch = products_launch0.launch_price(slug) if record["launch0"] else None
    if record["launch0"]:
        return _price_launch0(ctx, i, slug, record, launch)
    seed = _seed_for(slug, ctx.db)
    category = record["category"]
    band = CATEGORY_BANDS_CAD.get(category, DEFAULT_BAND)
    sizes = len(ctx.job.inputs.get("sizes") or []) or 1
    is_bundle = bool(seed and seed.is_bundle)
    # #7: the customer outcome is priced -- the finished object, the hours it asks for and the
    # support that comes with it -- anchored on what the department is observed to charge.
    # A bundle keeps its own arithmetic below, which is measured against its members.
    outcome = None if is_bundle else _outcome_price(ctx, i, seed, category, band)
    proposed = (outcome["price_cad"] if outcome else
                (seed.price_cad if seed else band[1]))
    # #24: contribution per visitor, not conversion, decides. When a higher-priced sibling in
    # this category earns more per visitor than this listing, a lower price is not proposed.
    per_visitor = _contribution_per_visitor_guard(ctx, slug, category, proposed)
    proposed = per_visitor["proposed_cad"]

    members = ctx.job.inputs.get("bundle_members_cad")
    if is_bundle and not members:
        # A bundle's saving has to be measured against the prices we actually charge for its
        # members, so they are read from the pool rather than guessed or passed in by a
        # caller who might pass anything.
        members = [m.price_cad for m in POOL
                   if m.family == seed.family and not m.is_bundle]
    # #269 (C-64): the decision reads net contribution from what the orders show -- the share
    # paid in another currency and the rate recorded with them -- and this product's measured
    # price points, rather than deciding on the sticker.
    net_inputs = _pricing_net_inputs(ctx.db, slug)
    decision = pricing_mod.decide_price(
        slug, category_band_cad=band, proposed_cad=proposed,
        has_video=False, sizes_offered=sizes,
        is_bundle=is_bundle, bundle_members_cad=members, **net_inputs)
    # #269 (CB2-O08): a net floor no price in the band can clear stops the chain here. The
    # product is not passed to listing at a price that cannot pay for itself; the refusal is
    # audited and the job returns it, and nothing downstream is queued.
    if decision.refused:
        ctx.audit("pricing.refused", artifact=slug,
                  detail={**decision.to_dict(), "stopped": "listing.seo not enqueued"})
        return {**decision.to_dict(), "stopped": True}

    # #233 / #235 (CB2-O08): the daily order readings' discount guard and promotion verdicts.
    # A product the guard refused, or whose promotion lost contribution, is full price only:
    # any sale the job was asked to run (`inputs.promotion`, a promo price and window) is
    # dropped before it reaches the listing, and the listing is told no sale is allowed.
    from ..commerce.order_readings import directives

    guard = directives(ctx.db)
    sale_allowed = True
    if slug in guard["discount_refused"] or slug in guard["promotion_do_not_repeat"]:
        sale_allowed = False
        decision.reasons.append(
            "full price only: the value-ladder discount guard or a measured promotion "
            "verdict refuses a sale price for this product (#233, #235)")
        if i.get("promotion"):
            ctx.audit("pricing.promotion_refused", artifact=slug,
                      detail={"promotion": i["promotion"],
                              "discount_refused": slug in guard["discount_refused"],
                              "promotion_do_not_repeat":
                                  slug in guard["promotion_do_not_repeat"]})
            i.pop("promotion", None)
    i["sale_allowed"] = sale_allowed
    _vet_promotion(ctx, i, slug, decision.price_cad)

    # The category's standing "50% off" is not available to us; assert that explicitly rather
    # than relying on nobody adding it later.
    pricing_mod.check_no_fake_discount(decision.price_cad, None, ever_charged=False)

    # #46: every price this handler sets opens a point in the elasticity memory, with its
    # season, traffic source and sale state as columns. An unchanged price is not re-recorded,
    # so a rebuild cannot manufacture a flat history.
    from ..commerce import elasticity

    price_point = {"skipped": "fix_only: no price is applied, so none is recorded"} \
        if i.get("fix_only") else elasticity.record_price_set(
        ctx.db, product_slug=slug, category=category, price_cad=decision.price_cad,
        season=(seed.season or "evergreen") if seed else "unassigned")

    ctx.audit("pricing.positioned", artifact=slug,
              detail={**decision.to_dict(), "price_point": price_point,
                      "outcome_price": outcome, "per_visitor": per_visitor})
    i.update({"price_cad": decision.price_cad, "net_cad": decision.net_cad,
              "pricing_reasons": decision.reasons, "pricing_warnings": decision.warnings,
              "category": category})
    ctx.enqueue("listing", "listing.seo", i,
                idempotency_key=chain_key("seo", slug, i["version"], i.get("release", ""),
                                          i.get("rebuild", "")))
    return decision.to_dict()


def _vet_promotion(ctx: JobContext, i: dict, slug: str, full_price_cad: float) -> None:
    """F-257: a requested sale reaches the listing only through `promotion.propose`.

    Price, sale state and presentation tell one value story: a sale with no end, a was-price
    never charged, or a cut deep enough to be a new price is dropped here and audited, and the
    listing is drafted at full price.
    """
    from ..commerce import promotion as _promotion

    if not i.get("promotion"):
        return
    vetted = _promotion.vet_requested(ctx.db, slug, i.get("promotion"),
                                      full_price_cad=full_price_cad)
    if vetted["ok"]:
        i["promotion"] = vetted["promotion"]
        return
    ctx.audit("pricing.promotion_refused", artifact=slug,
              detail={"promotion": i["promotion"], "rule": "F-257", "why": vetted["why"]})
    i.pop("promotion", None)


def _price_launch0(ctx: JobContext, i: dict, slug: str, record: dict,
                   launch: dict | None) -> dict:
    """PT-04: a Launch-0 product is priced from its own plan, with the basis recorded.

    `products.launch0.price_plan` runs the candidate's researched band and proposal through
    `commerce.pricing.decide_price` (floor, ceiling, fee arithmetic). The radar category band,
    the outcome anchor and the per-visitor guard are not consulted: they priced a CA$4 coaster
    set at CA$14. A plan price outside the candidate's band, or one the pricing module
    refused, stops the chain here rather than reaching a listing.
    """
    if launch is None or launch.get("price_cad") is None:
        ctx.audit("pricing.refused", artifact=slug, detail={
            "code": UNKNOWN_PRODUCT, "stopped": "listing.seo not enqueued",
            "why": f"Launch-0 product {slug} has no price plan on its candidate"})
        return {"slug": slug, "refused": True, "code": UNKNOWN_PRODUCT, "stopped": True}
    if not launch["within_plan_band"]:
        ctx.audit("pricing.refused", artifact=slug, detail={
            **{k: launch[k] for k in ("price_cad", "band_cad", "proposed_cad", "basis")},
            "code": "OUTSIDE_PLAN_BAND", "stopped": "listing.seo not enqueued"})
        return {"slug": slug, "refused": True, "code": "OUTSIDE_PLAN_BAND", "stopped": True,
                "price_cad": launch["price_cad"], "band_cad": launch["band_cad"]}

    from ..commerce import elasticity
    from ..commerce.order_readings import directives

    guard = directives(ctx.db)
    sale_allowed = not (slug in guard["discount_refused"]
                        or slug in guard["promotion_do_not_repeat"])
    if not sale_allowed:
        i.pop("promotion", None)
    i["sale_allowed"] = sale_allowed
    price = float(launch["price_cad"])
    _vet_promotion(ctx, i, slug, price)
    pricing_mod.check_no_fake_discount(price, None, ever_charged=False)
    price_point = {"skipped": "fix_only: no price is applied, so none is recorded"} \
        if i.get("fix_only") else elasticity.record_price_set(
        ctx.db, product_slug=slug, category=record["category"], price_cad=price,
        season="evergreen")
    detail = {"price_cad": price, "net_cad": launch["net_cad_after_fees"],
              "band_cad": list(launch["band_cad"]), "band_basis": launch["band_basis"],
              "proposed_cad": launch["proposed_cad"], "basis": launch["basis"],
              "candidate": launch["candidate"], "reasons": list(launch["reasons"]),
              "warnings": list(launch["warnings"]), "price_point": price_point,
              "product_record": record["source"]}
    ctx.audit("pricing.positioned", artifact=slug, detail=detail)
    i.update({"price_cad": price, "net_cad": launch["net_cad_after_fees"],
              "pricing_reasons": list(launch["reasons"]),
              "pricing_warnings": list(launch["warnings"]),
              "pricing_basis": launch["basis"], "category": record["category"]})
    ctx.enqueue("listing", "listing.seo", i,
                idempotency_key=chain_key("seo", slug, i["version"], i.get("release", ""),
                                          i.get("rebuild", "")))
    return detail


OUTCOME_ANCHOR_MIN_LISTINGS = 5


def _outcome_price(ctx: JobContext, inputs: dict, seed, category: str,
                   band: tuple[float, float]) -> dict | None:
    """#7: `value_stack.outcome_price` on this release's finished size, make time and colours.

    The anchor is the department's observed median price from the benchmark catalogue when
    at least five listings were observed there, and otherwise the midpoint of the category's
    researched band -- labelled, so a reader can see which one priced it.
    """
    from statistics import median
    from types import SimpleNamespace

    from sqlalchemy import select

    from ..core.models import BenchmarkListing
    from ..publish.value_stack import ValueStackRefused, outcome_price
    from ..seasonal.daily import DEPARTMENT_OF
    from ..seasonal.leadtime import classify

    size = inputs.get("finished_size_cm") or [None, None]
    if not seed or not size or size[0] is None:
        return None
    pod = DEPARTMENT_OF.get(category)
    with ctx.db.session() as s:
        rows = [SimpleNamespace(price_cad=r.price_cad, on_sale=bool(r.on_sale),
                                detail=dict(r.detail or {}))
                for r in s.scalars(select(BenchmarkListing).where(
                    BenchmarkListing.pod == pod))] if pod else []
    prices = [float(r.price_cad) for r in rows if r.price_cad and r.price_cad > 0]
    if rows:
        # LEARNING-APPLY (benchmark HC-L1): the anchor reads effective prices, never a
        # strike price, on the pricing department's own cadence. Unreadable lessons price
        # as before.
        try:
            from ..learning import benchmark_lessons as _bench

            prices = _bench.anchor_prices(ctx.db, rows, subject=f"price:{seed.slug}:{pod}")
        except Exception:  # noqa: BLE001 - an unreadable lesson store anchors as before
            pass
    if len(prices) >= OUTCOME_ANCHOR_MIN_LISTINGS:
        anchor, basis = median(prices), f"observed median of {len(prices)} {pod} listings"
    else:
        anchor = (band[0] + band[1]) / 2
        basis = (f"midpoint of the researched {category} band: {len(prices)} observed {pod} "
                 f"listing(s), below the {OUTCOME_ANCHOR_MIN_LISTINGS} a median needs")
    hours = sum(seed.maker_hours) / 2.0
    try:
        got = outcome_price(SimpleNamespace(width_cm=float(size[0]),
                                            height_cm=float(size[1] or size[0])),
                            make_hours=hours, make_lane=classify(hours),
                            colours=len(inputs.get("yardage") or {}) or 1,
                            market_median_cad=anchor)
    except (ValueStackRefused, TypeError, ValueError):
        return None
    got["anchor_basis"] = basis
    return got


def _contribution_per_visitor_guard(ctx: JobContext, slug: str, category: str,
                                    proposed: float) -> dict:
    """#24 in the pricing agent: read the per-visitor ranking and refuse a conversion-led cut."""
    from sqlalchemy import select

    from ..core.models import Listing
    from ..scale.runrate import per_visitor_from_db

    ranking = per_visitor_from_db(ctx.db)
    rows = {r["slug"]: r for r in ranking.get("ranked") or []}
    mine = rows.get(slug)
    if mine is None:
        return {"proposed_cad": proposed, "status": UNMEASURED_PRICE,
                "why": "this listing has no recorded visits and measured orders yet"}
    peers = [r for k, r in rows.items() if k != slug
             and (getattr(_seed_for(k, ctx.db), "category", "") or "") == category]
    richer = [r for r in peers if r["price_cad"] > mine["price_cad"]
              and r["contribution_per_visitor"] > mine["contribution_per_visitor"]]
    with ctx.db.session() as s:
        current = max((float(l.price_cad or 0.0) for l in s.scalars(
            select(Listing).where(Listing.product_slug == slug))), default=0.0)
    floor = current if richer else 0.0
    return {"proposed_cad": max(proposed, floor), "status": "measured",
            "contribution_per_visitor": mine["contribution_per_visitor"],
            "higher_priced_peers_earning_more": [r["slug"] for r in richer],
            "why": ("a higher-priced sibling earns more per visitor, so the price is not cut "
                    "to chase conversion" if richer else
                    "no higher-priced sibling earns more per visitor")}


UNMEASURED_PRICE = "UNMEASURED"


@handlers.register("listing.seo")
def handle_listing_seo(ctx: JobContext) -> dict:
    """Assemble the listing from computed facts, then let the Policy Gate try to break it."""
    i = dict(ctx.job.inputs)
    slug, version = i["slug"], i["version"]
    cir = _load_cir(ctx, slug, version)
    # The catalogue's audience assignment belongs to an exact design/version.
    # Never write safety copy using a stale or unrelated slug-only assignment.
    if products_launch0.childrens_assignment(cir.slug) is not None:
        decision, _why = products_launch0.childrens_decision_for(cir)
        if decision != products_launch0.ASSIGNED:
            why = "child audience assignment does not bind this exact design and version"
            ctx.audit("listing.seo_blocked", artifact=f"{slug}@{version}",
                      detail={"blocking": [why], "code": "CHILD_ASSIGNMENT_UNDECIDED"})
            return {"slug": slug, "version": version, "ok": False, "blocking": [why]}
    result = compile_cir(cir)
    twin = build_twin(cir, result, calibration=calibration_from_db(ctx.db, cir))
    # PT-01: the title, tags and category come from the product's own record. A product
    # nobody has described is refused here -- there is no default product type.
    record = _product_record(slug, i, ctx.db)
    if record is None:
        why = (f"{UNKNOWN_PRODUCT}: no product record names what {slug} is (no Launch-0 "
               f"identity, no radar seed, no category in the job); no listing is drafted "
               f"under another product's type")
        ctx.audit("listing.seo_blocked", artifact=f"{slug}@{version}",
                  detail={"blocking": [why], "code": UNKNOWN_PRODUCT})
        return {"slug": slug, "version": version, "ok": False, "blocking": [why]}
    category = (record["category"] if record["launch0"]
                else (i.get("category") or record["category"]))
    # W4-PIPE3: a radar seed's colourwork category ("mosaic_blanket", "graphghan") and a slug
    # containing "mosaic" are ids, not descriptions. When the fabric works one colour per row
    # it cannot be a mosaic or a graphghan, so the listing is filed and tagged as the blanket
    # it is: otherwise "mosaic blanket" / "overlay mosaic" phrases come back into the title and
    # tags of a product retitled to its relief, and publish refuses it
    # (`gates.first_customer.colourwork_findings`, `eligibility.name_truth`).
    _per_row = max((len(set(row)) for row in twin.color_grid()), default=0)
    colourwork_fabric = _per_row >= 2
    if not colourwork_fabric and category in _COLOURWORK_CATEGORIES:
        category = _COLOURWORK_CATEGORIES[category]
    season = record["season"]
    # #297: a pivot to evergreen removes the seasonal premise from the copy -- no season in
    # the title and none in the query set -- rather than relabelling a Christmas listing.
    evergreen = i.get("positioning") == "evergreen"
    if evergreen:
        season = None
    motifs = list(record["motifs"])

    tolerance_pct = int(twin.yardage_tolerance * 100)
    yardage_lines = [
        f"{name}: about {m * (1 - twin.yardage_tolerance):.0f}-"
        f"{m * (1 + twin.yardage_tolerance):.0f} m"
        for name, m in sorted(twin.yarn_metres_by_color.items())
    ]
    gauge_line = (f"{cir.gauge.stitches_per_10cm} sts x {cir.gauge.rows_per_10cm} rows = 10 cm "
                  f"in {cir.gauge.stitch_type}, {cir.gauge.hook_mm:g} mm hook"
                  if cir.gauge else None)
    from ..cir.twin import size_statement   # PT-10: round pieces name their convention

    size_label = ((size_statement(twin) if twin.shape is not None else
                   f"{twin.width_cm:.0f} x {twin.height_cm:.0f} cm")
                  if twin.width_cm and twin.height_cm else None)

    # F-005..F-009: the deepest truthful Etsy category, from the stored taxonomy snapshot,
    # and every property of that node decided from the pattern's own facts. No snapshot is
    # UNKNOWN -- the draft proceeds, and search certification refuses below.
    from ..commerce import category as category_mod

    difficulty = _difficulty(twin, cir)
    colors = sorted(c for c in twin.colors_used if c)
    facts = category_mod.Facts(
        category=category, difficulty=difficulty,
        colors=[(c, (cir.colors or {}).get(c)) for c in colors], season=season,
        width_cm=twin.width_cm or None, height_cm=twin.height_cm or None)
    cat_reading = category_mod.for_product(ctx.db, category=category, facts=facts)
    choice, props = cat_reading["choice"], cat_reading["properties"]
    # F-006 / F-014: the phrases the structured fields already supply.
    structured = (category_mod.path_phrases(choice)
                  + category_mod.attribute_values(props["decisions"]))

    # Tags come from the query model rather than a fixed template: thirteen slots are
    # scarce, and spending them on head terms a shop with no history cannot place for is the
    # most common way a new listing is invisible.
    techniques = (list(record["techniques"]) if record["techniques"] is not None else
                  (["mosaic"] if colourwork_fabric and "mosaic" in (category + " " + cir.slug)
                   else ["texture"]))
    shape = search_mod.shape_of(twin)            # F-056: the measured shape, or None
    queries = search_mod.build_query_set(category, motifs, season, techniques,
                                         difficulty=difficulty, shape=shape,
                                         sizes=len(i.get("sizes") or []) or 1)
    # #293: the phrases buyers were observed using for this product's facets join the query
    # set, and the ones that fit a tag are spent first -- the search strategy starts from
    # what buyers already type, and stays accurate because the facets are the product's own.
    from ..commerce import intent as intent_mod

    buyer = intent_mod.listing_language(ctx.db, slug=slug, category=category, season=season,
                                        difficulty=_difficulty(twin, cir),
                                        techniques=techniques)
    # F-020: the observed phrases carry their provenance and the date they were read; every
    # template phrase stays `assumed`.
    import dataclasses

    read_at = date.today().isoformat()
    # F-053: a gift phrase is spent only where observed buyer language backs it; template
    # gift phrases with no observation behind them leave the query set.
    _observed = intent_mod.observed_phrases(ctx.db)
    queries = [q for q in queries
               if q.intent != "gift" or intent_mod.gift_supported(q.phrase, _observed)]
    queries = queries + [dataclasses.replace(q, provenance="observed:benchmark_titles+serp",
                                             read_at=read_at, family="buyer_language")
                         for q in buyer["queries"]
                         # F-008: observed is not the same as true of this product.
                         if not search_mod.tag_truth(q.phrase, difficulty=difficulty,
                                                     shape=shape)]
    # 19h21: the product name without a size count one release cannot carry (the gate
    # below still judges the finished title; `policy.strip_unsupported_size_counts`).
    from ..gates.policy import strip_unsupported_size_counts as _strip_sizes

    name = _strip_sizes(cir.title)
    title = seo_mod.build_title(name, category, motifs, season,
                                sizes=len(i.get("sizes") or []) or 1)
    # F-022: the differentiator build_title placed first, checked by the copy gate below.
    differentiator = seo_mod.title_differentiator(name, category, motifs, season,
                                                  sizes=len(i.get("sizes") or []) or 1)
    # #97: Listings read their lesson inbox. A search-language or construction lesson whose
    # words match one of this product's candidate queries puts that query in a tag slot --
    # the listing surfaces what the company learned buyers look for -- and the lesson is
    # recorded as acted on.
    from ..improve import consume

    listing_text = " ".join([name, category, " ".join(motifs)]
                            + [q.phrase for q in queries])
    seo_lessons = [l for l in consume.matching(ctx.db, "seo_search", listing_text,
                                               subject=slug)
                   if l["direction"] >= 0]
    # #293's observed buyer language takes its slots first; a lesson-matched query may take
    # up to two more.
    must = list(buyer["tags"])
    for lesson in seo_lessons:
        for q in queries:
            if (len(q.phrase) <= 20 and q.phrase not in must
                    and set(lesson["shared"]) & set(q.phrase.split())):
                must.append(q.phrase)
                break
    must = must[:len(buyer["tags"]) + 2]
    # F-008: an observed or lesson phrase is still a claim; one this pattern cannot support
    # ("easy" on an intermediate pattern, finished-item phrasing) never takes a slot.
    untrue_must = [m for m in must
                   if search_mod.tag_truth(m, difficulty=difficulty, shape=shape)]
    must = [m for m in must if m not in untrue_must]
    tags = search_mod.choose_tags(queries, must_include=must, exclude=structured)
    lesson_slots = [m for m in must if m not in buyer["tags"]]
    if lesson_slots:
        consume.act(ctx.db, "seo_search", seo_lessons,
                    how=f"listing.seo for {slug} gave a tag slot to {lesson_slots}")
    # #240: a slot spent on a phrase another listing of ours already spends one on is our
    # own listings ranked against each other. Re-chosen from the remaining queries, never
    # fewer slots, and the swap is recorded with the catalogue reading below.
    tags, portfolio_reading = _diversify_tags(ctx.db, slug, queries, tags)
    # #237 / #24: the owner's Etsy Stats export, joined to orders, is read by the SEO agent.
    # A term shown thousands of times that never sold is a vanity term; a slot spent on it is
    # re-spent on a phrase that has not been proven to earn nothing.
    tags, portfolio_reading["search_terms"] = _drop_vanity_tags(ctx.db, queries, tags)

    # A children's product's listing carries the statements a buyer needs before they pay.
    #
    # `seo.build_description` takes them and `seo.childrens_listing_audit` checks the finished
    # text for them, and this caller passed neither -- so the live chain would have assembled a
    # children's listing with no safety section, and the auditor built to catch exactly that
    # would have failed it at the end of a release rather than the start. The assignment comes
    # from the catalogue, which is where "is this merchandised to a child" is decided; None
    # means it is not, and a non-children's listing acquires nothing.
    assignment = products_launch0.childrens_assignment(cir.slug)
    childrens = (childrens_statements(cir, twin, assignment)
                 if assignment is not None else None)

    from ..learn import service as _learn_service

    copy = seo_mod.ListingCopy(
        title=title,
        tags=tags,
        description=seo_mod.build_description(
            name, size_label=size_label, yardage_lines=yardage_lines,
            tolerance_pct=tolerance_pct, difficulty=difficulty,
            colors=colors, terminology="US",
            gauge_line=gauge_line, stitches=sorted(twin.stitch_types_used),
            season=season, pages=i.get("pages"),
            collapsed_repeats=collapses_rows(cir), childrens=childrens,
            key_phrases=_opening_phrases(tags, queries),
            # F-808: approved lessons only, and only once an owned HTTPS Learn origin is set.
            lesson_links=_learn_service.listing_help_links(ctx.db, cir.to_dict()),
            # F-255: the value lead and the yarn/fibre lines, from the pattern's own facts.
            why_it_matters=seo_mod.value_proposition(
                sizes=len(i.get("sizes") or []) or 1, difficulty=difficulty,
                colours=len(colors)),
            yarn_lines=seo_mod.yarn_lines(list(cir.materials)),
            # D-OWNER-ESTIMATE-CLAIMS: estimates until a sample calibrates the twin.
            size_is_estimate=not twin.calibrated),
        materials=[m.name for m in cir.materials],
        price_cad=float(i.get("price_cad", 0.0)),
        supported_claims=[c for c in (size_label, gauge_line) if c],
    )

    attributes = search_mod.listing_attributes(
        category=category, difficulty=difficulty, colors=colors, season=season)

    # #35: classify this release under the Creativity Standards before its listing exists,
    # generate the disclosures it owes into the copy, and let the Policy Gate check the copy
    # against that classification. A generated image in a role that claims something about
    # the finished object is refused; labelling it does not convert it.
    from ..gates import platform_policy
    from ..publish import listing_asset

    release_frames = list(i.get("frames") or _stored_frames(ctx.db, slug, version))
    on_file = listing_asset.frames_for(ctx.db, slug=slug)
    generated = [f for f in on_file if f.get("made") and f.get("generated", True)]
    # Fail closed (F-852): a generated product picture filed for THIS release in a role that
    # claims something about the object is classified even when another record won the
    # listing slot. Which record `listing_asset.last` happens to prefer must not decide whether
    # a picture of an object that does not exist is noticed.
    from ..publish import model_photography as _mp, owned_photography as _op

    for _rec in (_op.last_asset(ctx.db, slug=slug), _mp.last_asset(ctx.db, slug=slug)):
        for _f in ((_rec or {}).get("frames") or ([_rec] if _rec else [])):
            if (_f.get("made", (_rec or {}).get("made")) and _f.get("generated")
                    and (_rec or {}).get("version") in (None, version)
                    and not any(_f is g for g in generated)):
                generated.append(_f)
    # D-FB-7: disclosed renders are classified as what they are, and their disclosure is
    # written into the copy the export check later reads back.
    disclosed = [f for f in on_file if f.get("kind") == "disclosed_render"]
    try:
        from ..publish import sample_photo as _sample_photo

        try:
            _photographed = bool(_sample_photo.requirement(ctx.db, slug, version)["satisfied"])
        except Exception:  # noqa: BLE001 - unknown is "not photographed": never over-claim
            _photographed = False
        classification = platform_policy.classify_release(release_frames, generated,
                                                          disclosed=disclosed,
                                                          photographed_sample=_photographed)
        class_problems = [f"POLICY_CLASSIFICATION: {p}" for p in classification.problems]
    except platform_policy.PolicyRefused as exc:
        classification = None
        class_problems = [f"POLICY_CLASSIFICATION: {exc}"]
    if classification is not None and classification.disclosures:
        copy.description = (copy.description.rstrip() + "\n\n"
                            + platform_policy.disclosure_block(classification))
    try:
        new_class = platform_policy.check_new_class(
            ctx.db, product_class=classification.product_class if classification
            else platform_policy.AI_ASSISTED_DESIGN,
            asset_roles=tuple(sorted({a.role for a in platform_policy.release_assets(
                release_frames, generated)})) if classification else ())
        new_class = {"enabled": True, "policy": new_class.get("policy")}
    except platform_policy.PolicyRefused as exc:
        # Recorded, not raised: drafting a listing is not enabling a class for sale. The
        # stamp rides with the listing so publication can see the reading was not current.
        new_class = {"enabled": False, "why": str(exc)[:400]}
    ctx.audit(platform_policy.CLASSIFIED_ACTION, artifact=f"{slug}@{version}", detail={
        "classification": classification.to_dict() if classification else None,
        "problems": class_problems, "assets": len(release_frames) + len(generated),
        "generated_assets": len(generated), "class_enablement": new_class})

    coverage = search_mod.score_coverage(
        queries, title=copy.title, tags=copy.tags, description=copy.description,
        category_path=choice.path_names,
        attribute_values=category_mod.attribute_values(props["decisions"]))

    # #139: famous dialogue, lyrics, slogans and catchphrases the culture radar declared
    # are screened out of customer-facing copy unless a recorded basis puts them in the
    # direct lane.
    rights_problems, rights_reading = _quote_screen(
        ctx.db, " \n".join([copy.title, copy.description, " ".join(copy.tags)]))

    structural = (seo_mod.check_listing_limits(copy)
                  + search_mod.check_attributes(attributes))
    policy = check_listing(ListingDraft(title=copy.title, description=copy.description,
                                        tags=copy.tags, price_cad=copy.price_cad),
                           classification=classification)
    # The search-copy gate and the truth gates are blocking (F-011, F-021, F-245, F-298,
    # F-026, F-008, F-251): a stuffed title, unused tag slots with no recorded limitation, a
    # keyword-dump description, an untrue tag or attribute stop the draft. They were audited
    # after the listing was written; an audit nobody acts on is not a gate.
    copy_gate = seo_mod.check_search_copy(
        copy, phrases=[q.phrase for q in queries],
        tag_limitation=i.get("tag_slot_limitation"),
        translation_record=i.get("translation_record"),
        front_scan_differentiator=differentiator, check_front_scan=True)
    # F-255: every decision-critical part this product has facts for, in buyer order.
    expect = {"what_is_sold", "why_it_matters", "difficulty", "inclusions", "delivery",
              "support"}
    expect |= {"size"} if size_label else set()
    expect |= {"yarn", "fibre"} if cir.materials else set()
    expect |= {"gauge_hook"} if (cir.gauge and cir.gauge.hook_mm) else set()
    architecture = seo_mod.description_architecture(copy.description, expect=expect)
    copy_gate["blocking"] = list(copy_gate["blocking"]) + architecture
    copy_gate["ok"] = not copy_gate["blocking"]
    # F-038: Etsy's own Search Visibility recommendations for this listing (or the shop) are
    # worked before our heuristics in the same area; superseded internal findings are recorded.
    from ..commerce import search_visibility as _sv

    from sqlalchemy import select as _select

    with ctx.db.session() as _s:
        from ..core.models import Listing as _Listing

        _row = _s.scalar(_select(_Listing).where(_Listing.product_slug == slug,
                                                _Listing.etsy_listing_id != "")
                         .order_by(_Listing.id.desc()).limit(1))
        _etsy_id = _row.etsy_listing_id if _row is not None else ""
    first_party = _sv.precedence(ctx.db, listing_id=_etsy_id,
                                 internal=list(copy_gate["blocking"]) + list(copy_gate["soft"]))
    if first_party["first_party"]:
        ctx.audit("listing.first_party_precedence", artifact=f"{slug}@{version}",
                  detail={k: first_party[k] for k in ("first_party", "superseded")})
    # F-013: semantically duplicate tags block like lexical ones; intent coverage is read.
    tag_problems = (search_mod.tags_truth(copy.tags, difficulty=difficulty, shape=shape)
                    + search_mod.tag_diversity_problems(copy.tags))
    intent_reading = search_mod.intent_coverage(copy.tags, queries)
    attribute_problems = search_mod.attribute_truth(attributes, difficulty=difficulty,
                                                    colors=colors, season=season)
    # PT-01: the title and tags name the product the CIR makes, and no fabric it cannot make.
    # Blocking for Launch-0 (the first customer's listings); recorded for the rest of the
    # catalogue, whose CIR titles predate the vocabulary.
    from ..gates import first_customer as _fc

    identity_problems = (_fc.product_type_findings(cir, title=copy.title, tags=copy.tags)
                         + _fc.colourwork_findings(cir, twin, title=copy.title, tags=copy.tags))
    if record["launch0"] and record["kind"] not in _fc.product_type_words_in_cir(cir):
        identity_problems.append(
            f"LISTING_PRODUCT_TYPE_UNSUPPORTED: {record['source']} declares a "
            f"{record['kind']!r} and the CIR ({cir.slug}) names "
            f"{sorted(_fc.product_type_words_in_cir(cir))}")
    blocking = (structural + [str(f) for f in policy if f.is_error] + class_problems
                + rights_problems + copy_gate["blocking"] + tag_problems + attribute_problems
                + (identity_problems if record["launch0"] else []))

    # F-004: the holistic search certificate. Category, properties, copy, tags and the
    # description must all pass; the hero is completed at publish by release_gates.
    duplicates = search_mod.structured_duplicates(copy.tags, structured)
    description_problems = [p for p in copy_gate["blocking"] if p.startswith("DESCRIPTION_")]
    certificate = search_mod.search_certificate(
        category=choice.to_dict(), properties=props, attribute_problems=attribute_problems,
        copy_gate={**copy_gate, "blocking": [p for p in copy_gate["blocking"]
                                             if not p.startswith("DESCRIPTION_")],
                   "ok": not [p for p in copy_gate["blocking"]
                              if not p.startswith("DESCRIPTION_")]},
        tag_problems=tag_problems + [f"TAG_REPEATS_STRUCTURED_FIELD: {t!r}"
                                     for t in duplicates],
        description_problems=description_problems)
    # F-242: the certificate is bound to the search guidance it was issued under; a material
    # change to that reading invalidates it (`search.stored_pass_problems`).
    from ..commerce import search_policy as _search_policy

    certificate["search_policy"] = _search_policy.stamp(ctx.db)
    tag_sources = search_mod.tag_provenance(copy.tags, queries, observed_tags=buyer["tags"])
    if i.get("fix_only"):
        stopped = _fix_only_candidate(ctx, slug, version, copy=copy, choice=choice, props=props,
                                      attributes=attributes, blocking=blocking)
        if stopped is not None:
            return stopped
    _persist_search_profile(ctx, slug, version, copy=copy, choice=choice, props=props,
                            attributes=attributes, coverage=coverage, tag_sources=tag_sources,
                            certificate=certificate,
                            tag_limitation=i.get("tag_slot_limitation") or "",
                            snapshot=cat_reading["snapshot"])

    ctx.audit("listing.seo_drafted" if not blocking else "listing.seo_blocked",
              artifact=f"{slug}@{version}",
              detail={"title_len": len(copy.title), "tags": len(copy.tags),
                      "search_share": coverage.share, "gaps": coverage.gaps[:5],
                      "search_share_basis": "assumed+observed (planning proxy)",
                      "evidence_share": coverage.to_dict()["evidence_share"],
                      "blocking": blocking[:5],
                      "search_copy_soft": copy_gate["soft"],
                      "stuffing": copy_gate["stuffing"],
                      "untrue_phrases_withheld": untrue_must,
                      "category": {k: choice.to_dict()[k] for k in
                                   ("status", "taxonomy_id", "path_names", "why")},
                      "properties": {"complete": props.get("complete"),
                                     "gaps": list(props.get("gaps") or [])[:6]},
                      "filters": props.get("filters"),
                      "search_certificate": {k: certificate[k] for k in
                                             ("verdict", "failed", "pending")},
                      "tag_provenance": tag_sources,
                      "coverage_matrix": coverage.matrix,
                      "search_stages": {"match": coverage.match_stage,
                                        "rank": coverage.rank_stage},
                      "intent_coverage": intent_reading,
                      "front_scan": copy_gate.get("front_scan"),
                      "buyer_language": {k: v for k, v in buyer.items() if k != "queries"},
                      "disclosures_owed": (classification.disclosures
                                           if classification else None),
                      "rights_screen": rights_reading,
                      "product_record": {k: record[k] for k in ("source", "kind", "category",
                                                                "launch0")},
                      "product_identity_findings": identity_problems[:5]})
    if blocking:
        return {"slug": slug, "version": version, "ok": False, "blocking": blocking}

    i.update({"listing": copy.to_dict(), "attributes": attributes,
              "search_coverage": coverage.to_dict(),
              # For the publish path (cluster B): the node and the property payload to send.
              "search_category": {k: choice.to_dict()[k] for k in
                                  ("status", "taxonomy_id", "path_names")},
              "etsy_properties": list(props.get("payload") or []),
              "search_certificate": {k: certificate[k] for k in
                                     ("verdict", "failed", "pending")},
              "classification": classification.to_dict() if classification else None})
    _persist_listing(ctx, slug, version, copy, coverage.share, i.get("release", ""),
                     fix_only=bool(i.get("fix_only")))
    # F-004: the hero is the one search dimension the draft cannot judge. Now that the copy
    # the listing-set certificate checks (the disclosure, the dimensions) is on file, the
    # certified image set is judged and the completed certificate written back with its
    # evidence -- the stored verdict reaches PASS on the merits or stays PENDING/REFUSED.
    hero_reading = _judge_search_hero(ctx, slug, version)
    # W4-DISCLOSEDQA (#61): with image_vision open, the frames this listing will upload (the
    # certified disclosed set + supplements) are described blind and filed bound to their
    # bytes; closed, nothing is called and publication reads them as unreviewed.
    try:
        from ..visual import exported_review

        if exported_review.applies(ctx.db, slug, version):
            got = exported_review.review(ctx.db, slug, version)
            ctx.audit("listing.exported_frame_review_ran", artifact=f"{slug}@{version}",
                      detail={k: got.get(k) for k in ("reviewed", "why", "not_clear", "reused")})
    except Exception as exc:  # noqa: BLE001 - an unmade review leaves the frames unreviewed
        ctx.audit("listing.exported_frame_review_ran", artifact=f"{slug}@{version}",
                  detail={"reviewed": False, "why": f"{type(exc).__name__}: {exc}"[:200]})
    # W4-SEO: the listing's Etsy search package (intents, title, 13 tags, attributes,
    # category, description, price context, seasonality, evidence, certificate, readiness)
    # is assembled from what this handler just stored and persisted as a durable record.
    # Recorded, never blocking: a package failure leaves the draft exactly as it is.
    try:
        from ..seo import packages as _packages

        i["search_package"] = _packages.record_from_release(ctx.db, slug, version)
    except Exception as exc:  # noqa: BLE001
        i["search_package"] = {"written": False,
                               "why": f"{type(exc).__name__}: {str(exc)[:200]}"}

    # #41 / C-47: the disclosure check reads the stored Listing row, so it runs here, after
    # the row exists -- run before it (as listing.draft did) it could only ever say
    # UNMEASURED. A missing owed disclosure is a finding on the draft and publication
    # re-checks it.
    from ..commerce.buyer_trust import listing_disclosure_finding

    disclosure = listing_disclosure_finding(ctx.db, slug=slug, version=version)
    ctx.audit("listing.disclosure_finding" if disclosure.get("finding")
              else "listing.disclosure_checked", artifact=f"{slug}@{version}",
              detail=disclosure)
    # C-69 / #40 / #54: the product's support knowledge (its FAQ, rendered from the one terms
    # decision plus this release's own facts) is produced here, where the PDF and the listing
    # both exist, and the three surfaces are checked against each other on the produced
    # artefacts. A divergence stops the chain before launch and halts publication.
    knowledge = _support_knowledge(ctx, slug, version, i, cir=cir, twin=twin,
                                   listing_text=copy.description)
    if knowledge.get("divergent"):
        return {"slug": slug, "version": version, "ok": False,
                "blocking": ["terms diverge across PDF, listing and FAQ"],
                "terms": knowledge["consistency"]}
    # #240: the catalogue reading, with this listing in it.
    from ..commerce import portfolio as portfolio_mod

    catalogue = portfolio_mod.diversification(ctx.db)
    ctx.audit("listing.query_portfolio", artifact=f"{slug}@{version}", detail={
        **portfolio_reading,
        "stuffing": portfolio_mod.stuffing(copy.title, copy.tags),
        "catalogue": {k: catalogue.get(k) for k in ("measurable", "listings",
                                                    "concentrated_on", "competing_pairs",
                                                    "stuffing", "required_facets_missing")}})
    if i.get("fix_only"):
        # W6 FIX-ONLY: a remediation rebuild ends at the listing. It never reaches
        # launch.plan, marketing.schedule or store.publish (FMBATCH1 F-1; reviews PORTFOLIO
        # f3bea437 F2, STOREFRONT d8b2754b F2).
        ctx.audit("chain.fix_only_stopped", artifact=f"{slug}@{version}",
                  detail={"stopped_before": "launch.plan", "rebuild": i.get("rebuild", "")})
    else:
        ctx.enqueue("growth", "launch.plan", i,
                    idempotency_key=chain_key("launch", slug, version, i.get("release", ""),
                                              i.get("rebuild", "")
                                              + (":evergreen" if evergreen else "")))
    return {"slug": slug, "version": version, "ok": True, "listing": copy.to_dict(),
            **({"stopped_before": "launch.plan"} if i.get("fix_only") else {}),
            "attributes": attributes, "search_coverage": coverage.to_dict(),
            "disclosures": disclosure, "query_portfolio": portfolio_reading,
            "search_hero": hero_reading,
            "search_package": i.get("search_package")}


def _judge_search_hero(ctx: JobContext, slug: str, version: str) -> dict:
    """Judge frame 1 on the certified listing set and complete the search certificate.

    The listing set is certified (or its valid certificate re-checked) under the same
    issuance conditions `release_gates.for_publish` uses -- not while the release is stale
    and not outside its launch window -- and `search.judge_hero` writes the completed
    certificate back: PASS only when every dimension passed on the merits. A failure to judge
    is recorded and leaves the stored verdict short of PASS; it never passes.
    """
    from ..commerce import search as search_mod
    from ..publish import release_gates as rg

    try:
        stale = rg.staleness(ctx.db, slug=slug)
        window = rg.window_decision(ctx.db, slug=slug, version=version)
        set_verdict = rg.listing_set(ctx.db, slug=slug, version=version,
                                     issue=not stale["blocks"]
                                     and window["may_launch_seasonally"])
        reading = search_mod.judge_hero(ctx.db, slug=slug, version=version,
                                        set_verdict=set_verdict)
    except Exception as exc:  # noqa: BLE001 - unjudged stays short of PASS
        reading = {"judged": False, "verdict": None,
                   "why": f"hero not judged: {type(exc).__name__}: {str(exc)[:200]}"}
    ctx.audit(search_mod.HERO_JUDGED_ACTION, artifact=f"{slug}@{version}",
              detail=json.loads(json.dumps(reading, default=str)))
    return {k: reading.get(k) for k in ("judged", "verdict", "why", "reasons")
            if k in reading}


# Query families whose phrases name the product rather than the file format, which is what
# a description's first sentence should carry (F-025).
_OPENING_FAMILIES = ("buyer_language", "motif", "object", "core", "seasonal", "family")


def _opening_phrases(tags: list[str], queries) -> list[str]:
    """Up to three of the chosen tags that name the product, in slot order (F-025)."""
    family = {q.phrase: q.family for q in queries}
    return [t for t in tags if family.get(t) in _OPENING_FAMILIES][:3]


def _persist_search_profile(ctx: JobContext, slug: str, version: str, *, copy, choice, props,
                            attributes: dict, coverage, tag_sources: list, certificate: dict,
                            tag_limitation: str, snapshot: dict | None) -> None:
    """The listing's search-truth reading, bound to the copy it was computed on (F-002, F-004).

    Written whether or not the draft was blocked: the query -> field matrix and the refusal
    reasons of a blocked draft are exactly what somebody needs to read. The fingerprint is
    of the copy passed here, which is the copy `_persist_listing` stores when the draft is
    not blocked, so `release_gates.search_gate` can tell an edited listing from this one.
    """
    from datetime import datetime, timezone

    from sqlalchemy import select

    from ..core.models import ListingSearchProfile
    from ..publish.release_gates import search_fingerprint

    payload = list(props.get("payload") or [])
    fingerprint = search_fingerprint(title=copy.title, description=copy.description,
                                     tags=copy.tags, taxonomy_id=choice.taxonomy_id,
                                     properties=payload)
    with ctx.db.session() as s:
        row = s.scalar(select(ListingSearchProfile).where(
            ListingSearchProfile.product_slug == slug,
            ListingSearchProfile.version == version))
        if row is None:
            row = ListingSearchProfile(product_slug=slug, version=version)
            s.add(row)
        row.snapshot_id = (snapshot or {}).get("id")
        row.category_status = choice.status
        row.taxonomy_id = choice.taxonomy_id
        row.taxonomy_path = list(choice.path_names)
        row.attributes = json.loads(json.dumps(attributes, default=str))
        row.properties = json.loads(json.dumps(payload, default=str))
        row.filters = json.loads(json.dumps({**(props.get("filters") or {}),
                                             "decisions": props.get("decisions") or []},
                                            default=str))
        row.coverage_matrix = json.loads(json.dumps(coverage.matrix, default=str))
        row.tag_provenance = list(tag_sources)
        row.tag_limitation = tag_limitation or ""
        row.verdict = certificate["verdict"]
        row.certificate = json.loads(json.dumps(certificate, default=str))
        row.fingerprint = fingerprint
        row.updated_at = datetime.now(timezone.utc)
        # F-010: rebuilt on the snapshot a drift incident names -> that incident resolves.
        from ..integrations import taxonomy_drift

        taxonomy_drift.resolve_if_current(s, slug, row.snapshot_id)


@handlers.register("listing.taxonomy_refresh")
def handle_taxonomy_refresh(ctx: JobContext) -> dict:
    """F-005: read Etsy's seller taxonomy into a snapshot, behind the etsy_api gate.

    A closed gate is an honest no-op: no client is built, no request is made, and the run
    says UNMEASURED with the reason. Every category then stays UNKNOWN and search
    certification refuses -- which is the truth about a company that has not read the tree.
    """
    from ..integrations import etsy_taxonomy

    got = etsy_taxonomy.refresh(ctx.db)
    summary = {k: got.get(k) for k in ("ran", "reading", "network_calls", "snapshot_id",
                                       "new_snapshot", "nodes", "pattern_subtree",
                                       "properties_read", "truncated", "why",
                                       "credential_refused", "status",
                                       "name_evidence", "property_candidates",
                                       "category_choices")}
    # W4-ETSYCOMM: a refused credential is a reported stand-aside, never a dead letter.
    summary["credential_refused"] = bool(got.get("credential_refused"))
    if got.get("etsy_error"):
        summary["etsy_error"] = got["etsy_error"]
    summary["gate_missing"] = (got.get("gate") or {}).get("missing", [])
    # F-010: a changed schema re-validates the listings it touches (taxonomy_drift).
    if got.get("ran") and got.get("new_snapshot") and got.get("snapshot_id") is not None:
        from ..integrations import taxonomy_drift

        try:
            drift = taxonomy_drift.after_refresh(ctx, snapshot_id=int(got["snapshot_id"]))
        except Exception as exc:  # noqa: BLE001 - an unjudged drift is UNKNOWN, never "none"
            drift = {"state": "UNKNOWN", "why": f"{type(exc).__name__}: {exc}"[:300]}
            ctx.audit(taxonomy_drift.ACTION, detail=drift)
        summary["drift"] = {k: drift.get(k) for k in ("state", "why", "first_snapshot",
                                                      "incidents_opened", "requeued",
                                                      "not_requeued", "requeue_enabled",
                                                      "held_for_owner") if k in drift}
    ctx.audit(etsy_taxonomy.REFRESHED_ACTION if got.get("ran")
              else "etsy.taxonomy_unmeasured", detail=summary)
    return summary


SUPPORT_KNOWLEDGE_ACTION = "support.knowledge_built"
TERMS_DIVERGENCE_SIGNATURE = "terms-divergence"


def support_faq(cir, twin, *, version: str) -> str:
    """This release's FAQ: the shop FAQ (terms rendered from one decision) plus its own facts."""
    from ..commerce import shop_package

    stitches = ", ".join(sorted(twin.stitch_types_used)) or "see the stitch key"
    yardage = "; ".join(f"{name} about {m * (1 - twin.yardage_tolerance):.0f}-"
                        f"{m * (1 + twin.yardage_tolerance):.0f} m"
                        for name, m in sorted(twin.yarn_metres_by_color.items()))
    product = [
        ("Which version of this pattern do I have?",
         f"This is version {version} of {cir.title}. Every question is answered against the "
         f"exact version you bought."),
        ("Which stitches do I need?", f"{stitches}. Every stitch is in the key."),
        ("How much yarn does it take?", yardage or "See the materials page of the pattern."),
        ("How hard is it?", f"{_difficulty(twin, cir)}."),
    ]
    return shop_package.faq_text() + "\n\n" + "\n\n".join(f"{q}\n{a}" for q, a in product)


def _support_knowledge(ctx: JobContext, slug: str, version: str, i: dict, *, cir, twin,
                       listing_text: str) -> dict:
    """Build and record the release's support knowledge; check #40 on the produced surfaces."""
    from ..commerce import terms as customer_terms
    from ..core.artifacts import ArtifactMissing
    from ..core.models import Incident
    from ..ops import artefacts as provenance
    from ..publish.pdf import extracted_text

    faq = support_faq(cir, twin, version=version)
    store = ArtifactStore(i.get("artifact_dir"))
    lineage = _lineage(ctx, validation_status="passed")
    stored = store.put(f"{slug}/{version}/support-faq.txt", faq.encode("utf-8"),
                       "text/plain", artefact_class="support_knowledge", lineage=lineage)
    key = provenance.release_key(slug, version)
    pdf_sha = (i.get("pdf_sha256_by_terminology") or {}).get("US") or i.get("pdf_sha256")
    pdf_text, pdf_status = None, "UNMEASURED: no PDF hash on this job"
    if pdf_sha:
        try:
            pdf_text = extracted_text(store.get(pdf_sha, db=ctx.db))
            pdf_status = "measured"
        except ArtifactMissing as exc:
            pdf_status = f"UNMEASURED: {exc}"[:200]
    consistency = (customer_terms.consistency(pdf_text, listing_text, faq)
                   if pdf_text is not None else None)
    divergent = bool(consistency and not consistency["consistent"])
    with ctx.db.session() as s:
        design = provenance.design_inputs(s, slug, version)
        parents = [f"listing_copy:{key}"]
        if pdf_sha:
            parents.append(f"pdf:{provenance.pdf_key(slug, version, 'US')}")
        provenance.record_lineage(
            s, artefact_class="support_knowledge", artefact_key=f"{key}#support",
            product_slug=slug, inputs=design, chain_version=CHAIN_VERSION,
            lineage=lineage.for_file(stored.sha256).under(*parents).validated(
                "blocked" if divergent else ("passed" if consistency else "unmeasured")))
        if divergent:
            sig = f"{TERMS_DIVERGENCE_SIGNATURE}:{slug}"
            if s.scalar(select_incident(Incident, sig)) is None:
                s.add(Incident(severity="P1", signature=sig, halts_publication=True,
                               summary=(f"customer-use terms diverge across the produced PDF, "
                                        f"listing and FAQ of {slug}@{version} (#40)"),
                               detail={"divergences": consistency["divergences"][:12]}))
    ctx.audit("terms.divergent" if divergent else SUPPORT_KNOWLEDGE_ACTION,
              artifact=f"{slug}@{version}",
              detail={"faq_sha256": stored.sha256, "faq_chars": len(faq),
                      "pdf": pdf_status,
                      "consistent": None if consistency is None else consistency["consistent"],
                      "divergences": (consistency or {}).get("divergences", [])[:12]})
    return {"faq_sha256": stored.sha256, "consistency": consistency, "divergent": divergent,
            "pdf": pdf_status}


def select_incident(Incident, signature: str):
    from sqlalchemy import select

    return select(Incident).where(Incident.signature == signature,
                                  Incident.resolved.is_(False))


FRAME_REVIEW_ACTION = "assets.frame_review"
# What each frame's role claims, in the closed vocabulary `visual.inspect.compare` checks.
# Every role `listing_assets.build_frames` emits has an entry (C-80 defect 6): a frame with
# no claim would be compared against nothing and pass by having nothing to fail, so a role
# missing here is recorded UNCLAIMED and blocks, never reviewed vacuously.
ROLE_CLAIMS: dict[str, dict] = {
    "hero": {"shows_finished_object": True},
    "whats_included": {"shows_text": True},
    # #61 "a size card must communicate scale clearly": a countable piece AND legible text
    # (the measured label and the named reference), read by a describer that never sees them.
    "size": {"shows_size_reference": True},
    "materials": {"shows_text": True},
    "pattern_preview": {"shows_text": True},
    "chart": {"shows_chart_preview": True},
    "collection": {"shows_text": True},
}


def _review_frames(ctx: JobContext, slug: str, version: str, frames, paths: dict,
                   shas: dict[int, str] | None = None, families=None, *, truth=(),
                   plan_findings=(), labels: dict[int, list[str]] | None = None) -> dict:
    from ..visual import frame_role
    from ..visual import inspect as inspection_mod
    from ..visual.gallery import gates_now

    # ASSET-VISION (19i3): open when any owner-activated vision route is usable.
    from ..visual.vision_route import vision_open as _vision_open

    vision_open = _vision_open(ctx.db)
    verdicts: dict[int, dict] = {}
    blocking: list[str] = []
    for frame in frames:
        claim = ROLE_CLAIMS.get(frame.role)
        if claim is None:
            verdicts[frame.position] = {"role": frame.role, "verdict": "unclaimed",
                                        "why": f"no claim is registered for role "
                                               f"{frame.role!r}; a frame compared against "
                                               f"nothing is not reviewed (#61)"}
            blocking.append(f"FRAME_REVIEW_UNCLAIMED: frame {frame.position} ({frame.role}) "
                            f"has no registered claim to be reviewed against")
            continue
        if not vision_open:
            verdicts[frame.position] = {"role": frame.role, "verdict": "unreviewed",
                                        "why": "image_vision gate closed: no model has "
                                               "been proven to look at a picture"}
            continue
        if frame.role == "hero":
            # F-027: the first image must clearly show what is sold. The hero's claim names
            # the product families the certified CIR makes; the describer never sees them.
            claim = {**claim, "identifies_as": list(families or ())}
        # D-W4-VISROLE: the frame's visual role comes from its plan (asset class + role),
        # never from the model. A photographic frame is asked every realism check; a chart,
        # diagram, infographic or disclosed twin drawing is described blind (no realism call)
        # and held to its role checks. Neither is exempt, and unanswered is never passed.
        visual_role = frame_role.classify(frame)
        role_checks = None
        try:
            if visual_role in frame_role.NON_PHOTO:
                got = inspection_mod.describe_image(paths[frame.position], db=ctx.db,
                                                    claim=claim)
                role_checks = frame_role.role_checks(
                    frame, slug=slug, visual_role=visual_role,
                    description=got.get("description") if got.get("described") else None,
                    truth_findings=truth, plan_findings=plan_findings,
                    labels=(labels or {}).get(frame.position))
                verdict = frame_role.verdict(
                    described=bool(got.get("described")),
                    semantic_problems=(got.get("semantic") or {}).get("problems") or [],
                    marks=inspection_mod.marks_found(got.get("description") or {}),
                    checks=role_checks)
                verdict["third_party_marks"] = inspection_mod.marks_found(
                    got.get("description") or {})
            else:
                got = inspection_mod.inspect_image(paths[frame.position], db=ctx.db,
                                                   claim=claim)
                verdict = inspection_mod.gate(got)
        except Exception as exc:  # noqa: BLE001 - a review that failed is unmade, not passed
            verdicts[frame.position] = {"role": frame.role, "visual_role": visual_role,
                                        "verdict": "unreviewed",
                                        "why": f"{type(exc).__name__}: {exc}"[:200]}
            continue
        # C-80 defect 6 (Codex P06): an unjudged verdict stays unjudged. Unmade checks are
        # not passed checks, whatever kind of frame they were not made on; the publish path
        # reads anything other than `clear` as not independently reviewed.
        verdicts[frame.position] = {"role": frame.role, "visual_role": visual_role,
                                    "verdict": verdict["verdict"],
                                    "why": verdict.get("why"),
                                    "role_checks": role_checks,
                                    "unmade": verdict.get("unmade"),
                                    "semantic": (got.get("semantic") or {}).get("problems"),
                                    # W4-B2CLOSE: production 7bbbe72 recorded a size card
                                    # `blocked` with no semantic problem and no way to tell
                                    # which of the other two reasons blocked it.
                                    "failed_realism": verdict.get("failed_realism") or [],
                                    "third_party_marks": verdict.get("third_party_marks")
                                    or [],
                                    # WS4 §3.3 check 11: who reviewed these exact bytes, so a
                                    # reviewer from the generator's own family is refused.
                                    "reviewer": {"provider": got.get("provider"),
                                                 "model": got.get("model")},
                                    "sha256": (shas or {}).get(frame.position)}
        if frame.role == "hero":
            # F-027 / F-031: identification needs a family to compare against, and the hero
            # must still read as that product at search-grid size. Either missing is
            # unjudged, which the publish path reads as not reviewed; a failure blocks.
            identity = inspection_mod.identification(got.get("description") or {}, families)
            try:
                grid = inspection_mod.identify_at_grid(paths[frame.position],
                                                       families=families, db=ctx.db)
            except Exception as exc:  # noqa: BLE001 - unmade, never passed
                grid = {"verdict": "unjudged", "why": f"{type(exc).__name__}: {exc}"[:200]}
            verdicts[frame.position]["identification"] = identity
            verdicts[frame.position]["grid"] = {k: grid.get(k) for k in
                                                ("verdict", "why", "grid_px", "clarity",
                                                 "problems", "families")}
            if grid.get("verdict") == "blocked":
                verdicts[frame.position]["verdict"] = "blocked"
                blocking.append(f"FRAME_REVIEW_HERO_NOT_IDENTIFIABLE: frame "
                                f"{frame.position} at grid size: {grid.get('why')}"[:400])
            elif verdict["verdict"] == "clear" and (identity["identified"] is not True
                                                    or grid.get("verdict") != "clear"):
                verdicts[frame.position]["verdict"] = "unjudged"
                verdicts[frame.position]["why"] = (
                    "the hero's product identification was not made: "
                    f"{identity['why']}; grid {grid.get('verdict')}: {grid.get('why')}")[:300]
        role_failed = verdict.get("failed_role_checks") or []
        if verdict["verdict"] == "blocked" and role_failed:
            blocking.append(f"FRAME_REVIEW_ROLE_CHECK_FAILED: frame {frame.position} "
                            f"({frame.role}, {visual_role}): "
                            f"{role_failed}: {verdict.get('why')}"[:400])
        if verdict["verdict"] == "blocked" and (
                not role_failed or (got.get("semantic") or {}).get("problems")
                or verdict.get("third_party_marks")):
            blocking.append(f"FRAME_REVIEW_BLOCKED: frame {frame.position} ({frame.role}) "
                            f"does not communicate what it claims: "
                            f"{(got.get('semantic') or {}).get('problems')}"[:400])
    ctx.audit(FRAME_REVIEW_ACTION, artifact=f"{slug}@{version}",
              detail={"vision_open": vision_open,
                      "frames": {str(k): v for k, v in verdicts.items()},
                      # the bytes this review was of (C-80 defect 7): the publish path
                      # accepts the review only for these exact stored frames
                      "frame_shas": {str(k): v for k, v in (shas or {}).items()},
                      "unreviewed": sorted(k for k, v in verdicts.items()
                                           if v["verdict"] == "unreviewed")})
    return {"verdicts": verdicts, "blocking": blocking, "vision_open": vision_open}


def frame_review_state(db, slug: str, version: str) -> dict:
    """The latest independent review of this release's frames, for the publish path.

    Reviewed only when the review judged a non-empty set of frames, every one is `clear`,
    and the review was of exactly the frame bytes now stored for the release (the sha set
    recorded with the review equals the stored frames' sha set). A review of an empty map,
    of different bytes, or with any frame unreviewed / unjudged / blocked is not a review
    of this release (C-80 defect 7, Codex P06).
    """
    from sqlalchemy import desc, select

    from ..core.models import AuditLog

    with db.session() as s:
        row = s.scalar(select(AuditLog).where(AuditLog.action == FRAME_REVIEW_ACTION,
                                              AuditLog.artifact == f"{slug}@{version}")
                       .order_by(desc(AuditLog.id)).limit(1))
        detail = dict(row.detail or {}) if row is not None else None
    if detail is None:
        return {"reviewed": False, "why": "no independent frame review is on record (#61)"}
    frames = detail.get("frames") or {}
    bad = {k: v.get("verdict") for k, v in frames.items() if v.get("verdict") != "clear"}
    if not frames:
        return {"reviewed": False, "not_clear": {}, "bound_to_stored_frames": False,
                "why": "the frame review on record judged no frames (#61): an empty review "
                       "is not a review"}
    reviewed_shas = {str(k): v for k, v in (detail.get("frame_shas") or {}).items()}
    stored_rows = _stored_frames(db, slug, version)
    photos = [f for f in stored_rows if f["asset_class"] == "PHYSICAL_PRODUCT_PHOTO"]
    if photos:
        # Review of 3928ba00 L2: a photo-led gallery. The owner-attested sample photograph is
        # not a frame this review renders or judges -- its authority is the deterministic
        # asset-truth review (`publish.photo_asset_review`), which approves the row only
        # when the attestation, hashes, order and claims all pass. `plan_upgrade` puts it
        # first and shifts every render one slot, so the review's position-keyed hashes
        # could never equal the stored map and #61 refused every photo-led listing for good.
        # Now: each photograph must be approved by its own review (a NOT-QUALIFYING one is
        # excluded from the uploaded set and is not counted), and the reviewed bytes must be
        # exactly the stored non-photo frames, in the same order. Tightens nothing else.
        return _photo_led_review_state(db, slug, version, stored_rows, reviewed_shas, bad)
    stored = {str(f["position"]): f["sha256"] for f in stored_rows}
    bound = bool(reviewed_shas) and bool(stored) and reviewed_shas == stored
    if not bound:
        why = ("the frame review on record is not bound to the frames now stored for this "
               "release (#61): " + ("it recorded no frame hashes" if not reviewed_shas else
                                    "no frames are stored" if not stored else
                                    "the stored frame bytes differ from the ones reviewed"))
        return {"reviewed": False, "not_clear": bad, "bound_to_stored_frames": False,
                "why": why}
    return {"reviewed": not bad, "not_clear": bad, "bound_to_stored_frames": True,
            "why": ("every stored frame was independently reviewed and communicates its claim"
                    if not bad else f"frames not independently cleared (#61): {bad}")}


def _photo_led_review_state(db, slug, version, stored_rows, reviewed_shas, bad) -> dict:
    """`frame_review_state` for a gallery holding a physical photograph (review of 3928ba00
    L2): renders are bound by bytes and order, photographs by their own approval."""
    from sqlalchemy import select

    from ..core.models import ListingAsset
    from ..publish.photo_asset_review import NOT_QUALIFYING, PHOTO_CLASS

    with db.session() as s:
        photo_rows = [(r.position, bool(r.approved), list(r.blocked_reasons or []))
                      for r in s.scalars(select(ListingAsset).where(
                          ListingAsset.product_slug == slug, ListingAsset.version == version,
                          ListingAsset.asset_class == PHOTO_CLASS))]
    excluded = {p for p, _ok, reasons in photo_rows
                if any(str(r).startswith(NOT_QUALIFYING) for r in reasons)}
    pending = sorted(p for p, ok, _r in photo_rows if not ok and p not in excluded)
    led = [p for p, ok, _r in photo_rows if ok]
    renders = [f["sha256"] for f in sorted(stored_rows, key=lambda f: f["position"])
               if f["asset_class"] != PHOTO_CLASS]
    try:
        reviewed = [v for _k, v in sorted(reviewed_shas.items(), key=lambda kv: int(kv[0]))]
    except ValueError:
        reviewed = None
    bound = bool(reviewed) and bool(renders) and reviewed == renders
    base = {"photo_led": True, "photo_frames_approved": sorted(led),
            "photo_frames_awaiting": pending, "photo_frames_excluded": sorted(excluded)}
    if not bound:
        why = ("the frame review on record is not bound to the frames now stored for this "
               "release (#61): " + ("it recorded no frame hashes" if not reviewed_shas else
                                    "no rendered frames are stored" if not renders else
                                    "the stored rendered frames (around the physical "
                                    "photograph) differ from the ones reviewed"))
        return {"reviewed": False, "not_clear": bad, "bound_to_stored_frames": False,
                "why": why, **base}
    if pending:
        return {"reviewed": False, "not_clear": bad, "bound_to_stored_frames": True,
                "why": (f"physical photograph frame(s) at {pending} await the deterministic "
                        f"asset-truth review (#61): a photo frame is cleared only by its own "
                        f"approval"), **base}
    return {"reviewed": not bad, "not_clear": bad, "bound_to_stored_frames": True,
            "why": ("every rendered frame was independently reviewed and every uploaded "
                    "physical photograph frame was approved by the asset-truth review"
                    if not bad
                    else f"frames not independently cleared (#61): {bad}"), **base}


def _stored_frames(db, slug: str, version: str) -> list[dict]:
    """The listing frames `assets.build` filed for this release, when the job carries none."""
    from sqlalchemy import select

    with db.session() as s:
        return [{"position": r.position, "role": r.role, "asset_class": r.asset_class,
                 "sha256": r.sha256}
                for r in s.scalars(select(ListingAsset).where(
                    ListingAsset.product_slug == slug, ListingAsset.version == version)
                    .order_by(ListingAsset.position))]


def _diversify_tags(db, slug: str, queries, tags: list[str]) -> tuple[list[str], dict]:
    """#240 applied: spend fewer slots on phrases other listings of ours already spend on.

    Re-chooses from the queries no other listing's tags already use, then tops up from the
    original choice so the listing never loses a slot. Kept only when it shares fewer
    phrases than the original; otherwise the original stands and the reading says so.
    """
    from sqlalchemy import select

    from ..core.models import Listing

    with db.session() as s:
        others = {t.lower() for r in s.scalars(select(Listing).where(
            Listing.product_slug != slug)) for t in (r.tags or [])}
    shared_before = sorted(t for t in tags if t.lower() in others)
    reading = {"other_listing_tags": len(others), "shared_before": shared_before}
    if not others or not shared_before:
        return tags, {**reading, "shared_after": shared_before, "changed": False,
                      "why": ("no other listing's tags to diverge from" if not others
                              else "no tag is shared with another listing")}
    fresh = [q for q in queries if q.phrase.lower() not in others]
    diversified = search_mod.choose_tags(fresh)
    diversified = [t for t in diversified if t.lower() not in others]
    # D1 (catalogue unblock): the top-up compared strings, so "coaster crochet" from the
    # original set came back beside "crochet coaster" from the fresh one -- the same search,
    # which the F-013 gate then (correctly) blocked. A top-up tag must be semantically new.
    for t in tags:
        if len(diversified) >= len(tags):
            break
        if t not in diversified and not search_mod.is_semantic_repeat(t, diversified):
            diversified.append(t)
    shared_after = sorted(t for t in diversified if t.lower() in others)
    if len(shared_after) < len(shared_before) and len(diversified) >= len(tags):
        return diversified, {**reading, "shared_after": shared_after, "changed": True,
                             "why": (f"{len(shared_before) - len(shared_after)} slot(s) moved "
                                     f"off phrases another listing already competes for")}
    return tags, {**reading, "shared_after": shared_before, "changed": False,
                  "why": "no reachable alternative phrase; the original tags stand"}


ATTRIBUTION_KIND = "attribution.stats"


def _drop_vanity_tags(db, queries, tags: list[str]) -> tuple[list[str], dict]:
    """Swap tags the latest ingested Stats export shows as vanity terms (#237)."""
    from sqlalchemy import desc, select

    from ..core.models import OperatingReading

    with db.session() as s:
        row = s.scalar(select(OperatingReading).where(OperatingReading.kind == ATTRIBUTION_KIND)
                       .order_by(desc(OperatingReading.at), desc(OperatingReading.id)).limit(1))
        stats = dict(row.payload or {}) if row is not None else None
    if not stats:
        return tags, {"status": "UNMEASURED",
                      "why": "no Etsy Stats export has been ingested (/api/attribution/stats)"}
    vanity = {t.lower() for t in (stats.get("joined") or {}).get("vanity_terms") or []}
    earning = [t["term"] for t in (stats.get("joined") or {}).get("terms") or []
               if (t.get("contribution_per_visit_cad") or t.get("revenue_per_visit_cad"))]
    dropped = [t for t in tags if t.lower() in vanity]
    if not dropped:
        return tags, {"status": "measured", "vanity_dropped": [], "earning_terms": earning[:10],
                      "export": stats.get("period_key")}
    kept = [t for t in tags if t.lower() not in vanity]
    # #24: a freed slot goes first to a term the export shows earning per visit, and only then
    # to a phrase nothing has measured yet -- contribution economics, not impressions.
    refilled_from_earning = []
    for phrase in list(earning) + [q.phrase for q in queries]:
        if len(kept) >= len(tags):
            break
        if (phrase.lower() not in vanity and phrase.lower() not in {k.lower() for k in kept}
                and len(phrase) <= 20 and not search_mod.is_semantic_repeat(phrase, kept)):
            kept.append(phrase)
            if phrase in earning:
                refilled_from_earning.append(phrase)
    return kept, {"status": "measured", "vanity_dropped": dropped, "earning_terms": earning[:10],
                  "refilled_from_earning": refilled_from_earning,
                  "export": stats.get("period_key"),
                  "why": (f"{len(dropped)} tag(s) were shown and never sold in the owner's "
                          f"Stats export; their slots went to terms that earned per visit "
                          f"first, then to unproven phrases")}


def _quote_screen(db, text: str) -> tuple[list[str], dict]:
    """#139: screen customer-facing copy against every protected token the radar declared.

    Routed by `culture.rights.route` with the basis recorded on the signal, and checked by
    `rights.check_direct_use` -- a protected phrase reaching copy through the original lane
    is refused. With no declared tokens the screen ran and found nothing to look for, which
    is reported as such rather than as clearance.
    """
    from sqlalchemy import select

    from ..core.models import CultureSignal
    from ..culture import rights

    with db.session() as s:
        signals = [(r.key, list(r.protected_tokens or []), r.basis)
                   for r in s.scalars(select(CultureSignal))]
    problems: list[str] = []
    screened, quote_classes = 0, {rights.DIALOGUE, rights.LYRIC, rights.SLOGAN}
    quotes = 0
    for key, raw_tokens, raw_basis in signals:
        tokens = []
        for t in raw_tokens:
            try:
                tokens.append(rights.ProtectedToken(text=str(t.get("text") or ""),
                                                    asset_class=str(t.get("asset_class") or ""),
                                                    source=str(t.get("source") or "")))
            except rights.RightsRefused as exc:
                problems.append(f"RIGHTS_UNREADABLE_TOKEN: signal {key}: {exc}"[:300])
        if not tokens:
            continue
        screened += len(tokens)
        quotes += sum(1 for t in tokens if t.asset_class in quote_classes)
        basis = None
        if raw_basis:
            try:
                basis = rights.Basis(**{k: raw_basis[k] for k in (
                    "kind", "evidence", "recorded_by", "recorded_on", "scope")
                    if k in raw_basis})
            except TypeError:
                basis = None
        routing = rights.route(tokens, basis=basis)
        try:
            rights.check_direct_use(routing, product_or_copy=text)
        except rights.RightsRefused as exc:
            problems.append(f"RIGHTS_DIRECT_USE: signal {key}: {exc}"[:400])
    return problems, {"signals": len(signals), "tokens_screened": screened,
                      "quote_catchphrase_tokens": quotes, "refused": len(problems),
                      "note": ("no protected token has been declared by the radar, so the "
                               "screen had nothing to look for" if not screened else "")}


# ---- swarm stewardship and experiment registration -------------------------------------
#
# Thin handlers over `swarm.orchestrate` and `growth.experiments`, placed beside the listing
# stage because the experiment pack is what a drafted listing launches with. All GREEN: they
# read the database, write recommendations and records, reassign only pending work to agents
# that already hold the permission, and enqueue only non-spending GREEN work.


@handlers.register("swarm.review")
def handle_swarm_review(ctx: JobContext) -> dict:
    """#174: every agent's quality metric, read from job outcomes, against its retirement
    condition. Recommends; never disables."""
    from ..swarm.orchestrate import agent_quality

    out = agent_quality(ctx.db)
    ctx.audit("swarm.agent_review", detail={
        "retire": out["retire"], "merge": out["merge"], "watch": out["watch"],
        "unmeasured": len(out["unmeasured"]), "agents": len(out["agents"])})
    return out


@handlers.register("swarm.allocate")
def handle_swarm_allocate(ctx: JobContext) -> dict:
    """#175: fan-out per lane, bounded by `work_that_fits`, recorded and then acted on by
    the idle backlog. Raises no ceiling and spends nothing."""
    from ..swarm.orchestrate import allocate

    out = allocate(ctx.db)
    ctx.audit("swarm.allocation", detail={k: v for k, v in out.items() if k != "lanes"})
    return {k: v for k, v in out.items() if k != "lanes"}


@handlers.register("swarm.orphans")
def handle_swarm_orphans(ctx: JobContext) -> dict:
    """#176: work items from jobs, incidents and improvements; unowned work is reassigned
    or raised as an incident with its evidence."""
    from ..swarm.orchestrate import resolve_orphans

    out = resolve_orphans(ctx.db)
    for moved in out["reassigned"]:
        ctx.audit("swarm.reassigned", artifact=f"job:{moved['ref']}", detail=moved)
    ctx.audit("swarm.orphans", detail={
        "work_items": out["work_items"], "orphans": len(out["orphans"]),
        "reassigned": len(out["reassigned"]),
        "incident_owners_assigned": len(out["incident_owners_assigned"]),
        "surfaced": len(out["surfaced_as_incident"])})
    return out


@handlers.register("swarm.backlog")
def handle_swarm_backlog(ctx: JobContext) -> dict:
    """#186: when the queue is idle, enqueue the highest-value standing items the latest
    allocation allows. Idempotent per window, bounded, GREEN-only, non-spending."""
    from ..swarm.orchestrate import feed_idle

    out = feed_idle(ctx.db, ctx.queue)
    ctx.audit("swarm.backlog", detail={"idle": out["idle"],
                                       "enqueued": [e["job_type"] for e in out["enqueued"]],
                                       "skipped": len(out.get("skipped", []))})
    return out


@handlers.register("growth.experiments")
def handle_growth_experiments(ctx: JobContext) -> dict:
    """#241, #265: every drafted listing launches with a persisted, pre-registered pack.

    With `slug` and `price_cad` in the inputs it registers that product; without, it
    registers every drafted listing that has none. Registration is write-once, so re-running
    is free and cannot move a threshold after the fact.
    """
    from sqlalchemy import select

    from ..core.models import Listing
    from ..growth.experiments import register_launch

    i = dict(ctx.job.inputs or {})
    if i.get("slug"):
        targets = [(i["slug"], float(i.get("price_cad") or 0.0))]
    else:
        with ctx.db.session() as s:
            targets = sorted({(r.product_slug, float(r.price_cad or 0.0))
                              for r in s.scalars(select(Listing))})
    results = [register_launch(ctx.db, product=slug, price_cad=price)
               for slug, price in targets]
    created = sum(r["created"] for r in results)
    ctx.audit("growth.experiments_registered", detail={
        "products": len(results), "created": created,
        "killed": [k for r in results for k in r["killed"]],
        "gated": sum(len(r["gated"]) for r in results)})
    return {"products": len(results), "created": created, "results": results}

def _lineage(ctx: JobContext, **overrides):
    """Who is making this artefact, from the job that is making it (#171).

    The agent, the job, the running commit and the phase are all known at the moment of the
    write, and nowhere else afterwards: the production estate had 275 artefacts whose maker
    could not be named because nothing wrote it down at the time.
    """
    from ..ops import artefacts as provenance

    fields = dict(created_by=ctx.job.agent, job_id=ctx.job.id,
                  publication_authority=ctx.phase.value if ctx.phase else "shadow")
    fields.update(overrides)
    return provenance.Lineage(**fields)


def _content_hash(*parts: str) -> str:
    return hashlib.sha256("\x1f".join(p or "" for p in parts).encode()).hexdigest()


LIVE_STATES = ("published", "published_manually", "active")


def without_fix_only(inputs: dict | None) -> dict:
    """A copy of a previous chain job's inputs or outputs with the W6 FIX-ONLY bound removed.

    Every path that re-drives the chain from a stored job (plan-drift re-price, targeted
    rebuild, launch review, taxonomy-drift re-queue) uses this, so a remediation's bound never
    leaks into an ordinary rebuild (reviews 6cbc08e6 F1, 9e8665c3 N1)."""
    # Review afd98e88 B-LOW-1: `candidate_only` marks a live remediation's candidate payload;
    # an ordinary re-drive never inherits it either.
    return {k: v for k, v in dict(inputs or {}).items()
            if k not in ("fix_only", "candidate_only")}


def _fix_only_candidate(ctx: JobContext, slug: str, version: str, *, copy, choice, props,
                        attributes, blocking: list) -> dict | None:
    """W6 FIX-ONLY (review 6cbc08e6 F2-F4): a remediation changes only an existing DRAFT.

    When the release's listing row is live, or exists in any state other than `draft` (for
    example `withdrawn` after a refused certification), nothing is persisted: not the row,
    not the search profile (so F-294 and taxonomy-drift incidents are untouched), not the
    search package, not the FAQ. The full candidate is audited (`listing.fix_candidate`)
    and, for a live listing, the owner card names that audit. Returns the stage result, or
    None when the row is a draft (or absent) and the rebuild may refresh it."""
    from sqlalchemy import select

    from ..core.models import Listing

    with ctx.db.session() as s:
        row = s.scalar(select(Listing).where(Listing.product_slug == slug,
                                             Listing.version == version))
        if row is None or (row.state == "draft" and not _is_live(row)):
            return None
        live, state, etsy = _is_live(row), row.state, row.etsy_listing_id
    candidate = {"title": copy.title, "tags": list(copy.tags), "description": copy.description,
                 "taxonomy": choice.to_dict() if hasattr(choice, "to_dict") else choice,
                 "properties": list((props or {}).get("payload") or []),
                 "attributes": attributes}
    if blocking is None:
        raise TypeError("_fix_only_candidate needs the gate's blocking list (review a5781649 R2)")
    import hashlib
    import json as _json

    rejected = [str(b) for b in blocking]
    # Review a5781649 R1: the owner card names one exact candidate, never "the newest audit",
    # so a later run's refused candidate can never be mistaken for the one the card offers.
    candidate_sha = hashlib.sha256(_json.dumps(candidate, sort_keys=True, default=str)
                                   .encode()).hexdigest()[:16]
    ctx.audit("listing.fix_candidate", artifact=f"{slug}@{version}", detail={
        "live": live, "state": state, "etsy_listing_id": etsy, "applied": False,
        "candidate": candidate, "candidate_sha": candidate_sha, "rejected": rejected[:20]})
    key = f"listing.live_update:{slug}@{version}"[:200]
    if rejected:
        # Review 9e8665c3 N2: a candidate the gates refuse is never put to the owner. Review
        # a5781649 R1: an open card from an earlier run is WITHDRAWN, not left standing. The
        # refused copy may be byte-identical to the one the card offers (the gates, not the
        # copy, changed), so no earlier candidate is offered once a newer run is refused; the
        # next passing run raises a fresh card naming its own candidate.
        from sqlalchemy import select as _select

        from ..core.models import OwnerAction
        from ..ops import owner_queue

        with ctx.db.session() as s:
            for card in s.scalars(_select(OwnerAction).where(
                    OwnerAction.requirement_key == key,
                    OwnerAction.done == False)):  # noqa: E712
                owner_queue.close(card, owner_queue.WITHDRAWN,
                                  f"a newer fix-only candidate {candidate_sha} was refused by "
                                  f"the listing gates ({'; '.join(rejected[:3])[:300]}); no "
                                  f"candidate is offered until one passes")
        ctx.audit("chain.fix_only_stopped", artifact=f"{slug}@{version}",
                  detail={"stopped_before": "listing persistence", "live": live,
                          "state": state, "candidate_sha": candidate_sha,
                          "rejected": rejected[:5]})
        return {"slug": slug, "version": version, "ok": False, "candidate_only": True,
                "live": live, "state": state, "blocking": rejected,
                "candidate_sha": candidate_sha}
    if live:
        from ..ops import owner_queue

        with ctx.db.session() as s:
            owner_queue.ensure(
                s, key,
                action=(f"Compare the rebuilt listing copy for {slug}@{version} with the live "
                        f"Etsy listing {etsy or '(manual)'}: the full candidate (title, tags, "
                        f"description, taxonomy, properties) is the audit "
                        f"'listing.fix_candidate' for {slug}@{version} with candidate_sha "
                        f"{candidate_sha} in the Command Center (only that one; it passed the "
                        f"listing gates). If it is better, apply it in Shop Manager; the system "
                        f"never edits a live listing."),
                reason=("a remediation found this live listing's search copy weak and rebuilt "
                        "a candidate; live listings are never changed autonomously"),
                max_cost_cad=0.0, minutes=10,
                consequence_of_delay="the live listing keeps its current copy")
    ctx.audit("chain.fix_only_stopped", artifact=f"{slug}@{version}",
              detail={"stopped_before": "listing persistence", "live": live, "state": state})
    return {"slug": slug, "version": version, "ok": True, "candidate_only": True,
            "live": live, "state": state, "stopped_before": "launch.plan",
            "candidate_sha": candidate_sha}


def _is_live(row) -> bool:
    return bool(getattr(row, "etsy_listing_id", "")) or str(row.state or "") in LIVE_STATES


def _persist_listing(ctx: JobContext, slug: str, version: str, copy, share: float,
                     release: str = "", *, fix_only: bool = False) -> None:
    """Drafted, never published. Shadow mode holds the whole shop ready rather than open.

    W6 FIX-ONLY (reviews PORTFOLIO f3bea437 F1/F3, STOREFRONT d8b2754b F1): a remediation
    rebuild never changes a LIVE listing's local row -- its state, price or copy -- because
    nothing would carry the change to Etsy and the local row would then misdescribe what
    buyers see. It records the candidate copy and asks the owner to apply it. On a draft it
    refreshes the copy but keeps the existing price (no stale-input revert)."""
    from sqlalchemy import select

    from ..core.models import Listing
    from ..ops import artefacts as provenance

    with ctx.db.session() as s:
        row = s.scalar(select(Listing).where(Listing.product_slug == slug,
                                             Listing.version == version))
        if fix_only and row is not None and _is_live(row):
            ctx.audit("listing.fix_candidate", artifact=f"{slug}@{version}", detail={
                "live": True, "etsy_listing_id": row.etsy_listing_id, "state": row.state,
                "candidate": {"title": copy.title, "tags": list(copy.tags),
                              "description_chars": len(copy.description or "")},
                "applied": False})
            from ..ops import owner_queue

            owner_queue.ensure(
                s, f"listing.live_update:{slug}@{version}"[:200],
                action=(f"Review the rebuilt listing copy for {slug}@{version} (audit "
                        f"listing.fix_candidate) and, if it is better, update the live Etsy "
                        f"listing by hand; the system does not edit live listings."),
                reason=("a remediation found this live listing's search copy weak and "
                        "rebuilt a candidate; live listings are never changed autonomously"),
                max_cost_cad=0.0, minutes=10,
                consequence_of_delay="the live listing keeps its current copy")
            return
        keep_price = row.price_cad if (fix_only and row is not None) else None
        if row is None:
            row = Listing(product_slug=slug, version=version)
            s.add(row)
        row.title = copy.title
        row.description = copy.description
        row.tags = list(copy.tags)
        row.price_cad = copy.price_cad if keep_price is None else keep_price
        row.seo_score = share
        row.state = "draft"
        row.chain_version = CHAIN_VERSION
        row.release_hash = release or ""
        s.flush()

        # Three derived artefacts live on this one row -- the words, the tags and the price
        # -- and each is recorded against the stored release so a redesign under the same
        # slug turns all three stale rather than leaving a current-looking listing (#171).
        key = provenance.release_key(slug, version)
        design = provenance.design_inputs(s, slug, version)
        lineage = _lineage(ctx, validation_status="passed")
        certificate_ref = f"certificate:{key}"
        provenance.record_lineage(
            s, artefact_class="listing_copy", artefact_key=key, product_slug=slug,
            inputs=design, chain_version=CHAIN_VERSION,
            lineage=lineage.for_file(_content_hash(copy.title, copy.description))
                           .under(certificate_ref))
        provenance.record_lineage(
            s, artefact_class="seo", artefact_key=key, product_slug=slug,
            inputs=design, chain_version=CHAIN_VERSION,
            lineage=lineage.for_file(_content_hash(copy.title, *sorted(copy.tags)))
                           .under(f"listing_copy:{key}"))
        if (copy.price_cad or 0) > 0:
            provenance.record_lineage(
                s, artefact_class="pricing", artefact_key=key, product_slug=slug,
                inputs=design, chain_version=CHAIN_VERSION,
                lineage=lineage.under(certificate_ref))


def _enqueue_listing_package(ctx: JobContext, i: dict, slug: str) -> None:
    """W5-A9 (P0-PACKAGE-EVENT): the owner-review listing package of this release, now.

    `launch.plan` is the last stage that writes what the package reads (the listing-set
    renders `release_gates.for_publish` verifies), so every exit of it -- launched, held or
    withheld -- asks for this one release's package instead of leaving it to the six-hourly
    sweep. Keyed like every other chain stage (release and rebuild token, plus the evergreen
    pivot, which re-runs this stage with new copy), so a re-delivered event is a duplicate key.
    The package itself is idempotent per `slug@version` and fingerprint, so the sweep running
    after it writes nothing new. Internal writes only; it never publishes.
    """
    token = i.get("rebuild", "") + (":evergreen" if i.get("positioning") == "evergreen" else "")
    try:
        ctx.enqueue("listing", "listing.package", {"slug": slug, "version": i["version"],
                                                   "release": i.get("release", "")},
                    idempotency_key=chain_key("package", slug, i["version"],
                                              i.get("release", ""), token))
    except Exception as exc:  # noqa: BLE001 - the sweep remains the safety net
        ctx.audit("listing.package_event_failed", artifact=f"{slug}@{i['version']}",
                  detail={"error": f"{type(exc).__name__}: {str(exc)[:300]}"})
    # ENG-SALE-PIPELINE (D-OWNER-SALE-PIPELINE): the launch decision is what selects a
    # release for sale, so its exit starts the sale chain's admission (a few minutes later,
    # once this launch.plan job is DONE and readable). Idempotent per release.
    if i.get("release") and not i.get("fix_only"):
        try:
            from ..publish import sale_pipeline as SPL
            from .sale_pipeline_ops import admission_follow

            SPL.start(admission_follow(ctx), slug=slug, version=i["version"],
                      release=i["release"])
        except Exception as exc:  # noqa: BLE001 - the hourly sweep is the safety net
            ctx.audit("sale.pipeline_event_failed", artifact=f"{slug}@{i['version']}",
                      detail={"error": f"{type(exc).__name__}: {str(exc)[:300]}"})


@handlers.register("launch.plan")
def handle_launch_plan(ctx: JobContext) -> dict:
    i = dict(ctx.job.inputs)
    slug = i["slug"]
    if i.get("fix_only"):
        # Backstop: a fix-only chain is never launched or published, whoever enqueued it.
        ctx.audit("launch.fix_only_refused", artifact=f"{slug}@{i.get('version')}",
                  detail={"rebuild": i.get("rebuild", "")})
        return {"slug": slug, "refused": True, "why": "fix_only chains are never launched"}
    seed = _seed_for(slug, ctx.db)
    today = (date.fromisoformat(i["as_of"]) if i.get("as_of") else date.today())

    window = None
    if seed and seed.season:
        base = _event(seed.season)
        if base is not None:
            from ..radar.market import SeasonalEvent

            scoped = SeasonalEvent(base.name, base.event_date, seed.maker_hours,
                                   base.gift_lead_days)
            window = shopping_window(scoped)

    plan = launch_mod.plan_launch(slug, today=today, window=window,
                                  build_lead_days=seed.build_lead_days if seed else 7)
    ctx.audit("launch.planned", artifact=slug, detail={
        "launch_on": plan.launch_on.isoformat(), "compressed": plan.compressed,
        "warnings": plan.warnings[:3]})

    i["launch"] = plan.to_dict()

    # #297: finished engineering is not a reason to launch under a seasonal premise the
    # customer can no longer meet. The same decision the seasonal sentinel audits, enforced
    # here: a missed window neither schedules seasonal marketing nor queues publication, and
    # the decision (pivot / simplify / hold) is recorded with its reason.
    from ..publish.release_gates import window_decision

    decision = window_decision(ctx.db, slug=slug, version=i["version"], today=today,
                               positioning=i.get("positioning"))
    i["window_decision"] = decision
    if not decision["may_launch_seasonally"]:
        ctx.audit("launch.held", artifact=f"{slug}@{i['version']}", detail=decision)
        # #297: when the decision is a pivot, carry it out -- the copy is rewritten as
        # evergreen, which comes back here with the pivot applied -- rather than leaving the
        # product held with the recommendation written down and nobody acting on it.
        from ..seasonal import leadtime as _lt

        if decision.get("action") == _lt.PIVOT_EVERGREEN and not decision.get("pivot_applied"):
            ctx.enqueue("listing", "listing.seo", {**i, "positioning": "evergreen"},
                        idempotency_key=chain_key("seo", slug, i["version"],
                                                  i.get("release", ""),
                                                  i.get("rebuild", "") + ":evergreen"))
            ctx.audit("launch.pivot_queued", artifact=f"{slug}@{i['version']}",
                      detail={"why": decision.get("why"), "occasion": decision.get("occasion")})
        _enqueue_listing_package(ctx, i, slug)
        out = plan.to_dict()
        out.update({"held": True, "window_decision": decision})
        return out

    # #66: the listing set as a shopper meets it, rendered in its four contexts and the
    # renders stored, here -- the QA stage -- so store.publish can verify them without
    # writing storage ahead of its Shadow Mode refusal.
    from ..publish.release_gates import listing_set as _listing_set_qa

    try:
        qa = _listing_set_qa(ctx.db, slug=slug, version=i["version"], issue=False,
                             store_root=i.get("artifact_dir"), store_renders=True)
        ctx.audit("listing.mobile_qa", artifact=f"{slug}@{i['version']}",
                  detail={"mobile": qa.get("mobile"), "blocks_release": qa["blocks_release"],
                          "reasons": qa["reasons"][:5]})
    except Exception as e:  # noqa: BLE001 - QA that crashed is unrendered, and publish says so
        ctx.audit("listing.mobile_qa", artifact=f"{slug}@{i['version']}",
                  detail={"error": f"{type(e).__name__}: {str(e)[:300]}"})

    # F-003: ranking readiness, read after the QA above so the click dimension sees this
    # release's listing-set reading. Five independent dimensions, each MEASURED or UNMEASURED,
    # recorded with the plan and never blended into one score.
    from ..commerce import ranking_readiness

    try:
        ranking = ranking_readiness.profile(ctx.db, slug, i["version"])
        ranking_summary = ranking_readiness.summary(ranking)
        ctx.audit("launch.ranking_readiness", artifact=f"{slug}@{i['version']}",
                  detail={"dimensions": ranking_summary,
                          "unmeasured": ranking["unmeasured"], "failing": ranking["failing"],
                          "search_certificate": ranking["search_certificate"]["verdict"]})
    except Exception as e:  # noqa: BLE001 - an unread profile is unmeasured, and says so
        ranking_summary = {d: "UNMEASURED" for d in ranking_readiness.DIMENSIONS}
        ctx.audit("launch.ranking_readiness", artifact=f"{slug}@{i['version']}",
                  detail={"error": f"{type(e).__name__}: {str(e)[:300]}"})

    # #241: every launch ships with its pre-registered experiment pack (hero variants, title
    # and tag strategy, confounder log), registered here at launch, write-once. The
    # growth.experiments cadence remains the backstop for anything launched before this.
    from ..growth.experiments import register_at_launch

    try:
        registered = register_at_launch(ctx.db, product=slug)
        ctx.audit("growth.experiments_registered", artifact=f"{slug}@{i['version']}",
                  detail={"created": registered.get("created"),
                          "experiments": [e.get("key") for e in
                                          registered.get("experiments", [])][:12]})
    except Exception as e:  # noqa: BLE001 - a pack that failed to register is audited, not silent
        ctx.audit("growth.experiments_unregistered", artifact=f"{slug}@{i['version']}",
                  detail={"error": f"{type(e).__name__}: {str(e)[:300]}"})

    # C-69 (#171): the release bundle -- everything this release ships together -- recorded
    # as its own derived artefact, over the rows of its members, so a CIR change invalidates
    # the bundle as a whole and not only its parts.
    _record_release_bundle(ctx, slug, i["version"])

    # #163 / #169 (C-69): the teardown QA again, now that the product's artefacts exist -- the
    # advantages its support knowledge evidences are compared with the purchased benchmarks
    # and its delight mechanisms are measured from its files. A parity-only product is
    # withheld here exactly as at certification: no content, no publication.
    from ..teardown import lab as teardown_lab
    from .pipeline import _mark_withheld

    seed_ = _seed_for(slug, ctx.db)
    qa_ = teardown_lab.product_qa(ctx.db, slug,
                                  product_class=(seed_.category if seed_ else ""))
    if qa_.get("blocks_release"):
        reason = "teardown QA (#163): " + str(qa_["unique_value"].get("reason", ""))[:300]
        _mark_withheld(ctx, _load_cir(ctx, slug, i["version"]), reason)
        ctx.audit("gate.release_withheld", artifact=f"{slug}@{i['version']}",
                  detail={"reason": reason, "stage": "launch.plan"})
        _enqueue_listing_package(ctx, i, slug)
        out = plan.to_dict()
        out.update({"withheld": reason, "window_decision": decision})
        return out

    publish_inputs = {"slug": slug, "version": i["version"]}
    for carried in ("as_of", "positioning"):
        if i.get(carried):
            publish_inputs[carried] = i[carried]
    ctx.enqueue("growth", "marketing.schedule", i,
                idempotency_key=chain_key("content", slug, i["version"],
                                          i.get("release", ""), i.get("rebuild", "")))
    ctx.enqueue("store_operator", "store.publish", publish_inputs,
                idempotency_key=chain_key("publish", slug, i["version"],
                                          i.get("release", ""), i.get("rebuild", "")))
    _enqueue_listing_package(ctx, i, slug)
    out = plan.to_dict()
    out["window_decision"] = decision
    out["ranking_readiness"] = ranking_summary
    return out


BUNDLE_MEMBER_CLASSES = ("certificate", "pdf", "chart", "visual_truth", "listing_copy", "seo",
                         "pricing", "support_knowledge")


def _record_release_bundle(ctx: JobContext, slug: str, version: str) -> dict | None:
    from sqlalchemy import select

    from ..core.models import ArtefactProvenance
    from ..ops import artefacts as provenance

    key = provenance.release_key(slug, version)
    with ctx.db.session() as s:
        members = sorted(
            (r.artefact_class, r.artefact_key, r.sha256 or provenance.fingerprint(r.inputs))
            for r in s.scalars(select(ArtefactProvenance).where(
                ArtefactProvenance.product_slug == slug,
                ArtefactProvenance.artefact_class.in_(BUNDLE_MEMBER_CLASSES)))
            if r.artefact_key == key or r.artefact_key.startswith(key + "#"))
        if not members:
            return None
        design = provenance.design_inputs(s, slug, version)
        manifest = provenance.fingerprint([list(m) for m in members])
        provenance.record_lineage(
            s, artefact_class="release_bundle", artefact_key=f"{key}#bundle",
            product_slug=slug, inputs=design, chain_version=CHAIN_VERSION,
            lineage=_lineage(ctx, validation_status="passed",
                             evidence={"manifest": manifest, "members": len(members)})
            .under(*[f"{c}:{k}" for c, k, _ in members]))
    return {"manifest": manifest, "members": len(members)}


@handlers.register("marketing.schedule")
def handle_marketing_schedule(ctx: JobContext) -> dict:
    """Draft the product's content ecosystem and hold it (section 11).

    Nothing is scheduled to publish itself. There is no Pinterest, email, video or social
    integration in this system, and shadow mode means the plan is built and reviewable before
    any account exists rather than after.
    """
    from ..core.models import ContentPiece
    from ..growth import content as content_mod

    i = dict(ctx.job.inputs)
    slug, version = i["slug"], i["version"]
    seed = _seed_for(slug, ctx.db)
    listing = i.get("listing") or {}
    launch_on = date.fromisoformat(i["launch"]["launch_on"])

    # #173 and #297 before anything is scheduled: a product with an open publication-halting
    # incident (the stale-artefact sentinel raises one), a descendant still built from a
    # moved input, or a missed seasonal window gets no content drafted under that premise.
    # An audited, reasoned block; nothing is written.
    from ..publish.release_gates import for_marketing

    gate = for_marketing(ctx.db, slug=slug, version=version,
                         today=date.fromisoformat(i["as_of"]) if i.get("as_of") else None,
                         positioning=i.get("positioning"))
    outstanding = list(gate["staleness"]["rebuild"]["outstanding"] or [])
    if gate["blocks"] and i.get("rebuild") and gate.get("only_own_marketing_stale"):
        # C-69: the only thing outstanding is the content this rebuild exists to remake.
        # Blocking it on its own staleness would make a stale marketing asset unrebuildable.
        # C-80 defect 11: read from the gate's structured flag, not from reason wording.
        gate = {**gate, "blocks": False, "reasons": [],
                "rebuilding": outstanding}
    if gate["blocks"]:
        ctx.audit("marketing.blocked", artifact=f"{slug}@{version}",
                  detail={"reasons": gate["reasons"][:5], "published": False,
                          "window": gate["window"],
                          "halted": gate["staleness"]["halted"],
                          "rebuild_outstanding": gate["staleness"]["rebuild"]["outstanding"][:10]})
        return {"slug": slug, "version": version, "pieces": 0, "blocked": True,
                "problems": gate["reasons"], "published": False}

    cir = _load_cir(ctx, slug, version)
    twin = build_twin(cir, compile_cir(cir),
                      calibration=calibration_from_db(ctx.db, cir))
    tol = twin.yardage_tolerance
    yardage_line = "; ".join(
        f"{name} about {m * (1 - tol):.0f}-{m * (1 + tol):.0f} m"
        for name, m in sorted(twin.yarn_metres_by_color.items())) or "see the pattern"

    record = _product_record(slug, i, ctx.db)
    if record is None:
        why = f"{UNKNOWN_PRODUCT}: no product record names what {slug} is"
        ctx.audit("marketing.blocked", artifact=f"{slug}@{version}",
                  detail={"reasons": [why], "published": False})
        return {"slug": slug, "version": version, "pieces": 0, "blocked": True,
                "problems": [why], "published": False}
    facts = content_mod.ProductFacts(
        slug=slug, title=cir.title,
        category=(record["category"] if record["launch0"]
                  else (i.get("category") or record["category"])),
        size_label=i.get("size_label"),
        difficulty=_difficulty(twin, cir),
        stitches=sorted(twin.stitch_types_used),
        colors=sorted(c for c in twin.colors_used if c),
        yardage_line=yardage_line,
        maker_hours=seed.maker_hours if seed else (4.0, 12.0),
        season=seed.season if seed else None,
        price_cad=float(listing.get("price_cad") or i.get("price_cad") or 0.0),
        siblings=_collection_siblings(slug, ctx.db))

    pieces = content_mod.build_ecosystem(facts, launch_on=launch_on)
    problems = content_mod.check_ecosystem(pieces, facts)
    # #147: Content reads its cultural-timing inbox where the plan is drafted.
    cultural_timing = content_mod.apply_cultural_timing(ctx.db, facts, pieces)

    with ctx.db.session() as s:
        from sqlalchemy import select

        from ..ops import artefacts as provenance

        design = provenance.design_inputs(s, slug, version)
        lineage = _lineage(ctx, validation_status="blocked" if problems else "passed")
        listing_ref = f"listing_copy:{provenance.release_key(slug, version)}"
        for piece in pieces:
            existing = s.scalar(select(ContentPiece).where(
                ContentPiece.product_slug == slug,
                ContentPiece.channel == piece.channel,
                ContentPiece.title == piece.title))
            if existing is not None and not i.get("rebuild"):
                # Written by an earlier run under inputs this run cannot vouch for. Its
                # lineage is the backfill's to derive from that run's evidence, or it
                # stays unproven; recording it here would be a lineage nobody had.
                continue
            if existing is not None:
                # C-69 (#172): a rebuild remakes the piece from the current release -- this
                # run wrote these words, so it records their lineage.
                existing.body = piece.body
                detail_ = piece.detail
                if existing.state == provenance.CONTENT_SUPERSEDED:
                    # eng/halt-380-marketing: back in the current plan, so a draft again, and
                    # it says so. Left `superseded`, its row would read RETIRED the next
                    # time it went stale.
                    existing.state = "drafted"
                    detail_ = dict(piece.detail or {}, restored_by={
                        "job": ctx.job.id, "version": version,
                        "superseded_by": (existing.detail or {}).get("superseded_by")})
                existing.detail = detail_
                existing.scheduled_for = piece.scheduled_for
                provenance.record_lineage(
                    s, artefact_class="marketing_asset",
                    artefact_key=provenance.marketing_key(slug, piece.channel, piece.title),
                    product_slug=slug, inputs=design, chain_version=CHAIN_VERSION,
                    lineage=lineage.for_file(_content_hash(piece.title, piece.body))
                                   .under(listing_ref))
                continue
            s.add(ContentPiece(product_slug=slug, channel=piece.channel, title=piece.title,
                               body=piece.body, scheduled_for=piece.scheduled_for,
                               state="drafted", detail=piece.detail))
            provenance.record_lineage(
                s, artefact_class="marketing_asset",
                artefact_key=provenance.marketing_key(slug, piece.channel, piece.title),
                product_slug=slug, inputs=design, chain_version=CHAIN_VERSION,
                lineage=lineage.for_file(_content_hash(piece.title, piece.body))
                               .under(listing_ref))
        # eng/halt-380-verify: a DRAFT this product's current plan no longer contains (an
        # earlier title, estimate, collection or positioning) is superseded here, with the
        # plan that replaced it, so its provenance row reads retired rather than stale for
        # good (`artefacts._vanished_lookup`). Only drafts: content in any other state was
        # handed on and stays judged as it is. Nothing is deleted.
        from datetime import datetime as _dt, timezone as _tz

        # eng/halt-380-marketing: not only drafts. Production's halt was 102 marketing rows of
        # an earlier plan whose pieces were in no state this loop matched, so they were never
        # superseded and read STALE for good. Every piece the current plan no longer
        # contains and that was never PUBLISHED is superseded here, with its prior state and
        # the plan that replaced it on the row (`superseded_by`). Published content is never
        # retired: it is listed (`published_out_of_plan`) and its row stays as it reads, so
        # it keeps halting the product until someone decides about content that is public.
        planned = {(p.channel, p.title) for p in pieces}
        superseded, published_kept = [], []
        for old in s.scalars(select(ContentPiece).where(ContentPiece.product_slug == slug)):
            if (old.channel, old.title) in planned or old.state == provenance.CONTENT_SUPERSEDED:
                continue
            key_ = provenance.marketing_key(slug, old.channel, old.title)
            if provenance.content_published(old.state, old.detail):
                published_kept.append(key_)
                continue
            prior_state = old.state
            old.state = provenance.CONTENT_SUPERSEDED
            old.detail = dict(old.detail or {}, superseded_by={
                "job": ctx.job.id, "version": version, "prior_state": prior_state,
                "reason": "the current content plan no longer contains this piece",
                "at": _dt.now(_tz.utc).isoformat()})
            superseded.append(key_)

    ctx.audit("marketing.scheduled" if not problems else "marketing.blocked",
              artifact=f"{slug}@{version}",
              detail={"pieces": len(pieces), "channels": sorted({p.channel for p in pieces}),
                      "problems": problems[:5], "published": False,
                      "superseded_drafts": superseded[:50],
                      "published_out_of_plan": published_kept[:50],
                      "cultural_timing": [n["lesson"] for n in cultural_timing]})
    return {"slug": slug, "version": version, "pieces": len(pieces),
            "problems": problems, "published": False}


@handlers.register("support.reply")
def handle_support_reply(ctx: JobContext) -> dict:
    """Triage a customer message and draft a reply from the exact released version.

    The version is an input, not a lookup of "the current one". A customer who bought 1.0.0
    must be answered from 1.0.0; answering from 1.1.0 because it happens to be newer is how a
    support system tells someone their correct work is wrong.

    Nothing is sent. There is no messaging integration, and the case is recorded as unsent
    rather than relying on that absence.
    """
    from ..support.department import CustomerExperience

    # A reply enqueued by the triage cadence names the stored case it drafts for, and the
    # draft is written onto that case rather than beside it (#41).
    case_id = ctx.job.inputs.get("case_id")
    slug = ctx.job.inputs.get("slug")
    version = ctx.job.inputs.get("version")
    question = ctx.job.inputs.get("question")
    customer = ctx.job.inputs.get("customer_ref", "unknown")
    if case_id is not None:
        from ..core.models import SupportCase

        with ctx.db.session() as s:
            case = s.get(SupportCase, int(case_id))
            if case is None:
                raise ValueError(f"support.reply names case {case_id}, which does not exist")
            question = question or case.question
            slug = slug or case.product_slug
            version = version or case.version
            customer = case.customer_ref or customer
    if not question:
        raise ValueError("support.reply needs a question or a stored case to draft for")

    cir = _load_cir(ctx, slug, version) if slug and version else None
    reply = CustomerExperience(ctx.db).handle(
        customer_ref=customer, message=question, cir=cir,
        product_slug=slug, version=version,
        case_id=int(case_id) if case_id is not None else None)

    # #257: the anti-gating guard reads every draft before it can go anywhere, and #18: the
    # case records how long the answer took. Both act on the case itself.
    checked = _check_and_time_reply(ctx, case_id=case_id, customer=customer,
                                    question=question, reply=reply)
    ctx.audit("support.replied", artifact=f"{slug}@{version}" if slug else None,
              detail={"specialist": reply.specialist, "escalated": reply.escalated,
                      "sent": reply.sent, "case_id": checked["case_id"],
                      "copy_ok": checked["copy"]["ok"],
                      "response_minutes": checked["timing"].get("minutes")})
    out = {**reply.to_dict(), "case_id": checked["case_id"],
           "copy_check": checked["copy"], "timing": checked["timing"]}
    if not checked["copy"]["ok"]:
        out["body"] = ""
        out["escalated"] = True
    return out


def _check_and_time_reply(ctx: JobContext, *, case_id, customer: str, question: str,
                          reply) -> dict:
    """Refuse a draft that gates a review (#257) and time the case (#18).

    A draft carrying one of `reviews.GATING_PHRASES` is not held for sending: its body is
    removed from the case and the case is escalated to a person with the phrase named, since
    a support answer the buyer was owed may never carry a request for a rating. The response
    time is recorded on the case -- as `draft_ready` while shadow mode holds every reply,
    because a held draft is not a response anybody received.
    """
    from datetime import datetime, timezone

    from sqlalchemy import desc, select

    from ..commerce.reviews import check_support_copy
    from ..core.models import SupportCase
    from ..support import service

    copy = check_support_copy(reply.body or "")
    with ctx.db.session() as s:
        if case_id is not None:
            case = s.get(SupportCase, int(case_id))
        else:
            case = s.scalar(select(SupportCase).where(
                SupportCase.customer_ref == customer, SupportCase.question == question)
                .order_by(desc(SupportCase.id)).limit(1))
        if case is None:
            return {"case_id": case_id, "copy": copy,
                    "timing": {"recorded": False, "why": "no stored case to time"}}
        cid = int(case.id)
        at = case.at if case.at.tzinfo else case.at.replace(tzinfo=timezone.utc)
        # A draft timing does not block the later sent timing (Codex CB2-G08); a sent one,
        # or a second draft, is already recorded.
        prior = dict(case.detail or {})
        already = "response_minutes" in prior and (
            prior.get("response_measured_as", "sent") == "sent" or not reply.sent)
        if not copy["ok"]:
            case.answer = ""
            case.escalated = True
            case.resolved = False
            case.detail = {**dict(case.detail or {}), "draft_refused": copy["found"],
                           "escalation_reason": ("the draft asked for a rating attached to "
                                                 "support the buyer was owed")}
    minutes = max(0.0, (datetime.now(timezone.utc) - at).total_seconds() / 60.0)
    if already:
        timing = {"recorded": False, "why": "this case's response time is already recorded"}
    else:
        timing = {"recorded": True, **service.record_response(
            ctx.db, cid, minutes=round(minutes, 2), from_canonical=not reply.escalated,
            measured_as="sent" if reply.sent else "draft_ready")}
    if not copy["ok"]:
        ctx.audit("support.draft_refused", artifact=f"case:{cid}",
                  detail={"found": copy["found"], "why": copy["why"]})
    return {"case_id": cid, "copy": copy, "timing": timing}


@handlers.register("support.triage")
def handle_support_triage(ctx: JobContext) -> dict:
    """Triage stored cases, enqueue a draft for each that needs one, and mine for defects.

    The cadence #41 lacked (C-42): `support.reply` was registered and nothing ever enqueued
    it. Triage classifies every stored case once -- including whether the buyer was confused
    about buying a digital pattern -- and enqueues one `support.reply` per case with nothing
    drafted, keyed on the case. Replies stay drafts in shadow mode; nothing is sent to anyone.
    Confusion is then counted from those triage runs, UNMEASURED as a rate until there are
    orders, and each open case's deadline stays UNKNOWN unless a policy reading states the
    case window in days.
    """
    from ..support.department import CustomerExperience

    dept = CustomerExperience(ctx.db)
    triaged = dept.triage_cases(ctx.queue)
    out = dept.mine_cases(ctx.job.inputs.get("slug"))
    out["triage"] = {k: triaged[k] for k in ("triaged", "reply_jobs", "awaiting_draft",
                                            "needing_reply", "sent")}
    out["confusion"] = triaged["confusion"]
    out["case_window"] = triaged["case_window"]
    # F-043: the first-response clock. Every recorded buyer message with no reply recorded
    # as sent raises an owner action + incident at 24h and escalates at 36h, before Etsy's
    # 48h standard; a recorded reply closes both. Audited either way.
    from ..support import response_watch

    out["response_watch"] = response_watch.watch(ctx.db)
    ctx.audit("support.response_watch", detail={
        k: out["response_watch"][k] for k in ("watching", "raised", "escalated", "breached",
                                               "closed", "thresholds_hours")})
    # #155 / #158: Pattern Help consumes the teardown traps -- an open case about one is
    # routed to the pattern_help specialist with the obligation on it.
    from ..teardown import enforce as teardown_enforce

    out["pattern_help"] = teardown_enforce.apply_pattern_help(ctx.db)
    # #97: Support reads its lesson inbox. A lesson matching an open case's question is
    # attached to the case (support tracks whether it reduces confusion) and acted on.
    from sqlalchemy import select as _select

    from ..core.models import SupportCase as _Case
    from ..improve import consume

    lessons_used = []
    with ctx.db.session() as s:
        cases = [(c.id, c.question or "", list((c.detail or {}).get("lessons") or []))
                 for c in s.scalars(_select(_Case).where(_Case.resolved.is_(False)))]
    for case_id, question, have in cases:
        hits = [l for l in consume.matching(ctx.db, "customer_experience", question,
                                            min_shared=1,
                                            # W-B1: log the decision so its outcome can
                                            # be attributed (lane B policy loops).
                                            subject=f"support_case:{case_id}")
                if l["id"] not in have]
        if not hits:
            continue
        with ctx.db.session() as s:
            case = s.get(_Case, case_id)
            case.detail = {**(case.detail or {}),
                           "lessons": have + [l["id"] for l in hits]}
        consume.act(ctx.db, "customer_experience", hits,
                    how=f"attached to support case {case_id} to track whether it reduces "
                        f"confusion")
        lessons_used.append({"case": case_id, "lessons": [l["id"] for l in hits]})
    out["lessons_used"] = lessons_used
    ctx.audit("support.mined", detail={"cases": out["cases"],
                                       "hotspots": out["row_hotspots"][:5],
                                       "triaged": len(triaged["triaged"]),
                                       "reply_jobs": triaged["reply_jobs"],
                                       "confusion": triaged["confusion"],
                                       "case_window_known": bool(
                                           triaged["case_window"].get("known")),
                                       "sent": 0})
    # W6 P0-SUPPORT-DEFECT-INCIDENT: a hotspot at the threshold acts -- one correlated
    # incident, one deterministic re-verification (cir.twin + cir.reverse) and a withholding
    # of that release's publication, once per release+row (support.defects). The audit row
    # stays as the receipt.
    from ..support import defects as support_defects

    out["defects"] = []
    for hotspot in out["row_hotspots"]:
        if hotspot["mentions"] >= support_defects.THRESHOLD:
            ctx.audit("support.defect_candidate", artifact=hotspot["product"],
                      detail=hotspot)
            out["defects"].append(support_defects.escalate(ctx, hotspot))
    out["defect_holds"] = support_defects.reconcile_holds(ctx.db)
    return out


def _collection_siblings(slug: str, db=None) -> list[str]:
    """Other products in this product's family, for the cross-sell frame. With `db`, an
    approved intake concept is a family member too (F6, review 933bf74)."""
    from ..radar.intake import pool_with_intake

    seed = _seed_for(slug, db)
    if seed is None or not seed.family:
        return []
    return [m.title for m in pool_with_intake(db)
            if m.family == seed.family and m.slug != seed.slug and not m.is_bundle][:4]


def _persist_frames(ctx: JobContext, slug: str, version: str, frames, stored, blocking):
    """Record the frame plan so a later session can see what a listing was going to show."""
    from sqlalchemy import select

    reasons = list(blocking)
    # #228: the owner's veto over flagship creative quality holds at the asset gate too.
    from ..intel.mission_runtime import active_veto

    veto = active_veto(ctx.db, slug)
    if veto["vetoed"]:
        reasons.append(f"owner veto (#228): {veto['why']}")
    candidate = [{"position": f.position, "asset_class": f.asset_class.value, "role": f.role,
                  "sha256": m["sha256"]} for f, m in zip(frames, stored)]
    if ctx.job.inputs.get("fix_only"):
        # W6 FIX-ONLY (review STOREFRONT a1331372 M2): a remediation never rewrites a LIVE
        # listing's gallery rows -- nothing carries them to Etsy, and a local row that claims
        # the new images would clear the finding while buyers still see the old ones. The
        # candidate frames are recorded; the owner applies them by hand.
        from ..core.models import Listing

        with ctx.db.session() as s:
            listing = s.scalar(select(Listing).where(Listing.product_slug == slug,
                                                     Listing.version == version))
            live = listing is not None and _is_live(listing)
        if live:
            ctx.audit("listing.fix_frame_candidate", artifact=f"{slug}@{version}", detail={
                "live": True, "applied": False, "frames": candidate,
                "rejected": reasons[:10]})
            return {"kept": [], "live_candidate": True, "positions": {}}
    kept: set[int] = set()
    # Review A3 U5 F2 (second half): a gallery that holds a physical photograph is fenced by
    # the photo review's write lock, and a rebuild that rewrites its renders invalidates the
    # photo-led certificate in the same transaction -- the certified set no longer matches
    # what is stored, and readers that trust `state == "valid"` (storefront preview, ads
    # readiness, first customer, image review, search evidence) must not see it as current.
    # The chain re-certifies after this build. A gallery with no photo is unchanged.
    # Review of 3928ba00 L1: the gallery's photo positions are read UNDER the photo review's
    # write lock, in the same transaction as the writes. Read before the lock, a concurrent
    # `plan_upgrade` / `lead_with_if_qualifying` that shifts the frames between the read and
    # the lock left this build targeting a slot a photograph now holds -- the shifted hero
    # render was then recorded "not placed" and silently dropped. The lock is taken for every
    # gallery (a photo can arrive between any read and the write); it is the same lock every
    # photo-frame writer takes, so the build simply serialises behind them.
    from ..publish.photo_asset_review import _lock as _photo_lock

    with ctx.db.session() as s:
        _photo_lock(s, ctx.db)
        held = list(s.execute(select(ListingAsset.position, ListingAsset.asset_class).where(
            ListingAsset.product_slug == slug, ListingAsset.version == version)))
        photo_positions = {p for p, c in held if c == "PHYSICAL_PRODUCT_PHOTO"}
        # Review of 3928ba00 L4: a generated concept (`visual.gallery_persist`) is another
        # writer's image; a render is never written over it. Its slot is skipped like a
        # photograph's.
        concept_positions = {p for p, c in held if c == "AI_LIFESTYLE_CONCEPT"}
        photo_led = bool(photo_positions)
        reserved = photo_positions | concept_positions
        # Review 6817652112 N2: `plan_upgrade` puts the photograph first and shifts the
        # renders after it, so a rebuild must place its renders in the slots AFTER the photo
        # frames, not at the builder's 1..N (which reported the hero as "not placed" and left
        # the old tail row approved). Each render goes to the next slot no photograph (or
        # concept) holds, in builder order. With nothing reserved this is the identity.
        target: dict[int, int] = {}
        free = (p for p in range(1, 10_000) if p not in reserved)
        for frame in sorted(frames, key=lambda f: f.position):
            target[frame.position] = (frame.position
                                      if not reserved
                                      or frame.asset_class.value in ("PHYSICAL_PRODUCT_PHOTO",
                                                                     "AI_LIFESTYLE_CONCEPT")
                                      else next(free))
        rewritten = False
        for frame, meta in zip(frames, stored):
            row = s.scalar(select(ListingAsset).where(
                ListingAsset.product_slug == slug, ListingAsset.version == version,
                ListingAsset.position == target[frame.position]))
            if row is not None and row.asset_class in ("PHYSICAL_PRODUCT_PHOTO",
                                                       "AI_LIFESTYLE_CONCEPT") \
                    and frame.asset_class.value != row.asset_class:
                # Review A3 U5 84085fa8 F2: a rebuild's render never replaces a physical
                # photograph's slot. The photo, its approval and its certificate stand; the
                # render is recorded as not placed.
                kept.add(frame.position)
                continue
            if row is None:
                row = ListingAsset(product_slug=slug, version=version,
                                   position=target[frame.position])
                s.add(row)
            if (row.sha256, row.asset_class, bool(row.approved)) != (
                    meta["sha256"], frame.asset_class.value, not reasons):
                rewritten = True
            row.asset_class = frame.asset_class.value
            row.role = frame.role
            row.sha256 = meta["sha256"]
            row.claims = {"width_cm": frame.claims.finished_width_cm,
                          "height_cm": frame.claims.finished_height_cm,
                          "difficulty": frame.claims.difficulty,
                          "colors": list(frame.claims.colors)}
            row.approved = not reasons
            row.blocked_reasons = reasons[:10]
        # Review 6817652112 N2: a render row beyond the rebuilt set (the old tail after a
        # shift, or a longer earlier gallery) is not part of this build. It is dropped -- the
        # gallery is exactly what this build placed plus the photographs -- so a remediated
        # image cannot survive there and be re-certified. What was dropped is audited.
        # Only rows of the classes this build itself produces: a photograph, or an image a
        # different writer filed (`visual.gallery_persist`'s generated concepts), is never
        # this build's to drop.
        placed_at = {target[f.position] for f in frames if f.position not in kept}
        own_classes = {f.asset_class.value for f in frames} - {"PHYSICAL_PRODUCT_PHOTO",
                                                               "AI_LIFESTYLE_CONCEPT"}
        dropped = []
        for stale in list(s.scalars(select(ListingAsset).where(
                ListingAsset.product_slug == slug, ListingAsset.version == version,
                ListingAsset.asset_class.in_(sorted(own_classes))))):
            if stale.position not in placed_at:
                dropped.append({"position": stale.position, "sha256": stale.sha256,
                                "approved": bool(stale.approved)})
                rewritten = True
                s.delete(stale)
        s.flush()
        if photo_led and rewritten:
            from ..publish.photo_asset_review import _invalidate_photo_certificates

            _invalidate_photo_certificates(s, slug, version, "gallery_rebuilt_around_photo")

        # One visual-truth row per frame, keyed by the frame's own row id and carrying the
        # rendered file's hash, so a frame that outlives its design is found by the same
        # sweep that finds a stale PDF (#171).
        from ..ops import artefacts as provenance

        design = provenance.design_inputs(s, slug, version)
        lineage = _lineage(ctx, validation_status="blocked" if reasons else "passed")
        certificate_ref = f"certificate:{provenance.release_key(slug, version)}"
        for frame in frames:
            if frame.position in kept:
                continue
            row = s.scalar(select(ListingAsset).where(
                ListingAsset.product_slug == slug, ListingAsset.version == version,
                ListingAsset.position == target[frame.position]))
            provenance.record_lineage(
                s, artefact_class="visual_truth",
                artefact_key=provenance.visual_key(slug, version, row.id),
                product_slug=slug, inputs=design, chain_version=CHAIN_VERSION,
                lineage=lineage.for_file(row.sha256).under(certificate_ref))
    if dropped:
        ctx.audit("listing.frames_beyond_rebuild_dropped", artifact=f"{slug}@{version}",
                  detail={"dropped": dropped[:50]})
    if kept:
        ctx.audit("listing.frame_photo_kept", artifact=f"{slug}@{version}", detail={
            "positions": sorted(kept), "not_placed": [c for c in candidate
                                                      if c["position"] in kept]})
    return {"kept": sorted(kept), "live_candidate": False,
            "positions": {p: target[p] for p in target if p not in kept}}


def _motifs_for(slug: str) -> list[str]:
    words = [w for w in slug.replace("_", "-").split("-")
             if w not in {"mosaic", "pattern", "concept", "throw", "blanket", "set",
                          "trio", "pair", "library", "bundle"} and not w.isdigit()]
    # W4-PIPE: a slug is a permanent id, not a description. A catalogue design retitled to
    # what it makes ("winter-village-graphghan" is a snowfall relief throw) must not have the
    # slug's old words put back into its listing: imagery its motif does not depict
    # (`creative.emotional_brief.title_conflicts`) and colourwork its one-colour-per-row
    # fabric cannot make are replaced by the motif's own words. `publish.eligibility.
    # name_truth` and `colourwork_findings` refuse either at publish if it got through.
    from ..products import builder as _builder

    design = _builder.CATALOGUE.get(slug)
    if design is not None:
        from ..creative.emotional_brief import title_conflicts

        false = set(title_conflicts(" ".join(words), design.motif)) | (
            set(words) & {"graphghan", "tapestry", "intarsia"})
        if false:
            words = [w for w in words if w not in false]
            words += [w for w in design.motif.split("-")
                      if w not in ("and", "row", "band") and w not in words]
    dropped = SEED_CORRECTIONS.get(slug, {}).get("not_motifs", ())
    words = [w for w in words if w not in dropped]
    return words[:3]


def _difficulty(twin, cir) -> str:
    """What the listing claims, from the same ladder the PDF cover prints.

    This was its own copy of the arithmetic, including its own copy of the literal set of
    "advanced" stitches, and so was `publish/pdf.py`, and so was the gate that blocks an
    unsupported difficulty claim. Three copies written before the texture stitches existed
    agreed with each other that a cabled throw was beginner work. See `publish/difficulty`.
    """
    from ..publish.difficulty import difficulty

    return difficulty(cir, twin)


def enqueue_member_collections(ctx: JobContext, member_slug: str, release_hash: str) -> list[str]:
    """A member certified: give every collection it belongs to one assembly attempt.

    Collections assemble on their members' certification rather than by polling. The polling
    version (C-46 fallout) re-queued a waiting bundle outside every priority band (C-73) and,
    once put back inside its band, burned its bounded retries before the members' chains
    finished. An event cannot run early: this fires only when there is something new to
    assemble from, keyed on the member's release so a re-run of the same certificate adds
    nothing.
    """
    seed = _seed_for(member_slug, ctx.db)
    if seed is None or seed.is_bundle or not seed.family:
        return []
    started = []
    for bundle in POOL:
        if not bundle.is_bundle or bundle.family != seed.family:
            continue
        job = ctx.enqueue("listing", "collection.assemble",
                          {"slug": bundle.slug, "family": bundle.family,
                           "trigger": {"member": member_slug, "release": release_hash}},
                          idempotency_key=(chain_key("collection", bundle.slug, "collection")
                                           + f":member:{member_slug}:{(release_hash or '')[:16]}"))
        if job is not None:
            started.append(bundle.slug)
    return started


@handlers.register("collection.assemble")
def handle_collection_assemble(ctx: JobContext) -> dict:
    """Build a collection listing out of its members' real, certified releases.

    A bundle has no pattern of its own, so it has nothing to compile, nothing to reverse
    compile and nothing to render a chart from. What it has is members — and it may only be
    listed once every one of them has a certificate, because a bundle is a promise to deliver
    each of those patterns.

    When the members are not ready yet it waits rather than assembling a partial collection:
    it completes with a recorded `waiting` result, and each member's certification enqueues
    the assembly again (`enqueue_member_collections`). The bundle is not broken, it is early --
    and a retry budget spent in six seconds made it look broken (it went DEAD).
    """
    from datetime import datetime, timedelta, timezone

    from sqlalchemy import select

    from ..core.models import Collection, Listing, PatternVersion, Product
    from ..brand import bible

    slug = ctx.job.inputs["slug"]
    family = ctx.job.inputs.get("family")
    seed = _seed_for(slug, ctx.db)
    members = [m for m in POOL if m.family == family and not m.is_bundle]
    if not members:
        raise ValueError(f"{slug}: a bundle with no members cannot be assembled")

    with ctx.db.session() as s:
        certified: list[tuple[str, str]] = []
        for m in members:
            product = s.scalar(select(Product).where(Product.slug == m.slug))
            if product is None:
                continue
            pv = s.scalar(select(PatternVersion).where(
                PatternVersion.product_id == product.id,
                PatternVersion.certified == True))  # noqa: E712
            if pv is not None:
                certified.append((m.slug, pv.version))

    # The collection is the members that actually shipped, not every concept in the family.
    # The pool holds more Nordic Forest concepts than the portfolio selected, and a bundle
    # advertising a stocking nobody engineered would be a promise we cannot keep. Two is the
    # floor: one pattern is not a collection.
    ready = {c[0] for c in certified}
    members = [m for m in members if m.slug in ready]
    if len(members) < 2:
        # An honest wait, not a death. Under band priority (C-46) this job can be claimed
        # before its members' certification jobs; raising here spent three retries in six
        # seconds and dead-lettered a bundle that was merely early. It completes as waiting
        # and does not re-queue itself: each member's gate.certify enqueues the assembly
        # again (`enqueue_member_collections`), so the next attempt comes exactly when there
        # is a new member to assemble from, and `chain.rebuild` remains the path for a rebuild.
        waiting = sorted(ready)
        detail = {"certified_members": waiting, "requeued": False,
                  "reassembles_on": "gate.certify of a member"}
        ctx.audit("collection.waiting", artifact=slug, detail=detail)
        return {"slug": slug, "waiting": True, **detail,
                "why": (f"only {len(members)} of {slug}'s patterns are certified. A bundle is "
                        f"a promise to deliver each of its patterns, so it waits for them")}

    prices = [m.price_cad for m in members]
    verdict = pricing_mod_intel.price_bundle(prices)

    # #289: the collection architecture's own test, on the members' concepts. A collection
    # must share a palette and story, differ structurally and span more than one price
    # point; the assessment is recorded with the listing rather than trusted to the name.
    architecture = _collection_architecture(slug, seed, [m.slug for m in members])
    ctx.audit("collection.assessed", artifact=slug, detail=architecture)
    # C-60 (#289): the assessment blocks. An incoherent collection -- no shared story, a
    # derivative pair, one price point, too few members -- is not drafted as a listing, and a
    # draft already on file for it is withdrawn. `chain.rebuild` re-runs this job, so the
    # collection is drafted on the day its members make it coherent.
    if not architecture.get("coherent"):
        with ctx.db.session() as s:
            stale = s.scalar(select(Listing).where(Listing.product_slug == slug,
                                                   Listing.version == "collection"))
            withdrawn = False
            if stale is not None and stale.state != "withdrawn":
                stale.state = "withdrawn"
                withdrawn = True
        ctx.audit("collection.refused", artifact=slug, detail={
            "problems": architecture.get("problems"), "withdrawn_draft": withdrawn,
            "members": [m.slug for m in members]})
        return {"slug": slug, "refused": True, "drafted": False,
                "members": [m.slug for m in members], "withdrawn_draft": withdrawn,
                "architecture": {k: architecture.get(k) for k in (
                    "coherent", "problems", "price_points", "members", "without_concept")}}

    # #234 (C-64): the bundle engine's own test on the members' product facts. A set whose
    # pairs do not share enough affinities, or that spans too many pods, is a shelf with a
    # discount rather than a bundle, and is not assembled into a listing.
    from ..commerce import bundles as bundles_mod
    from ..commerce.order_readings import bundle_items

    wanted = {m.slug for m in members}
    items = [i for i in bundle_items(ctx.db) if i.slug in wanted]
    bundle_check = (bundles_mod.check(items, price_cad=verdict.price_cad)
                    if len(items) >= 2 else None)
    if bundle_check is not None:
        ctx.audit("collection.bundle_check", artifact=slug, detail=bundle_check)
        incoherent = [r for r in bundle_check["reasons"]
                      if "holds every pair together" in r or "departments" in r]
        if incoherent:
            return {"slug": slug, "assembled": False, "bundle_check": bundle_check,
                    "why": incoherent[0][:300]}

    titles = [m.title for m in members]
    collection_name = (seed.family or slug).replace("-", " ").title()
    name_problems = bible.check_collection_name(collection_name)

    description = (
        f"{collection_name}: {len(members)} crochet patterns that share one motif library and "
        f"one palette, sold together.\n\n"
        + "\n".join(f"- {t}" for t in titles)
        + f"\n\nBuying them together saves CA${verdict.saving_cad:.2f} "
          f"({verdict.saving_pct:.0%}) against CA${verdict.member_total_cad:.2f} for the same "
          f"patterns bought separately. That is a saving against the prices we actually "
          f"charge, not against a reference price we invented.\n\n"
          f"Every pattern in this collection was compiled and checked row by row before "
          f"release, and each one's chart is generated from the same data as its written "
          f"instructions.")

    with ctx.db.session() as s:
        row = s.scalar(select(Collection).where(Collection.slug == slug))
        if row is None:
            row = Collection(slug=slug, family=family or slug)
            s.add(row)
        row.title = collection_name
        row.season = seed.season if seed else None
        row.palette = dict(bible.PALETTE)
        row.story = description

        listing = s.scalar(select(Listing).where(Listing.product_slug == slug,
                                                 Listing.version == "collection"))
        if listing is None:
            listing = Listing(product_slug=slug, version="collection")
            s.add(listing)
        listing.title = f"{collection_name} Collection | {len(members)} Crochet Patterns | PDF"
        listing.description = description
        listing.tags = [f"{collection_name.split()[0].lower()} collection",
                        "crochet pattern set", "pattern bundle pdf"]
        listing.price_cad = verdict.price_cad
        listing.state = "draft"
        listing.seo_score = 0.0
        listing.chain_version = CHAIN_VERSION
        s.flush()

        # A bundle has no design of its own, so its listing is derived from every member's
        # stored release: a redesign of any one member turns the collection stale (#171).
        from ..ops import artefacts as provenance

        inputs: dict[str, str] = {}
        parents: list[str] = []
        for member_slug, member_version in certified:
            if member_slug not in ready:
                continue
            inputs.update(provenance.design_inputs(s, member_slug, member_version,
                                                   chain=False))
            parents.append(f"certificate:{provenance.release_key(member_slug, member_version)}")
        inputs["chain:release"] = provenance.chain_fingerprint()
        key = provenance.release_key(slug, "collection")
        lineage = _lineage(ctx, validation_status="name_problems" if name_problems
                           else "passed")
        provenance.record_lineage(
            s, artefact_class="listing_copy", artefact_key=key, product_slug=slug,
            inputs=inputs, chain_version=CHAIN_VERSION,
            lineage=lineage.for_file(_content_hash(listing.title, listing.description))
                           .under(*parents))
        provenance.record_lineage(
            s, artefact_class="seo", artefact_key=key, product_slug=slug,
            inputs=inputs, chain_version=CHAIN_VERSION,
            lineage=lineage.for_file(_content_hash(listing.title, *listing.tags))
                           .under(f"listing_copy:{key}"))
        provenance.record_lineage(
            s, artefact_class="pricing", artefact_key=key, product_slug=slug,
            inputs=inputs, chain_version=CHAIN_VERSION, lineage=lineage.under(*parents))

    ctx.audit("collection.assembled", artifact=slug, detail={
        "members": [m[0] for m in certified], "price_cad": verdict.price_cad,
        "saving_cad": verdict.saving_cad, "name_problems": name_problems,
        "published": False})
    return {"slug": slug, "members": [m[0] for m in certified],
            "price_cad": verdict.price_cad, "saving_cad": verdict.saving_cad,
            "saving_pct": verdict.saving_pct, "name_problems": name_problems,
            "architecture": {k: architecture[k] for k in ("coherent", "problems",
                                                          "price_points", "members",
                                                          "without_concept")}}


def _collection_architecture(slug: str, seed, member_slugs: list[str]) -> dict:
    """`seasonal.collections.assemble` and `assess` over a bundle's certified members (#289).

    Members are read as concepts from the catalogue's own design records; a member with no
    design record is named rather than guessed into the vocabulary.
    """
    from collections import Counter

    from ..creative.audit import catalogue_concepts
    from ..seasonal import collections as coll
    from ..seasonal.daily import CONCEPT_OCCASION

    concepts = {c.key: c for c in catalogue_concepts()}
    found = [concepts[m] for m in member_slugs if m in concepts]
    missing = [m for m in member_slugs if m not in concepts]
    occasion = CONCEPT_OCCASION.get(seed.season if seed else "", "everyday")
    story = (Counter(c.palette_story for c in found).most_common(1)[0][0]
             if found else "")
    built = coll.assemble(occasion, key=slug, palette_story=story,
                          visual_language=(seed.family if seed and seed.family else slug),
                          candidates=found)
    whole = coll.assess(coll.Collection(key=slug, event=occasion, palette_story=story,
                                        visual_language=built["visual_language"],
                                        members=found))
    return {**whole, "assembled": {k: built[k] for k in ("members", "rejected",
                                                         "ineligible", "coherent")},
            "without_concept": missing}


@handlers.register("physical.record")
def handle_physical_record(ctx: JobContext) -> dict:
    """Take one real crocheted sample and let it change what the company claims.

    The only measured input in the system. It does two different things and the difference is
    the point: the yarn figure is *calibrated* against it, and the finished size is
    *falsified* by it. Folding a size disagreement into the calibration factor would turn the
    one check that can catch a wrong geometry model into a number that quietly absorbs it.

    PHYSFIX. What was made is part of the record (`scope`, `made`), and the yarn is compared
    against the estimate for exactly those pieces; a swatch is gauge evidence only. A sample
    covers exactly one size: this release. Three outcomes (`quality.physical`):

    - PASS binds as evidence of its class and may calibrate.
    - PARTIAL -- a flat piece that does not lie flat, a 3-D piece that does not hold its
      shape, or a problem the tester recorded -- is stored, binds nothing, calibrates nothing
      and is routed to the owner as an owner action. It never passes by itself.
    - FAIL binds nothing.

    A sample that disagrees about size halts publication of the product: a P1 incident
    against the product, product-wide (integrator decision, SECREVIEW 8da830d R28 -- no
    design digest scopes, escapes or lifts it). No later sample lifts it either: a passing
    full make while a size halt is open is routed to the owner, who alone lifts the halt, on
    evidence (`lift_size_halt`). That is the correct outcome: the listing's size claim is
    wrong, and no amount of yarn arithmetic fixes a basket that is not the size we said.
    """
    from ..quality.physical import (
        PARTIAL, BallBand, SampleReport, assess, calibration_from_db, parts_made, record,
    )

    i = ctx.job.inputs
    slug, version = i["slug"], i.get("version", "1.0.0")
    # F-078 / PHYSFIX G5: a sample covers exactly the one release it was worked from. The
    # intake takes no compatible-variant or multi-size claim; nothing here invents coverage.
    for claim in ("compatible_variants", "sizes"):
        if i.get(claim):
            raise ValueError(f"`{claim}` is refused: a physical sample covers exactly the one "
                             f"size it was worked in ({slug}@{version})")
    # A sample is most needed by a release that is blocked only on physical evidence (Class
    # C, a gauge outside its yarn's band, an uncalibrated stitch), so the CIR is the one the
    # chain examined for slug@version whatever its certification state -- and the content
    # hash the tester worked against is recorded with the sample, the same hash
    # `gate.certify` binds evidence to (F-078).
    cir, content_hash, certified = _load_examined_cir(ctx, slug, version,
                                                      content_hash=i.get("content_hash"))
    result = compile_cir(cir)
    twin = build_twin(cir, result)   # uncalibrated on purpose: this is what we predicted

    measured_size = any(i.get(k) is not None for k in
                        ("measured_width_cm", "measured_height_cm", "measured_around_cm",
                         "measured_flats_cm")) or bool(i.get("piece_measurements"))
    if not i.get("scope") and not measured_size:
        # The legacy inference read "no measurement" as a partial sample of unknown parts,
        # which was then compared against the whole pattern's yarn. What was made is stated.
        raise ValueError("a sample with no finished measurement must state its scope "
                         "(swatch, or component with `made`)")
    parts_made(cir, i.get("scope"), i.get("made"))     # refuses an inconsistent record

    def _flag(key):
        # Strict yes/no (SECREVIEW F2): a real boolean, or exactly yes/no/true/false. Anything
        # else -- "0", "nope", 1 -- is refused rather than read by Python's truthiness.
        v = i.get(key)
        if v is None or isinstance(v, bool):
            return v
        text = str(v).strip().lower() if isinstance(v, str) else None
        if text in ("yes", "y", "true"):
            return True
        if text in ("no", "n", "false"):
            return False
        if text == "":
            return None
        raise ValueError(f"`{key}` must be yes or no, not {v!r}")

    followed = _flag("instructions_followed")
    if followed is None:
        # SECREVIEW F2/F4: unanswered is unknown, and unknown is never "followed".
        raise ValueError("`instructions_followed` must be answered yes or no; a blank or "
                         "missing answer is not a yes")

    report = SampleReport(
        # SECREVIEW R12: no default tester. `physical.record` binds the sample to the tester's
        # recorded independent agreement, or refuses it (owner_made is non-evidence).
        product_slug=slug, version=version, tester_ref=str(i.get("tester_ref") or ""),
        grams_by_color={str(k): float(v) for k, v in (i.get("grams_by_color") or {}).items()},
        ball_band=BallBand(grams=float(i["ball_band_grams"]),
                           metres=float(i["ball_band_metres"])),
        hook_mm=i.get("hook_mm"),
        measured_width_cm=i.get("measured_width_cm"),
        measured_height_cm=i.get("measured_height_cm"),
        measured_around_cm=i.get("measured_around_cm"),
        hours=i.get("hours"),
        notes=i.get("notes", ""),
        instructions_followed=followed,
        scope=i.get("scope"), made=i.get("made"),
        measured_component=i.get("measured_component"),
        swatch_stitches_per_10cm=i.get("swatch_stitches_per_10cm"),
        swatch_rows_per_10cm=i.get("swatch_rows_per_10cm"),
        lies_flat=_flag("lies_flat"), holds_shape=_flag("holds_shape"),
        problem_notes=str(i.get("problem_notes") or ""),
        size=i.get("size"),
        piece_measurements=i.get("piece_measurements"),
        measured_flats_cm=i.get("measured_flats_cm"),
        base_edge=(str(i["base_edge"]).strip().lower() if i.get("base_edge") is not None
                   else None),
        wall_vertical_from_rnd=i.get("wall_vertical_from_rnd"),
        corners_at_rim=_flag("corners_at_rim"),
        rim_across_points_cm=i.get("rim_across_points_cm"),
        inside_depth_cm=i.get("inside_depth_cm"),
        rnd11_height_cm=i.get("rnd11_height_cm"))

    assessment = assess(report, twin, cir, result)
    incomplete = [f for f in assessment.findings if f.code in (
        "SAMPLE_SCOPE_INVALID", "SAMPLE_SHAPE_UNRECORDED", "SAMPLE_SWATCH_GAUGE_MISSING",
        "SAMPLE_MEASURED_PIECE_UNKNOWN", "SAMPLE_SIZE_NOT_THIS_RELEASE",
        "SAMPLE_FOLLOWED_UNRECORDED", "SAMPLE_PIECES_UNMEASURED",
        "SAMPLE_OBSERVATION_INVALID", "SAMPLE_MEASUREMENT_INVALID")]
    if incomplete:
        # An incomplete or self-contradictory record is refused, not stored as evidence of
        # anything: the operator re-enters it from the tester's sheet.
        raise ValueError("; ".join(f"{f.code}: {f.message}" for f in incomplete))
    # F-072: `scope` is what the tester did -- "full_make", "swatch" or "component". With no
    # scope, a sample that reported a finished measurement is a full make; an unknown scope
    # word is refused, never guessed.
    from ..gates.risk_matrix import scope_to_class

    evidence_class = scope_to_class(i.get("scope"), measured_finished_size=measured_size)
    owner_made = i.get("owner_made") is True
    from ..quality import physical as _physical

    design = _physical.design_digest(cir, result)
    # SECREVIEW 33cbfc5 R31: the sample's design digest is stored with it, for display and
    # for the lift's one refuse-only use (same geometry as a failed release).
    row_id = record(ctx.db, assessment, content_hash=content_hash,
                    evidence_class=evidence_class, owner_made=owner_made,
                    design_digest=design)
    ctx.audit("physical.recorded", artifact=f"{slug}@{version}",
              detail={"row": row_id, "content_hash": content_hash,
                      "evidence_class": evidence_class,
                      "release_certified": certified, **assessment.to_dict()})

    review = None
    if assessment.outcome == PARTIAL and not owner_made:
        review = _route_partial_to_owner(ctx, slug, version, content_hash, row_id, assessment)

    halted = None
    if assessment.size_agrees is False:
        halted = _halt_release_on_size(ctx, slug, version, content_hash, row_id, assessment,
                                       design)
    # Integrator decision (SECREVIEW 8da830d R28): software never lifts a size halt. A
    # passing independent full make at the stated size while one is open -- of this release
    # or of any other -- is routed to the owner, who may lift it (`lift_size_halt`).
    lifted: list[int] = []      # always empty; kept so callers reading the key see "none"
    if (assessment.size_proof and evidence_class == "full_physical_make"
            and assessment.whole_pattern and not owner_made):
        from ..gates.incidents import IncidentTracker

        halts = [inc for inc in IncidentTracker(ctx.db).open_incidents(slug)
                 if inc.halts_publication and inc.product_slug == slug
                 and str(inc.signature).startswith(f"{PHYSICAL_SIZE_HALT}:")]
        if halts:
            # R31, display only: whether this release has the geometry of a failed one --
            # any the product ever had (R35), not only the open halts'.
            with ctx.db.session() as s:
                ever = failed_releases_ever(s, slug)
            failed_digests = {r.get("design_digest") for r in ever} - {None}
            same = not design or design in failed_digests
            failed_versions = sorted({r.get("version") for r in ever} - {None})
            review = review or _route_conflict_to_owner(
                ctx, slug, version, row_id, [inc.id for inc in halts],
                same_geometry=same, failed_versions=failed_versions)

    # A usable sample changes every yardage figure for its yarn and stitch, which means the
    # PDFs and listings built from the old estimate are now stale. Keyed on the factor, so
    # the rebuild happens once per calibration rather than once per rebuild cadence.
    factor = calibration_from_db(ctx.db, cir)
    rebuilt: list[str] = []
    # An uncertified release has no customer assets to rebuild; its next certification
    # renders from the calibrated figures.
    if certified and assessment.usable_for_calibration and factor != 1.0:
        job = ctx.enqueue("publishing", "assets.build",
                          {"slug": slug, "version": version,
                           "release": i.get("release", "")},
                          idempotency_key=chain_key("assets", slug, version,
                                                    f"cal{factor}"))
        if job is not None:
            rebuilt.append(f"{slug}@{version}")

    # #64: photographs of the finished sample arrive with the sample. Each is taken in and,
    # where a rights basis is recorded, becomes an upgrade task for the listing.
    photos = []
    for ph in i.get("photos") or []:
        photos.append(_intake_photo(ctx, {**ph, "slug": slug, "version": version,
                                          "physical_test_id": row_id}))

    return {"slug": slug, "version": version, "physical_test_id": row_id,
            "content_hash": content_hash, "release_certified": certified,
            "outcome": assessment.outcome, "scope": assessment.scope,
            "made": assessment.made, "covers_size": assessment.covers_size,
            "factor": assessment.factor, "calibration_now": factor,
            "size_agrees": assessment.size_agrees,
            "usable": assessment.usable_for_calibration,
            "findings": [f.code for f in assessment.findings],
            "publication_halted": halted, "size_halts_lifted": lifted,
            "size_proof": assessment.size_proof and not owner_made,
            "owner_made_non_evidence": owner_made, "owner_review": review,
            "rebuilt": rebuilt, "photos": photos}


PHYSICAL_SIZE_HALT = "physical-size"


SIZE_HALT_LOCK_NAMESPACE = 734543621   # pg_advisory_xact_lock(int4, int4) class key


def _lock_size_signature(s, db, signature: str) -> None:
    """Hold a transaction-scoped advisory lock on one size-halt signature (PostgreSQL only).

    The two-key form keeps it apart from every single-key lock in `src/`; the second key is a
    stable 32-bit hash of the signature (never Python's per-process `hash`)."""
    import hashlib

    from sqlalchemy import text

    from ..core.db import is_postgres

    if not is_postgres(db.engine):
        return
    key = int.from_bytes(hashlib.sha256(signature.encode()).digest()[:4], "big", signed=True)
    s.execute(text("SELECT pg_advisory_xact_lock(:ns, :k)"),
              {"ns": SIZE_HALT_LOCK_NAMESPACE, "k": key})


def _halt_release_on_size(ctx: JobContext, slug: str, version: str, content_hash: str,
                          row_id: int, assessment, design: str | None) -> str:
    """PHYSFIX G4: a size outside tolerance halts publication of the release it measured.

    A P1 incident with `halts_publication` -- the flag every publication path already reads
    -- and product-wide (integrator decision, SECREVIEW 8da830d R28). The design digest is
    stored for evidence and audit display only, and names the incident (a repeat sample of
    one design restates it); nothing reads it to scope, escape or lift the halt. Only the
    owner lifts it (`lift_size_halt`)."""
    from ..ops.incident_lifecycle import open_or_restate

    from sqlalchemy import select

    from ..core.models import Incident

    signature = f"{PHYSICAL_SIZE_HALT}:{slug}:{(design or content_hash or '')[:16]}"
    findings = [f.message for f in assessment.findings if f.code == "SAMPLE_SIZE_DISAGREES"]
    entry = {"slug": slug, "version": version, "content_hash": content_hash,
             "physical_test_id": row_id, "design_digest": design}
    with ctx.db.session() as s:
        # SECREVIEW 33cbfc5 R30: a repeat failure restates this incident. The measured
        # releases are APPEND-ONLY -- never overwritten -- so the first release measured wrong
        # can never drop out of the re-release check or the withholding of the lift.
        # SECREVIEW c99dde9 R40 (b): a signature-scoped advisory lock first, on PostgreSQL, so
        # two concurrent FIRST failures of one design cannot both read "no open incident" and
        # insert two (the row lock below locks nothing when no row exists yet).
        _lock_size_signature(s, ctx.db, signature)
        # SECREVIEW b8d3dee R36: the existing row is locked on PostgreSQL, so a concurrent lift
        # cannot resolve it between this read and the append below. R42: SQLite does not
        # serialise this read (FOR UPDATE is dropped and no BEGIN precedes the first write);
        # production is PostgreSQL.
        existing = s.scalar(select(Incident).where(Incident.signature == signature,
                                                   Incident.resolved == False)  # noqa: E712
                            .with_for_update())
        releases = measured_releases(existing.detail) if existing is not None else []
        releases.append(entry)
        first = releases[0]
        open_or_restate(
            s, signature=signature, severity="P1", product_slug=slug, halts_publication=True,
            summary=(f"physical sample {row_id} of {slug}@{version} disagrees with the stated "
                     f"size: {'; '.join(findings)[:400]}"),
            detail={"measured_releases": releases,
                    # The first failed release, for readers of the single field.
                    "measured_release": {"slug": first["slug"], "version": first["version"],
                                         "content_hash": first["content_hash"]},
                    # Evidence and audit display only: never read to scope or lift the halt.
                    "design_digest_for_audit": design,
                    "scope": "product-wide",
                    "physical_test_id": first.get("physical_test_id"),
                    "latest_physical_test_id": row_id, "findings": findings,
                    "clears_when": ("only the owner lifts it (Command Center "
                                    f"{SIZE_HALT_LIFT_ACTION}, step-up), on a passed full "
                                    "make of a re-released version by an independent "
                                    "tester whose measured size agrees")})
    ctx.audit("physical.size_disagreement", artifact=f"{slug}@{version}",
              detail={"measured": assessment.to_dict()["measured_metres"],
                      "findings": [f.code for f in assessment.findings],
                      "halt": signature})
    return signature


_SAME_YES = "YES (a lift on it also needs same_design_confirmed)"


def _route_conflict_to_owner(ctx: JobContext, slug: str, version: str, row_id: int,
                             incidents: list[int], *, same_geometry: bool = False,
                             failed_versions: list[str] | None = None) -> str:
    """A passing make measured the stated size while a size halt is open. The owner decides.

    SECREVIEW R1, widened by the integrator decision (8da830d R28): software never weighs the
    passing make against the failing one, whichever design either was."""
    from sqlalchemy import select

    from ..core.models import OwnerAction

    key = f"physical_size_conflict:{slug}@{version}:{row_id}"
    with ctx.db.session() as s:
        if s.scalar(select(OwnerAction).where(OwnerAction.requirement_key == key)) is None:
            s.add(OwnerAction(
                requirement_key=key,
                action=(f"Physical sample {row_id} of {slug}@{version} measured the stated "
                        f"size, but an earlier make of {slug} did not (open size halt "
                        f"incident(s) {incidents}; measured wrong: "
                        f"{', '.join(failed_versions or []) or 'unrecorded'}). Same geometry "
                        f"as a failed release: "
                        f"{_SAME_YES if same_geometry else 'no'}. Compare "
                        f"the records and photos. The Command Center lift "
                        f"({SIZE_HALT_LIFT_ACTION}, step-up, naming the incident and sample "
                        f"{row_id}) accepts only a full make by an independent tester of a "
                        f"version no size halt measured, and withholds every failed version "
                        f"for good; otherwise the halt stays."),
                reason=("A size halt applies to the whole product and software never lifts "
                        "it: conflicting physical evidence is yours to weigh, and the halt "
                        "stays until you decide."),
                max_cost_cad=0.0, minutes=15,
                consequence_of_delay=f"{slug} stays halted from publication.",
                blocks=f"publication of {slug}"))
    ctx.audit("physical.size_conflict", artifact=f"{slug}@{version}",
              detail={"row": row_id, "incidents": incidents, "key": key})
    return key


SIZE_HALT_LIFT_ACTION = "physical_size.lift"


class SizeHaltLiftRefused(ValueError):
    """The owner's lift of a size halt was refused; the message says which condition failed."""


def measured_releases(detail: dict | None) -> list[dict]:
    """Every release a size-halt incident has measured at the wrong size, oldest first.

    SECREVIEW 33cbfc5 R30: a repeat failure restates the incident, and the list is append-only
    (`_halt_release_on_size`), so the first failed release is never dropped. An incident from
    before the list existed reads its one `measured_release` (or, older still, the
    pre-decision `release_scope`) as a list of one."""
    detail = detail or {}
    out = [dict(r) for r in (detail.get("measured_releases") or []) if isinstance(r, dict)]
    if not out:
        one = detail.get("measured_release") or detail.get("release_scope") or {}
        if isinstance(one, dict) and one.get("version"):
            out = [dict(one, physical_test_id=detail.get("physical_test_id"))]
    return out


def failed_releases_ever(s, slug: str) -> list[dict]:
    """Every release of `slug` any physical size halt has ever measured at the wrong size.

    SECREVIEW b8d3dee R35: not only open incidents. Read, inside the caller's session, from
    three independent records, so that none of them alone has to survive:

    - the durable `gate.release_withheld` rows of kind `physical_size_failed` (lifetime_total
      in `ops.retention`, never pruned) -- the primary record: every release a lift resolved
      was withheld with one;
    - the stored releases' withholding record of that kind (`PatternVersion.certificate`);
    - every `physical-size:` incident of the product, open or resolved (`measured_releases`,
      the legacy `measured_release` / `release_scope`, and a lift's `withheld_releases`).
    """
    from sqlalchemy import select

    from ..core.models import AuditLog, Incident, PatternVersion, Product
    from ..publish import withholding

    out: list[dict] = []
    for a in s.scalars(select(AuditLog).where(AuditLog.action == withholding.DURABLE_AUDIT,
                                              AuditLog.artifact.like(f"{slug}@%"))):
        d = a.detail or {}
        if d.get("kind") == withholding.PHYSICAL_SIZE_FAILED:
            out.append({"slug": slug, "version": a.artifact.split("@", 1)[1],
                        "content_hash": d.get("content_hash"),
                        "design_digest": d.get("design_digest"), "source": "durable"})
    product = s.scalar(select(Product).where(Product.slug == slug))
    if product is not None:
        for pv in s.scalars(select(PatternVersion).where(PatternVersion.product_id == product.id)):
            if withholding.PHYSICAL_SIZE_FAILED in withholding._stored(dict(pv.certificate or {})):
                out.append({"slug": slug, "version": pv.version,
                            "content_hash": pv.release_hash, "source": "withholding"})
    for inc in s.scalars(select(Incident).where(
            Incident.product_slug == slug,
            Incident.signature.like(f"{PHYSICAL_SIZE_HALT}:%"))):
        detail = inc.detail or {}
        for r in measured_releases(detail) + [
                dict(x) for x in (detail.get("withheld_releases") or []) if isinstance(x, dict)]:
            out.append({**r, "slug": slug, "source": f"incident {inc.id}"})
        if detail.get("design_digest_for_audit"):
            out.append({"slug": slug, "version": None, "content_hash": None,
                        "design_digest": detail["design_digest_for_audit"],
                        "source": f"incident {inc.id}"})
    return out


def lift_size_halt(db, *, incident_id: int, physical_test_id: int, actor: str,
                   stepped_up: bool, reason: str, same_design_confirmed: bool = False) -> dict:
    """The one way a physical size halt is lifted: the owner, on qualifying evidence.

    Integrator decision (SECREVIEW 8da830d R28). Called only from the Command Center action
    `physical_size.lift`, after the owner session, CSRF/nonce and a fresh step-up. Refused
    unless every condition holds:

    - the actor is the owner's Command Center session, with a fresh step-up, and a reason;
    - the incident is an open, publication-halting physical size halt;
    - the evidence is a stored sample of the same product, recorded after the halt opened,
      that PASSED as a full physical make of the whole pattern and proved the size (its
      measured size agrees);
    - it was made by an independent, qualified tester (`independent_agreement`), never the
      owner;
    - it was worked against a re-released version: its version AND its content hash differ
      from EVERY release this incident measured (R30), and from every release any other open
      size halt of the product measured;
    - (R31) if its recorded design digest equals the digest of a failed release -- the same
      geometry under another version -- the owner must also confirm `same_design_confirmed`.
      The digest only ever adds this refusal; it never permits anything.

    One transaction (R33): the checks, the resolution, the permanent withholding of EVERY
    measured release (exact slug, version and content hash; one durable `gate.release_withheld`
    row each) and the lift's audit row commit together or not at all."""
    from datetime import timedelta

    from sqlalchemy import select

    from ..core.models import AuditLog, Incident, PhysicalTest, utcnow
    from ..publish import withholding
    from ..quality.tester_programme import independent_agreement

    if not str(actor or "").startswith("owner:cc:"):
        raise SizeHaltLiftRefused("only the owner's Command Center session may lift a size halt")
    if stepped_up is not True:
        raise SizeHaltLiftRefused("lifting a size halt needs the owner's fresh step-up")
    reason = str(reason or "").strip()
    if not reason:
        raise SizeHaltLiftRefused("owner decision reason required")

    def _naive(t):
        return t.replace(tzinfo=None) - (t.utcoffset() or timedelta(0)) if t else None

    with db.session() as s:
        # SECREVIEW b8d3dee R36: the incident row is locked for the whole lift on PostgreSQL,
        # so a concurrent repeat failure cannot append to it unseen or be overwritten by the
        # resolution. SECREVIEW c99dde9 R42: on SQLite this is NOT serialised -- SQLAlchemy
        # drops FOR UPDATE and pysqlite issues no BEGIN before the first write, so the read
        # runs outside the write transaction. Production is PostgreSQL; SQLite is dev/test.
        inc = s.scalar(select(Incident).where(Incident.id == int(incident_id))
                       .with_for_update())
        if (inc is None or inc.resolved or not inc.halts_publication
                or not str(inc.signature).startswith(f"{PHYSICAL_SIZE_HALT}:")):
            raise SizeHaltLiftRefused(f"no open physical size halt {incident_id}")
        row = s.get(PhysicalTest, int(physical_test_id))
        if row is None or row.product_slug != inc.product_slug:
            raise SizeHaltLiftRefused(f"no sample {physical_test_id} of {inc.product_slug}")
        slug, version = inc.product_slug, row.version
        failed = measured_releases(inc.detail)
        if not failed:
            raise SizeHaltLiftRefused(f"size halt {incident_id} names no measured release to "
                                      f"withhold; it cannot be lifted")
        # R35: every release ANY size halt of this product ever measured wrong -- open or
        # resolved, withheld or not -- is refused as evidence.
        others = failed_releases_ever(s, slug)
        m = row.measured or {}
        problems = []
        if row.passed is not True:
            problems.append("the sample did not pass")
        if (m.get("evidence_class") != "full_physical_make" or m.get("whole_pattern") is not True
                or m.get("scope") == "swatch"):
            problems.append("the sample is not a full make of the whole pattern")
        if m.get("size_proof") is not True or m.get("size_agrees") is not True:
            problems.append("the sample's measured size does not agree with the stated size")
        if (m.get("owner_made") or row.tester_ref == "owner"
                or independent_agreement(db, row.tester_ref) is None):
            problems.append("the sample was not made by an independent, qualified tester")
        if not m.get("content_hash"):
            problems.append("the sample names no examined release text")
        else:
            hit = [r for r in failed + others
                   if (r.get("version") and row.version == r.get("version"))
                   or (r.get("content_hash") and m.get("content_hash") == r.get("content_hash"))]
            if hit:
                problems.append(
                    "the sample is of a release a size halt measured at the wrong size ("
                    + ", ".join(sorted({f"{slug}@{r.get('version')}" for r in hit}))
                    + "), not a re-released version")
        # R31, refuse-only, against every failed geometry of the product (R35, R38). A sample
        # with no recorded digest has unknown geometry and is treated as the same (R37).
        digests = {d for d in [(inc.detail or {}).get("design_digest_for_audit")]
                   + [r.get("design_digest") for r in failed + others] if d}
        sample_digest = m.get("design_digest")
        same_geometry = not sample_digest or sample_digest in digests
        if same_geometry and same_design_confirmed is not True:
            problems.append(
                ("the sample records no design digest, so its geometry is unknown"
                 if not sample_digest else
                 "the sample's release has the same geometry as a release measured at the "
                 "wrong size") + "; lifting on it needs same_design_confirmed")
        opened, done = _naive(inc.at), _naive(row.completed_at)
        if done is None or opened is None or done <= opened:
            problems.append("the sample was not recorded after the halt opened")
        if problems:
            raise SizeHaltLiftRefused("evidence does not qualify: " + "; ".join(problems))

        # SECREVIEW c99dde9 R40: withhold EVERY versioned release any size halt of the product
        # ever measured wrong -- this incident's list and `failed_releases_ever` -- that is not
        # already withheld, not only this incident's. A release recorded only on a folded
        # duplicate (`incident_lifecycle.close_duplicates`), or on any future resolve route,
        # is then still withheld for good. Each missing half (the stored record, the durable
        # row) is written; nothing already written is rewritten.
        by_version: dict[str, dict] = {}
        for r in failed + others:
            v = r.get("version")
            if not v:
                continue
            entry = by_version.setdefault(str(v), {"r": r, "durable": False})
            if r.get("source") == "durable":
                entry["durable"] = True
            if not entry["r"].get("content_hash") and r.get("content_hash"):
                entry["r"] = {**entry["r"], "content_hash": r["content_hash"]}
        withheld = []
        for failed_v, entry in by_version.items():
            r = entry["r"]
            failed_hash = str(r.get("content_hash") or "")
            why = (f"physical sample {r.get('physical_test_id')} measured {slug}@{failed_v} "
                   f"(content {failed_hash[:12] or 'unrecorded'}) at the wrong size; size halt "
                   f"{incident_id} was lifted by the owner on {slug}@{version}")
            have = withholding._stored(dict(getattr(withholding._release(s, slug, failed_v),
                                                    "certificate", None) or {}))
            held = {"recorded": withholding.PHYSICAL_SIZE_FAILED in have}
            if not held["recorded"]:
                held = withholding.record_in(s, slug, failed_v,
                                             kind=withholding.PHYSICAL_SIZE_FAILED, reason=why)
            if not entry["durable"]:
                s.add(AuditLog(actor=actor[:64], action=withholding.DURABLE_AUDIT,
                               artifact=f"{slug}@{failed_v}",
                               detail={"kind": withholding.PHYSICAL_SIZE_FAILED, "reason": why,
                                       "content_hash": failed_hash,
                                       "incident": int(incident_id),
                                       "design_digest": r.get("design_digest"),
                                       "stored_record": bool(held.get("recorded"))}))
                withheld.append(f"{slug}@{failed_v}")
        inc.resolved = True
        detail = dict(inc.detail or {})
        detail.update(resolution=(f"lifted by the owner ({actor[:64]}) on sample "
                                  f"{physical_test_id}: a passed full make of {slug}@{version} "
                                  f"by an independent tester at the stated size. Reason: "
                                  f"{reason[:300]}"),
                      resolved_at=utcnow().isoformat(), fixed_in_version=version,
                      withheld_releases=[dict(r) for r in failed],
                      same_design_confirmed=bool(same_geometry and same_design_confirmed))
        inc.detail = detail
        s.add(AuditLog(actor=actor[:64], action="physical.size_halt_lifted_by_owner",
                       artifact=f"{slug}@{version}",
                       detail={"incident": int(incident_id),
                               "physical_test_id": int(physical_test_id),
                               "withheld": withheld, "same_geometry": same_geometry,
                               "reason": reason[:300], "stepped_up": True}))
    return {"incident": int(incident_id), "physical_test_id": int(physical_test_id),
            "slug": slug, "version": version, "lifted": True, "withheld": withheld,
            "same_geometry": same_geometry}


def _route_partial_to_owner(ctx: JobContext, slug: str, version: str, content_hash: str,
                            row_id: int, assessment) -> str:
    """PHYSFIX G3: a PARTIAL sample is the owner's to review; nothing passes it automatically."""
    from sqlalchemy import select

    from ..core.models import OwnerAction

    key = f"physical_review:{slug}@{version}:{row_id}"
    problems = [f.message for f in assessment.findings if f.severity == "REVIEW"]
    with ctx.db.session() as s:
        if s.scalar(select(OwnerAction).where(OwnerAction.requirement_key == key)) is None:
            s.add(OwnerAction(
                requirement_key=key,
                action=(f"Review physical sample {row_id} of {slug}@{version} (content "
                        f"{(content_hash or '')[:12]}), recorded PARTIAL: "
                        + "; ".join(problems)[:600]
                        + ". It does not count as physical evidence. Decide whether the "
                          "pattern needs a fix (a new release and a re-test) or the sample "
                          "needs repeating."),
                reason=("The tester made the object but recorded a problem with it. A "
                        "sample that does not lie flat, does not hold its shape or reports "
                        "a problem is never passed by software."),
                max_cost_cad=0.0, minutes=10,
                consequence_of_delay=(f"{slug}@{version} has no passed physical sample, so "
                                      f"its first-customer size claims stay unresolved."),
                blocks=f"physical evidence for {slug}@{version}"))
    ctx.audit("physical.owner_review", artifact=f"{slug}@{version}",
              detail={"row": row_id, "key": key, "problems": problems})
    return key


def _intake_photo(ctx: JobContext, i: dict) -> dict:
    """Record one physical photo and queue its listing upgrade when rights permit (#64)."""
    from ..publish import physical_upgrade

    rec = physical_upgrade.intake(
        ctx.db, slug=i["slug"], version=i.get("version", ""),
        source=i.get("source", "tester"), sha256=i.get("sha256", ""),
        rights_basis=i.get("rights_basis", ""), taken_by=i.get("taken_by", ""),
        physical_test_id=i.get("physical_test_id"), note=i.get("note", ""),
        unedited=i.get("unedited") is True)
    queued = None
    if rec["may_use"]:
        job = ctx.enqueue("publishing", "assets.physical_upgrade",
                          {"photo_id": rec["photo_id"]},
                          idempotency_key=f"physical_upgrade:{rec['photo_id']}")
        queued = job.id if job is not None else None
    ctx.audit("physical.photo_received", artifact=i["slug"],
              detail={**rec, "upgrade_job": queued})
    return {**rec, "upgrade_job": queued}


@handlers.register("physical.photo")
def handle_physical_photo(ctx: JobContext) -> dict:
    """#64 intake: a tester's or customer's photograph of a finished Brambleloop object.

    Recorded by hash with its rights basis; with a basis on file it becomes an
    `assets.physical_upgrade` task. GREEN: internal writes only; nothing is published.
    """
    return _intake_photo(ctx, dict(ctx.job.inputs or {}))


@handlers.register("assets.physical_upgrade")
def handle_physical_upgrade(ctx: JobContext) -> dict:
    """#64: supplement the listing with the physical photograph and record the baseline.

    The new frame is unapproved until asset truth and the listing-set certificate re-run; the
    changed frame set invalidates the old certificate by fingerprint (#70). GREEN.
    """
    from ..publish import physical_upgrade

    # P0-PHYSICAL-UPGRADE-PROVENANCE: the frame's visual_truth lineage is this job's; it is
    # unapproved (blocked) until asset truth and the listing-set certificate re-run.
    out = physical_upgrade.plan_upgrade(ctx.db, int(ctx.job.inputs["photo_id"]),
                                        today=_mjs_today(ctx),
                                        role=str(ctx.job.inputs.get("role") or "proof"),
                                        lineage=_lineage(ctx, validation_status="blocked"))
    ctx.audit("physical.upgrade_planned", artifact=out.get("slug"), detail=out)
    if out.get("upgraded") and out.get("frame_position") == 1:
        # OPUS2 (P0-PHOTO-ASSET-REVIEW): the photo leads the gallery; review it now rather
        # than at the next hourly sweep.
        ctx.enqueue("asset_truth", "assets.photo_review", {},
                    idempotency_key=f"photo_review:{out.get('slug')}:{out.get('version')}:"
                                    f"{ctx.job.inputs.get('photo_id')}")
    return out


def _hand_on_to_sale_pipeline(ctx: JobContext, out: dict) -> None:
    """ENG-SALE-PIPELINE: an ordinary (not experiment, not controlled) image run that has
    reached an end state enqueues the sale chain's gallery stage -- the image stage's
    successor. Best effort: the hourly sweep re-drives a stalled gallery stage."""
    i = dict(ctx.job.inputs or {})
    if i.get("experiment") or i.get("ns") or i.get("controlled_run_id") or not out.get("run_key"):
        return
    try:
        from ..publish import sale_pipeline as SPL
        from ..visual import image_production

        run = image_production.get_run(ctx.db, out["run_key"])
        if run is None or run["state"] not in SPL.IMAGE_END_STATES:
            return
        SPL.image_run_ended(
            lambda inputs, key: ctx.enqueue(SPL.AGENT, SPL.JOB_TYPE, inputs,
                                            idempotency_key=key),
            slug=run["slug"], version=run["version"], release=run["release"],
            state=run["state"], epoch=int(run.get("restarts") or 0))
    except Exception as exc:  # noqa: BLE001 - the sweep is the safety net
        ctx.audit("sale.pipeline_handoff_failed", artifact=out.get("run_key"),
                  detail={"error": f"{type(exc).__name__}: {str(exc)[:300]}"})


@handlers.register("visual.image_production")
def handle_image_production(ctx: JobContext) -> dict:
    """One stage of the autonomous listing-image workflow (`visual.image_production`).

    Each stage records its inputs, outputs, evidence and cost on the run row, then enqueues
    the next stage under an idempotency key. Every candidate passes the shared gates
    (`visual.candidate_gates`), and nothing is published here. GREEN in shadow: a paid
    generator needs the image_generation gate and the per-gallery spend plan.
    """
    from ..visual import image_production

    def follow(inputs, key):
        child = ctx.enqueue("publishing", "visual.image_production", inputs,
                            idempotency_key=key)
        if child is not None:
            return child
        # JobContext reports a duplicate as None. A dead, cancelled or different
        # job is not a durable continuation of this stage.
        from sqlalchemy import select
        from ..core.models import Job, JobStatus
        from ..queue.durable import fit_idempotency_key

        with ctx.db.session() as session:
            existing = session.scalar(select(Job).where(
                Job.idempotency_key == fit_idempotency_key(key)))
            done_output = existing.outputs if existing is not None else None
            # ENG-GEN-STALL: the run key includes the route; without it every duplicate
            # continuation of a FLUX (~gallery) run read as another run's and raised.
            expected_run = image_production.run_key(inputs["slug"], inputs["version"],
                                                    inputs["release"], inputs.get("ns") or "",
                                                    inputs.get("route") or "")
            done_valid = False
            if isinstance(done_output, dict):
                status = done_output.get("status")
                valid_status = (isinstance(status, str) and
                                (status == image_production.STAGE_STATE.get(inputs["stage"])
                                 or (inputs["stage"] == "retrieve_release"
                                     and status == "awaiting_certified_pattern")
                                 # D-OWNER-SPEND-ORDER: a non-spending wait is a valid
                                 # end of any stage that could have spent
                                 or status == image_production.AWAITING_PRE_IMAGE
                                 or status.startswith("blocked(")))
                next_stage = done_output.get("next")
                expected_stage = inputs["stage"]
                successors = ({image_production._next(expected_stage)}
                              if expected_stage in image_production.STAGE_STATE else set())
                if expected_stage == "fidelity_gate":
                    successors.add("product_generation")
                elif expected_stage == "verification":
                    successors.add("gallery_assembly")
                elif expected_stage == "repair":
                    successors = {"verification"}
                successors.discard(None)
                valid_next = ("next" in done_output and
                              isinstance(next_stage, str) and next_stage in successors)
                done_valid = (done_output.get("run_key") == expected_run
                              and not done_output.get("skipped")
                              and ("stage" not in done_output or done_output["stage"] == inputs["stage"])
                              and (valid_next if "next" in done_output else valid_status)
                              and ("status" not in done_output or valid_status))
            if (existing is None or existing.agent != "publishing"
                    or existing.job_type != "visual.image_production"
                    or existing.inputs != inputs
                    or existing.status not in (JobStatus.PENDING, JobStatus.RUNNING,
                                               JobStatus.FAILED, JobStatus.DONE)
                    or (existing.status == JobStatus.FAILED
                        and existing.attempts >= existing.max_attempts)
                    or (existing.status == JobStatus.DONE and not done_valid)):
                raise RuntimeError("visual continuation is missing, mismatched or terminal; review required")
        return None

    out = image_production.run_stage(ctx.db, dict(ctx.job.inputs), follow=follow)
    _hand_on_to_sale_pipeline(ctx, out)
    if out.get("gallery_certified") is True:
        # IMAGE-E2E: the certified gallery changes the listing package (its image blockers
        # are gone), so the package for this release is re-assembled now, not at the next
        # six-hourly sweep. Before this the recorded package kept saying "gallery
        # incomplete" for up to six hours after the certificate was issued. Internal only.
        i = ctx.job.inputs
        ctx.enqueue("listing", "listing.package",
                    {"slug": i["slug"], "version": i["version"], "release": i["release"]},
                    idempotency_key=f"listing.package:gallery:{out.get('run_key')}"
                                    f":{int(i.get('epoch') or 0)}")
        # IMAGE-AD (D-OWNER-SALE-PIPELINE step 2, D-OWNER-PDF-TEMPLATE): the certified
        # gallery is what the premium PDFs embed, so both editions are rebuilt in the template
        # layout with those frames and re-certified now. One job per certificate record: a
        # redrive or a second certification of the same record enqueues nothing new.
        from . import etsy_ops

        framed = etsy_ops.certified_frames(ctx.db, i["slug"], i["version"],
                                           release=i["release"])
        if framed.get("record_id") and not framed.get("problems"):
            ctx.enqueue("publishing", "assets.build",
                        {"slug": i["slug"], "version": i["version"], "release": i["release"],
                         ILLUSTRATE_INPUT: int(framed["record_id"])},
                        idempotency_key=chain_key("assets", i["slug"], i["version"],
                                                  i["release"],
                                                  f"illustrate:{framed['record_id']}"))
    ctx.audit("visual.image_production", artifact=out.get("run_key"),
              detail={k: out.get(k) for k in ("stage", "status", "next", "skipped", "why")})
    return out


@handlers.register("assets.launch_review")
def handle_launch_review(ctx: JobContext) -> dict:
    """The owner's batch-scoped Launch-0 image review (D-W4-LAUNCH-VISION-BATCH).

    Enqueued only by the owner's step-up activation. It queues each scoped release's
    `assets.build` once, marked for the batch, with a single attempt, so the frame review runs
    under the batch's caps and scope and a bill-unknown call is never resent. It spends nothing
    itself; the batch closes by itself when complete, expired or exhausted."""
    from ..finance import launch_review

    def enqueue(inputs, key):
        return ctx.enqueue("publishing", "assets.build", inputs, idempotency_key=key,
                           max_attempts=1)

    out = launch_review.run(ctx.db, enqueue)
    ctx.audit("launch_review.run", artifact=launch_review.BATCH_ID,
              detail={k: out.get(k) for k in ("ran", "why", "queued", "interrupted",
                                               "no_completed_build")})
    return out


@handlers.register("visual.controlled_experiment")
def handle_controlled_experiment(ctx: JobContext) -> dict:
    """One owner-authorised controlled visual experiment run (`experiments.controlled`).

    Submitted only from the Command Center behind the owner session and step-up. It verifies
    every reference and the prompt by sha256 before any spend, generates within the
    authorization's caps and every existing ceiling, keeps the bytes durably and judges them
    independently. Its output is labelled EXPERIMENT and never publishes. No key is read
    into the job: `gateway.images` reads it from the environment at call time."""
    from ..experiments import controlled

    out = controlled.run_job(
        ctx.db, dict(ctx.job.inputs), job_id=ctx.job.id,
        enqueue=lambda inputs, key: ctx.enqueue("publishing", "visual.image_production",
                                                inputs, idempotency_key=key))
    ctx.audit(controlled.ACTION_RUN, artifact=str(ctx.job.inputs.get("definition_id")),
              detail={k: out.get(k) for k in ("run_id", "ran", "image", "status", "refused",
                                               "why", "image_sha256")})
    return out


@handlers.register("creative.reference_reading")
def handle_reference_reading(ctx: JobContext) -> dict:
    """#116 / #278: construction readings recorded and department decompositions stored.

    Daily. Refused, with the reason, while image_vision is closed; otherwise reads a bounded
    batch of judged listings' first images inside the creative_director ceiling, records each
    reading, and stores each department's decomposition for ideation to read.
    """
    import os

    from ..creative import reference

    out = reference.run(ctx.db, env=dict(os.environ), today=_mjs_today(ctx))
    ctx.audit("creative.reference_reading" if out["ran"] else
              "creative.reference_reading_blocked", detail=out)
    return out


@handlers.register("visual.identity_drift")
def handle_identity_drift(ctx: JobContext) -> dict:
    """#201: the canonical model's identity checked across batches and over time, daily.

    Per-dimension drift share per render batch from the recorded identity verdicts; a
    dimension rising across batches opens a publication-halting incident. UNMEASURED with
    fewer than three batches. GREEN: reads audit rows, writes a reading and incidents.
    """
    from ..visual import drift_series

    out = drift_series.run(ctx.db, today=_mjs_today(ctx))
    ctx.audit("visual.identity_drift", detail={k: out[k] for k in (
        "batches", "frames", "gradual_drift", "measurable", "incidents_opened",
        "incidents_resolved")})
    return {"batches": out["batches"], "measurable": out["measurable"],
            "gradual_drift": [g["dimension"] for g in out["gradual_drift"]],
            "incidents_opened": out["incidents_opened"]}


@handlers.register("physical.upgrade_impact")
def handle_physical_upgrade_impact(ctx: JobContext) -> dict:
    """#64: CTR and conversion before/after each physical-proof upgrade, daily.

    UNMEASURED, with the reason, until a live listing produces outcome rows. GREEN.
    """
    from ..publish import physical_upgrade

    out = physical_upgrade.measure_impact(ctx.db, today=_mjs_today(ctx))
    ctx.audit("physical.upgrade_impact", detail=out)
    return {"upgrades": out["upgrades"],
            "measured": sum(1 for r in out["readings"] if r["impact"] == "measured")}



@handlers.register("model.probe")
def handle_model_probe(ctx: JobContext) -> dict:
    """Ask the model provider whether it can actually serve a request, and record the answer.

    A key is not a capability. The key the owner supplied on 2026-09-19 authenticates and the
    account behind it cannot serve a request, so the build executor's model gate reads this
    probe rather than an environment variable -- and when credits arrive, the next run of this
    cadence opens the gate with nobody having to remember.

    The probe is the smallest call the API accepts, on the cheapest model, checked against the
    monthly ceiling first like every other call. GREEN by the authority matrix: no
    publication, no customer contact, and spend bounded before the request is made.
    """
    from ..gateway import anthropic

    previous = anthropic.last_probe(ctx.db)
    # eng/stale-rebuild-loop: a fresh, uncontradicted success is reused, not re-billed; an
    # owner's on-demand run always asks the provider.
    record = anthropic.probe_if_due(ctx.db, job_id=ctx.job.id,
                                    force=bool((ctx.job.inputs or {}).get("on_demand")))
    ctx.audit("model.probe.ok" if record["ok"] else "model.probe.unavailable",
              detail={k: v for k, v in record.items() if k != "key"})
    if record.get("ok"):
        # W4-ONDEMAND: the provider answers again, so parked model jobs need not sit out their
        # park window, and on a transition (or an owner's on-demand run) the vision and other
        # capability probes are queued at once. Enqueue-only; never fails the probe.
        try:
            from ..ops import on_demand

            record = dict(record, chain=on_demand.after_model_ok(
                ctx.db, previous=previous,
                on_demand=bool((ctx.job.inputs or {}).get("on_demand"))))
        except Exception as exc:  # noqa: BLE001
            record = dict(record, chain_error=type(exc).__name__)
    return record


def _continuity_exclusive(fn):
    """ENG-MEMORY-STREAM: `ops.continuity` and `ops.offsite_archive` never run together.

    Both export the whole database and prove a restore; on 2026-11-27 they ran at once on the
    3-thread pool of the process that also serves web and the scheduler, and it hit 8 GB. The
    body runs inside `continuity.exclusive` (an in-process lock plus the `ops_leases` lease,
    renewed while held). A job that finds it held is handed back to the queue un-counted and
    offered again in `EXCLUSIVE_RETRY_AFTER_S`, rather than failing or sitting on a thread.
    """
    import functools

    @functools.wraps(fn)
    def run(ctx: JobContext) -> dict:
        from ..core import continuity

        holder = continuity.exclusive_holder(f"{ctx.job.job_type}:{ctx.job.id}")
        entered = False
        try:
            with continuity.exclusive(ctx.db, holder):
                entered = True
                return fn(ctx)
        except continuity.ContinuityBusy as exc:
            if entered:
                raise
            ctx.yield_now(str(exc)[:400], retry_after_s=continuity.EXCLUSIVE_RETRY_AFTER_S)
            raise  # pragma: no cover - yield_now always raises

    return run


@handlers.register("ops.continuity")
@_continuity_exclusive
def handle_continuity(ctx: JobContext) -> dict:
    """Export the database portably and prove the export can be restored.

    Requirement 51, and the gap Build 1 wrote into its own baseline: production state was not
    backed up from the application environment. The proof is the point -- a backup nobody has
    restored is a hope, and the previous drill was honest that it had never verified a
    Postgres restore because it needed a scratch database to do it.

    This runs against whatever database it is pointed at, including production, because the
    export format is engine-independent and the scratch target is a local SQLite file. It
    reads; it never writes to the source.

    GREEN by the authority matrix: no publication, no spend, no customer contact. The
    connection string is redacted before anything is recorded.
    """
    from ..core import continuity, workspace

    # The directory holds the export the restore is proved against, so it has to live until
    # `continuity.retain` has read the file -- which is why the whole body is inside the
    # block rather than only the restore. It used to be `tempfile.mkdtemp`, which removes
    # nothing, on a daily cadence, writing a multi-megabyte archive each time.
    with workspace.work_dir(ctx.job.inputs.get("work_dir"),
                            prefix="continuity-") as work:
        proof = continuity.prove_restore(ctx.db, work)
        detail = proof.to_dict()
        detail["source"] = proof.export.source          # already redacted
        detail["bytes"] = proof.export.bytes_written
        detail["work_dir_is_durable"] = False

        ctx.audit("continuity.verified" if proof.ok else "continuity.failed", detail=detail)

        if not proof.ok:
            # A continuity failure is not a log line to scroll past: it means the company's
            # unrecoverable history is not actually recoverable. Raised as a correlated incident
            # so it re-uses the existing P1 machinery -- one incident that counts repeats rather
            # than a new row every scheduled run.
            from sqlalchemy import select

            from ..core.models import Incident

            signature = "continuity.restore_unproven"
            with ctx.db.session() as s:
                existing = s.scalar(select(Incident).where(
                    Incident.signature == signature, Incident.resolved == False))  # noqa: E712
                if existing is None:
                    s.add(Incident(
                        severity="P1", signature=signature,
                        summary="the continuity export could not be restored, so the "
                                "company's non-rederivable history is not recoverable",
                        detail=detail, halts_publication=False))
                else:
                    existing.report_count += 1
                    existing.detail = detail

        # Only a proved export is retained. Keeping one that failed its own restore would put a
        # file nobody can use where the next operator will find it and believe it.
        if proof.ok:
            retained = continuity.retain(ctx.db, proof.export.path, proof.export)
            detail["retained"] = retained
            ctx.audit("continuity.retained", detail=retained)

        # Recorded every run. The archive now survives the container -- it is held in the
        # database, which is what a redeploy and a crash cannot take away. It does not survive
        # the provider disappearing, which is the failure #51 actually names, so the claim stops
        # exactly where the evidence does and the owner queue carries the off-provider decision.
        ctx.audit("continuity.storage_not_offsite", detail={
            "reason": "the retained archive lives in the database it describes, so it survives "
                      "a container replacement, a redeploy and a crash, and not the loss of the "
                      "provider. An off-provider copy needs a bucket and a credential, which is "
                      "an owner decision and is not claimed here.",
            "retained_archives": continuity.RETAINED_ARCHIVES,
        })
        return detail


@handlers.register("seasonal.sentinel")
def handle_seasonal_sentinel(ctx: JobContext) -> dict:
    """Recompute every certified pattern's launch dates and escalate what is at risk.

    Requirements 283, 296, 310, 311, and the owner's instruction after the first run of this
    engine found something: use it continuously rather than rediscovering seasonal timing
    manually. Timing is not a fact anybody establishes once -- a date that was comfortable in
    September is missed in October without anything changing except the date.

    GREEN by the authority matrix: it computes dates and writes audit records. It publishes
    nothing, spends nothing and contacts nobody.
    """
    from datetime import date as _date

    from ..seasonal.leadtime import catalogue_plans

    # `as_of` lets an operator ask what the room looked like, or will look like, on a given
    # day -- and lets a test drive the at-risk branch deterministically instead of waiting for
    # the calendar to produce one. Absent, it is today.
    as_of = ctx.job.inputs.get("as_of")
    room = catalogue_plans(ctx.db, today=_date.fromisoformat(as_of) if as_of else None)
    counts = room["counts"]
    at_risk = [r for r in room["at_risk_or_missed"] if r["status"] == "at_risk"]
    missed = [r for r in room["at_risk_or_missed"] if r["status"] == "missed"]

    ctx.audit("seasonal.assessed", detail={
        "products_scheduled": room["products_scheduled"],
        "counts": counts,
        "calibration": room["calibration"],
        # The rows somebody can still act on, named. A count is not an action.
        "at_risk": [{"slug": r["slug"], "event": r["event"],
                     "days_to_latest": r["days_to_latest"]} for r in at_risk[:20]],
        "missed": [{"slug": r["slug"], "event": r["event"],
                    "recommendation": r["recommendation"]} for r in missed[:20]],
    })

    # Every detector below follows `ops.incident_lifecycle`: a condition that still holds is
    # restated on its open row, and a condition that stopped holding is resolved with the
    # sentence that says why. Signatures carry the event *and its year*, which is what lets
    # tomorrow's run recognise today's row -- and what lets Halloween 2026 close when it
    # passes instead of standing open as Halloween 2027.
    from ..ops import incident_lifecycle as lifecycle
    from ..seasonal.leadtime import next_occurrence, occasion_for
    from ..radar.market import SEASONAL_EVENTS

    today = _date.fromisoformat(as_of) if as_of else _date.today()
    plans = room["plans"]
    plan_for = {(r["slug"], r["event"]): r for r in plans}

    # ---- at risk ----------------------------------------------------------------------
    # An at-risk window is the last one in which reallocating effort changes the outcome, so
    # every at-risk (product, occasion) is raised -- not only the soonest, which opened one
    # new row a day and closed none. Missed windows are not incidents: #297 already decided
    # what happens to them, and the row that was at risk closes carrying that decision.
    wanted = {f"seasonal.at_risk:{r['slug']}:{r['event']}:{r['event_year']}": r
              for r in plans if r["status"] == "at_risk"}

    def _at_risk_resolution(row) -> str:
        parts = row.signature.split(":")
        slug, event = (parts[1:3] + ["", ""])[:2]
        year = parts[3] if len(parts) > 3 else None
        current = plan_for.get((slug, event))
        if current is None and occasion_for(slug) == event:
            # W4-OWNER: the occasion matches, so "not merchandised for it" would be false;
            # what is true is that no certified plan schedules this product any more.
            return (f"{slug} has no seasonal plan this run (it is not a certified product "
                    f"in the catalogue the calendar schedules), so it has no {event} launch "
                    f"window to be at risk in. It is raised again if it is certified and "
                    f"still at risk.")
        if current is None:
            return (f"{slug} is not merchandised for {event} (its occasion is "
                    f"{occasion_for(slug)}), so it has no {event} window to be at risk in. "
                    f"The row was raised when every product was scheduled against every "
                    f"event.")
        key = f"seasonal.at_risk:{slug}:{event}:{current['event_year']}"
        if year is None and key in wanted:
            return f"re-keyed as {key}, which carries the event year; still open there."
        if year is not None and str(current["event_year"]) != year:
            return (f"the {event} {year} occurrence has passed; {slug} is now scheduled "
                    f"for {event} {current['event_year']} ({current['status']}, "
                    f"{current['days_to_latest']} days to its latest launch).")
        if current["status"] == "missed":
            nxt = current.get("next_window") or {}
            return (f"missed for {event} {current['event_year']}: latest effective launch "
                    f"{current['latest_effective_launch']} has passed. Recommendation: "
                    f"{current['recommendation']} -- {current['because']}. Next window: "
                    f"{event} {str(nxt.get('event_date', ''))[:4]}, preferred launch "
                    f"{nxt.get('preferred_launch')}, latest {nxt.get('latest_effective_launch')}.")
        return (f"no longer at risk: {current['status']} with {current['days_to_latest']} "
                f"days to its latest launch ({current['latest_effective_launch']}).")

    with ctx.db.session() as s:
        at_risk_life = lifecycle.reconcile(
            s, "seasonal.at_risk:", lambda row: row.signature in wanted,
            resolution=_at_risk_resolution)
        for signature, r in wanted.items():
            if signature in at_risk_life["still_open"]:
                continue
            lifecycle.open_or_restate(
                s, signature=signature, severity="P2", product_slug=r["slug"],
                summary=(f"{r['slug']} has {r['days_to_latest']} days of runway left for "
                         f"{r['event']} {r['event_year']}: past its preferred launch date "
                         f"and inside the last window where reallocating effort still "
                         f"changes whether a customer can finish the object in time. After "
                         f"the latest effective date the only honest options are pivot, "
                         f"simplify or hold (#297)."),
                detail={"slug": r["slug"], "event": r["event"],
                        "event_year": r["event_year"],
                        "days_to_latest": r["days_to_latest"],
                        "latest_effective_launch": r["latest_effective_launch"]})

    # ---- collection calendar (#123) ---------------------------------------------------
    # The launch-date work above answers "can a customer still finish this"; this answers
    # "did the work that had to happen by now happen", which slips silently -- a phase that
    # is late does not announce itself, it becomes the next phase.
    #
    # Milestone completion is read from audit evidence for the products that target the
    # occasion, and a milestone due before the first such product existed is `preceded`
    # rather than missed. An incident needs all three of: a milestone genuinely missed, a
    # lane that can still reach a customer, and a product that targets the event. Without
    # the last two there is nothing anybody could do about it this cycle.
    from sqlalchemy import select as _select

    from ..core.models import Product
    from ..seasonal.calendar import (
        MILESTONES, collection_calendar, heaviest_launchable_lane, milestone_evidence,
    )

    targets: dict[str, list[str]] = {}
    for r in plans:
        targets.setdefault(r["event"], [])
        if r["slug"] not in targets[r["event"]]:
            targets[r["event"]].append(r["slug"])
    with ctx.db.session() as s:
        created = {p.slug: p.created_at for p in s.scalars(_select(Product).where(
            Product.slug.in_(sorted({x for v in targets.values() for x in v}) or [""])))}

    behind: list[dict] = []
    calendar_state: dict[str, dict] = {}
    for event in SEASONAL_EVENTS:
        event_date = next_occurrence(event.event_date, today)
        slugs = targets.get(event.name, [])
        births = [created[x] for x in slugs if created.get(x) is not None]
        not_before = min(births).date() if births else None
        completed = milestone_evidence(ctx.db, slugs=slugs, event_date=event_date,
                                       today=today)
        calendar = collection_calendar(event.name, event_date, today=today,
                                       completed=completed, not_before=not_before)
        lane = heaviest_launchable_lane((event_date - today).days, today=today)
        calendar_state[event.name] = {"year": event_date.year, "targets": slugs,
                                      "lane": lane, "on_schedule": calendar["on_schedule"]}
        if calendar["missed"]:
            behind.append({"event": event.name,
                           "event_date": event_date.isoformat(),
                           "missed": [m["milestone"] for m in calendar["missed"]],
                           "done": sorted(completed),
                           "targets": slugs,
                           "heaviest_launchable_lane": lane,
                           "raised": bool(slugs and lane),
                           "next_due": calendar["next_due"]})

    raise_behind = {f"seasonal.calendar_behind:{b['event']}:{b['event_date'][:4]}": b
                    for b in behind if b["raised"]}

    def _calendar_resolution(row) -> str:
        parts = row.signature.split(":")
        event = parts[1] if len(parts) > 1 else ""
        year = parts[2] if len(parts) > 2 else None
        state = calendar_state.get(event)
        if state is None:
            return f"{event} is no longer on the seasonal calendar."
        key = f"seasonal.calendar_behind:{event}:{state['year']}"
        if year is None and key in raise_behind:
            return f"re-keyed as {key}, which carries the event year; still open there."
        if year is not None and str(state["year"]) != year:
            return f"the {event} {year} occurrence has passed."
        if not state["targets"]:
            return (f"no certified product is merchandised for {event}, so there is no "
                    f"collection whose milestones could slip. The row was raised from dates "
                    f"alone, including milestones due before this company existed.")
        if not state["lane"]:
            return (f"no product lane can still reach a customer for {event} "
                    f"{state['year']}; the remaining work is next year's, which the "
                    f"compression programme carries.")
        return (f"{event} {state['year']} is on schedule: every milestone due so far has "
                f"audit evidence or fell before the first product for it existed.")

    with ctx.db.session() as s:
        calendar_life = lifecycle.reconcile(
            s, "seasonal.calendar_behind:", lambda row: row.signature in raise_behind,
            resolution=_calendar_resolution)
        for signature, b in raise_behind.items():
            if signature in calendar_life["still_open"]:
                continue
            lifecycle.open_or_restate(
                s, signature=signature, severity="P2",
                summary=(f"{b['event']} {b['event_date'][:4]}: {len(b['missed'])} of "
                         f"{len(MILESTONES)} collection milestones are already past with no "
                         f"evidence ({', '.join(b['missed'][:3])}) while "
                         f"{', '.join(b['targets'][:3])} target it and a "
                         f"{b['heaviest_launchable_lane']} product can still reach a "
                         f"customer. A missed date is a portfolio failure rather than a "
                         f"scheduling detail, and the failure is silent -- a phase that "
                         f"slips becomes the next phase, and the first visible symptom is a "
                         f"product that lists in December (#123)."),
                detail={"behind": [b], "as_of": today.isoformat()})

    ctx.audit("seasonal.calendar_checked", detail={
        "as_of": today.isoformat(),
        "events_behind": [b["event"] for b in behind],
        "events_raised": sorted(b["event"] for b in behind if b["raised"]),
        "resolved": calendar_life["resolved"],
        "events_checked": len(SEASONAL_EVENTS)})

    # The compression programme for every priority occasion, recomputed on the same cadence.
    # This is the half that makes the owner's correction automatic rather than remembered: as
    # a lane's runway closes, the mix moves into the fastest lane still open and the
    # departments that can no longer be finished drop out by themselves. A retirement is
    # recorded as a transition, because "FLAGSHIP closed today" is the sentence a reader
    # needs and "FLAGSHIP is closed" is the one they will misread a fortnight later.
    from ..seasonal import uncertainty
    from ..seasonal.compression import (
        PREPARATION_EVIDENCE, preparation_started, priority_shares, programme,
    )

    occurrence = {e.name: next_occurrence(e.event_date, today) for e in SEASONAL_EVENTS}
    samples = uncertainty.sample_count(ctx.db)
    programmes = []
    overdue_prep: list[dict] = []
    started_by_event: dict[str, dict] = {}
    for name in priority_shares()["shares"]:
        try:
            when = occurrence.get(name)
            started = (preparation_started(ctx.db, event_date=when, today=today)
                       if when else {})
            started_by_event[name] = started
            plan = programme(name, today=today, samples=samples, started=started)
        except Exception as exc:  # noqa: BLE001 - a calendar fault must not stop the sentinel
            ctx.audit("seasonal.compression_failed",
                      detail={"event": name, "error": str(exc)[:300]})
            continue
        late = [dict(row, event=name, event_year=plan["event_date"][:4])
                for row in plan["preparation"] if row["overdue"]]
        overdue_prep.extend(late)
        programmes.append({
            "event": name, "days_away": plan["days_away"], "mode": plan["mode"]["mode"],
            "leading_lane": plan["mix"]["leading_lane"],
            "shares": plan["mix"]["shares"],
            "retired_classes": [r["lane"] for r in plan["retired_classes"]],
            "departments": [a["department"] for a in plan["arenas"]],
            "capacity_share": plan["capacity"]["share"],
            "preparation_started": started,
            "overdue_preparation": [f"{r['lane']}:{r['stream']}" for r in late][:10],
        })
        ctx.audit("seasonal.compression", detail=programmes[-1])

    # One row per (occasion, year, stream): the lanes a stream serves share one start --
    # the earliest -- and one piece of evidence starts it for all of them.
    prep_rows: dict[str, list[dict]] = {}
    for row in overdue_prep:
        prep_rows.setdefault(
            f"seasonal.preparation_late:{row['event']}:{row['event_year']}:{row['stream']}",
            []).append(row)

    def _prep_resolution(row) -> str:
        parts = row.signature.split(":")
        if len(parts) == 3:  # the old shape: lane:stream, with no event in it
            stream = parts[2]
            open_now = [k for k in prep_rows if k.endswith(f":{stream}")]
            if open_now:
                return (f"re-keyed with the event and year as {', '.join(open_now)}; the "
                        f"old signature named a lane and no occasion, so it could never "
                        f"close.")
        else:
            stream = parts[-1]
        event = parts[1] if len(parts) == 5 else None
        year = parts[2] if len(parts) == 5 else None
        if event and year and occurrence.get(event) and str(occurrence[event].year) != year:
            return f"the {event} {year} occurrence has passed."
        for name, started in started_by_event.items():
            if event and name != event:
                continue
            if started.get(stream):
                return (f"{stream} has started: "
                        f"{'/'.join(PREPARATION_EVIDENCE.get(stream, ()))} recorded on "
                        f"{started[stream]}.")
        return (f"{stream} is no longer overdue for any open lane"
                + (f" of {event} {year}" if event else "") + ".")

    with ctx.db.session() as s:
        prep_life = lifecycle.reconcile(
            s, "seasonal.preparation_late:", lambda row: row.signature in prep_rows,
            resolution=_prep_resolution)
        for signature, rows in prep_rows.items():
            if signature in prep_life["still_open"]:
                continue
            first = min(rows, key=lambda r: r["days_until"])
            lifecycle.open_or_restate(
                s, signature=signature, severity="P3",
                summary=(f"{first['stream']} for {first['event']} {first['event_year']} "
                         f"({', '.join(sorted({r['lane'] for r in rows}))}) should have "
                         f"started {abs(first['days_until'])} days ago and nothing shows it "
                         f"has ({'/'.join(first['started_evidence'])}). {first['why']} A "
                         f"product ready on its launch date is late: indexing is not "
                         f"instant, and a listing nobody can find is not a launch."),
                detail={"overdue": rows[:20], "as_of": today.isoformat()})

    ctx.audit("seasonal.incidents_reconciled", detail={
        "at_risk": at_risk_life, "calendar_behind": calendar_life,
        "preparation_late": prep_life})

    return {"products_scheduled": room["products_scheduled"], "counts": counts,
            "at_risk": len(at_risk), "missed": len(missed),
            "collection_calendar_behind": behind,
            "compression": programmes}


@handlers.register("etsy.probe")
def handle_etsy_probe(ctx: JobContext) -> dict:
    """Ask the Etsy API whether these credentials can actually serve a request.

    The owner's condition on the credentials: the gate opens from a successful read, not from
    the variables existing. Etsy v3 refuses the keystring alone -- "Shared secret is required
    in x-api-key header" -- so a half-configured credential is indistinguishable from a
    working one until something asks.

    The smallest sanctioned read: an application ping, which returns an application id and
    nothing about anybody's shop. GREEN by the authority matrix -- read-only, public, no
    publication, no spend, no customer contact.
    """
    from ..intel import etsy_public

    record = etsy_public.probe(ctx.db)
    ctx.audit("etsy.probe.ok" if record["ok"] else "etsy.probe.unavailable",
              detail=record)
    # W4-ETSYCOMM: the search certificate waits on a taxonomy snapshot, and the daily refresh
    # stands aside while the key is refused. When a probe succeeds and no snapshot exists, the
    # refresh is queued now rather than up to a day later. One per day at most (short key:
    # jobs.idempotency_key is varchar(200)); read-only, api_key-only, CA$0.
    if record.get("ok"):
        from ..integrations import etsy_taxonomy

        if etsy_taxonomy.latest(ctx.db) is None:
            from datetime import datetime as _dt, timezone as _tz

            day = _dt.now(_tz.utc).strftime("%Y%m%d")
            queued = ctx.enqueue("listing", etsy_taxonomy.JOB_TYPE, {},
                                 idempotency_key=f"tax-after-probe-{day}")
            record = dict(record, taxonomy_refresh_queued=queued is not None)
    # W4-ONDEMAND: when the owner's re-check succeeds, the taxonomy refresh (skipped if the
    # block above already queued it) and the market-intel captures are queued now, not up to
    # a day later. Only for an on-demand probe (the scheduled one keeps W4-ETSYCOMM's rule
    # above), and at most once per hour.
    if record.get("ok") and (ctx.job.inputs or {}).get("on_demand"):
        try:
            from ..ops import on_demand

            on_demand.after_etsy_ok(ctx.db, trigger="etsy.probe")
        except Exception:  # noqa: BLE001 - a follow-on never fails the probe
            pass
    return record


@handlers.register("mjs.scan")
def handle_mjs_scan(ctx: JobContext) -> dict:
    """Scan the named benchmark catalogue: baseline once, then only what changed.

    The owner's top-priority mandate (#301). Runs whether or not the credential exists: with
    one it observes, without one it reports precisely why it could not and which requirements
    stay unmet. It never substitutes search snippets or fixtures for observation (#224).

    GREEN by the authority matrix: it reads public marketplace data, writes observations and
    queues internal work. It publishes nothing, spends nothing and contacts nobody.
    """
    from ..intel.observe import reclassify, scan_or_explain

    outcome = scan_or_explain(ctx.db)
    if not outcome["ran"]:
        ctx.audit("mjs.scan_blocked", detail=outcome)
        # A scan that did not run this time does not un-store what earlier scans observed:
        # any new or changed listing still waiting for the mission pipeline is carried
        # through it now. Nothing here reads Etsy.
        mission = _run_mjs_mission(ctx)
        return {"ran": False, "reason": outcome["reason"][:200],
                # W4-PRODDIAG: an Etsy credential refusal is named, not left to a dead letter.
                "credential_refused": bool(outcome.get("credential_refused")),
                # WS2 R2: an adaptive-interval deferral (#313) is not an attempt; the scan
                # evidence reads it as such only if the flag survives into the job output.
                "deferred": bool(outcome.get("deferred")),
                "mission": {k: mission[k] for k in ("pending", "processed", "tournaments")},
                "findings": mission.get("findings")}

    # Every scan re-routes the whole stored catalogue through the current pod vocabulary.
    # The scan itself only routes what it read, and it deliberately skips anything whose
    # fingerprint is unchanged -- so without this, widening the vocabulary would reach only
    # the listings the benchmark shop edits afterwards, which is close to none of them. It
    # reads stored titles, makes no Etsy call and usually moves nothing.
    routing = reclassify(ctx.db)
    if routing["moved"]:
        ctx.audit("mjs.reclassified", detail=routing)

    # #98: four of the eight learning domains are answerable from a catalogue somebody has
    # actually read, and until now nothing fed any of them. Recorded here because this is
    # the moment the evidence exists; the other four stay unobserved and say why.
    from ..intel.learning import ingest_benchmark

    learned = ingest_benchmark(ctx.db)
    if learned.get("recorded"):
        ctx.audit("learning.ingested", detail=learned)

    report = outcome["report"]
    ctx.audit("mjs.scanned", detail=report)
    # #214/#309: every new or changed listing the scan just stored becomes a market event and
    # is carried through the mission pipeline (director routing, decomposition, panel gates,
    # lessons, memory, coverage, arena response, breakthrough tournament).
    mission = _run_mjs_mission(ctx)
    return {"ran": True,
            # WS2 R3: Etsy's newest listing modification time this scan read.
            "source_timestamp": report["source_timestamp"]["newest_listing_modified_at"],
            # WS2 R4: Etsy's active-listing count for the anchor, kept per scan.
            "etsy_active_listing_count": report["shop"]["listing_active_count"],
            "listings_known": report["catalogue_coverage"]["listings_known"],
            "new": len(report["changes"]),
            "reclassified": routing["moved"],
            "learning_domains": len(learned.get("recorded") or []),
            "inspected": report["catalogue_coverage"]["listings_inspected"],
            "mission": {k: mission[k] for k in ("pending", "processed", "tournaments")},
            "findings": mission.get("findings")}


def _mjs_today(ctx: JobContext):
    """The date the mission reasons about: the job's `as_of` when a replay names one."""
    from datetime import datetime, timezone

    as_of = (ctx.job.inputs or {}).get("as_of")
    return date.fromisoformat(as_of) if as_of else datetime.now(timezone.utc).date()


def _run_mjs_mission(ctx: JobContext) -> dict:
    """The eight-step MJs pipeline over stored observations (intel.mission_runtime)."""
    from ..intel import mission_runtime

    result = mission_runtime.process(ctx.db, enqueue=ctx.enqueue, today=_mjs_today(ctx))
    result["tournaments"] = sorted({e["tournament_job_id"] for e in result["events"]
                                    if e.get("tournament_job_id")})
    # C-60 (#215): a CONCEPTING gap is consumed -- its same-arena original design starts.
    concepting = mission_runtime.consume_concepting(ctx.db, enqueue=ctx.enqueue,
                                                    today=_mjs_today(ctx))
    result["same_arena_started"] = concepting["started"]
    # C-60 (#211): the director's company-level view, persisted daily and acted on.
    standing = mission_runtime.company_standing(ctx.db, enqueue=ctx.enqueue,
                                                today=_mjs_today(ctx))
    result["company_standing"] = standing["counts"]
    if concepting["started"] or standing["photography_requested"]:
        ctx.audit("mjs.director_actions", detail={
            "same_arena_started": concepting["started"],
            "photography_requested": standing["photography_requested"],
            "counts": standing["counts"]})
    # W4-MJS: the whole stored catalogue, reviews and gallery judgements become findings with
    # provenance, stored as the day's `mjs.findings` reading and published to the lesson bus
    # where radar.score, the creative briefs and the pricing/QA/CX inboxes read them. Reads
    # stored rows only; a failure is audited and never fails the scan that already ran.
    from ..intel import findings as mjs_findings

    try:
        result["findings"] = mjs_findings.refresh(ctx.db, today=_mjs_today(ctx))
        ctx.audit(mjs_findings.KIND, detail=result["findings"])
    except Exception as e:  # noqa: BLE001 - reported, not fatal to the scan
        result["findings"] = {"error": f"{type(e).__name__}: {e}"[:300]}
        ctx.audit("mjs.findings_failed", detail=result["findings"])
    if result["pending"] or result["processed"]:
        ctx.audit("mjs.mission_events", detail={
            "pending": result["pending"], "processed": result["processed"],
            "deferred": result["deferred"], "events": result["events"][:50],
            "cross_category": result["cross_category"],
            "tournaments": result["tournaments"]})
    return result


@handlers.register("intel.benchmark_health")
def handle_intel_benchmark_health(ctx: JobContext) -> dict:
    """#206: resolve the benchmark URL and record its health, never re-pointing to a stranger.

    Without a proven fetch capability every benchmark reads `unverified`. `wrong_shop` or
    `unreachable` opens a P3 incident; a healthy or moved result resolves it.
    GREEN: at most one sanctioned rendered-page read per benchmark; nothing is published.
    """
    from ..intel import mission_runtime

    result = mission_runtime.benchmark_health(ctx.db)
    ctx.audit("mjs.benchmark_health", detail=result)
    return {"checked": result["checked"], "capability": result["capability"],
            "states": [r["state"] for r in result["results"]],
            "incidents_opened": result["incidents_opened"]}


@handlers.register("intel.pod_learning")
def handle_intel_pod_learning(ctx: JobContext) -> dict:
    """#226: every pod's discernment and creativity, computed from rows and stored.

    GREEN: reads pod lessons, mission events, coverage and vetoes; writes readings.
    """
    from ..intel import mission_runtime

    # #316: Brambleloop's own responses -- launches, sales, failures, complaints -- are
    # outcomes on the pods' interpretations, recorded before capability is computed from them.
    responses = mission_runtime.response_outcomes(ctx.db)
    ctx.audit("mjs.response_outcomes", detail=responses)
    result = mission_runtime.pod_capability(ctx.db)
    ctx.audit("mjs.pod_capability", detail=result)
    # C-60 (#210): each cell's opportunity map, persisted beside its capability reading.
    maps = mission_runtime.pod_maps(ctx.db, today=_mjs_today(ctx))
    result["pod_maps"] = sorted(maps["pods"])
    return {"pods": len(result["pods"]), "records": result["records"],
            "judgements": result["judgements"], "pod_maps": result["pod_maps"],
            "measured": sorted(p for p, r in result["pods"].items() if r["measured"]),
            "responses": {k: responses[k] for k in ("interpretations", "responses_launched",
                                                     "state")}}


@handlers.register("creative.benchmark_memory")
def handle_benchmark_memory(ctx: JobContext) -> dict:
    """#86: the creativity benchmark memory, folded daily from judged photographs and stored.

    Reads every `gallery_image_observation` for the commercial attributes the vision
    vocabulary judged (transformation, silhouette strength, characterisation, gift narrative,
    modularity ...), pairs each with the market outcome on file (favourites, a demand proxy)
    and with Brambleloop's own outcomes (UNMEASURED until orders exist), and stores the
    reading. `creative.ideation.lessons` reads it into every tournament and expedition brief.
    UNMEASURED, with the reason, while no judged image carries an attribute -- the judging runs
    behind image_vision. GREEN: reads rows, writes one reading, spends nothing.
    """
    from ..creative import benchmark_memory

    out = benchmark_memory.build(ctx.db, today=_mjs_today(ctx))
    ctx.audit(benchmark_memory.ACTION, detail={
        "state": out["state"], "judged_listings": out["judged_listings"],
        "attributes": sorted(out["attributes"]),
        "brambleloop_outcomes": out["outcomes"]["brambleloop"]["reading"],
        **({"reason": out["reason"]} if not out["measured"] else {})})
    return {"measured": out["measured"], "state": out["state"],
            "judged_listings": out["judged_listings"],
            "attributes": sorted(out["attributes"]),
            "rewarded": [a["attribute"] for a in benchmark_memory.rewarded(ctx.db)]}


@handlers.register("intel.panel_discovery")
def handle_intel_panel_discovery(ctx: JobContext) -> dict:
    """#219 / #268: category leaders found in the API search index join the panel and are scanned.

    Weekly. A shop in the index's top results for two or more target queries is read with
    `getShop` (for its name and its stated market), registered as a non-mandatory benchmark
    with the evidence that put it there, and its catalogue is scanned with the same sanctioned
    reader as the anchor. A market the panel does not yet cover is preferred. From then on
    `mission_runtime.panel_members` counts it and a mechanism shown by it and the anchor
    becomes learnable (#220). GREEN: public reads only; nothing is published or bought.
    """
    import os

    from ..intel import panel_discovery

    result = panel_discovery.discover(ctx.db, env=dict(os.environ))
    ctx.audit("intel.panel_discovered" if result["ran"] else "intel.panel_discovery_blocked",
              detail={k: v for k, v in result.items() if k != "note"})
    return {"ran": result["ran"], "candidates": result["candidates"],
            "joined": [j["key"] for j in result.get("joined", [])],
            "scanned": len(result.get("scanned", [])),
            "markets_observed": result.get("markets_observed", []),
            **({} if result["ran"] else {"reason": result["reason"][:200]})}


@handlers.register("intel.benchmark_refresh")
def handle_intel_benchmark_refresh(ctx: JobContext) -> dict:
    """#165: a new category, strong competitor, new format or market shift -> one purchase ask.

    Weekly, free. Reads the panel's observed listings, the SERP laboratory and the purchased
    library; the first reading is a baseline. Whatever warrants a refresh and is not duplicate
    information becomes an owner action naming one listing and its observed price as the
    maximum cost, never more than `benchmark_refresh.MAX_OPEN` open at once. GREEN: nothing
    is bought here -- buying is the owner's.
    """
    from ..intel import benchmark_refresh

    result = benchmark_refresh.assess(ctx.db, today=_mjs_today(ctx))
    ctx.audit("intel.benchmark_refresh", detail={
        k: result[k] for k in ("as_of", "baseline", "triggers", "duplicates", "raised",
                               "held")})
    return {"baseline": result["baseline"], "triggers": len(result["triggers"]),
            "raised": [r["key"] for r in result["raised"]], "held": len(result["held"])}


@handlers.register("creative.regate")
def handle_creative_regate(ctx: JobContext) -> dict:
    """ENG-ADMIT-TO-BUILD: re-present concepts that waited at the pre-engineering gate on a
    vision judgement, now that a judge may be usable (`creative.concept_judge.choose`).

    Before this, `regate_held` ran only inside the daily seasonal sentinel and the weekly
    tournament and expedition, so a concept approved after a deploy waited up to a day for
    its judgement. Hourly, and once per deploy. A judgement goes through the same budgeted,
    owner-activated, idempotent path as before. No usable judge means nothing is sent, and
    the concept keeps waiting.
    """
    from ..creative import intake as winner_intake

    regated = winner_intake.regate_held(ctx)
    ctx.audit("creative.regate", detail={"regated": regated})
    return {"regated": regated,
            "judged": len((regated or {}).get("radar_judged") or []),
            "vision_usable": bool((regated or {}).get("vision_usable"))}


@handlers.register("mjs.seasonal_sentinel")
def handle_mjs_seasonal_sentinel(ctx: JobContext) -> dict:
    """#311: days to preferred and latest launch for every MJs-derived opportunity.

    At risk: a correlated P2 and the opportunity's work moved to the seasonal band (queued
    there if none exists). Missed: deferred to the next viable event, never an incident.
    GREEN: reads rows, re-prioritises internal jobs, queues internal work.
    """
    from ..intel import mission_runtime
    from ..swarm.orchestrate import priority_for

    today = _mjs_today(ctx)
    result = mission_runtime.seasonal_sentinel(ctx.db, today=today)
    queued = []
    if result["needs_tournament"]:
        from ..core.models import MjsMissionEvent
        from ..creative import breakthrough

        # REL2: one tournament per (pod, arena, target event, ISO week), attached to every
        # event in the group. The old key was (event, day), so each MJs listing in an arena
        # bought the same brief again every day it stayed at risk.
        groups: dict[tuple, list[int]] = {}
        for event_id in result["needs_tournament"]:
            with ctx.db.session() as s:
                ev = s.get(MjsMissionEvent, event_id)
                target = ((ev.seasonal or {}).get("target") or {}).get("event", "")
                group = mission_runtime.tournament_group(ev.pod, ev.arena, target)
            groups.setdefault(group, []).append(event_id)
        iso_year, iso_week, _ = today.isocalendar()
        for (pod, arena, target), event_ids in groups.items():
            event_ids = sorted(event_ids)
            with ctx.db.session() as s:
                ev = s.get(MjsMissionEvent, event_ids[0])
                ref = ev.listing_ref
            inputs = breakthrough.release_brief(ctx.db, arena=arena, pod=pod, listing_ref=ref)
            inputs.update({"mjs_event_id": event_ids[0], "mjs_event_ids": event_ids,
                           "reallocated_by": "mjs.seasonal_sentinel",
                           "seasonal_target": target})
            key = (f"mjs.at_risk:{pod}:{arena}:{target}:"
                   f"{iso_year}-W{iso_week:02d}")[:200]
            job = ctx.enqueue("creative_director", "creative.tournament", inputs,
                              priority=priority_for("mjs.seasonal_sentinel"),
                              idempotency_key=key)
            job_id = job.id if job is not None else None
            if job_id is None:   # already queued this week: attach that one
                from sqlalchemy import select

                from ..core.models import Job

                with ctx.db.session() as s:
                    job_id = s.scalar(select(Job.id).where(Job.idempotency_key == key))
            if job_id is not None:
                with ctx.db.session() as s:
                    for event_id in event_ids:
                        s.get(MjsMissionEvent, event_id).tournament_job_id = job_id
                if job is not None:
                    queued.append(job.id)
    # #309: every entered event's response is walked forward from what the later stages
    # recorded, and winners that waited on a vision judgement are re-presented (C-61).
    from ..creative import intake as winner_intake

    regated = winner_intake.regate_held(ctx, today=today)
    pipeline = mission_runtime.advance_pipeline(ctx.db, today=today)
    ctx.audit("mjs.seasonal_sentinel", detail={**result, "queued": queued,
                                               "pipeline": pipeline["events"][:50],
                                               "regated": regated})
    return {"opportunities": result["opportunities"], "counts": result["counts"],
            "incidents_opened": result["incidents_opened"], "queued": queued,
            "reallocated": sum(len(r["reallocated"]) for r in result["rows"]),
            "pipeline": [{k: e[k] for k in ("event_id", "stopped_at", "winner")}
                         for e in pipeline["events"]], "regated": regated}


# Thumbnail judgements per run. Small on purpose: market_radar's CA$4.00 daily ceiling also
# pays for the benchmark gallery drain, and a SERP laboratory that ate it would starve the
# owner's top-priority mandate to judge thumbnails of listings the company does not track.
SERP_THUMBNAIL_SNAPSHOTS_PER_RUN = 2


def _market_intel_refresh(ctx: JobContext) -> dict:
    """W4-MARKETINTEL: label every proxy, route it to SEO/Creative/Engineering/Learning.

    Reads stored rows only (SERP snapshots, owner-recorded Insights); never a network call.
    A fault here is recorded and never stops the capture's own result.
    """
    from ..intel import market_intel

    try:
        out = market_intel.refresh(ctx.db)
    except Exception as exc:  # noqa: BLE001 - routing must not break the capture
        out = {"error": f"{type(exc).__name__}: {str(exc)[:200]}"}
    # Recorded inside the capture's own audit row (serp.captured / serp.capture_blocked).
    return {k: out.get(k) for k in ("measured_queries", "lessons", "engineering_lessons",
                                    "opportunities", "error") if k in out}


@handlers.register("intel.serp_capture")
def handle_serp_capture(ctx: JobContext) -> dict:
    """Capture the SERP laboratory's target queries from the API search index (#15, #2, #98).

    One `findAllListingsActive` read per target query (sort_on=score) plus a gallery read for
    the top listings; a query captured within the last twenty hours is skipped. Rank is the
    API index's order and is directional; counts are `api_index_count`. Where image_vision
    has been demonstrated, a couple of snapshots per run get their top thumbnails judged by
    the existing vision path under the same budget checks; where it has not, the refusal is
    recorded rather than a composition guessed. Then the search_behaviour learning domain
    is fed from snapshot changes, labelled as a proxy.

    GREEN by the authority matrix: public reads, internal writes, no publication, and model
    spend only through the ceiling-checked gateway.
    """
    from ..intel import learning, serp

    inputs = ctx.job.inputs or {}
    outcome = serp.capture_targets(ctx.db)
    if not outcome["ran"]:
        # W4-MARKETINTEL: the stored snapshots and owner-recorded Insights still route.
        intel = _market_intel_refresh(ctx)
        ctx.audit("serp.capture_blocked", detail={
            "reason": outcome["reason"][:300],
            "credential_refused": bool(outcome.get("credential_refused")),
            "market_intel": intel})
        return {"ran": False, "reason": outcome["reason"][:200],
                "credential_refused": bool(outcome.get("credential_refused")),
                "market_intel": intel}

    thumbnails: list[dict] = []
    limit = int(inputs.get("thumbnail_snapshots", SERP_THUMBNAIL_SNAPSHOTS_PER_RUN))
    for snap in outcome["captured"][:max(0, limit)]:
        judged = serp.score_thumbnails(ctx.db, snap["id"], job_id=ctx.job.id)
        thumbnails.append({k: judged.get(k) for k in
                           ("snapshot", "judged", "refused", "reason", "stopped_by")})
        if judged.get("refused") or judged.get("stopped_by"):
            break

    learned = learning.ingest_search_behaviour(ctx.db)
    if learned.get("recorded"):
        ctx.audit("learning.ingested", detail=learned)

    intel = _market_intel_refresh(ctx)
    ctx.audit("serp.captured", detail={
        "market_intel": intel,
        "captured": [{k: c[k] for k in ("id", "query", "total_count", "ranked")}
                     for c in outcome["captured"]],
        "skipped_recent": len(outcome["skipped_recent"]),
        "failures": outcome["failures"][:20], "thumbnails": thumbnails,
        "basis": outcome["basis"]})
    return {"ran": True, "captured": len(outcome["captured"]),
            "market_intel": intel,
            "skipped_recent": len(outcome["skipped_recent"]),
            "failures": len(outcome["failures"]),
            "thumbnails_judged": sum(t.get("judged") or 0 for t in thumbnails),
            "thumbnails_refused": any(t.get("refused") for t in thumbnails),
            "search_behaviour_recorded": bool(learned.get("recorded"))}


@handlers.register("improve.retrospective")
def handle_improvement_retrospective(ctx: JobContext) -> dict:
    """The weekly machine-readable business retrospective (#100).

    Reports what regressed as prominently as what improved, and names the bottleneck. A
    retrospective that lists only wins is a newsletter, and a newsletter is what a company
    reads instead of noticing.

    GREEN: reads rows and writes an audit record. It changes nothing.
    """
    from ..improve import roi
    from ..improve.bus import compounding
    from ..improve.cells import raise_plateau_defect, retrospective

    report = retrospective(ctx.db)
    report["compounding"] = compounding(ctx.db)
    # #99: what the promoted changes actually returned, against the baselines captured at
    # proposal time. Cost is known on the day and benefit is known later, so benefit is the
    # number nobody goes back for; the retrospective is where somebody reads, so it goes here.
    realised = roi.realised_benefit(ctx.db)
    report["realised_benefit"] = realised
    # #104: a creative plateau is a top-level business defect, so it opens an incident
    # rather than appearing in a paragraph. Opened and closed here, because a defect that
    # never resolves becomes furniture and a company learns to read past it.
    plateau = raise_plateau_defect(ctx.db)
    report["creative_plateau"] = plateau
    ctx.audit("improvement.retrospective", detail=report)
    return {"bottleneck": report["bottleneck"],
            "regressed": report["regressed_cells"],
            "unmeasured": len(report["unmeasured_cells"]),
            "creative_plateau": plateau["verdict"],
            "plateau_incident": plateau["incident"],
            "promotions_assessed": realised["assessed"],
            "returned": len(realised["returned"]),
            "no_return": len(realised["no_return"]),
            "regressed_promotions": len(realised["regressed"]),
            "hit_rate": realised["hit_rate"]}

OWNER_QUEUE_LOCK = 734543617   # pg_advisory_xact_lock key; distinct from every other in src/


def _serialise_owner_queue(s, db) -> None:
    """Hold the owner-queue write lock for this transaction (Postgres: an advisory xact lock;
    SQLite: BEGIN IMMEDIATE), so a concurrent pass waits and then reads this pass's rows."""
    from sqlalchemy import text

    from ..core.db import is_postgres

    if is_postgres(db.engine):
        s.execute(text("SELECT pg_advisory_xact_lock(:k)"), {"k": OWNER_QUEUE_LOCK})
    else:
        s.execute(text("BEGIN IMMEDIATE"))


def _open_owner_actions(s) -> dict:
    from sqlalchemy import select

    from ..core.models import OwnerAction

    return {a.requirement_key: a for a in s.scalars(
        select(OwnerAction).where(OwnerAction.done == False))  # noqa: E712
        if a.requirement_key}


@handlers.register("launch.readiness")
def handle_launch_readiness(ctx: JobContext) -> dict:
    """Assess what stands between this shop and a live customer, and queue what is owner-only.

    The owner-action table has had the directive's columns -- action, reason, maximum cost,
    minutes, consequence of delay -- since the first build, and nothing had ever written to
    them. That was correct: until the catalogue, the imagery, the pricing and the copy
    existed, every blocker was ours, and asking the owner for an Etsy account because it
    would eventually be needed is exactly what the directive forbids. Now the remaining
    blockers really are the owner's, so the system says so itself, on a cadence, instead of
    waiting for someone to ask.
    """
    from sqlalchemy import select

    from ..core.models import OwnerAction
    from . import etsy_ops

    store = ArtifactStore(ctx.job.inputs.get("artifact_dir"))

    # C-80 defect 10 (#54): the rollback plan is rehearsed, per listed release, before it is
    # assessed -- a dry withdrawal round trip that checks the retained certificate, the
    # listing's state and that every deliverable a restore would re-serve is on disk.
    from ..core.models import Listing
    from ..launch import rollback as rollback_mod

    with ctx.db.session() as s:
        releases = sorted({(l.product_slug, l.version) for l in s.scalars(
            select(Listing).where(Listing.state != "withdrawn"))})
    # W4-FIRSTSALE (B5): before the dry rehearsal, bring every listed release's certified
    # deliverables into Postgres -- kept from disk, or re-rendered only when byte-identical
    # to the certified sha256 (anything else is refused and reported, never substituted).
    from ..commerce import deliverables as deliverables_mod

    for slug, v in releases:
        try:
            deliverables_mod.secure_release(ctx.db, slug, v, store=store)
        except Exception as exc:  # noqa: BLE001 - a failed secure is reported by the drill
            ctx.audit("deliverables.secure_failed", artifact=f"{slug}@{v}",
                      detail={"error": f"{type(exc).__name__}: {str(exc)[:300]}"})
    # Retention: only rows kept as certified deliverables, never one a listed, sold or
    # recent release names (`deliverables.retention_plan`); unreadable state prunes nothing.
    try:
        deliverables_mod.prune(ctx.db)
    except Exception as exc:  # noqa: BLE001 - retention never fails the readiness run
        ctx.audit("deliverables.retention_failed",
                  detail={"error": f"{type(exc).__name__}: {str(exc)[:300]}"})
    rehearsed = {f"{slug}@{v}": rollback_mod.rehearse(ctx.db, slug=slug, version=v,
                                                      store=store, job_id=ctx.job.id)["ok"]
                 for slug, v in releases}

    # #195 is a launch-blocking acceptance test, so it is an item of this report and not an
    # endpoint beside it. PROVEN only on a window the rows show was worked unattended; a
    # proof that fails, or cannot be computed, is NOT PROVEN and holds `ready` false.
    # A3-07: computed by the one shared function the owner's launch packet also calls.
    from ..build2 import autonomy
    from ..launch.readiness import launch_assessment

    assessed = launch_assessment(ctx.db, phase=ctx.phase.value,
                                 artifact_dir=ctx.job.inputs.get("artifact_dir"))
    readiness = assessed.readiness
    off_device = assessed.off_device
    ready = assessed.ready

    # Build-2 access gates join the same queue rather than starting a second one beside it.
    # Section 14 is explicit that there is one owner queue, and the reason is arithmetic: two
    # queues means the owner reads whichever they remember. These are capability requests
    # (#223), not launch requirements, so they are queued but do not move `readiness.ready`.
    from ..launch import access
    from ..launch.readiness import LAUNCH_PACKAGE_KEYS, OPENS_LIVE_ETSY_KEYS

    requests = list(readiness.owner_requests()) + access.owner_requests()
    # F-160: an exposed credential is an owner card in the one queue until `rotated_at` is
    # set in `ops.credential_register` -- then the card stops being generated and the
    # closer below retires it. Security, not a launch requirement: `ready` is unchanged.
    from ..ops import credential_register

    requests += credential_register.owner_requests()

    # #54 (C-80 defect 10): "before asking the owner to open/connect live Etsy operations,
    # require ..." -- so while any item of that package is still ours to build, the requests
    # that open live Etsy are withheld from the queue, and the audit says which items held
    # them. The package items themselves stay in `ours_to_do`.
    package_blocked = sorted(r.key for r in readiness.buildable if r.key in LAUNCH_PACKAGE_KEYS)
    withheld: list[str] = []
    if package_blocked:
        withheld = sorted(r.key for r in requests if r.key in OPENS_LIVE_ETSY_KEYS)
        requests = [r for r in requests if r.key not in OPENS_LIVE_ETSY_KEYS]

    queued: list[str] = []
    restated: list[str] = []
    with ctx.db.session() as s:
        # INTEG8: the check below and the insert after it are one serialised transaction. Two
        # readiness passes can run at once (the cadence and an operator-enqueued pass on two
        # worker threads); each read "no open row for this key" before either inserted, and
        # the owner got the same request twice (test_deploy: 40 -> 41 under lock contention).
        _serialise_owner_queue(s, ctx.db)
        # Keyed on the requirement, not on the action's wording. Comparing text worked only
        # while every action was a frozen string: as soon as one derived its figure from the
        # catalogue, a changed number read as a new request and the owner got two entries
        # for one decision. An owner queue that grows by seven a day is a queue nobody reads,
        # and one that lists the same decision twice with different numbers is worse.
        open_actions = _open_owner_actions(s)
        # Actions queued before this column existed are adopted rather than duplicated. The
        # first version of this matched them on their full text, which protects every action
        # whose wording is unchanged and fails for the one that made this fix necessary: the
        # fee request's text moved with the catalogue, so it would have matched nothing and
        # been added beside the row it replaces. Production held exactly that row.
        #
        # So a keyless row is matched on a prefix that no derived figure reaches. The
        # prefixes are asserted distinct by a test, because a prefix match that hit two
        # requests would adopt one row into the wrong decision.
        keyless = [a for a in s.scalars(
            select(OwnerAction).where(OwnerAction.done == False))  # noqa: E712
            if not a.requirement_key]
        for request in requests:
            if request.key in open_actions:
                continue
            for row in keyless:
                if row.action[:ADOPT_PREFIX] == request.action[:ADOPT_PREFIX]:
                    row.requirement_key = request.key
                    open_actions[request.key] = row
                    break

        for request in requests:
            existing = open_actions.get(request.key)
            if existing is not None:
                # Same decision, possibly a different figure. Restate it in place: the owner
                # should see the number they would actually be charged, not two of them.
                if (existing.action != request.action
                        or existing.max_cost_cad != request.max_cost_cad):
                    existing.action = request.action
                    existing.reason = request.reason
                    existing.max_cost_cad = request.max_cost_cad
                    existing.minutes = request.minutes
                    existing.consequence_of_delay = request.consequence_of_delay
                    existing.blocks = request.blocks
                    restated.append(request.key)
                continue
            s.add(OwnerAction(requirement_key=request.key, action=request.action,
                              reason=request.reason,
                              max_cost_cad=request.max_cost_cad, minutes=request.minutes,
                              consequence_of_delay=request.consequence_of_delay,
                              blocks=request.blocks))
            queued.append(request.key)

        # Close what is no longer asked for. Without this the queue only ever grows: a
        # request stops being generated the moment its requirement is satisfied, but the row
        # it created stays open forever, so the owner opens the queue and is asked again for
        # the Etsy shop that exists, the developer app that is working and the model key that
        # is spending money. The owner's standing instruction is "do not ask me to repeat an
        # action already completed", and production was breaking it in four of ten rows.
        #
        # Guarded, because "not requested" and "not assessed" look identical from here. An
        # assessment that produced no requests at all is far more likely to be an assessment
        # that failed than a company with nothing left for its owner to do, and closing the
        # whole queue on that would destroy the record of what was asked.
        closed: list[str] = []
        kept_open_not_ours: list[str] = []
        if requests:
            wanted = {r.key for r in requests}

            # A3-03: default-keep. This closer may close ONLY an action it owns -- a key in
            # READINESS_OWNED_ACTIONS -- and only when that key's own condition re-check,
            # run now, proves the condition cleared. Every other owner action (correction
            # notices, stranded test drafts, spend ceilings, ad scaling, club decisions,
            # Search Visibility readings, improvement cards, Etsy queue items, ...) is closed
            # by the producer that raised it, on its evidence, or by the owner. "Not asked
            # for by this assessment" is no longer read as "satisfied".
            held_by_incident = _owner_actions_held_open_by_incidents(s)
            for key, row in open_actions.items():
                if key in wanted:
                    continue
                if key in held_by_incident:
                    # F-541: an open incident naming this action is its condition, now.
                    continue
                if key in withheld:
                    # withheld is not done: the request is not being made yet, and marking
                    # its earlier row done would read as the owner having completed it
                    continue
                if not readiness_may_close(key, readiness):
                    kept_open_not_ours.append(key)
                    continue
                from ..ops import owner_queue
                owner_queue.close(row, owner_queue.SATISFIED,
                                  "the readiness re-check run now proves its condition cleared")
                closed.append(key)

    # F-593 / F-547: the Etsy owner-only queue from `intel.etsy_surfaces`, adopted into the
    # one owner queue by key. Idempotent; closed only on evidence (see runtime.etsy_ops).
    # F-874: the KYC/tax and payout-settings steps are first-sale blockers, not launch-day
    # chores. They are queued only at the step before first sale (a listing exists on Etsy),
    # never on every daily run of a shadow shop; software never performs them either way.
    first_sale_step = _first_sale_step_reached(ctx.db)
    etsy_queue = etsy_ops.seed_owner_queue(
        ctx.db, defer=frozenset() if first_sale_step["reached"] else DEFERRED_UNTIL_FIRST_SALE)
    etsy_queue["first_sale_step"] = first_sale_step

    # K4 / F-300: the same verdict answered as six separate questions, recorded with it so the
    # owner's visibility view reads which question is a "no" without re-running the assessment.
    try:
        questions = assessed.questions
    except Exception as exc:  # noqa: BLE001 - the grouping never changes `ready`
        questions = {"unreadable": type(exc).__name__}
    # F-281: snapshot each first-30-day review whose day has arrived (idempotent).
    from ..launch import demand as launch_demand

    try:
        reviews_recorded = launch_demand.record_due_reviews(ctx.db)
    except Exception as exc:  # noqa: BLE001 - a review snapshot never blocks the assessment
        reviews_recorded = {"unreadable": type(exc).__name__}
    ctx.audit("launch.assessed", detail={
        "ready": ready,
        "questions": questions,
        "learning_reviews_recorded": reviews_recorded,
        "rollback_rehearsed": rehearsed,
        "launch_package_blocked": package_blocked,
        "owner_requests_withheld_until_package_ready": withheld,
        "ready_before_off_device_proof": bool(readiness.ready),
        "off_device_proof": {k: off_device.get(k) for k in (
            "key", "blocking", "status", "unmet", "window_hours", "evidence", "why")},
        "ours_to_do": [r.key for r in readiness.buildable],
        "blocked_on_owner": [r.key for r in readiness.blocked_on("owner")],
        "blocked_on_integration": [r.key for r in readiness.blocked_on("integration")],
        "owner_actions_added": len(queued),
        "owner_actions_queued": queued,
        "owner_actions_restated": restated,
        "owner_actions_closed": closed,
        "owner_actions_kept_open_not_readiness_owned": kept_open_not_ours,
        "etsy_owner_queue": etsy_queue,
        "capabilities_unavailable": access.unmet_report()["unmet_capabilities"]})

    outstanding = [r.key for r in readiness.outstanding]
    if off_device["status"] != autonomy.PROVEN:
        outstanding.append(autonomy.LAUNCH_ITEM_KEY)
    # #259: the four before-the-first-customer priorities are launch items, each with the
    # blocker its evidence names. #17: whether paid traffic may be bought is read here too, so
    # the launch report says whether the shop is finished enough for ads, not only for buyers.
    from ..commerce import first_hundred, trust

    before = first_hundred.before_the_first_customer(db=ctx.db)
    outstanding += [f"first_hundred:{p}" for p in before["outstanding"]]
    paid = trust.may_scale_ads(ctx.db, disclosure_ok=not any(
        p == "truthful_expectations" for p in before["outstanding"]))
    ctx.audit("launch.first_customer", detail={
        "outstanding": before["outstanding"],
        "blockers": {r["priority"]: r["blocker"] for r in before["priorities"]
                     if not r["ready"]},
        "paid_traffic_may_scale": paid["may_scale"], "paid_traffic_blocking": paid["blocking"]})
    return {"ready": ready, "owner_actions_added": len(queued),
            "owner_actions_closed": closed,
            "outstanding": outstanding,
            "first_customer": {"outstanding": before["outstanding"],
                               "ready": before["ready"], "of": before["of"]},
            "paid_traffic": {"may_scale": paid["may_scale"], "blocking": paid["blocking"]},
            "blocking_items": [{"key": off_device["key"], "status": off_device["status"],
                                "unmet": off_device["unmet"], "why": off_device["why"]}]}


@handlers.register("chain.rebuild")
def handle_chain_rebuild(ctx: JobContext) -> dict:
    """Re-drive the post-certification chain for releases the current chain never reached.

    Certification is keyed per slug and version, correctly: a pattern is certified once. But
    everything *after* certification — assets, pricing, listing, launch, content — can change
    when the code changes, and a product certified under an older chain would otherwise never
    receive any of it.

    Production proved the need. Fifteen products were certified before listing imagery, search
    coverage and the content ecosystem existed. The next cycle ran, reported success, and
    produced nothing, because `gate.certify` had already run for those versions and so the
    downstream work was never enqueued.

    This looks for certified releases with no listing at the current chain version and starts
    them at `listing.draft`. It is idempotent: a release that already has one is left alone.

    C-69 (#172): a job enqueued by the dependency graph carries the exact stale artefacts, the
    old and new fingerprints and the reason; those inputs are honoured (`_targeted_rebuild`),
    and a release withheld by the teardown QA (#163) is never re-driven by either mode.
    """
    if ctx.job.inputs.get("artefacts") or ctx.job.inputs.get("artefact_key"):
        return _targeted_rebuild(ctx)

    from sqlalchemy import select

    from ..core.models import Listing, PatternVersion, Product
    from ..gates.certificate import DOC_VERSION
    from ..publish import withholding
    from .pipeline import _engineered_cir

    # A request that names products (growth.steer's fast lane, #291: `slugs`) is scoped to
    # them. It used to fall through to the whole-catalogue scan, so "start this admitted
    # product's chain now" quietly meant "re-examine every release" (Codex G03). A request
    # naming products none of which exist is an error to record, not a scan.
    requested = ctx.job.inputs.get("slugs")
    scope = set(requested) if requested else None

    with ctx.db.session() as s:
        products = {p.id: p.slug for p in s.scalars(select(Product))}
        if scope is not None:
            known = set(products.values())
            unknown = sorted(scope - known)
            if unknown and not (scope & known):
                ctx.audit("chain.rebuild_refused", detail={
                    "reason": "requested slugs name no product", "slugs": sorted(scope),
                    "source": ctx.job.inputs.get("source")})
                return {"started": [], "scope": sorted(scope), "unknown": unknown,
                        "refused": "requested slugs name no product"}
            products = {pid: sl for pid, sl in products.items() if sl in scope}
        certified = [pv for pv in s.scalars(
            select(PatternVersion).where(PatternVersion.certified == True))  # noqa: E712
            if pv.product_id in products]
        # Current, not merely present. An earlier version of this looked only for *missing*
        # listings and so left every stale one exactly as it was: the fix reached nothing, and
        # a stuttering title stayed on every shipped product through two deploys.
        # Current means built by this chain *from this release*. The chain version catches a
        # code change; the release hash catches a design change, which keeps the same slug
        # and the same version and so is invisible to the chain version alone.
        # What each existing listing was actually built from. Staleness is then a comparison
        # rather than a guess, and the comparison is recorded: a rebuild that says "nothing
        # to do" without showing its reasoning is unfalsifiable from outside the process,
        # and this decision has now been wrong twice.
        built_from = {}
        listed_price: dict[tuple[str, str], float | None] = {}
        for l in s.scalars(select(Listing)):
            built_from[(l.product_slug, l.version)] = \
                f"c{l.chain_version}:{l.release_hash or 'none'}"
            listed_price[(l.product_slug, l.version)] = l.price_cad

    started: list[str] = []
    repriced: list[str] = []
    reasons: dict[str, str] = {}
    withheld_releases: list[str] = []
    for pv in certified:
        slug = products.get(pv.product_id)
        if not slug:
            continue
        # #163 / #228 (C-67, M10): the release's one withholding record, every build-blocking
        # reason on it, with the owner's ruling re-read; the rebuild must not draft the
        # listing any of them refused.
        withheld = withholding.current(ctx.db, slug, pv.version, stage="chain.rebuild")["summary"]
        if withheld:
            reasons[slug] = "withheld: " + str(withheld)[:120]
            withheld_releases.append(f"{slug}@{pv.version}")
            continue
        wanted = f"c{CHAIN_VERSION}:{pv.release_hash or 'none'}"
        actual = built_from.get((slug, pv.version), "missing")
        if actual == wanted:
            # W4-PLACEMATPRICE: a listing current by chain and release can still carry a price
            # its Launch-0 plan no longer gives (mosaic-placemat-pair@1.3.0 was drafted at
            # CA$9.50 on the generic band before CAP-1 put it in Launch-0; the plan is
            # CA$5.00). Re-price it through the release path: pricing.position, then
            # listing.seo and the listing row. Nothing reaches Etsy from here.
            drift = _reprice_on_plan_drift(ctx, slug, pv,
                                           listed_price.get((slug, pv.version)))
            if drift is not None:
                repriced.append(f"{slug}@{pv.version}")
                reasons[slug] = drift
                continue
            reasons[slug] = "current"
            continue
        token = hashlib.sha256(f"{actual}->{wanted}".encode()).hexdigest()[:12]
        # The key names the *transition*, not the destination. Keying it on the destination
        # alone is what stopped the previous fix from delivering itself: the listing had
        # already been built from this release once, so the key was taken, and a listing
        # that went stale for any other reason could never be rebuilt. Keyed this way the
        # job is enqueued once per stale state rather than once per cadence.
        job = ctx.enqueue("listing", "listing.draft",
                          {"slug": slug, "version": pv.version,
                           "release": pv.release_hash or "", "rebuild": token},
                          idempotency_key=chain_key("listing", slug, pv.version,
                                                    pv.release_hash or "", token))
        if job is not None:
            started.append(f"{slug}@{pv.version}")
            reasons[slug] = f"{actual} -> {wanted}: restarted"
        else:
            # Stale, and this exact transition has already been attempted: the key is taken
            # by a job that ran and did not deliver the transition. That is a different
            # situation from a stale listing nobody has tried yet, and reporting them
            # identically is what made this invisible -- the rebuild said "stale" for a
            # product whose rebuild had already run twice and been refused downstream, and
            # from the audit record alone the two were indistinguishable.
            #
            # It is not an error. `assets.build` stopping on blocked imagery is the system
            # working: a listing whose pictures misrepresent the pattern must not proceed.
            # But it means this rebuild cannot fix it, and the thing that can is a code
            # change -- which arrives as a CHAIN_VERSION bump, changing `wanted`, the
            # transition and therefore the key.
            reasons[slug] = (f"{actual} -> {wanted}: already attempted under this chain "
                             f"version and not delivered; a downstream stage refused it")

    # A stored design the code no longer produces, or a certificate issued against a
    # document the writer no longer writes. Restarting at `listing.draft` cannot fix either,
    # because both live *above* certification: the CIR in the database is the stale thing.
    # This is the fifth face of "code changed, the deployed database did not", and the one
    # that broke the previous four fixes' own delivery mechanism.
    redrafted: list[str] = []
    for pv in certified:
        slug = products.get(pv.product_id)
        if not slug:
            continue
        try:
            fresh = _engineered_cir(slug, pv.version)
        except Exception:  # noqa: BLE001 - a design that no longer builds is not a rebuild
            continue
        if fresh is None:
            continue
        # W4-LISTREADY: compared as stored. `cir_json` is the JSON the database holds, and
        # `to_dict()` carries tuples where JSON has lists, so the raw comparison called every
        # engineered design "changed" (materials, provenance) and redrafted it once per
        # fingerprint even when nothing moved. Normalised through the same JSON encoding, a
        # real design change still differs and is still redrafted.
        stale_design = json.loads(json.dumps(fresh.to_dict(), default=str)) != pv.cir_json
        stale_document = (pv.certificate or {}).get("doc_version") != DOC_VERSION
        if not (stale_design or stale_document):
            continue
        job = ctx.enqueue("crochet_engineer", "cir.draft", {"slug": slug},
                          idempotency_key=(f"redraft:{slug}:{fresh.fingerprint}"
                                           f":d{DOC_VERSION}"))
        if job is not None:
            redrafted.append(f"{slug}@{pv.version}"
                             f"{' design' if stale_design else ''}"
                             f"{' document' if stale_document else ''}")

    # Collections are listed under the pseudo-version "collection" rather than a
    # PatternVersion, so they need their own line here or a rebuild leaves the bundle behind.
    collections_started: list[str] = []
    for seed in POOL:
        if not seed.is_bundle:
            continue
        # A collection has no release of its own -- it is its members -- so "built by this
        # chain" is the whole of the check.
        if built_from.get((seed.slug, "collection"), "missing").startswith(
                f"c{CHAIN_VERSION}:"):
            continue
        job = ctx.enqueue("listing", "collection.assemble",
                          {"slug": seed.slug, "family": seed.family},
                          idempotency_key=chain_key("collection", seed.slug, "collection"))
        if job is not None:
            collections_started.append(seed.slug)

    # W4-LISTREADY (R3, R5): a certification halted by an incident is retried once its halt
    # has cleared (once per halt episode), and a Launch-0 release the chain never drafted is
    # drafted -- both through the normal draft/compile/certify gates. Whole-catalogue runs
    # only: a request scoped to named products (`slugs`) does exactly what it names.
    recovery: dict = {}
    if scope is None:
        from . import release_recovery

        from ..products import supply

        for name, step in (("halted_certifications", release_recovery.retry_halted),
                           ("supply", supply.run)):
            try:
                recovery[name] = step(ctx)
            except Exception as exc:  # noqa: BLE001 - recorded, never fails the rebuild
                recovery[name] = {"error": f"{type(exc).__name__}: {str(exc)[:200]}"}
        # ENG-SUPPLY: Launch-0 seeding is the first source of the admission pass; its reading
        # keeps the key every reader of chain.rebuilt already uses.
        recovery["launch0_seed"] = (recovery.get("supply") or {}).get("launch0") \
            or recovery.get("supply")

    ctx.audit("chain.rebuilt", detail={"chain_version": CHAIN_VERSION,
                                       "doc_version": DOC_VERSION,
                                       "certified": len(certified),
                                       "restarted": started[:20],
                                       "restarted_count": len(started),
                                       "redrafted": redrafted[:20],
                                       "redrafted_count": len(redrafted),
                                       "collections_restarted": collections_started,
                                       "withheld": withheld_releases,
                                       "repriced": repriced,
                                       "listings": reasons,
                                       "recovery": recovery})
    return {"chain_version": CHAIN_VERSION, "doc_version": DOC_VERSION,
            "certified": len(certified), "restarted": started,
            "redrafted": redrafted, "collections_restarted": collections_started,
            "withheld": withheld_releases, "repriced": repriced, "recovery": recovery}


def _reprice_on_plan_drift(ctx: JobContext, slug: str, pv, listing_price) -> str | None:
    """Enqueue pricing.position for a current Launch-0 listing priced off its plan, or None.

    The payload is the latest completed `assets.build` output for this release -- the same
    measurement `_targeted_rebuild` re-prices from -- so pricing and everything after it read
    what assets.build measured. Without one, nothing is enqueued and the reason says so (the
    listing stays refused at publication by `release_gates.launch_price_check`). Keyed by the
    drift itself, so one stale price is re-priced once, not once per cadence.
    """
    from sqlalchemy import desc, select

    from ..core.models import Job, JobStatus
    from ..publish.release_gates import launch_price_check

    chk = launch_price_check(slug, listing_price)
    if chk["state"] != "DRIFT":
        return None
    with ctx.db.session() as s:
        built = next((dict(j.outputs or {}) for j in s.scalars(
            select(Job).where(Job.job_type == "assets.build",
                              Job.status == JobStatus.DONE).order_by(desc(Job.id)))
            if (j.outputs or {}).get("slug") == slug
            and (j.outputs or {}).get("version") == pv.version
            and (j.outputs or {}).get("pdf_sha256")), None)
    detail = {"listing_cad": chk["listing_cad"], "plan_cad": chk["plan_cad"],
              "why": chk["why"], "version": pv.version}
    if built is None:
        ctx.audit("chain.reprice_refused", artifact=f"{slug}@{pv.version}", detail={
            **detail, "refused": "no completed assets.build output for this release to "
                                 "re-price from; the listing stays refused at publication"})
        return (f"price plan drift (CA${chk['listing_cad']:.2f} vs plan "
                f"CA${chk['plan_cad']:.2f}): no assets.build output to re-price from")
    token = hashlib.sha256(
        f"reprice:{chk['listing_cad']}->{chk['plan_cad']}".encode()).hexdigest()[:12]
    job = ctx.enqueue("pricing", "pricing.position",
                      {**without_fix_only(built),
                       "release": pv.release_hash or "", "rebuild": token},
                      idempotency_key=chain_key("price", slug, pv.version,
                                                pv.release_hash or "", token))
    ctx.audit("chain.reprice_requested", artifact=f"{slug}@{pv.version}",
              detail={**detail, "stage_job": getattr(job, "id", None)})
    return (f"price plan drift (CA${chk['listing_cad']:.2f} vs plan "
            f"CA${chk['plan_cad']:.2f}): re-priced through pricing.position")


# C-69 (#172): which chain stage re-derives each artefact class. Each stage cascades to the
# stages after it, so a rebuild enqueues the *earliest* stage any stale artefact needs and no
# other -- a stale marketing asset alone restarts pricing (which re-drives the listing, the
# support knowledge, the launch plan, the content and the release bundle from the current
# release), not the certificate.
REBUILD_STAGE: dict[str, str] = {
    "twin": "gate.certify", "geometry_proof": "gate.certify",
    "reverse_result": "gate.certify", "certificate": "gate.certify",
    "pdf": "assets.build", "chart": "assets.build", "visual_truth": "assets.build",
    "pricing": "pricing.position", "listing_copy": "pricing.position",
    "seo": "pricing.position", "support_knowledge": "pricing.position",
    "marketing_asset": "pricing.position", "release_bundle": "pricing.position",
}
STAGE_ORDER = ("gate.certify", "assets.build", "pricing.position")
STAGE_AGENT = {"gate.certify": "quality_director", "assets.build": "publishing",
               "pricing.position": "pricing"}
# How many times the rebuild comes back to collect completion evidence before it raises.
REBUILD_VERIFY_ATTEMPTS = 3
REBUILD_VERIFY_DELAY_MINUTES = 20
from ..ops.rebuild_graph import REBUILD_INCOMPLETE_SIGNATURE  # noqa: E402  (one definition)


# eng/halt-380-verify: the release chain's own refusals -- a real gate saying no, with its
# reason -- that end a targeted rebuild before the outstanding artefacts are rewritten.
# `marketing.blocked` counts only when a reason is not the product's own staleness (#173
# halt, #172 outstanding rebuild): that one is the deadlock the rebuild exists to cure, not a
# gate's verdict. A held launch that queued its evergreen pivot did not end the chain.
GATE_REFUSALS = ("gate.blocked", "gate.release_withheld", "chain.rebuild_refused",
                 "assets.listing_images_blocked", "pricing.refused", "listing.seo_blocked",
                 "launch.held", "marketing.blocked", "childrens.decision_required")
_STALENESS_REASONS = ("halted (#173)", "rebuild outstanding (#172)")


def _attempt_gate_refusal(s, slug: str, version: str, since_job) -> dict | None:
    """The newest real-gate refusal of THIS attempt's chain (audits written by its own first
    pass or any job enqueued after it), or None. No attempt identity, no park."""
    from sqlalchemy import desc, select

    from ..core.models import AuditLog

    try:
        since = int(since_job)
    except (TypeError, ValueError):
        return None
    rows = list(s.scalars(select(AuditLog).where(
        AuditLog.action.in_((*GATE_REFUSALS, "launch.pivot_queued")),
        AuditLog.artifact.in_((f"{slug}@{version}", slug)),
        AuditLog.job_id >= since).order_by(desc(AuditLog.id)).limit(50)))
    pivoted = any(a.action == "launch.pivot_queued" for a in rows)
    for a in rows:
        d = a.detail or {}
        if a.action == "launch.pivot_queued" or (a.action == "launch.held" and pivoted):
            continue
        reasons = [str(x) for x in (d.get("reasons") or d.get("blocking")
                                    or d.get("blocking_image_problems") or [])]
        if a.action == "marketing.blocked":
            reasons = [r for r in reasons if not r.startswith(_STALENESS_REASONS)]
            if not reasons and not d.get("problems"):
                continue
        why = (reasons or [str(d.get("why") or d.get("reason") or d.get("action") or "")])
        return {"gate": a.action, "reasons": [w[:200] for w in why if w][:3] or [a.action],
                "job": a.job_id, "audit_id": a.id}
    return None


def _marketing_followup(ctx: JobContext, slug: str, stale: list, i: dict, verify: int):
    """19h22: re-run this attempt's marketing.schedule once the rest of the chain delivered.

    Production 2026-11-22 (halt 380, after 19h20): every re-armed rebuild ran the whole
    chain, but marketing.schedule runs BEFORE listing.package and assets.build, so at that
    moment the product's bundle, PDF and support rows were still outstanding. The marketing
    rebuild exception (`release_gates.staleness`: only marketing outstanding) did not apply
    and marketing was refused on the product's own staleness (#173, #172). By the verify pass
    everything else had been remade, leaving only marketing_asset outstanding, with nothing
    asking marketing to run again -- so every attempt ended `rebuild-incomplete`.

    When a verify pass finds ONLY marketing_asset outstanding, the attempt's own
    marketing.schedule inputs (same release, launch decision and rebuild token, as launch.plan
    handed them) are run again once per pass.
    The marketing gate is unchanged and judges it as before; a job enqueued after the
    attempt's stage job is what the binding rule already accepts. CA$0, internal drafts only."""
    from sqlalchemy import desc, select

    from ..core.models import Job, JobStatus

    if not stale or not all(str(k).startswith("marketing_asset:") for k in stale):
        return None
    try:
        since = int(i.get("stage_job") or 0)
    except (TypeError, ValueError):
        return None
    if not since:
        return None
    with ctx.db.session() as s:
        rows = list(s.scalars(select(Job).where(
            Job.job_type == "marketing.schedule", Job.status == JobStatus.DONE,
            Job.id >= since).order_by(desc(Job.id)).limit(200)))
        plan_inputs = next((dict(r.inputs or {}) for r in rows
                            if str((r.inputs or {}).get("slug") or "") == slug
                            and (r.inputs or {}).get("rebuild")
                            and not (r.inputs or {}).get("fix_only")), None)
    if plan_inputs is None:
        return None
    # Published content is never retired or rewritten by marketing.schedule (it is kept and
    # listed `published_out_of_plan`, halting the product until someone decides about public
    # content), so a pass whose outstanding names published content asks for nothing.
    try:
        from ..core.models import ContentPiece
        from ..ops import artefacts as _prov

        with ctx.db.session() as s:
            published = {f"marketing_asset:{_prov.marketing_key(slug, c.channel, c.title)}"
                         for c in s.scalars(select(ContentPiece).where(
                             ContentPiece.product_slug == slug))
                         if _prov.content_published(c.state, c.detail)}
        if any(k in published for k in stale):
            return None
    except Exception:  # noqa: BLE001 - unreadable content asks for nothing
        return None
    # Only when the marketing gate's own rebuild exception holds NOW (nothing but this
    # product's own stale marketing, window open): a follow-up the gate would refuse anyway
    # (e.g. published content kept out of plan, another halting row) is not enqueued.
    try:
        from datetime import date as _date

        from ..publish.release_gates import for_marketing as _for_marketing

        g = _for_marketing(ctx.db, slug=slug, version=str(plan_inputs.get("version") or ""),
                           today=(_date.fromisoformat(plan_inputs["as_of"])
                                  if plan_inputs.get("as_of") else None),
                           positioning=plan_inputs.get("positioning"))
        if g["blocks"] and not g.get("only_own_marketing_stale"):
            return None
    except Exception:  # noqa: BLE001 - an unreadable gate asks for nothing
        return None
    try:
        job = ctx.enqueue("growth", "marketing.schedule", plan_inputs,
                          idempotency_key=f"rebuild-mkt-followup:{slug}:{ctx.job.id}:{verify}")
    except Exception as exc:  # noqa: BLE001 - a duplicate (re-delivered pass) is a no-op
        ctx.audit("chain.rebuild_marketing_followup", artifact=slug,
                  detail={"verify": verify, "skipped": type(exc).__name__})
        return None
    ctx.audit("chain.rebuild_marketing_followup", artifact=slug,
              detail={"verify": verify, "outstanding": len(stale),
                      "job": getattr(job, "id", None)})
    return job


def _rebuild_incomplete(ctx: JobContext, slug: str, version: str, *, stale: list,
                        reason: str, fingerprints: dict, checks: int) -> dict:
    """Open or restate `rebuild-incomplete:<slug>` after an attempt's verify checks ran out.

    eng/stale-rebuild-loop: `report_count` counts failed attempts *at this change* (it resets
    when the fingerprints differ). At REBUILD_MAX_ATTEMPTS the row carries `held`, a named
    reason built from what refused the rebuild, and `release_gates.retry_hold_reason` stops
    the daily retry -- a rebuild that cannot succeed is held, not looped."""
    from sqlalchemy import desc, select

    from ..core.models import AuditLog, Incident, utcnow
    from ..ops.rebuild_graph import REBUILD_MAX_ATTEMPTS, reset_legacy_budget

    with ctx.db.session() as s:
        refusal = s.scalar(select(AuditLog).where(
            AuditLog.action.in_(("marketing.blocked", "chain.rebuild_refused")),
            AuditLog.artifact == f"{slug}@{version}").order_by(desc(AuditLog.id)).limit(1))
        refused = ([str(x)[:200] for x in ((refusal.detail or {}).get("reasons") or [])][:3]
                   or ([str((refusal.detail or {}).get("why"))[:200]]
                       if refusal is not None and (refusal.detail or {}).get("why") else [])
                   ) if refusal is not None else []
        sig = f"{REBUILD_INCOMPLETE_SIGNATURE}:{slug}"
        inc = s.scalar(select(Incident).where(Incident.signature == sig,
                                              Incident.resolved.is_(False)))
        summary = (f"{len(stale)} artefact(s) of {slug} still carry a moved input after "
                   f"{checks} rebuild checks: {stale[:5]}")
        reset = None
        if inc is None:
            inc = Incident(severity="P2", signature=sig, halts_publication=True,
                           product_slug=slug, summary=summary[:500], report_count=1,
                           detail={})
            s.add(inc)
        elif (reset := reset_legacy_budget(inc)) is not None:
            # review M-E of 0d2e6cbc: a pre-branch row's count is loop iterations under the
            # bugs this branch fixes, not attempts. This attempt is the first of a fresh,
            # recorded budget; the legacy count and detail are kept in `budget_reset`.
            inc.report_count = 1
        elif (inc.detail or {}).get("fingerprints") != fingerprints:
            inc.report_count = 1                        # a different change: a fresh budget
        else:
            inc.report_count = int(inc.report_count or 1) + 1
        # review M-A: rows written before the slug was filed (production) carry it only in
        # the signature; restating files it, so every slug-keyed reader sees the row.
        inc.product_slug = slug
        attempts = int(inc.report_count or 1)
        detail = {"stale": stale[:50], "reason": reason, "fingerprints": fingerprints,
                  "version": version, "attempts": attempts,
                  "max_attempts": REBUILD_MAX_ATTEMPTS, "refused_by": refused}
        # eng/halt-380-verify: when a real gate of this attempt's own chain refused, the
        # product is PARKED on that gate with its reason. It stays halted (the row keeps
        # `halts_publication`; nothing closes), but a gate's verdict is not corruption, so
        # `incident_lifecycle.systemic_evidence` does not count a parked product toward the
        # company-wide staleness halt. A later attempt with no such refusal un-parks it.
        parked = _attempt_gate_refusal(s, slug, version,
                                       dict(ctx.job.inputs or {}).get("requested_by"))
        if parked is not None:
            parked["at"] = utcnow().isoformat()
            detail["parked"] = parked
        if reset is not None:
            detail["budget_reset"] = reset
        if attempts >= REBUILD_MAX_ATTEMPTS:
            # eng/halt-380-redeploy: the build that reached the cap, so a later deploy can
            # tell a hold of its own code from one filed under earlier code.
            from ..ops.rebuild_graph import _current_deploy
            detail["held_commit"] = str(_current_deploy(s)[0] or "")[:40]
            detail["held"] = (
                f"{attempts} rebuild attempts at this change left {len(stale)} artefact(s) "
                f"stale ({', '.join(sorted({k.split(':', 1)[0] for k in stale}))})"
                + (f"; parked on {parked['gate']}: {'; '.join(parked['reasons'])}"
                   if parked is not None else
                   f"; refused by: {'; '.join(refused)}" if refused else
                   # eng/halt-380: say so when this attempt had no stage job of its own
                   "; no refusal was recorded -- this attempt ran no stage job of its own"
                   if not dict(ctx.job.inputs or {}).get("stage_job") else
                   "; no refusal was recorded -- the stage ran and did not rewrite them"))
            inc.severity = "P1"
        inc.summary = summary[:500]
        merged = dict(inc.detail or {}, **detail)
        if "held" not in detail:
            merged.pop("held", None)          # a fresh budget (new change) is not held
        if "parked" not in detail:
            merged.pop("parked", None)        # this attempt was refused by no gate
        inc.detail = merged
        return detail


def _close_on_verified_rebuild(ctx: JobContext, slug: str, *, completed: list,
                               outstanding: list) -> list[str]:
    """Resolve the incidents a verified, bound rebuild disproves. Returns what it closed."""
    from ..ops import incident_lifecycle
    from ..ops.artefacts import SENTINEL_SIGNATURE

    sigs = [f"{SENTINEL_SIGNATURE}:{k}" for k in completed]
    with ctx.db.session() as s:
        closed = incident_lifecycle.resolve_signatures(
            s, sigs, resolution=("rebuilt and verified: the row was written by this "
                                 "attempt's stage job and records the new fingerprints "
                                 f"(chain.rebuild job {ctx.job.id})")) if sigs else []
        if not outstanding:
            closed += incident_lifecycle.resolve_signatures(
                s, [f"{REBUILD_INCOMPLETE_SIGNATURE}:{slug}"],
                resolution=(f"the outstanding rebuild completed and was verified "
                            f"(chain.rebuild job {ctx.job.id})"))
    return closed


def _close_set_aside(ctx: JobContext, set_aside: dict) -> list[str]:
    """eng/halt-chain: close the sentinel rows of names this pass read RETIRED or SUPERSEDED.

    This is the sweep's own rule (`ops.artefacts.sweep`: publish-unhalt U1 for retired, R1
    for superseded), applied to exactly the names this rebuild was asked about and read with
    the same deterministic check. Without it those rows stayed open until the next hourly
    sentinel happened to run, so a product whose rebuild had verified -- every stale name
    rewritten, its earlier plan's pieces retired by `marketing.schedule` -- still counted
    toward the company-wide halt in the meantime (test_halt_380_live: 12 products' earlier
    pinterest pieces). Each row is closed with the check's reason, never as "rebuilt"."""
    from ..ops import incident_lifecycle
    from ..ops.artefacts import SENTINEL_SIGNATURE

    closed: list[str] = []
    with ctx.db.session() as s:
        for k, why in sorted(set_aside.items()):
            closed += incident_lifecycle.resolve_signatures(
                s, [f"{SENTINEL_SIGNATURE}:{k}"],
                resolution=str(why)[:400])
    return closed


def _targeted_rebuild(ctx: JobContext) -> dict:
    """Rebuild exactly the artefacts the dependency graph named, and prove each one was.

    Reads `ctx.job.inputs`: `product_slug`, `artefacts` (node keys 'class:key'; or the
    per-artefact form `artefact_class`/`artefact_key`), `fingerprints` ({ref: {old, new}}),
    `reason`. Per artefact it records the request (`chain.rebuild_requested`, with the old and
    new fingerprints, the reason and the stage job that will remake it). A later run of the
    same job with `verify` reads the provenance rows back and writes completion evidence per
    artefact (`chain.rebuild_completed`: the row's new inputs, build time and the job that
    wrote it), or raises an incident when the artefacts are still stale after
    REBUILD_VERIFY_ATTEMPTS checks. A withheld release (#163) is refused and audited.
    """
    from datetime import timedelta as _td

    from sqlalchemy import desc, select

    from ..core.models import (ArtefactProvenance, Incident, Job, JobStatus, PatternVersion,
                               Product, utcnow)
    from ..ops import artefacts as provenance

    i = dict(ctx.job.inputs)
    slug = i.get("product_slug") or i.get("slug") or ""
    keys = list(i.get("artefacts") or [])
    if not keys and i.get("artefact_key"):
        keys = [f"{i['artefact_class']}:{i['artefact_key']}"]
    fingerprints = dict(i.get("fingerprints") or {})
    reason = str(i.get("reason") or "")
    verify = int(i.get("verify") or 0)

    with ctx.db.session() as s:
        product = s.scalar(select(Product).where(Product.slug == slug))
        # W4-LISTREADY (N1): the rebuild targets the newest release by version.
        pv = provenance.newest_release(s, product.id) if product is not None else None
        version = pv.version if pv is not None else ""
        release = pv.release_hash or "" if pv is not None else ""
        cir_json = dict(pv.cir_json) if pv is not None else None
        current = provenance.current_from_db(s)
        verdicts = {f"{v.artefact_class}:{v.artefact_key}": v
                    for v in provenance.check(s, current=current)}
        rows = {f"{r.artefact_class}:{r.artefact_key}": r for r in s.scalars(
            select(ArtefactProvenance).where(ArtefactProvenance.product_slug == slug))}
        row_facts = {k: {"inputs": dict(r.inputs or {}), "built_at": str(r.built_at),
                         "job_id": r.job_id, "created_by": r.created_by}
                     for k, r in rows.items()}

    if pv is None:
        ctx.audit("chain.rebuild_refused", artifact=slug,
                  detail={"why": "no stored release for this product", "artefacts": keys})
        return {"targeted": True, "slug": slug, "refused": "no stored release"}
    # #163 / #228 (C-67, M10): every build-blocking reason on the release's one withholding
    # record, the owner's ruling re-read, not a field one stage happened to write.
    from ..publish import release_gates as _rg

    _v, withheld = _rg.rebuild_withheld(ctx.db, slug)       # review L1: one function
    if withheld:
        ctx.audit("chain.rebuild_refused", artifact=f"{slug}@{version}",
                  detail={"why": f"release withheld (#163/#228): {str(withheld)[:200]}",
                          "artefacts": keys, "reason": reason})
        return {"targeted": True, "slug": slug, "version": version, "withheld": True,
                "rebuilt": []}

    fresh_now = [k for k in keys if k in verdicts and verdicts[k].state == provenance.FRESH]

    # C-80 defect 12 (Codex P10): completion evidence is bound to *this* attempt. A row counts
    # as rebuilt only when (a) for every requested reference the row's recorded input equals
    # the fingerprint the request said it must become, and (b) on a verify pass, the row was
    # written by the stage job this attempt enqueued or a job enqueued after it -- never by
    # whatever happened to leave the row fresh before the request.
    def binding(k) -> dict:
        facts = row_facts.get(k) or {}
        inputs = facts.get("inputs") or {}
        # eng/stale-rebuild-loop: a ref the row does not record is not one of its inputs
        # (a sentinel job could name every moved ref in the estate); requiring it made a
        # correctly rebuilt row permanently unbound. Every ref the row does record must
        # read exactly the new fingerprint.
        mismatched = sorted(ref for ref, fp in fingerprints.items()
                            if isinstance(fp, dict) and fp.get("new") and ref in inputs
                            and inputs.get(ref) != fp["new"])
        after = i.get("stage_job") or i.get("requested_by")
        row_job = facts.get("job_id")
        job_bound = (not verify) or (after is not None and row_job is not None
                                     and int(row_job) >= int(after))
        return {"fingerprints_match": not mismatched, "mismatched_refs": mismatched,
                "stage_job": i.get("stage_job"), "requested_by": i.get("requested_by"),
                "row_job": row_job, "job_bound": job_bound,
                "bound": not mismatched and job_bound}

    bindings = {k: binding(k) for k in fresh_now}
    fresh = [k for k in fresh_now if bindings[k]["bound"]]
    unbound = [k for k in fresh_now if not bindings[k]["bound"]]
    # eng/halt-380-verify: a named artefact the provenance check now reads RETIRED (its frame
    # row was dropped by a gallery rebuild, its draft superseded by the current plan, its
    # product a retired slug) is not outstanding: no stage rewrites an artefact that is not
    # there. Counted as outstanding, it failed every verify pass of every attempt, opened
    # `rebuild-incomplete` with "the stage ran and did not rewrite them", and held the
    # product's real marketing rebuild on a non-marketing name. It is set aside, recorded
    # with the check's reason, never counted as completed, and closes nothing by itself.
    retired_now = {k: verdicts[k].retired for k in keys
                   if k in verdicts and provenance.retired(verdicts[k])}
    # eng/halt-chain: a named artefact the check now reads SUPERSEDED was built from a release
    # the product has since moved past. No stage rewrites it -- the chain builds the newest
    # release's artefacts under that release's own keys -- and publication already refuses a
    # superseded release (`publish.release_gates.superseded_release`), which is why the check
    # raises no halting incident for it. Counted as outstanding, it failed every verify pass
    # (production: 11 of winter-village-graphghan's 20 outstanding names), so the product's
    # `rebuild-incomplete` row could never close. It is set aside exactly like a retired name:
    # recorded with the check's reason, never counted as completed, closing nothing by itself.
    superseded_now = {k: verdicts[k].why[:200] for k in keys
                      if k in verdicts and verdicts[k].state == provenance.SUPERSEDED
                      and k not in retired_now}
    stale = [k for k in keys if k not in fresh and k not in retired_now
             and k not in superseded_now]

    if verify:
        for k in fresh:
            ctx.audit("chain.rebuild_completed", artifact=k, detail={
                "product_slug": slug, "version": version, "reason": reason,
                "fingerprints": fingerprints, "evidence": row_facts.get(k),
                "bound": bindings[k], "verified_on_check": verify})
        for k in unbound:
            ctx.audit("chain.rebuild_unbound", artifact=k, detail={
                "product_slug": slug, "version": version, "reason": reason,
                "fingerprints": fingerprints, "evidence": row_facts.get(k),
                "bound": bindings[k], "check": verify,
                "why": "the row reads fresh but was not produced by this attempt's stage "
                       "job, or its inputs are not the fingerprints the request named"})
        if stale and verify < REBUILD_VERIFY_ATTEMPTS:
            _marketing_followup(ctx, slug, stale, i, verify)
            ctx.enqueue("listing", "chain.rebuild", {**i, "artefacts": stale,
                                                     "verify": verify + 1},
                        idempotency_key=(f"rebuild-verify:{slug}:{ctx.job.id}:"
                                         f"{verify + 1}"),
                        run_after=utcnow() + _td(minutes=REBUILD_VERIFY_DELAY_MINUTES))
        elif stale:
            _rebuild_incomplete(ctx, slug, version, stale=stale, reason=reason,
                                fingerprints=fingerprints, checks=verify)
        # eng/stale-rebuild-loop: verified, bound completion evidence closes what it proves --
        # the sentinel row of each artefact this attempt remade, and once nothing is
        # outstanding, the product's rebuild-incomplete row. Nothing is closed on a row that
        # merely reads fresh (unbound) or on a job's say-so.
        # eng/halt-380-verify: retired names alone are no evidence of a delivered rebuild, so
        # a pass that completed nothing and set only retired names aside leaves the product's
        # row to the sentinel's positive-evidence rule rather than closing it here.
        # The sweep's own resolution wording (`ops.artefacts`), so a row closed here reads
        # exactly as the hourly sentinel would have closed it.
        set_aside = {**{k: f"retired, not stale: {w}" for k, w in retired_now.items()},
                     **{k: f"superseded, not stale: {w}" for k, w in superseded_now.items()}}
        closed = _close_on_verified_rebuild(
            ctx, slug, completed=fresh,
            outstanding=stale if (stale or fresh or not set_aside) else sorted(set_aside))
        closed += _close_set_aside(ctx, set_aside)
        ctx.audit("chain.rebuild_verified", artifact=f"{slug}@{version}", detail={
            "completed": fresh, "outstanding": stale, "unbound": unbound, "check": verify,
            "closed": closed, "retired": dict(list(retired_now.items())[:50]),
            "superseded": dict(list(superseded_now.items())[:50]),
            # eng/halt-380-verify: why each outstanding name is still outstanding, as the
            # check reads it now, so a readback can tell "not rewritten" from "refused".
            "outstanding_read": {k: (verdicts[k].state + ": " + verdicts[k].why[:160]
                                     if k in verdicts else "no provenance row")
                                 for k in stale[:20]}})
        return {"targeted": True, "verify": verify, "slug": slug, "completed": fresh,
                "outstanding": stale, "unbound": unbound, "retired": sorted(retired_now),
                "superseded": sorted(superseded_now)}

    classes = {k.split(":", 1)[0] for k in stale}
    unknown = sorted(c for c in classes if c not in REBUILD_STAGE)
    stages = [st for st in STAGE_ORDER if any(REBUILD_STAGE.get(c) == st for c in classes)]
    stage = stages[0] if stages else None
    # W4-PRODFIX (review F1): a sentinel retry (`retry`, its own daily key) is a new attempt
    # at the same change, so its stage keys must move -- with the first attempt's token the
    # stage enqueue hit the refused attempt's key and nothing was rebuilt. Within one retry
    # the token is stable, so a re-run of the same retry job stays idempotent.
    stamp = {"artefacts": sorted(stale), "fingerprints": fingerprints}
    if i.get("retry"):
        stamp["retry"] = str(i["retry"])
    # eng/halt-380: and every *attempt* is a new attempt, whichever door it came through (the
    # sentinel under a new key, a released hold, a legacy restart, growth.steer). Keyed on the
    # artefacts and fingerprints alone, a second attempt at the same change deduplicated onto
    # the first attempt's stage job -- finished, dead or refused -- so it rebuilt nothing and
    # its verify pass (bound to a stage job it never got) could not bind. The attempt's own
    # idempotency key keeps a re-run of the same job idempotent.
    stamp["attempt"] = str(getattr(ctx.job, "idempotency_key", None) or ctx.job.id)
    token = hashlib.sha256(json.dumps(
        stamp, sort_keys=True, default=str).encode()).hexdigest()[:12]
    stage_job = None
    if stage == "gate.certify":
        # eng/halt-chain: the token rides certification too, so certify's listing.draft (and
        # the whole chain after it) runs again for this rebuild instead of deduplicating onto
        # the original chain's finished jobs.
        stage_job = ctx.enqueue(STAGE_AGENT[stage], stage, {"cir": cir_json, "rebuild": token},
                                idempotency_key=f"rebuild-cert:{slug}:{version}:{token}")
    elif stage == "assets.build":
        stage_job = ctx.enqueue(STAGE_AGENT[stage], stage,
                                {"slug": slug, "version": version, "release": release,
                                 "rebuild": token},
                                idempotency_key=chain_key("assets", slug, version, release,
                                                          token))
    elif stage == "pricing.position":
        # Pricing and everything after it read what assets.build measured; the latest
        # completed build's own payload is that measurement.
        with ctx.db.session() as s:
            built = next((dict(j.outputs or {}) for j in s.scalars(
                select(Job).where(Job.job_type == "assets.build",
                                  Job.status == JobStatus.DONE).order_by(desc(Job.id)))
                if (j.outputs or {}).get("slug") == slug
                and (j.outputs or {}).get("version") == version
                and (j.outputs or {}).get("pdf_sha256")), None)
        if built is None:
            stage = "assets.build"
            stage_job = ctx.enqueue("publishing", stage,
                                    {"slug": slug, "version": version, "release": release,
                                     "rebuild": token},
                                    idempotency_key=chain_key("assets", slug, version,
                                                              release, token))
        else:
            stage_job = ctx.enqueue(STAGE_AGENT[stage], stage,
                                    {**without_fix_only(built),
                                     "release": release, "rebuild": token},
                                    idempotency_key=chain_key("price", slug, version,
                                                              release, token))
    for k in stale:
        ctx.audit("chain.rebuild_requested", artifact=k, detail={
            "product_slug": slug, "version": version, "reason": reason,
            "fingerprints": fingerprints, "old_inputs": (row_facts.get(k) or {}).get("inputs"),
            "stage": REBUILD_STAGE.get(k.split(":", 1)[0]), "enqueued_stage": stage,
            "stage_job": getattr(stage_job, "id", None)})
    for k in fresh:
        ctx.audit("chain.rebuild_completed", artifact=k, detail={
            "product_slug": slug, "version": version, "reason": reason,
            "fingerprints": fingerprints, "evidence": row_facts.get(k),
            "bound": bindings[k], "already_fresh": True})
    if stale:
        # the verify pass carries the attempt it must bind completion to
        ctx.enqueue("listing", "chain.rebuild", {**i, "artefacts": stale, "verify": 1,
                                                 "stage_job": getattr(stage_job, "id", None),
                                                 "requested_by": ctx.job.id},
                    idempotency_key=f"rebuild-verify:{slug}:{ctx.job.id}:1",
                    run_after=utcnow() + _td(minutes=REBUILD_VERIFY_DELAY_MINUTES))
    return {"targeted": True, "slug": slug, "version": version, "reason": reason,
            "requested": stale, "already_fresh": fresh, "stage": stage,
            "retired": sorted(retired_now), "superseded": sorted(superseded_now),
            "fresh_but_unbound": unbound,
            "stage_job": getattr(stage_job, "id", None), "unknown_classes": unknown}


@handlers.register("ops.policy_watch")
def handle_policy_watch(ctx: JobContext) -> dict:
    """Check how old this company's reading of Etsy's rules is, and block what it must.

    Requirement 39. Fetches only through a sanctioned endpoint (W4-GATESI: the Help Center
    article API, `gates.policy_reader`); etsy.com/legal is never fetched, and a
    cadence that fails on every run because a dependency is absent is a dead letter with a
    schedule. What it does is the part that does not need the network — notice that a reading
    is stale or missing, and open a blocking incident for the workflows that reading governs.

    The incident is per source and opened once. A blocking incident re-raised every six hours
    is an alert people filter, which is the same as no alert but with more rows.

    GREEN by the authority matrix: it reads its own tables, makes read-only GETs of a public
    sanctioned API, writes audit rows and opens incidents. It publishes nothing and spends
    nothing.
    """
    from sqlalchemy import select

    from ..core.models import Incident, utcnow
    from ..gates.platform_policy import MAX_AGE_DAYS, POLICY_SOURCES, freshness
    from ..gates import policy_knowledge

    # A reading recorded in the repository (dated, sourced, digested, with its basis declared)
    # is a reading: seeded once for a source nobody has ever read, never over a page reading,
    # and reported stale on the same 30-day rule as any other snapshot.
    seeded = policy_knowledge.seed_snapshots(ctx.db)
    # W4-GATESI: the watched sources that live in Etsy's Help Center are read through its
    # public article API (sanctioned, robots-allowed, no browser); etsy.com/legal stays a
    # person's reading because DataDome refuses automated clients and is never evaded.
    from ..gates import policy_reader

    if not policy_reader.enabled():
        help_center = {"skipped": "not the hosted container and BRAMBLELOOP_POLICY_READER "
                                  "is not 1: no network read from a test or laptop"}
    else:
        try:
            help_center = policy_reader.read_help_center(ctx.db)
        except Exception as exc:  # noqa: BLE001 - a reader fault must not stop the watch
            help_center = {"error": f"{type(exc).__name__}: {str(exc)[:200]}"}
    # W4-B2GATE2: per etsy.com/legal source, what software may read (robots.txt; Etsy's Help
    # Center articles that link the page, as change signals) and why the page itself needs a
    # person. Never fetches a legal page; never opens the gate.
    if not policy_reader.enabled():
        access = {"skipped": "no network read from a test or laptop"}
    else:
        try:
            from ..gates import policy_access

            got = policy_access.assess(ctx.db)
            access = {"changed_companions": got["changed_companions"],
                      "robots_read": got["robots_read"],
                      "machine_signal": {k: v["machine_signal"]
                                         for k, v in got["sources"].items()}}
        except Exception as exc:  # noqa: BLE001 - evidence gathering must not stop the watch
            access = {"error": f"{type(exc).__name__}: {str(exc)[:200]}"}
    report = freshness(ctx.db)
    unread = list(report["never_checked"])
    stale = [e["source"] for e in report["stale"]]
    needs_attention = unread + stale

    opened: list[str] = []
    resolved: list[str] = []
    with ctx.db.session() as s:
        open_signatures = {
            i.signature for i in s.scalars(select(Incident).where(
                Incident.resolved == False))  # noqa: E712
        }
        # A policy incident closes only with the evidence that opened it reversed: the source
        # now has a current snapshot. The resolution names the snapshot and its basis.
        current = {e["source"]: e for e in report["current"]}
        for inc in s.scalars(select(Incident).where(Incident.resolved == False)):  # noqa: E712
            if not inc.signature.startswith("policy_stale:"):
                continue
            source = inc.signature.split(":", 1)[1]
            if source in current:
                detail = dict(inc.detail or {})
                detail["resolution"] = (f"{source} read on {current[source]['checked_on']} (version {current[source]['version']}); "
                                        f"the watch reports it current")
                detail["resolved_at"] = utcnow().isoformat()
                inc.detail = detail
                inc.resolved = True
                resolved.append(source)
        for source in needs_attention:
            signature = f"policy_stale:{source}"
            if signature in open_signatures:
                continue
            affects = ", ".join(POLICY_SOURCES[source][1])
            why = ("has never been read" if source in unread
                   else f"was last read more than {MAX_AGE_DAYS} days ago")
            s.add(Incident(
                severity="P2", signature=signature,
                summary=(f"Etsy {source.replace('_', ' ')} {why}. Until it is, "
                         f"{affects} cannot be certified against current policy, and a new "
                         f"asset or product class cannot be enabled (#35, #39)."),
                halts_publication=False,
                detail={"source": source, "url": POLICY_SOURCES[source][0],
                        "affects": list(POLICY_SOURCES[source][1]),
                        "owner_action": ("connect a policy reader, or read the page and "
                                         "record the snapshot by hand"),
                        "freshness": report}))
            opened.append(source)

    # #39: a material change -- a digest difference from the previous reading -- opens one
    # blocking incident per source until somebody records it reviewed and tested. The
    # incident halts publication; `release_gates.staleness` and `check_new_class` refuse on
    # the same unreviewed change, so the block is enforced where the workflows run.
    from ..gates.platform_policy import CHANGE_SIGNATURE, unreviewed_changes
    from ..ops import incident_lifecycle as lifecycle

    changed = {f"{CHANGE_SIGNATURE}{c['source']}": c for c in unreviewed_changes(ctx.db)}
    with ctx.db.session() as s:
        change_life = lifecycle.reconcile(
            s, CHANGE_SIGNATURE, lambda inc: inc.signature in changed,
            resolution="the material policy change was reviewed and the affected workflows "
                       "re-tested (review recorded on the snapshot)")
        changes_opened = []
        for signature, c in changed.items():
            _row, new = lifecycle.open_or_restate(
                s, signature=signature, severity="P1", halts_publication=True,
                summary=(f"Etsy {c['source'].replace('_', ' ')} changed materially "
                         f"(reading {c['checked_on']}, version {c['version']}). "
                         f"{', '.join(c['affects'])} are blocked until the change is "
                         f"reviewed and tested (#39)."),
                detail=c)
            if new:
                changes_opened.append(c["source"])

    ctx.audit("policy.watched", detail={
        "changes_opened": changes_opened, "changes_resolved": change_life["resolved"],
        "all_fresh": report["all_fresh"], "never_checked": unread, "stale": stale,
        "incidents_opened": opened, "incidents_resolved": resolved, "seeded": seeded["seeded"],
        "blocked_workflows": report["blocked_workflows"],
        "help_center": {k: help_center.get(k) for k in ("read", "failed", "external", "error",
                                                       "skipped") if k in help_center},
        "legal_access": access})

    return {"all_fresh": report["all_fresh"], "never_checked": unread, "stale": stale,
            "changes_opened": changes_opened, "changes_unreviewed": sorted(
                c["source"] for c in changed.values()),
            "incidents_opened": opened, "incidents_resolved": resolved, "seeded": seeded["seeded"],
            "blocked_workflows": report["blocked_workflows"],
            "help_center": {k: help_center.get(k) for k in ("read", "failed", "external",
                                                             "error", "skipped")
                            if k in help_center},
            "note": ("Help-Center-hosted sources are read through Etsy's public Help Center "
                     "article API (gates.policy_reader). etsy.com/legal is not fetched: direct "
                     "retrieval is refused by Etsy's bot protection (recorded in "
                     "gates.policy_knowledge.RETRIEVAL_BLOCK). It seeds the repository's dated "
                     "reading of a source nobody has read, and otherwise reports staleness "
                     "honestly.")}


@handlers.register("build.tick")
def handle_build_tick(ctx: JobContext) -> dict:
    """The never-idle build loop's heartbeat, running in the deployed worker.

    Reconciles the task graph against the registry and the owner gates, then reports what is
    ready, what is parked and whether the loop is actually moving. It deliberately does *not*
    write code -- that is what a session does. What it does is make the decision about *what
    to work on next* survive the session ending, which is the part that used to live in a
    conversation and evaporate with it.

    A gate that opened since the last tick un-parks its requirements here, with nobody having
    to remember. A loop that has completed nothing while work is ready raises an incident; a
    loop that has completed nothing because everything is parked does not, because those are
    opposite situations that look identical from outside.

    GREEN by the authority matrix: it reads the registry, writes its own tables and may open
    an incident. It publishes nothing, spends nothing and contacts nobody.
    """
    from ..build2 import executor

    synced = executor.sync(ctx.db)
    snapshot = executor.queue(ctx.db)
    health = executor.watchdog(ctx.db)

    # The canonical-model approval is *derived* here rather than only raised by the build
    # that produced the pack, because a question raised by an event survives exactly as
    # long as nothing else touches it. The readiness assessment closed this one, and the
    # pack build does not run again once a pack is on file -- so the row stayed shut with
    # a ready pack sitting behind it and nothing to reopen it. A condition that is still
    # true should keep asking; that is what a tick is for.
    _reconcile_canonical_model_action(ctx.db)

    if synced["unparked"]:
        executor.record(
            ctx.db, kind="unpark",
            summary=(f"{len(synced['unparked'])} requirements un-parked because their gate "
                     f"opened: {synced['unparked'][:10]}"),
            detail={"requirement_ids": synced["unparked"],
                    "gates_open": synced["gates_open"]})

    # Three verdicts, three responses. Only a claimed task that made no progress is an
    # incident. Ready work nobody has claimed is waiting for a build session -- the deployed
    # worker does not write code -- so it becomes an operator note naming where to start,
    # not a P2 about how often somebody opens a session. Every other verdict closes a stall
    # that is open, and says why it closed.
    from ..ops import incident_lifecycle

    operator_note = None
    lifecycle: dict = {}
    with ctx.db.session() as s:
        if health.get("alarm"):
            held = health.get("in_progress") or []
            incident_lifecycle.open_or_restate(
                s, signature="build.stalled", severity="P2",
                summary=(f"Build work was claimed and nothing has been completed in "
                         f"{health['window_hours']} hours "
                         f"({health.get('claims_in_window', 0)} claim(s) in the window, "
                         f"{len(held)} task(s) in progress: "
                         f"{[h['requirement_id'] for h in held][:10]}). A claim is a "
                         f"promise to make progress; a claim with no completion is a "
                         f"worker that took the task and stopped."),
                detail={"watchdog": health, "next": health.get("next")})
        else:
            verdict = health.get("verdict")
            top = (health.get("next") or {}).get("requirement_id")
            if verdict == executor.AWAITING_BUILD_SESSION:
                operator_note = (f"{health['ready_total']} requirements are ready and none "
                                 f"is claimed; the next build session should start with "
                                 f"#{top}.")
            reason = {
                "moving": (f"the loop is moving: {health.get('completions_in_window')} "
                           f"completion(s) in the last {health.get('window_hours')} hours"),
                executor.AWAITING_BUILD_SESSION: (
                    f"no task is claimed, so nothing is stalled: {health.get('ready_total')} "
                    f"requirements are ready and waiting for a build session (the deployed "
                    f"worker does not write code). Top ready: #{top}"),
                "waiting_on_owner": ("nothing is ready: every remaining requirement is "
                                     "parked on a gate, which is waiting rather than a stall"),
                "finished": "nothing is ready, parked or in progress: the queue is empty",
            }.get(verdict, f"watchdog verdict is {verdict!r}, which is not a stall")
            lifecycle = incident_lifecycle.reconcile(
                s, "build.stalled", lambda _row: False, resolution=reason)
        # F-134: the second, lower-severity alarm -- ready work left unclaimed with no
        # completion for N windows. Opened (or restated) while true; closed otherwise.
        if health.get("idle_alarm"):
            incident_lifecycle.open_or_restate(
                s, signature="build.idle", severity=executor.IDLE_STALL_SEVERITY,
                summary=(f"{health.get('ready_total')} requirements are ready and none has "
                         f"been claimed or completed for {health.get('idle_hours')} hours "
                         f"(alarm at {health.get('idle_stall_hours')}). Top ready: "
                         f"#{(health.get('next') or {}).get('requirement_id')}."),
                detail={"watchdog": health, "next": health.get("next")})
        else:
            idle_closed = incident_lifecycle.reconcile(
                s, "build.idle", lambda _row: False,
                resolution=(f"no longer idle: watchdog verdict {health.get('verdict')!r}"))
            lifecycle = {**lifecycle, "resolved": list(lifecycle.get("resolved") or [])
                         + list(idle_closed.get("resolved") or [])}

    ctx.audit("build.ticked", detail={
        "ready": snapshot["ready_total"], "parked": snapshot["parked_total"],
        "blocked": snapshot["blocked_total"], "done": snapshot["done_total"],
        "unparked": synced["unparked"], "verdict": health["verdict"],
        "next": (snapshot["next"] or {}).get("requirement_id"),
        "operator_note": operator_note,
        "stall_resolved": lifecycle.get("resolved") or []})

    return {"ready": snapshot["ready_total"], "parked": snapshot["parked_total"],
            "blocked": snapshot["blocked_total"], "done": snapshot["done_total"],
            "parked_by_gate": snapshot["parked_by_capability"],
            "unparked": synced["unparked"],
            "next": snapshot["next"], "watchdog": health,
            "operator_note": operator_note}


@handlers.register("creative.blinded")
def handle_creative_blinded(ctx: JobContext) -> dict:
    """Judge this catalogue against the observed human one, blinded (#94).

    Monthly rather than weekly. Creative capability does not change in a week, and a
    measurement that costs real money every seven days becomes a line item somebody
    eventually switches off -- which is worse than a slower measurement that survives.

    GREEN: it reads its own catalogue and an already-observed benchmark, spends model budget
    bounded by the monthly ceiling, and writes a row. It publishes nothing and contacts
    nobody. If the ceiling is close it judges fewer pairs and says so; a run that reports
    `unmeasured` because it could not afford the floor is the correct outcome, not a failure.
    """
    from ..creative import blinded
    from ..creative.audit import catalogue_concepts
    from ..gateway import failover

    # The tier the task is routed to, rather than a model named here. Routing decides which
    # model answers which question and prices it; a handler picking its own would make the
    # ceiling's estimate a guess about a different call than the one being made.
    # W-8: the declared tier first, an approved *stronger* fallback when it is down and the
    # money fits, PARK (retry with backoff) when neither -- never a weaker model.
    gateway = failover.job_gateway(ctx.db, blinded.TASK, registry=ctx.registry,
                                   agent="creative_director", job_id=ctx.job.id)

    concepts = catalogue_concepts()
    try:
        result = blinded.run(ctx.db, concepts, gateway=gateway,
                             agent="creative_director",
                             max_pairs=blinded.MIN_PAIRS)
    except blinded.RunRefused as e:
        ctx.audit("creative.blinded_refused", detail={"reason": str(e)[:300]})
        return {"ran": False, "reason": str(e)[:200]}

    ctx.audit("creative.blinded", detail=result)
    return {"ran": True, "verdict": result["verdict"], "judged": result["pairs_judged"],
            "cost_cad": result["cost_cad"], "valid": result["valid"],
            "gateway_spend_cad": gateway.spend_cad()}


TOURNAMENT_ACTION = "creative.tournament"


@handlers.register("creative.tournament")
def handle_creative_tournament(ctx: JobContext) -> dict:
    """#3's staged tournament, run at its specified scale against one proven arena.

    The expedition asks "what could we make for this occasion" with a handful of deep
    concepts. This asks the harder question the owner put: **is there a Brambleloop answer to
    a proven arena we have no answer to at all**, and it asks it with a field wide enough
    that the answer is not an artefact of the sample.

    Three things make the number mean something this time.

    **The field is wide and cheap.** Roughly eighty concepts at the cheap tier, about CA$0.27,
    because the funnel's whole shape is to spend little across a wide field and concentrate
    cost after it has been cut. Eighty deep-tier concepts would cost nine times as much to
    learn the same thing.

    **It is one arena, not twelve.** A field spread across every department puts two or three
    concepts against each of them, which cannot support a comparison against anything.
    Breadth comes from the wheel moving the arena between cycles -- and the wheel reserves
    45% of its slots for Christmas, so the priority programme gets depth rather than a turn.

    **The gauntlet has something to fire on.** Our catalogue has no garments, so novelty
    against *us* is automatic and `sameness` cannot fire -- which is why the first
    expedition survived 18 of 18 and why that number meant "we have never made one of these"
    rather than "these are good". Screening against the benchmark's own listings is the half
    that can fail, and in a proven arena there are enough of them for it to.

    GREEN: reads observed listings and its own history, bounds spend before every batch,
    writes one row. Publishes nothing, contacts nobody. A tournament that survives nothing is
    stored exactly like one that survives ten.
    """
    from ..core.models import utcnow
    from ..creative import ideation, prospecting
    from ..creative.audit import catalogue_concepts
    from ..gateway import failover

    # C-61: winners that waited on a vision judgement are re-presented first, so a judgement
    # recorded since the last run reaches engineering without waiting for a new winner.
    from ..creative import intake as winner_intake

    regated = winner_intake.regate_held(ctx)

    found = prospecting.arenas(ctx.db)
    if not found:
        return {"ran": False, "reason": "no benchmark listing has been observed yet",
                "regated": regated}

    week = int(utcnow().timestamp() // (7 * 24 * 3600))
    # C-60 (#287): the strike teams' persisted shares decide the priority reservation.
    from ..seasonal.daily import active_shares
    team_shares = active_shares(ctx.db)
    arena = prospecting.choose(found, cycle=week, shares=team_shares)
    # #216: a benchmark release queues a divergent ("breakthrough") tournament with its own
    # arena and briefs. It is honoured rather than replaced by the weekly wheel: the arena the
    # release happened in is taken when it is a proven arena, and its divergent briefs are
    # carried into every generator brief below.
    from ..creative.breakthrough import BREAKTHROUGH_LANE
    inputs = ctx.job.inputs or {}
    from ..intel.mission_runtime import SAME_ARENA_LANE
    # #215: a same-arena response started from a CONCEPTING gap is honoured the same way.
    breakthrough = (inputs if inputs.get("lane") in (BREAKTHROUGH_LANE, SAME_ARENA_LANE,
                                                     "breakout_adjacent")
                    else None)
    if breakthrough:
        match = [a for a in found if a.pod == breakthrough.get("pod")]
        # The mission names the seasonal event its response is for (#309: demand and season
        # fit). When that event is one of the pod's proven arenas it is the arena; the wheel
        # only chooses when the mission named none it can still reach.
        targeted = [a for a in match if a.event == breakthrough.get("seasonal_target")]
        if targeted:
            arena = targeted[0]
        elif match:
            # The same chooser as the wheel, over the release's pod only, so an arena whose
            # event can no longer be made in time is not picked just because it matched.
            arena = prospecting.choose(match, cycle=week, shares=team_shares) or arena

    # Every ideation input is read before anything is generated (#85, #101, #105, #117-#122,
    # #124, #142, #232), and the arena moves if saturation leaves it nothing to enter.
    arena, plan, moved_from = _ideation_arena(ctx, found, arena, kind="tournament",
                                              cycle=week)
    if plan is None:
        return moved_from
    if breakthrough:
        plan["breakthrough"] = {k: breakthrough.get(k) for k in (
            "arena", "pod", "objective", "diverged_from", "briefs", "trigger", "lane",
            "entry_axes", "entry_how")}
    blocked = _ceiling_gate(ctx, plan, arena, kind="tournament")
    if blocked is not None:
        return blocked

    gateway = ideation.BriefingGateway(
        failover.job_gateway(ctx.db, prospecting.IDEATION_TASK, registry=ctx.registry,
                             agent="creative_director", job_id=ctx.job.id), plan)
    catalogue = catalogue_concepts() + prospecting.discovered(ctx.db)
    # #279: the seasonal transformations `seasonal.remerchandising` derived for this event
    # enter the field as entrants, and the funnel judges them beside the generated concepts.
    from ..seasonal import remerchandising as _rm

    seeded = _rm.derived_children(ctx.db, event=arena.event, pod=arena.pod)

    try:
        result = prospecting.tournament(
            ctx.db, gateway=gateway, catalogue=catalogue,
            only=(arena.event, arena.pod),
            exclude_forms=tuple(plan["saturation"]["excluded_forms"]), seeded=seeded)
    except prospecting.ProspectingRefused as e:
        ctx.audit("creative.tournament_blocked",
                  detail={"arena": arena.to_dict(), "reason": str(e)[:400],
                          "ideation": ideation.record(plan, gateway=gateway, selection=None,
                                                      gate=None)})
        return {"ran": False, "arena": f"{arena.event}/{arena.pod}",
                "reason": str(e)[:200]}

    from ..creative import intake as _intake

    selection = ideation.select(plan, candidates=result.get("candidate_objects") or [],
                                survivors=result.get("survivor_objects") or [],
                                window=result.get("window"),
                                # The same day `intake` judges the winner on.
                                free_gates=lambda c: _intake.free_gate_check(
                                    c.concept, arena=arena))
    # C-61: the winner is taken into engineering intake -- a brief generated from it and its
    # evidence, the funnel asked whether it was carried to prototype (#3), the
    # pre-engineering gate run with that brief, and `cir.draft` queued only for a winner
    # that clears both. Nothing reaches engineering from here any other way.
    gate, took = _winner_intake(ctx, selection, plan, gateway=gateway, arena=arena,
                                source="creative.tournament",
                                funnel_rounds=result.get("funnel_rounds") or [],
                                mjs_event_id=inputs.get("mjs_event_id"))
    result["ideation"] = ideation.record(plan, gateway=gateway, selection=selection,
                                         gate=gate)
    result["intake"] = took
    result["regated"] = regated
    result["mjs_event_id"] = inputs.get("mjs_event_id")

    with ctx.db.session() as s:
        from ..core.models import AuditLog
        s.add(AuditLog(actor="creative_director", action=TOURNAMENT_ACTION,
                       artifact=f"{arena.event}/{arena.pod}",
                       detail={k: v for k, v in result.items()
                               if not k.endswith("_objects")}))

    # #309: the MJs response this tournament answers moves along its pipeline now, rather
    # than at the next daily sentinel.
    pipeline_moves = None
    if inputs.get("mjs_event_id"):
        from ..intel import mission_runtime

        # REL2: a grouped seasonal tournament answers every event in its group.
        ids = [int(i) for i in (inputs.get("mjs_event_ids") or [inputs["mjs_event_id"]])]
        pipeline_moves = mission_runtime.advance_pipeline(ctx.db, event_ids=ids)

    generated = result["field"]["generated"]
    attempted = generated > 0 or result["cost_cad"] > 0
    return {"ran": attempted, "arena": f"{arena.event}/{arena.pod}",
            "generated": generated, "survivors": len(result["survivors"]),
            "research_kill_rate": result["research_kill_rate"],
            "causes": result["causes"], "cost_cad": result["cost_cad"],
            "novelty_measurable": result["novelty_measurable"],
            "stages_run": result["stages_run"],
            "stages_not_run": result["stages_not_run"],
            "proposition_refused": result["proposition_refused"],
            "research_survivors": len(result["research_survivors"]),
            "winner": result["ideation"]["winner"],
            "role": plan["role"]["role"],
            "cleared_for_engineering": gate["cleared_for_engineering"],
            "intake": took, "days_to_event": result.get("days_to_event"),
            "pipeline": pipeline_moves, "seeded": result.get("seeded") or {},
            **({} if attempted else
               {"reason": "every batch came back malformed; nothing was generated or spent"})}


@handlers.register("creative.expedition")
def handle_creative_expedition(ctx: JobContext) -> dict:
    """Discovery into one proven-and-unserved arena (#104).

    Weekly, and it rotates: the arena is picked from the top proven gaps by the week number,
    so the catalogue broadens across departments instead of deepening in whichever one ranked
    first the day the cadence was written. Cost is roughly CA$0.32 a run at four slots, which
    is about 6% of the monthly ceiling a month.

    GREEN: it reads an already-observed benchmark and its own history, spends model budget
    bounded before each field, and writes a row. It publishes nothing and contacts nobody.
    An expedition that comes back empty is recorded as such -- that is evidence about this
    system's creative reach, and only keeping the successful runs would leave a record that
    flatters it.
    """
    from ..creative import ideation, prospecting
    from ..creative.audit import catalogue_concepts
    from ..gateway import failover

    # Deliberately not caught. `NoArenasContradictsEvidence` means the matrix disagrees with
    # the catalogue of listings behind it, and a defect that makes discovery report "nothing
    # to do" must fail loudly rather than complete: a job that fails is re-driven by the next
    # deploy, and a job that succeeds with a false negative consumes its window.
    found = prospecting.arenas(ctx.db)
    if not found:
        ctx.audit("creative.expedition_blocked",
                  detail={"reason": "no benchmark listing has been observed yet"})
        return {"ran": False, "reason": "no benchmark listing has been observed yet"}

    from ..core.models import utcnow

    week = int(utcnow().timestamp() // (7 * 24 * 3600))
    from ..seasonal.daily import active_shares
    arena = prospecting.choose(found, cycle=week, shares=active_shares(ctx.db))

    arena, plan, moved_from = _ideation_arena(ctx, found, arena, kind="expedition",
                                              cycle=week)
    if plan is None:
        return moved_from
    from ..creative import intake as winner_intake

    winner_intake.regate_held(ctx)

    blocked = _ceiling_gate(ctx, plan, arena, kind="expedition")
    if blocked is not None:
        return blocked
    # #117: the expedition's arena loses its saturated, angle-less forms before slots exist.
    arena = ideation.restrict(arena, plan["saturation"]["excluded_forms"])

    gateway = ideation.BriefingGateway(
        failover.job_gateway(ctx.db, prospecting.GENERATION_TASK, registry=ctx.registry,
                             agent="creative_director", job_id=ctx.job.id), plan)
    catalogue = catalogue_concepts() + prospecting.discovered(ctx.db)

    try:
        result = prospecting.expedition(ctx.db, arena, gateway=gateway, catalogue=catalogue)
    except prospecting.ProspectingRefused as e:
        ctx.audit("creative.expedition_blocked",
                  detail={"arena": arena.to_dict(), "reason": str(e)[:400],
                          "ideation": ideation.record(plan, gateway=gateway, selection=None,
                                                      gate=None)})
        return {"ran": False, "arena": f"{arena.event}/{arena.pod}", "reason": str(e)[:200]}

    survivors = result.get("survivor_objects") or []
    # The expedition's field is its survivors plus everything the gauntlet killed; only the
    # survivors are objects here, so the field diversity is measured over what it proposed
    # and survived, and says so through `entrants`.
    selection = ideation.select(plan, candidates=survivors, survivors=survivors,
                                free_gates=lambda c: winner_intake.free_gate_check(
                                    c.concept, arena=arena))
    # An expedition is discovery, not the staged funnel: its winner gets the same generated
    # brief and gate, and `may_engineer` refuses it engineering (#3) -- recorded, not skipped.
    gate, took = _winner_intake(ctx, selection, plan, gateway=gateway, arena=arena,
                                source="creative.expedition", funnel_rounds=None)
    result["ideation"] = ideation.record(plan, gateway=gateway, selection=selection,
                                         gate=gate)
    result["intake"] = took

    prospecting.store(ctx.db, result)

    # A run that proposed nothing and spent nothing did not happen, whatever it returned.
    # The first live expedition reported `ran: true` while both of its fields came back as
    # truncated JSON -- a false success, and the per-deploy re-drive only picks up `ran:
    # false`, so a fixed prompt would have waited a week for its next window. "Ran" means
    # work was attempted, not that the function returned.
    attempted = result["proposed"] > 0 or result["cost_cad"] > 0
    return {"ran": attempted, "arena": f"{arena.event}/{arena.pod}",
            "proposed": result["proposed"], "survivors": len(result["survivors"]),
            "forms": result["forms_discovered"], "cost_cad": result["cost_cad"],
            "answered_the_arena": result["answered_the_arena"],
            "winner": result["ideation"]["winner"], "intake": took,
            "role": plan["role"]["role"],
            "cleared_for_engineering": gate["cleared_for_engineering"],
            **({} if attempted else
               {"reason": "every field came back malformed; nothing was proposed or spent"})}


def _winner_intake(ctx: JobContext, selection: dict, plan: dict, *, gateway, arena,
                   source: str, funnel_rounds, mjs_event_id=None) -> tuple[dict, dict | None]:
    """The winner through `creative.intake`, as the gate block `ideation.record` stores."""
    from ..creative import intake as winner_intake

    winner = selection.get("winner_object")
    if winner is None:
        return ({"gate": "not_called", "reason": "no winner",
                 "cleared_for_engineering": False}, None)
    took = winner_intake.intake(
        ctx, candidate=winner, plan=plan, source=source, arena=arena,
        funnel_rounds=funnel_rounds, mjs_event_id=mjs_event_id,
        culture_id=gateway.culture_origin(winner.concept.title))
    call = took.pop("gate_call")
    if selection.get("winner"):
        selection["winner"]["design_slug"] = took["slug"]
    gate = {**call, "cleared_for_engineering": took["decision"] == winner_intake.ENGINEERING,
            "gate_cleared": bool(call.get("cleared_for_engineering")),
            "funnel_carried": took["funnel"], "intake_decision": took["decision"]}
    return gate, took


def _ceiling_gate(ctx: JobContext, plan: dict, arena, *, kind: str) -> dict | None:
    """#227 on the real brief: every objective this run will send to a generator is checked.

    C-60: `ceiling_check` used to judge a default string the mission wrote for itself, so no
    agent's actual objective was ever read. Here the checked text is what the model is sent
    -- each rotation of the constraint paragraph `ideation.constraints_text` appends to a
    generator call, plus the breakthrough / same-arena objective carried in the job inputs.
    An objective that names matching a competitor as the goal blocks the run before any
    spend, and the refusal is audited with the offending text.
    """
    from ..creative import ideation
    from ..intel import panel

    texts: list[str] = []
    bt = plan.get("breakthrough") or {}
    if bt.get("objective"):
        texts.append(str(bt["objective"]))
    for i in range(max(1, len(plan.get("briefs") or []))):
        try:
            texts.append(ideation.constraints_text(plan, i)[0])
        except Exception:  # noqa: BLE001 - a plan without rotations has only its objective
            break
    checked = []
    for text in texts:
        verdict = panel.ceiling_check(objective=text)
        checked.append(verdict["permitted"])
        if not verdict["permitted"]:
            ctx.audit(f"creative.{kind}_ceiling_refused", artifact=f"{arena.event}/{arena.pod}",
                      detail={"objective": text[:1200], "matched": verdict.get("matched"),
                              "against": verdict.get("against"), "why": verdict["why"]})
            return {"ran": False, "arena": f"{arena.event}/{arena.pod}",
                    "reason": f"ceiling_check refused the brief: {verdict['why'][:200]}",
                    "ceiling_refused": True}
    plan["ceiling_checked"] = {"objectives": len(checked), "permitted": all(checked)}
    return None


def _ideation_arena(ctx: JobContext, found: list, arena, *, kind: str, cycle: int):
    """The ideation plan for this cycle's arena, moving arena if saturation empties it (#117).

    Returns `(arena, plan, moved_from)`. When every form of the chosen arena is crowded with
    no named unmet angle, the next arena with open ground is taken instead -- "move to a less
    saturated creative territory" -- and `moved_from` names what was left. When no arena has
    open ground the run is blocked, audited with the saturation evidence, and `plan` is None
    with the handler's return value in the third slot.
    """
    from ..core.models import utcnow
    from ..creative import ideation

    today = utcnow().date()
    ordered = [arena] + [a for a in found if a is not arena]
    left: list[dict] = []
    for candidate in ordered:
        plan = ideation.plan(ctx.db, kind=kind, event=candidate.event, pod=candidate.pod,
                             forms=list(candidate.forms), cycle=cycle, today=today)
        excluded = set(plan["saturation"]["excluded_forms"])
        if not candidate.forms or set(candidate.forms) - excluded:
            # Carried in the plan so the run's audit row -- including a blocked one --
            # names the saturated territory it left.
            plan["moved_from"] = left or None
            return candidate, plan, (left or None)
        left.append({"arena": f"{candidate.event}/{candidate.pod}",
                     "excluded_forms": sorted(excluded),
                     "why": "every form is crowded and no unmet angle was mined (#117)"})
    ctx.audit(f"creative.{kind}_blocked",
              detail={"reason": "every proven arena is saturated with no unmet angle",
                      "saturated": left})
    return arena, None, {"ran": False, "arena": f"{arena.event}/{arena.pod}",
                         "reason": ("every proven arena is saturated and the white-space "
                                    "agent has mined no unmet angle to enter one on (#117)"),
                         "saturated": left}


@handlers.register("creative.white_space")
def handle_white_space(ctx: JobContext) -> dict:
    """The white-space discovery agent (#118): what buyers want that results do not satisfy.

    Weekly. Mines recorded complaints -- the benchmark shop's classified review themes and
    this shop's own support questions -- into ranked hypotheses with `discovery.white_space`,
    and writes them as the row the ideation handlers read: the strongest hypothesis goes into
    every brief, and its angle is the only thing that lets a crowded form be entered (#117).
    With nothing recorded it says so and proposes nothing, because proposing from the
    category is how a white-space agent rediscovers the commodity.

    GREEN: reads stored evidence, writes one row. No model, no spend, no contact.
    """
    from ..core.models import AuditLog
    from ..creative import discovery, ideation

    complaints = ideation.mine_complaints(ctx.db)
    mined = discovery.white_space(complaints)
    sources = sorted({c.source.split(":")[0] for c in complaints})
    detail = {"minable": mined["minable"], "complaints": len(complaints),
              "sources": sources,
              "hypotheses": mined.get("hypotheses", []),
              "strongest": mined.get("strongest"),
              "reason": mined.get("reason", ""),
              "angles": {h["complaint_kind"]: discovery.COMPLAINT_ANGLE.get(h["complaint_kind"])
                         for h in mined.get("hypotheses", [])}}
    with ctx.db.session() as s:
        s.add(AuditLog(actor="creative_director", action=ideation.WHITE_SPACE_ACTION,
                       artifact="white_space", detail=detail))
    return {"ran": True, "minable": mined["minable"], "complaints": len(complaints),
            "hypotheses": len(mined.get("hypotheses", [])),
            "strongest": mined.get("strongest"),
            **({} if mined["minable"] else {"reason": mined["reason"][:200]})}


@handlers.register("creative.four_season")
def handle_four_season(ctx: JobContext) -> dict:
    """The four-season programme (#121) and the non-holiday occasion rotation (#122).

    Weekly. Assigns this week's program for the current season -- garden/floral, cottage,
    harvest/woodland, cozy winter neutral, home refresh, outdoor entertaining, seasonal
    wardrobe -- and one evergreen occasion, and writes them as the row the ideation handlers
    brief against. It also measures how much of the catalogue answers no named holiday, so
    "revenue collapses between holidays" is a number rather than a feeling.

    GREEN: reads the catalogue, writes one row. No model, no spend, no contact.
    """
    from ..core.models import AuditLog, utcnow
    from ..creative import ideation, universe
    from ..creative.audit import catalogue_concepts
    from ..creative.prospecting import EVENT_OCCASION

    today = utcnow().date()
    week = int(utcnow().timestamp() // (7 * 24 * 3600))
    assigned = ideation.programme_for(today, cycle=week)
    occasion = ideation.occasions(cycle=week, limit=1)[0]
    holidays = set(EVENT_OCCASION.values())
    concepts = catalogue_concepts()
    independent = [c.key for c in concepts if c.occasion not in holidays]
    detail = {"season": assigned["season"], "program": assigned["program"],
              "meaning": assigned["meaning"], "next_season": assigned["next_season"],
              "next_program": assigned["next_program"],
              "occasion": occasion["key"], "occasion_meaning": occasion["meaning"],
              "programs_this_season": list(universe.FOUR_SEASON_PROGRAMS[assigned["season"]]),
              "catalogue": len(concepts),
              "holiday_independent": len(independent),
              "holiday_independent_share": (round(len(independent) / len(concepts), 3)
                                            if concepts else None)}
    with ctx.db.session() as s:
        s.add(AuditLog(actor="creative_director", action=ideation.PROGRAMME_ACTION,
                       artifact=f'{assigned["season"]}/{assigned["program"]}', detail=detail))
    return {"ran": True, "season": assigned["season"], "program": assigned["program"],
            "occasion": occasion["key"],
            "holiday_independent_share": detail["holiday_independent_share"]}


def _gallery_handoff(ctx: JobContext, slug: str, version: str, record: dict) -> dict | None:
    """ENG-MOTIF-BACKLOG: a photography job that filed a usable record hands the release to
    the chain (`assets.build` -> pricing.position -> listing.seo -> launch.plan ->
    listing.package). Only when the existing gallery reader says the gallery is complete;
    an unusable record advances nothing. A failed handoff never fails the photography job."""
    if not record.get("made") or not record.get("usable_as_listing_asset"):
        return None
    from ..publish import motif_backlog

    try:
        return motif_backlog.gallery_handoff(ctx.enqueue, ctx.db, slug, version)
    except Exception as exc:  # noqa: BLE001 - the record is filed; the sweep retries the handoff
        return {"advanced": False, "why": f"handoff failed: {type(exc).__name__}"}


@handlers.register("assets.model_photography")
def handle_model_photography(ctx: JobContext) -> dict:
    """One model-bearing listing frame for a certified product that needs her (#72, #130).

    The counterpart to `assets.owned_photography`, which photographs the forms that are
    shot flat. This one photographs the forms a buyer cannot judge without a body: it
    conditions the render on the frozen canonical reference image and then has the result
    described by a vision model that never saw the prompt, because conditioning is a
    request and the identity gate is what turns it into evidence.

    Idempotent by product and version, so a deploy re-attempts a frame that failed and
    does nothing once a release has one.

    GREEN: one render and its checks. Publishes nothing, contacts nobody, and refuses to
    spend at all when there is no frozen identity to verify the result against.
    """
    import tempfile

    from ..cir.compiler import compile_cir
    from ..cir.twin import build_twin
    from ..gateway import images
    from ..products.builder import for_slug
    from ..publish import listing_asset, model_photography

    # #203: the shot plan is decided before anything is rendered, and recorded whether or
    # not rendering is possible today -- it is what the sequence renders from, and a plan
    # nobody can see is a plan nobody can check a gallery against.
    slug = ctx.job.inputs.get("slug") or _model_bearing_slug(ctx.db)
    cir = for_slug(slug) if slug else None
    planned = model_photography.planned_shots(cir) if cir is not None else None
    if planned is not None:
        ctx.audit(model_photography.PLAN_ACTION, artifact=f"{slug}@{cir.version}",
                  detail=planned)

    if not images.usable(ctx.db):
        return {"ran": False, "reason": ("image generation has not been demonstrated in "
                                         "this environment, so there is nothing to render "
                                         "with"), "shot_plan": planned}

    if not slug:
        return {"ran": False, "reason": ("no certified product needs the model, so there "
                                         "is nothing for this job to photograph")}

    if cir is None:
        return {"ran": False, "reason": f"no CIR for {slug!r}"}

    next_move = model_photography.what_to_do_next(ctx.db, slug=slug, version=cir.version)
    if not next_move["render"]:
        return {"ran": False, "reason": next_move["reason"], "slug": slug,
                "attempts": next_move["attempts"], "why": next_move["why"],
                "usable": next_move["reason"] == "usable_frame_on_file"}

    # F-659: the render is the long, paid step. A worker that dies after it but before the
    # record below is filed resumes from the checkpoint instead of rendering again.
    step = f"render:{slug}@{cir.version}"
    saved = _restore_step(ctx, step)
    resumed = isinstance((saved or {}).get("record"), dict)
    if resumed:
        record = saved["record"]
    else:
        result = compile_cir(cir)
        if not result.ok:
            return {"ran": False, "reason": f"{slug} does not compile"}

        with tempfile.TemporaryDirectory(prefix="model-frame-") as work_dir:
            record = listing_asset.make(ctx.db, cir, build_twin(cir, result),
                                        work_dir=work_dir, record=False,
                                        **({"shot_plan": planned}
                                           if listing_asset.needs_the_model(cir) else {}))
        _checkpoint_step(ctx, step, {"record": record})

    ctx.audit(model_photography.ACTION, detail=record)
    handoff = _gallery_handoff(ctx, slug, cir.version, record)
    # C-80 defect 8: a model-bearing product's rung attempt is persisted too, so the ladder
    # resumes rather than restarting (the model path carries no rung brief yet: it is the
    # same conditioned render, recorded as such).
    if str(ctx.job.inputs.get("reason") or "").startswith("parity_escalation:"):
        from ..visual.gallery import ESCALATION_RESULT_ACTION

        ctx.audit(ESCALATION_RESULT_ACTION, artifact=f"{slug}@{cir.version}",
                  detail={"rung": str(ctx.job.inputs["reason"]).split(":", 1)[1],
                          "failed": list(ctx.job.inputs.get("failed") or []),
                          "attempted": bool(record.get("made")), "made": record.get("made"),
                          "usable": bool(record.get("usable_as_listing_asset")),
                          "verdict": (record.get("floors") or {}).get("verdict")
                          if isinstance(record.get("floors"), dict) else None,
                          "strategy": "model_path_unchanged"})
    # #36: a generated frame is stored with its provenance -- simulated, AI-assisted, the
    # version it depicts -- the moment it exists.
    if record.get("made"):
        from ..commerce import buyer_trust

        buyer_trust.record_gallery(
            ctx.db, slug=slug, version=cir.version, job_id=ctx.job.id,
            source=model_photography.ACTION,
            records=buyer_trust.records_for_generated(
                list(record.get("frames") or [record]), slug=slug, version=cir.version))
    return {"ran": True, "made": record.get("made"), "slug": slug,
            "resumed_from_checkpoint": resumed, "gallery_handoff": handoff,
            "waiting_on": record.get("waiting_on"),
            "floors": record.get("floors"),
            "usable": record.get("usable_as_listing_asset"),
            "why": (record.get("why") or "")[:240]}


def _restore_step(ctx: JobContext, key: str) -> dict | None:
    """F-659: what an earlier attempt of this job checkpointed under `key`, or None.

    A context built without a queued job (a direct handler call from a tool or a test) has
    nothing to resume from and gets None, so the handler simply runs the step."""
    restore = getattr(ctx, "restore", None)
    if restore is None or getattr(getattr(ctx, "job", None), "id", None) is None:
        return None
    return restore(key)


def _checkpoint_step(ctx: JobContext, key: str, state: dict) -> bool:
    """F-659: record that the step `key` finished with `state` (JSON-normalised).

    Returns False, recording nothing, when the context has no queued job or the queue
    fences the write (the job is not RUNNING under this attempt's lease): a stale attempt
    must not overwrite the checkpoint the current holder resumes from, and its completion
    is fenced off anyway. A checkpoint is a resume hint, never a payment record; paid
    answers are still replayed only by `gateway.paid_calls`."""
    from ..queue.checkpoints import CheckpointRefused

    save = getattr(ctx, "checkpoint", None)
    if save is None or getattr(getattr(ctx, "job", None), "id", None) is None:
        return False
    try:
        save(key, json.loads(json.dumps(state, default=str)))
    except CheckpointRefused:
        return False
    return True


def _model_bearing_slug(db) -> str:
    """A certified product whose listing needs her, if the catalogue has one.

    Returns empty rather than falling back to the first product, which is the difference
    between "nothing here needs the model" and "photograph a blanket on a woman". The
    caller reports the empty answer as a reason rather than as a failure.
    """
    from sqlalchemy import select

    from ..core.models import Product
    from ..products.builder import for_slug
    from ..publish import listing_asset

    with db.session() as s:
        rows = [p.slug for p in s.scalars(select(Product).order_by(Product.id))]
    for slug in rows:
        cir = for_slug(slug)
        if cir is not None and listing_asset.needs_the_model(cir):
            return slug
    return ""


@handlers.register("seasonal.cycle_proof")
def handle_seasonal_cycle_proof(ctx: JobContext) -> dict:
    """Run #300's cycle as a job, and close the assets link it cannot close as a GET.

    #300 is a launch-blocking acceptance test, and its eighth link -- "create
    Brambleloop-owned assets" -- was the one it could never satisfy for its own product.
    The cycle authors and certifies its concept in memory and never files it in the
    catalogue, which is right for a *simulated* cycle and wrong for the daily photography
    job, which looks products up by slug and so can never reach it. For a while the step
    papered over that by handing in whichever product happened to be photographed last,
    including that product's motif failure, which made the test's verdict meaningless in
    both directions (B-611).

    So the asset is made here rather than there: `owned_photography.make` takes the CIR in
    hand, not a slug. It runs as a job because `/api/seasonal/cycle` is a GET and a GET
    that spends money spends it every time a sweep walks the routes -- and because filing
    the product instead would inflate the catalogue on every page view, which is the move
    #292 exists to refuse.

    GREEN: it renders one image and judges it. It publishes nothing, contacts nobody, and
    spends one render plus its checks -- and refuses to spend even that when the model
    provider's balance would leave the result unjudgeable.
    """
    import tempfile

    from ..cir.compiler import compile_cir
    from ..cir.twin import build_twin
    from ..core.resilience import PermanentError, TransientError
    from ..gateway.anthropic import AnthropicProvider
    from ..gateway import failover
    from ..gateway.paid_calls import PaidCallReplayedFailure, PaidCallUnresolved
    from ..publish import listing_asset
    from ..creative import prospecting
    from ..queue.effects import LeaseLost
    from ..seasonal import cycle

    # The gateway is the difference between this job doing its job and this job reporting
    # that it could not start. Without one the generate step gates on `model_provider` and
    # the run stops at step 5, four links short of the assets link this job exists to
    # close -- which is exactly what the first live run did: `weakest_link: generate`,
    # `assets_state: None`. A proof that stops before the thing it proves is not a proof,
    # and it cost a scheduled run to find out because the handler asked the cycle for
    # everything except the one input it needed.
    # F-659: the cycle is the long step. If an earlier attempt finished it and died before
    # filing the report, resume from the checkpointed report instead of re-running (and
    # re-paying for) every concept, engineer and render step of the cycle.
    saved = _restore_step(ctx, "cycle_report")
    report = (saved or {}).get("report") if isinstance((saved or {}).get("report"), dict) \
        else None
    if report is not None:
        return _file_cycle_proof(ctx, report, resumed=True)

    gateway = None
    if AnthropicProvider.key():
        # Certification C-31: with the registry every call is checked against the monthly,
        # provider and agent ceilings, reserved before it leaves and billed to this job.
        # Without it the gateway did none of the three. W-8: through `failover.job_gateway`.
        gateway = failover.job_gateway(ctx.db, "concept_generation", registry=ctx.registry,
                                       agent="creative_director", job_id=ctx.job.id)
    if gateway is None:
        return {"ran": False, "reason": ("no model provider credential, so the cycle "
                                         "cannot generate concepts and would stop four "
                                         "links before the assets link this job exists "
                                         "to close")}

    # FIX-CYCLE-PROOF-BILLING (F-659): every paid step is checkpointed, not only the whole
    # report. A retried or redriven attempt resumes each finished step -- the concept field
    # and the asset maker's record -- instead of repaying for it; the transport's paid-call
    # replay (`gateway.paid_calls`, now across this job type's re-runs too) is the backstop
    # for a step that was paid and not yet checkpointed.
    gateway = _CheckpointedGateway(ctx, gateway)

    with tempfile.TemporaryDirectory(prefix="cycle-proof-") as work_dir:
        def make_asset(cir):
            # Dispatched by form rather than by this handler's opinion: a cardigan needs
            # her in the frame and a blanket does not, and one place decides that so the
            # cycle, the daily job and the release chain cannot answer it differently.
            key = f"asset:{cir.slug}"
            saved_asset = _restore_step(ctx, key)
            if saved_asset is not None and "record" in saved_asset:
                return saved_asset["record"]
            result = compile_cir(cir)
            if not result.ok:
                return None
            made = listing_asset.make(ctx.db, cir, build_twin(cir, result),
                                      work_dir=work_dir)
            _checkpoint_step(ctx, key, {"record": made})
            return made

        try:
            report = cycle.run(ctx.db, gateway=gateway, asset_maker=make_asset)
        except LeaseLost:
            # Not a refusal: the queue fenced this attempt off. Returning a refusal here
            # would report the proof as declined while the attempt holding the lease runs.
            raise
        except (PaidCallUnresolved, PaidCallReplayedFailure) as exc:
            # The paid-call store refused to buy an identical request again (F-339 / F-307):
            # an earlier attempt or proof job paid for it and its outcome is unknown or
            # failed. Re-running cannot change that answer, so this is a refusal recorded --
            # never a dead letter that a redrive would turn into a second bill.
            ctx.audit("seasonal.cycle_proof_refused",
                      detail={"why": str(exc)[:400], "waiting_on": "paid_call_reconciliation"})
            return {"ran": True, "complete": False, "refused": "paid_call_reconciliation",
                    "why": (f"the cycle stopped rather than pay twice: {str(exc)[:200]}. "
                            f"Nothing about #300 is proved or disproved by this"),
                    "waiting_on": "paid_call_reconciliation"}
        except (PermanentError, TransientError) as exc:
            # A spent provider balance is a refusal, not a defect.
            #
            # This docstring already claimed the job "refuses to spend when the model
            # provider's balance would leave the result unjudgeable", and the asset maker
            # does exactly that -- but the cycle's own generate and engineer steps call the
            # gateway several links earlier, so a `ProviderUnusable` from an empty balance
            # escaped upstream of the guard and killed the job. Live, 2026-09-23: two dead
            # letters reading "Your credit balance is too low", which turned `/api/verify`
            # red and reported a funding problem as a broken worker.
            #
            # That is the distinction this codebase already draws for the freeze job: a
            # refusal is recorded rather than raised, because the job did its job by
            # declining. Retrying it cannot help -- no number of attempts adds money to an
            # account -- so a dead letter here is a queue entry nobody can action wearing
            # the costume of a bug.
            ctx.audit("seasonal.cycle_proof_refused",
                      detail={"why": str(exc)[:400], "error_class": type(exc).__name__,
                              "waiting_on": "model_provider_balance"})
            return {"ran": True, "complete": False,
                    "refused": "model_provider_balance",
                    "error_class": type(exc).__name__,
                    "why": (f"the cycle could not be run because the model provider "
                            f"refused: {str(exc)[:200]}. Nothing about #300 is proved or "
                            f"disproved by this -- the proof did not run"),
                    "waiting_on": "model_provider_balance"}
        except prospecting.ProspectingRefused as exc:
            # Live 2026-11-20: eight dead letters `ProspectingRefused` -- the prospecting
            # step declining (no proven arena with a form still makeable in time, a dead
            # arena, an event outside the occasion vocabulary). That is the wheel working,
            # not a broken worker: recorded as a refusal, never retried into the same answer,
            # and visible in the audit trail rather than as a dead letter.
            ctx.audit("seasonal.cycle_proof_refused",
                      detail={"why": str(exc)[:400], "waiting_on": "prospecting"})
            return {"ran": True, "complete": False, "refused": "prospecting",
                    "why": (f"prospecting declined this cycle: {str(exc)[:200]}. Nothing "
                            f"about #300 is proved or disproved by this -- the proof did "
                            f"not run"),
                    "waiting_on": "prospecting"}

    _checkpoint_step(ctx, "cycle_report", {"report": report})
    return _file_cycle_proof(ctx, report, resumed=False)


class _CheckpointedGateway:
    """A job gateway whose `complete_json` answers are checkpointed per call (F-659).

    Keyed by the call's position in this attempt and a digest of what was asked, so a resumed
    attempt that asks the same question in the same order gets the checkpointed answer and
    a different question is asked for real. Everything else is the wrapped gateway's."""

    def __init__(self, ctx: JobContext, inner):
        self._ctx, self._inner, self._n = ctx, inner, 0

    def __getattr__(self, name):
        return getattr(self._inner, name)

    def complete_json(self, prompt_ref, **kw):
        digest = hashlib.sha256(json.dumps([prompt_ref, kw], sort_keys=True,
                                           default=str).encode()).hexdigest()[:24]
        key = f"paid:{self._n}:{digest}"
        self._n += 1
        saved = _restore_step(self._ctx, key)
        if saved is not None and isinstance(saved.get("answer"), dict):
            return saved["answer"]
        answer = self._inner.complete_json(prompt_ref, **kw)
        _checkpoint_step(self._ctx, key, {"answer": answer})
        return answer


def _file_cycle_proof(ctx: JobContext, report: dict, *, resumed: bool) -> dict:
    ctx.audit("seasonal.cycle_proof", detail=report)
    assets = next((s for s in report["steps"] if s["step"] == "assets"), {})
    return {"ran": True, "complete": report["complete"],
            "weakest_link": report["weakest_link"],
            "assets_state": assets.get("state"),
            "assets_slug": (assets.get("evidence") or {}).get("slug"),
            "customer_can_finish_in_time": report["customer_can_finish_in_time"],
            "resumed_from_checkpoint": resumed}


@handlers.register("seasonal.remerchandising")
def handle_remerchandising_review(ctx: JobContext) -> dict:
    """The periodic inspection #292 asks for, against the nearest priority occasion.

    Weekly. "Periodically inspect proven evergreen products" is a cadence, not a function
    somebody remembers to call, and a re-merchandising review that never runs is the same as
    one that does not exist.

    GREEN: it reads certified products, recorded sales and an already-observed benchmark
    catalogue. It changes no listing, publishes nothing and spends nothing -- and it cannot
    increment the catalogue by construction, because a re-merchandising move that changed
    construction, form, rows, stitch counts, gauge or the release hash is refused as a new
    product wearing a re-merchandising label.
    """
    from ..creative import prospecting
    from ..seasonal import remerchandising

    try:
        found = prospecting.arenas(ctx.db)
    except prospecting.NoArenasContradictsEvidence:
        found = []
    # The occasion to inspect against is the soonest proven one, because a review aimed at
    # an occasion nobody is shopping for yet is a report nobody can act on.
    arena = min(found, key=lambda a: a.days_away) if found else None
    event = arena.event if arena else "Christmas"
    pod = arena.pod if arena else ""

    report = remerchandising.review(ctx.db, event=event, pod=pod)
    ctx.audit("seasonal.remerchandising", detail=report)

    # #279: every proven evergreen concept is evaluated for this occasion's transformations,
    # automatically. Presentation layers route here (re-merchandising); object-changing ones
    # are derived from a brief generated from the parent (C-61) -- the promise is the
    # parent's own, executed where the parent's premise says it is -- and the derived child
    # enters the next `creative.tournament` for this event as an entrant, where the staged
    # funnel judges it (#3). Nothing is engineered from here.
    from ..seasonal import remerchandising as _rm

    # Transformations are engineering, so they are aimed at the soonest proven occasion a
    # tournament can still reach -- an occasion a fortnight away has no form that can be
    # made in time, and children derived for it could never enter a field. The review's own
    # occasion (presentation moves, which cost a photograph) stays the soonest.
    reachable = [a for a in found if prospecting.slots(a)["slots"]]
    transform_event = (min(reachable, key=lambda a: a.days_away).event if reachable
                       else event)
    transforms = _rm.transformations(ctx.db, event=transform_event,
                                     briefs=list(ctx.job.inputs.get("briefs") or []))
    ctx.audit(_rm.TRANSFORMATIONS_ACTION, detail={
        "event": transform_event, "season": transforms["season"],
        "evaluated": transforms["evaluated"], "routed": transforms["routed"],
        "derived": [d["key"] for d in transforms["derived"]],
        "derived_concepts": [d["concept"] for d in transforms["derived"]],
        "briefs_generated": transforms.get("briefs_generated", 0),
        "held": transforms.get("held", [])[:10],
        "refused": transforms["refused"][:10]})
    return {"event": event, "pod": pod or None,
            "candidates": len(report["candidates"]),
            "ready_moves": report["ready_moves"],
            "available": list(report["capabilities"]["available"]),
            "catalogue_growth": report["catalogue_growth"],
            "transformations": {**{k: transforms[k] for k in ("season", "evaluated", "routed")},
                                "event": transform_event},
            "derived": [d["key"] for d in transforms["derived"]]}


@handlers.register("improve.role_work")
def handle_role_work(ctx: JobContext) -> dict:
    """One meta-agent's pass over the rows it answers for (#179).

    The agent *is* the role, so `ctx.job.agent` dispatches. Each pass reads and reports; none
    of them promotes anything, because proposing runs through #190's pipeline and promotion
    through #178's tiers, and a meta-agent that could promote would be the company rewriting
    itself faster than it can observe the results.

    What comes back is a count of rows read and things found, never a count of changes made.
    On an empty database most of these find nothing and say so, which is the correct output
    for a company with no customers: a swarm reporting activity here would be reporting on
    work it invented.

    GREEN: reads rows, writes an audit record, spends nothing.
    """
    from sqlalchemy import func, select

    from ..core.models import (Incident, Job, JobStatus, LedgerEntry, Lesson,
                               ConfigVersion, ListingAsset)
    from ..improve import roles

    role_key = ctx.job.agent
    try:
        role = roles.role(role_key)
    except roles.RoleRefused as exc:
        raise ValueError(
            f"{role_key!r} ran {roles.ROLE_JOB_TYPE} and is not a meta-agent role. The agent "
            f"is the role here, so an agent with no role has no rows it answers for") from exc

    read = found = 0
    with ctx.db.session() as session:
        if role_key == "evaluator":
            rows = list(session.scalars(select(ConfigVersion)))
            read = len(rows)
            found = sum(1 for r in rows if r.incumbent and not (r.measured_outcome or {}))
        elif role_key == "failure_miner":
            incidents = list(session.scalars(
                select(Incident).where(Incident.resolved.is_(False))))
            dead = session.scalar(select(func.count()).select_from(Job)
                                  .where(Job.status == JobStatus.DEAD)) or 0
            read = len(incidents) + dead
            found = len(incidents)
        elif role_key == "lesson_router":
            lessons = list(session.scalars(select(Lesson)))
            read = len(lessons)
            found = sum(1 for r in lessons if r.routed_to and not r.acted_on_by)
        elif role_key == "prompt_tool_challenger":
            configs = list(session.scalars(select(ConfigVersion)))
            read = len(configs)
            keys = {(r.kind, r.key) for r in configs}
            challenged = {(r.kind, r.key) for r in configs if not r.incumbent}
            found = len(keys - challenged)
        elif role_key == "cost_optimiser":
            entries = list(session.scalars(select(LedgerEntry)))
            read = len(entries)
            found = sum(1 for r in entries if (r.gross_cad or 0) > 0)
        elif role_key == "reliability_engineer":
            dead = session.scalar(select(func.count()).select_from(Job)
                                  .where(Job.status == JobStatus.DEAD)) or 0
            total = session.scalar(select(func.count()).select_from(Job)) or 0
            read = total
            found = dead
        elif role_key == "creative_critic":
            assets = list(session.scalars(select(ListingAsset)))
            read = len(assets)
            found = sum(1 for r in assets if not r.approved)
        else:  # experiment_designer
            # The experiments it designed and the hypotheses it turns into tests: every
            # improvement the sandbox runner has taken, and the open ones no registered trial
            # can evaluate -- those are the ones waiting on its job.
            from ..core.models import Experiment, Improvement
            from ..improve import runner as _runner

            experiments = list(session.scalars(select(Experiment)))
            open_rows = list(session.scalars(select(Improvement).where(
                Improvement.state.in_(("proposed", "testing")))))
            read = len(experiments) + len(open_rows)
            found = sum(1 for r in open_rows
                        if _runner.trial_for(dict(r.evidence or {})) is None
                        and (r.evidence or {}).get("kind") not in _runner.MEASUREMENT_KINDS)

    # #179: what the role did, from the rows -- proposals it authored, the ones kept, and the
    # realised uplift `improve.roi` measured after promotion -- never a literal zero.
    activity, activity_detail = roles.activity_from_db(ctx.db, role_key)
    card = roles.scorecard(activity)
    detail = {
        "role": role_key, "reads": roles.ROLE_READS[role_key],
        "rows_read": read, "found": found,
        "measured_by": role.measured_by,
        "scorecard": card,
        "proposed": activity.proposals_made,
        "kept": activity.proposals_kept,
        "realised_uplift": activity.realised_uplift,
        "activity": activity_detail,
        "why": (f"read {read} row(s) and found {found}; {activity.proposals_made} "
                f"proposal(s) in the window, {activity.proposals_kept} kept, realised "
                f"uplift {activity.realised_uplift:+.4f}. Scored on uplift alone"),
    }
    ctx.audit("improve.role_work", detail=detail)
    return detail


@handlers.register("improve.nightly")
def handle_nightly_improvement(ctx: JobContext) -> dict:
    """The nightly improvement sweep, whose verdict is computed rather than asserted (#193).

    Seven stages. Each returns what it read and what it found, and a stage that read nothing
    reports `did_not_run` rather than a clean result -- because finding nothing in nothing has
    not established that there was nothing to find. A sweep is `complete` only when every
    stage ran, never because this handler returned without raising.

    In shadow mode several stages genuinely have nothing to read: there are no customers, no
    live listings and no challenger runs. The delta says so, night after night, and that is
    the correct output. A sweep that reported success on this state would be describing a
    company that does not exist.

    GREEN: it reads rows, writes an audit record and queues nothing that promotes itself.
    """
    from datetime import timezone

    from sqlalchemy import desc, select

    from ..core.models import AuditLog, CapabilityPoint, ConfigVersion, Lesson
    from ..improve import bootstrap, freshness, measure, mine, nightly, profiles

    def _aware(value):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)

    previous = None
    previous_at = None
    with ctx.db.session() as session:
        row = session.scalar(select(AuditLog).where(AuditLog.action == "improve.nightly")
                             .order_by(desc(AuditLog.id)).limit(1))
        if row is not None:
            previous = (row.detail or {}).get("delta")
            previous_at = _aware(row.at)

    results = []

    # INGEST measures every cell first (an identical reading is not re-recorded, so this and
    # the daily improve.measure cadence cannot double-count), then reads every capability
    # point; the ones recorded since the previous sweep are what was found. Twelve empty
    # sources read as zero and `did_not_run`, the honest reading of an unmeasured company.
    measured = measure.record_all(ctx.db)
    with ctx.db.session() as session:
        points = [(p.cell, _aware(p.at), (p.detail or {}).get("from", ""))
                  for p in session.scalars(select(CapabilityPoint))]
    fresh = [p for p in points if previous_at is None or p[1] > previous_at]
    results.append(nightly.stage_ran(
        nightly.INGEST, read=len(points) + measured["read"], found=len(fresh),
        cells_measured=sorted({cell for cell, _at, _src in fresh}),
        measured_tonight=[r["cell"] for r in measured["recorded"]],
        not_measurable={k: v["reason"] for k, v in measured["skipped"].items()},
        sources=sorted({src for _c, _at, src in fresh if src})))

    # MINE reads the failures -- unresolved incidents, gate and asset refusals, dead letters
    # -- groups them by signature and publishes each group through the lesson bus, once.
    mined = mine.mine(ctx.db)
    results.append(nightly.stage_ran(
        nightly.MINE, read=mined["read"], found=mined["found"],
        groups=mined["groups"], reused=len(mined["reused"]),
        incidents=mined["incidents"], blocked=mined["blocked"], dead=mined["dead"],
        regression_fixtures=len(mined["regression_fixtures"])))

    # LESSONS: what the bus now routes, and to whom. Found is the departments that received
    # something new tonight, because a lesson filed and routed nowhere is not learning.
    with ctx.db.session() as session:
        lessons = list(session.scalars(select(Lesson)))
    unacted = [row for row in lessons if row.routed_to and not row.acted_on_by]
    reached = sorted({cell for entry in mined["published"] for cell in entry["routed_to"]})
    results.append(nightly.stage_ran(
        nightly.LESSONS, read=len(lessons), found=len(reached),
        routed_to=reached, unacted=len(unacted),
        published=[e["evidence_ref"] for e in mined["published"]]))

    # CHALLENGERS: the league's incumbents are registered from the code that runs them, and
    # any trial verdict on file is copied onto the rows it judged. No challenger is run here;
    # that is a spending decision. What is found is every configuration with a challenger.
    booted = bootstrap.ensure(ctx.db)
    # #193: challenger evaluations run here, not only counted. The deterministic replay
    # evaluates the job-priority policy's incumbent and challengers on historical jobs and
    # their holdout (idempotent per window, so the daily improve.replay cadence and this
    # sweep never double-record); model challengers still wait for a run somebody pays for.
    from ..improve import replay as _replay

    evaluated = _replay.cycle(ctx.db)
    with ctx.db.session() as session:
        configs = [(row.kind, row.key, row.incumbent, bool(row.measured_outcome))
                   for row in session.scalars(select(ConfigVersion))]
    challengers = [c for c in configs if not c[2]]
    results.append(nightly.stage_ran(
        nightly.CHALLENGERS, read=len(configs), found=len(challengers),
        incumbents=sum(1 for c in configs if c[2]),
        incumbents_unmeasured=sum(1 for c in configs if c[2] and not c[3]),
        evaluated={"ran": evaluated["ran"], "runs": len(evaluated.get("runs") or []),
                   "compared": len(evaluated.get("compared") or []),
                   "proposed": evaluated.get("proposed") or [],
                   "why": evaluated.get("why")},
        bootstrap=booted))

    sweep = freshness.sweep(ctx.db)
    stuck = sorted(set(sweep["stale_learning"]) | set(sweep["churning"])
                   | set(sweep["never_measured"]))
    results.append(nightly.stage_ran(nightly.BOTTLENECKS,
                                     read=len(sweep["departments"]), found=len(stuck),
                                     stale=sweep["stale_learning"],
                                     churning=sweep["churning"],
                                     never_measured=sweep["never_measured"]))

    # QUEUE opens bounded proposals from each cell's own self-review and stops there. Every
    # one goes through cells.propose -- the governance boundary, the rollback requirement and
    # the declared surfaces -- and nothing here tests or promotes: #190's pipeline and #178's
    # tiers decide that, and a nightly job that could promote is a company rewriting itself
    # faster than it can observe the results.
    queued = profiles.queue_proposals(ctx.db)
    results.append(nightly.stage_ran(
        nightly.QUEUE, read=queued["cells_reviewed"], found=queued["persisted"],
        proposals_seen=queued["proposals_seen"],
        queued=[{"improvement": q["improvement"], "cell": q["cell"], "kind": q["kind"]}
                for q in queued["queued"]],
        already_open=len(queued["already_open"]),
        refused=queued["refused"],
        resolved_by_measurement=len(queued["resolved_by_measurement"])))

    results.append(nightly.stage_ran(nightly.DELTA, read=len(results), found=len(results)))
    delta = nightly.delta(results, previous=previous)

    detail = {"verdict": delta["verdict"], "did_not_run": delta["did_not_run"],
              "total_read": delta["total_read"], "total_found": delta["total_found"],
              "delta": delta}
    ctx.audit("improve.nightly", detail=detail)
    return detail


def _research_flags(db) -> list | dict:
    try:
        from ..intel import research_agent

        return research_agent.architecture_flags(db)
    except Exception as exc:  # noqa: BLE001 - reported beside the review, never fatal to it
        return {"error": f"{type(exc).__name__}: {str(exc)[:160]}"}


@handlers.register("improve.weekly")
def handle_weekly_evolution(ctx: JobContext) -> dict:
    """The weekly deep cycle, and the architecture review that must be able to subtract (#194).

    Eight domains, each audited rather than visited: a domain with nothing read is
    `not_audited`, and the cycle will not call itself complete while one remains. The
    architecture half proposes nothing on its own here -- it reports what the freshness sweep
    and the velocity review found, and a week that only added would be asked why.

    It also acts (#100, #192). The retirement review runs over the cells' own records and
    its merge/retire recommendations are the architecture changes the cycle judges -- never
    applied here, because retiring a department is the owner's decision. And the approved,
    tested, lowest-risk improvements are executed through `cells.promote` with its tier
    limits; everything else is queued for the authority its tier names.

    GREEN: reads rows, may promote a scoring-tier change an independent judge approved,
    writes an audit record. Spends nothing.
    """
    from sqlalchemy import func, select

    from ..core.models import (AuditLog, CapabilityPoint, Incident, Job, JobStatus,
                               LedgerEntry, PatternVersion, SupportCase)
    from ..improve import director, freshness, roi, weekly
    from ..swarm.orchestrate import retirement_review

    readings = []
    with ctx.db.session() as session:
        points = session.scalar(select(func.count()).select_from(CapabilityPoint)) or 0
        incidents = session.scalar(select(func.count()).select_from(Incident)) or 0
        open_incidents = session.scalar(select(func.count()).select_from(Incident)
                                        .where(Incident.resolved.is_(False))) or 0
        cases = session.scalar(select(func.count()).select_from(SupportCase)) or 0
        ledger = session.scalar(select(func.count()).select_from(LedgerEntry)) or 0
        versions = session.scalar(select(func.count()).select_from(PatternVersion)) or 0
        uncertified = session.scalar(select(func.count()).select_from(PatternVersion)
                                     .where(PatternVersion.certified.is_(False))) or 0
        jobs = session.scalar(select(func.count()).select_from(Job)) or 0
        dead = session.scalar(select(func.count()).select_from(Job)
                              .where(Job.status == JobStatus.DEAD)) or 0
        tournaments = session.scalar(select(func.count()).select_from(AuditLog)
                                     .where(AuditLog.action == "creative.tournament")) or 0

    sweep = freshness.sweep(ctx.db)
    stuck = sorted(set(sweep["stale_learning"]) | set(sweep["churning"]))

    # Each domain reports the rows it actually read. Several are zero in shadow mode, and a
    # zero here reads `not_audited` rather than clean, which is what keeps the weekly report
    # from describing a healthy business nobody has looked at. Conversion, ads, support and
    # cost are read from their own tables by `improve.evolution` (#194), never constants.
    from ..improve import evolution

    measured = evolution.domain_findings(ctx.db)
    for domain, read, found in (
            ("product_creativity", points + tournaments, len(stuck)),
            ("pattern_correctness", versions, uncertified),
            ("competitor_intelligence", len(sweep["departments"]),
             len(sweep["stale_learning"])),
            ("conversion", measured["conversion"]["read"], measured["conversion"]["findings"]),
            ("ads", measured["ads"]["read"], measured["ads"]["findings"]),
            ("support", measured["support"]["read"], measured["support"]["findings"]),
            ("infrastructure", incidents + jobs, open_incidents + dead),
            ("cost", measured["cost"]["read"], measured["cost"]["findings"])):
        note = (measured.get(domain) or {}).get("why", "")
        readings.append(weekly.DomainReading(domain=domain, read=read, findings=found,
                                             note=note[:300]))

    # #85: the catalogue's own jury autopsy, computed on every request and never kept, is
    # kept as a lesson -- once per distinct pattern of deaths, so a week with the same
    # catalogue adds nothing.
    from ..creative.audit import persist_catalogue_audit

    catalogue_memory = persist_catalogue_audit(ctx.db)["lesson"]

    # #192: the retirement review over the cells' own records, fed to the cycle as the
    # architecture changes it has to judge. Recommendations only: nothing is retired here.
    candidates = director.retirement_candidates(ctx.db)
    review = retirement_review(candidates["cells"])
    changes = [weekly.ArchitectureChange(
                   move=weekly.RETIRE, subject=r["cell"], proposed_by="improvement_director",
                   because=(f"{r['reason']}; preserve {len(r['preserve'])} lesson(s) "
                            f"before any retirement"))
               for r in review["retire"]]
    changes += [weekly.ArchitectureChange(
                    move=weekly.MERGE, subject=r["cell"], proposed_by="improvement_director",
                    because=(f"{r['reason']}, into {r['into']}; preserve "
                             f"{len(r['preserve'])} lesson(s) first"))
                for r in review["merge"]]
    # #194: the architecture review can add. A specialist is proposed where the rows show
    # work nothing can own -- a domain with findings and no agent holding its job types, or
    # unowned open work of one kind (#176) -- and the additions reach the owner as one card.
    added = evolution.additions(ctx.db, measured)
    changes += added
    # #194: the fourth move. A department's metric UNMEASURED for three cycles while a proxy
    # reads rows, or moving its good way while its realised outcomes contradict it, becomes
    # a REVISE_METRIC change under `improve.weekly`'s rules (never self-proposed, never
    # argued from the number), carded to the owner. `cells_unmeasured` is written into this
    # cycle's row so the streak is read from rows next week rather than remembered.
    unmeasured_now = evolution.unmeasured_cells(ctx.db)
    revisions = evolution.metric_revisions(ctx.db, unmeasured_now=unmeasured_now)
    changes += revisions["changes"]
    cycle = weekly.cycle(
        readings, changes,
        nothing_to_subtract_because=("" if review["retire"] or review["merge"] else
                                     "the retirement review found no idle or redundant cell "
                                     "this week"))
    add_card = evolution.route_owner_card(
        ctx.db, evolution.ADD_CARD_KEY, [f"add {c.subject}: {c.because}" for c in added],
        reason=("#194: adding a specialist agent is a permission change, reviewed like any "
                "other; the weekly cycle found work no current agent can own"))
    revise_card = evolution.route_owner_card(
        ctx.db, evolution.REVISE_CARD_KEY,
        [f"revise {c.subject}: {c.replaces_metric} -> {c.new_metric}: {c.because}"
         for c in revisions["changes"]],
        reason=("#194: revising a department's success measure is the dangerous move; the "
                "old metric's history is preserved and the change is the owner's to make"))
    # #53: the STOP half of the review, from rows. Stale experiments are stopped here; the
    # cadence, polish, query and infrastructure stops reach the owner as one card.
    stops = evolution.stop_list(ctx.db)
    stop_rows = stops["review"]["stop"]["stopped"]
    stop_card = evolution.route_owner_card(
        ctx.db, evolution.STOP_CARD_KEY,
        [f"stop {r['category']} {r['subject']}: {r['reason']}" for r in stop_rows
         if r["category"] != "experiment"],
        reason=("#53: every weekly review produces a STOP list; removing a cadence, a "
                "monitored query or a polishing loop changes how the company runs"))
    # ...and the recommendations reach the owner as one batched card rather than a report
    # (#192). Nothing is disabled: an agent disabled here would dead-letter its cadences.
    retirement_routing = director.route_retirements(ctx.db, review)

    # #100: execute what is approved, tested and low-risk; queue the rest for authority.
    executed = director.execute_approved(ctx.db)
    plan = weekly.roadmap(cycle, carried=[
        {"improvement": q["improvement"], "cell": q["cell"], "waiting_for": q["authority"],
         "why": q["why"]} for q in executed["queued_for_authority"]])
    realised = roi.realised_benefit(ctx.db)
    detail = {"complete": cycle["complete"], "not_audited": cycle["not_audited"],
              "total_read": cycle["total_read"], "total_findings": cycle["total_findings"],
              "architecture": cycle["architecture"],
              "retirement_review": {"keep": review["keep"], "merge": review["merge"],
                                    "retire": review["retire"],
                                    "waiting_for_data": candidates["waiting_for_data"],
                                    "routed": retirement_routing},
              "executed": executed["executed"],
              "queued_for_authority": executed["queued_for_authority"],
              "catalogue_autopsy_lesson": catalogue_memory.get("lesson"),
              "domains_measured": {k: {kk: v[kk] for kk in ("read", "findings", "reading",
                                                             "why")}
                                   for k, v in measured.items()},
              "added": [c.subject for c in added], "add_card": add_card,
              "cells_unmeasured": sorted(unmeasured_now),
              "metric_revisions": {
                  "changes": [c.to_dict() for c in revisions["changes"]],
                  "evidence": revisions["evidence"], "considered": revisions["considered"],
                  "history_cycles_read": revisions["history_cycles_read"],
                  "card": revise_card},
              "stop_list": {"stopped": stop_rows, "executed": stops["executed"],
                            "nothing_to_stop_because": stops["review"]["stop"].get(
                                "nothing_to_stop_because"),
                            "card": stop_card},
              "conflicts": director.conflicts(ctx.db),
              # W4-AGENTS W3 (F-429): evidence the Research Agent says contradicts a current
              # assumption, for this review to weigh. Read only; a flag changes nothing.
              "research_architecture_flags": _research_flags(ctx.db),
              "roadmap": plan,
              "realised_benefit": {k: realised[k] for k in
                                   ("promotions", "assessed", "spent_cad", "hit_rate")}}
    ctx.audit("improve.weekly", detail=detail)
    return detail


@handlers.register("improve.measure")
def handle_capability_measure(ctx: JobContext) -> dict:
    """Measure every capability cell from the rows its `Cell.measure` string names (#90, #94).

    The department had twelve cells, each stating in words how its number is produced, and
    nothing ever produced it: production reported twelve of twelve UNMEASURED because
    `cells.record_capability` had no caller outside a test. This is the caller. One
    deterministic query per cell, the same every day; a cell whose source is empty records
    nothing and says which table has to fill first, because a zero written into an empty
    table reads downstream as "defects: none" when the truth is "defects: unknowable".

    GREEN: reads rows, writes capability points and an audit record. Spends nothing.
    """
    from ..improve import measure

    out = measure.record_all(ctx.db)
    detail = {"recorded": out["recorded"], "repeated": out["repeated"],
              "skipped": out["skipped"],
              "read": out["read"], "found": out["found"], "cells": out["cells"],
              "note": out["note"]}
    ctx.audit("improve.measure", detail=detail)
    return {"ran": True, "measured": out["found"], "of": out["cells"],
            "read": out["read"],
            "cells": [r["cell"] for r in out["recorded"]],
            "repeated": out["repeated"],
            "skipped": {k: v["reason"] for k, v in out["skipped"].items()}}


@handlers.register("improve.mine")
def handle_failure_mine(ctx: JobContext) -> dict:
    """Mine the failures for the pattern behind them and publish each as a routed lesson (#97).

    The nightly sweep runs this as its MINE stage; the handler exists so mining can also be
    driven on demand, because nightly is the minimum sweep and not the only one. Idempotent
    on evidence: an unresolved incident re-read on its thirtieth night is one lesson a month
    old, not thirty.

    GREEN: reads incidents, refusals and dead letters; writes lessons and an audit record.
    """
    from ..improve import mine

    out = mine.mine(ctx.db)
    return {"ran": True, "read": out["read"], "groups": out["groups"],
            "published": out["found"], "reused": len(out["reused"]),
            "regression_fixtures": [f for f in out["regression_fixtures"] if f["captured"]],
            "routed_to": sorted({c for e in out["published"] for c in e["routed_to"]})}


@handlers.register("improve.monitor")
def handle_promotion_monitor(ctx: JobContext) -> dict:
    """Judge every promoted change against its newest production reading (#93, #99).

    `cells.monitor` reverts a promotion whose metric came back worse than the sandbox said,
    and nothing called it, so every promotion stayed promoted because nobody was looking.
    This looks, once per new production reading, and only at readings neither the promotion
    nor the monitor wrote itself -- reading either back would make every promotion hold by
    construction.

    GREEN: reads capability points, may revert an improvement row, writes an audit record.
    """
    from ..improve import bootstrap, monitor, runner

    bootstrap.ensure(ctx.db)
    out = monitor.sweep(ctx.db)
    # Trial-metric promotions (#92, #164, #180) are judged by re-running their own trial on
    # data recorded since they won -- and reverted, with the change undone, when it reads worse.
    trials = runner.monitor_trials(ctx.db)
    ctx.audit("improve.monitor_trials", detail={
        "judged": trials["judged"], "reverted": trials["reverted"],
        "rollback_pending": trials["rollback_pending"],
        "waiting": len(trials["waiting"])})
    return {"ran": True, "promoted": out["promoted"], "judged": out["judged"],
            "held": len(out["held"]),
            "reverted": ([r["improvement"] for r in out["reverted"]]
                         + [r["improvement"] for r in trials["reverted"]]),
            "rollback_proposals": ([r["rollback"]["incident"] for r in out["reverted"]]
                                   + [r["incident"] for r in trials["reverted"]]),
            "trial_monitoring": {"judged": len(trials["judged"]),
                                 "reverted": trials["reverted"],
                                 "waiting": len(trials["waiting"])},
            # C-81: a rollback decided and not yet verified complete stays on the PROMOTED
            # row and is resumed next pass; it is never reported as reverted.
            "rollback_pending": [r["improvement"] for r in trials["rollback_pending"]],
            "waiting": len(out["waiting"]), "unchanged": len(out["unchanged"])}


@handlers.register("improve.self_tune")
def handle_self_tune(ctx: JobContext) -> dict:
    """The self-improvement team's daily pass (ENG-IMPROVE, owner directive 2026-11-20).

    Judges live champion/challenger trials of allowlisted tunables (promotion on a
    statistically meaningful KPI gain, automatic rollback on regression), checks every
    department's KPI -> lessons -> consumer loop, and files / verifies engineering change
    requests. A change request is a row: production never edits or deploys code.

    GREEN: reads rows, may change a tunable champion inside its declared bounds, writes
    si_* / engineering_change_requests rows and audit records. Spends nothing.
    """
    from ..improve import self_improve

    out = self_improve.cycle(ctx.db)
    ctx.audit("improve.self_tune.cycle",
              detail={k: out[k] for k in ("work_done", "trials_judged", "loops_closed",
                                          "departments", "ecrs_filed", "ecrs_merged",
                                          "ecrs_verified", "ecrs_reopened",
                                          "parked_improve_loops")})
    return out


@handlers.register("improve.code")
def handle_improve_code(ctx: JobContext) -> dict:
    """ENG-AUTOCODER (D-OWNER-AUTOCODER): one engineering change request, from pick to a
    reviewed `auto/ecr-<id>` branch or a recorded refusal (`improve.autocoder.run`).

    BUILD class, build plane. Every model call goes through `failover.job_gateway` with this
    job's id (reserved, ceiling-checked, billed per job) under hard per-request and monthly
    autocoder budgets. Deterministic rails gate the diff; an independent reviewer must SHIP
    it; only an `auto/*` ref may be pushed. Executes nothing the model wrote (B19 A1): the
    targeted + mandatory suites run in the `autocoder-ci` GitHub Actions sandbox, and only a
    green status read back makes a request `code_certified`. Never deploys:
    promotion is the certify-and-promote pipeline's. OFF unless BRAMBLELOOP_AUTOCODER_ENABLED
    is 1; enabled without BRAMBLELOOP_GITHUB_TOKEN it reports UNKNOWN with the blocker named
    and spends nothing.
    """
    from ..improve import autocoder

    out = autocoder.run(ctx.db, registry=ctx.registry, job_id=ctx.job.id)
    ctx.audit("improve.code.run", detail={k: out.get(k) for k in (
        "status", "ecr", "reason", "branch", "sha", "spent_cad", "work_done")})
    return out


@handlers.register("improve.sandbox")
def handle_improve_sandbox(ctx: JobContext) -> dict:
    """Take eligible proposals through a sandbox trial, test, judge, and promote or route (#92).

    Proposals were opened nightly and then sat in PROPOSED for ever: nothing moved one to
    TESTING, recorded its tests or approved it. `improve.runner` is that step. It evaluates a
    proposal only with a registered trial that re-derives the result from recorded rows,
    records regression and adversarial runs through `cells.record_test`, has the evaluator --
    never the proposer -- approve, promotes a pre-authorised tier through `cells.promote`, and
    puts every other tier in the owner queue until the owner's decision is recorded.

    GREEN: reads rows, may move improvement rows and promote a pre-authorised change, may
    queue an owner card. Spends nothing and calls no model.
    """
    from ..improve import runner

    out = runner.run(ctx.db)
    detail = {k: out[k] for k in ("sandboxed", "tested", "approved", "promoted",
                                  "owner_cards", "held", "cards_closed", "note", "anchored",
                                  "rejected", "executed", "prioritised", "unprioritised",
                                  "discipline")}
    detail["waiting"] = len(out["waiting"])
    # W4-LEARN: what the bounded backlog decided this pass (verified/expired/deferred counts).
    bounded = out.get("backlog") or {}
    detail["backlog"] = ({"error": bounded["error"]} if "error" in bounded else
                         {k: len(bounded.get(k) or []) for k in
                          ("verified", "regressed", "expired", "deferred", "waiting")}
                         | {"open_before": bounded.get("open_before"),
                            "open_after": bounded.get("open_after")})
    ctx.audit(runner.ACTION, detail=detail)
    return {"ran": True, **detail, "waiting_detail": out["waiting"][:20]}


@handlers.register("improve.league")
def handle_improve_league(ctx: JobContext) -> dict:
    """Register challengers, compare them on recorded runs, promote or card, roll back (#95, #180).

    GREEN: registers configuration versions, judges recorded runs, may promote a
    pre-authorised configuration or roll back one the league promoted, may queue an owner
    card. Runs no challenger itself: producing a run is a model call, and this makes none.
    """
    from ..improve import league

    out = league.cycle(ctx.db)
    detail = {"challengers_registered": {k: out["challengers_registered"][k]
                                         for k in ("registered", "unchanged", "skipped")},
              "compared": out["compared"], "waiting": len(out["waiting"]),
              "refused": out["refused"], "promoted": out["promoted"],
              "owner_cards": out["owner_cards"], "held": out["held"],
              "rolled_back": out["rolled_back"], "cards_closed": out["cards_closed"],
              "note": out["note"]}
    ctx.audit("improve.league", detail=detail)
    return {"ran": True, **detail}


@handlers.register("improve.replay")
def handle_improve_replay(ctx: JobContext) -> dict:
    """Replay historical jobs under the job-priority policy and its challengers (#95, #180, #187).

    The league's producer of runs. Deterministic: the historical jobs are the tasks, the
    newest fifth of the days the holdout, and each configuration's showing is recorded with
    `league.record_run`. A challenger that beats the incumbent on the shared days and holds on
    the holdout becomes an improvement hypothesis the sandbox judges (#92); one that does not
    is retired with its verdict. Too little history is UNMEASURED, never a verdict.

    GREEN: reads jobs, registers configuration versions, records runs and may open an
    improvement proposal. Calls no model and spends nothing.
    """
    from ..improve import replay

    out = replay.cycle(ctx.db)
    ctx.audit(replay.ACTION, detail={k: out.get(k) for k in (
        "ran", "reading", "incumbent", "jobs", "days", "runs", "compared", "proposed",
        "retired", "challengers_registered", "challengers_reopened", "why", "watched")})
    return out


@handlers.register("teardown.enforce")
def handle_teardown_enforce(ctx: JobContext) -> dict:
    """Teardown findings as enforced requirements, checked and routed to their consumers.

    #153-#161. Every certified product is checked against the requirements the recorded
    teardown findings imply (exceed a benchmark's strength, prevent its trap, settle what
    benchmarks disagree about, never fall below a floor the sandbox promoted); `store.publish`
    reads the same check through the release gates and refuses on it. Each requirement is
    published once on the lesson bus to the departments that consume it (Pattern Help,
    creative assets, quality), whose own handlers read their inboxes and record acting on it.

    GREEN: reads findings and products, writes lessons and an audit record. Spends nothing.
    """
    from ..improve import bus
    from ..teardown import enforce

    out = enforce.sweep(ctx.db)
    subjects = {"pdf": "instruction_clarity", "pattern_help": "instruction_clarity",
                "premium_standard": "chart_quality", "video": "delivery_experience",
                "delivery_bundle": "delivery_experience", "support": "delivery_experience"}
    published = []
    for req in enforce.requirements(ctx.db):
        if not req["binding"]:
            continue
        subject = subjects.get(req["consumers"][0], "delivery_experience")
        lesson = bus.publish(
            ctx.db, origin_cell="quality", subject=subject,
            statement=(f"Teardown requirement {req['key']} ({req['kind']}) binds "
                       f"{'/'.join(req['consumers'])}: {req['requirement'][:220]}"),
            evidence_ref=f"teardown_requirement:{req['key']}:{req['kind']}",
            confidence="observed")
        published.append(lesson)
    out["lessons"] = sorted(set(published))
    ctx.audit(enforce.ACTION, detail={k: out[k] for k in (
        "requirements", "binding", "provisional", "by_consumer", "blocked", "products",
        "reading", "note", "lessons")} | {"video_specification": out["video_specification"][:20],
                                           "pattern_help": out["pattern_help"][:20]})
    return out


@handlers.register("finance.governor")
def handle_finance_governor(ctx: JobContext) -> dict:
    """The governor's readings on a cadence, each acted on when it is measurable (#188).

    A per-agent spend spike opens an incident and pauses that agent's spend for the rest of
    its UTC day with a hold in the reservation table, which the ceiling check at dispatch
    refuses against; no ceiling is raised or rewritten. Marginal value below break-even opens
    an incident for the owner. The parallelism advice is written onto the latest swarm
    allocation, where `swarm.orchestrate.lane_concurrency` reads it. Unmeasurable readings
    act on nothing and say why.
    """
    from ..finance import governor

    out = governor.enforce(ctx.db)
    return {"ran": True, "paused": out["paused"], "incidents": out["incidents"],
            "unit_cost": out.get("unit_cost"),
            "marginal_value": out["marginal_value"], "parallelism": out["parallelism"],
            "allocation_fed": out["allocation_fed"],
            "company_anomaly_measurable": bool(out["company_anomaly"].get("measurable")),
            "agents_spiking": out["agent_anomalies"]["spiking"],
            "ceilings_changed": out["ceilings_changed"]}


@handlers.register("creative.style_learning")
def handle_style_learning(ctx: JobContext) -> dict:
    """Daily: creative performance by asset style, and promotion of measured winners (#82).

    Tags every listing frame from its record (no model call), aggregates recorded listing
    outcomes by style above stated minimums, and records a hero preference only for a style
    that beat the pooled alternative on a measured sample. Nothing live today, so the honest
    result is UNMEASURED with its reason.

    GREEN: reads listing assets and outcomes; writes brand_knowledge preferences only.
    """
    from ..creative import style_learning

    out = style_learning.learn(ctx.db)
    ctx.audit("creative.style_learning", detail={
        "status": out["status"], "why": out["why"], "promoted": out["promoted"],
        "refused": len(out["refused"]), "styles_tagged": out["styles_tagged"]})
    return {"ran": True, **out}


@handlers.register("creative.outcome_learning")
def handle_outcome_learning(ctx: JobContext) -> dict:
    """Daily: concept attributes joined to outcomes, and the novelty-is-not-success check (#89).

    GREEN: reads concepts, listing outcomes, orders and support cases; writes an audit record.
    """
    from ..creative import outcome_learning

    out = outcome_learning.learn(ctx.db)
    summary = {"status": out["status"], "why": out["why"], "concepts": out["concepts"],
               "concepts_with_outcomes": out["concepts_with_outcomes"],
               "novelty": {k: out["novelty"].get(k) for k in (
                   "status", "high_novelty_outperforms", "novelty_is_rewarded", "why")}}
    ctx.audit("creative.outcome_learning", detail=summary)
    return {"ran": True, **summary}


@handlers.register("seasonal.harvest")
def handle_season_harvest(ctx: JobContext) -> dict:
    """Daily: harvest every seasonal event's most recent *passed* occurrence (#298).

    An occurrence already harvested as measured is skipped; one refused for want of orders is
    re-read, because late orders and exports arrive. Never touches an event that has not
    passed.

    GREEN: reads orders, assets, support and market signals; writes season_harvests.
    """
    from ..seasonal import harvest

    out = harvest.harvest_due(ctx.db)
    ctx.audit("seasonal.harvest", detail={"measured": out["measured"],
                                          "ran": len(out["ran"]),
                                          "skipped": len(out["skipped"])})
    return {"ran": True, **out}


@handlers.register("ops.health")
def handle_health_sweep(ctx: JobContext) -> dict:
    """The continuous health sweep, and the repairs this system can actually perform (#185).

    Every fifteen minutes. The verdict this produces is deliberately allowed to say `idle`:
    a container can serve 200s, tick a worker, run a scheduler, hold an empty queue and
    complete nothing for a week, with every liveness signal green, because none of them is
    about work.

    It repairs nothing itself, and that is the finding rather than a gap. Both obvious
    repairs already happen: a lease is reclaimed on every queue claim, and a dead letter is
    re-driven once per deploy -- which is the right trigger, because a dead letter is fixed
    by a code change and a fifteen-minute timer would re-run a failure nothing has fixed,
    ninety-six times a day. What cannot be fixed at all -- a container restart, a missing
    credential, money already spent -- is escalated by name rather than attempted, because a
    repair that is announced and does not happen is worse than none: nobody looks.

    Escalation waits for persistence. One bad sweep is a blip and a deploy produces several;
    the same signal failing across consecutive sweeps is a condition, and only that raises an
    incident. The escalation carries the readings that produced it, because the first
    question anybody asks about an alert is what it actually saw.

    GREEN: it reads records, re-drives jobs the queue already permits, writes audit rows and
    incidents, and spends nothing.
    """
    import os
    from datetime import datetime, timezone

    from sqlalchemy import desc, select

    from ..core.models import AuditLog
    from ..ops import health

    with ctx.db.session() as session:
        readings = health.read(
            session, runner_state=_runner_state(), env=dict(os.environ),
            # Both are facts about this moment rather than about a shared variable: this
            # handler is running inside a worker's job, and the job arrived from a cadence.
            executing_worker=True,
            from_cadence=bool((ctx.job.inputs or {}).get("cadence")))
        verdict = health.verdict(readings)
        remediation = health.remediation(session, readings)

    # History for the persistence rule, from this handler's own audit trail. A record that
    # lives only in memory forgets every condition each time the container is replaced,
    # which is exactly when conditions happen.
    with ctx.db.session() as session:
        rows = list(session.scalars(
            select(AuditLog).where(AuditLog.action == "ops.health")
            .order_by(desc(AuditLog.id)).limit(health.ESCALATE_AFTER_SWEEPS - 1)))
    history = []
    for row in reversed(rows):
        bad = ((row.detail or {}).get("bad") or [])
        history.append([health.Reading(sig, health.DOWN) for sig in bad
                        if sig in health.SIGNALS])
    history.append(readings)
    persistence = health.persistence(history)

    detail = {
        "state": verdict["state"],
        "bad": sorted(set(verdict["down"]) | set(verdict["degraded"])),
        "why": verdict["why"],
        "repaired_elsewhere": remediation["repaired_elsewhere"],
        "must_escalate": remediation["must_escalate"],
        "persistent": persistence["persistent"],
        # F-343 (K7): executing / completed / observer-waiting / blocked / unknown.
        "activity": (verdict.get("activity") or {}).get("state"),
    }
    ctx.audit("ops.health", detail=detail)

    # A health incident closes when its signal reads healthy again, and says what it read.
    # Before this, `health:<signal>` rows were opened on persistence and never closed, so a
    # signal that recovered stayed "bad for three sweeps" on the incident page indefinitely.
    from ..ops import incident_lifecycle

    by_signal = {r.signal: r for r in readings}
    raised = []
    with ctx.db.session() as session:
        def _still_bad(row) -> bool:
            reading = by_signal.get(row.signature.split(":", 1)[-1])
            # A signal this sweep did not read at all is not evidence of recovery.
            return reading is None or reading.bad

        def _recovered(row) -> str:
            reading = by_signal[row.signature.split(":", 1)[-1]]
            return (f"{reading.signal} read {reading.state} on the sweep at "
                    f"{datetime.now(timezone.utc).isoformat()}"
                    + (f": {reading.why}" if reading.why else "")
                    + f" (evidence: {reading.evidence})")

        life = incident_lifecycle.reconcile(session, "health:", _still_bad,
                                            resolution=_recovered)
        for signal in persistence["persistent"]:
            signature = f"health:{signal}"
            if signature in life["still_open"]:
                continue
            reading = by_signal.get(signal)
            incident_lifecycle.open_or_restate(
                session, signature=signature, severity="P1",
                summary=(f"{signal} has been bad for "
                         f"{health.ESCALATE_AFTER_SWEEPS} consecutive sweeps"),
                detail={"signal": signal,
                        "reading": reading.to_dict() if reading else None,
                        "consecutive": persistence["consecutive"].get(signal),
                        "escalation": [e for e in remediation["must_escalate"]
                                       if e["signal"] == signal]})
            raised.append(signature)
    detail["escalated"] = raised
    detail["recovered"] = life["resolved"]
    # W4-FMBATCH1 (F-139/F-140/F-149): one incident per homogeneous dead-letter backlog,
    # noisy signals raised as defects, and the disk trend read before ENOSPC. Guarded.
    from ..ops import signal_hygiene

    try:
        with ctx.db.session() as session:
            detail["hygiene"] = signal_hygiene.sweep(
                ctx.db, session, facts=(_runner_state() or {}).get("disk"))
    except Exception as exc:  # noqa: BLE001
        detail["hygiene"] = {"state": "UNKNOWN", "error": type(exc).__name__}
    # S2 review 6979817823 LOW: a process-wide switch to a routed-only vendor stops all model
    # work; it is raised as an owner card naming the per-task routes. Guarded.
    try:
        from ..gateway import providers as _vendors

        detail["model_vendor"] = _vendors.vendor_switch_card(ctx.db)
    except Exception as exc:  # noqa: BLE001
        detail["model_vendor"] = {"state": "UNKNOWN", "error": type(exc).__name__}
    # Verdict 6998037105: an invalid per-task route refuses its task; the owner is told which.
    try:
        from ..gateway import providers as _vendors

        detail["model_routes"] = _vendors.routes_card(ctx.db)
    except Exception as exc:  # noqa: BLE001
        detail["model_routes"] = {"state": "UNKNOWN", "error": type(exc).__name__}
    # W4-FMBATCH1 (F-171): a model/vision probe that answered with a failure opens an
    # incident naming the provider and reason class (owner-actionable for credit/auth).
    from ..ops import provider_health

    try:
        with ctx.db.session() as session:
            detail["provider_health"] = provider_health.reconcile(ctx.db, session)
    except Exception as exc:  # noqa: BLE001
        detail["provider_health"] = {"state": "UNKNOWN", "error": type(exc).__name__}
    # W6 P0-SECRET-LEAK-ESCALATE: a secret the F-159 log guard caught in this process
    # becomes one incident and one owner rotation action (names and fingerprints only,
    # never a value). Guarded; it can never fail the health sweep.
    from ..ops import secret_leak

    try:
        with ctx.db.session() as session:
            detail["secret_leak"] = secret_leak.escalate(session)
    except Exception as exc:  # noqa: BLE001
        detail["secret_leak"] = {"status": "UNKNOWN", "error": type(exc).__name__}
        # Fail closed: a caught secret whose escalation raised still opens an incident
        # (error type only, never a value). Guarded; it can never fail the health sweep.
        try:
            if secret_leak.guard.summary().get("status") == "CAUGHT":
                with ctx.db.session() as session:
                    detail["secret_leak"] = secret_leak.escalation_failed(
                        session, type(exc).__name__)
        except Exception as exc2:  # noqa: BLE001
            detail["secret_leak"]["fallback_error"] = type(exc2).__name__
    # W4-FMBATCH1 (F-720): stale ready work with an idle worker is diagnosed by cause.
    from ..ops import useful_work

    try:
        with ctx.db.session() as session:
            detail["ready_work_alarm"] = useful_work.alarm(ctx.db, session)
    except Exception as exc:  # noqa: BLE001
        detail["ready_work_alarm"] = {"state": "UNKNOWN", "error": type(exc).__name__}

    # wave-3 K7: the ops-truth sweep rides this cadence -- owner-action expiry (F-180),
    # systemic halt escalation (F-168), postcondition read-back (F-124), incident-learning
    # recurrence (F-392), the rollback baseline (F-176) and the daily readiness re-proof
    # (F-199). Guarded inside; it can never fail the health sweep.
    from ..ops import truth as ops_truth

    try:
        detail["truth"] = ops_truth.sweep(ctx.db)
    except Exception as exc:  # noqa: BLE001
        detail["truth"] = {"error": type(exc).__name__}
    ctx.audit("ops.truth.sweep", detail=detail["truth"])
    return detail


def _runner_state() -> dict:
    """What the in-process runner knows, when there is one."""
    try:
        from ..app import runner
    except Exception:  # pragma: no cover - the worker can run without the web app
        return {}
    return runner.STATE.to_dict()


@handlers.register("ops.sentinel")
def handle_stale_artefact_sentinel(ctx: JobContext) -> dict:
    """The permanent sentinel #173 asks for, against the artefacts that actually exist.

    Hourly. It compares every recorded artefact against the fingerprints the system holds
    now, and it also accounts for the artefacts that exist downstream with no provenance row
    at all -- because a sweep of the instrumented estate is not a sweep of the estate, and an
    artefact nobody fingerprinted has no mismatch to report.

    A mismatch raises a blocking incident against the product's own slug, which is the flag
    the publish path already consults, and asks for a rebuild. An absence raises a
    non-blocking one and joins the instrumentation backlog: blocking on absence today would
    halt the whole catalogue over instrumentation nobody fitted, which is a different problem
    from a stale artefact. `provenance.graduation()` says when that backlog is closed.

    GREEN: it reads records, writes incidents and audit rows, changes no artefact and spends
    nothing.
    """
    from ..ops import artefacts as provenance

    with ctx.db.session() as session:
        current = provenance.current_from_db(session)
        expected = provenance.expected_from_db(session)
        report = provenance.sweep(session, current=current, expected=expected)
        # F-162 (K7): a class whose backlog is closed is declared graduated, once; from the
        # next sweep an absent row in that class blocks its product's release.
        graduated_now = provenance.declare_graduations(session, current=current,
                                                       expected=expected)
        gate = provenance.graduation(session, current=current, expected=expected)
        # eng/stale-rebuild-loop: a rebuild-incomplete row closes when the deterministic
        # provenance check reads none of its product's artefacts stale -- the same evidence
        # that closes the sentinel's own rows above. (Rows written before the product slug
        # was filed carry it only in the signature.)
        from sqlalchemy import select as _select

        from ..core.models import Incident as _Incident
        from ..core.models import utcnow as _utcnow
        from ..ops import incident_lifecycle as _life

        # Review M-C of 4b683993: closed only on positive evidence -- every artefact the row
        # names (or, for a row naming none, every recorded artefact of the product, of which
        # there must be at least one) reads FRESH or SUPERSEDED, and none of the product's
        # artefacts reads STALE. An artefact with no provenance row, an UNPROVEN or retired
        # one, or a product with no rows at all is not evidence of a delivered rebuild; the
        # row stays open with the verdicts it actually read.
        by_key = {f"{v['artefact_class']}:{v['artefact_key']}": v
                  for v in report.get("verdicts", [])}
        by_slug: dict[str, list[dict]] = {}
        for v in report.get("verdicts", []):
            by_slug.setdefault(v.get("product_slug") or "", []).append(v)
        settled = (provenance.FRESH, provenance.SUPERSEDED)
        incomplete_close, incomplete_open = [], {}
        legacy_restart: list[tuple[str, int, list[str]]] = []
        from ..ops.rebuild_graph import (held_before_deploy, held_policy_cause_cleared,
                                         held_without_own_stage, legacy_incomplete,
                                         release_cleared_hold)
        # eng/publish-unhalt U3: what refuses on policy now -- the cause an exhausted hold
        # recorded is re-read against this, never against the hold's own wording alone.
        try:
            from ..gates.platform_policy import freshness as _fresh
            from ..gates.platform_policy import unreviewed_changes as _unrev

            _pol = _fresh(ctx.db)
            policy_unreviewed = {str(c["source"]) for c in _unrev(ctx.db)}
            policy_not_current = ({e["source"] for e in _pol["stale"]}
                                  | set(_pol["never_checked"]))
            policy_readable = True
        except Exception:  # noqa: BLE001 - unreadable policy releases no hold
            policy_unreviewed, policy_not_current, policy_readable = set(), set(), False
        retired_slugs = provenance._retired_slugs()
        retired_close: list[str] = []
        obsolete_close: list[str] = []
        latest_ = getattr(current, "latest_version", None) or {}
        holds_released: list[str] = []
        released_restart: list[tuple[str, int, list[str], str]] = []
        stageless_restart: list[tuple[str, int, list[str], str, dict]] = []
        redeploy_restart: list[tuple[str, int, list[str], str, dict]] = []
        redeploy_rearmed: list[str] = []
        rearm_verdicts: dict[str, int] = {}
        refusal_categories: dict[str, int] = {}
        for r in list(session.scalars(_select(_Incident).where(
                _Incident.signature.like(f"{REBUILD_INCOMPLETE_SIGNATURE}:%"),
                _Incident.resolved == False))):  # noqa: E712
            slug_ = r.signature.split(":", 1)[1]
            if not r.product_slug:
                r.product_slug = slug_       # review M-A: file legacy rows against the product
            # eng/publish-unhalt U2: a retired legacy-duplicate product is never rebuilt, so
            # its row could never close and it held the systemic halt open. The product's
            # retirement (products.launch0.LEGACY_DUPLICATES) is the cleared cause.
            if slug_ in retired_slugs:
                retired_close.append(r.signature)
                continue
            if policy_readable:
                cleared = held_policy_cause_cleared(r.detail, unreviewed=policy_unreviewed,
                                                    not_current=policy_not_current)
                if cleared is not None:
                    release_cleared_hold(r, cleared, now=_utcnow())
                    holds_released.append(slug_)
                    keys_ = [str(k) for k in ((r.detail or {}).get("stale") or [])][:50]
                    if keys_:
                        released_restart.append((slug_, r.id, keys_,
                                                 cleared["held_digest"]))
            # eng/halt-380: a hold counted from attempts that never ran a stage of their own
            # (deduplicated onto an earlier attempt's stage) is released once, onto a fresh
            # budget, with one targeted rebuild at the hold's own change. The row stays OPEN
            # and halting; only verified evidence closes it.
            stageless = held_without_own_stage(session, slug_, r.detail,
                                               final_check=REBUILD_VERIFY_ATTEMPTS,
                                               now=_utcnow())
            if stageless is not None:
                fps_ = dict((r.detail or {}).get("fingerprints") or {})
                release_cleared_hold(r, stageless, now=_utcnow())
                holds_released.append(slug_)
                keys_ = [str(k) for k in ((r.detail or {}).get("stale") or [])][:50]
                if keys_:
                    stageless_restart.append((slug_, r.id, keys_, stageless["held_digest"],
                                              fps_))
            # eng/halt-380-redeploy: an attempt-cap hold filed under an earlier build gets one
            # fresh budget per deploy, with one targeted rebuild at its change. The row stays
            # OPEN and halting; only verified evidence closes it.
            try:
                from ..ops.rebuild_graph import rearm_verdict as _rv
                _v = _rv(session, r.detail)
            except Exception:  # noqa: BLE001 - visibility only
                _v = "unreadable"
            rearm_verdicts[_v] = rearm_verdicts.get(_v, 0) + 1
            if _v == "other_refusal":
                from ..ops.rebuild_graph import refusal_category as _rc
                for _ref in ((r.detail or {}).get("refused_by") or []):
                    _c = _rc(_ref)
                    refusal_categories[_c] = refusal_categories.get(_c, 0) + 1
            redeploy = held_before_deploy(session, r.detail)
            if redeploy is not None:
                fps_ = dict((r.detail or {}).get("fingerprints") or {})
                release_cleared_hold(r, redeploy, now=_utcnow())
                holds_released.append(slug_)
                redeploy_rearmed.append(slug_)
                keys_ = [str(k) for k in ((r.detail or {}).get("stale") or [])][:50]
                if keys_:
                    redeploy_restart.append((slug_, r.id, keys_, redeploy["held_digest"], fps_))
            named = [str(k) for k in ((r.detail or {}).get("stale") or [])]
            # eng/halt-380-h3: the row is per product, the artefacts it names are per
            # release. Names of a release the product has moved past (superseded, retired or
            # gone) are not an outstanding rebuild -- nothing rebuilds them -- so they are
            # set aside and the row is judged on its CURRENT release: what it still names
            # there, or, when it named only obsolete releases, every non-retired artefact
            # of the product (the same positive-evidence rule as a row naming none). A
            # genuinely stale current release still reads STALE and keeps the row open.
            obsolete = {k: why for k in named
                        if (why := provenance.obsolete_release_key(k, slug_, latest_))}
            # eng/halt-380-verify: likewise a name the check reads RETIRED -- its frame row
            # was dropped, its draft superseded -- is no outstanding rebuild: nothing rewrites
            # an artefact that is not there. Set aside with the check's own reason; the row
            # is then judged on the rest exactly as above (positive evidence, nothing STALE).
            vanished_names = {k: str(by_key[k]["retired"]) for k in named
                              if k not in obsolete and k in by_key
                              and by_key[k].get("retired")}
            obsolete.update(vanished_names)
            named = [k for k in named if k not in obsolete]
            own = [v for v in by_slug.get(slug_, []) if not v.get("retired")]
            keys = named or [f"{v['artefact_class']}:{v['artefact_key']}" for v in own]
            read = {k: (by_key[k]["state"] + (" (retired)" if by_key[k].get("retired") else "")
                        if k in by_key else "no provenance row") for k in keys}
            ok = (bool(keys)
                  and all(k in by_key and by_key[k]["state"] in settled for k in keys)
                  and not any(v["state"] == provenance.STALE
                              for v in by_slug.get(slug_, [])))
            if ok and obsolete:
                obsolete_close.append(r.signature)
                r.detail = dict(r.detail or {}, obsolete_release_names=dict(
                    list(obsolete.items())[:50]))
            elif ok:
                incomplete_close.append(r.signature)
            else:
                # ENG-RECOVERY slice 2: a pre-branch row whose product reads nothing STALE
                # is never reached by the propagation below (it enqueues only for moved
                # refs), so it could neither restate onto the bounded budget nor close: it
                # sat in `rebuild_incomplete_legacy_budget_pending` for good. It gets ONE
                # targeted rebuild of what it names (keyed on the row, so once per row);
                # that attempt restates it under the new budget (`budget_reset`) or
                # completes and closes it on verified evidence. Nothing closes here.
                if (legacy_incomplete(r.detail) and keys
                        and not any(v["state"] == provenance.STALE
                                    for v in by_slug.get(slug_, []))):
                    legacy_restart.append((slug_, r.id, keys[:50]))
                incomplete_open[r.signature] = read or {"(none)": "no artefact on file"}
                if obsolete:
                    r.detail = dict(r.detail or {}, obsolete_release_names=dict(
                        list(obsolete.items())[:50]))
                r.detail = dict(r.detail or {}, sentinel_read={
                    "at": _utcnow().isoformat(), "verdicts": dict(list(read.items())[:50])
                    or {"(none)": "no artefact of this product is on file"}})
        incomplete_cleared = _life.resolve_signatures(
            session, incomplete_close,
            resolution=("every artefact this row named reads fresh (or superseded) in the "
                        "provenance check and none of the product's reads stale: the "
                        "outstanding rebuild has been delivered"))
        incomplete_cleared += _life.resolve_signatures(
            session, obsolete_close,
            resolution=("the artefacts this row named belong to a release the product has "
                        "moved past (eng/halt-380-h3: nothing rebuilds a superseded release) "
                        "or no longer exist (eng/halt-380-verify: a dropped frame, a "
                        "superseded draft), and every other artefact it is judged on reads "
                        "fresh (or superseded) with none of the product's reads stale: no "
                        "rebuild of the current release is outstanding"))
        incomplete_cleared += _life.resolve_signatures(
            session, retired_close,
            resolution=("the product is a retired legacy-duplicate concept slug "
                        "(products.launch0.LEGACY_DUPLICATES): it is never rebuilt, so no "
                        "rebuild is outstanding; its design is sold under the slug that "
                        "superseded it"))

    legacy_restarted: list[str] = []
    for slug_, row_id, keys_ in legacy_restart:
        job = ctx.enqueue("listing", "chain.rebuild",
                          {"product_slug": slug_, "artefacts": keys_, "fingerprints": {},
                           "reason": ("legacy rebuild-incomplete row with nothing reading "
                                      "stale: one targeted rebuild onto the bounded budget "
                                      "(ENG-RECOVERY)"),
                           "legacy_restart": row_id},
                          idempotency_key=f"rebuild:legacy-restart:{slug_}:{row_id}")
        if job is not None:
            legacy_restarted.append(slug_)

    # eng/publish-unhalt U3: a released hold gets one targeted rebuild of what it names (keyed
    # on the row and the hold it released, so once per release), whether or not anything reads
    # STALE now -- without it a row whose artefacts read UNPROVEN waited for a retry that the
    # propagation never asks for.
    for slug_, row_id, keys_, digest_ in released_restart:
        job = ctx.enqueue("listing", "chain.rebuild",
                          {"product_slug": slug_, "artefacts": keys_, "fingerprints": {},
                           "reason": ("rebuild-incomplete hold released: the policy refusal "
                                      "it recorded has cleared (eng/publish-unhalt)"),
                           "hold_released": row_id},
                          idempotency_key=f"rebuild:hold-released:{slug_}:{row_id}:{digest_}")
        if job is not None:
            legacy_restarted.append(slug_)

    # eng/halt-380: the released stage-less hold's one rebuild, at the hold's own change (its
    # fingerprints, so the verify pass binds only rows that record the new ones).
    from ..ops.rebuild_graph import change_id as _change_id

    for slug_, row_id, keys_, digest_, fps_ in stageless_restart:
        new_ = {ref: v.get("new") for ref, v in fps_.items()
                if isinstance(v, dict) and v.get("new")}
        job = ctx.enqueue("listing", "chain.rebuild",
                          {"product_slug": slug_, "artefacts": keys_, "fingerprints": fps_,
                           "change_id": _change_id(new_, set(new_)),
                           "reason": ("rebuild-incomplete hold released: the attempts it "
                                      "counted ran no stage of their own (eng/halt-380)"),
                           "hold_released": row_id},
                          idempotency_key=f"rebuild:hold-released:{slug_}:{row_id}:{digest_}")
        if job is not None:
            legacy_restarted.append(slug_)

    # eng/halt-380-redeploy: the re-armed hold's one rebuild on this build, at its own change.
    for slug_, row_id, keys_, digest_, fps_ in redeploy_restart:
        new_ = {ref: v.get("new") for ref, v in fps_.items()
                if isinstance(v, dict) and v.get("new")}
        job = ctx.enqueue("listing", "chain.rebuild",
                          {"product_slug": slug_, "artefacts": keys_, "fingerprints": fps_,
                           "change_id": _change_id(new_, set(new_)),
                           "reason": ("rebuild-incomplete hold re-armed: the attempt cap was "
                                      "reached under an earlier build (eng/halt-380-redeploy)"),
                           "hold_released": row_id},
                          idempotency_key=f"rebuild:hold-released:{slug_}:{row_id}:{digest_}")
        if job is not None:
            legacy_restarted.append(slug_)

    # W4-LISTREADY (delta review N3): a live listing of a superseded release is owner-visible.
    from . import release_recovery

    try:
        superseded_live = release_recovery.superseded_live_listings(ctx.db)
    except Exception as exc:  # noqa: BLE001 - recorded; never fails the sentinel
        superseded_live = {"error": f"{type(exc).__name__}: {str(exc)[:200]}"}

    detail = {
        "checked": report["checked"], "fresh": report["fresh"],
        "stale": report["stale"], "unproven": report["unproven"],
        "invalidated": report["invalidated"],
        "coverage": {"numerator": report["coverage"]["numerator"],
                     "denominator": report["coverage"]["denominator"],
                     "ratio": report["coverage"]["ratio"]},
        "graduated_now": graduated_now,
        "graduated_classes": report["graduated_classes"],
        "publication_blocked": report["publication_blocked"],
        "rebuild": report["rebuild"],
        "may_enforce_unproven": gate["may_enforce_unproven"],
        "superseded_live": superseded_live,
        "incidents_cleared": len(report.get("incidents_cleared") or []),
        "rebuild_incomplete_cleared": incomplete_cleared,
        "rebuild_incomplete_open": dict(list(incomplete_open.items())[:50]),
        "rebuild_incomplete_legacy_restarted": legacy_restarted[:50],
        "rebuild_incomplete_holds_released": holds_released[:50],
        "rebuild_incomplete_redeploy_rearmed": redeploy_rearmed[:50],
        "rebuild_incomplete_rearm_verdicts": rearm_verdicts,
        "rebuild_incomplete_refusal_categories": refusal_categories,
        "rebuild_incomplete_retired_closed": [s_.split(":", 1)[1] for s_ in retired_close][:50],
        "rebuild_incomplete_obsolete_release_closed": [s_.split(":", 1)[1]
                                                       for s_ in obsolete_close][:50],
    }
    ctx.audit("ops.sentinel", detail=detail)

    # A stale artefact is re-derivable, so the sentinel asks for the rebuild rather than
    # only reporting it -- through the dependency graph (#172), not per slug: the refs that
    # moved give the exact downstream rebuild set in topological order, enqueued once per
    # (product, new fingerprint) with the old and new fingerprints and the reason on the
    # job. Publication stays blocked until every descendant's provenance matches again
    # (`rebuild_graph.publication_gate`, read by store.publish and marketing.schedule).
    from ..ops import rebuild_graph

    changed: dict[str, str] = {}
    for v in report.get("verdicts", []):
        if v.get("state") == provenance.STALE:
            for ref in v.get("moved") or []:
                if ref in current:
                    changed[ref] = current[ref]
    detail["rebuild_enqueued"] = []
    detail["rebuild_already_queued"] = []
    if changed:
        from sqlalchemy import select

        from ..core.models import ArtefactProvenance

        with ctx.db.session() as session:
            previous: dict[str, str] = {}
            for row in session.scalars(select(ArtefactProvenance)):
                for ref, fp in (row.inputs or {}).items():
                    if ref in changed and fp != changed[ref]:
                        previous.setdefault(ref, fp)
            from ..publish import release_gates as _rg

            queued = rebuild_graph.enqueue(
                session, ctx.queue, changed=changed, per="product", previous=previous,
                hold=lambda slug: _rg.retry_hold_reason(ctx.db, slug=slug),
                reason=(f"stale-artefact sentinel: {sorted(changed)} moved under "
                        f"{report['stale']} recorded artefact(s)"))
        detail["rebuild_enqueued"] = queued["enqueued"][:50]
        detail["rebuild_already_queued"] = queued["already_queued"][:50]
        detail["rebuild_retried"] = list(queued.get("retried") or [])[:50]
        detail["rebuild_retry_held"] = dict(list((queued.get("retry_held") or {}).items())[:50])
        # ENG-RECOVERY: publication-side policy changes pending review that did NOT hold
        # these rebuilds (they hold publication only), so the readback can see the scope.
        try:
            from ..gates.platform_policy import unreviewed_changes as _uc

            detail["rebuild_policy_publication_only"] = _rg.policy_publication_only(
                _uc(ctx.db))
        except Exception:  # noqa: BLE001 - a readback field never fails the sentinel
            detail["rebuild_policy_publication_only"] = None
        # eng/stale-rebuild-loop: products whose last attempt ended and that are waiting out
        # RETRY_AFTER (or whose retry for today has run) -- not queued, not held.
        detail["rebuild_retry_waiting"] = list(queued.get("retry_waiting") or [])[:50]
        # eng/halt-380-live: of those, the ones whose retry key for this stamp was already used
        detail["rebuild_retry_spent"] = list(queued.get("retry_spent") or [])[:50]
        detail["rebuild_order"] = [r["key"] for r in queued["plan"]["rebuild"]][:50]
        detail["fingerprints"] = {ref: {"old": previous.get(ref), "new": fp}
                                  for ref, fp in sorted(changed.items())}
        ctx.audit("ops.rebuild_propagated", detail={
            k: detail[k] for k in ("rebuild_enqueued", "rebuild_already_queued",
                                   "rebuild_retried", "rebuild_retry_held",
                                   "rebuild_policy_publication_only",
                                   "rebuild_retry_waiting", "rebuild_retry_spent",
                                   "rebuild_order",
                                   "fingerprints")})
    return detail


@handlers.register("ops.provenance_backfill")
def handle_provenance_backfill(ctx: JobContext) -> dict:
    """Lineage for the artefacts that already exist, from evidence already on file (#171).

    The write path now records every derived artefact as it is made. This is for the ones
    made before it did: production held 275 without a row. Each is tied to the job, audit
    row or output hash that proves what made it -- a certificate to its own release hash and
    the `gate.certified` row, a frame to the `assets.build` output carrying its sha256, a
    content piece to the `marketing.schedule` job whose window it was written in -- and an
    artefact nothing on file can account for is left unproven and counted, not invented.
    Every backfilled row says `code_commit=unknown`, because it is.

    GREEN: it reads records, writes provenance and audit rows, changes no artefact and spends
    nothing. Idempotent: a row that exists is never overwritten. `dry_run: true` reports
    without writing.
    """
    from ..ops import backfill

    dry_run = bool(ctx.job.inputs.get("dry_run"))
    with ctx.db.session() as session:
        report = backfill.run(session, dry_run=dry_run)
    ctx.audit("ops.provenance_backfill", detail={
        "dry_run": dry_run, "backfilled": report["backfilled"],
        "left_unproven": report["left_unproven"], "why": report["why"],
        # F-167 (K7): launch-relevant first; obsolete legacy retired, not backfilled.
        "relevance": report.get("relevance", {}).get("counts")})
    return report


@handlers.register("ops.capacity")
def handle_capacity_review(ctx: JobContext) -> dict:
    """This week's allocation, recorded rather than remembered (#30, #5).

    Weekly. The whole argument of #30 is that the mix has to arrive as a number, because the
    default for a system with no audience is to do more engineering -- engineering is the
    work that is here, it always finishes, and it never requires anybody outside this
    company. A module nobody calls *is* "whatever was easiest to pick up", so the allocation
    is a cadence on the same reasoning as #292's re-merchandising review: one that never
    runs is the same as one that does not exist.

    It also records whether the two production queues are open, because that condition and
    the allocation's phase read the same evidence and should be seen to agree.

    GREEN: it reads the regression corpus, certified releases and open incidents, writes an
    audit row, and changes nothing. It spends nothing -- no model call is made.

    Certification repair (C-48, #24, #25, #28, #45, #48, #229, #264, #270, #272): the funnel
    is now read from the database -- listing outcomes, orders, the ledger, published
    listings, support cases and cohorts -- instead of an empty `Observed()`. Every quantity
    with no source is UNMEASURED in the reading, never zero. The week's scale rule, CA$5K
    binding constraint, solver reallocation, per-visitor ranking, bundle attribution,
    holdouts, stress-tested confidence and scale-readiness verdict are written to
    `operating_readings` (kind `growth.weekly`), and a tilt toward more traffic is refused
    when no product passes the readiness gate.
    """
    from ..commerce import lanes
    from ..growth import weekly

    with ctx.db.session() as session:
        qa = lanes.qa_stable(lanes.observe(session))

    as_of = ctx.job.inputs.get("as_of")
    from datetime import date as _date

    today = _date.fromisoformat(as_of) if as_of else _date.today()
    reading = weekly.solve(ctx.db, today=today, qa=qa)
    plan = reading["allocation"]
    stored = weekly.record(ctx.db, reading)
    # #262: next week's forecast is written before the week starts, so that a later solve
    # can score it and lower confidence if the model has been optimistic.
    from ..scale import evidence as scale_evidence
    from ..scale.runrate import observe as _observe

    forecast = scale_evidence.record_forecast(
        ctx.db, _observe(ctx.db, today=today)["observed"], today=today)
    detail = {
        "mix": plan["mix"],
        "phase": plan["phase"],
        "tilted_toward": plan.get("tilted_toward"),
        "constraint": plan.get("constraint"),
        "two_queues_open": qa["stable"],
        "qa_reasons": qa["reasons"],
        "period": reading["period"],
        "reading_id": stored["id"],
        "observed": reading["observed"],
        "unmeasured": reading["unmeasured"],
        "scale_rule": reading["scale_rule"],
        "binding_constraint_5k": reading["binding_constraint_5k"].get("binding")
        or "UNMEASURED",
        "growth_constraint": reading["growth_constraint"].get("primary_constraint")
        or "UNMEASURED",
        "reallocation": reading["reallocation"],
        "scale_ready": reading["scale_readiness"]["ready"],
        "scale_tilt_refused": reading["scale_tilt_refused"],
        "winners_declarable": reading["bundle_attribution"]["winners_declarable"],
        "confidence": reading["confidence"]["probability"],  # F-189: None if UNMEASURED
        "confidence_state": reading["confidence"].get("state"),
        "resilience": reading["confidence"]["resilience_rung"]["evidence"].get("stress_test"),
        "conditions_met": reading["confidence"]["conditions_met"],
        "calibration_ceiling": reading["confidence"]["calibration_ceiling"],
        "forecast_recorded": forecast.get("recorded"),
        "scenario_conversion": reading["scenarios"]["conversion_source"],
        "cac_split": {k: (reading["cac_split"][k].get("value")
                          if isinstance(reading["cac_split"][k], dict) else None)
                      for k in ("new_customer_cac_cad", "blended_cac_cad",
                                "contribution_after_ads_cad")},
    }
    ctx.audit("ops.capacity", detail=detail)
    return detail


@handlers.register("ops.dependencies")
def handle_dependency_sweep(ctx: JobContext) -> dict:
    """#50 continuously and #29 acted on (C-69). Daily.

    The single-point dependency map is probed against the database -- the database itself and
    whether its recovery (the continuity restore) is proved, the model provider, the Etsy API,
    the tester roster -- and a failed probe, a recovery strategy that is missing or unproved,
    or a provider the cost ledger bills that the map does not name, opens an incident (and
    closes it when the probe recovers). The anti-fragility axes are read from the same rows
    and an existential concentration -- one AI provider the whole system runs on, today --
    is raised as an incident rather than written in a note.

    GREEN: reads rows and gates, writes incidents and one audit row. Spends nothing.
    """
    from ..ops import dependencies
    from ..scale import dependency as anti_fragility

    mapped = dependencies.sweep(ctx.db)
    fragility = anti_fragility.act(ctx.db)
    detail = {"failing": mapped["failing"], "unknown": mapped["unknown"],
              "unmapped": mapped["unmapped"], "opened": mapped["incidents_opened"]
              + fragility["incidents_opened"],
              "resolved": mapped["incidents_resolved"] + fragility["incidents_resolved"],
              "existential": fragility["existential"], "axes": fragility["axes"]}
    # W4-FMBATCH1: F-099 provider change watch, F-092 AI dependency register, F-094 trigger.
    from ..gateway import provider_watch

    for key, fn in (("provider_watch", lambda: provider_watch.watch(ctx.db)),
                    ("ai_register", lambda: anti_fragility.register(ctx.db)),
                    ("diversification_trigger",
                     lambda: anti_fragility.diversification_trigger(ctx.db))):
        try:
            detail[key] = fn()
        except Exception as exc:  # noqa: BLE001 - reported UNKNOWN, never as clean
            detail[key] = {"state": "UNKNOWN", "error": f"{type(exc).__name__}: {exc}"[:200]}
    ctx.audit("ops.dependencies", detail=detail)
    return {**detail, "probes": mapped["probes"]}


@handlers.register("growth.conclude")
def handle_growth_conclude(ctx: JobContext) -> dict:
    """Feed results into pre-registered experiments and conclude what they allow (#265, #266).

    Daily. Per registered or running experiment: the expected value is re-estimated from
    measured contribution (None -- UNMEASURED -- while nothing has sold, and an experiment
    whose cost exceeds a measured value is killed), the metric is read from the rows that
    record it, and a reading goes through `record_persisted`, which concludes only at the
    pre-registered sample. A claim without its control present in the data is written as an
    association. With no data it concludes nothing, and says so per experiment. Also
    reports the quick/long balance.

    GREEN: reads outcomes, orders and cohorts; writes experiment rows and an audit row.
    """
    from ..growth.experiments import conclude_all

    out = conclude_all(ctx.db)
    ctx.audit("growth.concluded", detail={
        "examined": out["examined"], "concluded": out["concluded"],
        "killed": out["killed"], "no_data": out["no_data"],
        "balance": {k: out["balance"][k] for k in ("quick", "long", "long_runnable",
                                                   "balanced", "note")}})
    return {k: out[k] for k in ("examined", "concluded", "killed", "no_data", "balance",
                                "note")}


@handlers.register("ops.thrash")
def handle_thrash_sweep(ctx: JobContext) -> dict:
    """Break loops that repeat an identical call and result (#34).

    Hourly. `swarm.orchestrate.ThrashDetector` reads the last 72 hours of dead jobs and paid
    jobs; three identical (call, result) observations open or restate a P2 incident and
    cancel that call's queued retries, so a loop stops spending instead of being reported
    while it continues.
    """
    from ..swarm.orchestrate import thrash_sweep

    out = thrash_sweep(ctx.db)
    ctx.audit("ops.thrash", detail=out)
    return out


@handlers.register("ops.daily_ledger")
def handle_daily_ledger(ctx: JobContext) -> dict:
    """ENG-DAILY: record the per-UTC-day production ledger and diagnose every zero stage.

    Six-hourly. Counts from persisted rows only; a zero stage gets a diagnosis row, a safe
    free action (re-arm through `rearm_probe`, re-offer supply) or an engineering change
    request. It changes no gate, ceiling or owner exception."""
    from ..ops import daily_ledger

    out = daily_ledger.run(ctx)
    ctx.audit("ops.daily_ledger", detail=out)
    return out


@handlers.register("seasonal.engine")
def handle_seasonal_engine(ctx: JobContext) -> dict:
    """The 365-day seasonal engine, daily (#33, #38, #131, #267, #286, #287, #289, #290,
    #291).

    Computes the rolling 30-365 day calendar, scores every occasion whose factors are all
    observed (none today: the reading lists what is UNMEASURED and the compression seed
    stays labelled as a seed), runs breakout mode where velocities exist, persists strike
    teams with what they own, plans storefront takeovers, rolls capacity forward, assembles
    collections from the catalogue's concepts, stamps a half-life on every culture signal,
    admits or refuses near-season products to the fast lane and checks admitted releases
    against the full gate list, and stamps provenance on every trend row. The reading is
    written to `operating_readings` (kind `seasonal.daily`).

    GREEN: computes, persists plans and stamps. Publishes nothing and spends nothing.
    """
    from ..seasonal import daily

    as_of = ctx.job.inputs.get("as_of")
    from datetime import date as _date

    reading = daily.run(ctx.db, today=_date.fromisoformat(as_of) if as_of else None)
    stored = daily.record(ctx.db, reading)
    summary = {
        "period": reading["period"], "reading_id": stored["id"],
        "horizons": {h["days"]: len(h["events"])
                     for h in reading["rolling_calendar"]["horizons"]},
        "scored_events": len(reading["engine"]["scored"]),
        "unscored_events": len(reading["engine"]["unscored"]),
        "priority_basis": reading["engine"]["priority_shares"]["basis"],
        "breakouts": reading["engine"]["breakout"].get("breakouts", []),
        "teams_active": reading["teams"]["persisted"]["active"],
        "teams_disbanded": reading["teams"]["persisted"]["disbanded"],
        "takeovers_planned": len(reading["takeovers"]["planned"]),
        "collections_coherent": reading["collections"]["coherent"],
        "half_lives": len(reading["half_lives"]["classified"]),
        "fast_lane_admitted": reading["fast_lane"]["admitted"],
        "trend_rows_stamped": reading["provenance"]["stamped"],
    }
    # C-60 (#128): a breakout's decomposition becomes an adjacent-original tournament now,
    # while the window is open, rather than a line in the reading.
    queued = []
    from ..swarm.orchestrate import priority_for

    for req in reading["engine"].get("breakout_mining", {}).get("requests", []):
        job = ctx.enqueue("creative_director", "creative.tournament", req,
                          priority=priority_for("creative.tournament"),
                          idempotency_key=(f"breakout_adjacent:{req['diverged_from']}:"
                                           f"{reading['period']}"))
        if job is not None:
            queued.append(job.id)
    summary["breakout_adjacent_queued"] = queued
    summary["collections_persisted"] = reading.get("collections_persisted", {})
    ctx.audit("seasonal.engine", detail=summary)
    return summary


@handlers.register("mjs.reviews")
def handle_mjs_reviews(ctx: JobContext) -> dict:
    """Read the benchmark shop's reviews and record which complaints recur (#2, #98).

    Weekly. Reviews move slowly and this is the one observation that reaches the
    `customer_pain` domain without this company having customers.

    GREEN by the authority matrix: a sanctioned read-only call to an endpoint already in the
    allowlist. Nothing is published, nobody is contacted, and no review text, reviewer or
    quotation is stored -- what is kept is a count per theme, because a complaint theme is a
    fact about this category and a review is somebody's words.
    """
    from ..intel import learning
    from ..intel.etsy_public import NotConfigured, ReadFailed
    from ..intel.observe import scan_reviews

    try:
        themes = scan_reviews(ctx.db)
    except (NotConfigured, ReadFailed) as e:
        ctx.audit("mjs.reviews_blocked", detail={"reason": str(e)[:300]})
        return {"ran": False, "reason": str(e)[:200]}

    learned = learning.ingest_complaints(ctx.db, themes=themes)
    ctx.audit("mjs.reviews", detail={"themes": themes, "learning": learned})
    return {"ran": True, "reviews_read": themes["reviews_read"],
            "recurring": len(themes["recurring"]),
            "learning_domains": len(learned.get("recorded") or [])}


@handlers.register("ops.capability_probes")
def handle_capability_probes(ctx: JobContext) -> dict:
    """Ask each capability whether it still works, and write down the answer.

    Six-hourly. Three of the build executor's gates now read a recorded successful use
    rather than a configured variable, and this is what records one. The rendered-page
    worker, the model's eyes and the culture source each fail in ways configuration cannot
    see: a worker answered with a bot-protection challenge, a vision call that returns a
    polite apology instead of a description, a free API that rate-limited us.

    Run on a cadence rather than once because a capability proven in March is not a
    capability. The gate this pattern replaced -- an environment variable holding
    twenty-eight requirements -- needed nobody to keep checking, which was the fault.

    GREEN by the authority matrix: three reads. The vision probe spends a fraction of a cent
    and is checked against the monthly ceiling first like every other model call.
    """
    from ..culture import feeds
    from ..gateway import anthropic as gw
    from ..gateway import images
    from ..growth import owned_surface
    from ..intel import browser

    results = {
        "rendered_pages": browser.probe(ctx.db),
        # VISION-GATE-ROUTE: reuse a standing success (no re-billing every six hours)
        "image_vision": gw.vision_probe_if_due(ctx.db, job_id=ctx.job.id),
        "culture_feed": feeds.probe(ctx.db),
        # `image_generation` was missing from this list, which is why the gate could not
        # open on its own. The probe existed, the gate read it, and nothing on any cadence
        # ever called it -- so a capability that had been demonstrably working for hours was
        # recorded nowhere, and twelve requirements stayed parked on the absence of a row
        # nobody was writing. A gate that reads evidence needs something that produces it.
        "image_generation": images.probe_if_due(ctx.db, job_id=ctx.job.id),
        # W4-B2GATES: the `owned_surfaces` gate read `owned_surface.probe` rows and nothing
        # wrote one, so seven rows could never un-park however many surfaces the owner opened.
        # Reads only: the site's owner-published verification file, a Pinterest board list.
        "owned_surfaces": owned_surface.probe(ctx.db),
    }
    opened = sorted(k for k, v in results.items() if v.get("ok"))
    ctx.audit("ops.capability_probes", detail={
        "results": {k: {"ok": v.get("ok"), "reason": v.get("reason", "")[:200],
                        # review F7: a reused probe is distinguishable from a fresh one
                        **({"reused": True, "probe_at": v.get("at")} if v.get("reused")
                           else {})}
                    for k, v in results.items()},
        "working": opened})
    return {"probed": sorted(results), "working": opened,
            "note": ("a capability proven once is not a capability. Each of these writes a "
                     "row a gate reads, and a gate whose evidence has gone stale closes")}


@handlers.register("culture.sweep")
def handle_culture_sweep(ctx: JobContext) -> dict:
    """Read reference interest for the topics this catalogue is merchandised against (#133).

    Daily. The radar has refused to report trends since it was written, correctly, because a
    source-less radar reporting nothing looks exactly like a radar with a quiet week. This
    connects the first of the two series #140 needs; the second is marketplace demand and
    arrives with listings, which is stated rather than papered over.

    GREEN: a free, keyless, sanctioned read with an identifying user agent, no spend and no
    account. Courtesy limits live in the module rather than in configuration.
    """
    from ..core.resilience import PermanentError, TransientError
    from ..culture import classify, demand, feeds, radar

    # Discovery first, so the radar can find what nobody thought to ask about (#133). A
    # hand-written topic list reflects its author rather than the culture, which is the
    # opposite of early discovery -- so the day's most-read articles are the candidates and
    # the fixed list is the floor.
    discovered: list[str] = []
    discovery_error = ""
    try:
        found = feeds.discover()
        discovered = [t["article"] for t in found["topics"]]
    except (PermanentError, TransientError) as exc:
        discovery_error = str(exc)[:300]

    filed = classify.classify(discovered, db=ctx.db) if discovered else {"filed": {}}
    # Sensitive topics are dropped here rather than filed and filtered later. The most-read
    # article on a given day is frequently a death or a disaster, and a radar that carries
    # those forward as opportunities is a radar nobody should have built.
    placed = {t: d for t, d in (filed.get("placed") or {}).items()
              if not classify.sensitive(t)}

    topics = feeds.env_override() or feeds.default_articles(ctx.db)
    watched = topics + [t for t in placed if t not in topics]
    result = feeds.sweep(ctx.db, watched[:feeds.MAX_ARTICLES_PER_SWEEP])
    # #280: the colour forecast's fashion-and-home half reads colour names through the same
    # sanctioned feed. A separate sweep, so it never displaces a watched or discovered topic,
    # and its readings are not fed to the culture engine as creative candidates.
    from ..seasonal import colour as _colour

    # Skipped when the main sweep read nothing: the feed is unreachable or refusing this run,
    # and ten more courtesy-spaced calls into a refusal would only add to it.
    colour_sweep = (_colour.sweep_colour_signals(ctx.db) if result["recorded"] else
                    {"recorded": 0, "failures": [{"why": "skipped: the main culture sweep "
                                                          "recorded nothing this run"}]})
    # F-357: children's sub-category monthly series, at most monthly (one call per
    # sub-category per calendar month), skipped like the colour sweep when the feed refused.
    from ..seasonal import childrens_demand as _kids

    kids_sweep = (_kids.sweep_if_due(ctx.db) if result["recorded"] else
                  {"recorded": [], "failures": [{"why": "skipped: main sweep recorded nothing"}]})

    # The marketplace half of #140's two series. Without it `lead_lag` has one series, and
    # one series cannot lead anything.
    demand_recorded = 0
    for reading in result["readings"]:
        got = demand.record(ctx.db, reading["article"], signal_key=reading["signal_key"])
        demand_recorded += got.get("recorded", 0)

    # Delivering the findings, not just listing where they could go (#147).
    routed = radar.route_findings(ctx.db)

    # The signals just stored, run through the culture engine (#134-#138, #141, #143-#146):
    # translate, score, route through clearance, era-combine, check the exit and persist the
    # translations as creative-development candidates -- then the white-space tournament for
    # strong signals, the rapid cell for actionable dated ones, collection architecture,
    # owned-IP proposals and launch outcomes. Nothing here reaches engineering.
    from ..culture import engine as culture_engine

    developed = culture_engine.run(
        ctx.db, [r for r in result["readings"] if not classify.sensitive(r["article"])],
        placed=placed)
    ctx.audit(culture_engine.ACTION_SWEEP, detail={
        k: v for k, v in developed.items() if k != "processed"})

    ctx.audit("culture.sweep", detail={
        "routed": routed["recorded"], "routed_skipped": routed["skipped"][:5],
        "source": result["source"], "recorded": result["recorded"],
        "attempted": result["attempted"], "failures": result["failures"][:5],
        "colour_recorded": colour_sweep["recorded"],
        "colour_failures": colour_sweep["failures"][:3],
        "childrens_recorded": kids_sweep["recorded"],
        "childrens_failures": kids_sweep["failures"][:3],
        "discovered": len(discovered), "placed": len(placed),
        "sensitive_dropped": len(filed.get("sensitive") or []),
        "discovery_error": discovery_error,
        "demand_points": demand_recorded,
        "translated": developed["translated"], "candidates": developed["candidates"]})
    return {"ran": True, "recorded": result["recorded"],
            "attempted": result["attempted"],
            "failures": len(result["failures"]),
            "discovered": len(discovered), "placed": len(placed),
            "demand_points": demand_recorded, "routed": routed["recorded"],
            "channel": result["channel"], "measures": result["measures"],
            "culture": {k: v for k, v in developed.items()
                        if k not in ("processed", "tournaments", "rapid")},
            "tournaments": len(developed["tournaments"]),
            "rapid_responses": len(developed["rapid"])}


# The cadence this handler runs on, by name. The *period* is read from
# `runtime.worker.CADENCES` and the *batch* is derived from the ceiling at run time, so there
# is no images-per-run constant here any more.
#
# There was: `GALLERY_BATCH = 25`, which with a two-hourly period is three hundred images a
# day and, at the padded per-image estimate, about CA$8.70 of spend under a `market_radar`
# ceiling of CA$4.00. Two authorised numbers in two files with nothing reconciling them. The
# owner ruled on 2026-09-25 to keep the CA$4.00 and adapt the cadence, so the number is gone
# rather than corrected -- a corrected literal drifts again the next time either side moves.
GALLERY_CADENCE = "gallery_analysis"


@handlers.register("intel.gallery_analysis")
def handle_gallery_analysis(ctx: JobContext) -> dict:
    """Judge as many observed gallery images as the ceiling allows, in listing-recency order.

    Requirement 209. Recency order because that is the order commercial value arrives in.

    **The batch size is derived from the budget, not declared beside it.** It used to be
    `GALLERY_BATCH = 25` on a two-hourly cadence -- three hundred images a day, about CA$8.70
    of spend, under a `market_radar` ceiling of CA$4.00 a day that nothing on this path
    checked. Two owner-derived numbers in two files, each defensible, disagreeing by a factor
    of two. The owner ruled on 2026-09-25: keep the CA$4.00 and adapt the cadence. So the
    batch is computed every run from that ceiling and this cadence's own period, and the
    per-image estimate is the padded one the ceiling check uses rather than the measured mean,
    because a batch sized on the average overshoots on the expensive half of it.

    **A run that fits nothing is a report, not a failure.** The images stay queued and the
    next run takes them. Three separate stops are reported by name, because they mean
    different things and have different answers: the agent's daily permission (wait for
    tomorrow), this purpose's share of the month (`may_spend` -- wait, or have the share
    raised), and the authorised monthly ceiling (an owner decision with measured usage
    attached). None of them is ever answered by a cheaper model.

    Still self-limiting: once the backlog empties this judges only new and changed listings,
    so the standing cost falls to whatever the benchmark shop publishes.

    Refuses to run before a vision probe has succeeded. Writing the call is not the same as
    the call working, and an analysis run against a broken vision path would record a batch
    of refusals as though the backlog had been attempted.

    GREEN: reads observed URLs, spends inside the ceiling, stores observations and never a
    picture or a description of the depicted design.
    """
    from ..finance import spend_policy
    from ..gateway import anthropic as gw
    from ..intel import benchmarks, vision
    from .worker import cadence_seconds

    if not gw.vision_usable(ctx.db):
        ctx.audit("intel.gallery_analysis_blocked",
                  detail={"reason": "no vision probe has succeeded"})
        return {"ran": False,
                "reason": ("no vision.probe has succeeded, so nothing has proven it can "
                           "look at an image. The backlog waits rather than filling with "
                           "refusals")}

    # This purpose's share of the month, checked before the batch rather than discovered at
    # the ceiling. Unchanged: it is a stop rather than a rate, and folding it into the batch
    # arithmetic below would quietly re-decide it.
    allowance = spend_policy.may_spend(ctx.db, vision.TASK)
    if not allowance["may_spend"]:
        ctx.audit("intel.gallery_analysis_capped", detail=allowance)
        return {"ran": False, "reason": allowance["why"], "allowance": allowance,
                "constrained": ("benchmark gallery analysis stopped at its share of the "
                                "month rather than being run on a weaker model")}

    # How many images fit, from the ceiling and this cadence's own period. The per-image
    # figure is read from the same estimator the pre-call ceiling check uses, so the batch and
    # the guard cannot be sized on different arithmetic.
    fit = spend_policy.work_that_fits(
        ctx.db, agent=vision.AGENT, purpose=vision.TASK,
        period_seconds=cadence_seconds(GALLERY_CADENCE),
        unit_cost_cad=vision.per_image_estimate_cad())
    if fit["units"] < 1:
        ctx.audit("intel.gallery_analysis_capped", detail=fit)
        return {"ran": False, "reason": fit["why"], "allowance": fit,
                "binding_ceiling": fit["binding_ceiling"],
                "constrained": ("benchmark gallery analysis judged nothing this run because "
                                "the cadence is sized to fit the authorised ceiling. The "
                                "backlog is unchanged and the next run takes it")}

    # F-723: a batch above the research threshold names what it expects to learn, computed
    # from the backlog; a drained backlog buys nothing and is refused before any reservation.
    from ..finance import learning_value

    unjudged = int(vision.pending_count(ctx.db, benchmarks.MJS_KEY).get("unjudged") or 0)
    try:
        lv = learning_value.require(
            ctx.db, purpose=vision.TASK, job_id=ctx.job.id,
            amount_cad=fit["units"] * vision.per_image_estimate_cad(),
            expected=learning_value.Expected(
                question="which gallery traits separate best-sellers per pod",
                informs="creative.blind_review per-pod parity floor",
                new_observations=min(int(fit["units"]), unjudged)))
    except learning_value.LearningValueRefused as exc:
        ctx.audit("intel.gallery_analysis_capped", detail={"learning_value": str(exc)})
        return {"ran": False, "reason": str(exc), "constrained": "learning value below floor"}

    # W4-B2VISION: the pods our own catalogue is judged in are drained breadth-first, so the
    # blind review (#67/#218) reaches its per-pod floor in days rather than months.
    from ..creative import blind_review

    catalogue_pods = frozenset(blind_review.pod_for(slug, title)
                               for slug, title in blind_review.catalogue_slugs())
    result = vision.analyse(ctx.db, benchmarks.MJS_KEY, limit=fit["units"],
                            job_id=ctx.job.id, prefer_pods=catalogue_pods,
                            should_stop=ctx.should_yield)
    ctx.audit("intel.gallery_analysis", detail={
        "prefer_pods": sorted(catalogue_pods),
        "judged": result["judged"], "attempted": result["attempted"],
        "remaining": result["remaining"], "cost_cad": result["cost_cad"],
        "batch_derived_from": fit["binding_ceiling"],
        "batch_units": fit["units"], "stopped_by": result.get("stopped_by", ""),
        "failures": result["failures"][:5]})
    learning_value.realise(ctx.db, lv.get("receipt"), observations=result["judged"],
                           cost_cad=result["cost_cad"])
    if result.get("stopped_by") == "preempted":
        # F-473: what was judged is recorded; the job goes back to the queue (un-counted)
        # and resumes the backlog once the higher-band work has run.
        ctx.yield_now(f"gallery analysis yielded after {result['judged']} image(s) to "
                      f"higher-band work", key="gallery_progress",
                      state={"judged": result["judged"], "remaining": result["remaining"]})
    return {"ran": True, "judged": result["judged"], "attempted": result["attempted"],
            "remaining": result["remaining"], "cost_cad": result["cost_cad"],
            "batch_units": fit["units"], "binding_ceiling": fit["binding_ceiling"],
            "stopped_by": result.get("stopped_by", ""),
            "failures": len(result["failures"])}


@handlers.register("creative.blind_review")
def handle_blind_review(ctx: JobContext) -> dict:
    """Write the competitive blind review row `visual.parity` reads (#75, #71, #218, #315).

    Deterministic and free: it compares the listing renders on file against what the
    category-matched benchmark galleries were *observed* to be -- the recorded vision
    vocabulary and the deep audit's API facts -- and asks no model anything. One row per
    catalogue product, every run, so the reader in `runtime.pipeline._benchmark_quality`
    finds a dated verdict rather than nothing.

    A pod nobody has judged enough of, or a product with no render, is written as
    `materially_inferior: None`, which parity reads as unjudged and blocks. Today's expected
    outcome is `inferior` or UNKNOWN across the catalogue; that is the finding, not a fault.

    GREEN: reads its own asset records and already-recorded observations, writes audit rows,
    spends nothing, publishes nothing.
    """
    from ..creative import blind_review

    result = blind_review.run(ctx.db, job_id=ctx.job.id)

    # #218: a product the MJs challenge finds materially inferior goes back to creative
    # development rather than waiting at the parity gate. The ladder is walked for the
    # failed competitive dimension and the product's photography job -- the department
    # that makes its listing creative -- is re-queued with the finding; that job gates
    # itself on image generation, so a closed capability refuses there honestly rather
    # than being bypassed here. Once per product per day.
    from ..products.builder import for_slug
    from ..publish import listing_asset
    from ..visual import parity
    from ..visual.gallery import escalation_plan, gates_now

    today = date.today().isoformat()
    returned = []
    for row in result["reviews"]:
        if not row.get("returns_to_development"):
            continue
        slug = row["slug"]
        cir = for_slug(slug)
        if cir is None:
            # W4-AGENTS batch 2 (E-12): a slug with no CIR (a retired concept slug such as
            # market-basket-trio) cannot be photographed; queueing it only made a daily no-op.
            ctx.audit("creative.return_skipped", artifact=slug,
                      detail={"why": "no CIR for this slug; nothing to photograph",
                              "review_audit_id": row.get("audit_id")})
            continue
        plan = escalation_plan([parity.COMPETITIVE], deterministic_available=cir is not None,
                               gate_open=gates_now(ctx.db))
        job_type = ("assets.model_photography"
                    if cir is not None and listing_asset.needs_the_model(cir)
                    else "assets.owned_photography")
        job = ctx.enqueue("publishing", job_type,
                          {"slug": slug, "reason": "blind_review_inferior",
                           "review_audit_id": row.get("audit_id"),
                           "why": str(row.get("why") or "")[:300]},
                          idempotency_key=f"return-to-development:{slug}:{today}")
        entry = {"slug": slug, "job_type": job_type, "job_id": getattr(job, "id", None),
                 "already_queued": job is None, "ladder": [r["action"] + ":" + r["status"]
                                                           for r in plan["rungs"]]}
        ctx.audit("creative.returned_to_development", artifact=slug,
                  detail={**entry, "why": row.get("why"), "review_audit_id": row.get("audit_id")})
        returned.append(entry)

    ctx.audit("creative.blind_review_run", detail={
        "reviewed": result["reviewed"], "counts": result["counts"],
        "method_version": result["method_version"],
        "returned_to_development": [r["slug"] for r in returned]})
    return {"ran": True, **{k: result[k] for k in ("reviewed", "counts", "method_version")},
            "returned_to_development": returned}


@handlers.register("creative.grid_tournament")
def handle_grid_tournament(ctx: JobContext) -> dict:
    """See `_grid_tournament_in`. The candidates' files live in a directory scoped to this run
    (`core.workspace`; prefix counted by `ops.health.TEMP_PREFIXES`), removed when the handler
    returns or raises."""
    from ..core import workspace

    with workspace.work_dir(None, prefix="grid-tournament-") as work_dir:
        return _grid_tournament_in(ctx, work_dir)


def _grid_tournament_in(ctx: JobContext, work_dir: str) -> dict:
    """#126: the search-grid blind tournament, judged by an independent panel.

    For each pod with enough audited benchmark thumbnails and at least one render of ours,
    render the blinded grid, have three vision judges rank it (median, each in its own
    shuffled order, never told which cells are ours), and record the verdict. A pod that
    cannot be gridded is recorded as refused with its reason, not skipped silently.

    YELLOW-light spend inside the ceiling: every judge call is budget-checked and reserved
    before it is made, like gallery vision, and the run stops on the ceiling.
    """
    from ..creative import blind_review, blinded
    from ..gateway import anthropic as gw
    from ..publish import listing_asset

    from ..visual import hero_candidates

    provider = gw.provider_for("gallery_observation")
    by_pod: dict[str, list[dict]] = {}
    pod_of: dict[str, str] = {}
    offered: dict[str, dict] = {}
    unresolvable: dict[str, str] = {}
    # F-278: every verified hero candidate of each product enters the blinded grid as a file
    # a judge can be shown (a disclosed hero's `sha256:` address is not one; W4-B2VISION's
    # `blinded.resolve_image` reached the same finding). Only the hero on file counts toward
    # the pod's #126 verdict. A product with no showable candidate is recorded unresolvable
    # and never sent to a judge.
    for slug, title in blind_review.catalogue_slugs():
        pod_of[slug] = blind_review.pod_for(slug, title)
        got = hero_candidates.candidates(ctx.db, slug, work_dir=work_dir)
        offered[slug] = got
        if not got["candidates"]:
            if (got.get("refused") or {}).get("hero") != "no hero on file":
                unresolvable[slug] = str((got.get("refused") or {}).get("hero") or
                                         "no hero candidate a judge can be shown")
            continue
        for c in got["candidates"]:
            by_pod.setdefault(pod_of[slug], []).append(
                dict(c, counts_for_verdict=(c["candidate"] == "hero")))
    results = {}
    stopped = False
    for pod, ours in sorted(by_pod.items()):
        try:
            out = blinded.grid_tournament(ctx.db, ours, pod=pod, provider=provider,
                                          seed=ctx.job.id or 0, job_id=ctx.job.id)
            results[pod] = {k: out[k] for k in ("verdict", "why", "our_scores",
                                                  "benchmark_cells", "our_cells")}
            results[pod]["panel"] = out["panel"]
            results[pod]["candidate_scores"] = out.get("candidate_scores") or {}
            results[pod]["by_product"] = out.get("by_product") or {}
        except (blinded.GridRefused, blinded.GridJudgeRefused) as exc:
            results[pod] = {"verdict": "refused", "why": str(exc)[:300]}
        if (results[pod].get("panel") or {}).get("stopped_by"):
            stopped = True
            break

    # #126's engineering half: concept boards the pre-engineering gate sent here, each gridded
    # on its own beside its category's benchmark set, so the verdict the gate reads is about
    # that concept and nothing else of ours. Recorded under `concepts` by concept key.
    concepts: dict[str, dict] = {}
    for board in (ctx.job.inputs.get("concepts") or []):
        key = str(board.get("key") or "")
        if not key:
            continue
        if stopped:
            concepts[key] = {"verdict": "refused", "why": "the run stopped on the budget "
                             "ceiling before this concept was gridded"}
            continue
        ours = [{"slug": key, "image_ref": str(board.get("board_image") or "")}]
        ref, why = blinded.resolve_image(ctx.db, ours[0])
        if not ref:
            concepts[key] = {"verdict": "refused", "why": f"the concept board could not be "
                                                          f"shown to a judge: {why}"}
            continue
        ours = [{"slug": key, "image_ref": ref}]
        try:
            out = blinded.grid_tournament(ctx.db, ours, pod=str(board.get("pod") or ""),
                                          provider=provider, seed=ctx.job.id or 0,
                                          job_id=ctx.job.id)
            concepts[key] = {k: out[k] for k in ("verdict", "why", "our_scores",
                                                  "below_threshold", "unjudged",
                                                  "benchmark_cells")}
            if (out.get("panel") or {}).get("stopped_by"):
                stopped = True
        except (blinded.GridRefused, blinded.GridJudgeRefused) as exc:
            concepts[key] = {"verdict": "refused", "why": str(exc)[:300]}

    # #126's release half, per product: the verdict of the grid its pod was judged in. A
    # product whose pod was never gridded carries no verdict, which release reads as not
    # cleared -- never as cleared by default.
    products = {slug: {"pod": pod, "verdict": (results.get(pod) or {}).get("verdict"),
                       "why": (results.get(pod) or {}).get("why", "no render of ours in "
                                                                  "this pod was gridded"),
                       # W4-B2VISION: this product's own cell scores, read by #218.
                       **(((results.get(pod) or {}).get("by_product") or {}).get(slug) or {})}
                for slug, pod in pod_of.items()}
    # F-278: the product's own hero tournament, from the same blinded panel.
    for slug, pod in pod_of.items():
        scores = (results.get(pod) or {}).get("candidate_scores") or {}
        mine = {ref.split("#", 1)[1]: v for ref, v in scores.items()
                if ref.split("#", 1)[0] == slug and "#" in ref}
        for c in (offered.get(slug) or {}).get("candidates") or []:
            mine.setdefault(c["candidate"], {})
        products[slug]["hero_tournament"] = {
            **hero_candidates.winner(mine),
            "refused": (offered.get(slug) or {}).get("refused") or {}}
    for slug, why in unresolvable.items():
        products[slug].update(verdict=None, why=f"our render could not be shown to a judge: "
                                                f"{why}", unresolvable=True)
    ctx.audit("creative.grid_tournament", detail={"pods": results, "concepts": concepts,
                                                   "products": products,
                                                   "unresolvable": unresolvable})
    return {"ran": True, "pods": {k: v["verdict"] for k, v in results.items()},
            "concepts": {k: v["verdict"] for k, v in concepts.items()}}


@handlers.register("gate.lanes")
def handle_lane_routing(ctx: JobContext) -> dict:
    """#5 and #43 over the certified catalogue, plus #126's release-side grid reading.

    For every certified release: route it to the Fast or Flagship queue from its own measured
    profile (`lanes.assign`, which keeps one queue until core QA is demonstrably stable),
    check that it ran every gate it was owed (`lanes.check_release`, from the stages its
    certificate records -- absent is not passing), and read whether the blind search grid
    cleared its pod. A release that skipped or failed an owed gate has its listing withdrawn
    and the refusal audited, exactly as a refused certificate does.

    Then #43: every Class B/C product whose sample has not passed becomes testing demand,
    needed by the day its buying window opens (evergreen: now), forecast from the calendar,
    checked against recorded tester capacity by specialty, and assigned to the least-loaded
    qualified tester -- or reported unassigned, which today is the `tester_roster` gate.

    GREEN: reads certificates, listings and physical-test rows; writes audit rows and at
    most a listing withdrawal. Spends nothing, calls no model, publishes nothing.
    """
    from sqlalchemy import select

    from ..commerce import lanes
    from ..core.models import Listing
    from ..creative import preengineering
    from ..quality import testers

    raw = ctx.job.inputs.get("as_of")
    today = date.fromisoformat(raw) if raw else date.today()
    routed = lanes.route_certified(ctx.db, today=today)

    withdrawn: list[str] = []
    for card in routed["products"]:
        artifact = f"{card['slug']}@{card['version']}"
        grid = preengineering.release_grid_verdict(ctx.db, card["slug"])
        card["grid"] = {k: grid.get(k) for k in ("cleared", "verdict", "why")}
        ctx.audit("gate.lane_routed", artifact=artifact, detail={
            "lane": card.get("lane"), "routed": card.get("routed"),
            "two_queues_open": routed["two_queues_open"],
            "why": card.get("why") or card.get("note"),
            "fast_refusals": card.get("fast_refusals"),
            "flagship_refusals": card.get("flagship_refusals"),
            "paced_by": card.get("paced_by"), "profile": card.get("profile"),
            "release": card.get("release"), "search_grid": card["grid"]})
        release = card.get("release")
        if release is not None and not release.get("ok"):
            with ctx.db.session() as s:
                rows = list(s.scalars(select(Listing).where(
                    Listing.product_slug == card["slug"], Listing.state != "withdrawn")))
                for listing in rows:
                    listing.state = "withdrawn"
            ctx.audit("gate.lane_release_refused", artifact=artifact,
                      detail={"why": release.get("why"), "listings_withdrawn": len(rows)})
            if rows:
                withdrawn.append(artifact)

    lane_capacity = _lane_capacity(ctx, lanes)

    seeds = {seed.slug: seed for seed in POOL}
    demand_rows = []
    for card in routed["products"]:
        profile, seed = card.get("profile"), (seeds.get(card["slug"])
                                              or lanes._launch0_seed(card["slug"]))
        if not profile or seed is None:
            continue
        event = _event(seed.season) if seed.season else None
        if event is None:
            needed_by = today
        else:
            if event.event_date < today:
                # This year's occasion has passed; the demand is for next year's.
                import dataclasses

                event = dataclasses.replace(event, event_date=event.event_date.replace(
                    year=event.event_date.year + 1))
            needed_by = shopping_window(event)[0]
        demand_rows.append({"slug": card["slug"], "risk_class": profile["risk_class"],
                            "specialty": profile["pod"],
                            "make_hours": sum(seed.maker_hours) / 2.0,
                            "needed_by": needed_by})
    tester_plan = testers.plan(ctx.db, demand_rows, today=today)
    ctx.audit("quality.tester_plan", detail={
        "as_of": today.isoformat(),
        "demands": tester_plan["forecast"]["demands"],
        "late": [r["product_slug"] for r in tester_plan["forecast"]["late"]],
        "tester_days_required": tester_plan["forecast"]["tester_days_required"],
        "capacity": {k: tester_plan["capacity"][k] for k in (
            "reliable_testers", "unproven_testers", "by_specialty",
            "single_points_of_failure", "uncovered_specialties", "schedulable")},
        "assignments": tester_plan["assignments"], "unassigned": tester_plan["unassigned"],
        "note": tester_plan["note"]})

    return {"products": len(routed["products"]),
            "two_queues_open": routed["two_queues_open"],
            "lanes": {c["slug"]: c.get("lane") for c in routed["products"]},
            "balance": routed["balance"]["counts"],
            "release_refused": routed["release_refused"], "withdrawn": withdrawn,
            "grid_uncleared": sorted(c["slug"] for c in routed["products"]
                                     if not c["grid"]["cleared"]),
            "testing_demands": len(tester_plan["forecast"]["demands"]),
            "testing_late": len(tester_plan["forecast"]["late"]),
            "testers_assigned": len(tester_plan["assignments"]),
            "testers_unassigned": len(tester_plan["unassigned"]),
            "lane_capacity": lane_capacity}


# How far a starved production lane's queued engineering work is moved up, and the most it
# may be moved above its own band in total: enough to be claimed first within its band's
# neighbourhood, never enough to outrank a customer or a truth defect.
LANE_STARVED_BOOST = 5


def _lane_capacity(ctx: JobContext, lanes) -> dict:
    """#5's two floors on making capacity, measured and acted on (C-68).

    The split the claim enforces is `lanes.allocate` over the engineering workers the #30 mix
    gives product/QA, recorded as `lanes.capacity` for `swarm.capacity.share_decision` to
    read. The split actually run -- engineering job-seconds per lane over seven days -- is
    checked against both floors with `lanes.check_mix`; a lane below its floor has its queued
    engineering work moved up (bounded), so the next claims go to it. With nothing run yet
    the measured split is UNMEASURED and nothing is moved.
    """
    from sqlalchemy import select

    from ..core.models import Job, JobStatus
    from ..swarm import capacity as cap
    from ..swarm.orchestrate import priority_for

    budgets = cap.function_budgets(cap.latest_mix(ctx.db)["mix"], cap.worker_threads())
    plan = lanes.allocate(float(budgets.get(cap.PRODUCT_QA, 1)))
    split = cap.measured_lane_split(ctx.db)
    verdict, starved, boosted = None, [], []
    if split["shares"]:
        measured = {lane: split["shares"].get(lane, 0.0) for lane in lanes.LANES}
        verdict = lanes.check_mix(measured)
        floors = {lanes.FAST: lanes.FAST_FLOOR, lanes.FLAGSHIP: lanes.FLAGSHIP_FLOOR}
        starved = sorted(l for l in lanes.LANES if measured[l] < floors[l])
    if starved:
        with ctx.db.session() as s:
            for job in s.scalars(select(Job).where(
                    Job.status.in_((JobStatus.PENDING, JobStatus.FAILED)),
                    Job.job_type.in_(sorted(cap.ENGINEERING_JOB_TYPES)))):
                slug = cap.slug_of(job)          # cir.compile/gate.certify carry inputs.cir
                if cap.product_lane(ctx.db, slug) not in starved:
                    continue
                floor = max(0, priority_for(job.job_type) - LANE_STARVED_BOOST)
                if job.priority > floor:
                    job.priority = max(floor, job.priority - LANE_STARVED_BOOST)
                    boosted.append(job.id)
    detail = {"shares": plan["shares"], "units": plan["units"],
              "engineering_workers": budgets.get(cap.PRODUCT_QA, 1),
              "measured": split, "mix_check": verdict,
              "measured_status": "measured" if split["shares"] else "UNMEASURED",
              "starved": starved, "boosted_jobs": boosted}
    ctx.audit(cap.LANE_CAPACITY_ACTION, detail=detail)
    return detail


@handlers.register("intel.acceptance")
def handle_intel_acceptance(ctx: JobContext) -> dict:
    """Run the API+vision acceptance checklist offline against the DB (#222, #320).

    Files one mission report per step, each graded through `launch.access` under the
    evidence kind `api_gallery_traversal`, and records the run. Nothing is fetched: every
    step is proved or failed from evidence the scans and the gallery analysis already stored,
    which is the only kind of evidence an acceptance test should accept.

    GREEN: read-only against the DB apart from its own observation rows and audit row.
    """
    from ..intel import acceptance

    result = acceptance.run(ctx.db, job_id=ctx.job.id)
    ctx.audit("intel.acceptance", detail={
        "verdict": result["verdict"], "passed": result["passed"], "of": result["of"],
        "failed_steps": result["failed_steps"], "grade": result["grade"]})
    return {"ran": True, "verdict": result["verdict"], "passed": result["passed"],
            "of": result["of"], "failed_steps": result["failed_steps"]}


@handlers.register("ops.retention")
def handle_retention(ctx: JobContext) -> dict:
    """Prune what nothing reads, and never what a gate counts (2026-09-25).

    Nothing pruned anything before this. The audit log grows about 4,700 rows a day, the job
    table about 900 and the dead-letter queue 21; `JobQueue.purge_dead` existed and was called
    from nowhere in `src/`, which is a function without a policy behind it. At those rates the
    audit log passes 1.7 million rows within a year, on the Postgres instance that is the main
    cost under the CA$20/month infrastructure ceiling.

    The policy is in `ops.retention` and the reasoning with it. What matters here is what it
    will not do: it does not touch `cost_entries` or the ledger, it keeps every audit action a
    gate counts over all time, it keeps the most recent rows of every action whatever their
    age, it never removes a dead letter that is a defect, and it refuses to run at all when the
    code reads an audit action the policy has no decision about -- because that is precisely
    the state in which a retention run quietly lowers a number somebody is gating on.

    The refusal is recorded and returned rather than raised. A retention run that declines to
    run is not a failure of the queue, and dead-lettering it would turn "somebody added a
    reader" into an incident with the wrong name on it.

    GREEN: it deletes rows this policy names in this system's own operational tables. No
    publication, no spend, no customer contact.
    """
    from ..ops import retention

    try:
        result = retention.apply(ctx.db)
    except retention.RetentionRefused as exc:
        ctx.audit("ops.retention_refused",
                  detail={"why": str(exc)[:600],
                          "unknown_read_actions": retention.unknown_read_actions()})
        return {"ran": False, "reason": str(exc)[:600],
                "unknown_read_actions": retention.unknown_read_actions(),
                "what_to_do": ("add each action to `ops.retention.KNOWN_READ_ACTIONS` with "
                               "how it is read. Nothing was deleted")}

    # The policy in force is recorded with the run, not only the outcome. A deletion whose
    # horizon and protected list are not in the row beside it is a deletion a future session
    # cannot check against the policy it was made under -- and the policy is the part that will
    # have moved by then.
    ctx.audit("ops.retention", detail={
        "removed": result["removed"],
        "reservations": result["reservations"],
        "audit_kept_protected": result["audit_log"]["kept_because_protected"],
        "jobs_kept": result["jobs"]["kept"],
        "dead_letters_kept": result["dead_letters"]["kept"],
        "policy": retention.state()})
    return {"ran": True, "removed": result["removed"],
            "reservations": result["reservations"],
            "kept": {"audit_protected": result["audit_log"]["kept_because_protected"],
                     "audit_recent_per_action":
                         result["audit_log"]["kept_because_recent_for_their_action"],
                     "jobs": result["jobs"]["kept"],
                     "dead_letters": result["dead_letters"]["kept"]}}


@handlers.register("ops.offsite_archive")
@_continuity_exclusive
def handle_offsite_archive(ctx: JobContext) -> dict:
    """Write the day's archive off this hosting provider, and prove it restores.

    Requirement 51's second half. `ops.continuity` proves the export restores; this proves a
    copy of it exists somewhere that losing Railway does not take with it. They are separate
    jobs because they answer separate questions, and a single job reporting one verdict would
    let a healthy local restore stand in for an archive that was never written.

    An unconfigured destination is recorded as a failed archive, not skipped. The gate reads
    these rows: a job that returned early on a missing variable would leave the last row
    saying `ok` from whenever the credential last worked, which is the shape of defect this
    build keeps finding.

    GREEN by the authority matrix: it reads the database, writes one object to a bucket the
    owner provisioned, and reads it back. No publication, no model spend, no customer
    contact.
    """
    from ..core import offsite, workspace

    # Only the archive needs the directory -- it writes the export there and uploads it, and
    # everything below this reads the database -- so the block is exactly that call. It was
    # `tempfile.mkdtemp`, which left one directory holding a full compressed export behind
    # every day this cadence ran.
    with workspace.work_dir(ctx.job.inputs.get("work_dir"), prefix="offsite-") as work:
        record = offsite.archive(ctx.db, work_dir=work)

    pruned: dict = {"skipped": "the archive did not complete, so nothing was aged out"}
    if record.get("ok"):
        # Only after a good write. Pruning on the day the upload failed would remove the
        # oldest copy at exactly the moment the newest one does not exist.
        pruned = offsite.prune(ctx.db)

    ctx.audit("offsite.archived" if record.get("ok") else "offsite.failed",
              detail={"ok": record.get("ok"), "stage": record.get("stage"),
                      "reason": record.get("reason", "")[:300],
                      "key": record.get("key", ""),
                      "rows_restored": record.get("rows_restored"),
                      "pruned": pruned.get("deleted")})

    if not record.get("ok") and offsite.configured():
        # Configured and failing is an incident; unconfigured is a gate the owner has not
        # opened yet and is already reported as an owner action.
        # INTEG3: this was `Incident(kind=..., severity="high")` -- `kind` is not an Incident
        # column and `signature` (NOT NULL) was missing, so the one path that reports a
        # configured archive failing raised instead and dead-lettered the job. One open
        # incident per signature; a repeat failure counts against it.
        from sqlalchemy import select

        from ..core.models import Incident

        signature = "offsite_archive_failed"
        with ctx.db.session() as s:
            open_inc = s.scalars(select(Incident).where(
                Incident.signature == signature,
                Incident.resolved == False)).first()  # noqa: E712
            if open_inc is None:
                s.add(Incident(severity="P1", signature=signature,
                               summary=f"off-provider archive failed at {record.get('stage')}",
                               detail={"reason": record.get("reason", "")[:400],
                                       "stage": record.get("stage")}))
            else:
                open_inc.report_count = (open_inc.report_count or 1) + 1

    return {"ok": bool(record.get("ok")), "stage": record.get("stage"),
            "reason": record.get("reason", "")[:300], "pruned": pruned}


@handlers.register("creative.image_benchmark")
def handle_image_benchmark(ctx: JobContext) -> dict:
    """Render the same six Brambleloop trials on every credentialled candidate and score
    them blind (owner decision 2026-09-20: measure before locking a provider).

    Runs on a cadence rather than on a button because the button needs a credential nobody
    in a session holds, and because the benchmark is genuinely re-runnable: a provider's key
    arrives weeks after another's, and a candidate already measured under this exact rubric
    is reused rather than re-rendered. What that leaves is only the new work.

    It refuses to start when the month's allocation is spent rather than running on a
    cheaper judge, which is the policy stated as code: quality first, cost second, waste
    never.
    """
    import os

    from ..finance import spend_policy
    from ..gateway import image_bench

    # F-126: superseded by the owner's FLUX 3 ruling. The evidence is retained and marked;
    # nothing is re-rendered and nothing is spent on a decision already made.
    # A job input cannot lift it: re-opening the benchmark is a new owner decision and a code
    # change, not a flag a caller can set.
    if image_bench.SUPERSEDED["superseded"]:
        rec = image_bench.superseded_record(ctx.db)
        # ENG-LEARN: the provider benchmark's question ("which configuration makes frames that
        # pass?") is now answered from production itself. Every judged frame is an
        # observation, measured lessons are derived from them, and template challengers are
        # promoted only on a significant first-pass or cost gain (`learning.image_lessons`).
        # It reads this database only: nothing is rendered, judged or spent here. Until it ran,
        # this branch returned the same superseded record every hour, so the thrash breaker
        # parked it at 32x. Now its state changes exactly when new judged frames arrive, and
        # `swarm.orchestrate.UPSTREAM_INPUTS` lifts the backoff when they do.
        from ..learning import image_lessons

        loop = image_lessons.cycle(ctx.db)
        ctx.audit("learning.image_cycle", detail={
            "observed": loop["harvest"]["observed"], "lessons": loop["lessons"]["lessons"],
            "lessons_new": loop["lessons"]["new"],
            "lessons_deactivated": loop["lessons"]["deactivated"],
            "challengers": loop["challengers"]["registered"],
            "promoted": [p["arm_id"] for p in loop["evaluation"]["promoted"]],
            "demoted": [d["demoted"] for d in loop["evaluation"]["demoted"]],
            "retired": [r["arm_id"] for r in loop["evaluation"]["retired"]]})
        return {"ran": True, "superseded": True, "by": rec["by"], "why": rec["why"],
                "evidence_retained": True, "record": rec["record"],
                "image_learning": {
                    "observed": loop["harvest"]["observed"],
                    "lessons": loop["lessons"]["lessons"],
                    "new_lessons": loop["lessons"]["new"],
                    "challengers_registered": len(loop["challengers"]["registered"]),
                    "promoted": len(loop["evaluation"]["promoted"]),
                    "demoted": len(loop["evaluation"]["demoted"]),
                    "retired": len(loop["evaluation"]["retired"])},
                "work_done": (1 if rec["created"] else 0) + loop["work_done"]}

    # The approved benchmark budget as a stop, not as a number in a report. It was being
    # applied per run, so four runs each stayed inside a figure the owner approved once and
    # the cumulative total passed it while every individual run looked compliant.
    spent = image_bench.spent_to_date(ctx.db)
    if spent >= image_bench.BENCHMARK_CEILING_CAD:
        from ..core.models import OwnerAction

        with ctx.db.session() as s:
            from sqlalchemy import select

            already = s.scalar(select(OwnerAction).where(
                OwnerAction.requirement_key == "image_benchmark_budget",
                OwnerAction.done == False))  # noqa: E712
            if already is None:
                s.add(OwnerAction(
                    requirement_key="image_benchmark_budget",
                    action=("Decide whether to raise the image-provider benchmark budget "
                            "above CA$%.2f, or to stop the benchmark and choose from what "
                            "has been measured." % image_bench.BENCHMARK_CEILING_CAD),
                    reason=("The benchmark has spent CA$%.2f of an approved CA$%.2f and has "
                            "not finished. The overrun bought no measurement: it went to "
                            "defects in the benchmark itself -- an identity trial that ran "
                            "without its reference image, two providers whose reference "
                            "conditioning was wired wrong, a judge token budget too small "
                            "for the rubric, and a production ceiling variable still set to "
                            "CA$25. All are fixed; the runs that hit them are not "
                            "refundable." % (spent, image_bench.BENCHMARK_CEILING_CAD)),
                    max_cost_cad=10.0, minutes=2,
                    consequence_of_delay=("The image-provider choice stays unmade and the "
                                          "twelve requirements behind it stay parked."),
                    blocks="the canonical model pack and every listing image"))
        ctx.audit("image.benchmark_budget_reached", detail={
            "spent_to_date_cad": spent,
            "approved_cad": image_bench.BENCHMARK_CEILING_CAD})
        return {"ran": False, "reason": "the approved benchmark budget is spent",
                "spent_to_date_cad": spent,
                "approved_cad": image_bench.BENCHMARK_CEILING_CAD,
                "owner_action": "image_benchmark_budget"}

    allowance = spend_policy.may_spend(ctx.db, image_bench.JUDGE_TASK)
    if not allowance["may_spend"]:
        ctx.audit("image.benchmark_capped", detail=allowance)
        return {"ran": False, "reason": allowance["why"],
                "constrained": ("the image-provider benchmark stopped at its share of the "
                                "month rather than being judged on a weaker model")}

    # `run` owns the directory its renders land in and removes it when the judging is done --
    # the renders exist to be judged and nothing outside the run reads them. A `work_dir` from
    # the job inputs overrides that, for an operator who wants to keep the images.
    result = image_bench.run(ctx.db, env=dict(os.environ),
                             work_dir=ctx.job.inputs.get("work_dir"))
    decision = result.get("decision") or {}
    ctx.audit("image.benchmark" if result.get("ran") else "image.benchmark_blocked", detail={
        "ran": result.get("ran"),
        "reason": result.get("reason", "")[:300],
        "spent_cad": result.get("spent_cad"),
        "reused": result.get("reused"),
        "unmeasured": result.get("unmeasured"),
        "decided": decision.get("decided"),
        "locked": decision.get("locked"),
        "winner": decision.get("winner"),
        "why": str(decision.get("why") or "")[:400],
    })
    # An incomplete benchmark tries again soon; a complete one waits for the weekly cadence.
    #
    # Learned the hard way within an hour of shipping this: a deploy went out while the first
    # run was working through its second candidate, the container was replaced, and the
    # durable queue re-drove the job -- which worked only because each candidate's scores are
    # stored as it finishes. Had it not been, the weekly cadence would have left a half-
    # measured benchmark sitting for seven days with a winner it must not name.
    #
    # The re-enqueue is conditional on *progress*, not on incompleteness. A candidate that
    # holds a credential and fails every time -- which is exactly the state of the Google
    # project denied access on 2026-09-21 -- would otherwise re-queue this job for ever.
    from ..gateway import images

    # Progress means a *stored* measurement, which means a complete schedule. Computing it
    # from the run's own results instead put this job in a paid loop: a candidate that
    # scored but did not finish its schedule counted as progress, was never stored, so the
    # outstanding set never shrank and the job re-queued itself every few minutes at about
    # CA$1.85 a time. A follow-up condition that cannot become false is a spend with no
    # stopping rule.
    from ..gateway import image_bench

    measured_now = {c.key for c in image_bench.CANDIDATES
                    if c.can_hold_an_identity
                    and image_bench.stored_result(ctx.db, c) is not None}
    credentialled = set(images.available(dict(os.environ)))
    outstanding = credentialled - measured_now
    progressed = bool(measured_now - {r["model"] for r in (result.get("reused") or [])})
    if outstanding and progressed and result.get("ran"):
        ctx.enqueue("creative_director", "creative.image_benchmark",
                    {"because": sorted(outstanding)},
                    idempotency_key=f"image-benchmark-{sorted(outstanding)}")

    return {"ran": result.get("ran"), "spent_cad": result.get("spent_cad"),
            "winner": decision.get("winner"), "locked": decision.get("locked"),
            "outstanding": sorted(outstanding),
            "unmeasured": [u["model"] for u in result.get("unmeasured") or []]}


@handlers.register("creative.model_tournament")
def handle_model_tournament(ctx: JobContext) -> dict:
    """Run the canonical-model tournament and stop before choosing (#199).

    The owner's direction is the design: do not generate one woman and make her canonical
    because she happened to be first. So this generates a field, screens it, stress-tests the
    survivors across materially different scenes, and presents them. There is no branch in
    here that selects, and `visual.tournament` contains no function that could.

    Runs once: `already_run` is keyed on the brief, so a re-deploy does not re-render
    twenty-four faces, and a changed brief does.
    """
    import os

    from ..core import workspace
    from ..finance import spend_policy
    from ..visual import brief, tournament

    if brief.owner_candidate_supplied():
        # The owner saw the field, rejected all five finalists and supplied their own
        # candidate. A tournament now would render twenty more women to answer a question
        # that has been answered -- and it would do it again every time the brief changed,
        # because the brief is what this job is keyed on.
        return {"ran": False,
                "reason": ("the owner supplied a canonical-model candidate on "
                           f"{brief.CANDIDATE_GIVEN_AT} and rejected the finalists. "
                           "The pack is built by creative.model_reference_pack"),
                "rejected_finalists": brief.REJECTED_FINALISTS_NOTE}

    allowance = spend_policy.may_spend(ctx.db, "model_tournament")
    if not allowance["may_spend"]:
        ctx.audit("model.tournament_capped", detail=allowance)
        return {"ran": False, "reason": allowance["why"]}

    previous = _tournament_on_file(ctx.db)
    if previous is not None:
        return {"ran": False, "reason": "this brief's tournament has already run",
                "finalists": previous.get("clear_both_floors", []),
                "awaiting": "owner selection"}

    env = dict(os.environ)
    # The whole run is inside the block because the renders live in this directory and the
    # presentation reads them: releasing it earlier would delete the images the package is
    # built from. It was `tempfile.mkdtemp`, which is the worst of the ten sites -- a
    # tournament renders a field of candidate images and kept every one of them forever.
    with workspace.work_dir(ctx.job.inputs.get("work_dir"),
                            prefix="tournament-") as work:
        field = tournament.generate_candidates(
            ctx.db, count=ctx.job.inputs.get("count") or tournament.DEFAULT_CANDIDATES,
            env=env, work_dir=work)
        if not field.get("ran") or not field.get("candidates"):
            # A field of nothing is recorded with its reasons rather than returned quietly. The
            # first live run produced no candidates and the only trace was a job-completed
            # count; why every render or screen failed was not readable from anywhere.
            detail = {**field, "brief_fingerprint": _brief_fingerprint(), "finalists": [],
                      "clear_both_floors": [],
                      "why_empty": ("no candidate survived generation and screening. The "
                                    "per-candidate reasons are in `failures`")}
            ctx.audit(tournament.TOURNAMENT_ACTION, detail=detail)
            return {"ran": bool(field.get("ran")), "candidates": 0,
                    "failures": field.get("failures", [])[:5]}

        finalists = field["candidates"][:brief.TARGET_FINALISTS]
        results = [tournament.stress_test(ctx.db, f, env=env, work_dir=work) for f in finalists]
        package = tournament.present(ctx.db, results)
        package["field"] = {"generated": field["generated"], "excluded": field["excluded"],
                            "failures": field["failures"][:5], "provider": field["provider"]}
        package["spent_cad"] = round(
            float(field.get("spent_cad") or 0.0)
            + sum(float(r.get("spent_cad") or 0.0) for r in results), 4)
        package["brief_fingerprint"] = _brief_fingerprint()

        ctx.audit(tournament.TOURNAMENT_ACTION, detail=package)

        # The owner asked to be shown the finalists. That is a consequential decision, so it
        # goes in the one owner queue rather than into a log somebody might read.
        from sqlalchemy import select

        from ..core.models import OwnerAction

        with ctx.db.session() as s:
            open_row = s.scalar(select(OwnerAction).where(
                OwnerAction.requirement_key == "canonical_model_selection",
                OwnerAction.done == False))  # noqa: E712
            if open_row is None:
                s.add(OwnerAction(
                    requirement_key="canonical_model_selection",
                    action=("Choose the permanent Brambleloop model from the finalists at "
                            "/api/model-tournament, then confirm the selection."),
                    reason=(f"{len(results)} finalists were stress-tested across "
                            f"{len(brief.STRESS_SCENES)} controlled scenes; "
                            f"{len(package['clear_both_floors'])} cleared both hard floors "
                            f"(facial identity and whole-person morphology, independently). "
                            f"Nothing selects itself: a candidate that became canonical by "
                            f"topping a table is an identity nobody chose."),
                    max_cost_cad=0.0, minutes=10,
                    consequence_of_delay=("Every model-bearing frame stays blocked, because a "
                                          "drift check with no reference pack is unavailable "
                                          "rather than passing."),
                    blocks="all model-led listing imagery and the creative parity gate"))

        return {"ran": True, "finalists": len(results),
                "clear_both_floors": package["clear_both_floors"],
                "spent_cad": package["spent_cad"], "selected": None}


@handlers.register("visual.portrait_repair")
def handle_portrait_repair(ctx: JobContext) -> dict:
    """A bounded repair attempt on the approved canonical portrait (owner, 2026-09-23).

    A job rather than an endpoint, for the reason this codebase already learned: a GET that
    spends money spends it every time a sweep walks the routes.

    Idempotent by the portrait's content hash, so a redeploy does not re-buy an attempt
    that has already been made, and a replaced portrait is a new question asked
    automatically.

    AMBER: it renders up to `MAX_CANDIDATES` images of a person and makes vision calls,
    inside a CA$1.00 ceiling, and refuses to render at all when the judging balance would
    leave a candidate unassessable. It adopts nothing: the canonical reference is replaced
    only on the owner's visual approval of the side-by-side evidence.
    """
    import tempfile

    from ..visual import brief, photoreal, portrait_repair

    fingerprint = photoreal._portrait_fingerprint(brief.approved_portrait())
    already = _repair_on_file(ctx.db, fingerprint=fingerprint)
    if already:
        return {"ran": False, "reason": "repair_already_attempted",
                "verdict": already.get("verdict"),
                "spent_cad": already.get("spent_cad")}

    with tempfile.TemporaryDirectory(prefix="portrait-repair-") as work_dir:
        out = portrait_repair.propose(ctx.db, work_dir=work_dir)

    out["portrait_fingerprint"] = fingerprint
    ctx.audit(portrait_repair.ACTION, detail=out)
    return {"ran": out.get("ran"), "verdict": out.get("verdict"),
            "waiting_on": out.get("waiting_on"),
            "spent_cad": out.get("spent_cad"),
            "candidates": len(out.get("candidates") or []),
            "why": (out.get("why") or "")[:300]}


def _repair_on_file(db, *, fingerprint: str) -> dict | None:
    """A repair attempt already made against exactly these bytes."""
    from sqlalchemy import desc, select

    from ..core.models import AuditLog
    from ..visual import portrait_repair

    if not fingerprint:
        return None
    with db.session() as s:
        for row in s.scalars(select(AuditLog).where(AuditLog.action == portrait_repair.ACTION)
                             .order_by(desc(AuditLog.id)).limit(20)):
            detail = row.detail or {}
            # A refusal is not an attempt. If it never rendered because the balance was
            # spent, the question is still open and must be asked again when it is not.
            if detail.get("ran") and detail.get("portrait_fingerprint") == fingerprint:
                return detail
    return None


@handlers.register("visual.provider_trial")
def handle_provider_trial(ctx: JobContext) -> dict:
    """Measure whether the tiling blocker is specific to the incumbent image provider.

    A job rather than an endpoint for the reason this codebase already learned: a GET that
    spends money spends it every time a sweep walks the routes.

    Authorised by the owner on 2026-09-23 up to CA$4.00, enforced in
    `provider_trial.CEILING_CAD` rather than remembered. Idempotent by challenger and
    method version, so a redeploy does not re-buy a trial that has already run.

    AMBER: it renders images and makes vision calls, inside a ceiling checked before every
    render. It publishes nothing, switches nothing and never renders the canonical model.
    """
    import tempfile

    from ..gateway import images
    from ..visual import provider_trial

    challenger = ctx.job.inputs.get("challenger") or "nano-banana-2"
    if challenger not in images.available():
        return {"ran": False, "reason": ("this challenger has no credential in this "
                                         "environment, so nothing could be rendered with "
                                         "it"), "challenger": challenger}

    already = _trial_on_file(ctx.db, challenger=challenger)
    if already:
        return {"ran": False, "reason": "trial_already_run", "challenger": challenger,
                "verdict": already.get("verdict"), "spent_cad": already.get("spent_cad")}

    with tempfile.TemporaryDirectory(prefix="provider-trial-") as work_dir:
        out = provider_trial.run(
            ctx.db, challenger=challenger, work_dir=work_dir,
            prior_incumbent=provider_trial.incumbent_evidence(ctx.db))

    ctx.audit(provider_trial.ACTION, detail=out)
    return {"ran": True, "challenger": challenger,
            "spent_cad": out.get("spent_cad"),
            "stopped_at_ceiling": out.get("stopped_at_ceiling"),
            "recommendation": (out.get("verdict") or {}).get("recommendation"),
            "why": ((out.get("verdict") or {}).get("why") or "")[:300]}


def _trial_on_file(db, *, challenger: str) -> dict | None:
    """A completed trial for this challenger under the current render method."""
    from sqlalchemy import desc, select

    from ..core.models import AuditLog
    from ..publish import owned_photography
    from ..visual import provider_trial

    with db.session() as s:
        for row in s.scalars(select(AuditLog).where(AuditLog.action == provider_trial.ACTION)
                             .order_by(desc(AuditLog.id)).limit(20)):
            detail = row.detail or {}
            if detail.get("challenger") != challenger:
                continue
            # Was *this challenger* actually put to the question?
            #
            # The question is asked of the challenger's own attempts, and only of the ones
            # that produced an image. Three ways to get this wrong and all three were live
            # at some point in this file:
            #
            #   A funding refusal files a row with no attempts at all, and reading that as
            #   "already run" would have blocked the real trial permanently the moment the
            #   balance returned.
            #
            #   A trial where the challenger returned 402 on every attempt still contains
            #   the incumbent's renders, so counting *any* rendered attempt would credit the
            #   challenger with an experiment it never took part in.
            #
            #   And -- the one this comment used to get wrong -- counting the challenger's
            #   unrendered attempts as evidence. `nano-banana-2` answered 402 "prepayment
            #   credits are depleted" to every attempt on 2026-09-23, and that ran the
            #   challenger out of the trial for good: the row said tried, so no later deploy
            #   would ask again, and when the owner funded the account the next morning and
            #   said "re-probe the actual production credential, do not rely on the previous
            #   failed probe", the boot enqueue answered "not needed". A refusal is not a
            #   measurement. `made: False` means the provider was never asked to draw
            #   anything, so nothing was learned about it that funding could not change.
            #
            # Re-asking is close to free, which is what makes this the safe direction to be
            # wrong in: an attempt that never renders spends CA$0.00 and is judged by
            # nothing, and the incumbent arm is reused rather than re-bought. A provider
            # that keeps refusing therefore costs a job per deploy and no money, while the
            # old rule cost the entire experiment.
            theirs = [a for a in (detail.get("attempts") or [])
                      if a.get("provider") == challenger and a.get("made")]
            if not theirs:
                continue
            # A trial run under a superseded render method is evidence about that method,
            # not about this one -- the same rule the assets themselves follow. Read from
            # the challenger's own render rather than the first made attempt of any
            # provider, which could be the incumbent's.
            if theirs[0].get("method_version") != owned_photography.METHOD_VERSION:
                continue
            return detail
    return None


@handlers.register("assets.owned_photography")
def handle_owned_photography(ctx: JobContext) -> dict:
    """Render one owned product image for a certified product, and judge it.

    A job rather than an endpoint, for the reason the benchmark learned the hard way: a GET
    that spends money is a GET that spends money every time a test sweep walks the routes.
    The seasonal cycle reads what this produced; it does not produce it.

    Idempotent by product and version: an asset already made for this release is not remade,
    so the cadence costs nothing after the first run and a new release gets its own picture.
    """
    import os

    from ..cir.compiler import compile_cir
    from ..cir.twin import build_twin
    from ..core import workspace
    from ..gateway import images
    from ..products.builder import for_slug
    from ..publish import owned_photography

    if not images.usable(ctx.db):
        return {"ran": False, "reason": ("image generation has not been demonstrated in "
                                         "this environment, so there is nothing to render "
                                         "with. `ops.capability_probes` records it")}

    slug = ctx.job.inputs.get("slug") or _representative_slug(ctx.db)
    if not slug:
        return {"ran": False, "reason": "no certified product to photograph"}

    cir = for_slug(slug)
    if cir is None:
        return {"ran": False, "reason": f"no CIR for {slug!r}"}

    # C-80 defect 8 (Codex P11): a job enqueued as a #81 rung is a distinct strategy. It
    # reads the rung and the failed dimensions, has its own one-attempt budget, changes what
    # the rung says it changes (brief, composition or tool), and persists its result so the
    # next parity verdict resumes the ladder from here instead of at the first rung.
    rung = str(ctx.job.inputs.get("rung") or "")
    if not rung and str(ctx.job.inputs.get("reason") or "").startswith("parity_escalation:"):
        rung = str(ctx.job.inputs["reason"]).split(":", 1)[1]
    failed = list(ctx.job.inputs.get("failed") or [])
    if rung:
        return _owned_photography_rung(ctx, cir, slug, rung, failed)

    next_move = owned_photography.what_to_do_next(ctx.db, slug=slug, version=cir.version)
    if next_move["reason"] == "motif_rejudge_pending":
        # ENG-MOTIF: a paid render whose motif question went unasked (the unreserved vision
        # call, or a budget that was spent) is asked again about the same image. Nothing is
        # rendered; a still-refused question files nothing and waits for the next tick.
        compiled = compile_cir(cir)
        if not compiled.ok:
            return {"ran": False, "reason": f"{slug} does not compile, so there is nothing "
                                            f"true to judge the render against"}
        with workspace.work_dir(ctx.job.inputs.get("work_dir"),
                                prefix="owned-rejudge-") as work:
            again = owned_photography.rejudge_motif(
                ctx.db, next_move["asset"], cir, build_twin(cir, compiled), work_dir=work)
        if not again["filed"]:
            return {"ran": False, "reason": "motif_judgement_waiting", "slug": slug,
                    "why": again["why"], "unmeasured": again["motif"].get("unmeasured")}
        record = again["record"]
        ctx.audit(owned_photography.ACTION, detail=record)
        return {"ran": True, "slug": slug, "made": False, "rejudged": True,
                "motif": record["motif"]["verdict"], "verdict": record.get("verdict"),
                "usable_as_listing_asset": record.get("usable_as_listing_asset"),
                "spent_cad": 0.0}
    if not next_move["render"]:
        return {"ran": False, "reason": next_move["reason"], "slug": slug,
                "attempts": next_move["attempts"], "why": next_move["why"],
                "verdict": next_move.get("verdict"),
                "usable": next_move["reason"] == "usable_asset_on_file"}

    result = compile_cir(cir)
    if not result.ok:
        return {"ran": False, "reason": f"{slug} does not compile, so there is nothing true "
                                        f"to photograph"}

    # The render and its verdict both happen inside `make`, which puts the bytes it must keep
    # in the artifact store before it returns, so the directory is only needed for that call.
    # It was `tempfile.mkdtemp`, on a cadence, writing rendered photography.
    with workspace.work_dir(ctx.job.inputs.get("work_dir"),
                            prefix="owned-asset-") as work:
        record = owned_photography.make(
            ctx.db, cir, build_twin(cir, result),
            occasion=ctx.job.inputs.get("occasion", ""),
            env=dict(os.environ), work_dir=work)
    ctx.audit(owned_photography.ACTION, detail=record)
    handoff = _gallery_handoff(ctx, slug, cir.version, record)
    return {"ran": True, "slug": slug, "made": record.get("made"), "gallery_handoff": handoff,
            "verdict": record.get("verdict"), "why": record.get("why"),
            "usable_as_listing_asset": record.get("usable_as_listing_asset"),
            "spent_cad": record.get("spent_cad", 0.0)}


def _owned_photography_rung(ctx: JobContext, cir, slug: str, rung: str,
                            failed: list[str]) -> dict:
    """One #81 rung, executed as the strategy it names and recorded as attempted or not."""
    import os

    from ..cir.compiler import compile_cir
    from ..cir.twin import build_twin
    from ..core import workspace
    from ..publish import owned_photography
    from ..visual import tournament
    from ..visual.gallery import ESCALATION_RESULT_ACTION, GENERATION_RUNGS, RUNG_BRIEFS

    version = cir.version
    # Codex CB2-P11: a rung is enqueued for the release whose parity failed, named by
    # job.inputs["version"]. The catalogue may since have rebuilt the CIR under a new version;
    # rendering that one and filing it as the old release's rung result would be a result for
    # a release nobody asked about. Refused explicitly, recorded under the requested release,
    # nothing rendered or spent; the new release walks its own ladder.
    requested = str(ctx.job.inputs.get("version") or "").strip()
    stale = bool(requested) and requested != str(version)
    if stale:
        version = requested
    key = f"{slug}@{version}"

    def result(**detail):
        ctx.audit(ESCALATION_RESULT_ACTION, artifact=key,
                  detail={"rung": rung, "failed": failed, **detail})
        return {"ran": bool(detail.get("attempted")), "slug": slug, "version": version,
                "rung": rung, **detail}

    if stale:
        return result(attempted=False, reason="stale_version", current_version=cir.version,
                      why=(f"this rung was asked for {slug}@{requested}, but the CIR on file "
                           f"is {cir.version}; a render of {cir.version} is not a result for "
                           f"{requested}, so nothing was rendered"))
    if rung not in GENERATION_RUNGS:
        return result(attempted=False, reason="not_a_generation_rung",
                      why=f"{rung!r} is not a rung this job executes")
    if owned_photography.rung_attempts(ctx.db, slug=slug, version=version, rung=rung):
        return result(attempted=False, reason="rung_already_attempted",
                      why="this rung was already attempted for this release; the ladder "
                          "advances rather than repeating a strategy")
    brief = RUNG_BRIEFS[rung]
    env = dict(os.environ)
    earlier = {a.get("provider") for a in owned_photography.assets_for(
        ctx.db, slug=slug, version=version) if a.get("provider")}
    provider_key = ""
    if brief["provider"] == "alternate":
        provider_key = tournament.alternate_provider(ctx.db, env, exclude=earlier)
        if not provider_key:
            return result(attempted=False, reason="no_alternate_tool",
                          why=f"no permitted image model other than {sorted(earlier)} is "
                              f"available in this environment; the rung cannot be executed "
                              f"and is recorded so, not skipped")
    constraints = tuple(brief["constraints"])
    if rung == "regenerate_constrained":
        constraints += (f"The previous render of this product failed these checks: "
                        f"{', '.join(failed) or 'unnamed'}. Each must be visibly answered.",)
    compiled = compile_cir(cir)
    if not compiled.ok:
        return result(attempted=False, reason="does_not_compile",
                      why=f"{slug} does not compile, so there is nothing true to photograph")
    with workspace.work_dir(ctx.job.inputs.get("work_dir"), prefix="owned-rung-") as work:
        record = owned_photography.make(
            ctx.db, cir, build_twin(cir, compiled), occasion=ctx.job.inputs.get("occasion", ""),
            env=env, work_dir=work, provider_key=provider_key, rung=rung,
            constraints=constraints)
    ctx.audit(owned_photography.ACTION, detail=record)
    _gallery_handoff(ctx, slug, cir.version, record)
    return result(attempted=bool(record.get("made")), made=record.get("made"),
                  usable=bool(record.get("usable_as_listing_asset")),
                  verdict=record.get("verdict"), why=(record.get("why") or "")[:300],
                  provider=record.get("provider") or provider_key or None,
                  composition=brief["composition"], constraints=list(constraints),
                  spent_cad=record.get("spent_cad", 0.0))


def _representative_slug(db) -> str:
    """The certified product-first product that most needs an asset next.

    It used to return the first product-first slug by row id, unconditionally -- so it
    returned the same product every day for ever. One product was photographed and the
    other ten certified products never were, while the cadence reported success daily and
    nothing anywhere counted the difference. A launch that depends on listing imagery had,
    in truth, no usable assets at all.

    Now it skips the products that are finished with and returns one that still needs work,
    so the cadence walks the catalogue instead of standing still on its first row. Products
    whose attempts are exhausted are skipped too: spending on them again is the same method
    asked the same question, and leaving them selected would block every product behind
    them.

    Falls back to the old behaviour when every product is done or exhausted, because
    returning nothing would make the handler report "no certified product to photograph"
    for a catalogue that is simply finished -- a different thing, and the honest reply
    belongs to `what_to_do_next` rather than to this.
    """
    from sqlalchemy import select

    from ..core.models import Product

    with db.session() as s:
        rows = [p.slug for p in s.scalars(select(Product).order_by(Product.id))]

    from ..products.builder import for_slug
    from ..publish import owned_photography

    product_first = []
    for slug in rows:
        cir = for_slug(slug)
        if cir is not None and owned_photography.needs_no_model(cir):
            product_first.append((slug, cir))

    # Untried products first, then the ones with attempts already spent.
    #
    # Row order alone put `winter-village-graphghan` first, and a pictorial graphghan is
    # the hardest thing in this catalogue for a generator to reproduce -- so the whole
    # catalogue queued behind three attempts at its worst case while nine simpler products
    # (garlands, placemats, ornaments, a table runner) had no asset at all.
    #
    # It is also the weaker measurement. Nine products at one attempt each says far more
    # about whether the method works than one product at three, which is the sampling rule
    # `visual.reliability` is built on: a dimension asked once cannot be classified, and
    # three tries at a single hard case is one case, not three.
    # Ordered by attempts on this release, then by how often this product has failed under
    # any method, and only then by row order.
    #
    # The second key is what row id used to decide. When v5 reset every product to zero
    # attempts the first key went flat and the cadence went straight back to
    # `winter-village-graphghan` -- the hardest thing in this catalogue -- which is exactly
    # the arbitrary tie-break the ordering fix existed to remove. History survives a version
    # bump: a product that has failed five times under three methods is evidence about the
    # product, and it belongs behind the ones that have never failed at all.
    waiting = []
    for index, (slug, cir) in enumerate(product_first):
        move = owned_photography.what_to_do_next(db, slug=slug, version=cir.version)
        # ENG-MOTIF: a paid render waiting on its motif question needs work too, and it goes
        # first -- re-asking costs one vision call where every other choice costs an image.
        rejudge = move["reason"] == "motif_rejudge_pending"
        if move["render"] or rejudge:
            waiting.append((0 if rejudge else 1, move["attempts"],
                            owned_photography.historical_failures(db, slug=slug),
                            index, slug))
    if waiting:
        waiting.sort()
        return waiting[0][-1]
    # W4-AGENTS2: never fall back to a product with no CIR. Production ran this cadence ten
    # times on `market-basket-trio`, which has none, and every run was the same "no CIR"
    # no-op; with nothing product-first to photograph the honest answer is "nothing".
    return product_first[0][0] if product_first else ""


def owned_asset_coverage(db) -> dict:
    """How much of the certified catalogue actually has a usable listing asset."""
    from sqlalchemy import select

    from ..core.models import Product
    from ..products.builder import for_slug
    from ..publish import owned_photography

    with db.session() as s:
        rows = [p.slug for p in s.scalars(select(Product).order_by(Product.id))]

    slugs, versions = [], {}
    for slug in rows:
        cir = for_slug(slug)
        if cir is not None and owned_photography.needs_no_model(cir):
            slugs.append(slug)
            versions[slug] = cir.version
    return owned_photography.coverage(db, slugs=slugs, versions=versions)


# Owner-action keys this assessment does not produce and must never close.
#
# The closer above exists because the queue only ever grew, and it was right to build it.
# What it did not know is that it is not the only thing that writes to that queue: the
# reference-pack build raises `canonical_model_approval`, the tournament raises
# `canonical_model_selection`, the image benchmark raises `image_benchmark_budget`, and
# `ops/funding.py` raises the provider-balance row. To the readiness assessment every one
# of those is a key it did not generate, which is indistinguishable from a request that
# has been satisfied -- so it closed them.
#
# It closed the canonical-model approval on the run after the pack passed all nine of its
# conditions. The owner was not asked to approve the identity, the pack sat ready, and
# nothing anywhere reported a problem: one subsystem tidying away another subsystem's
# question, in the name of not asking twice.
#
# A closer may only close what it opens. This list is that rule, written down.
NOT_THE_READINESS_ASSESSMENTS_TO_CLOSE: frozenset[str] = frozenset({
    "canonical_model_approval",
    "canonical_model_selection",
    "image_benchmark_budget",
    "model_provider_balance",
})


# Prefixes of owner-queue keys other subsystems raise and close on their own evidence. Kept
# beside the key list above for the same reason: a closer may only close what it opens.
#   support.first_response:  the 24h/36h buyer first-response watch (F-043), closed when the
#                            reply is recorded as sent;
#   etsy.oauth.              the legacy orders re-authorisation key (F-541), adopted into
#                            `etsy.auth:reauthorise` by the next orders run, never swept.
NOT_THE_READINESS_PREFIXES_TO_CLOSE: tuple[str, ...] = (
    "support.first_response:",
    "etsy.oauth.",
)

#: Etsy owner-queue items (`intel.etsy_surfaces` keys) that are deferred until the step
#: before first sale (F-874): identity/tax and payment settings.
DEFERRED_UNTIL_FIRST_SALE: frozenset[str] = frozenset({
    "legal_and_tax_setup",
    "payment_settings_setup",
})


# ---- A3-03: the owner actions launch.readiness owns, and how each proves it cleared ----
#
# The closer used to close every open key it had not generated this run, minus an exemption
# list. That is default-close: any subsystem whose prefix was missing from the list -- the
# buyer correction-notice approval, a test draft stranded in the live shop, the monthly
# spend-ceiling escalation, the launch-week Search Visibility reading -- vanished from the
# owner's queue with its condition still true. The rule is now inverted: an action is closed
# here only if its key is one this assessment raises AND its condition re-check passes.

#: Requirement keys whose owner request `launch.readiness.assess` itself generates.
READINESS_REQUIREMENT_KEYS: frozenset[str] = frozenset({
    "etsy_shop", "payout", "listing_fees", "physical_calibration", "model_credits",
    "benchmark_challenge", "brand_clearance", "artifact_storage", "phase",
})


def _requirement_cleared(key: str, readiness) -> bool:
    """The requirement was assessed on this run and no longer asks the owner for anything."""
    for r in getattr(readiness, "requirements", ()):
        if r.key == key:
            return bool(r.ready) or r.owner_request is None
    return False  # not assessed this run: unknown is not cleared


def _access_cleared(key: str, readiness) -> bool:
    from ..launch import access

    try:
        return bool(access.available(key))
    except KeyError:
        return False


def _credential_cleared(key: str, readiness) -> bool:
    from ..ops import credential_register as cr

    name = key[len(cr.KEY_PREFIX):]
    for e in cr.REGISTER:
        if e.name == name:
            return e.status == cr.ROTATED
    return False  # a credential the register does not name cannot be proven rotated


def _access_keys() -> frozenset[str]:
    from ..launch import access

    return frozenset(c.key for c in access.CAPABILITIES)


def _credential_prefix() -> str:
    from ..ops import credential_register as cr

    return cr.KEY_PREFIX


#: (matcher, re-check). The matcher says the key is readiness-owned; the re-check proves the
#: condition behind it is satisfied now. Both must hold for the closer to touch the row.
READINESS_OWNED_ACTIONS: tuple[tuple[str, object, object], ...] = (
    ("launch.readiness requirements", lambda k: k in READINESS_REQUIREMENT_KEYS,
     _requirement_cleared),
    ("launch.access capability requests", lambda k: k in _access_keys(), _access_cleared),
    ("ops.credential_register rotations", lambda k: k.startswith(_credential_prefix()),
     _credential_cleared),
)


def readiness_may_close(key: str, readiness) -> bool:
    """True only for a readiness-owned key whose condition re-check proves it cleared."""
    if not key:
        return False
    for _name, owns, cleared in READINESS_OWNED_ACTIONS:
        if owns(key):
            try:
                return bool(cleared(key, readiness))
            except Exception:  # noqa: BLE001 - a re-check that fails proves nothing
                return False
    return False


def _owner_actions_held_open_by_incidents(session) -> set[str]:
    """Owner-action keys an open incident names as its remedy: their condition still holds."""
    from sqlalchemy import select

    from ..core.models import Incident

    held: set[str] = set()
    for inc in session.scalars(select(Incident).where(
            Incident.resolved == False)):  # noqa: E712
        key = (inc.detail or {}).get("owner_action")
        if isinstance(key, str) and key:
            held.add(key)
    return held


def _first_sale_step_reached(db) -> dict:
    """Whether the shop is at the step before first sale, from observed rows only (F-874).

    Reached when a listing exists on Etsy (an `etsy_listing_id` was recorded by the publish
    path) or a listing is active: the next thing that can happen is a buyer. Before that,
    asking the owner for identity verification and a tax position is asking early for a
    legal step nothing yet needs.
    """
    from sqlalchemy import func, or_, select

    from ..core.models import Listing

    with db.session() as s:
        on_etsy = int(s.scalar(select(func.count()).select_from(Listing).where(or_(
            Listing.etsy_listing_id != "", Listing.state == "active"))) or 0)
    return {"reached": on_etsy > 0, "listings_on_etsy": on_etsy,
            "deferred_until_then": sorted(DEFERRED_UNTIL_FIRST_SALE) if not on_etsy else []}


def _reconcile_canonical_model_action(db) -> None:
    """Keep the approval question open for as long as an unapproved pack is waiting."""
    from sqlalchemy import select

    from ..core.models import OwnerAction
    from ..visual import model_registry

    pack = model_registry.canonical_pack(db)
    if pack is not None:
        # Approved and frozen, so the question is answered -- and answering it has to
        # close the row, not merely stop reopening it. Returning early left the owner
        # being asked to approve an identity they had already approved, which is the
        # standing instruction this queue breaks most easily: do not ask me to repeat an
        # action already completed. A condition that stops being true has to take its
        # question with it.
        with db.session() as s:
            row = s.scalar(select(OwnerAction).where(
                OwnerAction.requirement_key == "canonical_model_approval",
                OwnerAction.done == False))  # noqa: E712
            if row is not None:
                from ..ops import owner_queue
                owner_queue.close(row, owner_queue.SATISFIED,
                                  "the canonical pack was approved and frozen")
                row.reason = (f"Approved and frozen as canonical pack version "
                              f"{pack.version} at {pack.approved_by_owner_at}. Closed "
                              f"because the decision was made, not because the question "
                              f"expired.")
        return
    package = _pack_on_file(db)
    if package and package.get("approval_conditions"):
        _refresh_canonical_model_action(db, package)


def cycle_proof_incomplete(db) -> bool:
    """Whether #300's chain still has not closed its assets link.

    Used to decide whether a deploy re-asks the question. A weekly cadence is right
    unattended and wrong right after the thing that was blocking it changes: the canonical
    identity was frozen minutes after this week's run had already happened, so the next
    scheduled answer would have been seven days stale. A deploy is what re-asks.

    Self-limiting on purpose. It reads the last recorded run and returns False once the
    assets step actually ran, so this costs one cycle per deploy only while the chain is
    still open and nothing once it closes -- rather than spending on every deploy forever
    to re-prove something already proved.
    """
    from sqlalchemy import desc, select

    from ..core.models import AuditLog

    with db.session() as s:
        row = s.scalar(select(AuditLog).where(AuditLog.action == "seasonal.cycle_proof")
                       .order_by(desc(AuditLog.id)).limit(1))
    if row is None:
        return True
    steps = (row.detail or {}).get("steps") or []
    assets = next((x for x in steps if x.get("step") == "assets"), {})
    return assets.get("state") != "ran"


def _refresh_canonical_model_action(db, package: dict) -> None:
    """Keep the owner's approval row describing the pack that exists now.

    It told the owner "face unverifiable, whole-person morphology unverifiable" for a day
    after those stopped being true, because the row was created on the first build and
    never touched again. The one sentence somebody reads to decide whether to look was
    describing a pack five versions old -- a value written once and read for a week, which
    is the same defect as a gate reading configuration: right at the moment it was written
    and nothing keeping it right.

    The two floors were also the wrong summary. `morphology_floor: unverifiable` is the
    correct and expected answer when a stress scene puts her in a winter coat, so quoting
    it made a healthy pack read as a failed one. The approval decision rests on the nine
    conditions, so those are what this says.
    """
    from sqlalchemy import select

    from ..core.models import OwnerAction

    conditions = package["approval_conditions"]
    total = len(conditions)
    met = sum(1 for c in conditions.values() if c["met"])
    unmet = [k for k, c in conditions.items() if not c["met"]]
    standing = (
        f"All {total} approval conditions are met and the pack is ready for your review."
        if package["ready_for_owner_approval"] else
        f"{met} of {total} approval conditions are met; still outstanding: "
        f"{', '.join(unmet)}. It is not ready yet -- this row is here so the work is "
        f"visible, not so you approve something that has not passed.")
    reason = (f"{standing} Built from your supplied candidate, pack "
              f"{package['pack_version']}, fingerprint "
              f"{package.get('candidate_fingerprint')}. Approval freezes the identity, "
              f"versions the reference pack and makes it the conditioning source for "
              f"every model-bearing frame; nothing is frozen until you say so.")

    with db.session() as s:
        open_row = s.scalar(select(OwnerAction).where(
            OwnerAction.requirement_key == "canonical_model_approval",
            OwnerAction.done == False))  # noqa: E712
        if open_row is not None:
            open_row.reason = reason
            return
        s.add(OwnerAction(
            requirement_key="canonical_model_approval",
            action=("Approve or reject the canonical Brambleloop model at "
                    "/api/model-pack: the neutral portrait, the torso and full-length "
                    "body references, the close-fitting validation frame, the stress set "
                    "and the measured results."),
            reason=reason,
            max_cost_cad=0.0, minutes=10,
            consequence_of_delay=("Every model-bearing frame stays blocked, because a "
                                  "drift check with no reference pack is unavailable "
                                  "rather than passing."),
            blocks="all model-led listing imagery and the creative parity gate"))


@handlers.register("creative.model_freeze")
def handle_model_freeze(ctx: JobContext) -> dict:
    """Freeze the approved reference pack, then prove the identity gate on it (#200, #201).

    A job rather than an authenticated endpoint, because the operator token is a secret
    this repository must never hold and the owner's decision is not a secret: it is
    recorded in `freeze.OWNER_APPROVAL` for the same reason `brief.py` holds the aesthetic
    direction as code. An approval living only in a chat log is one the next prompt
    paraphrases.

    Naturally idempotent. `select_canonical` refuses a second canonical outright, so a
    re-run reports the identity that exists rather than replacing her -- replacing her is
    a redesign and a separate owner decision.

    GREEN: it writes one row, runs deterministic checks, and makes two vision calls -- the
    freeze-time realism gate, which asks whether the candidate's own reference images read
    as photographs before making her the one every render is conditioned on. About one cent,
    once, at a decision that cannot be taken back. No render, nothing published. That
    sentence used to say "no model call, no spend" and stopped being true when the gate was
    added; leaving it would have been a docstring asserting a property the code no longer
    had, which is the same defect as a test asserting one.
    """
    from ..visual import freeze as freeze_mod

    record = freeze_mod.approved()
    if not record:
        return {"ran": False, "reason": ("no owner approval is recorded, and freezing an "
                                         "identity nobody chose is the one thing this "
                                         "path exists to prevent")}
    try:
        outcome = freeze_mod.freeze(ctx.db, owner_approved=True)
    except freeze_mod.FreezeRefused as exc:
        # A refusal is the correct outcome when no pack can state every dimension, and it
        # is recorded rather than raised: the job did its job by declining.
        ctx.audit("model.freeze_refused", detail={"why": str(exc)[:400]})
        return {"ran": True, "frozen": False, "refused": str(exc)[:300]}

    proof = freeze_mod.enforcement_proof(ctx.db)
    ctx.audit("model.frozen", detail={"freeze": outcome, "enforcement": proof,
                                      "approval": record})
    return {"ran": True, "frozen": outcome.get("frozen"),
            "already_canonical": outcome.get("already_canonical", False),
            "pack_version": outcome.get("pack_version"),
            "skipped_newer": [s.get("pack_version")
                              for s in outcome.get("skipped_newer", [])],
            "enforcement_proved": proof.get("proved"),
            "enforcement_failed": proof.get("failed", [])}


@handlers.register("creative.model_reference_pack")
def handle_model_reference_pack(ctx: JobContext) -> dict:
    """Build the reference pack from the owner's candidate and stop before freezing it.

    The owner rejected all five tournament finalists and supplied their own concept. What
    that changes is *which* woman; what it does not change is that she is not canonical
    until she is proven and approved. So this renders the two reference frames and the
    controlled scenes, measures face and whole-person morphology separately, and raises the
    approval as an owner action. There is no branch in here that selects.
    """
    import os

    from ..core import workspace
    from ..finance import spend_policy
    from ..visual import reference_pack

    # A rolling deploy runs two commits at once, and the queue does not care which replica
    # picks a job up. The boot enqueue stamps the version it wanted; a replica still running
    # the previous build would otherwise consume the key, compute the *old* fingerprint,
    # find the old pack, report "already built" and leave the corrected pack unrun with its
    # key spent -- which is what happened at 16:12, invisibly, because the answer it gave
    # was a true sentence about a different question.
    wanted = ctx.job.inputs.get("pack_version")
    if wanted and wanted != reference_pack.PACK_VERSION:
        asked, produces = (reference_pack.pack_number(wanted),
                           reference_pack.pack_number(reference_pack.PACK_VERSION))
        if asked and produces and asked < produces:
            # The opposite case, found in the dead-letter queue: a job stamped for a pack
            # *older* than any running build produces. No replica will ever take it, so
            # raising would fail it on every attempt for ever -- a poisoned row that reads
            # as a defect. The work it asked for is superseded; completing it as a
            # stand-aside says so once and lets the row rest.
            return {"ran": False, "superseded_by": reference_pack.PACK_VERSION,
                    "asked_for": wanted,
                    "why": (f"this job asked for pack {wanted!r}, which is older than the "
                            f"{reference_pack.PACK_VERSION!r} every running build now "
                            f"produces. Nothing will ever build the older pack again, so "
                            f"the job is completed as superseded rather than failed for "
                            f"another replica that does not exist")}
        raise RuntimeError(
            f"this job asked for pack {wanted!r} and this build produces "
            f"{reference_pack.PACK_VERSION!r}. Failing so another replica takes it, rather "
            f"than answering about a pack nobody asked for")

    allowance = spend_policy.may_spend(ctx.db, "model_reference_pack")
    if not allowance["may_spend"]:
        ctx.audit("model.reference_pack_capped", detail=allowance)
        return {"ran": False, "reason": allowance["why"]}

    previous = _pack_on_file(ctx.db)
    if previous is not None:
        return {"ran": False, "reason": "this candidate's pack has already been built",
                "ready_for_owner_approval": previous.get("ready_for_owner_approval"),
                "awaiting": "owner approval"}

    env = dict(os.environ)
    # `reference_pack.build` keeps the frames it must not lose in the artifact store before
    # it returns -- that is what the 2026-09-22 404s bought -- so the working directory is
    # only needed for the build itself. It was `tempfile.mkdtemp`, and this handler renders
    # eight images a run.
    with workspace.work_dir(ctx.job.inputs.get("work_dir"),
                            prefix="reference-pack-") as work:
        package = reference_pack.build(ctx.db, env=env, work_dir=work)
    package["candidate_fingerprint"] = _candidate_fingerprint()
    ctx.audit(reference_pack.PACK_ACTION, detail=package)

    if not package.get("built"):
        return {"ran": True, "built": False, "stage": package.get("stage"),
                "why": package.get("why")}

    _refresh_canonical_model_action(ctx.db, package)

    return {"ran": True, "built": True,
            "face_floor": package["face_floor"],
            "morphology_floor": package["morphology_floor"],
            "required_morphology_ok": package["required_morphology_ok"],
            "ready_for_owner_approval": package["ready_for_owner_approval"],
            "spent_cad": package["spent_cad"], "frozen": False}


def _candidate_fingerprint() -> str:
    """Identity of the run: the brief, the pack method, and the candidate's own bytes.

    The candidate image is part of it because a different concept is a different woman, and
    an audit row from the previous candidate is exactly the row that would read as "already
    built" for the next one.
    """
    import hashlib
    import json
    from pathlib import Path

    from ..visual import brief, reference_pack

    concept = Path(brief.candidate_reference())
    digest = (hashlib.sha256(concept.read_bytes()).hexdigest()[:16]
              if concept.is_file() else "absent")
    material = json.dumps({"brief": brief.state(), "pack": reference_pack.PACK_VERSION,
                           "candidate": digest}, sort_keys=True)
    return hashlib.sha256(material.encode()).hexdigest()[:16]


def pack_boot_key(now) -> str:
    """The idempotency key a deploy uses to enqueue the reference-pack build.

    Keyed on the candidate and the running commit rather than on the hour. The hour looked
    like the retry mechanism and is really a lockout: a job created under one commit holds
    that key for the rest of the hour, so the deploy that corrects the method finds the key
    spent by the run it was correcting -- which is exactly what happened here, twice, first
    with the tournament and then with this. A deploy is what re-asks the question, and the
    hourly cadence is what retries a failure; the key does not have to be both.
    """
    from ..core.build import identity

    return f"boot-pack-{_candidate_fingerprint()}-{identity().get('commit_short', 'dev')}"


def _pack_attempts(db, limit: int = 5) -> list[dict]:
    """The recent pack builds, successful or not.

    Reported because the endpoint that showed only successes could not tell "never ran"
    from "ran and could not finish" -- which is the same defect the tournament endpoint had
    and the same one `_pack_on_file`'s own comment warns about, one layer up.
    """
    from sqlalchemy import desc, select

    from ..core.models import AuditLog
    from ..visual import reference_pack

    out: list[dict] = []
    with db.session() as s:
        for row in s.scalars(select(AuditLog)
                             .where(AuditLog.action == reference_pack.PACK_ACTION)
                             .order_by(desc(AuditLog.id)).limit(limit)):
            detail = row.detail or {}
            out.append({"at": str(row.at), "built": detail.get("built"),
                        "stage": detail.get("stage"), "why": detail.get("why"),
                        "pack_version": detail.get("pack_version"),
                        "candidate_fingerprint": detail.get("candidate_fingerprint"),
                        "spent_cad": detail.get("spent_cad")})
    return out


def _pack_on_file(db) -> dict | None:
    """A completed pack for the candidate as it now stands, if there is one."""
    from sqlalchemy import desc, select

    from ..core.models import AuditLog
    from ..visual import reference_pack

    want = _candidate_fingerprint()
    with db.session() as s:
        for row in s.scalars(select(AuditLog)
                             .where(AuditLog.action == reference_pack.PACK_ACTION)
                             .order_by(desc(AuditLog.id)).limit(20)):
            detail = row.detail or {}
            # A build that ran and failed is a different fact from one that never ran, and
            # both are different from one that succeeded -- but only a successful build is
            # a reason not to try again.
            if detail.get("candidate_fingerprint") == want and detail.get("built"):
                return detail
    return None


def _brief_fingerprint() -> str:
    import hashlib
    import json

    from ..visual import brief, tournament

    material = json.dumps({"brief": brief.state(), "seeds": list(tournament.SEED_NOTES),
                           "presentation": tournament.PRESENTATION_VERSION},
                          sort_keys=True)
    return hashlib.sha256(material.encode()).hexdigest()[:16]


def tournament_boot_key(now) -> str:
    """The idempotency key a deploy uses to enqueue the canonical-model tournament.

    It carries the brief fingerprint because that is what the work is keyed on. A key made
    only of the hour guards the clock instead, and the difference showed up the first time a
    corrected brief was deployed twice in one hour: the second deploy found the hour's key
    already spent, enqueued nothing, and the endpoint went on reporting that the corrected
    tournament had not run.

    Keyed on the running commit rather than the hour, for the reason `pack_boot_key` gives:
    the hour is a lockout dressed as a retry. The hourly cadence is what retries a failure.
    """
    from ..core.build import identity

    return f"boot-tourney-{_brief_fingerprint()}-{identity().get('commit_short', 'dev')}"


def _tournament_on_file(db) -> dict | None:
    """A completed tournament for the brief as it now stands, if there is one."""
    from sqlalchemy import desc, select

    from ..core.models import AuditLog
    from ..visual import tournament

    want = _brief_fingerprint()
    with db.session() as s:
        for row in s.scalars(select(AuditLog)
                             .where(AuditLog.action == tournament.TOURNAMENT_ACTION)
                             .order_by(desc(AuditLog.id)).limit(20)):
            detail = row.detail or {}
            # Not `and detail.get("finalists")`. A tournament that ran and produced nothing
            # is a different fact from one that never ran, and reading an empty finalist
            # list as "not yet run" hid exactly that: the job completed, the audit row was
            # written, and the endpoint reported it had not happened -- so the reason it
            # produced nothing was unreachable from outside the database.
            if detail.get("brief_fingerprint") == want:
                return detail
    return None


@handlers.register("creative.photoreal_calibration")
def handle_photoreal_calibration(ctx: JobContext) -> dict:
    """Ask the photographic-realism judge about a photograph nobody generated.

    Two renders in a row were blocked on the same three checks and the second of them
    plainly had pores, freckles and fine lines in it. Either the renders are unphotographic
    or the judge cannot pass a photograph, and those need opposite fixes -- so this asks
    rather than assuming the flattering answer.

    GREEN: one vision call about a public benchmark image. It renders nothing, copies
    nothing, re-hosts nothing, and never describes what the photograph depicts.
    """
    from ..visual import photoreal

    control = photoreal.control_image(ctx.db)
    if not control:
        return {"ran": False, "reason": ("no observed benchmark listing carries an image "
                                         "URL, so there is no real photograph on file to "
                                         "calibrate against")}
    result = photoreal.calibrate(ctx.db, image_url=control)
    result["checks_version"] = photoreal.CHECKS_VERSION
    ctx.audit(photoreal.CALIBRATION_ACTION, detail=result)
    return {"ran": True, "verdict": result["verdict"], "reachable": result["reachable"],
            "failed": result["failed"], "what_it_means": result["what_it_means"]}


def photoreal_calibration(db) -> dict | None:
    """The most recent calibration of the current checks, if one has been made."""
    from sqlalchemy import desc, select

    from ..core.models import AuditLog
    from ..visual import photoreal

    with db.session() as s:
        for row in s.scalars(
                select(AuditLog).where(AuditLog.action == photoreal.CALIBRATION_ACTION)
                .order_by(desc(AuditLog.id)).limit(5)):
            detail = row.detail or {}
            if detail.get("checks_version") == photoreal.CHECKS_VERSION:
                return detail
    return None


@handlers.register("growth.preproduction")
def handle_preproduction(ctx: JobContext) -> dict:
    """#4: test concepts before engineering them, without ever implying they can be bought.

    `commerce.preproduction` had the refusals and no caller. This is the caller, daily: the
    held winners and the newest field's survivors get one concept post per channel, each
    passing `check_post` or refused by name; posting is refused while the `owned_surfaces`
    gate is closed and the refusal is recorded; interest is read only from a platform-written
    `preproduction.interest_observed` row and otherwise recorded UNMEASURED; and a concept
    whose interest a platform did report becomes a brief input the next tournament is
    generated under (`creative.ideation.preproduction_interest`), with its receipt.

    GREEN: reads rows, writes its own audit rows. Posts nothing, spends nothing, fetches
    nothing, and has no path that can write an engagement number.
    """
    from ..commerce import preproduction_cycle

    out = preproduction_cycle.run(ctx)
    ctx.audit(preproduction_cycle.CYCLE_ACTION, detail={
        k: out[k] for k in ("concepts", "prepared", "refused", "held_for_gate", "publish",
                            "interest", "unmeasured", "acted_on")})
    return {"ran": True, "concepts": out["concepts"], "prepared": len(out["prepared"]),
            "refused": len(out["refused"]), "held_for_gate": out["held_for_gate"],
            "publish": out["publish"], "unmeasured": out["unmeasured"],
            "acted_on": out["acted_on"], "brief": out["brief"]["reason"]}


@handlers.register("ops.provider_credentials")
def handle_provider_credentials(ctx: JobContext) -> dict:
    """W4-CREDHEALTH: are the provider keys in Railway configured, authenticated and funded.

    Daily, and on demand from the Command Center. Only free documented authenticated calls
    (BFL `GET /v1/credits`, Anthropic `POST /v1/messages/count_tokens`), so nothing is
    reserved against a budget: the recorded estimate is CA$0 with its documentation basis.
    The output carries statuses only, never a key or a fingerprint.
    """
    from ..gateway import credentials

    trigger = "on_demand" if (ctx.job.inputs or {}).get("on_demand") else "cadence"
    records = credentials.check_all(ctx.db, trigger=trigger)
    return {"checked": len(records), "ok": all(r["status"] == credentials.OK for r in records),
            "statuses": {r["provider"]: r["status"] for r in records},
            "consecutive_failures": {r["provider"]: r["consecutive_failures"]
                                     for r in records}}


# ---- P0-CHAIN-DEADENDS: each stage that can stop with no successor gets one -------------
# (OPUS2-P0, `runtime.chain_successors`). The stage bodies above are unchanged and keep their
# own `@handlers.register` decorators, so the derived job map (`build2.maturity`) still reads
# each stage's real modules. The wrappers below run them and, when the stage stops, record who
# acts next and when it is asked again; they are registered by explicit calls at the end of
# this block, which the registry applies last. A successor failure never changes the stage's
# own result.


def _successor(fn, ctx: JobContext, out: dict) -> dict:
    try:
        follow = fn()
    except Exception as exc:  # noqa: BLE001 - the stage's verdict stands either way
        follow = {"error": f"{type(exc).__name__}: {str(exc)[:200]}"}
    if follow is not None:
        out = {**out, "successor": follow}
    return out


CHILDRENS_HOLD = "childrens.decision_required"


def _childrens_hold(ctx: JobContext, exc) -> dict:
    """A1R-4: one named, owner-visible hold per product, never retried, never blocking any
    other product: an audit row (every time, with the reason) and ONE open owner decision
    per slug (requirement key childrens-decision:<slug>)."""
    from sqlalchemy import select

    from ..core.models import OwnerAction

    i = dict(ctx.job.inputs)
    slug = getattr(exc, "slug", "") or str(i.get("slug") or "")
    reason = getattr(exc, "reason", "undecided")
    ctx.audit(CHILDRENS_HOLD, artifact=f"{slug}@{i.get('version') or ''}",
              detail={"slug": slug, "reason": reason, "why": str(exc)[:600],
                      "job_type": "assets.build"})
    rk = f"childrens-decision:{slug}"
    with ctx.db.session() as s:
        if not s.scalar(select(OwnerAction.id).where(OwnerAction.requirement_key == rk,
                                                     OwnerAction.done == False)):  # noqa: E712
            s.add(OwnerAction(
                requirement_key=rk,
                action=((f"{slug}: supply a measured small-parts sample and obtain an "
                         "approved content-bound evidence authority; this hold stays in place "
                         "until that authority is implemented") if reason == "small_parts" else
                        (f"Decide whether {slug} is merchandised to a child: assign it in "
                         f"products.launch0.EXTRA_CHILDRENS_ASSIGNMENTS, or record the reasoned "
                         f"exemption in NOT_MERCHANDISED_TO_A_CHILD; an authorized decision "
                         f"bound to this exact design/version is also required, and a "
                         f"reapproval workflow is not yet implemented")),
                reason=str(exc)[:600], max_cost_cad=0.0, minutes=5,
                blocks=f"{slug} documents and listing",
                consequence_of_delay=(f"{slug} stays held; every other product continues")))
    return {"ok": False, "held": True, "gate": "childrens_decision", "slug": slug,
            "reason": reason, "why": str(exc)[:300]}


def handle_assets_build_with_successor(ctx: JobContext) -> dict:
    from ..publish.pdf import ChildrensDecisionRequired

    try:
        out = handle_assets_build(ctx)
    except ChildrensDecisionRequired as exc:
        return _childrens_hold(ctx, exc)
    if isinstance(out, dict) and out.get("ok") is False and out.get("blocking_image_problems"):
        from . import chain_successors

        out = _successor(lambda: chain_successors.images_blocked(
            ctx, dict(ctx.job.inputs), out["blocking_image_problems"]), ctx, out)
    return out


def handle_pricing_position_with_successor(ctx: JobContext) -> dict:
    out = handle_pricing_position(ctx)
    if isinstance(out, dict) and out.get("stopped"):
        from . import chain_successors

        code = out.get("code") if out.get("code") == UNKNOWN_PRODUCT else ""
        out = _successor(lambda: chain_successors.pricing_refused(
            ctx, dict(ctx.job.inputs), out, code=code), ctx, out)
    return out


def handle_launch_plan_with_successor(ctx: JobContext) -> dict:
    out = handle_launch_plan(ctx)
    if isinstance(out, dict) and out.get("held"):
        from . import chain_successors

        i = dict(ctx.job.inputs)
        today = date.fromisoformat(i["as_of"]) if i.get("as_of") else date.today()
        out = _successor(lambda: chain_successors.launch_held(
            ctx, i, out.get("window_decision") or {}, today=today), ctx, out)
    return out


@handlers.register("chain.successors")
def handle_chain_successors(ctx: JobContext) -> dict:
    """Hourly: re-drive each recorded dead end once per deployed commit; close cleared ones."""
    from . import chain_successors

    out = chain_successors.sweep(ctx.db, ctx.queue)
    images = out.get("images") or {}
    ctx.audit("chain.successors_swept", detail={k: out[k] for k in (
        "open", "redriven", "resolved", "commit")} | {"waiting": out["waiting"][:20]} | {
        # REDRIVE-FIRE: the image redrives, as counts and run keys (fixed vocabulary)
        "method_redrives": out.get("method_redrives") or {},
        "images": {k: [r.get("run_key") for r in images.get(k) or []][:20]
                   for k in ("restarted", "waiting", "refused")}})
    return out


@handlers.register("supply.admit")
def handle_supply_admit(ctx: JobContext) -> dict:
    """ENG-SUPPLY, every 15 minutes: admit the next eligible products into free capacity.

    Launch-0 releases first, then the research and creative offers waiting in the supply
    queue (products.supply). A slot freed by a finished chain, or by a product parked on a
    physical sample or an owner decision, is refilled here with no manual kick. CA$0 itself;
    every admission and refusal is recorded with its reason (`supply.admission`)."""
    from ..products import supply

    return supply.run(ctx)


# The runtime handlers for these three job types are the wrappers (the registry keeps the last
# registration). Explicit calls rather than decorators: see the block comment above.
handlers.register("assets.build")(handle_assets_build_with_successor)
handlers.register("pricing.position")(handle_pricing_position_with_successor)
handlers.register("launch.plan")(handle_launch_plan_with_successor)
