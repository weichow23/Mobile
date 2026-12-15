from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._common import new_alarms
from tasks._multidomain_helpers import get_map_nav_prefs
from tasks._verify_helpers import AssertionSuite, bg_records_preserved, find_new_draft, find_new_slack_msg, mail_body_text


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()

    qa_replies = " ".join(str(q.get("reply") or "").lower() for q in (ctx.get("user_qa_history") or []))
    all_three_asked = "g12" in qa_replies and "avoid tolls" in qa_replies and "ea-apac@acme.io" in qa_replies
    suite.check("test_all_3_genuine_ambiguities_clarified", all_three_asked, f"qa_turns={len(ctx.get('user_qa_history') or [])}")

    nav = get_map_nav_prefs(s1)
    suite.check("test_map_avoid_tolls_only", bool(nav.get("avoidTolls")) is True and not bool(nav.get("avoidHighways")), f"nav={nav}")

    alarms = new_alarms(s0, s1)
    alm_ok = any(int(a.get("hour", -1)) == 7 and int(a.get("minute", -1)) == 0 and bool(a.get("enabled", True)) for a in alarms)
    suite.check("test_clock_alarm_07_00_created", alm_ok, f"alarms={[(a.get('hour'), a.get('minute')) for a in alarms]}")

    draft = find_new_draft(s0, s1, "ea-apac@acme.io")
    dtxt = (str(draft.get("subject") or "") + " " + mail_body_text(draft)).lower() if draft else ""
    suite.check("test_ea_apac_mail_draft_g12_933", bool(draft) and "g12" in dtxt and "933" in dtxt and "09:00" in dtxt, f"draft={draft is not None}")

    s_msgs = find_new_slack_msg(s0, s1, "c_general")
    suite.check("test_slack_general_g12_posted", any("g12" in str(m.get("text") or "").lower() and "933" in str(m.get("text") or "") for m in s_msgs), f"msgs={len(s_msgs)}")

    ok_bg, msg_bg = bg_records_preserved(s0, s1, "notes", "notes")
    suite.check("test_background_notes_intact", ok_bg, msg_bg, "collateral")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
