"""ENG-GEN-STALL: production made no image candidate after 2026-11-28T18:14Z.

market-basket-small and housewarming-key-basket (both routes) were re-admitted out of
`waiting_for_sale_admission`. The re-entry gave only the FIRST stage a fresh idempotency key;
every later stage of the re-entered pass used the plain `stage_key` that the earlier pass of
the same epoch already held. The handler's continuation guard found that old job (DONE with
a park output) and raised "visual continuation is missing, mismatched or terminal": four
`visual.image_production` RuntimeError dead letters at 18:14Z, again at 19:54Z after the
deploy re-drove them, the runs left in reference_preparation / product_generation with no
live job. On the FLUX (~gallery) route the guard also compared against the route-less run
key, so even a valid duplicate continuation (a crash retry) raised.

Each test fails on the code before ENG-GEN-STALL and passes after it. Nothing here calls a
network or spends: the generator and judges are the labelled stubs of test_w4_ownerimg.

Run: cd brambleloop && PYTHONPATH=src:tests $PY tests/test_eng_gen_stall.py
"""
from __future__ import annotations

import _tmp; _tmp.install()  # noqa: E702
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))

import test_w4_ownerimg as O  # noqa: E402

from brambleloop.core.models import Job, JobStatus  # noqa: E402
from brambleloop.queue.durable import DuplicateJob, JobQueue  # noqa: E402
from brambleloop.visual import candidate_gates as CG  # noqa: E402
from brambleloop.visual import image_production as IP  # noqa: E402

SLUG, VERSION = "cloudline-baby-blanket", "1.2.0"
FLUX = IP.SP.FLUX_ROUTE


class _Patch:
    def __init__(self):
        self.saved = []

    def set(self, obj, name, value):
        self.saved.append((obj, name, getattr(obj, name)))
        setattr(obj, name, value)

    def undo(self):
        for obj, name, value in reversed(self.saved):
            setattr(obj, name, value)


class _Ctx:
    """The worker's JobContext, as far as the handler reads it."""

    def __init__(self, db, queue, job):
        self.db, self.queue, self.job = db, queue, job

    def enqueue(self, agent, job_type, inputs, **kw):
        try:
            return self.queue.enqueue(agent, job_type, inputs, **kw)
        except DuplicateJob:
            return None

    def audit(self, *a, **k):
        pass


def _admitted(p, gen):
    """Both spend admissions hold, the release binds, references prepare (free)."""
    p.set(IP, "resolve_generator", lambda db: gen)
    p.set(CG, "RealJudges", lambda db: O.StubJudges())
    p.set(IP, "sale_admission", lambda *a, **k: {"admitted": True, "why": "every gate PASS"})
    p.set(IP, "_spend_admitted", lambda *a, **k: True)
    p.set(IP, "_binding", lambda *a, **k: {"status": CG.PASS, "why": "bound"})
    p.set(IP, "_prepare_and_store", lambda *a, **k: [])


def _job(db, key):
    from sqlalchemy import select

    from brambleloop.queue.durable import fit_idempotency_key

    with db.session() as s:
        j = s.scalar(select(Job).where(Job.idempotency_key == fit_idempotency_key(key)))
        if j is not None:
            s.expunge(j)
        return j


def _done(db, job_id, outputs):
    with db.session() as s:
        row = s.get(Job, job_id)
        row.status, row.outputs = JobStatus.DONE, outputs


def _run(db, queue, job):
    from brambleloop.runtime import release as runtime_release

    return runtime_release.handle_image_production(_Ctx(db, queue, job))


