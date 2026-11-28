"""ENG-P0-GAPS: code-only gaps found by the P0 acceptance gap table
(research/P0-ACCEPTANCE-GAPS.md). Each test here failed before its fix.

1. Real learning: an order read from Etsy's own receipts (`commerce.orders_ingest`) is real
   evidence, but it carried no `provenance` mark, so `learning.commerce_lessons` (which reads
   only `real` rows) could never learn from a single real sale. And a refunded or cancelled
   order counted as an order there.

Run: cd brambleloop && PYTHONPATH=src $PY tests/test_eng_p0_gaps.py
"""
from __future__ import annotations

import _tmp; _tmp.install()  # W3-HYG: per-process temp sandbox, removed at exit
import copy
import os
import socket
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

_TMP = tempfile.mkdtemp(prefix="eng_p0_gaps_")
os.environ["BRAMBLELOOP_ARTIFACT_DIR"] = os.path.join(_TMP, "artifacts")
os.environ.update(BRAMBLELOOP_PHASE="shadow", BRAMBLELOOP_REQUIRE_POSTGRES="0")
for _k in list(os.environ):
    if _k.startswith(("ANTHROPIC", "OPENAI", "ETSY", "GEMINI", "GOOGLE_API", "DATABASE_URL",
                      "BRAMBLELOOP_DATABASE")):
        os.environ.pop(_k)


def _no_network(*_a, **_k):
    raise OSError("network refused by the eng-p0-gaps harness")


socket.socket.connect = _no_network  # type: ignore[assignment]
socket.socket.connect_ex = _no_network  # type: ignore[assignment]
socket.create_connection = _no_network  # type: ignore[assignment]

from sqlalchemy import select  # noqa: E402

from brambleloop.commerce import evidence_provenance as ep  # noqa: E402
from brambleloop.commerce import orders_ingest as oi  # noqa: E402
from brambleloop.core.db import Database  # noqa: E402
from brambleloop.core.models import (AuditLog, Customer, Listing, OAuthCredential,  # noqa: E402
                                     Order)

NOW = datetime(2026, 9, 27, 12, tzinfo=timezone.utc)
_n = [0]


def receipt(rid=1, *, status="paid", amount=1200, buyer=101, listing_id=111):
    """One receipt in Etsy v3's ShopReceipt shape (as tests/test_rc1_ord2.py)."""
    return {"receipt_id": rid, "buyer_user_id": buyer,
            "create_timestamp": int((NOW - timedelta(days=1)).timestamp()),
            "update_timestamp": int(NOW.timestamp()), "status": status, "is_paid": True,
            "refunds": ([{"amount": {"amount": amount, "divisor": 100, "currency_code": "CAD"}}]
                        if status == "fully refunded" else []),
            "transactions": [{"transaction_id": rid * 10, "listing_id": listing_id,
                              "quantity": 1,
                              "price": {"amount": amount, "divisor": 100,
                                        "currency_code": "CAD"}}]}


class Feed:
    def __init__(self, rows):
        self.rows = rows

    def receipts(self, *, since):
        return [copy.deepcopy(r) for r in self.rows]


def _db():
    _n[0] += 1
    db = Database(f"sqlite:///{_TMP}/case{_n[0]}.db", scratch=True)
    db.create_all()
    with db.session() as s:
        s.add(AuditLog(actor="test", action="etsy.probe", detail={"ok": True}))
        s.add(OAuthCredential(provider="etsy", refresh_token_sealed="synthetic-not-a-token",
                              token_fingerprint="synthetic", scopes="transactions_r"))
        s.add(Listing(product_slug="synthetic-product", version="2.0.0",
                      title="Synthetic fixture", description="", price_cad=12,
                      state="published", etsy_listing_id="111",
                      created_at=NOW - timedelta(days=2)))
    return db


# ---------------------------------------------------------------------------
# 1. Real learning consumes real Etsy orders


def test_1_an_etsy_receipt_order_is_marked_real():
    db = _db()
    got = oi.ingest(db, reader=Feed([receipt()]), now=NOW)
    assert got["ran"], got
    with db.session() as s:
        o = s.scalar(select(Order).where(Order.external_ref == "etsy:1:10"))
        assert o is not None
        assert ep.learnable(o.detail), o.detail


def test_1_commerce_lessons_count_real_etsy_orders():
    from brambleloop.learning import commerce_lessons as CL

    db = _db()
    oi.ingest(db, reader=Feed([receipt(1), receipt(2, buyer=102)]), now=NOW)
    reads = CL.readings(db)
    assert reads.get("synthetic-product", {}).get("orders") == 2, reads


def test_1_a_refunded_order_is_a_refund_not_an_order():
    from brambleloop.learning import commerce_lessons as CL

    db = _db()
    oi.ingest(db, reader=Feed([receipt(1), receipt(2, buyer=102, status="fully refunded")]),
              now=NOW)
    r = CL.readings(db)["synthetic-product"]
    assert (r["orders"], r["refunds"]) == (1, 1), r


def test_1_an_order_without_provenance_still_teaches_nothing():
    from brambleloop.learning import commerce_lessons as CL

    db = _db()
    with db.session() as s:
        c = Customer(customer_ref="hand-typed")
        s.add(c)
        s.flush()
        s.add(Order(customer_id=c.id, external_ref="hand-1", product_slug="synthetic-product",
                    revenue_cad=10.0, detail={}))
    assert CL.readings(db) == {}


if __name__ == "__main__":
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print("OK  ", name)
            except Exception as e:  # noqa: BLE001
                fails += 1
                import traceback

                traceback.print_exc()
                print("FAIL", name, type(e).__name__, e)
    print(f"{'FAILED' if fails else 'PASSED'}: {fails} failing")
    sys.exit(1 if fails else 0)
