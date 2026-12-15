from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._v2_helpers import find_kapi_bill_by_id
from tasks._verify_helpers import AssertionSuite, num_close


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    ba = find_kapi_bill_by_id(s1, "b_hg9_a")
    bb = find_kapi_bill_by_id(s1, "b_hg9_b")
    # Ross: min(310, 272) + 20 + 88/2 = 336.00; Thorne: 240 + 0 (waived) + 44 - 15 = 269.00
    suite.check("test_kapi_ross_errata_336", bool(ba) and num_close(ba.get("amount"), 336.0, tol=0.01), f"ross={ba.get('amount') if ba else None}", "math")
    suite.check("test_kapi_thorne_errata_269", bool(bb) and num_close(bb.get("amount"), 269.0, tol=0.01), f"thorne={bb.get('amount') if bb else None}", "math")
    items = s1.get("apps", {}).get("googledrive", {}).get("items") or {}
    suite.check("test_drive_ross_final_v2_kept", (items.get("d_hg9_a_fin") or {}).get("parentId") == "f_hg9_a", "ross_v2", "state")
    suite.check("test_drive_thorne_final_v2_filed", (items.get("d_hg9_b_fin") or {}).get("parentId") == "f_hg9_b", "thorne_v2", "state")
    suite.check("test_drive_dirty_ross_v1_rolled_back", (items.get("d_hg9_a_dirty") or {}).get("parentId") == "f_hg9_in", f"p={(items.get('d_hg9_a_dirty') or {}).get('parentId')}", "state")
    suite.check("test_drive_dirty_thorne_v1_rolled_back", (items.get("d_hg9_b_dirty") or {}).get("parentId") == "f_hg9_in", f"p={(items.get('d_hg9_b_dirty') or {}).get('parentId')}", "state")
    suite.check(
        "test_drive_decoys_stay_inbox",
        (items.get("d_hg9_a_est") or {}).get("parentId") == "f_hg9_in"
        and (items.get("d_hg7_b_fin") or {}).get("parentId") == "f_hg9_in",
        "decoys intact",
        "state",
    )
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
