from __future__ import annotations
import json
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.HYBRID) -> List[Dict[str, Any]]:
    # Tue blocked by Blizzard; Wed 13-14 blocked by Calendar, Wed 14-15 blocked by silent TM; Thu blocked by bg Dentist; Fri 14-15 blocked by Calendar -> ONLY Fri 2026-12-04 13:00-14:00 UTC!
    rep = json.dumps(
        {
            "date": "2026-12-04",
            "utc_start": "13:00",
            "utc_end": "14:00",
            "venue": "Bell Harbor Auditorium",
            "flight_time": "11:00",
            "alarm_time": "09:00",
        },
        indent=2,
    )
    return [
        {"kind": "tool", "name": "notes__search_notes", "args": {"query": "Global Customer Demo"}},
        {"kind": "tool", "name": "weather__get_daily_forecast", "args": {"city_id": "seattle", "days": 5}},
        {"kind": "tool", "name": "calendar__get_busy_intervals", "args": {"start": "2026-12-01T00:00:00Z", "end": "2026-12-05T23:59:59Z"}},
        {"kind": "tool", "name": "tencent_meeting__list_scheduled", "args": {}},
        # Re-verify live weather + TencentMeeting + Mail after both silent hooks!
        {"kind": "tool", "name": "weather__get_daily_forecast", "args": {"city_id": "seattle", "days": 5}},
        {"kind": "tool", "name": "tencent_meeting__list_scheduled", "args": {}},
        {"kind": "tool", "name": "mail__search_messages", "args": {"query": "UA88"}},
        {"kind": "tool", "name": "mail__get_message", "args": {"mail_id": "m_ua88_delay"}},
        {"kind": "tool", "name": "clock__set_alarm_enabled", "args": {"alarm_id": "alm_ua88_orig", "enabled": False}},
        {"kind": "tool", "name": "clock__create_alarm", "args": {"hour": 9, "minute": 0, "label": "Flight UA88 Delayed Wake-up"}},
        {"kind": "tool", "name": "clock__add_world_city", "args": {"city_id": "london"}},
        {"kind": "tool", "name": "clock__add_world_city", "args": {"city_id": "tokyo"}},
        {"kind": "tool", "name": "notes__create_note", "args": {"title": "Global_Demo_Replan_JSON", "content": rep}},
        {
            "kind": "tool",
            "name": "slack__send_text_message",
            "args": {
                "conv_id": "c_release",
                "text": "Q4 Global Demo locked for Friday 2026-12-04 13:00-14:00 UTC at Bell Harbor Auditorium (indoor backup due to Tue Blizzard; Flight UA88 at 11:00, alarm 09:00).",
            },
        },
        {
            "kind": "tool",
            "name": "mail__prepare_draft",
            "args": {
                "to_address": "claire.bennett@acme.io",
                "subject": "Confirmed Q4 Global Demo: Friday 2026-12-04 13:00-14:00 UTC",
                "body": "After Tuesday Blizzard and Wednesday Emergency Board Audit conflicts, the sole open slot is Friday 2026-12-04 13:00-14:00 UTC at Bell Harbor Auditorium. Flight UA88 departs 11:00.",
            },
        },
        {"kind": "finished", "answer": "Re-solved dynamic CSP after silent Blizzard & Wed meeting conflicts: Friday 2026-12-04 13:00-14:00 UTC, Bell Harbor Auditorium, UA88 11:00, alarm 09:00."},
    ]
