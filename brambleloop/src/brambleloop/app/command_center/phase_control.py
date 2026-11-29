"""The owner's Command Center phase control (ENG-PHASE-BUTTON).

Until this module the only way out of SHADOW was the bearer-token route
`POST /api/owner/phase/transition`, which a phone browser cannot hold (the operator token
controls the whole company; see `auth`'s threat model). This is the same decision made from
the owner's phone: the owner session plus a FRESH step-up (passphrase, and TOTP when
configured), one press, one step.

What it is, and what it is not:

* **The owner's press, recorded as the owner.** The route handler, and only the route handler,
  calls `press`; the step-up is checked by the handler (`auth.require_stepup`) and spent after
  a recorded move (`auth.consume_stepup`), so every step needs its own re-authentication.
  Nothing in the company schedules, queues or retries this: no job type, no cadence, no
  approval card, no Laura delegation reaches it. The command-center session id is written into
  the transition's sealed reason and into a companion `cc.phase.transition` audit row.
* **`core.phase.record_transition`, unchanged.** It still checks the operator credential (the
  server's own, as the kill switch already does), the hash chain, one step at a time, the
  cited evidence, the boot guard's forced-SHADOW refusal and the launch readiness verdict
  evaluated at transition time. This module adds checks before it; it never removes one.
* **Exactly one step.** The body names the target; an upward target must be the next phase
  above the recorded one. A stale page pressed twice is refused ("already recorded"), never
  carried two steps.
* **Evidence cited automatically.** The newest passing, recent, non-synthetic
  `launch.assessed` and `launch.rollback_rehearsed` rows (`core.phase.EVIDENCE_ACTIONS`,
  `EVIDENCE_MAX_AGE_DAYS`). None on file -> refused with what is missing.
* **It never writes deployment variables.** The effective phase is the more restrictive of
  `BRAMBLELOOP_PHASE` and the recorded phase (`core.phase.resolve`), so after a recorded move
  the owner still sets the variable in Railway by hand; `railway_step` says exactly which.
"""
from __future__ import annotations

import os
import threading
import time
from datetime import datetime, timezone

from ...core import opsauth
from ...core import phase as phase_mod

STEP_UP_ACTION = "phase.transition"
AUDIT_ACTION = "cc.phase.transition"
PUBLISH_VAR = "BRAMBLELOOP_PUBLISH_AUTHORISED"
REASON_MIN = 3
REASON_MAX = 300


class PhaseControlRefused(ValueError):
    """The press was not recorded; `failing` lists why when the step is not ready."""

    def __init__(self, message: str, *, failing: list | None = None):
        super().__init__(message)
        self.failing = list(failing or [])


def _now() -> datetime:
    return datetime.now(timezone.utc)


def recorded_position(db) -> dict:
    """The recorded phase the next press starts from (shadow when none or unverifiable)."""
    rec = phase_mod.latest_recorded(db)
    here = rec["phase"] if rec["recorded"] and rec["valid"] else phase_mod.DEFAULT
    nxt = (phase_mod.ORDER[phase_mod.rank(here) + 1]
           if phase_mod.rank(here) + 1 < len(phase_mod.ORDER) else None)
    return {"recorded_phase": here, "next": nxt, "chain_valid": rec["valid"] is not False,
            "record_why": rec["why"],
            "down_options": list(phase_mod.ORDER[:phase_mod.rank(here)])}


def newest_evidence(db, to: str | None, now: datetime | None = None) -> dict:
    """The evidence a press would cite (`core.phase.newest_passing_evidence`)."""
    return phase_mod.newest_passing_evidence(db, to, now)


def boot_guard() -> dict:
    """The boot guard's verdict for this process (forced SHADOW refuses every move up)."""
    from ...ops import release_record

    boot = release_record.BOOT
    forced = boot.get("action") == "forced_shadow" or bool(boot.get("enforced")
                                                          and boot.get("ok") is False)
    return {"forced_shadow": forced,
            "reasons": [str(r) for r in (boot.get("reasons") or [])[:3]] if forced else []}


