"""SIDEVIEW-BANDS: production candidate 69 (housewarming-key-basket@0.1.0, product_anchor_side,
2026-11-28 18:14Z) read basket:wall_bands as ['cream', 'pine', ..., 'cream'] (11 bands).

The fixture is that frame, downscaled from 2048 to 1024 px (the verifier reads at 1024; the
reading is identical). Production bytes sha256 db66ff871765e574a6dceb4af76e6cb7de020c1131c64d37e36c444cec8e98a8.

The CIR: base rounds 1-12 cream (a both-loops disc, so its outer rounds turn up and show under
the wall), wall rounds 13-24 = pine x2, then cream/pine single rounds, then pine x3 with a
slip-stitch rim: ['pine', 'cream', 'pine', 'cream', 'pine', 'cream', 'pine', 'cream', 'pine'].

Causes, reproduced:
1. The bottom of the silhouette read cream 9 px, pine 5 px (contact shadow under the basket),
   then cream 50 px: the base's outer edge, which the CIR places below the wall (base colour
   cream, first wall band pine). It was read as the first wall band.
2. The near-wall cut ended inside the top cream band, so the top read cream: the cut was
   measured from a bottom that still held the base edge. With the base edge set aside, the
   top band is pine; the inside seen through the opening right above the cut is pine too, so
   the top band's height cannot be measured there (its presence and colour are). The other
   bands' shares are compared with each other, at the unchanged tolerance.

Run: cd brambleloop && PYTHONPATH=src:tests python3 tests/test_sideview_bands.py
"""
from __future__ import annotations

import _tmp; _tmp.install()  # noqa: E702 - per-process temp sandbox, removed at exit
import io
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

from brambleloop.products import launch0  # noqa: E402
from brambleloop.visual import fidelity as F  # noqa: E402
from brambleloop.visual import vessel as V  # noqa: E402

FIXTURE = ROOT / "tests" / "fixtures" / "production_frames" / \
    "c69_housewarming_key_basket_side.png"
EXPECTED = ["pine", "cream", "pine", "cream", "pine", "cream", "pine", "cream", "pine"]


def _model():
    cir = launch0.cir_for("key_basket")
    assert (cir.slug, cir.version) == ("housewarming-key-basket", "0.1.0")
    m = V.vessel_models(cir)[0]
    assert m.wall_bands == EXPECTED and m.base_rows == 12 and m.wall_total_rows == 12, m
    assert m.base_colour == "cream" and m.sides == 0, m
    return m


def _by(checks):
    return {c["check"]: c for c in checks}


def _png(a) -> bytes:
    b = io.BytesIO()
    Image.fromarray(np.clip(a, 0, 255).astype("uint8")).save(b, "PNG")
    return b.getvalue()


def test_1_before_the_fix_the_bottom_was_the_base_edge_and_shadow():
    m = _model()
    data = FIXTURE.read_bytes()
    mask, _lab, _why = V._product_mask(data)
    lab, _ = V.illumination_corrected(F._load(data), mask, m.palette)
    runs = V._bands(mask, lab, m.palette, m.wall_total_rows)[0]
    # the full silhouette's bottom, before anything is set aside
    assert [c for c, _n in runs[:4]] == ["cream", "pine", "cream", "pine"], runs[:5]
    row_px = V.near_wall(mask)["side_px"] / m.wall_total_rows
    assert runs[0][1] < V.SLIVER_ROWS * row_px and runs[1][1] < V.SLIVER_ROWS * row_px
    assert runs[2][1] <= V.BASE_EDGE_MAX_ROWS * row_px      # the base edge: about one round
    print("OK 1 reproduced: shadow slivers and the cream base edge under the pine wall")


def test_2_the_wall_reads_the_cirs_bands_and_passes():
    c = _by(V.verify_side(FIXTURE.read_bytes(), _model()))
    wb = c["basket:wall_bands"]
    assert wb["status"] == "PASS" and wb["bands"] == EXPECTED, wb
    assert wb["top_band_measured"] is False
    pal = c["basket:palette"]
    assert pal["status"] == "PASS", pal
    edge = pal["view"]["base_edge"]
    assert edge["px"] > 0 and "base edge (cream)" in edge["why"], edge
    assert c["basket:rim"]["status"] == "PASS", c["basket:rim"]
    print("OK 2 candidate 69: 9 CIR bands, PASS; base edge set aside by the CIR's base colour")


def _variants() -> dict[str, bytes]:
    im = np.asarray(Image.open(FIXTURE).convert("RGB")).astype(float)
    lum = im.mean(axis=2)
    pine = (im[..., 1] > im[..., 0] + 8) & (lum < 140)
    cream = (lum > 150) & (im[..., 0] > 150) & (np.abs(im[..., 0] - im[..., 2]) < 45)
    yy = np.arange(im.shape[0])[:, None] * np.ones((1, im.shape[1]))
    xx = yy.T
    inside = (xx > 170) & (xx < 860)
    pl, cl = lum[pine].mean(), lum[cream].mean()
    p_rgb, c_rgb = np.array([36, 74, 58.]), np.array([238, 232, 218.])

    def to(a, col, sel, ref):
        out = a.copy()
        out[sel] = col * (lum[sel] / ref)[:, None]
        return out

    wall = (yy >= 300) & (yy < 800) & inside
    return {"extra stripe": _png(to(im, c_rgb, pine & (yy >= 735) & (yy < 770) & inside, pl)),
            "missing stripe": _png(to(im, p_rgb, cream & (yy >= 540) & (yy < 610) & inside,
                                      cl)),
            "wrong order": _png(to(to(im, c_rgb, pine & wall, pl), p_rgb, cream & wall, cl)),
            "wrong colour": _png(to(im, np.array([150, 60, 40.]), pine & wall, pl))}


def test_3_wrong_walls_still_fail():
    m = _model()
    variants = _variants()
    assert len(variants) == 4, sorted(variants)
    for name, data in variants.items():
        wb = _by(V.verify_side(data, m))["basket:wall_bands"]
        assert wb["status"] == "FAIL", (name, wb)
    print("OK 3 extra stripe, missing stripe, wrong order, wrong colour: FAIL")


def test_4_no_base_edge_is_set_aside_when_the_cir_cannot_tell_it_apart():
    """The base edge is set aside only when the CIR's base colour differs from the first wall
    band; a CIR whose base is the first band's colour (the storage basket) keeps it."""
    from brambleloop.products.vessels import build_basket

    m = V.vessel_models(build_basket("medium", version="1.2.0"))[0]
    assert m.base_colour == m.wall_bands[0] == "cream"
    mask, _lab, _why = V._product_mask(FIXTURE.read_bytes())
    edge = V._base_edge_px(mask, F._load(FIXTURE.read_bytes()), V.near_wall(mask), m)
    assert edge["px"] == 0 and "cannot be told" in edge["why"], edge
    # and a model whose base colour is unknown sets nothing aside
    import dataclasses

    k = dataclasses.replace(_model(), base_colour="")
    assert V._base_edge_px(mask, F._load(FIXTURE.read_bytes()), V.near_wall(mask),
                           k)["px"] == 0
    print("OK 4 the base edge comes from the CIR, never a guess")


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    tests.sort(key=lambda f: int(f.__name__.split("_")[1]))
    for t in tests:
        t()
    print(f"ALL {len(tests)} OK")
