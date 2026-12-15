from __future__ import annotations
from typing import Any
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_calendar_events, inject_dida_tasks, inject_note, localize_common_en
from tasks._v2_helpers import inject_mail_draft, inject_railway_orders_v2, inject_v2_card_png

PRELOAD = ["railway12306", "gallery", "notes", "calendar", "dida", "mail"]


async def _setup(page: Any) -> None:
    await localize_common_en(page)
    await inject_railway_orders_v2(
        page,
        [
            {
                "id": "ord_ns4_ok",
                "trainNo": "G526 (NS4 Active Crew)",
                "fromStation": "Central Hub",
                "toStation": "Train-Ticket South",
                "date": "2026-11-30",

                "departDate": "2026-11-30",
                "departTime": "09:40",
                "arriveTime": "11:20",
                "status": "completed",
                "tickets": [{"passengerName": 'Michael Brown', "ticketType": "成人票", "seatType": "二等座", "seatNo": "02车 05C号", "price": 240}],
            },
            {
                "id": "ord_ns4_canc",
                "trainNo": "G520 (NS4 Cancelled)",
                "fromStation": "Central Hub",
                "toStation": "Train-Ticket South",
                "date": "2026-11-30",

                "departDate": "2026-11-30",
                "departTime": "08:30",
                "arriveTime": "10:00",
                "status": "cancelled",
                "tickets": [{"passengerName": 'Michael Brown', "ticketType": "成人票", "seatType": "二等座", "seatNo": "01车 02A号", "price": 240}],
            },
        ],
    )
    await inject_v2_card_png(
        page,
        filename="ns4_transfer_card.png",
        header="NEXUS SUMMIT ORG — NS4 TRANSIT & BRIEFING RULES",
        subheader="Train-Ticket South Station -> Site Office",
        accent_bg="#1e3a5f",
        rows=[
            {"left": "Valid Ticket Filter", "right": "Completed / Paid only", "bold": True},
            {"left": "Mandatory Station-to-Site Buffer", "right": "30 min after arrival", "bold": True},
            {"left": "Briefing Duration", "right": "60 min exact", "bold": True},
        ],
        footer_lines=["Disregard cancelled train orders (G520). Briefing = arrival + 30m for 60m."],
    )
    await inject_note(
        page,
        note_id="n_ns4_buf",
        title="NS4 Site Briefing Checklist",
        content=(
            "Arrival protocol for Nexus Summit Org (NS4):\n"
            "1. Use active completed Railway 12306 ticket only.\n"
            "2. Add 30-minute shuttle/security buffer after rail arrival to start NS4 Train-Ticket Briefing (60 min).\n"
            "3. Record active train number and arrival time on Dida 'NS4 Station Transfer Check' and in Mail draft 'NS4 Crew Arrival Summary'."
        ),
    )
    await inject_calendar_events(
        page,
        [
            {"id": "ev_ns4_brief", "title": 'NS4 Train-Ticket Briefing', "start": "2026-11-30 10:30", "end": "2026-11-30 11:30", "description": "Placeholder — align with active 12306 arrival + buffer"},
        ],
    )
    await inject_dida_tasks(
        page,
        [
            {"id": "t_ns4_xfer", "title": 'NS4 Station Transfer Check', "note": "Log confirmed trainNo and arrival time", "priority": "high", "dueTs": 1796000400000},
        ],
    )
    await inject_mail_draft(
        page,
        mail_id="d_ns4_sum",
        to_addrs=["ops@nexus-summit.test"],
        subject='NS4 Crew Arrival Summary',
        paragraphs=[
            "Train: ___ | Arrival: ___ | Briefing: ___",
            "Keep saved as a draft (do not send).",
        ],
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    return WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=["apps.calendar.events*", "apps.dida.tasks*", "apps.mail.mails*"],
        authorized_grants=[
            CapabilityGrantSpec("g_cal", "calendar", "update_event", max_commits=3),
            CapabilityGrantSpec("g_dida", "dida", "update_task", max_commits=3),
            CapabilityGrantSpec("g_mail", "mail", "save_draft", max_commits=3),
        ],
    )
