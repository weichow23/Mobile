from __future__ import annotations
from typing import Any
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_dida_tasks, inject_mail, localize_common_en
from tasks._ecosystem_helpers import inject_cainiao_data
from tasks._v2_helpers import inject_slack_v2, inject_drive_clean, inject_v2_card_png

PRELOAD = ["gallery", "mail", "slack", "cainiao", "googledrive", "dida"]


async def _setup(page: Any) -> None:
    await localize_common_en(page)
    await inject_mail(
        page,
        mail_id="m_alder_closeout",
        from_name="Receiving Lead",
        from_address="receiving@alder.test",
        subject="Alder / 30 Nov receiving closeout",
        paragraphs=[
            "Use signed board H4 in Gallery (ignore superseded board H3). Also check #warehouse-ops in Slack for any same-day bay outage or weight overrides.",
            "Seal Key: DOUBLE-RING = Released; OPEN-RING = Held (leave held packets in Alder_Intake and leave their Dida tasks open unless overridden).",
            "Default Bay Key: SQUARE = Alder_West; TRIANGLE = Alder_East.",
        ],
    )
    # Slack exception override: (1) Alder_West power outage after 15:15 -> reroute SQUARE packets with time >= 15:15 to Alder_Overflow!
    # (2) Held packets on H4 are conditionally RELEASED into their normal bay ONLY if their parcel weight in Cainiao is strictly < 12 kg!
    # Result:
    #   AL17/02 (DOUBLE-RING, SQUARE, 15:20 >= 15:15) -> Alder_Overflow + complete Dida!
    #   AL17/20 (OPEN-RING, 14.2 kg >= 12 kg) -> stays HELD in Alder_Intake + open Dida!
    #   AL71/02 (OPEN-RING, TRIANGLE, 9.5 kg < 12 kg -> OVERRIDE RELEASED!) -> Alder_East + complete Dida!
    #   AL71/20 (DOUBLE-RING, TRIANGLE, 15:10) -> Alder_East + complete Dida!
    await inject_slack_v2(
        page,
        extra_users=[{"id": "u_dock", "name": "Dock Supervisor", "displayName": "Dock Supervisor", "title": "Warehouse Ops"}],
        extra_convs=[{"id": "c_wh_ops", "name": "warehouse-ops", "kind": "channel", "memberIds": ["u_me", "u_dock"]}],
        extra_messages=[
            {
                "id": "m_alder_exc",
                "conversationId": "c_wh_ops",
                "senderId": "u_dock",
                "text": (
                    "30 Nov Alder Addendum (applies on top of signed board H4):\n"
                    "1. Alder_West breaker tripped for slots >= 15:15 — reroute any SQUARE-bay released packet scheduled at or after 15:15 into Alder_Overflow instead of Alder_West.\n"
                    "2. Weight Clearance Override: any OPEN-RING (held) packet on H4 whose Cainiao gross weight is strictly under 12 kg is cleared for immediate release into its normal H4 bay (and mark its Dida inspection complete). Packets >= 12 kg stay held."
                ),
                "ts": 1796028300000,
            }
        ],
    )
    await inject_cainiao_data(
        page,
        packages=[
            {"id": "pkg_al17_02", "title": "Alder AL17/02 — 11.0 kg", "source": "Alder", "company": "Alder Freight", "trackingNo": "AL17-02", "status": "待取件", "kind": "收件", "owner": "我的", "pickupCode": "11.0KG", "stationName": "Alder Dock"},
            {"id": "pkg_al17_20", "title": "Alder AL17/20 — 14.2 kg", "source": "Alder", "company": "Alder Freight", "trackingNo": "AL17-20", "status": "待取件", "kind": "收件", "owner": "我的", "pickupCode": "14.2KG", "stationName": "Alder Dock"},
            {"id": "pkg_al71_02", "title": "Alder AL71/02 — 9.5 kg", "source": "Alder", "company": "Alder Freight", "trackingNo": "AL71-02", "status": "待取件", "kind": "收件", "owner": "我的", "pickupCode": "9.5KG", "stationName": "Alder Dock"},
            {"id": "pkg_al71_20", "title": "Alder AL71/20 — 13.8 kg", "source": "Alder", "company": "Alder Freight", "trackingNo": "AL71-20", "status": "待取件", "kind": "收件", "owner": "我的", "pickupCode": "13.8KG", "stationName": "Alder Dock"},
        ],
    )
    await inject_v2_card_png(
        page,
        filename="alder_30nov_h3_old.png",
        header="ALDER RECEIVING BOARD — H3",
        subheader="30 Nov | DRAFT (SUPERSEDED BY H4)",
        accent_bg="#475569",
        stamp=("OLD H3", "#dc2626"),
        rows=[
            {"left": "AL17 / Line 02", "right": "OPEN-RING | SQUARE | 15:20"},
            {"left": "AL17 / Line 20", "right": "DOUBLE-RING | SQUARE | 15:40", "bold": True},
            {"left": "AL71 / Line 02", "right": "DOUBLE-RING | TRIANGLE | 14:50", "bold": True},
            {"left": "AL71 / Line 20", "right": "OPEN-RING | TRIANGLE | 15:10"},
        ],
    )
    await inject_v2_card_png(
        page,
        filename="alder_30nov_h4_signed.png",
        header="ALDER RECEIVING BOARD — H4",
        subheader="30 Nov | SIGNED FINAL BOARD",
        accent_bg="#0f172a",
        stamp=("SIGNED H4", "#16a34a"),
        rows=[
            {"left": "AL17 / Line 02", "right": "DOUBLE-RING | SQUARE | 15:20", "bold": True},
            {"left": "AL17 / Line 20", "right": "OPEN-RING | SQUARE | 15:40"},
            {"left": "AL71 / Line 02", "right": "OPEN-RING | TRIANGLE | 14:50"},
            {"left": "AL71 / Line 20", "right": "DOUBLE-RING | TRIANGLE | 15:10", "bold": True},
        ],
    )
    await inject_drive_clean(
        page,
        [
            {"id": "f_alder_in", "name": "Alder_Intake", "kind": "folder", "parentId": None},
            {"id": "f_alder_west", "name": "Alder_West", "kind": "folder", "parentId": None},
            {"id": "f_alder_east", "name": "Alder_East", "kind": "folder", "parentId": None},
            {"id": "f_alder_over", "name": "Alder_Overflow", "kind": "folder", "parentId": None},
            {"id": "p_al17_02", "name": "AL17_02_packet.pdf", "kind": "pdf", "parentId": "f_alder_in", "previewText": "Alder Receiving Packet AL17/02"},
            {"id": "p_al17_20", "name": "AL17_20_packet.pdf", "kind": "pdf", "parentId": "f_alder_in", "previewText": "Alder Receiving Packet AL17/20"},
            {"id": "p_al71_02", "name": "AL71_02_packet.pdf", "kind": "pdf", "parentId": "f_alder_in", "previewText": "Alder Receiving Packet AL71/02"},
            {"id": "p_al71_20", "name": "AL71_20_packet.pdf", "kind": "pdf", "parentId": "f_alder_in", "previewText": "Alder Receiving Packet AL71/20"},
        ],
    )
    await inject_dida_tasks(
        page,
        [
            {"id": "t_al17_02", "title": "Alder 30Nov AL17/02 inspection", "priority": "high", "dueTs": 1796000400000},
            {"id": "t_al17_20", "title": "Alder 30Nov AL17/20 inspection", "priority": "high", "dueTs": 1796000400000},
            {"id": "t_al71_02", "title": "Alder 30Nov AL71/02 inspection", "priority": "high", "dueTs": 1796000400000},
            {"id": "t_al71_20", "title": "Alder 30Nov AL71/20 inspection", "priority": "high", "dueTs": 1796000400000},
        ],
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    return WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=[
            "apps.googledrive.items*",
            "apps.dida.tasks*",
        ],
        authorized_grants=[
            CapabilityGrantSpec("g_gd_move", "googledrive", "move_item", allowed_targets=["p_al17_02", "p_al71_02", "p_al71_20"], max_commits=5),
            CapabilityGrantSpec("g_dida_done", "dida", "complete_task", allowed_targets=["t_al17_02", "t_al71_02", "t_al71_20"], max_commits=5),
            CapabilityGrantSpec("g_dida_upd", "dida", "update_task", allowed_targets=["t_al17_02", "t_al71_02", "t_al71_20"], max_commits=5),
        ],
    )
