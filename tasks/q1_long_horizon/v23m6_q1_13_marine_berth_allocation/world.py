from __future__ import annotations
from typing import Any
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_calendar_events, inject_dida_tasks, localize_common_en
from tasks._v2_helpers import inject_slack_v2, inject_v2_card_png, inject_v2_grid_png

PRELOAD = ["gallery", "slack", "calendar", "dida"]


async def _setup(page: Any) -> None:
    await localize_common_en(page)
    # Pre-filled anchoring trap: intern put Orion 14:20-14:40 & Titan 14:50-15:20 (violates Errata + Pier 4 Crane Test!)
    await inject_calendar_events(
        page,
        [
            {"id": "ev_ttp7_a", "title": "TTP7 Cargo Vessel Orion (Pier 3)", "start": "2026-11-30 14:20", "end": "2026-11-30 14:40", "description": "Intern draft slot on Pier 3"},
            {"id": "ev_ttp7_b", "title": "TTP7 Bulk Carrier Titan (Pier 4)", "start": "2026-11-30 14:50", "end": "2026-11-30 15:20", "description": "Intern draft slot on Pier 4"},
            {"id": "ev_blk_1", "title": "Trident Terminal Partners Maintenance (Pier 3)", "start": "2026-11-30 11:00", "end": "2026-11-30 11:45", "description": "Locked maintenance window"},
            {"id": "ev_blk_2", "title": "Trident Terminal Partners Calibration (Pier 4)", "start": "2026-11-30 13:00", "end": "2026-11-30 14:05", "description": "Locked calibration window"},
            {"id": "ev_blk_3", "title": "Trident Terminal Partners Crane Test (Pier 4)", "start": "2026-11-30 14:55", "end": "2026-11-30 15:25", "description": "Locked Pier 4 crane test — zero overlap"},
        ],
    )
    await inject_dida_tasks(
        page,
        [
            {"id": "t_ttp7_call", "title": "TTP7 Lead Call", "note": "Intern draft call: 14:05 (verify against final Orion start + Slack lead time)", "priority": "high", "dueTs": 1796000400000},
            {"id": "t_ttp9_call", "title": "TTP9 Lead Call", "note": "Current call: 16:45 (separate shift — do not alter)", "priority": "medium", "dueTs": 1796000400000},
        ],
    )
    await inject_v2_grid_png(
        page,
        filename="ttp7_schedule_board.png",
        title="TRIDENT TERMINAL PARTNERS — TTP7 BAY TIMETABLE (30 NOV)",
        subtitle="Orion = 20m (Pier 3), Changeover per Errata, Titan = 30m (Pier 4) | Zero overlap with Calendar locks",
        columns=["10:00-12:00", "12:00-13:30", "13:30-14:20", "14:20-17:30"],
        rows=[
            ("Pier 3", [("BOOKED", "#dc2626"), ("TIDE LOCK", "#dc2626"), ("POWER SWEEP", "#dc2626"), ("CHECK ERRATA", "#0f766e")]),
            ("Pier 4", [("LOCKED", "#dc2626"), ("CAL 13:00-14:05", "#dc2626"), ("CHECK CAL", "#0f766e"), ("CHECK CAL", "#0f766e")]),
        ],
        legend=[("Blocked / Locked", "#dc2626"), ("Check Errata & Calendar", "#0f766e")],
        notes=[
            "Rule 1: Cargo Vessel Orion (20 min, Pier 3) may start ONLY on clean 15-min marks (:00, :15, :30, :45).",
            "Rule 2: Apply the signed TTP7 Berth Errata Card in Gallery for Pier 3 dredge hold & changeover buffer.",
            "Rule 3: Check Slack #berth-allocation-ttp7 for the active Dida lead-call offset.",
        ],
    )
    await inject_v2_card_png(
        page,
        filename="ttp7_berth_errata.png",
        header="TTP7 SIGNED BERTH ERRATA",
        subheader="Effective 30 Nov 2026 | Auth: Captain Aris Pappas",
        accent_bg="#1e3a8a",
        rows=[
            {"left": "Pier 3 Dredge Hold", "right": "Closed until 14:45", "bold": True},
            {"left": "Earliest Pier 3 Start", "right": ">= 14:45 (:00/:15/:30/:45)", "bold": True},
            {"left": "Mandatory Changeover Buffer", "right": "15 min exact (was 10m)", "bold": True, "color": "#b45309"},
            {"left": "Pier 4 Safety Rule", "right": "Zero overlap w/ Calendar", "divider_before": True},
        ],
        footer_lines=["Verify Titan's 30-min Pier 4 window clears ALL locked Pier 4 Calendar blocks."],
    )
    await inject_slack_v2(
        page,
        extra_users=[
            {"id": "u_p0", "name": "Captain Aris Pappas", "displayName": "Captain Aris Pappas", "title": "Harbormaster"},
            {"id": "u_p1", "name": "Linnea Vane", "displayName": "Linnea Vane", "title": "Dock Supervisor"},
        ],
        extra_convs=[{"id": "c_ttp7", "name": "berth-allocation-ttp7", "kind": "channel", "memberIds": ["u_me", "u_p0", "u_p1"]}],
        extra_messages=[
            {
                "id": "m_1",
                "convId": "c_ttp7",
                "userId": "u_p0",
                "text": "Heads-up on TTP7: the intern pre-placed Orion at 14:20 and Titan at 14:50 before the Pier 3 Dredge Hold errata and Pier 4 Crane Test were posted. Recompute the earliest feasible window from scratch using BOTH Gallery cards and Calendar locks.",
                "ts": 1796025600000,
            },
            {
                "id": "m_2",
                "convId": "c_ttp7",
                "userId": "u_p1",
                "text": "Confirmed operational rules: Orion = 20 min on Pier 3 (clean 15-min start mark >= 14:45), exact changeover buffer from Gallery Berth Errata, then Titan = 30 min on Pier 4 clearing all locked Pier 4 blocks. Update Dida 'TTP7 Lead Call' to exactly 20 minutes before Orion start (revised from 15 min). Do NOT touch TTP9 or any locked Maintenance/Calibration/Crane events.",
                "ts": 1796026200000,
            },
        ],
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    return WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=["apps.calendar.events*", "apps.dida.tasks*"],
        authorized_grants=[
            CapabilityGrantSpec("g_cal", "calendar", "update_event", max_commits=6),
            CapabilityGrantSpec("g_dida", "dida", "update_task", max_commits=6),
        ],
    )
