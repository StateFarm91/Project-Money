"""19I46-NEW-PRODUCT-PLAN: a certified product outside Launch-0 gets a shot plan.

Production 19i45: image runs for chunky-ribbed-scarf (31) and bobble-floor-pillow (23) were
blocked at retrieve_release with "has no shot plan (not a Launch-0 listing)", so no new product
could reach a gallery. The plan now comes from the product's own record (the category the
release chain files it under) and its engineered CIR; an unknown product is still refused.
"""
from __future__ import annotations

import _tmp; _tmp.install()  # noqa: E702
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from brambleloop.visual import image_production as IP  # noqa: E402
from brambleloop.visual import shot_plans as SP  # noqa: E402


def test_a_certified_catalogue_scarf_gets_a_worn_laura_campaign():
    plan = IP._run_plan("chunky-ribbed-scarf", SP.FLUX_ROUTE)
    assert plan is not None
    assert plan["category"] == "scarf" and plan["family"] == SP.WORN_FAMILY
    assert plan["laura_in_campaign"] and SP.campaign_standard(plan)["ok"]
    assert plan["primary_release_slug"] == "chunky-ribbed-scarf"


def test_the_campaign_route_plan_also_exists_and_meets_the_standard():
    plan = IP._run_plan("bobble-floor-pillow", None)
    assert plan is not None and plan["category"] == "pillow"
    assert SP.campaign_standard(plan)["ok"]
    assert any(r["laura"] for r in plan["roles"])


def test_launch0_listings_are_planned_exactly_as_before():
    assert IP._run_plan("hexagon-coaster-set", SP.FLUX_ROUTE) == \
        SP.flux_campaign_plan("hexagon-coaster-set")


def test_a_product_nobody_has_described_still_has_no_plan():
    assert IP._run_plan("no-such-product", SP.FLUX_ROUTE) is None
    assert IP._run_plan("no-such-product", None) is None


def _blocked_run(db, slug):
    key = IP._ensure_run(db, slug, "1.0.0", "a" * 64, "", SP.FLUX_ROUTE)
    IP._update(db, key, stage="retrieve_release",
               blocked=f"{slug} {IP.LEGACY_NO_PLAN}")
    return key


def test_19i47_a_run_blocked_by_the_old_rule_waits_again_for_admission():
    import test_w4_ownerimg as O

    db = O.make_db()
    pillow = _blocked_run(db, "bobble-floor-pillow")
    unknown = _blocked_run(db, "no-such-product")
    got = {r["run_key"]: r for r in IP.unblock_replanned(db)}
    assert got[pillow]["unblocked"] and not got[unknown]["unblocked"], got
    assert IP.get_run(db, pillow)["state"] == IP.AWAITING_PRE_IMAGE
    assert IP.get_run(db, unknown)["state"] == "blocked"
    # idempotent: nothing left to unblock
    assert [r for r in IP.unblock_replanned(db) if r.get("unblocked")] == []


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
