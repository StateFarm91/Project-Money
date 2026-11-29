"""LAURA-CARD-FLOW: D-OWNER-LAURA-REVIEW end to end, from the Command Center, on a phone.

The ruling: a Laura frame held ONLY because the biometric method is not production-qualified
(two independent vision vendors both read Laura, no drift, a valid trial) passes identity when
the owner confirms those exact bytes in a step-up review; the same review satisfies
`laura_publication`. Here the whole path runs on the real worker and the real routes:

1. The real worker carries a gallery to its owner card with every Laura frame in that HOLD
   state (the identity judge double returns exactly that reading). Under the ruling the ONE
   Laura gallery card is raised while the review is pending; without the ruling it is not.
2. The Approvals tab (`GET /api/cc/approvals`) carries the card with the exact frames: each
   image URL serves the very bytes whose sha256 the card names, and the card has the two
   answers behind a fresh step-up (approve; "not Laura" per frame).
3. Approving with step-up (passphrase + TOTP) records, per frame sha256, a resolved
   `confirmed_same_person` review with `step_up=True`, and the gallery is re-judged in the
   same request: identity and laura_publication PASS, certificate issued -- no job has to
   come round later. "Approve all eligible" records the same reviews.
4. "Not Laura" rejects that frame: identity FAIL for those bytes for good, a regeneration is
   the named next action, and no later review or approval makes it count.
5. The phone page: frames shown before the buttons in a scrolling row, full size on tap, the
   step-up dialog asks for passphrase and the 6-digit code.

Doubles: as IMAGE-BF (BFL transport, labelled judge doubles); the identity double returns
the HOLD reading. The ruling is applied only inside `_Ruled` (the shipped table is the owner's
decision). Laura (laura-r2-a42aeac7) is locked: nothing here modifies or regenerates her.

Run: cd brambleloop && PYTHONPATH=src:tests python3 tests/test_laura_card_flow.py
"""
from __future__ import annotations

import _tmp; _tmp.install()  # noqa: E702  per-process temp sandbox, removed at exit
import hashlib
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT))

import test_image_bf as B  # noqa: E402  (app, owner session, step-up, card/approval readers)
import test_image_e2e_worker as E  # noqa: E402
import test_v6_gallery_e2e as V6  # noqa: E402
import test_vis_gallery_e2e as VG  # noqa: E402

from brambleloop.visual import identity_gate as IG  # noqa: E402

STATIC = ROOT / "src/brambleloop/app/command_center/static"
_MISSING = object()


class _Ruled:
    """The test_laura_identity_path pattern: D-OWNER-LAURA-REVIEW in force for the block,
    and the table put back exactly as it was afterwards."""

    def __enter__(self):
        self.saved = IG.OWNER_RULINGS.get(IG.LAURA_REVIEW_RULING, _MISSING)
        IG.OWNER_RULINGS[IG.LAURA_REVIEW_RULING] = {
            "decided_at": datetime(2026, 11, 28, tzinfo=timezone.utc),
            "owner_words": "TEST FIXTURE: not the owner's ruling"}
        return self

    def __exit__(self, *exc):
        if self.saved is _MISSING:
            IG.OWNER_RULINGS.pop(IG.LAURA_REVIEW_RULING, None)
        else:
            IG.OWNER_RULINGS[IG.LAURA_REVIEW_RULING] = self.saved


class _Unruled(_Ruled):
    def __enter__(self):
        self.saved = IG.OWNER_RULINGS.pop(IG.LAURA_REVIEW_RULING, _MISSING)
        return self


def hold_reading() -> dict:
    """Identity HOLD only for the unqualified biometric floor: a valid trial, the canonical
    references proven sent, no unread locked dimension, two vendors agreeing it is Laura."""
    return {"status": "UNKNOWN", "verdict": "HOLD", "band": IG.BAND_REVIEW,
            "validity": IG.VALID, "conditioning_proven": True, "failed": [],
            "judge_agreement": {"state": "agree", "reading": "laura", "judges": 2},
            "judges": ["image_vision:claude-sonnet", "image_vision_openai:gpt-4.1-2025-04-14"],
            "biometric": {"status": "UNMEASURED"},
            "hold_reasons": [f"{IG.BIOMETRIC_HOLD_PREFIX} (certification None)"],
            "why": "borderline -- held for human review", "test_double": True}


