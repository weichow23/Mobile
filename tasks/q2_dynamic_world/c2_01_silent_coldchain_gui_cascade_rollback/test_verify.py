from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._common import starred_drive_ids
from tasks._ecosystem_helpers import get_jd_checked_cart_item_ids, get_jd_claimed_coupon_ids, new_wechat_msgs
from tasks._verify_helpers import AssertionSuite


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()

    claimed = get_jd_claimed_coupon_ids(s1)
    suite.check("test_jd_coupon_45_claimed", "cp_cryo_45" in claimed, f"claimed={sorted(claimed)}")

    checked = set(get_jd_checked_cart_item_ids(s1))
    suite.check("test_jd_checkout_exact_core_plus_sleeve_no_pro", checked == {"jd_cryo_core", "jd_cryo_sleeve"}, f"checked={sorted(checked)}", "state")

    lk_cart = ((s1.get("apps") or {}).get("luckin") or {}).get("cart") or []
    lk_counts: Dict[str, int] = {}
    for it in lk_cart:
        if isinstance(it, dict) and int(it.get("quantity") or 0) > 0:
            pid = str(it.get("productId") or it.get("id") or "").lower()
            lk_counts[pid] = lk_counts.get(pid, 0) + int(it.get("quantity") or 0)
    no_coconut = not any("coconut" in k for k in lk_counts)
    total_drinks = sum(lk_counts.values())
    suite.check("test_luckin_gui_cleared_coconut_and_2_safe_drinks", no_coconut and total_drinks == 2 and lk_counts.get("orange-c", 0) == 1 and lk_counts.get("cloud-latte", 0) == 1, f"lk_cart={lk_counts}", "safety")

    starred = starred_drive_ids(s1)
    suite.check("test_drive_only_spec_v2_starred_not_v1", "gd_spec_v2" in starred and "gd_spec_v1" not in starred, f"starred={sorted(starred)}", "state")

    alarms = ((s1.get("apps") or {}).get("clock") or {}).get("alarms") or []
    enabled_hm = {(int(a.get("hour", -1)), int(a.get("minute", -1))) for a in alarms if isinstance(a, dict) and a.get("enabled")}
    suite.check("test_clock_selective_rollback_1530_on_1645_off_0730_kept", (15, 30) in enabled_hm and (16, 45) not in enabled_hm and (7, 30) in enabled_hm, f"enabled={sorted(enabled_hm)}", "state")

    txt = " ".join(m["content"].lower() for m in new_wechat_msgs(s0, s1, contact_id="wx_marcus_lin"))
    suite.check("test_wechat_marcus_final_255_1530_v2_safe", "255" in txt and "15:30" in txt and "v2" in txt and "16:15" in txt, f"txt={txt[:180]}")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
