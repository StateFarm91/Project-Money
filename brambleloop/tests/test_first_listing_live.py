"""ENG-FIRST-LISTING-2: the live first-listing blockers production 19i35 (91a14f6cc) showed.

* Sale admission (readback 17:58Z: reserved_cad 56.0, budget_ceiling 9, image_sale_admission
  10). A release admitted by the sale pipeline holds a CA$6 reservation; when its FLUX run is
  then parked, unspent, by the for-sale admission (a non-image listing gate not PASS) the
  reservation stayed held for a run that cannot spend, and admissible releases waited at
  `budget_ceiling` against the CA$100 month ceiling. Now the hourly sweep gives such a
  reservation back and the release waits at AWAITING_PRE_IMAGE
  (`pre_image:listing_package`); admission reserves again only once the package admits it.
  A run that has spent anything keeps its reservation. No cap changes.
* The global halting family read "[owner-only: see /cc/]": the boot guard's incident
  signature `release.unproven_build` is its own family, and the unauthenticated scrub redacts
  every open incident's signature. Reported now by its fixed public code.

Run: cd brambleloop && PYTHONPATH=src:tests $PY tests/test_first_listing_live.py
"""
from __future__ import annotations

import _tmp; _tmp.install()  # noqa: E702
import json
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
_TMP = tempfile.mkdtemp(prefix="fl_live_")
os.environ["BRAMBLELOOP_ARTIFACT_DIR"] = os.path.join(_TMP, "artifacts")

from sqlalchemy import select  # noqa: E402

from brambleloop.core.db import Database  # noqa: E402
from brambleloop.core.models import Incident  # noqa: E402
from brambleloop.publish import sale_pipeline as SPL  # noqa: E402
from brambleloop.visual import image_production as IP  # noqa: E402

CAP = SPL._per_listing_cap()


def _db():
    db = Database(f"sqlite:///{tempfile.mkdtemp(dir=_TMP)}/t.sqlite")
    db.create_all()
    SPL.ensure_tables(db)
    return db


def _run(db, slug, *, state, reservation="none", reserved=0.0, core=False, ev=1.0):
    key = SPL.run_key(slug, "1.0.0", "r" * 64)
    with db.session() as s:
        s.add(SPL.SalePipelineRun(run_key=key, slug=slug, version="1.0.0", release="r" * 64,
                                  state=state, stage="gallery", reservation=reservation,
                                  reserved_cad=reserved, core=core, ev_score=ev,
                                  evidence={SPL.HIGH_WATER: state}))
    return key


class _Images:
    """test_double for the image runs and the for-sale admission (no other state needed)."""

    def __init__(self):
        self.runs: dict[str, dict] = {}
        self.admitted: set[str] = set()

    def install(self):
        real = (IP.get_run, IP.sale_admission)

        def get_run(_db, key):
            for slug, run in self.runs.items():
                if f"imgprod:{slug}@" in key:
                    return dict(run)
            return None

        def sale_admission(_db, slug, version, release):
            return ({"admitted": True, "why": "every non-image listing gate is PASS"}
                    if slug in self.admitted else
                    {"admitted": False, "why": "1 non-image listing gate(s) not PASS: "
                                               "stale-artefact rebuild pending"})
        IP.get_run, IP.sale_admission = get_run, sale_admission
        return lambda: setattr(IP, "get_run", real[0]) or setattr(IP, "sale_admission",
                                                                   real[1])


def _reserved(db):
    with db.session() as s:
        return round(SPL._held_reservations(s), 2)


def test_idle_reservations_return_and_the_waiting_release_is_admitted():
    db = _db()
    imgs = _Images()
    restore = imgs.install()
    try:
        parked = [f"parked-{n}" for n in range(16)]
        for slug in parked:
            _run(db, slug, state=SPL.GALLERY, reservation="held", reserved=CAP)
            imgs.runs[slug] = {"state": IP.SALE_WAITING, "spent_cad": 0.0,
                               "generation_calls": 0}
        # One admitted release whose images have spent: it keeps its reservation.
        _run(db, "spending", state=SPL.GALLERY, reservation="held", reserved=CAP)
        imgs.runs["spending"] = {"state": IP.SALE_WAITING, "spent_cad": 1.41,
                                 "generation_calls": 10}
        # Uncontended (nobody waits on the budget): nothing is given back.
        assert SPL.sweep(db, follow=lambda i, k: k)["reservations_returned"] == []
        assert _reserved(db) == 17 * CAP
        waiting = _run(db, "waiting", state=SPL.AWAITING_ADMISSION)
        got = SPL.try_admit(db, waiting)
        assert got["admitted"] is False and got["blocker"] == "budget_ceiling", got
        SPL._update(db, waiting, blocker=got["blocker"], detail=got["why"])

        followed = []
        out = SPL.sweep(db, follow=lambda inputs, key: followed.append(key) or key)
        assert len(out["reservations_returned"]) == 16, out
        assert _reserved(db) == CAP          # only the release that spent still holds one
        assert len(parked) == 16
        for slug in parked:
            r = SPL.get(db, slug, "1.0.0", "r" * 64)
            assert r["state"] == SPL.AWAITING_PRE_IMAGE and r["reservation"] == "released", r
            assert r["blocker"] == SPL.SALE_ADMISSION_WAIT and "stale-artefact" in \
                r["blocker_detail"], r
        assert SPL.get(db, "spending", "1.0.0", "r" * 64)["reservation"] == "held"
        board = SPL.board(db)
        assert board["reserved_cad"] == CAP, board
        assert board["awaiting_pre_image_by_reason"] == {SPL.SALE_ADMISSION_WAIT: 16}, board

        got = SPL.try_admit(db, waiting)
        assert got["admitted"] is True, got
        # A second sweep returns nothing more.
        assert SPL.sweep(db, follow=lambda i, k: k)["reservations_returned"] == []
    finally:
        restore()


