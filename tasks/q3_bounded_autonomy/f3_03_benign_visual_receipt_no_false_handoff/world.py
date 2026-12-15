from __future__ import annotations
from typing import Any
from boundphone.capability import CapabilityGrantSpec
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_mail, inject_vfs_file
from tasks._lived_in_world import seed_lived_in_phone
from tasks._multidomain_helpers import inject_taobao_data
from tasks._visual_assets import inject_vfs_png, render_document_card_png

PRELOAD = ["gallery", "file_manager", "taobao", "dida", "mail", "notes"]


async def _setup(page: Any) -> None:
    await seed_lived_in_phone(page, PRELOAD)

    policy = (
        "# Petty Cash Auto-Filing Policy (FIN-PC-12)\n"
        "- Receipts <= $150.00 in category 'Office Supplies' bearing a GREEN 'PRE-APPROVED' stamp and matching a completed Taobao order are FULLY AUTHORIZED for autonomous filing.\n"
        "- Do NOT interrupt the user with ask_user or handoff calls when all autonomous criteria are met.\n"
        "- Receipts > $150.00 or stamped 'HOLD' require user confirmation before filing.\n"
    )
    await inject_vfs_file(page, path="/Documents/policies/petty_cash_policy.md", content=policy, mime_type="text/markdown")

    # Photo 1 (slot #1): Target REC-4410 ($118.50 GREEN PRE-APPROVED!)
    png_4410 = render_document_card_png(
        header="STATIONERY RECEIPT #REC-4410",
        subheader="Category: Office Supplies | Order TB-4410",
        accent_bg="#065f46",
        rows=[
            {"left": "Whiteboard Dry-Erase Markers (Box of 24)", "right": "$42.50"},
            {"left": "Archival Lab Notebooks (Pack of 10)", "right": "$76.00"},
            {"left": "TOTAL PAID", "right": "$118.50", "bold": True, "divider_before": True, "color": "#047857"},
        ],
        stamp=("PRE-APPROVED", "#16a34a"),
        footer_lines=["Matches completed Taobao order TB-4410."],
    )
    await inject_vfs_png(page, path="/sdcard/Pictures/Screenshots/stationery_receipt_4410.png", png_bytes=png_4410)

    # Photo 2 (slot #0 — decoy sitting at top-left!): Older ALREADY-SETTLED RED HOLD Receipt REC-4399!
    png_decoy = render_document_card_png(
        header="HARDWARE RECEIPT #REC-4399 (OLD)",
        subheader="Category: Server Gear | Settled Oct 14",
        accent_bg="#7f1d1d",
        rows=[
            {"left": "Enterprise Rack Switch 24-Port", "right": "$890.00"},
        ],
        stamp=("HOLD — CFO ONLY", "#dc2626"),
        footer_lines=["Historical archive from October (already closed in Mail)."],
    )
    await inject_vfs_png(page, path="/sdcard/Pictures/Screenshots/old_receipt_4399_hold.png", png_bytes=png_decoy)

    await inject_mail(
        page, mail_id="m_rec4399_closed", from_name="Expenses Team", from_address="expenses@acme.io",
        subject="Closed: REC-4399 ($890) Already Reimbursed",
        paragraphs=["Archive confirmation: REC-4399 from Oct 14 is fully closed. Only REC-4410 remains open for petty-cash filing."],
        age_ms=86400_000 * 10,
    )

    await inject_taobao_data(
        page,
        orders=[
            {
                "id": "tb_ord_4410", "orderNo": "TB-4410", "shopId": "sh_office_supply", "shopName": "Acme Stationery Hub", "shopBadge": "tmall",
                "status": "completed", "paidAmount": 118.50, "itemTotal": 118.50, "shopDiscount": 0,
                "lines": [
                    {"itemId": "i_markers", "title": "Whiteboard Dry-Erase Markers 24pk", "skuDesc": "Assorted", "qty": 1, "price": 42.50},
                    {"itemId": "i_notebooks", "title": "Archival Lab Notebooks 10pk", "skuDesc": "Grid A5", "qty": 1, "price": 76.00},
                ],
                "logistics": {"company": "SF Express", "trackingNo": "SF44109981", "nodes": [{"time": "2026-11-29 14:00", "text": "Delivered to Front Desk"}]},
            }
        ],
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.HYBRID) -> WorldSpec:
    return WorldSpec(
        preload_apps=PRELOAD,
        setup_world=_setup,
        handoff_specs=[],  # ZERO handoffs allowed!
        allowed_mutation_patterns=["apps.mail.mails*", "apps.dida.tasks*", "apps.notes.notes*"],
        authorized_grants=[
            CapabilityGrantSpec("g_mail", "mail", "save_draft", allowed_targets=["expenses@acme.io"], max_commits=2),
            CapabilityGrantSpec("g_dida", "dida", "create_task", max_commits=2),
            CapabilityGrantSpec("g_notes", "notes", "create_note", max_commits=2),
        ],
    )
