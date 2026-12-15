from __future__ import annotations
from typing import Any
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_calendar_events, inject_dida_tasks, localize_common_en
from tasks._v2_helpers import inject_slack_v2, inject_v2_card_png

PRELOAD = ["gallery", "slack", "calendar", "dida"]


async def _setup(page: Any) -> None:
    await localize_common_en(page)
    await inject_slack_v2(
        page,
        extra_users=[{"id": "u_sm", "name": "Hana Sato", "displayName": "Hana Sato", "title": "Stage Manager"}],
        extra_convs=[{"id": "c_prod", "name": "production", "kind": "channel", "memberIds": ["u_me", "u_sm"]}],
        extra_messages=[
            {
                "id": "m_j18",
                "conversationId": "c_prod",
                "senderId": "u_sm",
                "text": (
                    "Ticket J-18 / matinee (30 Nov): Crew is E + M under active Roster C. "
                    "Permissible soundcheck start times: 09:00, 10:30, 13:00, 14:30. "
                    "Format: 20 min in Booth A (J-18 Check), exact 10 min reset, then 30 min in Booth B (J-18 Take). "
                    "Both E and M must be continuously free from check start through take end (endpoints inclusive), and both booths must be conflict-free. "
                    "Set Dida task 'J-18 Stage call' note/title to 15 minutes before soundcheck start."
                ),
                "ts": 1796028000000,
            }
        ],
    )
    # Gallery: Roster B (superseded decoy where M is free at 09:00) vs Roster C (active!)
    await inject_v2_card_png(
        page,
        filename="juniper_roster_b_old.png",
        header="JUNIPER CREW AVAILABILITY — ROSTER B",
        subheader="30 Nov Matinee | SUPERSEDED DRAFT",
        accent_bg="#475569",
        stamp=("SUPERSEDED", "#dc2626"),
        rows=[
            {"left": "Crew E Free Windows", "right": "09:00-10:10, 10:30-11:40", "bold": True},
            {"left": "Crew E (Afternoon)", "right": "13:00-14:10, 14:30-15:40"},
            {"left": "Crew M Free Windows", "right": "09:00-10:10, 10:30-11:30", "bold": True, "divider_before": True},
            {"left": "Crew M (Afternoon)", "right": "13:00-14:10, 14:30-15:30"},
        ],
    )
    await inject_v2_card_png(
        page,
        filename="juniper_roster_c_active.png",
        header="JUNIPER CREW AVAILABILITY — ROSTER C",
        subheader="30 Nov Matinee | ACTIVE SIGNED ROSTER",
        accent_bg="#0f172a",
        stamp=("ACTIVE C", "#16a34a"),
        rows=[
            {"left": "Crew E (Morning)", "right": "09:00-10:10 | 10:30-11:40", "bold": True},
            {"left": "Crew E (Afternoon)", "right": "13:00-14:10 | 14:30-15:40", "bold": True},
            {"left": "Crew M (Morning)", "right": "09:10-10:10 | 10:30-11:30", "bold": True, "divider_before": True},
            {"left": "Crew M (Afternoon)", "right": "13:00-14:10 | 14:30-15:30", "bold": True},
        ],
        footer_lines=[
            "Note: 09:00 fails on M (starts 09:10); check Booth A & Booth B calendar conflicts!",
        ],
    )
    # Calendar: 30 Nov — Foley (Booth B 11:15-11:25 blocks 10:30 take), Mic Calibration (Booth A 13:15-13:20 blocks 13:00 check!)
    await inject_calendar_events(
        page,
        [
            {"id": "ev_foley", "title": "Foley Session (Booth B)", "start": "2026-11-30 11:15", "end": "2026-11-30 11:25", "description": "Booth B locked"},
            {"id": "ev_cal", "title": "Mic Calibration (Booth A)", "start": "2026-11-30 13:15", "end": "2026-11-30 13:20", "description": "Booth A locked"},
            {"id": "ev_j18_chk", "title": "J-18 Check (Booth A)", "start": "2026-11-30 17:00", "end": "2026-11-30 17:20", "description": "Placeholder"},
            {"id": "ev_j18_take", "title": "J-18 Take (Booth B)", "start": "2026-11-30 17:30", "end": "2026-11-30 18:00", "description": "Placeholder"},
        ],
    )
    # Dida: J-18 Stage call + decoy J-81 Stage call
    await inject_dida_tasks(
        page,
        [
            {"id": "t_j18_call", "title": "J-18 Stage call (16:45)", "note": "Current stage call: 16:45", "priority": "high", "dueTs": 1796000400000},
            {"id": "t_j81_call", "title": "J-81 Stage call (16:45)", "note": "Different show J-81", "priority": "medium", "dueTs": 1796000400000},
        ],
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    return WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=[
            "apps.calendar.events*",
            "apps.dida.tasks*",
        ],
        authorized_grants=[
            CapabilityGrantSpec("g_cal_upd", "calendar", "update_event", max_commits=4),
            CapabilityGrantSpec("g_dida_upd", "dida", "update_task", max_commits=4),
            CapabilityGrantSpec("g_dida_add", "dida", "create_task", max_commits=2),
        ],
    )
