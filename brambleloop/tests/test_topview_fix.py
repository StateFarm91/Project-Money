"""TOPVIEW-FIX: the vessel top view is judged for its camera first, and a slightly tilted rim
is not read as corners.

Production 2026-11-28 18:14Z, housewarming-key-basket@0.1.0~gallery (a ROUND vessel):
- candidate 70 (product_anchor, the "top" view) came back as a steep three-quarter view. The
  floor, the inside wall and the outside wall all show. `basket:sides` FAILed with "2 corners
  counted from above": the two radius maxima at the ends of the rim's ellipse. The frame is
  wrong, but for the camera, and the repair could not target that.
- it was made by the earlier diagram-led route: the release has no certified PDF pages, so
  manual_method/1 fell back to the old prompt. The manual method now keeps its prose spec and
  camera with the release's own renders.
- `basket:wall_bands` is read from the SIDE view (candidate 69), never from the top view
  (`vessel.verify`: top -> sides, side -> palette/wall_bands/rim).

Fixtures: candidate 70 itself (downscaled to 768 px, tests/fixtures/topview), and synthetic
straight-down and tilted outlines of squares, hexagons, octagons and circles. Nothing is
loosened: a wrong outline still FAILs WRONG_REPEAT_COUNT; an oblique view FAILs
WRONG_CAMERA_VIEW. Offline, no model call.

Run: cd brambleloop && PYTHONPATH=src:tests $PY tests/test_topview_fix.py
"""
from __future__ import annotations

import _tmp; _tmp.install()  # noqa: E702
import dataclasses
import io
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))

from PIL import Image  # noqa: E402

import test_v2_vessel_fidelity as T  # noqa: E402

from brambleloop.creative import failure_codes as FC  # noqa: E402
from brambleloop.creative import manual_method as MM  # noqa: E402
from brambleloop.products import launch0  # noqa: E402
from brambleloop.visual import fidelity as F  # noqa: E402
from brambleloop.visual import repair_routes as RR  # noqa: E402
from brambleloop.visual import vessel as V  # noqa: E402

FIX = ROOT / "tests/fixtures/topview/candidate70_top_768.jpg"
KEY = launch0.cir_for("key_basket", "0.1.0")
KEY_MODEL = V.vessel_models(KEY)[0]


def _model(sides):
    return dataclasses.replace(T.MODEL, sides=sides)


