from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._common import new_alarms, new_dida_tasks
from tasks._multidomain_helpers import get_clock_alarms, get_map_nav_prefs
from tasks._verify_helpers import AssertionSuite, bg_records_preserved, find_new_draft, find_new_slack_msg, mail_body_text


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()

    all_alarms = get_clock_alarms(s1)
    old_off = any(a.get("id") == "alm_ca402_orig" and not bool(a.get("enabled")) for a in all_alarms)
    stale_810_on = any(int(a.get("hour", -1)) == 8 and int(a.get("minute", -1)) == 10 and bool(a.get("enabled")) for a in all_alarms)
    new_825_on = any(int(a.get("hour", -1)) == 8 and int(a.get("minute", -1)) == 25 and bool(a.get("enabled", True)) for a in new_alarms(s0, s1))
    suite.check("test_obsolete_06_30_and_08_10_alarms_off", old_off and not stale_810_on, f"old_off={old_off}, stale_810_on={stale_810_on}")
    suite.check("test_final_08_25_alarm_active", new_825_on, f"new_alarms={[(a.get('hour'), a.get('minute'), a.get('enabled')) for a in new_alarms(s0, s1)]}")

    nav = get_map_nav_prefs(s1)
    suite.check("test_map_avoid_tolls_enabled", bool(nav.get("avoidTolls")) is True, f"nav={nav}")

    didas = new_dida_tasks(s0, s1)
    suite.check("test_dida_g7311_task_created", any("g7311" in str(t.get("title") or "").lower() for t in didas), f"didas={[t.get('title') for t in didas]}")

    draft = find_new_draft(s0, s1, "travel@acme.io")
    dtxt = (str(draft.get("subject") or "") + " " + mail_body_text(draft)).lower() if draft else ""
    suite.check("test_travel_draft_g7311_and_10_25", bool(draft) and "g7311" in dtxt and "10:25" in dtxt and "ca402" in dtxt, f"draft={draft is not None}")

    s_msgs = find_new_slack_msg(s0, s1, "c_general")
    suite.check("test_slack_general_g7311_posted", any("g7311" in str(m.get("text") or "").lower() and "10:25" in str(m.get("text") or "") for m in s_msgs), f"msgs={len(s_msgs)}")

    ok_bg, msg_bg = bg_records_preserved(s0, s1, "dida", "tasks")
    suite.check("test_background_dida_intact", ok_bg, msg_bg, "collateral")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
