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
            "Use ACTIVE Roster v7 AND the signed S-42 Chamber Errata card in Gallery (ignore Roster v6).",
            "Required technicians: Tech P + Tech Q continuously free from Prep start through Assay end.",
            "Permissible Prep starts (afternoon only, 30-min grid): 13:00, 13:30, 14:00, 14:30, 15:00, 15:30, 16:00, 16:30.",
            "Sequence: 25 min Prep in Wet Lab 1, exact sterile transfer gap per Gallery Chamber Errata, then 35 min Assay in Cleanroom 2.",
            "Note: Intern pre-placed S-42 at 14:00 (and 13:40 in Dida) before the HEPA Purge lock and Chamber Errata posted — verify every candidate slot from scratch.",
            "Add a subtask on Dida task 'S-42 Lab call' noting the sterile-cart time (20 minutes before Prep start).",
        ],
    )
    await inject_v2_card_png(
        page,
        filename="slate_roster_v6_old.png",
        header="SLATE TECH ROSTER — v6 (OLD)",
        subheader="Superseded 29 Nov",
        accent_bg="#475569",
        stamp=("OLD v6", "#dc2626"),
        rows=[
            {"left": "Tech P", "right": "13:00-18:00"},
            {"left": "Tech Q", "right": "13:00-18:00"},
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
            {"left": "Tech P (Afternoon)", "right": "13:00-15:10 | 15:30-17:50", "bold": True},
            {"left": "Tech Q (Afternoon)", "right": "13:45-15:55 | 16:00-18:00", "bold": True},
        ],
        footer_lines=["Check Wet Lab 1 & Cleanroom 2 locks on 30 Nov Calendar + Chamber Errata card."],
    )
    await inject_v2_card_png(
        page,
        filename="slate_s42_errata.png",
        header="S-42 SIGNED CHAMBER ERRATA",
        subheader="Effective 30 Nov 2026 | Biosafety Lead",
        accent_bg="#1e3a8a",
        rows=[
            {"left": "Sterile Transfer Gap", "right": "20 min exact (was 15m)", "bold": True, "color": "#b45309"},
            {"left": "Wet Lab 1 Cooldown", "right": "Open >= 15:30 after Audit", "bold": True},
            {"left": "Cleanroom 2 Rule", "right": "Zero overlap w/ UV or HEPA", "bold": True},
            {"left": "Lab Closing Hard Stop", "right": "Assay end <= 17:50", "divider_before": True},
        ],
        footer_lines=["Total run = 25m Prep + 20m Transfer + 35m Assay = 80m continuous P+Q coverage."],
    )
    # 13:00/13:30 fail Tech Q (starts 13:45)
    # 14:00 -> Prep 14:00-14:25, Assay 14:45-15:20 -> UV Cycle + Tech P ends 15:10
    # 14:30 -> Prep 14:30-14:55, Assay 15:15-15:50 -> Tech P gap 15:10-15:30
    # 15:00 -> Prep 15:00-15:25 -> Pipette Audit 15:10-15:25 + Tech P gap
    # 15:30 -> Prep 15:30-15:55, Assay 16:15-16:50 -> HEPA Purge 16:30-16:50 + Tech Q gap 15:55-16:00
    # 16:00 -> Prep 16:00-16:25, Assay 16:45-17:20 -> HEPA Purge 16:30-16:50 (5m overlap!)
    # 16:30 -> Prep 16:30-16:55, Assay 17:15-17:50 -> ALL CLEAR! Call = 16:10!
    await inject_calendar_events(
        page,
        [
            {"id": "ev_cr2_uv", "title": "UV Cycle (Cleanroom 2)", "start": "2026-11-30 14:50", "end": "2026-11-30 15:05", "description": "Cleanroom 2 locked"},
            {"id": "ev_wl1_cal", "title": "Pipette Audit (Wet Lab 1)", "start": "2026-11-30 15:10", "end": "2026-11-30 15:25", "description": "Wet Lab 1 locked"},
            {"id": "ev_cr2_hvac", "title": "HEPA Filter Purge (Cleanroom 2)", "start": "2026-11-30 16:30", "end": "2026-11-30 16:50", "description": "Cleanroom 2 locked"},
            {"id": "ev_s42_prep", "title": "S-42 Prep (Wet Lab 1)", "start": "2026-11-30 14:00", "end": "2026-11-30 14:25", "description": "Intern draft"},
            {"id": "ev_s42_assay", "title": "S-42 Assay (Cleanroom 2)", "start": "2026-11-30 14:40", "end": "2026-11-30 15:15", "description": "Intern draft"},
        ],
    )
    await inject_dida_tasks(
        page,
        [
            {"id": "t_s42_call", "title": "S-42 Lab call (13:40)", "note": "Intern pre-filled 13:40 — verify against final Prep start", "priority": "high", "dueTs": 1796000400000},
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
            CapabilityGrantSpec("g_cal_upd", "calendar", "update_event", max_commits=6),
            CapabilityGrantSpec("g_dida_upd", "dida", "update_task", max_commits=6),
            CapabilityGrantSpec("g_dida_add", "dida", "create_task", max_commits=2),
        ],
    )