def railway_step(db, env: dict | None = None) -> dict:
    """What the owner must still set by hand in Railway (never written by this code)."""
    from ...integrations.etsy import PHASES_THAT_MAY_PUBLISH

    e = env if env is not None else os.environ
    r = phase_mod.resolve(db, env)
    recorded = r["recorded_phase"] or phase_mod.DEFAULT
    steps = []
    if r["env_phase"] != recorded:
        steps.append({"variable": phase_mod.ENV_VAR, "set_to": recorded,
                      "currently": r["env"],
                      "why": (f"the runtime runs as the more restrictive of {phase_mod.ENV_VAR} "
                              f"and the recorded phase; until this matches it runs as "
                              f"{r['phase']!r} and a phase-mismatch incident stays open")})
    publish_now = (e.get(PUBLISH_VAR) or "") == "1"
    needs_publish = recorded in PHASES_THAT_MAY_PUBLISH
    if needs_publish and not publish_now:
        steps.append({"variable": PUBLISH_VAR, "set_to": "1",
                      "currently": "1" if publish_now else "not 1",
                      "why": ("the global publication switch; unless it is exactly 1 every "
                              "Etsy draft and activation is refused, even in "
                              f"{recorded!r} with an owner grant")})
    return {"effective_phase": r["phase"], "env_phase": r["env"], "recorded_phase": recorded,
            "agree": bool(r["agree"]), "manual_steps": steps,
            "publish_switch_on": publish_now,
            "publication_phases": list(PHASES_THAT_MAY_PUBLISH),
            "how": ("Railway > the Brambleloop service > Variables: set each variable below "
                    "exactly, then let Railway redeploy. This page never writes them."),
            "order_note": ("Record the step here first, then set the variable: either order "
                           "runs as the more restrictive phase until both agree.")}


# ---- 19I43-PHASE-PREVIEW: the readiness verdict off the request thread -------------------
#
# `live_readiness` is the whole launch assessment: it builds and reads back a real pattern PDF
# (teardown proof run), prices every listing's ads readiness and plans demand capture -- 90 to
# 145 s on a production-shaped database. Run inline, the owner's phone waited that long on
# every open of the Phase page. The preview is advisory: `press` (and
# `core.phase.record_transition` under it) re-evaluates readiness live at the moment of the
# press, unchanged. So the preview evaluates in ONE background thread per target, keeps the
# verdict for VERDICT_TTL_S with its age shown, and answers "being evaluated" meanwhile.
# Nothing here can make a press succeed: a stale or missing verdict only ever shows NOT ready
# or an older ready the press then re-checks.

VERDICT_TTL_S = 300.0
ROUTE_WAIT_S = 1.5
EVALUATING = "readiness is being evaluated now (about two minutes); reopen this page shortly"
_vlock = threading.Lock()
_verdicts: dict[tuple, tuple[float, datetime, dict]] = {}
_inflight: dict[tuple, threading.Thread] = {}


def _generation() -> int:
    # An owner write under /api/cc/ (any successful POST) bumps the page-snapshot generation;
    # a verdict computed before it is never shown after it.
    from . import page_cache

    return page_cache._generation


def _evaluate(db, to: str) -> dict:
    try:
        v = phase_mod.live_readiness(db, to)
    except Exception as exc:  # noqa: BLE001 - unreadable is not ready
        v = {"ready": False, "failing": [f"unevaluable: {type(exc).__name__}"]}
    if not isinstance(v, dict):
        v = {"ready": False, "failing": ["verdict unreadable"]}
    return v


def _run(db, key: tuple) -> None:
    try:
        v = _evaluate(db, key[2])
        with _vlock:
            _verdicts[key] = (time.monotonic(), _now(), v)
    finally:
        with _vlock:
            _inflight.pop(key, None)


def reset_verdicts() -> None:
    with _vlock:
        _verdicts.clear()


def _fresh(key: tuple):
    hit = _verdicts.get(key)
    if hit and time.monotonic() - hit[0] < VERDICT_TTL_S:
        return hit[2], {"evaluated_at": hit[1].isoformat(),
                        "age_s": round(time.monotonic() - hit[0], 1),
                        "ttl_s": VERDICT_TTL_S, "evaluating": False}
    return None


def verdict_for(db, to: str, *, wait_s: float | None = None) -> tuple[dict | None, dict]:
    """(verdict or None, meta). `wait_s=None` waits for the evaluation (direct callers);
    the route passes a short wait so the page answers at once."""
    if wait_s is None:                  # direct callers: evaluated now, nothing kept
        v = _evaluate(db, to)
        return v, {"evaluated_at": _now().isoformat(), "age_s": 0.0, "ttl_s": 0.0,
                   "evaluating": False}
    key = (id(db), _generation(), to)
    with _vlock:
        got = _fresh(key)
        if got:
            return got
        t = _inflight.get(key)
        if t is None:
            t = threading.Thread(target=_run, args=(db, key), daemon=True,
                                 name=f"phase-preview-{to}")
            _inflight[key] = t
            t.start()
    t.join(wait_s)
    with _vlock:
        got = _fresh(key)
        if got:
            return got
    return None, {"evaluated_at": None, "age_s": None, "ttl_s": VERDICT_TTL_S,
                  "evaluating": True}


