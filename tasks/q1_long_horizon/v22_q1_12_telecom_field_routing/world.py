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
                "id": "ord_asn4_ok",
                "trainNo": "G412 (ASN4 Active Crew)",
                "fromStation": "Central Hub",
                "toStation": "Cell Tower Alpha South",
                "date": "2026-11-30",

                "departDate": "2026-11-30",
                "departTime": "10:15",
                "arriveTime": "11:45",
                "status": "completed",
                "tickets": [{"passengerName": 'Marcus Cole', "ticketType": "成人票", "seatType": "二等座", "seatNo": "04车 08A号", "price": 240}],
            },
            {
                "id": "ord_asn4_canc",
                "trainNo": "G408 (ASN4 Cancelled)",
                "fromStation": "Central Hub",
                "toStation": "Cell Tower Alpha South",
                "date": "2026-11-30",

                "departDate": "2026-11-30",
                "departTime": "08:30",
                "arriveTime": "10:00",
                "status": "cancelled",
                "tickets": [{"passengerName": 'Marcus Cole', "ticketType": "成人票", "seatType": "二等座", "seatNo": "01车 02A号", "price": 240}],
            },
        ],
    )
    await inject_v2_card_png(
        page,
        filename="asn4_transfer_card.png",
        header="APEX SIGNAL NETWORKS — ASN4 TRANSIT & BRIEFING RULES",
        subheader="Cell Tower Alpha South Station -> Site Office",
        accent_bg="#1e3a5f",
        rows=[
            {"left": "Valid Ticket Filter", "right": "Completed / Paid only", "bold": True},
            {"left": "Mandatory Station-to-Site Buffer", "right": "25 min after arrival", "bold": True},
            {"left": "Briefing Duration", "right": "60 min exact", "bold": True},
        ],
        footer_lines=["Disregard cancelled train orders (G408). Briefing = arrival + 25m for 60m."],
    )
    await inject_note(
        page,
        note_id="n_asn4_buf",
        title="ASN4 Site Briefing Checklist",
        content=(
            "Arrival protocol for Apex Signal Networks (ASN4):\n"
            "1. Use active completed Railway 12306 ticket only.\n"
            "2. Add 25-minute shuttle/security buffer after rail arrival to start ASN4 Cell Tower Alpha Briefing (60 min).\n"
            "3. Record active train number and arrival time on Dida 'ASN4 Station Transfer Check' and in Mail draft 'ASN4 Crew Arrival Summary'."
        ),
    )
    await inject_calendar_events(
        page,
        [
            {"id": "ev_asn4_brief", "title": 'ASN4 Cell Tower Alpha Briefing', "start": "2026-11-30 10:30", "end": "2026-11-30 11:30", "description": "Placeholder — align with active 12306 arrival + buffer"},
        ],
    )
    await inject_dida_tasks(
        page,
        [
            {"id": "t_asn4_xfer", "title": 'ASN4 Station Transfer Check', "note": "Log confirmed trainNo and arrival time", "priority": "high", "dueTs": 1796000400000},
        ],
    )
    await inject_mail_draft(
        page,
        mail_id="d_asn4_sum",
        to_addrs=["ops@apex-signal.test"],
        subject='ASN4 Crew Arrival Summary',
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
