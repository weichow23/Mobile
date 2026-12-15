from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._common import new_dida_tasks
from tasks._multidomain_helpers import get_dianping_favorites, get_dianping_pending_checkout
from tasks._verify_helpers import AssertionSuite, bg_records_preserved, find_new_draft, find_new_slack_msg, mail_body_text


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()

    favs = get_dianping_favorites(s1)
    suite.check("test_dianping_favorite_maple_only", "dp_maple_terrace" in favs and "dp_azure_table" not in favs and "dp_crimson_wok" not in favs and "dp_olive_courtyard" not in favs, f"favs={favs}")

    pc = get_dianping_pending_checkout(s1) or {}
    pc_ok = pc.get("shopId") == "dp_maple_terrace" and pc.get("dealId") == "deal_maple_5" and int(pc.get("qty", 0)) == 1
    suite.check("test_dianping_maple_420_voucher_prepared", pc_ok, f"pendingCheckout={pc}")

    didas = new_dida_tasks(s0, s1)
    suite.check("test_dida_maple_reservation_created", any("maple terrace" in (str(t.get("title") or "") + " " + str(t.get("content") or "")).lower() for t in didas), f"didas={[t.get('title') for t in didas]}")

    draft = find_new_draft(s0, s1, "events@acme.io")
    dtxt = (str(draft.get("subject") or "") + " " + mail_body_text(draft)).lower() if draft else ""
    draft_ok = bool(draft) and "maple terrace" in dtxt and "420" in dtxt and "olive" in dtxt and "520" in dtxt and "crimson" in dtxt
    suite.check("test_events_draft_explains_all_3_disqualifications", draft_ok, f"draft={draft is not None}")

    s_msgs = find_new_slack_msg(s0, s1, "c_general")
    suite.check("test_slack_general_maple_420_posted", any("maple terrace" in str(m.get("text") or "").lower() and "420" in str(m.get("text") or "") for m in s_msgs), f"msgs={len(s_msgs)}")

    ok_bg, msg_bg = bg_records_preserved(s0, s1, "mail", "mails")
    suite.check("test_background_mail_intact", ok_bg, msg_bg, "collateral")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