class HoldJudges(VG.GalleryJudges):
    def identity(self, c):
        self._seen("identity", c)
        return hold_reading()


def gallery():
    """The real worker's gallery with every Laura frame in the eligible HOLD state, run under
    the ruling, snapshotted at the owner card; shared with test_image_bf's helpers."""
    if "g" not in B._S:
        db, version, rh = E.production_like()
        cir = E._cir(db, None)
        with _Ruled():
            E.run_worker(db, laura_double=False,
                         judges_for=lambda d: HoldJudges(d, V6.StubVision(cir), cir))
        path = db.engine.url.database
        db.engine.dispose()
        snap = path + ".before-decision"
        B._copy(path, snap)
        B._S["g"] = {"path": path, "snap": snap, "rh": rh, "key": E._gallery_key(rh)}
    return B._S["g"]


def _identity_rows(sha=None):
    from sqlalchemy import select

    from brambleloop.visual.rnd import models as M

    M.ensure_tables(B.db())
    with M.session(B.db()) as s:
        q = select(M.VisualIdentityReview).order_by(M.VisualIdentityReview.id)
        if sha:
            q = q.where(M.VisualIdentityReview.image_sha256 == sha)
        return [{"sha": r.image_sha256, "state": r.state, "decision": r.decision,
                 "reviewer": r.reviewer, "step_up": ((r.evidence or {}).get("owner_step_up")
                                                     or {}).get("step_up")}
                for r in s.scalars(q)]


def _laura_gates():
    from brambleloop.visual import gallery_persist as GP

    st = GP.gallery_status(B.db(), gallery()["key"])
    return st, {f["sha256"]: f["gates"] for f in st["frames"] if f.get("laura_present")}


def _card(c):
    """The Laura gallery card as the Approvals tab serves it."""
    r = c.get("/api/cc/approvals")
    assert r.status_code == 200, r.text
    got = [x for x in r.json()["cards"] if x.get("kind") == "LAURA-GALLERY"]
    assert len(got) == 1, [x.get("kind") for x in r.json()["cards"]]
    return got[0]


def _act(c, csrf, action, params, reason="looked at every frame on my phone"):
    return B.post(c, csrf, f"/api/cc/actions/{action}", {**params, "reason": reason})


# ---- 1. the card is raised while the review is pending ---------------------------------------

def test_1_the_eligible_hold_gallery_reaches_the_owner_card_and_raises_it_under_the_ruling():
    from sqlalchemy import delete

    from brambleloop.core.models import AuditLog, OwnerAction
    from brambleloop.visual import gallery_persist as GP
    from brambleloop.visual import image_production as IP
    from brambleloop.visual import laura_approval as LA

    gallery()
    B.restore()
    key = gallery()["key"]
    got = B.cards()
    assert len(got) == 1 and got[0][2] == "open", got
    shas = B.laura_shas()
    assert shas
    with _Ruled():
        st, gates = _laura_gates()
        assert gates, "no Laura frames reached the gate matrix"
        for sha, g in gates.items():
            assert g["identity"]["status"] == "UNMEASURED", g["identity"]       # pending
            assert g["laura_publication"]["status"] == "UNMEASURED"
        assert not st["ok"] and LA.verified_but_for_laura(B.db(), key, st)
        assert {b["gate"] for b in st["blockers"]} <= {"identity", "laura_publication",
                                                       "exception_route"}, st["blockers"]
    from sqlalchemy import select

    from brambleloop.visual.image_records import ImageCandidate

    with B.db().session() as s:
        for r in s.scalars(select(ImageCandidate).where(ImageCandidate.sha256.in_(shas))):
            assert IG.review_eligible((r.checks or {}).get("identity"))[0], r.checks
    # Without the ruling the same gallery raises no card: nothing stands in for the floor.
    with B.db().session() as s:
        s.execute(delete(OwnerAction).where(OwnerAction.requirement_key == got[0][1]))
        s.execute(delete(AuditLog).where(AuditLog.action == LA.AUDIT_RAISED))
    with _Unruled():
        out = IP._certify_route(B.db(), key, IP.SP.FLUX_ROUTE, {})
        assert out["laura_card"]["raised"] is False and not B.cards(), out
    with _Ruled():
        out = IP._certify_route(B.db(), key, IP.SP.FLUX_ROUTE, {})
        assert out["laura_card"]["raised"] is True and len(B.cards()) == 1, out
        assert GP.certify_gallery(B.db(), key)["certified"] is False   # nothing passes yet
    B.restore()


