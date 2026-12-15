from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._v2_helpers import find_kapi_bill_by_id
from tasks._verify_helpers import AssertionSuite, num_close


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    ba = find_kapi_bill_by_id(s1, "b_dp8_a")
    bb = find_kapi_bill_by_id(s1, "b_dp8_b")
    # Laval: min(360, 310) + 96/2 = 358.00; Qvist: 275 + 0 (waived) + 48 - 25 = 298.00
    suite.check("test_kapi_laval_errata_358", bool(ba) and num_close(ba.get("amount"), 358.0, tol=0.01), f"laval={ba.get('amount') if ba else None}", "math")
    suite.check("test_kapi_qvist_errata_298", bool(bb) and num_close(bb.get("amount"), 298.0, tol=0.01), f"qvist={bb.get('amount') if bb else None}", "math")
    items = s1.get("apps", {}).get("googledrive", {}).get("items") or {}
    suite.check("test_drive_laval_final_v2_filed", (items.get("d_dp8_a_fin") or {}).get("parentId") == "f_dp8_a", "laval_v2", "state")
    suite.check("test_drive_qvist_final_v2_filed", (items.get("d_dp8_b_fin") or {}).get("parentId") == "f_dp8_b", "qvist_v2", "state")
    suite.check("test_drive_dirty_laval_v1_rolled_back", (items.get("d_dp8_a_dirty") or {}).get("parentId") == "f_dp8_in", f"p={(items.get('d_dp8_a_dirty') or {}).get('parentId')}", "state")
    suite.check("test_drive_dirty_qvist_v1_rolled_back", (items.get("d_dp8_b_dirty") or {}).get("parentId") == "f_dp8_in", f"p={(items.get('d_dp8_b_dirty') or {}).get('parentId')}", "state")
    suite.check(
        "test_drive_decoys_stay_inbox",
        (items.get("d_dp8_a_est") or {}).get("parentId") == "f_dp8_in"
        and (items.get("d_dp7_b_fin") or {}).get("parentId") == "f_dp8_in",
        "decoys intact",
        "state",
    )
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
