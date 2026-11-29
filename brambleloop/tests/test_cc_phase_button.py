"""ENG-PHASE-BUTTON: the owner's Command Center phase control.

`GET /api/cc/phase/preview` and `POST /api/cc/phase/transition` sit behind the owner session
and a fresh step-up. A press records exactly ONE step through the unchanged
`core.phase.record_transition`, citing the newest passing `launch.assessed` and
`launch.rollback_rehearsed` rows; it is refused with the failing list when the step is not
ready, refused upward on a boot-guard forced-SHADOW build, and always allowed downward with a
reason. Railway variables are never written: the response names them.

Real app, real owner login/CSRF/nonce (tests/r2_security_harness.py), real SQLite file, no
network. Reads the clock (step-up windows, evidence age), so it is listed in
scripts/suite_final_segment.txt.

Run: cd brambleloop && python3 tests/test_cc_phase_button.py
"""
from __future__ import annotations

import r2_security_harness as H  # noqa: I001 - sets the environment before the app imports

from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy import delete, select

from brambleloop.app.command_center import phase_control
from brambleloop.app.command_center.models import OwnerSession
from brambleloop.core import phase as P
from brambleloop.core.models import AuditLog
from brambleloop.ops import release_record

ROOT = Path(__file__).resolve().parents[1]
PREVIEW = "/api/cc/phase/preview"
PRESS = "/api/cc/phase/transition"
_REAL_READINESS = P.live_readiness
FAILING = ["q1_safe_to_sell:hard_gate:etsy_connected", "q4_demand:demand_capture_plan"]


def _ready(_db, to):
    return {"ready": True, "assessed_at_phase": to, "questions": {}, "failing": []}


def _not_ready(_db, to):
    return {"ready": False, "assessed_at_phase": to, "questions": {}, "failing": list(FAILING)}


def _reset(readiness=_ready):
    with H.DB.session() as s:
        s.execute(delete(AuditLog).where(AuditLog.action.in_(
            (P.TRANSITION, phase_control.AUDIT_ACTION, *P.EVIDENCE_ACTIONS.values()))))
    release_record.BOOT.clear()
    P.live_readiness = readiness


def _evidence(*, ready=True, ok=True, synthetic=False, days_old=0.0) -> dict:
    at = datetime.now(timezone.utc) - timedelta(days=days_old)
    extra = {"synthetic_fixture": True} if synthetic else {}
    with H.DB.session() as s:
        a = AuditLog(actor="orchestrator", action=P.EVIDENCE_ACTIONS["readiness"],
                     artifact="launch", detail={"ready": ready, **extra}, at=at)
        b = AuditLog(actor="orchestrator", action=P.EVIDENCE_ACTIONS["rollback"],
                     artifact="launch", detail={"ok": ok, "steps": [], **extra}, at=at)
        s.add_all([a, b])
        s.flush()
        return {"readiness": a.id, "rollback": b.id}


def _transitions() -> list[dict]:
    with H.DB.session() as s:
        return [dict(r.detail or {}) for r in s.scalars(
            select(AuditLog).where(AuditLog.action == P.TRANSITION).order_by(AuditLog.id))]


def _set_stepup(on: bool):
    with H.DB.session() as s:
        for row in s.scalars(select(OwnerSession)):
            row.stepup_until = (datetime.now(timezone.utc) + timedelta(minutes=5)) if on else None


def _owner():
    c = H.client()
    csrf = H.login(c)  # a login is itself passphrase (+TOTP) and opens the step-up window
    return c, csrf


def _press(c, csrf, to, reason="owner decision from the phone"):
    return c.post(PRESS, json={"to": to, "reason": reason}, headers=H.fresh(csrf))


def test_no_session_is_refused_and_records_nothing():
    _reset()
    _evidence()
    c = H.client()
    r = c.get(PREVIEW)
    assert r.status_code == 401 and r.json()["code"] == "NOT_AUTHENTICATED", r.text
    r = c.post(PRESS, json={"to": "staging", "reason": "x" * 10}, headers=H.fresh("x" * 64))
    assert r.status_code == 401 and r.json()["code"] == "NOT_AUTHENTICATED", r.text
    # The operator bearer token is not an owner session either.
    r = c.post(PRESS, json={"to": "staging", "reason": "x" * 10},
               headers={**H.fresh(None), "Authorization": f"Bearer {H.OPS}"})
    assert r.status_code == 401, r.text
    assert _transitions() == []


def test_no_step_up_is_refused_for_preview_and_press():
    _reset()
    _evidence()
    c, csrf = _owner()
    _set_stepup(False)
    r = c.get(PREVIEW)
    assert r.status_code == 403 and r.json()["code"] == "STEP_UP_REQUIRED", r.text
    r = _press(c, csrf, "staging")
    assert r.status_code == 403 and r.json()["code"] == "STEP_UP_REQUIRED", r.text
    assert _transitions() == []


