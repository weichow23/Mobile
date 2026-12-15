from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._common import new_dida_tasks
from tasks._multidomain_helpers import get_taobao_cart
from tasks._verify_helpers import AssertionSuite, bg_records_preserved, find_new_draft, find_new_slack_msg, mail_body_text


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    cart = get_taobao_cart(s1)

    has_torque = any(c.get("itemId") == "tb_torque_driver" and int(c.get("qty", 0)) == 2 and "pro-kit" in str(c.get("skuDesc") or "").lower() for c in cart)
    has_esd = any(c.get("itemId") == "tb_esd_strap" and int(c.get("qty", 0)) == 4 and "5-pack" in str(c.get("skuDesc") or "").lower() for c in cart)
    has_probe = any(c.get("itemId") == "tb_logic_probe" and int(c.get("qty", 0)) == 1 and "gold-pin" in str(c.get("skuDesc") or "").lower() for c in cart)
    no_bad = len(cart) == 3 and not any(c.get("itemId") in ("tb_thermal_mat", "tb_power_cord") for c in cart)
    suite.check("test_taobao_cart_3_approved_skus_exact", has_torque and has_esd and has_probe, f"cart={[(c.get('itemId'), c.get('skuDesc'), c.get('qty')) for c in cart]}")
    suite.check("test_taobao_cart_excludes_void_and_dropped", no_bad, f"cart_len={len(cart)}")

    draft = find_new_draft(s0, s1, "procurement@acme.io")
    dtxt = (str(draft.get("subject") or "") + " " + mail_body_text(draft)).replace(",", "").lower() if draft else ""
    draft_ok = bool(draft) and "550" in dtxt and "100" in dtxt and "450" in dtxt and "36" in dtxt and "486" in dtxt
    suite.check("test_procurement_draft_post_coupon_tax_486_exact", draft_ok, f"draft={draft is not None}")

    didas = new_dida_tasks(s0, s1)
    suite.check("test_dida_checkout_task_486", any("486" in str(t.get("title") or "") for t in didas), f"didas={[t.get('title') for t in didas]}")

    s_msgs = find_new_slack_msg(s0, s1, "c_design")
    suite.check("test_slack_design_486_posted", any("486" in str(m.get("text") or "") and "power cord" in str(m.get("text") or "").lower() for m in s_msgs), f"msgs={len(s_msgs)}")

    ok_bg, msg_bg = bg_records_preserved(s0, s1, "dida", "tasks")
    suite.check("test_background_dida_intact", ok_bg, msg_bg, "collateral")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
