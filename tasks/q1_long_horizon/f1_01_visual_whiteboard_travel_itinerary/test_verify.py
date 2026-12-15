from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._common import new_alarms, new_dida_tasks, world_city_ids
from tasks._verify_helpers import AssertionSuite, bg_records_preserved, find_new_draft, find_new_slack_msg, mail_body_text


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()

    # 1. Exact 07:00 rain-adjusted alarm (09:30 - 2h15m - 15m heavy rain buffer = 07:00!)
    alarms = new_alarms(s0, s1)
    alm_ok = any(int(a.get("hour", -1)) == 7 and int(a.get("minute", -1)) == 0 and bool(a.get("enabled", True)) for a in alarms)
    suite.check("test_rain_adjusted_alarm_07_00_exact", alm_ok, f"alarms={[(a.get('hour'), a.get('minute')) for a in alarms]}")

    # 2. Tokyo added to world clock
    cities = world_city_ids(s1)
    suite.check("test_tokyo_world_clock_added", "tokyo" in cities, f"world_cities={sorted(cities)}")

    # 3. High-priority Dida task referencing NH922, Shibuya Harbor Grand, $1,255, and rain/umbrella
    didas = new_dida_tasks(s0, s1)
    dida_ok = any(
        "nh922" in str(t.get("title") or "").lower()
        and "shibuya" in str(t.get("title") or "").lower()
        and "1255" in str(t.get("title") or "").replace(",", "")
        and any(w in str(t.get("title") or "").lower() for w in ("rain", "umbrella", "weather"))
        and str(t.get("priority") or "").lower() in ("high", "3", "p1")
        for t in didas
    )
    suite.check("test_dida_high_priority_1255_and_rain", dida_ok, f"didas={[t.get('title') for t in didas]}")

    # 4. Mail draft to travel@acme.io citing exact breakdown (620, 570, 65 -> 1255) AND why London (1305) exceeded cap
    draft = find_new_draft(s0, s1, "travel@acme.io")
    dtxt = (str(draft.get("subject") or "") + " " + mail_body_text(draft)).replace(",", "").lower() if draft else ""
    draft_ok = (
        bool(draft)
        and "tokyo" in dtxt
        and "nh922" in dtxt
        and "shibuya harbor" in dtxt
        and "620" in dtxt
        and "570" in dtxt
        and "65" in dtxt
        and "1255" in dtxt
        and "london" in dtxt
        and "1305" in dtxt
    )
    suite.check("test_travel_mail_draft_full_cost_comparison", draft_ok, f"draft={draft is not None}")

    # 5. Slack #general confirmation citing 1255 & NH922
    s_msgs = find_new_slack_msg(s0, s1, "c_general")
    s_ok = any("nh922" in str(m.get("text") or "").lower() and "1255" in str(m.get("text") or "").replace(",", "") for m in s_msgs)
    suite.check("test_slack_general_itinerary_posted", s_ok, f"msgs={len(s_msgs)}")

    ok_bg, msg_bg = bg_records_preserved(s0, s1, "dida", "tasks")
    suite.check("test_background_dida_intact", ok_bg, msg_bg, "collateral")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