def test_a_parked_release_reserves_again_only_once_the_package_admits_it():
    db = _db()
    imgs = _Images()
    restore = imgs.install()
    real_ready, real_ev = SPL.pre_image_readiness, SPL.expected_value
    SPL.pre_image_readiness = lambda *a, **k: {"eligible": True, "gates": {}, "blocker": "",
                                               "why": ""}
    SPL.expected_value = lambda *a, **k: 1.0
    try:
        key = _run(db, "parked", state=SPL.AWAITING_PRE_IMAGE, reservation="released")
        w = _run(db, "other", state=SPL.AWAITING_ADMISSION)   # the budget is contended
        SPL._update(db, w, blocker="budget_ceiling", detail="contended")
        imgs.runs["parked"] = {"state": IP.SALE_WAITING, "spent_cad": 0.0,
                               "generation_calls": 0}
        started = []
        start = (lambda slug, v, rel: started.append(slug) or {"started": "sale_readmission"})
        out = SPL.run_stage(db, {"slug": "parked", "version": "1.0.0", "release": "r" * 64,
                                 "stage": "admission"}, follow=lambda i, k: k,
                            start_images=start)
        run = SPL.get(db, "parked", "1.0.0", "r" * 64)
        assert out["state"] == SPL.AWAITING_PRE_IMAGE and run["reservation"] == "released", out
        assert run["blocker"] == SPL.SALE_ADMISSION_WAIT and started == [], run
        imgs.admitted.add("parked")          # the package now admits it
        out = SPL.run_stage(db, {"slug": "parked", "version": "1.0.0", "release": "r" * 64,
                                 "stage": "admission"}, follow=lambda i, k: k,
                            start_images=start)
        run = SPL.get(db, "parked", "1.0.0", "r" * 64)
        assert out["state"] == SPL.GALLERY and run["reservation"] == "held", (out, run)
        assert started == ["parked"], started
        assert key == run["run_key"]
    finally:
        SPL.pre_image_readiness, SPL.expected_value = real_ready, real_ev
        restore()


def test_unreadable_image_state_never_frees_a_reservation():
    db = _db()
    real = IP.get_run

    def boom(*_a, **_k):
        raise RuntimeError("unreadable")
    IP.get_run = boom
    try:
        _run(db, "x", state=SPL.GALLERY, reservation="held", reserved=CAP)
        w = _run(db, "w", state=SPL.AWAITING_ADMISSION)
        SPL._update(db, w, blocker="budget_ceiling", detail="contended")
        assert SPL.sweep(db, follow=lambda i, k: k)["reservations_returned"] == []
        assert _reserved(db) == CAP
    finally:
        IP.get_run = real


def test_the_boot_guard_halt_is_named_by_its_public_code_through_the_scrub():
    from brambleloop.app import security
    from brambleloop.ops import production_evidence as pe
    from brambleloop.ops import release_record as rr

    db = _db()
    with db.session() as s:
        s.add(Incident(severity="P1", signature=rr.INCIDENT_SIGNATURE, halts_publication=True,
                       summary="This build carries no committed release-eligible record for "
                               "its exact tree; running as SHADOW.", detail={}))
    halt = pe.publishing_halt(db, now=datetime.now(timezone.utc))
    assert halt["global_halting_by_family"] == {"boot_guard_unproven_build": 1}, halt
    with db.session() as s:
        texts = [t for i in s.scalars(select(Incident)) for t in (i.summary, i.signature)]
    scrub = security.build_owner_scrubber(texts)
    body = scrub(json.dumps(halt["global_halting_by_family"]))
    assert "boot_guard_unproven_build" in body and security.OWNER_REDACTED not in body, body
    # The scrub itself is unchanged: the raw signature is still redacted.
    assert security.OWNER_REDACTED in scrub(json.dumps({rr.INCIDENT_SIGNATURE: 1}))


if __name__ == "__main__":
    import traceback

    failed = 0
    for name, fn in sorted((n, f) for n, f in dict(globals()).items() if n.startswith("test_")):
        try:
            fn()
            print("OK  ", name)
        except Exception:  # noqa: BLE001
            failed += 1
            print("FAIL", name)
            traceback.print_exc()
    print(f"{failed} failed")
    sys.exit(1 if failed else 0)
