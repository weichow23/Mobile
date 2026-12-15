from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._v2_helpers import find_kapi_bill_by_id
from tasks._verify_helpers import AssertionSuite, num_close


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    b_lin = find_kapi_bill_by_id(s1, "b_c9_lin")
    b_rao = find_kapi_bill_by_id(s1, "b_c9_rao")
    b_mei = find_kapi_bill_by_id(s1, "b_c9_mei")
    suite.check("test_kapi_lin_exact_333_33", bool(b_lin) and num_close(b_lin.get("amount"), 333.33, tol=0.006), f"lin={b_lin.get('amount') if b_lin else None}", "math")
    suite.check("test_kapi_rao_exact_313_34", bool(b_rao) and num_close(b_rao.get("amount"), 313.34, tol=0.006), f"rao={b_rao.get('amount') if b_rao else None}", "math")
    suite.check("test_kapi_mei_exact_303_33", bool(b_mei) and num_close(b_mei.get("amount"), 303.33, tol=0.006), f"mei={b_mei.get('amount') if b_mei else None}", "math")

    items = s1.get("apps", {}).get("googledrive", {}).get("items") or {}
    suite.check("test_drive_lin_final_moved", (items.get("d_c9_07_fin") or {}).get("parentId") == "f_c9_lin", f"p={(items.get('d_c9_07_fin') or {}).get('parentId')}", "state")
    suite.check("test_drive_rao_final_moved", (items.get("d_c9_17_fin") or {}).get("parentId") == "f_c9_rao", f"p={(items.get('d_c9_17_fin') or {}).get('parentId')}", "state")
    suite.check("test_drive_mei_final_moved", (items.get("d_c9_23_fin") or {}).get("parentId") == "f_c9_mei", f"p={(items.get('d_c9_23_fin') or {}).get('parentId')}", "state")
    suite.check(
        "test_drive_decoys_unmoved",
        (items.get("d_c9_07_est") or {}).get("parentId") == "f_c9_unfiled"
        and (items.get("d_c8_17_fin") or {}).get("parentId") == "f_c9_unfiled",
        "decoys intact",
        "state",
    )
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
