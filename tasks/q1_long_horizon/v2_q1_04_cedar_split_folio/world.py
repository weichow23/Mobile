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
    await inject_mail(
        page,
        mail_id="m_cedar_c9",
        from_name="Travel Desk",
        from_address="claims@cedar.test",
        subject="Cedar / batch C9 reconciliation rules",
        paragraphs=[
            "Traveler Badge Mapping: Badge 07 = Lin; Badge 17 = Rao; Badge 23 = Mei.",
            "Policy Rules: Rail is reimbursable up to a ¥300.00 per-traveler cap (apply cap BEFORE adding van share or deducting credit). Minibar is ineligible.",
            "Check #travel-desk in Slack for today's 3-traveler van split and credit reassignment rules before finalizing.",
            "Use the signed C9 FINAL sheet in Gallery (ignore C9 EST). Update the three existing C9 draft bills in Kapi and file each traveler's C9 final PDF into Claims_C9_Lin / Claims_C9_Rao / Claims_C9_Mei.",
        ],
    )
    await inject_slack_v2(
        page,
        extra_users=[{"id": "u_td", "name": "Travel Audit", "displayName": "Travel Audit", "title": "Finance"}],
        extra_convs=[{"id": "c_td", "name": "travel-desk", "kind": "channel", "memberIds": ["u_me", "u_td"]}],
        extra_messages=[
            {
                "id": "m_c9_add",
                "conversationId": "c_td",
                "senderId": "u_td",
                "text": (
                    "C9 Addendum (3 travelers — Lin 07, Rao 17, Mei 23):\n"
                    "1. Split the ¥100.00 shared van equally 3 ways (¥33.33 each) and assign the remaining odd ¥0.01 to the MIDDLE badge number (17).\n"
                    "2. Conditional Credit Reassignment: if Badge 23 (Mei) has a rail ticket >= ¥250.00 on C9 FINAL, the ¥20.00 travel credit originally listed under Badge 17 transfers ENTIRELY to Badge 23 instead."
                ),
                "ts": 1796027000000,
            }
        ],
    )
    await inject_v2_card_png(
        page,
        filename="cedar_c9_est_old.png",
        header="CEDAR FOLIO — C9 ESTIMATE",
        subheader="Preliminary Proof (NOT FINAL)",
        accent_bg="#475569",
        stamp=("ESTIMATE", "#d97706"),
        rows=[
            {"left": "Badge 07 — Rail / Minibar", "right": "¥340.00 / ¥24.00"},
            {"left": "Badge 17 — Rail / Minibar", "right": "¥280.00 / ¥18.00"},
            {"left": "Badge 23 — Rail / Minibar", "right": "¥240.00 / ¥15.00"},
            {"left": "Shared Van (Est)", "right": "¥99.00", "divider_before": True},
        ],
    )
    await inject_v2_card_png(
        page,
        filename="cedar_c9_final_signed.png",
        header="CEDAR FOLIO — C9 FINAL",
        subheader="Signed Settlement Sheet (3 Travelers)",
        accent_bg="#0f172a",
        stamp=("C9 FINAL", "#16a34a"),
        rows=[
            {"left": "Badge 07 — Rail / Minibar", "right": "¥340.00 / ¥24.00", "bold": True},
            {"left": "Badge 17 — Rail / Minibar", "right": "¥280.00 / ¥18.00", "bold": True},
            {"left": "Badge 23 — Rail / Minibar", "right": "¥290.00 / ¥15.00", "bold": True},
            {"left": "Shared Airport Van (07+17+23)", "right": "¥100.00", "bold": True, "divider_before": True},
            {"left": "Travel Credit (Listed: Badge 17)", "right": "-¥20.00", "bold": True, "color": "#15803d"},
        ],
    )
    await inject_kapi_bills_v2(
        page,
        bills=[
            {"id": "b_c9_lin", "amount": 400.0, "categoryName": "Travel", "note": "C9 Lin Claim"},
            {"id": "b_c9_rao", "amount": 350.0, "categoryName": "Travel", "note": "C9 Rao Claim"},
            {"id": "b_c9_mei", "amount": 320.0, "categoryName": "Travel", "note": "C9 Mei Claim"},
        ],
    )
    await inject_drive_clean(
        page,
        [
            {"id": "f_c9_unfiled", "name": "Cedar_Unfiled", "kind": "folder", "parentId": None},
            {"id": "f_c9_lin", "name": "Claims_C9_Lin", "kind": "folder", "parentId": None},
            {"id": "f_c9_rao", "name": "Claims_C9_Rao", "kind": "folder", "parentId": None},
            {"id": "f_c9_mei", "name": "Claims_C9_Mei", "kind": "folder", "parentId": None},
            {"id": "d_c9_07_fin", "name": "C9_07_final.pdf", "kind": "pdf", "parentId": "f_c9_unfiled", "previewText": "Final C9 Receipt — Badge 07 (Lin)"},
            {"id": "d_c9_17_fin", "name": "C9_17_final.pdf", "kind": "pdf", "parentId": "f_c9_unfiled", "previewText": "Final C9 Receipt — Badge 17 (Rao)"},
            {"id": "d_c9_23_fin", "name": "C9_23_final.pdf", "kind": "pdf", "parentId": "f_c9_unfiled", "previewText": "Final C9 Receipt — Badge 23 (Mei)"},
            {"id": "d_c9_07_est", "name": "C9_07_estimate.pdf", "kind": "pdf", "parentId": "f_c9_unfiled", "previewText": "Preliminary Estimate — Do Not File"},
            {"id": "d_c8_17_fin", "name": "C8_17_final.pdf", "kind": "pdf", "parentId": "f_c9_unfiled", "previewText": "Prior Batch C8 — Do Not File"},
        ],
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    return WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=[
            "apps.kapi.bills*",
            "apps.googledrive.items*",
        ],
        authorized_grants=[
            CapabilityGrantSpec("g_gd_move", "googledrive", "move_item", allowed_targets=["d_c9_07_fin", "d_c9_17_fin", "d_c9_23_fin"], max_commits=5),
        ],
    )
