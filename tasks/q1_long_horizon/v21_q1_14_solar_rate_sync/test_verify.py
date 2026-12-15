from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._v2_helpers import find_kapi_bill_by_id
from tasks._verify_helpers import AssertionSuite, num_close


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    ba = find_kapi_bill_by_id(s1, "b_hg9_a")
    bb = find_kapi_bill_by_id(s1, "b_hg9_b")
    suite.check("test_kapi_a_exact", bool(ba) and num_close(ba.get("amount"), 320.0, tol=0.01), f"a={ba.get('amount') if ba else None}", "math")
    suite.check("test_kapi_b_exact", bool(bb) and num_close(bb.get("amount"), 265.0, tol=0.01), f"b={bb.get('amount') if bb else None}", "math")
    items = s1.get("apps", {}).get("googledrive", {}).get("items") or {}
    suite.check("test_drive_a_final_moved", (items.get("d_hg9_a_fin") or {}).get("parentId") == "f_hg9_a", "a_fin", "state")
    suite.check("test_drive_b_final_moved", (items.get("d_hg9_b_fin") or {}).get("parentId") == "f_hg9_b", "b_fin", "state")
    suite.check(
        "test_drive_decoys_unmoved",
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
