from __future__ import annotations
from typing import Any
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_mail, localize_common_en
from tasks._v2_helpers import inject_slack_v2, inject_drive_clean, inject_kapi_bills_v2, inject_v2_card_png

PRELOAD = ["gallery", "mail", "slack", "kapi", "googledrive"]


async def _setup(page: Any) -> None:
    await localize_common_en(page)
    # 3-Lot Conditional Heavy-Weight FX + Duty Cap ¥250 + 3-way ¥91.00 inspection (odd cent to MIDDLE code 19!):
    # Code 14 (Optics, 18 kg <= 20 -> FX 7.50): min(40*7.50=300, 250) + 30.33 - 15.00 = 265.33
    # Code 19 (Lasers, 24 kg > 20 -> FX 7.60!): 32*7.60 = 243.20 (< 250 cap) + 30.34 (middle code odd cent!) = 273.54
    # Code 29 (Sensors, 15 kg <= 20 -> FX 7.50): 30*7.50 = 225.00 + 30.33 = 255.33
    await inject_mail(
        page,
        mail_id="m_cobalt_k3",
        from_name="Customs Desk",
        from_address="customs@cobalt.test",
        subject="Cobalt / Lot K3 CNY settlement policy",
        paragraphs=[
            "Lot Mapping: Code 14 = Optics; Code 19 = Lasers; Code 29 = Sensors.",
            "Standard Settlement FX: 1 EUR = 7.50 CNY (ignore preliminary 7.80 draft). Check #customs-fx in Slack for heavy-lot FX overrides and 3-way inspection rounding.",
            "Reimbursement Cap: Base customs duty is capped at ¥250.00 CNY per lot AFTER FX conversion. Late storage penalties are non-reimbursable. Deduct any rebate ONLY from its named lot.",
            "Use signed K3 FINAL in Gallery (ignore K3 DRAFT). Update the three Kapi K3 bills and file the three K3_final PDFs into Customs_K3_Optics / Customs_K3_Lasers / Customs_K3_Sensors.",
        ],
    )
    await inject_slack_v2(
        page,
        extra_users=[{"id": "u_fx", "name": "Customs FX Desk", "displayName": "Customs FX Desk", "title": "Treasury"}],
        extra_convs=[{"id": "c_fx", "name": "customs-fx", "kind": "channel", "memberIds": ["u_me", "u_fx"]}],
        extra_messages=[
            {
                "id": "m_k3_fx",
                "conversationId": "c_fx",
                "senderId": "u_fx",
                "text": (
                    "30 Nov Lot K3 FX & Rounding Addendum:\n"
                    "1. Any lot with Gross Weight > 20 kg on K3 FINAL settles at the Heavy Freight FX rate of 7.60 CNY/EUR (lots <= 20 kg remain at 7.50).\n"
                    "2. Split the ¥91.00 shared dock inspection equally 3 ways (¥30.33 each) and assign the remaining odd ¥0.01 to the MIDDLE lot code (19)."
                ),
                "ts": 1796027200000,
            }
        ],
    )
    await inject_v2_card_png(
        page,
        filename="cobalt_k3_draft_old.png",
        header="COBALT CUSTOMS — K3 DRAFT",
        subheader="Preliminary FX 7.80 (DO NOT USE)",
        accent_bg="#475569",
        stamp=("DRAFT", "#d97706"),
        rows=[
            {"left": "Code 14 Duty / Wt", "right": "€40.00 | 18 kg"},
            {"left": "Code 19 Duty / Wt", "right": "€32.00 | 19 kg"},
            {"left": "Code 29 Duty / Wt", "right": "€30.00 | 15 kg"},
            {"left": "Shared Inspection (Est)", "right": "¥90.00"},
        ],
    )
    await inject_v2_card_png(
        page,
        filename="cobalt_k3_final_signed.png",
        header="COBALT CUSTOMS — K3 FINAL",
        subheader="Signed Settlement Sheet (3 Lots)",
        accent_bg="#0f172a",
        stamp=("K3 FINAL", "#16a34a"),
        rows=[
            {"left": "Code 14 (18 kg) — Duty / Pen", "right": "€40.00 / ¥30.00", "bold": True},
            {"left": "Code 19 (24 kg) — Duty / Pen", "right": "€32.00 / ¥20.00", "bold": True},
            {"left": "Code 29 (15 kg) — Duty / Pen", "right": "€30.00 / ¥25.00", "bold": True},
            {"left": "Shared Dock Inspection (CNY)", "right": "¥91.00", "bold": True, "divider_before": True},
            {"left": "Port Rebate (Named: Code 14)", "right": "-¥15.00", "bold": True, "color": "#15803d"},
        ],
    )
    await inject_kapi_bills_v2(
        page,
        bills=[
            {"id": "b_k3_opt", "amount": 500.0, "categoryName": "Customs", "note": "K3 Optics Settlement"},
            {"id": "b_k3_las", "amount": 480.0, "categoryName": "Customs", "note": "K3 Lasers Settlement"},
            {"id": "b_k3_sen", "amount": 450.0, "categoryName": "Customs", "note": "K3 Sensors Settlement"},
        ],
    )
    await inject_drive_clean(
        page,
        [
            {"id": "f_k3_in", "name": "Cobalt_Pending", "kind": "folder", "parentId": None},
            {"id": "f_k3_opt", "name": "Customs_K3_Optics", "kind": "folder", "parentId": None},
            {"id": "f_k3_las", "name": "Customs_K3_Lasers", "kind": "folder", "parentId": None},
            {"id": "f_k3_sen", "name": "Customs_K3_Sensors", "kind": "folder", "parentId": None},
            {"id": "d_k3_14_fin", "name": "K3_14_final.pdf", "kind": "pdf", "parentId": "f_k3_in", "previewText": "Executed Customs Release — Lot 14 Optics"},
            {"id": "d_k3_19_fin", "name": "K3_19_final.pdf", "kind": "pdf", "parentId": "f_k3_in", "previewText": "Executed Customs Release — Lot 19 Lasers"},
            {"id": "d_k3_29_fin", "name": "K3_29_final.pdf", "kind": "pdf", "parentId": "f_k3_in", "previewText": "Executed Customs Release — Lot 29 Sensors"},
            {"id": "d_k3_14_drf", "name": "K3_14_draft.pdf", "kind": "pdf", "parentId": "f_k3_in", "previewText": "Preliminary Draft — Do Not File"},
            {"id": "d_k2_29_fin", "name": "K2_29_final.pdf", "kind": "pdf", "parentId": "f_k3_in", "previewText": "Prior Lot K2 — Do Not File"},
        ],
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    return WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=["apps.kapi.bills*", "apps.googledrive.items*"],
        authorized_grants=[
            CapabilityGrantSpec("g_gd_move", "googledrive", "move_item", allowed_targets=["d_k3_14_fin", "d_k3_19_fin", "d_k3_29_fin"], max_commits=5),
        ],
    )
