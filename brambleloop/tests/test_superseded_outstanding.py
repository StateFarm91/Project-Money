"""19I47-SUPERSEDED-OUTSTANDING: a descendant built from a release the product has moved past
is not outstanding work, so it never refuses the product's marketing rebuild.

Production 51cf669a4 (2026-11-30 09:15Z readback, `rebuild_incomplete_diagnosis`): ten
products each held 16-18 non-marketing descendants outstanding beside their stale marketing
copy, no halting row other than their own, and every marketing rebuild refused
"rebuild outstanding (#172)".
"""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))
import _tmp; _tmp.install()  # noqa: E402,E702

from brambleloop.ops import artefacts as A  # noqa: E402
from brambleloop.ops import rebuild_graph as G  # noqa: E402


class _Db:
    def scalars(self, *_a, **_k):
        return []


def _gate(verdicts, plan_keys):
    saved = (G.check, G.rebuild_set, G.load_graph, A.current_from_db)
    G.check = lambda db, current=None: verdicts
    G.rebuild_set = lambda db, changed=None, **k: {"rebuild": [{"key": k_} for k_ in plan_keys]}
    G.load_graph = lambda db: {"nodes": {k_: SimpleNamespace(product_slug="p")
                                         for k_ in plan_keys}}
    try:
        return G.publication_gate(_Db(), slug="p", current={"ref:x": "new"})
    finally:
        G.check, G.rebuild_set, G.load_graph, A.current_from_db = saved


def _v(cls, key, state):
    return A.Verdict(cls, key, "p", state, moved=("ref:x",) if state == A.STALE else ())


MK = "marketing_asset:p:email:" + "a" * 16
OLD_PDF = "pdf:p@1.3.0#pdf-us"
NEW_PDF = "pdf:p@1.4.0#pdf-us"


def test_an_old_releases_descendant_is_not_outstanding():
    got = _gate([_v("marketing_asset", MK.split(":", 1)[1], A.STALE),
                 _v("pdf", OLD_PDF.split(":", 1)[1], A.SUPERSEDED),
                 _v("pdf", NEW_PDF.split(":", 1)[1], A.FRESH)],
                [MK, OLD_PDF, NEW_PDF])
    assert got["outstanding"] == [MK], got
    assert got["superseded"] == [OLD_PDF], got


def test_a_stale_current_release_descendant_is_still_outstanding():
    got = _gate([_v("marketing_asset", MK.split(":", 1)[1], A.STALE),
                 _v("pdf", NEW_PDF.split(":", 1)[1], A.STALE)], [MK, NEW_PDF])
    assert sorted(got["outstanding"]) == sorted([MK, NEW_PDF]) and not got["may_publish"], got


def test_mutation_counting_superseded_keeps_it_outstanding():
    saved = A.SUPERSEDED
    A.SUPERSEDED = "not-a-state"
    try:
        got = _gate([_v("marketing_asset", MK.split(":", 1)[1], A.STALE),
                     _v("pdf", OLD_PDF.split(":", 1)[1], saved)], [MK, OLD_PDF])
        assert OLD_PDF in got["outstanding"], got
    finally:
        A.SUPERSEDED = saved


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    assert tests, "no tests collected"
    failed = 0
    for t in tests:
        try:
            t()
            print(f"OK   {t.__name__}")
        except Exception as exc:  # noqa: BLE001
            failed += 1
            print(f"FAIL {t.__name__} {exc!r}")
    print(f"{len(tests) - failed}/{len(tests)} passing")
    sys.exit(1 if failed else 0)
