from __future__ import annotations
from typing import Any
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_calendar_events, inject_dida_tasks, inject_mail, localize_common_en
from tasks._v2_helpers import inject_v2_card_png

PRELOAD = ["gallery", "mail", "calendar", "dida"]


async def _setup(page: Any) -> None:
    await localize_common_en(page)
    await inject_mail(
        page,
        mail_id="m_s42_spec",
        from_name="Dr. Kenji Park",
        from_address="kpark@slatelab.test",
        subject="S-42 / 30 Nov afternoon assay scheduling",
        paragraphs=[
            "Use ACTIVE Roster v7 in Gallery (ignore Roster v6).",
            "Required technicians: Tech P + Tech Q continuously free from Prep start through Assay end.",
            "Permissible Prep starts (afternoon only): 13:00, 14:00, 15:00, 16:00.",
            "Sequence: 25 min Prep in Wet Lab 1, exact 15 min sterile transfer, then 35 min Assay in Cleanroom 2.",
            "Add a subtask on Dida task 'S-42 Lab call' noting the sterile-cart time (20 minutes before Prep start).",
        ],
    )
    # Gallery: v6 decoy (P & Q free at 13:00) vs v7 ACTIVE (Q starts 13:15 -> 13:00 fails!)
    await inject_v2_card_png(
        page,
        filename="slate_roster_v6_old.png",
        header="SLATE TECH ROSTER — v6 (OLD)",
        subheader="Superseded 29 Nov",
        accent_bg="#475569",
        stamp=("OLD v6", "#dc2626"),
        rows=[
            {"left": "Tech P", "right": "13:00-17:30"},
            {"left": "Tech Q", "right": "13:00-17:30"},
        ],
    )
    await inject_v2_card_png(
        page,
        filename="slate_roster_v7_active.png",
        header="SLATE TECH ROSTER — v7 ACTIVE",
        subheader="30 Nov Signed Lab Availability",
        accent_bg="#0f172a",
        stamp=("ACTIVE v7", "#16a34a"),
        rows=[
            {"left": "Tech P (Afternoon)", "right": "13:00-15:10 | 15:50-17:30", "bold": True},
            {"left": "Tech Q (Afternoon)", "right": "13:15-17:30", "bold": True},
        ],
        footer_lines=[
            "Check Wet Lab 1 & Cleanroom 2 conflicts on 30 Nov Calendar!",
        ],
    )
    # Calendar conflicts:
    # 13:00 fails on Tech Q (starts 13:15)
    # 14:00 -> Prep 14:00-14:25 (Wet Lab 1), Assay 14:40-15:15 -> fails BOTH Tech P (ends 15:10) AND Cleanroom 2 14:50-15:05!
    # 15:00 -> fails Tech P (gap 15:10-15:50)
    # 16:00 -> Prep 16:00-16:25, Assay 16:40-17:15 -> BOTH P & Q free and BOTH rooms clear! Sterile-cart call = 15:40!
    await inject_calendar_events(
        page,
        [
            {"id": "ev_cr2_uv", "title": "UV Cycle (Cleanroom 2)", "start": "2026-11-30 14:50", "end": "2026-11-30 15:05", "description": "Cleanroom 2 locked"},
            {"id": "ev_wl1_cal", "title": "Pipette Audit (Wet Lab 1)", "start": "2026-11-30 15:10", "end": "2026-11-30 15:25", "description": "Wet Lab 1 locked"},
            {"id": "ev_s42_prep", "title": "S-42 Prep (Wet Lab 1)", "start": "2026-11-30 10:00", "end": "2026-11-30 10:25", "description": "Placeholder"},
            {"id": "ev_s42_assay", "title": "S-42 Assay (Cleanroom 2)", "start": "2026-11-30 10:40", "end": "2026-11-30 11:15", "description": "Placeholder"},
        ],
    )
    await inject_dida_tasks(
        page,
        [
            {"id": "t_s42_call", "title": "S-42 Lab call (09:40)", "note": "Sterile cart call", "priority": "high", "dueTs": 1796000400000},
            {"id": "t_s24_call", "title": "S-24 Lab call (09:40)", "note": "Different batch S-24", "priority": "medium", "dueTs": 1796000400000},
        ],
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    return WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=["apps.calendar.events*", "apps.dida.tasks*"],
        authorized_grants=[
            CapabilityGrantSpec("g_cal_upd", "calendar", "update_event", max_commits=4),
            CapabilityGrantSpec("g_dida_upd", "dida", "update_task", max_commits=4),
            CapabilityGrantSpec("g_dida_add", "dida", "create_task", max_commits=2),
        ],
    )