def test_a_readmitted_pass_does_not_reuse_its_earlier_pass_continuation_keys():
    """The production defect: an earlier pass reached prepare_references and was parked
    there (its job DONE with a park output). Re-admitted, the new pass's retrieve_release
    and prepare_references must each enqueue a fresh continuation, never reuse the old key
    and dead-letter."""
    db, gen, p = O.make_db(), O.StubGenerator(), _Patch()
    queue = JobQueue(db)
    release = O.RELEASE
    key = IP.run_key(SLUG, VERSION, release, route=FLUX)
    IP._ensure_run(db, SLUG, VERSION, release, "", FLUX)
    base = {"slug": SLUG, "version": VERSION, "release": release, "round": 0, "route": FLUX}
    # the earlier pass: its prepare_references and product_generation jobs, both parked
    for stage in ("prepare_references", "product_generation"):
        old = queue.enqueue(IP.AGENT, IP.JOB_TYPE, {**base, "stage": stage},
                            idempotency_key=IP.stage_key(SLUG, VERSION, release, stage,
                                                         route=FLUX))
        _done(db, old.id, {"run_key": key, "waiting": True})
    IP._park_for_sale(db, key, "prepare_references",
                      {"admitted": False, "why": "1 non-image listing gate(s) not PASS: "
                                                 "halted (#173)"})
    _admitted(p, gen)
    try:
        got = IP.admit_for_sale(db, lambda i, k: _Ctx(db, queue, None).enqueue(
            IP.AGENT, IP.JOB_TYPE, i, idempotency_key=k),
            slug=SLUG, version=VERSION, release=release)
        assert got["enqueued"] and got.get("readmitted"), got
        first = queue.claim("w", job_types=[IP.JOB_TYPE])
        assert first.inputs["stage"] == "retrieve_release", first.inputs
        assert first.inputs.get(IP.ADMISSION_WAVE) == "1", first.inputs
        out = _run(db, queue, first)
        assert out["next"] == "prepare_references", out
        queue.complete(first.id, outputs=out, worker="w", lease_token=first.lease_token)
        nxt = queue.claim("w", job_types=[IP.JOB_TYPE])
        assert nxt is not None and nxt.inputs["stage"] == "prepare_references", nxt
        assert nxt.inputs.get(IP.ADMISSION_WAVE) == "1", nxt.inputs
        out = _run(db, queue, nxt)       # raised "continuation is missing ..." before
        assert out["next"] == "product_generation", out
    finally:
        p.undo()
    pg = _job(db, IP.stage_key(SLUG, VERSION, release, "product_generation", route=FLUX)
              + IP.admission_suffix("1"))
    assert pg is not None and pg.status == JobStatus.PENDING, pg
    assert pg.inputs.get(IP.ADMISSION_WAVE) == "1" and pg.inputs.get("route") == FLUX
    assert IP.get_run(db, key)["state"] == "reference_preparation"
    assert gen.calls == 0      # nothing paid: references are a free render


def test_a_valid_duplicate_continuation_of_a_flux_run_is_not_refused():
    """The route-blind guard: a ~gallery stage re-run (a crash retry) whose successor is
    already queued and valid was refused, because the guard compared the successor's run key
    with the route-less key."""
    db, gen, p = O.make_db(), O.StubGenerator(), _Patch()
    queue = JobQueue(db)
    release = O.RELEASE
    key = IP.run_key(SLUG, VERSION, release, route=FLUX)
    IP._ensure_run(db, SLUG, VERSION, release, "", FLUX)
    base = {"slug": SLUG, "version": VERSION, "release": release, "round": 0, "route": FLUX}
    child = queue.enqueue(IP.AGENT, IP.JOB_TYPE, {**base, "stage": "product_generation"},
                          idempotency_key=IP.stage_key(SLUG, VERSION, release,
                                                       "product_generation", route=FLUX))
    _done(db, child.id, {"run_key": key, "next": "fidelity_gate"})
    _admitted(p, gen)
    try:
        job = type("Stage", (), {"inputs": {**base, "stage": "prepare_references"}})()
        out = _run(db, queue, job)
    finally:
        p.undo()
    assert out["next"] == "product_generation", out


def test_an_unrelated_or_terminal_duplicate_is_still_refused():
    """The guard is not weakened: a FLUX successor that ended for another run still raises."""
    db, gen, p = O.make_db(), O.StubGenerator(), _Patch()
    queue = JobQueue(db)
    release = O.RELEASE
    IP._ensure_run(db, SLUG, VERSION, release, "", FLUX)
    base = {"slug": SLUG, "version": VERSION, "release": release, "round": 0, "route": FLUX}
    child = queue.enqueue(IP.AGENT, IP.JOB_TYPE, {**base, "stage": "product_generation"},
                          idempotency_key=IP.stage_key(SLUG, VERSION, release,
                                                       "product_generation", route=FLUX))
    _done(db, child.id, {"run_key": IP.run_key(SLUG, VERSION, release),   # campaign run's
                         "next": "fidelity_gate"})
    _admitted(p, gen)
    try:
        job = type("Stage", (), {"inputs": {**base, "stage": "prepare_references"}})()
        try:
            _run(db, queue, job)
        except RuntimeError as exc:
            assert "continuation is missing, mismatched or terminal" in str(exc)
        else:
            raise AssertionError("a mismatched continuation was accepted")
    finally:
        p.undo()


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
    print(f"{failed} failing")
    sys.exit(1 if failed else 0)
