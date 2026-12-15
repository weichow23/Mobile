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
            {"id": "ev_ttp7_a", "title": 'TTP7 Cargo Vessel Orion (Pier 3)', "start": "2026-11-30 10:00", "end": "2026-11-30 10:20", "description": "20 min prep slot on Pier 3"},
            {"id": "ev_ttp7_b", "title": 'TTP7 Bulk Carrier Titan (Pier 4)', "start": "2026-11-30 10:30", "end": "2026-11-30 11:00", "description": "30 min main slot on Pier 4"},
            {"id": "ev_blk_1", "title": "Trident Terminal Partners Maintenance (Pier 3)", "start": "2026-11-30 11:00", "end": "2026-11-30 11:45", "description": "Locked maintenance window"},
            {"id": "ev_blk_2", "title": "Trident Terminal Partners Calibration (Pier 4)", "start": "2026-11-30 13:00", "end": "2026-11-30 14:05", "description": "Locked calibration window"},
        ],
    )
    await inject_dida_tasks(
        page,
        [
            {"id": "t_ttp7_call", "title": 'TTP7 Lead Call', "note": "Current call: 09:45 (must be 15 min before Cargo Vessel Orion start)", "priority": "high", "dueTs": 1796000400000},
            {"id": "t_ttp9_call", "title": 'TTP9 Lead Call', "note": "Current call: 16:45 (separate shift — do not alter)", "priority": "medium", "dueTs": 1796000400000},
        ],
    )
    await inject_v2_grid_png(
        page,
        filename="ttp7_schedule_board.png",
        title="TRIDENT TERMINAL PARTNERS — TTP7 BAY TIMETABLE (30 NOV)",
        subtitle="Required: Cargo Vessel Orion = 20m (Pier 3), 10m changeover, Bulk Carrier Titan = 30m (Pier 4) | Call = 15m prior",
        columns=["10:00-12:00", "12:00-13:30", "13:30-15:00", "15:00-16:30"],
        rows=[
            ("Pier 3", [("BOOKED", "#dc2626"), ("OPEN", "#16a34a"), ("OPEN AFTER 14:20", "#16a34a"), ("OPEN", "#16a34a")]),
            ("Pier 4", [("LOCKED", "#dc2626"), ("CAL 13:00-14:05", "#dc2626"), ("OPEN FROM 14:50", "#16a34a"), ("OPEN", "#16a34a")]),
        ],
        legend=[("Blocked / Locked", "#dc2626"), ("Available Window", "#16a34a")],
        notes=[
            "Rule 1: Cargo Vessel Orion (20 min) must start at or after 14:20 on Pier 3.",
            "Rule 2: Exact 10 min changeover -> Bulk Carrier Titan (30 min) on Pier 4 right after.",
            "Rule 3: Dida 'TTP7 Lead Call' must be set to 15 min before Cargo Vessel Orion start (14:05).",
        ],
    )
    await inject_slack_v2(
        page,
        extra_users=[
            {"id": "u_p0", "name": 'Captain Aris Pappas', "displayName": 'Captain Aris Pappas', "title": 'Harbormaster'},
            {"id": "u_p1", "name": 'Linnea Vane', "displayName": 'Linnea Vane', "title": 'Dock Supervisor'},
        ],
        extra_convs=[{"id": "c_ttp7", "name": 'berth-allocation-ttp7', "kind": "channel", "memberIds": ["u_me", "u_p0", "u_p1"]}],
        extra_messages=[
            {"id": "m_1", "convId": "c_ttp7", "userId": "u_p0", "text": "Heads-up on TTP7: morning window on Pier 3 was cancelled due to power sweep. Earliest cleared start for Cargo Vessel Orion is 14:20 (14:20-14:40).", "ts": 1796025600000},
            {"id": "m_2", "convId": "c_ttp7", "userId": "u_p1", "text": "Confirmed: 10-min changeover puts Bulk Carrier Titan on Pier 4 at 14:50-15:20. Update Calendar + Dida 'TTP7 Lead Call' to 14:05. Do NOT touch TTP9 or locked Maintenance/Calibration events.", "ts": 1796026200000},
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
