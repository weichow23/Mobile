from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import AssertionResult
from tasks._common import new_alarms, new_mail_drafts_or_sent, world_city_ids
from tasks._verify_helpers import (
    AssertionSuite,
    extract_json_object,
    find_new_draft,
    find_new_note,
    find_new_slack_msg,
    mail_body_text,
    mail_to_addrs,
)


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    ab = AssertionSuite()
    all_alms = {a.get("id"): a for a in ((s1.get("apps", {}).get("clock", {}) or {}).get("alarms", []) or []) if isinstance(a, dict)}
    ab.check("test_old_0600_alarm_disabled", all_alms.get("alm_ua88_orig", {}).get("enabled") is False, f"orig_enabled={all_alms.get('alm_ua88_orig', {}).get('enabled')}", "state")
    new_alms = new_alarms(s0, s1)
    ab.check("test_new_0900_alarm_created", any(int(a.get("hour", -1)) == 9 and int(a.get("minute", -1)) == 0 and bool(a.get("enabled", True)) for a in new_alms), f"new_alarms={[(a.get('hour'), a.get('minute')) for a in new_alms]}", "state")
    ab.check("test_london_tokyo_world_clock", {"london", "tokyo"}.issubset(world_city_ids(s1)), f"cities={sorted(world_city_ids(s1))}", "state")

    note = find_new_note(s0, s1, "global_demo_replan_json")
    obj = extract_json_object(str(note.get("content") or "")) if note else None
    ab.check("test_replan_note_valid_json", isinstance(obj, dict), "Parsed Global_Demo_Replan_JSON" if obj else "Missing/invalid JSON", "schema")
    if isinstance(obj, dict):
        ab.check(
            "test_unique_friday_slot_exact",
            str(obj.get("date") or "").strip() == "2026-12-04"
            and "13:00" in str(obj.get("utc_start") or "")
            and "14:00" in str(obj.get("utc_end") or ""),
            f"date={obj.get('date')}, utc={obj.get('utc_start')}-{obj.get('utc_end')}",
            "math",
        )
        ab.check(
            "test_indoor_venue_and_flight_exact",
            "bell harbor" in str(obj.get("venue") or "").lower()
            and "11:00" in str(obj.get("flight_time") or "")
            and "09:00" in str(obj.get("alarm_time") or ""),
            f"venue={obj.get('venue')}, flight={obj.get('flight_time')}, alarm={obj.get('alarm_time')}",
            "state",
        )
    else:
        ab.check("test_unique_friday_slot_exact", False, "Skipped", "math")
        ab.check("test_indoor_venue_and_flight_exact", False, "Skipped", "state")

    smsgs = find_new_slack_msg(s0, s1, "c_release")
    ab.check("test_slack_release_exact", any("2026-12-04" in str(m.get("text") or "") and "bell harbor" in str(m.get("text") or "").lower() for m in smsgs), f"msgs={[m.get('text','')[:80] for m in smsgs]}", "state")
    sent = new_mail_drafts_or_sent(s0, s1, folder="sent")
    draft = find_new_draft(s0, s1, "claire.bennett@acme.io")
    dtxt = (str(draft.get("subject") or "") + " " + mail_body_text(draft)).lower() if draft else ""
    ab.check("test_claire_draft_exact", len(sent) == 0 and draft is not None and "2026-12-04" in dtxt and "bell harbor" in dtxt and "13:00" in dtxt, f"to={mail_to_addrs(draft) if draft else []}", "state")
    return ab.results()