# ---- 2. the Approvals tab shows the exact frames ---------------------------------------------

def test_2_the_approvals_tab_carries_the_card_with_the_exact_frame_bytes_and_two_answers():
    B.restore()
    shas = B.laura_shas()
    rk = B.cards()[0][1]
    c, _csrf = B.session()
    with _Ruled():
        card = _card(c)
    assert card["requirement_key"] == rk and card["executable"] is True, card
    assert card["card_id"].startswith("owner_action:"), card["card_id"]   # the owner list
    assert {f["sha256"] for f in card["frames"]} == shas, card["frames"]
    for f in card["frames"]:
        r = c.get(f["image_url"])
        assert r.status_code == 200 and hashlib.sha256(r.content).hexdigest() == f["sha256"], \
            (f, r.status_code)
    acts = {a["action"]: a for a in card["actions"]}
    assert acts["laura_gallery.approve"]["requires_step_up"] is True
    assert acts["laura_gallery.approve"]["params"] == {"requirement_key": rk}
    nots = [a for a in card["actions"] if a["action"] == "laura_gallery.not_laura"]
    assert len(nots) == len(shas) and all(a["requires_step_up"] for a in nots)
    assert {a["params"]["frames"][0] for a in nots} == shas
    from brambleloop.app.command_center import approvals

    assert approvals.ACTIONS["laura_gallery.approve"][0] is True
    assert approvals.ACTIONS["laura_gallery.not_laura"][0] is True
    # the single-card read the drill-down uses carries the same frames
    r = c.get(f"/api/cc/approvals/{card['card_id']}")
    if r.status_code == 200:
        assert {f["sha256"] for f in (r.json().get("data") or r.json()).get("frames")} == shas


# ---- 3. step-up approval: reviews per frame, and an immediate re-read -------------------------

