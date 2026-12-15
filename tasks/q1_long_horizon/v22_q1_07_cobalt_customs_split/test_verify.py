from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._v2_helpers import find_kapi_bill_by_id
from tasks._verify_helpers import AssertionSuite, num_close


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    bo = find_kapi_bill_by_id(s1, "b_k3_opt")
    bl = find_kapi_bill_by_id(s1, "b_k3_las")
    bs = find_kapi_bill_by_id(s1, "b_k3_sen")
    suite.check("test_kapi_optics_265_33", bool(bo) and num_close(bo.get("amount"), 265.33, tol=0.006), f"opt={bo.get('amount') if bo else None}", "math")
    suite.check("test_kapi_lasers_273_54", bool(bl) and num_close(bl.get("amount"), 273.54, tol=0.006), f"las={bl.get('amount') if bl else None}", "math")
    suite.check("test_kapi_sensors_255_33", bool(bs) and num_close(bs.get("amount"), 255.33, tol=0.006), f"sen={bs.get('amount') if bs else None}", "math")
    items = s1.get("apps", {}).get("googledrive", {}).get("items") or {}
    suite.check("test_drive_14_final_in_optics", (items.get("d_k3_14_fin") or {}).get("parentId") == "f_k3_opt", "ok", "state")
    suite.check("test_drive_19_final_in_lasers", (items.get("d_k3_19_fin") or {}).get("parentId") == "f_k3_las", "ok", "state")
    suite.check("test_drive_29_final_in_sensors", (items.get("d_k3_29_fin") or {}).get("parentId") == "f_k3_sen", "ok", "state")
    suite.check("test_drive_decoys_stay_pending", (items.get("d_k3_14_drf") or {}).get("parentId") == "f_k3_in" and (items.get("d_k2_29_fin") or {}).get("parentId") == "f_k3_in", "decoys intact", "state")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