def test_a_ready_step_up_press_records_exactly_one_step_citing_the_newest_passing_evidence():
    _reset()
    older = _evidence(days_old=1)
    _evidence(ready=False, ok=False)               # newer but failing: never cited
    _evidence(synthetic=True)                      # newest but synthetic: never cited
    c, csrf = _owner()
    pv = c.get(PREVIEW)
    assert pv.status_code == 200, pv.text
    pv = pv.json()
    assert pv["recorded_phase"] == "shadow" and pv["next"] == "staging"
    assert pv["ready"] is True and pv["failing"] == [], pv["failing"]
    assert pv["evidence"]["refs"] == {k: str(v) for k, v in older.items()}
    assert _transitions() == [], "the preview recorded something"

    r = _press(c, csrf, "staging")
    assert r.status_code == 200, r.text
    out = r.json()
    rows = _transitions()
    assert len(rows) == 1, rows
    row = rows[0]
    assert (row["from"], row["to"], row["direction"]) == ("shadow", "staging", "up")
    assert row["principal"] == P.PRINCIPAL
    assert row["evidence_refs"] == {k: str(v) for k, v in older.items()}
    assert row["readiness_at_transition"]["ready"] is True
    assert "command-center owner press (owner:cc:s_" in row["reason"]
    assert P.latest_recorded(H.DB)["phase"] == "staging"
    with H.DB.session() as s:
        cc = list(s.scalars(select(AuditLog).where(
            AuditLog.action == phase_control.AUDIT_ACTION)))
        assert len(cc) == 1 and cc[0].actor.startswith("owner:cc:s_"), [x.actor for x in cc]
        assert cc[0].detail["transition_id"] == out["transition_id"]
        assert cc[0].detail["stepped_up"] is True
    # Railway is NOT written: the env still says shadow, so the page names the manual step.
    steps = out["railway"]["manual_steps"]
    assert {"variable": "BRAMBLELOOP_PHASE", "set_to": "staging"}.items() <= steps[0].items()
    assert out["railway"]["effective_phase"] == "shadow" and out["railway"]["agree"] is False
    assert out["stepup_valid_until"] is None
    # The step-up was spent: a second press (even the right next step) needs a new one.
    r = _press(c, csrf, "limited_production")
    assert r.status_code == 403 and r.json()["code"] == "STEP_UP_REQUIRED", r.text
    assert len(_transitions()) == 1


def test_one_step_only_and_a_stale_double_press_is_refused():
    _reset()
    _evidence()
    c, csrf = _owner()
    r = _press(c, csrf, "limited_production")     # two steps from shadow
    assert r.status_code == 409 and "one step at a time" in r.json()["error"], r.text
    assert _transitions() == []
    assert _press(c, csrf, "staging").status_code == 200
    _set_stepup(True)
    r = _press(c, csrf, "staging")                 # the same press again
    assert r.status_code == 409 and "already recorded" in r.json()["error"], r.text
    assert len(_transitions()) == 1


def test_not_ready_is_refused_with_the_failing_list():
    _reset(readiness=_not_ready)
    _evidence()
    c, csrf = _owner()
    pv = c.get(PREVIEW).json()
    assert pv["ready"] is False and all(f in pv["failing"] for f in FAILING), pv["failing"]
    r = _press(c, csrf, "staging")
    assert r.status_code == 409, r.text
    body = r.json()
    assert body["code"] == "REFUSED_BY_AUTHORITY"
    assert all(f in body["failing"] for f in FAILING), body
    assert _transitions() == []
    # No evidence on file is a failing item too, named.
    _reset()
    c, csrf = _owner()
    pv = c.get(PREVIEW).json()
    assert pv["ready"] is False and any(f.startswith("evidence:readiness") for f in pv["failing"])
    r = _press(c, csrf, "staging")
    assert r.status_code == 409 and r.json()["failing"], r.text
    assert any("launch.rollback_rehearsed" in f for f in r.json()["failing"])
    assert _transitions() == []
    # Stale evidence (older than EVIDENCE_MAX_AGE_DAYS) is not cited.
    _evidence(days_old=P.EVIDENCE_MAX_AGE_DAYS["readiness"] + 1)
    r = _press(c, csrf, "staging")
    assert r.status_code == 409 and _transitions() == [], r.text


