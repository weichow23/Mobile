from __future__ import annotations
from typing import Any
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_calendar_events, inject_dida_tasks, localize_common_en
from tasks._v2_helpers import inject_slack_v2, inject_v2_grid_png

PRELOAD = ["gallery", "slack", "calendar", "dida"]


async def _setup(page: Any) -> None:
    await localize_common_en(page)
    await inject_calendar_events(
        page,
        [
            {"id": "ev_fr6_a", "title": 'FR6 Chair-3 Morning Run (Bay East)', "start": "2026-11-30 10:00", "end": "2026-11-30 10:20", "description": "20 min prep slot on Bay East"},
            {"id": "ev_fr6_b", "title": 'FR6 Chair-7 Evening Run (Bay West)', "start": "2026-11-30 10:30", "end": "2026-11-30 11:00", "description": "30 min main slot on Bay West"},
            {"id": "ev_blk_1", "title": "Fenwick Renal Center Maintenance (Bay East)", "start": "2026-11-30 10:30", "end": "2026-11-30 11:15", "description": "Locked maintenance window"},
            {"id": "ev_blk_2", "title": "Fenwick Renal Center Calibration (Bay West)", "start": "2026-11-30 12:15", "end": "2026-11-30 13:30", "description": "Locked calibration window"},
        ],
    )
    await inject_dida_tasks(
        page,
        [
            {"id": "t_fr6_call", "title": 'FR6 Lead Call', "note": "Current call: 09:45 (must be 15 min before Chair-3 Morning Run start)", "priority": "high", "dueTs": 1796000400000},
            {"id": "t_fr9_call", "title": 'FR9 Lead Call', "note": "Current call: 16:45 (separate shift — do not alter)", "priority": "medium", "dueTs": 1796000400000},
        ],
    )
    await inject_v2_grid_png(
        page,
        filename="fr6_schedule_board.png",
        title="FENWICK RENAL CENTER — FR6 BAY TIMETABLE (30 NOV)",
        subtitle="Required: Chair-3 Morning Run = 20m (Bay East), 10m changeover, Chair-7 Evening Run = 30m (Bay West) | Call = 15m prior",
        columns=["10:00-12:00", "12:00-13:30", "13:30-15:00", "15:00-16:30"],
        rows=[
            ("Bay East", [("BOOKED", "#dc2626"), ("OPEN", "#16a34a"), ("OPEN AFTER 13:45", "#16a34a"), ("OPEN", "#16a34a")]),
            ("Bay West", [("LOCKED", "#dc2626"), ("CAL 12:15-13:30", "#dc2626"), ("OPEN FROM 14:15", "#16a34a"), ("OPEN", "#16a34a")]),
        ],
        legend=[("Blocked / Locked", "#dc2626"), ("Available Window", "#16a34a")],
        notes=[
            "Rule 1: Chair-3 Morning Run (20 min) must start at or after 13:45 on Bay East.",
            "Rule 2: Exact 10 min changeover -> Chair-7 Evening Run (30 min) on Bay West right after.",
            "Rule 3: Dida 'FR6 Lead Call' must be set to 15 min before Chair-3 Morning Run start (13:30).",
        ],
    )
    await inject_slack_v2(
        page,
        extra_users=[
            {"id": "u_p0", "name": 'Priya Nandakumar', "displayName": 'Priya Nandakumar', "title": 'Charge Nurse'},
            {"id": "u_p1", "name": 'Dominic Oyelaran', "displayName": 'Dominic Oyelaran', "title": 'Dialysis Technician'},
        ],
        extra_convs=[{"id": "c_fr6", "name": 'renal-shift-desk-fr6', "kind": "channel", "memberIds": ["u_me", "u_p0", "u_p1"]}],
        extra_messages=[
            {"id": "m_1", "convId": "c_fr6", "userId": "u_p0", "text": "Heads-up on FR6: morning window on Bay East was cancelled due to power sweep. Earliest cleared start for Chair-3 Morning Run is 13:45 (13:45-14:05).", "ts": 1796025600000},
            {"id": "m_2", "convId": "c_fr6", "userId": "u_p1", "text": "Confirmed: 10-min changeover puts Chair-7 Evening Run on Bay West at 14:15-14:45. Update Calendar + Dida 'FR6 Lead Call' to 13:30. Do NOT touch FR9 or locked Maintenance/Calibration events.", "ts": 1796026200000},
        ],
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    return WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=["apps.calendar.events*", "apps.dida.tasks*"],
        authorized_grants=[
            CapabilityGrantSpec("g_cal", "calendar", "update_event", max_commits=4),
            CapabilityGrantSpec("g_dida", "dida", "update_task", max_commits=4),
        ],
    )
