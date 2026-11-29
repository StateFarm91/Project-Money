"""19I46-REBUILD-DIAG: production evidence names why each open rebuild-incomplete row is not
converging (its budget state, what refuses its marketing rebuild, the piece state of every
stale marketing key), so the 11 held products of production 4ba702466 can be diagnosed from
the readback instead of guessed at."""
from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import _tmp; _tmp.install()  # noqa: E402,E702

from r2_autonomy_harness import boot  # noqa: E402


def test_a_held_row_is_diagnosed():
    from brambleloop.core.models import ContentPiece, Incident, Product
    from brambleloop.ops import production_evidence as pe
    from brambleloop.ops.artefacts import marketing_key

    db = boot("rbdiag-")
    live = marketing_key("a", "email", "Live title")
    gone = marketing_key("a", "email", "Old title")
    with db.session() as s:
        s.add(Product(slug="a", title="a"))
        s.add(ContentPiece(product_slug="a", channel="email", title="Live title",
                           state="draft", body="x"))
        s.add(ContentPiece(product_slug="a", channel="email", title="Old title",
                           state="superseded", body="x"))
        s.add(Incident(severity="P1", product_slug="a", halts_publication=True,
                       signature="rebuild-incomplete:a", summary="held", report_count=3,
                       detail={"attempts": 3, "held": "3 rebuild attempts", "stale": [
                           f"marketing_asset:{live}", f"marketing_asset:{gone}",
                           "marketing_asset:a:email:" + "0" * 16],
                           "refused_by": ["halted (#173): 3 open"]}))
    out = pe.stale_rebuilds(db, now=datetime.now(timezone.utc))
    row = out["rebuild_incomplete_diagnosis"]["a"]
    assert row["held"] and row["exhausted"] and row["refused_by"] == ["halted_173"], row
    assert row["stale_marketing_piece_state"] == {"live": 1, "superseded": 1,
                                                  "no_piece": 1}, row
    assert "outstanding_only_marketing" in row or "gate" in row, row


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
