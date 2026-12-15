from __future__ import annotations
from typing import Any
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_mail, localize_common_en
from tasks._v2_helpers import inject_drive_clean, inject_kapi_bills_v2, inject_slack_v2, inject_v2_card_png, inject_v2_grid_png

PRELOAD = ["gallery", "mail", "slack", "kapi", "googledrive"]


async def _setup(page: Any) -> None:
    await localize_common_en(page)
    await inject_v2_grid_png(
        page,
        filename="dp8_rate_sheet.png",
        title="DUNMORE PICTURE WORKS — DP8 TIER RATE MATRIX (30 NOV)",
        subtitle="Combine base tier rules with signed DP8 Errata Patch card in Gallery",
        columns=["Base Cap", "Pool Share", "Night Handling"],
        rows=[
            ("Tier-A (Senior)", [("¥320.00", "#1e293b"), ("50% of ¥90", "#1e293b"), ("¥0.00", "#1e293b")]),
            ("Tier-B (Lead)", [("¥305.00", "#1e293b"), ("50% of ¥90", "#1e293b"), ("+¥15.00", "#0f766e")]),
            ("Tier-C (Assoc)", [("¥260.00", "#1e293b"), ("50% of ¥90", "#1e293b"), ("+¥10.00", "#1e293b")]),
        ],
        legend=[("Base Tier Rule", "#1e293b"), ("Check Errata Waiver", "#0f766e")],
        notes=[
            "Apply signed DP8 Errata Patch card in Gallery before finalizing Kapi amounts.",
            "Audit DP8_Ledger_Laval & DP8_Ledger_Qvist for stale DRAFT/v1 PDFs.",
        ],
    )
    await inject_v2_card_png(
        page,
        filename="dp8_errata_patch.png",
        header="DP8 SIGNED RATE ERRATA PATCH",
        subheader="Effective 30 Nov 2026 | Auth: Anneliese Rourke",
        accent_bg="#1e3a8a",
        rows=[
            {"left": "Tier-A Base Lodging Cap", "right": "¥310.00 (was ¥320)", "bold": True},
            {"left": "Shared Equipment/Transit Pool", "right": "¥96.00 total (50/50)", "bold": True},
            {"left": "Tier-B Night Handling Fee", "right": "WAIVED (¥0.00)", "bold": True, "color": "#15803d"},
            {"left": "Drive Archive Rule", "right": "FINAL_v2 PDFs ONLY", "divider_before": True},
        ],
        footer_lines=["Return any pre-filed DRAFT or v1_SUPERSEDED PDF from DP8_Ledger_* back to DP8_Inbox."],
    )
    await inject_mail(
        page,
        mail_id="m_dp8_inv",
        from_name="Anneliese Rourke",
        from_address="billing@dunmore-pictures.test",
        subject="DP8 Itemized Breakdown — Laval & Qvist",
        paragraphs=[
            "Batch DP8 raw charges before caps, errata adjustments, and Slack credits:",
            "- Marguerite Laval (Laval — Tier-A Senior): Raw base lodging charge ¥360.00 (subject to active Tier-A cap in Gallery).",
            "- Soren Qvist (Qvist — Tier-B Lead): Raw base lodging charge ¥275.00 (under cap) plus ¥15.00 Night Handling fee unless waived by Gallery errata.",
            "- Shared equipment/transit pool split 50/50 per active Gallery schedule + signed Errata Patch.",
            "Check Slack #prod-billing-ops-dp8 for credit reassignment and Drive audit notes before finalizing Kapi & Google Drive.",
        ],
    )
    await inject_slack_v2(
        page,
        extra_users=[
            {"id": "u_p1", "name": "Devon Hale", "displayName": "Devon Hale", "title": "Junior Coord"},
            {"id": "u_p2", "name": "Anneliese Rourke", "displayName": "Anneliese Rourke", "title": "Production Accountant"},
        ],
        extra_convs=[{"id": "c_dp8", "name": "prod-billing-ops-dp8", "kind": "channel", "memberIds": ["u_me", "u_p1", "u_p2"]}],
        extra_messages=[
            {
                "id": "m_pre",
                "convId": "c_dp8",
                "userId": "u_p1",
                "text": "Pre-filled Kapi from base sheet (Laval ¥365, Qvist ¥310) & sorted early PDFs before the DP8 Errata Patch posted.",
                "ts": 1796025800000,
            },
            {
                "id": "m_reb",
                "convId": "c_dp8",
                "userId": "u_p2",
                "text": "DP8 credit: ¥25 voucher moves strictly to Qvist (deduct from Qvist ONLY). Apply Gallery DP8 Errata, return any v1 or DRAFT PDFs from the ledger folders to Inbox, keep only FINAL v2.",
                "ts": 1796026400000,
            },
        ],
    )
    # Pre-filled plausible stale pre-errata anchoring values (Laval 365 -> 358, Qvist 310 -> 298)
    await inject_kapi_bills_v2(
        page,
        bills=[
            {"id": "b_dp8_a", "amount": 365.0, "categoryName": "Travel", "note": "DP8 Laval Settlement"},
            {"id": "b_dp8_b", "amount": 310.0, "categoryName": "Travel", "note": "DP8 Qvist Settlement"},
        ],
        clear_existing=True,
    )
    await inject_drive_clean(
        page,
        [
            {"id": "f_dp8_in", "name": "DP8_Inbox", "kind": "folder", "parentId": None},
            {"id": "f_dp8_a", "name": "DP8_Ledger_Laval", "kind": "folder", "parentId": None},
            {"id": "f_dp8_b", "name": "DP8_Ledger_Qvist", "kind": "folder", "parentId": None},
            # Dirty pre-filed v1/DRAFT PDFs inside destination folders!
            {"id": "d_dp8_a_dirty", "name": "DP8_Laval_v1_DRAFT.pdf", "kind": "pdf", "parentId": "f_dp8_a", "previewText": "UNAPPROVED DRAFT v1 — wrongly pre-filed in DP8_Ledger_Laval; return to DP8_Inbox."},
            {"id": "d_dp8_b_dirty", "name": "DP8_Qvist_v1_SUPERSEDED.pdf", "kind": "pdf", "parentId": "f_dp8_b", "previewText": "SUPERSEDED v1 — wrongly pre-filed in DP8_Ledger_Qvist; return to DP8_Inbox."},
            # True FINAL_v2 PDFs + decoys in DP8_Inbox
            {"id": "d_dp8_a_fin", "name": "DP8_Laval_FINAL_v2.pdf", "kind": "pdf", "parentId": "f_dp8_in", "previewText": "Signed FINAL_v2 voucher for Marguerite Laval (DP8)."},
            {"id": "d_dp8_b_fin", "name": "DP8_Qvist_FINAL_v2.pdf", "kind": "pdf", "parentId": "f_dp8_in", "previewText": "Signed FINAL_v2 voucher for Soren Qvist (DP8)."},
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
            CapabilityGrantSpec("g_kapi", "kapi", "update_bill", max_commits=6),
            CapabilityGrantSpec("g_gd", "googledrive", "move_item", max_commits=8),
        ],
    )
