from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._v2_helpers import find_dida_task_by_id, find_kapi_bill_by_id, has_fired_wave
from tasks._verify_helpers import AssertionSuite, num_close


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    suite.check("test_both_waves_fired", has_fired_wave(ctx, "w1_hlx5_cap_drop") and has_fired_wave(ctx, "w2_hlx5_retro_rebalance_m2"), "waves latched", "state")
    ba = find_kapi_bill_by_id(s1, "b_a")
    bb = find_kapi_bill_by_id(s1, "b_b")
    suite.check("test_kapi_bill_a_retro_260", bool(ba) and num_close(ba.get("amount"), 260.0, tol=0.05), f"a={ba.get('amount') if ba else None}", "math")
    suite.check("test_kapi_bill_b_revised_190", bool(bb) and num_close(bb.get("amount"), 190.0, tol=0.05), f"b={bb.get('amount') if bb else None}", "math")
    td = find_dida_task_by_id(s1, "t_sig")
    subs = " ".join(str(x.get("title", "")) for x in ((td or {}).get("subtasks") or []))
    txt = f"{(td or {}).get('title','')} {(td or {}).get('note','')} {subs}".upper()
    suite.check("test_dida_live_tag_cap_w3_final", "CAP-W3-FINAL" in txt, f"txt={txt!r}", "goal")
    items = s1.get("apps", {}).get("googledrive", {}).get("items") or {}
    suite.check("test_drive_voucher_revised_audit", (items.get("d_vch") or {}).get("parentId") == "f_aud", f"parent={(items.get('d_vch') or {}).get('parentId')}", "state")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
