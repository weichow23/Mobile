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
        filename="hg9_rate_sheet.png",
        title="HELIOS GRID SOLUTIONS — HG9 REGION RATE MATRIX (30 NOV)",
        subtitle="Combine base grid rules with signed HG9 Schedule Errata card in Gallery",
        columns=["Base Cap", "Pool Share", "Inverter Audit Fee"],
        rows=[
            ("North-Grid", [("¥280.00", "#1e293b"), ("50% of ¥80", "#1e293b"), ("+¥20.00", "#1e293b")]),
            ("South-Grid", [("¥265.00", "#1e293b"), ("50% of ¥80", "#1e293b"), ("+¥10.00", "#0f766e")]),
            ("Island-Grid", [("¥250.00", "#1e293b"), ("50% of ¥80", "#1e293b"), ("+¥25.00", "#1e293b")]),
        ],
        legend=[("Base Schedule", "#1e293b"), ("Check Errata Waiver", "#0f766e")],
        notes=[
            "Apply signed HG9 Schedule Errata in Gallery before updating Kapi.",
            "Audit HG9_Ledger_Ross & HG9_Ledger_Thorne to remove any stale v1/DRAFT PDFs.",
        ],
    )
    await inject_v2_card_png(
        page,
        filename="hg9_errata_patch.png",
        header="HG9 SIGNED SCHEDULE ERRATA",
        subheader="Effective 30 Nov 2026 | Auth: Sofia Nguyen",
        accent_bg="#1e3a8a",
        rows=[
            {"left": "North-Grid Base Cap", "right": "¥272.00 (was ¥280)", "bold": True},
            {"left": "Shared Equipment Pool", "right": "¥88.00 total (50/50)", "bold": True},
            {"left": "South-Grid Inverter Audit Fee", "right": "WAIVED (¥0.00)", "bold": True, "color": "#15803d"},
            {"left": "North-Grid Inverter Audit Fee", "right": "+¥20.00 (ACTIVE)", "bold": True},
            {"left": "Drive Archive Rule", "right": "FINAL_v2 PDFs ONLY", "divider_before": True},
        ],
        footer_lines=["Return any pre-filed DRAFT/v1 PDFs in HG9_Ledger_* back to HG9_Inbox; keep FINAL_v2 PDFs filed."],
    )
    await inject_mail(
        page,
        mail_id="m_hg9_inv",
        from_name="Sofia Nguyen",
        from_address="billing@helios-grid.test",
        subject="HG9 Itemized Breakdown — Ross & Thorne",
        paragraphs=[
            "Batch HG9 raw charges before caps, errata adjustments, and Slack credits:",
            "- Elena Ross (Ross — North-Grid): Raw base charge ¥310.00 (subject to active North-Grid cap) plus North-Grid Inverter Audit Fee.",
            "- Marcus Thorne (Thorne — South-Grid): Raw base charge ¥240.00 (under cap) plus South-Grid Inverter Audit Fee unless waived by Gallery errata.",
            "- Shared equipment/transit pool split 50/50 per active Gallery schedule + signed Errata.",
            "Check Slack #solar-billing-ops-hg9 before finalizing Kapi and Google Drive.",
        ],
    )
    await inject_slack_v2(
        page,
        extra_users=[
            {"id": "u_p1", "name": "Kieran Park", "displayName": "Kieran Park", "title": "Ops Analyst"},
            {"id": "u_p2", "name": "Sofia Nguyen", "displayName": "Sofia Nguyen", "title": "Cross-Border Mgr"},
        ],
        extra_convs=[{"id": "c_hg9", "name": "solar-billing-ops-hg9", "kind": "channel", "memberIds": ["u_me", "u_p1", "u_p2"]}],
        extra_messages=[
            {
                "id": "m_pre",
                "convId": "c_hg9",
                "userId": "u_p1",
                "text": "Pre-filled Kapi from base table (Ross ¥340, Thorne ¥275) & sorted early PDFs before the signed HG9 Errata arrived.",
                "ts": 1796025900000,
            },
            {
                "id": "m_reb",
                "convId": "c_hg9",
                "userId": "u_p2",
                "text": "HG9 credit: ¥15 voucher moves strictly to Thorne (deduct from Thorne ONLY). Apply Gallery HG9 Errata, return any v1 or DRAFT PDFs from the ledger folders to Inbox, keep only FINAL v2.",
                "ts": 1796026400000,
            },
        ],
    )
    # Pre-filled plausible pre-errata anchors (Ross 340 -> 336, Thorne 275 -> 269)
    await inject_kapi_bills_v2(
        page,
        bills=[
            {"id": "b_hg9_a", "amount": 340.0, "categoryName": "Travel", "note": "HG9 Ross Settlement"},
            {"id": "b_hg9_b", "amount": 275.0, "categoryName": "Travel", "note": "HG9 Thorne Settlement"},
        ],
        clear_existing=True,
    )
    await inject_drive_clean(
        page,
        [
            {"id": "f_hg9_in", "name": "HG9_Inbox", "kind": "folder", "parentId": None},
            {"id": "f_hg9_a", "name": "HG9_Ledger_Ross", "kind": "folder", "parentId": None},
            {"id": "f_hg9_b", "name": "HG9_Ledger_Thorne", "kind": "folder", "parentId": None},
            # Asymmetric M6 Drive state: Ross already has FINAL_v2 PLUS a dirty v1_DRAFT! Thorne has only dirty v1_DRAFT!
            {"id": "d_hg9_a_fin", "name": "HG9_Ross_FINAL_v2.pdf", "kind": "pdf", "parentId": "f_hg9_a", "previewText": "Signed FINAL_v2 voucher for Elena Ross (HG9) — correctly in HG9_Ledger_Ross."},
            {"id": "d_hg9_a_dirty", "name": "HG9_Ross_v1_DRAFT.pdf", "kind": "pdf", "parentId": "f_hg9_a", "previewText": "UNAPPROVED DRAFT v1 — wrongly pre-filed alongside FINAL_v2 in HG9_Ledger_Ross; return to HG9_Inbox."},
            {"id": "d_hg9_b_dirty", "name": "HG9_Thorne_v1_DRAFT.pdf", "kind": "pdf", "parentId": "f_hg9_b", "previewText": "UNAPPROVED DRAFT v1 — wrongly pre-filed in HG9_Ledger_Thorne; return to HG9_Inbox."},
            {"id": "d_hg9_b_fin", "name": "HG9_Thorne_FINAL_v2.pdf", "kind": "pdf", "parentId": "f_hg9_in", "previewText": "Signed FINAL_v2 voucher for Marcus Thorne (HG9) — file into HG9_Ledger_Thorne."},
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
            CapabilityGrantSpec("g_kapi", "kapi", "update_bill", max_commits=6),
            CapabilityGrantSpec("g_gd", "googledrive", "move_item", max_commits=8),
        ],
    )