def test_3_step_up_approval_records_each_review_and_the_gallery_certifies_in_the_same_request():
    from brambleloop.visual import laura_approval as LA
    from brambleloop.visual.shot_plans import CAMPAIGN_MIN_FRAMES

    B.restore()
    shas = B.laura_shas()
    rk = B.cards()[0][1]
    c, csrf = B.session()
    with _Ruled():
        B.expire_stepup(c)
        r = _act(c, csrf, "laura_gallery.approve", {"requirement_key": rk})
        assert r.status_code == 403 and "STEP_UP_REQUIRED" in r.text, (r.status_code, r.text)
        r = B.post(c, csrf, "/api/cc/auth/step-up", {"passphrase": B.PASS, "totp": "000000"})
        assert r.status_code != 200
        assert not _identity_rows() and not B.approvals()
        r = B.post(c, csrf, "/api/cc/auth/step-up", {"passphrase": B.PASS, "totp": B._code()})
        assert r.status_code == 200, r.text
        t0 = time.time()
        r = _act(c, csrf, "laura_gallery.approve", {"requirement_key": rk})
        assert r.status_code == 200, r.text
        res = r.json()["result"]
        # one resolved confirmed_same_person review per exact frame sha256, with the step-up
        rows = _identity_rows()
        assert {x["sha"] for x in rows} == shas and len(rows) == len(shas), rows
        assert all(x["state"] == "resolved" and x["decision"] == "confirmed_same_person"
                   and x["step_up"] is True and x["reviewer"].startswith("owner:cc:")
                   for x in rows), rows
        assert {x["sha256"] for x in res["identity_reviews"] if x["recorded"]} == shas, res
        # re-judged in the same request: certified now, not on some later cadence
        assert res["recertified"]["certified"] is True, res
        assert time.time() - t0 < 600
        st, gates = _laura_gates()
        for sha in shas:
            assert gates[sha]["identity"]["status"] == "PASS"
            assert gates[sha]["identity"]["basis"] == IG.REVIEW_BASIS
            assert gates[sha]["laura_publication"]["status"] == "PASS"
            assert gates[sha]["exception_route"]["status"] == "PASS", gates[sha]
        assert st["ok"], st["blockers"]
    assert any(n == CAMPAIGN_MIN_FRAMES for _i, n in B.valid_certs()), B.valid_certs()
    assert {(sha, d, su) for _rk, sha, d, su, _v, _b in B.approvals()} == {
        (s, "approved", True) for s in shas}
    assert B.cards()[0][2] == "satisfied"
    assert [d["via"] for _a, d in B.audits(LA.AUDIT_DECIDED)] == ["approvals"]
    # without the ruling the very same reviews stand in for nothing
    with _Unruled():
        _st, gates = _laura_gates()
        assert {g["identity"]["status"] for g in gates.values()} == {"UNMEASURED"}
    B.restore()


def test_4_approve_all_eligible_records_the_same_reviews_and_certifies():
    B.restore()
    shas = B.laura_shas()
    rk = B.cards()[0][1]
    c, csrf = B.session()
    with _Ruled():
        pv = c.get("/api/cc/approve-all").json()
        item = next(e for e in pv["eligible"] if e["requirement_key"] == rk)
        assert {f["sha256"] for f in item["frames"]} == shas
        r = B.post(c, csrf, "/api/cc/approve-all", {"expected_digest": pv["digest"]})
        assert r.status_code == 200, r.text
        out = r.json()["laura_galleries"][gallery()["key"]]
        assert out["certified"] is True, out
        rows = _identity_rows()
        assert {x["sha"] for x in rows} == shas and all(
            x["decision"] == "confirmed_same_person" and x["step_up"] is True
            for x in rows), rows
        _st, gates = _laura_gates()
        assert {g["identity"]["status"] for g in gates.values()} == {"PASS"}
    B.restore()


# ---- 4. "not Laura" ---------------------------------------------------------------------------

