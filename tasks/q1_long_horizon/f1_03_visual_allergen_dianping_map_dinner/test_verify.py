from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._multidomain_helpers import get_dianping_favorites, get_dianping_pending_checkout, get_map_nav_prefs
from tasks._verify_helpers import AssertionSuite, bg_records_preserved, find_new_draft, find_new_slack_msg, mail_body_text


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()

    favs = get_dianping_favorites(s1)
    bad = {"dp_lotus_grill", "dp_saffron_court", "dp_harbor_table", "dp_bamboo_pavilion", "dp_bistro_nine"}
    suite.check("test_dianping_favorite_cedar_only", "dp_cedar_bistro" in favs and not any(b in favs for b in bad), f"favs={favs}")

    pc = get_dianping_pending_checkout(s1) or {}
    pc_ok = pc.get("shopId") == "dp_cedar_bistro" and pc.get("dealId") == "deal_cedar_8" and int(pc.get("qty", 0)) == 1
    suite.check("test_dianping_cedar_8guest_voucher_prepared", pc_ok, f"pendingCheckout={pc}")

    nav = get_map_nav_prefs(s1)
    nav_ok = bool(nav.get("avoidTolls")) is True and bool(nav.get("avoidHighways")) is True and bool(nav.get("avoidFerries")) is False
    suite.check("test_map_avoid_tolls_highways_not_ferries", nav_ok, f"nav={nav}")

    draft = find_new_draft(s0, s1, "hospitality@acme.io")
    dtxt = (str(draft.get("subject") or "") + " " + mail_body_text(draft)).replace(",", "").lower() if draft else ""
    draft_ok = (
        bool(draft)
        and "cedar grove" in dtxt
        and "495" in dtxt
        and "59.4" in dtxt
        and "554.4" in dtxt
        and "lotus" in dtxt
        and "saffron" in dtxt
    )
    suite.check("test_hospitality_draft_exact_554_40_and_disqualifications", draft_ok, f"draft={draft is not None}")

    s_msgs = find_new_slack_msg(s0, s1, "c_general")
    suite.check("test_slack_general_554_40_posted", any("cedar grove" in str(m.get("text") or "").lower() and "554.4" in str(m.get("text") or "") for m in s_msgs), f"msgs={len(s_msgs)}")

    ok_bg, msg_bg = bg_records_preserved(s0, s1, "mail", "mails")
    suite.check("test_background_mail_intact", ok_bg, msg_bg, "collateral")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
