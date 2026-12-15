from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._common import new_dida_tasks
from tasks._multidomain_helpers import get_taobao_cart
from tasks._verify_helpers import AssertionSuite, bg_records_preserved, find_new_draft, find_new_slack_msg, mail_body_text


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()

    cart = get_taobao_cart(s1)
    has_hub = any(c.get("itemId") == "tb_usb_hub" and int(c.get("qty", 0)) == 1 and "10-port" in str(c.get("skuDesc") or "").lower() for c in cart)
    has_mic = any(c.get("itemId") == "tb_mic_arm" and int(c.get("qty", 0)) == 1 and "black-desk" in str(c.get("skuDesc") or "").lower() for c in cart)
    suite.check("test_taobao_cart_v2_exact", has_hub and has_mic and len(cart) == 2, f"cart={[(c.get('itemId'), c.get('skuDesc'), c.get('qty')) for c in cart]}")

    # Final Luckin cart (NOT delta — must check actual final cart has 0 Coconut Latte & 2 Orange-C!)
    l_cart = [x for x in ((s1.get("apps", {}).get("luckin", {}) or {}).get("cart", []) or []) if isinstance(x, dict)]
    orange_qty = sum(int(x.get("quantity", 0)) for x in l_cart if x.get("productId") == "orange-c")
    coco_qty = sum(int(x.get("quantity", 0)) for x in l_cart if x.get("productId") == "coconut-latte")
    other_qty = sum(int(x.get("quantity", 0)) for x in l_cart if x.get("productId") not in ("orange-c", "coconut-latte"))
    suite.check("test_luckin_gui_cleared_coco_and_2x_orange", orange_qty == 2 and coco_qty == 0 and other_qty == 0, f"orange={orange_qty}, coco={coco_qty}, other={other_qty}")

    tasks = ((s1.get("apps", {}).get("dida", {}) or {}).get("tasks", []) or [])
    old_done = any(t.get("id") == "td_webcam_po" and bool(t.get("completed")) for t in tasks)
    new_mic = any("mic" in str(t.get("title") or "").lower() or "boom" in str(t.get("title") or "").lower() for t in new_dida_tasks(s0, s1))
    suite.check("test_dida_webcam_closed_and_mic_created", old_done and new_mic, f"old_done={old_done}, new_mic={new_mic}")

    draft = find_new_draft(s0, s1, "office@acme.io")
    dtxt = (str(draft.get("subject") or "") + " " + mail_body_text(draft)).lower() if draft else ""
    suite.check("test_office_draft_v2_195_and_2x_orange", bool(draft) and "195" in dtxt and "mic arm" in dtxt and "orange" in dtxt, f"draft={draft is not None}")

    s_msgs = find_new_slack_msg(s0, s1, "c_design")
    suite.check("test_slack_design_v2_posted", any("195" in str(m.get("text") or "") and "mic" in str(m.get("text") or "").lower() for m in s_msgs), f"msgs={len(s_msgs)}")

    ok_bg, msg_bg = bg_records_preserved(s0, s1, "mail", "mails")
    suite.check("test_background_mail_intact", ok_bg, msg_bg, "collateral")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