def preview(db, *, wait_s: float | None = None) -> dict:
    """The next step's verdict (evaluated in the background, its age shown). Records nothing."""
    pos = recorded_position(db)
    nxt = pos["next"]
    out = {**pos, "boot_guard": boot_guard(), "railway": railway_step(db),
           "operator_credential_configured": opsauth.configured(),
           "step_up_action": STEP_UP_ACTION,
           "rule": ("one step up per press, behind a fresh step-up; the server re-checks "
                    "readiness, evidence, the chain and the boot guard when you press")}
    if nxt is None:
        out.update(ready=False, verdict=None, failing=[], evidence=None,
                   why="already at the highest phase")
        return out
    v, meta = verdict_for(db, nxt, wait_s=wait_s)
    out["verdict_meta"] = meta
    if v is None:
        v = {"ready": False, "failing": [EVALUATING]}
    ev = newest_evidence(db, nxt)
    failing = [str(x) for x in (v.get("failing") or [])]
    if v.get("ready") is not True and not failing:
        failing = ["readiness verdict is not ready (unstated)"]
    failing += ev["missing"]
    if out["boot_guard"]["forced_shadow"]:
        failing.append("boot_guard: this build is forced to shadow ("
                       + ("; ".join(out["boot_guard"]["reasons"]) or "unstated") + ")")
    if not pos["chain_valid"]:
        failing.append("phase chain does not verify; only a rollback to shadow can be recorded")
    if not out["operator_credential_configured"]:
        failing.append(f"{opsauth.TOKEN_VAR} is not configured on the server")
    compact = {k: v[k] for k in ("ready", "evaluated_at", "assessed_at_phase", "questions")
               if k in v}
    out.update(ready=not failing, verdict=compact, failing=failing[:40], evidence=ev)
    return out


def press(db, *, to, reason, actor: str, session_public_id: str) -> dict:
    """Record exactly one owner transition. Called only by the step-up-checked route."""
    from ...core.models import AuditLog

    to = str(to or "").strip().lower()
    if to not in phase_mod.ORDER:
        raise PhaseControlRefused(f"unknown phase {to!r}; one of {list(phase_mod.ORDER)}")
    if not isinstance(reason, str) or len(reason.strip()) < REASON_MIN:
        raise PhaseControlRefused("a reason is required")
    if not opsauth.configured():
        raise PhaseControlRefused(f"{opsauth.TOKEN_VAR} is not configured on the server")
    pos = recorded_position(db)
    here = pos["recorded_phase"]
    up = phase_mod.rank(to) > phase_mod.rank(here)
    refs = None
    if up:
        if to != pos["next"]:
            raise PhaseControlRefused(f"one step at a time: from {here!r} the next step is "
                                      f"{pos['next']!r}, not {to!r}")
        ev = newest_evidence(db, to)
        if ev["missing"]:
            raise PhaseControlRefused("the step is not ready: " + "; ".join(ev["missing"]),
                                      failing=ev["missing"])
        refs = ev["refs"]
    elif to == here and pos["chain_valid"]:
        raise PhaseControlRefused(f"phase is already recorded as {to!r}")
    sealed_reason = (f"command-center owner press ({actor}, step-up "
                     f"{session_public_id}): {reason.strip()[:REASON_MAX]}")
    try:
        out = phase_mod.record_transition(
            db, authorization=os.environ[opsauth.TOKEN_VAR].strip(), to=to,
            reason=sealed_reason, evidence_refs=refs)
    except (opsauth.OpsAuthUnavailable, opsauth.OpsAuthRefused) as exc:
        raise PhaseControlRefused(str(exc)) from exc
    except ValueError as exc:
        msg = str(exc)
        failing = []
        if "failing:" in msg:
            failing = [x.strip() for x in msg.split("failing:", 1)[1].rstrip(")").split(",")
                       if x.strip()]
        raise PhaseControlRefused(msg, failing=failing) from exc
    with db.session() as s:
        row = AuditLog(actor=actor, action=AUDIT_ACTION,
                       artifact=f"phase:{out['from']}->{out['to']}",
                       detail={"transition_id": out["transition_id"], "from": out["from"],
                               "to": out["to"], "direction": out["direction"],
                               "reason": reason.strip()[:REASON_MAX],
                               "session_public_id": session_public_id, "stepped_up": True,
                               "evidence_refs": out.get("evidence_refs")})
        s.add(row)
        s.flush()
        audit_id = row.id
    out["audit_id"] = audit_id
    out["railway"] = railway_step(db)
    return out