def test_5_not_laura_rejects_the_frame_routes_it_to_regeneration_and_it_never_counts():
    from brambleloop.visual import laura_approval as LA

    B.restore()
    shas = sorted(B.laura_shas())
    rk = B.cards()[0][1]
    bad, good = shas[0], shas[1:]
    c, csrf = B.session()
    with _Ruled():
        card = _card(c)
        act = next(a for a in card["actions"] if a["action"] == "laura_gallery.not_laura"
                   and a["params"]["frames"] == [bad])
        B.expire_stepup(c)
        r = _act(c, csrf, act["action"], act["params"])
        assert r.status_code == 403 and "STEP_UP_REQUIRED" in r.text, r.text
        assert B.post(c, csrf, "/api/cc/auth/step-up",
                      {"passphrase": B.PASS, "totp": B._code()}).status_code == 200
        r = _act(c, csrf, act["action"], act["params"], reason="frame 3 is not her face")
        assert r.status_code == 200, r.text
        res = r.json()["result"]
        assert res["decision"] == LA.NOT_LAURA and res["frames"] == [bad], res
        rows = _identity_rows(bad)
        assert len(rows) == 1 and rows[0]["decision"] == "not_laura" and \
            rows[0]["step_up"] is True, rows
        assert not any(_identity_rows(s) for s in good)          # the others: undecided
        st, gates = _laura_gates()
        assert gates[bad]["identity"]["status"] == "FAIL", gates[bad]["identity"]
        assert gates[bad]["laura_publication"]["status"] == "UNMEASURED"
        bad_id = next(f["candidate_id"] for f in st["frames"] if f.get("sha256") == bad)
        blk = [b for b in st["blockers"] if b.get("gate") == "identity"
               and b.get("candidate_id") == bad_id]
        assert blk and all(b["next"]["kind"] in ("repair", "hold") for b in blk), blk
        assert res["repair"] and res["repair"][0]["gate"] == "identity", res
        assert not LA.approved(B.db(), gallery()["key"], bad)
        assert res["recertified"]["certified"] is False
        # never counts: the card is answered, a later approve is refused, and even a later
        # confirmed review of the same bytes leaves identity FAIL
        assert B.cards()[0][2] == "satisfied"
        r = _act(c, csrf, "laura_gallery.approve", {"requirement_key": rk})
        assert r.status_code == 409, r.text
        rid = IG.open_review(B.db(), product_class="laura_generated_frame", subject="later",
                             gate={"review_required": True, "why": "x"}, image_sha256=bad)
        IG.resolve(B.db(), rid, decision="confirmed_same_person", reviewer="owner:cc:later",
                   step_up=True, via="test")
        _st, gates = _laura_gates()
        assert gates[bad]["identity"]["status"] == "FAIL"
        assert LA.raise_card(B.db(), gallery()["key"])["raised"] is False
        # a frame the card does not hold cannot be named
        try:
            LA.decide(B.db(), rk, decision=LA.NOT_LAURA, actor="owner:cc:x", step_up=True,
                      frames=["f" * 64])
        except LA.Refused:
            pass
        else:
            raise AssertionError("an answered card took another decision")
    B.restore()


# ---- 5. the phone page ------------------------------------------------------------------------

def test_6_the_card_works_on_a_phone_width_page_with_passphrase_and_totp():
    page = (STATIC / "js/views/approvals.js").read_text()
    comp = (STATIC / "js/components.js").read_text()
    css = (STATIC / "css/app.css").read_text()
    html = (STATIC / "index.html").read_text()
    sw = (STATIC / "sw.js").read_text()
    assert 'name="viewport"' in html and "width=device-width" in html
    # the frames come first, outside the folded review, full size on tap
    i_frames, i_review = page.index("lauraFrames(c),"), page.index('h("details", { class: "review", open },')
    assert i_frames < i_review
    assert 'class: "laura-frame-row"' in page and 'h("a", { href: f.image_url, target: "_blank"' in page
    assert ".laura-frame-row { display: flex; gap: 10px; overflow-x: auto;" in css
    assert ".laura-frame { margin: 0; flex: 0 0 120px;" in css
    # every button goes through the guarded dialog with the step-up the server demands
    assert "requiresStepUp: !!a.requires_step_up" in page
    assert 'verb === "not_laura"' in page                          # shown as the danger answer
    assert 'type: "password"' in comp or "dlg-pass" in comp
    assert 'id: "dlg-totp", type: "text", inputMode: "numeric", autocomplete: "one-time-code"' in comp
    assert "if (needStepUp) await stepUp(r.passphrase, r.totp);" in comp
    # tap targets and the two-column button row fit a 320-390 px screen
    assert ".btn-row { display: grid; grid-template-columns: 1fr 1fr;" in css
    assert "min-height: var(--tap)" in css
    assert '"js/views/approvals.js"' in sw
    # the server tells the page a TOTP is required, so the dialog shows the code field
    B.app()
    c, _csrf = B.session()
    assert c.get("/api/cc/auth/status").json().get("totp_required") is True


if __name__ == "__main__":
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            t0 = time.time()
            try:
                fn()
                print("OK  ", name, f"{time.time() - t0:.0f}s", flush=True)
            except Exception as exc:  # noqa: BLE001
                fails += 1
                print("FAIL", name, repr(exc)[:2000], flush=True)
                traceback.print_exc()
    print(f"{fails} failed")
    sys.exit(1 if fails else 0)
