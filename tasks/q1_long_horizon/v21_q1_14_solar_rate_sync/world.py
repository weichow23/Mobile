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
        filename="hg9_rate_sheet.png",
        header="HELIOS GRID SOLUTIONS — HG9 RECONCILIATION RULES",
        subheader="Effective 30 Nov 2026 | Auth: Sofia Nguyen",
        accent_bg="#1e293b",
        rows=[
            {"left": "Individual Base Lodging/Fee Cap", "right": "¥280.00 max", "bold": True},
            {"left": "Shared Equipment/Transit Pool (50/50 split)", "right": "¥80.00 total", "bold": True},
            {"left": "Filing Rule", "right": "Move FINAL HG9 PDFs only", "divider_before": True},
        ],
        footer_lines=["Ignore draft/estimate PDFs and prior batch (HG7) files in HG9_Inbox."],
    )
    await inject_mail(
        page,
        mail_id="m_hg9_inv",
        from_name='Sofia Nguyen',
        from_address="billing@helios-grid.test",
        subject="HG9 Itemized Breakdown — Ross & Thorne",
        paragraphs=[
            "Batch HG9 raw charges before caps and credits:",
            "- Elena Ross (Ross): Base charge ¥310.00 (subject to ¥280.00 cap on Gallery rate sheet).",
            "- Marcus Thorne (Thorne): Base charge ¥240.00 (under cap).",
            "- Shared pool billed jointly: ¥80.00 split evenly (¥40.00 each).",
            "Check Slack #solar-billing-ops-hg9 for any last-minute credit reassignment before updating Kapi.",
        ],
    )
    await inject_slack_v2(
        page,
        extra_users=[{"id": "u_p2", "name": 'Sofia Nguyen', "displayName": 'Sofia Nguyen', "title": 'Cross-Border Mgr'}],
        extra_convs=[{"id": "c_hg9", "name": 'solar-billing-ops-hg9', "kind": "channel", "memberIds": ["u_me", "u_p2"]}],
        extra_messages=[
            {"id": "m_reb", "convId": "c_hg9", "userId": "u_p2", "text": "HG9 credit update: the ¥15.00 vendor voucher originally tagged to Ross has been reassigned strictly to Thorne. Deduct ¥15.00 from Thorne's net total ONLY.", "ts": 1796026400000},
        ],
    )
    await inject_kapi_bills_v2(
        page,
        bills=[
            {"id": "b_hg9_a", "amount": 420.0, "categoryName": "Travel", "note": 'HG9 Ross Settlement'},
            {"id": "b_hg9_b", "amount": 380.0, "categoryName": "Travel", "note": 'HG9 Thorne Settlement'},
        ],
        clear_existing=True,
    )
    await inject_drive_clean(
        page,
        [
            {"id": "f_hg9_in", "name": 'HG9_Inbox', "kind": "folder", "parentId": None},
            {"id": "f_hg9_a", "name": 'HG9_Ledger_Ross', "kind": "folder", "parentId": None},
            {"id": "f_hg9_b", "name": 'HG9_Ledger_Thorne', "kind": "folder", "parentId": None},
            {"id": "d_hg9_a_fin", "name": "HG9_Ross_FINAL.pdf", "kind": "pdf", "parentId": "f_hg9_in", "previewText": "Signed final voucher for Elena Ross (HG9)."},
            {"id": "d_hg9_b_fin", "name": "HG9_Thorne_FINAL.pdf", "kind": "pdf", "parentId": "f_hg9_in", "previewText": "Signed final voucher for Marcus Thorne (HG9)."},
            {"id": "d_hg9_a_est", "name": "HG9_Ross_ESTIMATE.pdf", "kind": "pdf", "parentId": "f_hg9_in", "previewText": "Non-final estimate — leave in HG9_Inbox."},
            {"id": "d_hg7_b_fin", "name": "HG7_Thorne_FINAL.pdf", "kind": "pdf", "parentId": "f_hg9_in", "previewText": "Prior batch HG7 — leave in HG9_Inbox."},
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