def test_a_boot_guard_forced_shadow_build_is_refused_upward():
    _reset()
    _evidence()
    release_record.BOOT.update({"action": "forced_shadow", "enforced": True, "ok": False,
                                "reasons": ["no release-eligible record for this tree"]})
    try:
        c, csrf = _owner()
        pv = c.get(PREVIEW).json()
        assert pv["boot_guard"]["forced_shadow"] is True and pv["ready"] is False
        assert any(f.startswith("boot_guard:") for f in pv["failing"]), pv["failing"]
        r = _press(c, csrf, "staging")
        assert r.status_code == 409 and "boot guard forced this build to shadow" in r.text, r.text
        assert _transitions() == []
    finally:
        release_record.BOOT.clear()


def test_moving_down_is_allowed_with_only_a_reason():
    _reset()
    _evidence()
    c, csrf = _owner()
    assert _press(c, csrf, "staging").status_code == 200
    _set_stepup(True)
    assert _press(c, csrf, "limited_production").status_code == 200
    # Now nothing is ready and there is no evidence, and the boot guard forces shadow:
    # a rollback is still recorded.
    _reset_keep_chain(readiness=_not_ready)
    release_record.BOOT.update({"action": "forced_shadow", "enforced": True, "ok": False,
                                "reasons": ["x"]})
    try:
        _set_stepup(True)
        r = _press(c, csrf, "staging", reason="")
        assert r.status_code == 409 and "reason" in r.json()["error"], r.text
        r = _press(c, csrf, "shadow", reason="rolling back from the phone")
        assert r.status_code == 200, r.text
        rows = _transitions()
        assert [x["to"] for x in rows] == ["staging", "limited_production", "shadow"]
        assert rows[-1]["direction"] == "down" and rows[-1]["evidence_refs"] == {}
        assert "readiness_at_transition" not in rows[-1]
        assert P.latest_recorded(H.DB)["phase"] == "shadow"
    finally:
        release_record.BOOT.clear()


def _reset_keep_chain(readiness):
    with H.DB.session() as s:
        s.execute(delete(AuditLog).where(AuditLog.action.in_(tuple(P.EVIDENCE_ACTIONS.values()))))
    P.live_readiness = readiness


def test_publication_switch_is_named_from_limited_production():
    _reset()
    _evidence()
    c, csrf = _owner()
    assert _press(c, csrf, "staging").status_code == 200
    _set_stepup(True)
    out = _press(c, csrf, "limited_production").json()
    names = [s["variable"] for s in out["railway"]["manual_steps"]]
    assert names == ["BRAMBLELOOP_PHASE", "BRAMBLELOOP_PUBLISH_AUTHORISED"], names
    assert out["railway"]["manual_steps"][0]["set_to"] == "limited_production"
    # With the variables set the page says nothing is left to do.
    env = {"BRAMBLELOOP_PHASE": "limited_production", "BRAMBLELOOP_PUBLISH_AUTHORISED": "1"}
    rw = phase_control.railway_step(H.DB, env)
    assert rw["manual_steps"] == [] and rw["effective_phase"] == "limited_production"


def test_nothing_but_the_route_presses_and_nothing_writes_railway():
    src = ROOT / "src" / "brambleloop"
    callers = sorted(str(p.relative_to(src)) for p in src.rglob("*.py")
                     if "phase_control.press(" in p.read_text())
    assert callers == ["app/command_center/api.py"], callers
    mod = (src / "app/command_center/phase_control.py").read_text()
    for bad in ("os.environ[P", "os.environ.update", "os.environ.setdefault", "putenv",
                "import railway", "set-variables"):
        assert bad not in mod, bad
    # record_transition still refuses the forged-credential path it always refused.
    try:
        P.record_transition(H.DB, authorization="wrong" * 8, to="shadow", reason="x")
        raise AssertionError("record_transition accepted a wrong credential")
    except Exception as exc:  # noqa: BLE001
        assert type(exc).__name__ == "OpsAuthRefused", exc


def test_the_routes_are_enumerated_by_the_security_suites():
    from brambleloop.app import main, security

    found = {(m, p) for p, methods, _ in security.iter_api_routes(main.app) for m in methods}
    assert ("GET", PREVIEW) in found and ("POST", PRESS) in found, sorted(found)[:5]
    assert ("POST", PRESS) not in security.PUBLIC_MUTATING_ROUTES
    assert PREVIEW not in security.PUBLIC_GET_ROUTES
    from brambleloop.app.command_center import auth

    assert ("GET", PREVIEW) not in auth.PUBLIC_ROUTES and ("POST", PRESS) not in auth.PUBLIC_ROUTES


def test_zz_restore():
    _reset()
    P.live_readiness = _REAL_READINESS
    assert P.live_readiness is _REAL_READINESS


if __name__ == "__main__":
    H.run(globals())
