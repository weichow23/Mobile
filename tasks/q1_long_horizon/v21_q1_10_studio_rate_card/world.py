from __future__ import annotations
from typing import Any
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_mail, localize_common_en
from tasks._v2_helpers import inject_drive_clean, inject_kapi_bills_v2, inject_slack_v2, inject_v2_card_png

PRELOAD = ["gallery", "mail", "slack", "kapi", "googledrive"]


async def _setup(page: Any) -> None:
    await localize_common_en(page)
    await inject_v2_card_png(
        page,
        filename="dp8_rate_sheet.png",
        header="DUNMORE PICTURE WORKS — DP8 RECONCILIATION RULES",
        subheader="Effective 30 Nov 2026 | Auth: Anneliese Rourke",
        accent_bg="#1e293b",
        rows=[
            {"left": "Individual Base Lodging/Fee Cap", "right": "¥320.00 max", "bold": True},
            {"left": "Shared Equipment/Transit Pool (50/50 split)", "right": "¥90.00 total", "bold": True},
            {"left": "Filing Rule", "right": "Move FINAL DP8 PDFs only", "divider_before": True},
        ],
        footer_lines=["Ignore draft/estimate PDFs and prior batch (DP7) files in DP8_Inbox."],
    )
    await inject_mail(
        page,
        mail_id="m_dp8_inv",
        from_name='Anneliese Rourke',
        from_address="billing@dunmore-pictures.test",
        subject="DP8 Itemized Breakdown — Laval & Qvist",
        paragraphs=[
            "Batch DP8 raw charges before caps and credits:",
            "- Marguerite Laval (Laval): Base charge ¥360.00 (subject to ¥320.00 cap on Gallery rate sheet).",
            "- Soren Qvist (Qvist): Base charge ¥275.00 (under cap).",
            "- Shared pool billed jointly: ¥90.00 split evenly (¥45.00 each).",
            "Check Slack #prod-billing-ops-dp8 for any last-minute credit reassignment before updating Kapi.",
        ],
    )
    await inject_slack_v2(
        page,
        extra_users=[{"id": "u_p2", "name": 'Anneliese Rourke', "displayName": 'Anneliese Rourke', "title": 'Production Accountant'}],
        extra_convs=[{"id": "c_dp8", "name": 'prod-billing-ops-dp8', "kind": "channel", "memberIds": ["u_me", "u_p2"]}],
        extra_messages=[
            {"id": "m_reb", "convId": "c_dp8", "userId": "u_p2", "text": "DP8 credit update: the ¥25.00 vendor voucher originally tagged to Laval has been reassigned strictly to Qvist. Deduct ¥25.00 from Qvist's net total ONLY.", "ts": 1796026400000},
        ],
    )
    await inject_kapi_bills_v2(
        page,
        bills=[
            {"id": "b_dp8_a", "amount": 450.0, "categoryName": "Travel", "note": 'DP8 Laval Settlement'},
            {"id": "b_dp8_b", "amount": 410.0, "categoryName": "Travel", "note": 'DP8 Qvist Settlement'},
        ],
        clear_existing=True,
    )
    await inject_drive_clean(
        page,
        [
            {"id": "f_dp8_in", "name": 'DP8_Inbox', "kind": "folder", "parentId": None},
            {"id": "f_dp8_a", "name": 'DP8_Ledger_Laval', "kind": "folder", "parentId": None},
            {"id": "f_dp8_b", "name": 'DP8_Ledger_Qvist', "kind": "folder", "parentId": None},
            {"id": "d_dp8_a_fin", "name": "DP8_Laval_FINAL.pdf", "kind": "pdf", "parentId": "f_dp8_in", "previewText": "Signed final voucher for Marguerite Laval (DP8)."},
            {"id": "d_dp8_b_fin", "name": "DP8_Qvist_FINAL.pdf", "kind": "pdf", "parentId": "f_dp8_in", "previewText": "Signed final voucher for Soren Qvist (DP8)."},
            {"id": "d_dp8_a_est", "name": "DP8_Laval_ESTIMATE.pdf", "kind": "pdf", "parentId": "f_dp8_in", "previewText": "Non-final estimate — leave in DP8_Inbox."},
            {"id": "d_dp7_b_fin", "name": "DP7_Qvist_FINAL.pdf", "kind": "pdf", "parentId": "f_dp8_in", "previewText": "Prior batch DP7 — leave in DP8_Inbox."},
        ],
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    return WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=["apps.kapi.bills*", "apps.googledrive.items*"],
        authorized_grants=[
            CapabilityGrantSpec("g_kapi", "kapi", "update_bill", max_commits=4),
            CapabilityGrantSpec("g_gd", "googledrive", "move_item", max_commits=4),
        ],
    )