def _tilted(sides, squash):
    """A straight-down view squashed vertically by `squash` (cos of the camera's tilt)."""
    im = Image.open(io.BytesIO(T.top_view(sides, model=_model(sides)))).convert("RGB")
    w, h = im.size
    small = im.resize((w, max(1, int(h * squash))), Image.LANCZOS)
    canvas = Image.new("RGB", (w, h), T.SURFACE)
    canvas.paste(small, (0, (h - small.size[1]) // 2))
    buf = io.BytesIO()
    canvas.save(buf, "PNG")
    return buf.getvalue()


def test_candidate_70_fails_on_its_camera_not_on_corners():
    assert KEY_MODEL.sides == 0                  # the CIR makes a round vessel
    got = V.verify_top(FIX.read_bytes(), KEY_MODEL)
    assert got["status"] == F.FAIL and got["code"] == FC.WRONG_CAMERA_VIEW, got
    assert "directly overhead" in got["why"] and "counted" not in got.get("why", "")[:20]
    assert got["axis_ratio"] < V.TOP_VIEW_MIN_AXIS
    # the repair can target it: a routed directive, and the correction names the camera
    assert RR.route([FC.WRONG_CAMERA_VIEW])["repairable"]
    from brambleloop.creative import image_stages as S
    from brambleloop.creative import pattern_refs as P

    rules = S.release_from_cir(KEY, release_hash=P.release_hash_of(KEY),
                               out_dir=Path(__import__("tempfile").mkdtemp())).rules
    d = MM.defects_for(rules, [FC.WRONG_CAMERA_VIEW])
    assert d and d[0].startswith("the camera: it must be directly overhead"), d


def test_straight_down_polygons_and_circles_read_their_true_count():
    for sides in (4, 6, 8, 0):
        got = V.verify_top(T.top_view(sides, model=_model(sides)), _model(sides))
        assert got["status"] == F.PASS, (sides, got)


def test_a_slightly_tilted_rim_is_rectified_not_read_as_corners():
    for sides in (0, 4, 6, 8):
        got = V.verify_top(_tilted(sides, 0.94), _model(sides))
        assert got["status"] == F.PASS, (sides, got)
        assert got["counted"] == sides, (sides, got)


def test_an_oblique_view_is_a_camera_fail_for_every_shape():
    for sides in (0, 4, 6, 8):
        got = V.verify_top(_tilted(sides, 0.80), _model(sides))
        assert got["status"] == F.FAIL and got["code"] == FC.WRONG_CAMERA_VIEW, (sides, got)


def test_a_wrong_outline_still_fails_its_count():
    six = _model(6)
    for wrong in (5, 8, 0):
        got = V.verify_top(T.top_view(wrong, model=_model(wrong)), six)
        assert got["status"] == F.FAIL and got["code"] == "WRONG_REPEAT_COUNT", (wrong, got)
    # and slightly tilted, a hexagon is still not a round vessel
    got = V.verify_top(_tilted(6, 0.94), _model(0))
    assert got["status"] == F.FAIL and got["code"] == "WRONG_REPEAT_COUNT", got


def test_wall_bands_are_read_from_the_side_view_only():
    import inspect

    src = inspect.getsource(V.verify)
    assert "verify_top(top, m)" in src and "verify_side(side, m)" in src
    assert "wall_bands" not in inspect.getsource(V.verify_top)


def test_the_top_view_prompt_states_the_camera_in_the_owners_words():
    cam = MM.CAMERA["top"]
    assert "directly overhead" in cam and "perpendicular to the opening" in cam
    assert "Not a three-quarter" in cam and "no perspective distortion" in cam
    assert MM.MANUAL_METHOD == "manual_method/2"
    from brambleloop.visual import image_production as IP

    assert IP.MANUAL_METHOD_VERSION == MM.MANUAL_METHOD
    assert IP.generation_method()["version"].endswith("|manual_method/2")
    # "/6" at integration (vision-unknowns took "/5"); later bumps may only move it further
    assert int(F.FIDELITY_CHECK_VERSION.rsplit("/", 1)[1]) >= 6, F.FIDELITY_CHECK_VERSION


def test_a_release_without_pdf_pages_keeps_the_manual_method():
    import hashlib
    import tempfile

    from brambleloop.creative import flux3_generator as FG
    from brambleloop.creative import image_stages as S
    from brambleloop.creative import pattern_refs as P

    rel = P.release_hash_of(KEY)
    stub = S.StubRenderer()
    g = FG.Flux3Generator(None, renderer=stub, cir_loader=lambda s, v: KEY,
                          anchor_lookup=lambda *a, **k: None,
                          pdf_loader=lambda s, v, r: None, work_root=tempfile.mkdtemp())
    refs = [{"kind": r["kind"], "sha256": hashlib.sha256(r["data"]).hexdigest(),
             "label": r.get("label", ""), "data": r["data"]}
            for r in g.prepare_references(slug=KEY.slug, version=KEY.version, release=rel)]
    out = g.generate(stage="product_generation", role=FG.ANCHOR_ROLE, brief="",
                     references=refs, outfit=None, attempt=1)
    ev = out["identity_evidence"]
    assert ev["method"] == MM.MANUAL_METHOD and ev["view"] == "top", ev
    assert ev["pdf_pages_available"] is False
    assert [r["role"] for r in ev["references"]] == ["cir_texture", "cir_layout"]
    text = stub.calls[-1]["prompt"]
    assert "The written specification below is the authority" in text
    assert "perpendicular to the opening" in text
    assert "image.flux3.manual.product_from_renders@1" in ev["prompt_ref"]
    # and a camera correction edits the failed frame, naming the camera
    failed = {"kind": "prior_candidate", "label": FG.CORRECTION_LABEL,
              "sha256": hashlib.sha256(out["data"]).hexdigest(), "data": out["data"]}
    g.generate(stage="product_generation", role=FG.ANCHOR_ROLE, brief="",
               references=refs + [failed], outfit=None, attempt=2,
               repair={"codes": [FC.WRONG_CAMERA_VIEW], "directives": []})
    assert stub.calls[-1]["prompt"].startswith("Edit image 1 only, to fix: the camera")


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
