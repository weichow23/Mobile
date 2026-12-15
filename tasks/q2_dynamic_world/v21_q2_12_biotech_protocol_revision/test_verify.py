from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._v2_helpers import find_dida_task_by_id, find_kapi_bill_by_id, has_fired_wave
from tasks._verify_helpers import AssertionSuite, num_close


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    suite.check("test_both_waves_fired", has_fired_wave(ctx, "w1_hlx5_cap_drop") and has_fired_wave(ctx, "w2_hlx5_folder_shift"), "waves", "state")
    ba = find_kapi_bill_by_id(s1, "b_a")
    bb = find_kapi_bill_by_id(s1, "b_b")
    suite.check("test_kapi_a_exact", bool(ba) and num_close(ba.get("amount"), 285.0, tol=0.01), "a", "math")
    suite.check("test_kapi_b_post_wave1", bool(bb) and num_close(bb.get("amount"), 190.0, tol=0.01), "b", "math")
    td = find_dida_task_by_id(s1, "t_sig")
    subs = " ".join(str(x.get("title", "")) for x in ((td or {}).get("subtasks") or []))
    txt = f"{(td or {}).get('title','')} {(td or {}).get('note','')} {subs}".upper()
    suite.check("test_dida_tag_logged", "CAP-W2-OK" in txt, f"dida={txt!r}", "goal")
    items = s1.get("apps", {}).get("googledrive", {}).get("items") or {}
    suite.check("test_drive_voucher_post_wave2", (items.get("d_vch") or {}).get("parentId") == "f_aud", "vch", "state")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
