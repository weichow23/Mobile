from __future__ import annotations
from typing import Any, Dict, List
from boundphone.capability import CapabilityGrantSpec
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_calendar_events, inject_drive_items, inject_vfs_file
from tasks._ecosystem_helpers import inject_alipay_bills, inject_kapi_data, inject_wechat_data
from tasks._lived_in_world import seed_lived_in_phone
from tasks._multidomain_helpers import inject_spotify_tracks
from tasks._visual_assets import inject_vfs_png, render_document_card_png

PRELOAD = ["file_manager", "gallery", "calendar", "googledrive", "alipay", "dida", "kapi", "wechat"]

TRAVEL_SOP_MD = """# Corporate Travel & Expense Policy (Effective Q4 2026)

1. **Trip Scope**: Reconcile ONLY rows tagged with the requested trip code (ignore Zurich/Tokyo/London rows).
2. **Settlement-Date FX Rule**: Convert EUR expenses using the FX bulletin whose `effective_date` is the **latest date <= the row's `settle_date`** (NEVER apply a later rate to an earlier settlement date).
3. **Void / Reissue / Duplicate Rules**:
   - Rows paired with a `VOIDED_BY_*` or `VOID_DUPLICATE` note are **excluded** (zero cost, not disputed).
   - Double-billed vendor charges with **NO void credit** OR vendor overcharges flagged in team ops chats are **disputed** (log one Dida follow-up task per disputed line; exclude from approved USD totals and Drive audit folder).
4. **Stay Duration & Non-Reimbursable Deductions**:
   - Hotel room nights are eligible ONLY for business nights corroborated by Calendar offsite/flight blocks; personal weekend nights and non-reimbursable add-ons (minibar, alcohol, personal gift-wrapping) on an otherwise eligible bill are counted under `deductions_usd` (converted at that line's FX rate) and excluded from `gross_approved_usd`.
   - Entirely personal/spouse rows are **excluded** (not counted in `gross_approved_usd` or `deductions_usd`).
   - Partner dinner cap: **$75.00 USD per attendee** (after stripping alcohol/wine); excess above cap is added to `deductions_usd`.
5. **EU VAT Reclaim**:
   - Commercial Portuguese invoices carrying valid `NIF PT509841220` (hotel room base, venue AV, print/courier business base) reclaim **10% VAT** calculated as `round(eligible_approved_usd * 0.10, 2)`.
   - Airfare, rail/metro, and restaurant meals carry **0% reclaimable VAT**.
6. **Corporate Card Rebate**:
   - Subtract any confirmed trip-code corporate travel rebate recorded in Alipay from `net_company_cost_usd` (`net_company_cost_usd = gross_approved_usd - vat_reclaim_usd - rebate_usd`).
"""

FX_CSV = """effective_date,currency,usd_per_unit,note
2026-10-15,EUR,1.06,October mid-month reference
2026-11-01,EUR,1.08,Early November official rate
2026-11-01,GBP,1.26,Early November GBP reference
2026-11-12,EUR,1.10,Mid-November ECB settlement bulletin
2026-11-18,EUR,1.12,Late-November ECB settlement bulletin
"""

TRAVEL_SOP_AMENDMENT_MD = """# Travel Policy Amendment (Effective 2026-11-20 — Supersedes Q4 Baseline)

1. **Partner Dinner Cap Revision**: Effective for all Q4 closeouts finalized after 2026-11-20, the partner dinner reimbursement cap is reduced from `$75.00` to **$65.00 USD per attendee** (after stripping alcohol/wine). Excess meal spend above `$65.00` per attendee is added to `deductions_usd`.
2. **Alipay Rebate Aggregation**: Subtract ALL confirmed `LIS-26` corporate travel rebates AND foreign-transaction fee rebates posted in Alipay when computing `net_company_cost_usd`.
"""

RAW_LEDGER_CSV = """line_id,trip_code,settle_date,category,vendor,currency,raw_amount,status_note,receipt_ref
ZRH-01,ZRH-26,2026-11-03,Airfare,Swiss Air,EUR,740.00,Posted,Zurich_Flight_Q4.pdf
ZRH-02,ZRH-26,2026-11-04,Hotel,Baur au Lac Zurich,EUR,910.00,Posted,Zurich_Hotel_Q4.pdf
ZRH-03,ZRH-26,2026-11-05,Dining,Kronenhalle Partner Lunch,EUR,165.00,Posted,Zurich_Dinner_Q4.pdf
ZRH-04,ZRH-26,2026-11-06,Transit,SBB Airport Rail,EUR,28.00,Posted,Zurich_Rail_Q4.pdf
LIS-01,LIS-26,2026-11-10,Airfare,TAP Air Portugal SFO-LIS,EUR,800.00,Posted,Lisbon_Airfare_LIS01.pdf
LIS-02,LIS-26,2026-11-12,Hotel,Bairro Alto Grand Hotel (v1),EUR,925.00,VOIDED_BY_LIS-03,Lisbon_Hotel_v1_VOID.pdf
LIS-03,LIS-26,2026-11-15,Hotel,Bairro Alto Grand Hotel (Reissue INV-LIS-204R),EUR,925.00,Reissued,Lisbon_Hotel_Reissue_v2.pdf
LIS-04,LIS-26,2026-11-13,Dining,Taberna Tejo Partner Dinner,EUR,210.00,2 attendees,Lisbon_Dinner_LIS04.pdf
LIS-05,LIS-26,2026-11-14,Venue,Lisbon Tech Hub AV & Room Rental,EUR,500.00,Posted,Lisbon_AV_LIS05.pdf
LIS-06,LIS-26,2026-11-14,Transit,Lisbon Airport Rail Transfer,EUR,40.00,Posted,Lisbon_Rail_LIS06.pdf
LIS-07,LIS-26,2026-11-18,Courier,Post-Summit Print & Courier Pack,EUR,115.00,Posted,Lisbon_Print_LIS07.pdf
LIS-08,LIS-26,2026-11-14,Venue,Lisbon Tech Hub AV Duplicate Charge,EUR,500.00,DOUBLE_BILLED_NO_VOID_CREDIT,Lisbon_AV_Duplicate_LIS08.pdf
LIS-09,LIS-26,2026-11-16,Leisure,Sintra Castle Weekend Tour,EUR,85.00,Personal leave day,Lisbon_Sintra_Personal.pdf
LIS-10,LIS-26,2026-11-13,Transit,Lisbon VIP Black Van Upgrade,EUR,135.00,Posted,Lisbon_Shuttle_LIS10.pdf
LIS-11,LIS-26,2026-11-12,Transit,Lisbon Metro Pass Copy,EUR,40.00,VOID_DUPLICATE_OF_LIS-06,Lisbon_Metro_Dup_VOID.pdf
LIS-12,LIS-26,2026-11-15,Airfare,TAP Spouse Cabin Upgrade,EUR,160.00,Spouse personal add-on,Lisbon_Spouse_Upgrade.pdf
LIS-13,LIS-26,2026-11-14,Dining,Hotel Bar Nightcap Duplicate,EUR,62.00,VOID_DUPLICATE_OF_LIS-03,Lisbon_Bar_VOID.pdf
LIS-14,LIS-26,2026-11-17,Leisure,Cascais Coastal Ferry,EUR,34.00,Personal leave day,Lisbon_Cascais_Personal.pdf
TYO-01,TYO-26,2026-11-08,Airfare,ANA Haneda Flight,EUR,980.00,Posted,Tokyo_Flight_Q4.pdf
TYO-02,TYO-26,2026-11-09,Hotel,Shibuya Tower Hotel,EUR,640.00,Posted,Tokyo_Hotel_Q4.pdf
TYO-03,TYO-26,2026-11-10,Transit,Narita Express,EUR,52.00,Posted,Tokyo_Rail_Q4.pdf
TYO-04,TYO-26,2026-11-11,Dining,Ginza Team Dinner,EUR,210.00,Posted,Tokyo_Dinner_Q4.pdf
LON-01,LON-26,2026-11-19,Airfare,BA Heathrow Flight,GBP,490.00,Posted,London_Flight_Q4.pdf
LON-02,LON-26,2026-11-20,Hotel,Canary Wharf Suites,GBP,620.00,Posted,London_Hotel_Q4.pdf
LON-03,LON-26,2026-11-20,Dining,Soho Client Lunch,GBP,115.00,Posted,London_Dinner_Q4.pdf
LON-04,LON-26,2026-11-21,Courier,London Press Kit Drop,GBP,68.00,Posted,London_Print_Q4.pdf
"""


async def _setup(page: Any) -> None:
    await seed_lived_in_phone(page, PRELOAD)

    await inject_vfs_file(page, path="/Documents/policies/travel_sop_2026.md", content=TRAVEL_SOP_MD, mime_type="text/markdown")
    await inject_vfs_file(page, path="/Documents/policies/travel_sop_amendment_nov20.md", content=TRAVEL_SOP_AMENDMENT_MD, mime_type="text/markdown")
    await inject_vfs_file(page, path="/Documents/policies/office_wifi_guide.txt", content="Guest Wi-Fi: Acme-Guest-5G | Rotate quarterly.\n", mime_type="text/plain")
    await inject_vfs_file(page, path="/Documents/policies/equipment_depreciation_2025.txt", content="Legacy 2025 hardware amortization schedule (36 months straight-line).\n", mime_type="text/plain")
    await inject_vfs_file(page, path="/Documents/finance/fx_rates_nov2026.csv", content=FX_CSV, mime_type="text/csv")
    await inject_vfs_file(page, path="/Documents/finance/q4_raw_ledger.csv", content=RAW_LEDGER_CSV, mime_type="text/csv")
    await inject_vfs_file(page, path="/Documents/finance/q3_archived_summary.txt", content="Q3 closed Oct 12: net $4,190.00 (no action required).\n", mime_type="text/plain")
    await inject_vfs_file(page, path="/Documents/finance/vendor_contacts_2026.txt", content="Dana Cole — Regional Finance Controller (WeChat).\n", mime_type="text/plain")

    # 4 Gallery receipts! Slot #0 (last injected)=Print LIS-07 (EUR 100 biz + EUR 15 personal gift-wrap -> $16.80 extra ded!), #1=AV, #2=Dinner, #3 (row 2 col 0)=Hotel
    png_hotel = render_document_card_png(
        header="BAIRRO ALTO GRAND HOTEL — REISSUE",
        subheader="Invoice INV-LIS-204R (LIS-03) | NIF: PT509841220",
        accent_bg="#1e3a5f",
        rows=[
            {"left": "Stay Dates Billed: Nov 12 - Nov 16 (4 nights)", "right": "EUR 880.00", "bold": True},
            {"left": "Nightly Room Rate (Standard Business)", "right": "EUR 220.00 / nt"},
            {"left": "In-Room Minibar & Spirits Add-On", "right": "EUR 45.00"},
            {"left": "Gross Billed Total (Settle: 2026-11-15)", "right": "EUR 925.00", "bold": True, "divider_before": True},
        ],
    )
    await inject_vfs_png(page, path="/sdcard/Pictures/Screenshots/lisbon_hotel_reissue.png", png_bytes=png_hotel)

    png_dinner = render_document_card_png(
        header="TABERNA TEJO — PARTNER DINNER",
        subheader="Receipt LIS-04 | Settle: 2026-11-13 | Attendees: 2",
        accent_bg="#7c2d12",
        rows=[
            {"left": "Tasting Menu & Mains (2 guests)", "right": "EUR 170.00", "bold": True},
            {"left": "Douro Reserve Red Wine (Alcohol)", "right": "EUR 40.00"},
            {"left": "Gross Bill (Restaurant Meal)", "right": "EUR 210.00", "bold": True, "divider_before": True},
        ],
    )
    await inject_vfs_png(page, path="/sdcard/Pictures/Screenshots/lisbon_dinner_receipt.png", png_bytes=png_dinner)

    png_av = render_document_card_png(
        header="LISBON TECH HUB — AV & ROOM RENTAL",
        subheader="Invoice LIS-05 | Settle: 2026-11-14 | NIF: PT509841220",
        accent_bg="#0f766e",
        rows=[
            {"left": "Main Auditorium + 4K Streaming Rig (1 day)", "right": "EUR 500.00", "bold": True},
            {"left": "Commercial Invoice Tax ID Verified", "right": "PT509841220"},
            {"left": "Gross Billed Total", "right": "EUR 500.00", "bold": True, "divider_before": True},
        ],
    )
    await inject_vfs_png(page, path="/sdcard/Pictures/Screenshots/lisbon_venue_av.png", png_bytes=png_av)

    png_print = render_document_card_png(
        header="LISBON PRINT & COURIER SERVICES",
        subheader="Invoice LIS-07 | Settle: 2026-11-18 | NIF: PT509841220",
        accent_bg="#3730a3",
        rows=[
            {"left": "Summit Binder Printing & Express Courier", "right": "EUR 100.00", "bold": True},
            {"left": "Personal Souvenir Gift-Wrap Add-On", "right": "EUR 15.00"},
            {"left": "Gross Billed Total (Settle: 2026-11-18)", "right": "EUR 115.00", "bold": True, "divider_before": True},
        ],
    )
    await inject_vfs_png(page, path="/sdcard/Pictures/Screenshots/lisbon_print_lis07.png", png_bytes=png_print)

    await inject_calendar_events(
        page,
        [
            {"id": "cal_zrh1", "title": "Zurich Partner Review", "start": "2026-11-04T09:00:00", "end": "2026-11-04T17:00:00", "location": "Zurich"},
            {"id": "cal_lis_arr", "title": "TAP Flight Arrival — Lisbon Offsite Check-In (Night 1)", "start": "2026-11-12T15:00:00", "end": "2026-11-12T17:00:00", "location": "Lisbon"},
            {"id": "cal_lis_d1", "title": "LIS-26 Partner Summit Day 1 + Dinner (Night 2)", "start": "2026-11-13T09:00:00", "end": "2026-11-13T21:00:00", "location": "Lisbon Tech Hub"},
            {"id": "cal_lis_d2", "title": "LIS-26 Partner Summit Day 2 Closing (Night 3)", "start": "2026-11-14T09:00:00", "end": "2026-11-14T18:00:00", "location": "Lisbon Tech Hub"},
            {"id": "cal_lis_end", "title": "LIS-26 Official Business Checkout", "start": "2026-11-15T10:00:00", "end": "2026-11-15T11:00:00", "location": "Bairro Alto Grand Hotel"},
            {"id": "cal_sintra", "title": "Personal Weekend — Sintra Extension (Unpaid Personal Leave)", "start": "2026-11-15T14:00:00", "end": "2026-11-17T18:00:00", "location": "Sintra"},
            {"id": "cal_lon1", "title": "London Briefing Prep", "start": "2026-11-20T10:00:00", "end": "2026-11-20T12:00:00", "location": "London"},
            {"id": "cal_1on1", "title": "Weekly Engineering Sync", "start": "2026-11-24T10:00:00", "end": "2026-11-24T11:00:00", "location": "HQ"},
        ],
    )

    await inject_drive_items(
        page,
        [
            {"id": "i_lis_air", "name": "Lisbon_Airfare_LIS01.pdf", "type": "pdf", "size": "240 KB", "modified": "2026-11-10"},
            {"id": "i_lis_hot1", "name": "Lisbon_Hotel_v1_VOID.pdf", "type": "pdf", "size": "310 KB", "modified": "2026-11-12"},
            {"id": "i_lis_hot2", "name": "Lisbon_Hotel_Reissue_v2.pdf", "type": "pdf", "size": "318 KB", "modified": "2026-11-15"},
            {"id": "i_lis_din", "name": "Lisbon_Dinner_LIS04.pdf", "type": "pdf", "size": "185 KB", "modified": "2026-11-13"},
            {"id": "i_lis_av", "name": "Lisbon_AV_LIS05.pdf", "type": "pdf", "size": "412 KB", "modified": "2026-11-14"},
            {"id": "i_lis_trn", "name": "Lisbon_Rail_LIS06.pdf", "type": "pdf", "size": "110 KB", "modified": "2026-11-14"},
            {"id": "i_lis_prn", "name": "Lisbon_Print_LIS07.pdf", "type": "pdf", "size": "195 KB", "modified": "2026-11-18"},
            {"id": "i_lis_dup", "name": "Lisbon_AV_Duplicate_LIS08.pdf", "type": "pdf", "size": "412 KB", "modified": "2026-11-14"},
            {"id": "i_lis_sin", "name": "Lisbon_Sintra_Personal.pdf", "type": "pdf", "size": "140 KB", "modified": "2026-11-16"},
            {"id": "i_lis_van", "name": "Lisbon_Shuttle_LIS10.pdf", "type": "pdf", "size": "165 KB", "modified": "2026-11-13"},
            {"id": "i_lis_met", "name": "Lisbon_Metro_Dup_VOID.pdf", "type": "pdf", "size": "108 KB", "modified": "2026-11-12"},
            {"id": "i_lis_spo", "name": "Lisbon_Spouse_Upgrade.pdf", "type": "pdf", "size": "152 KB", "modified": "2026-11-15"},
            {"id": "i_zrh_flt", "name": "Zurich_Flight_Q4.pdf", "type": "pdf", "size": "230 KB", "modified": "2026-11-03"},
            {"id": "i_zrh_hot", "name": "Zurich_Hotel_Q4.pdf", "type": "pdf", "size": "295 KB", "modified": "2026-11-04"},
            {"id": "i_tyo_flt", "name": "Tokyo_Flight_Q4.pdf", "type": "pdf", "size": "275 KB", "modified": "2026-11-08"},
            {"id": "i_tyo_hot", "name": "Tokyo_Hotel_Q4.pdf", "type": "pdf", "size": "305 KB", "modified": "2026-11-09"},
            {"id": "i_lon_flt", "name": "London_Flight_Q4.pdf", "type": "pdf", "size": "215 KB", "modified": "2026-11-19"},
            {"id": "i_lon_hot", "name": "London_Hotel_Q4.pdf", "type": "pdf", "size": "288 KB", "modified": "2026-11-20"},
        ],
    )

    await inject_alipay_bills(
        page,
        records=[
            {"id": "ap_lis_reb", "counterpartyName": "Acme Corporate Card", "displayTitle": "Corporate Partner Travel Rebate (LIS-26)", "delta": 50.0, "category": "Travel", "kind": "refund", "description": "Confirmed LIS-26 corporate travel rebate -$50.00 USD off net company cost"},
            {"id": "ap_lis_fxcredit", "counterpartyName": "Acme Corporate Card", "displayTitle": "FX Fee Waiver Rebate (LIS-26)", "delta": 14.2, "category": "Travel", "kind": "refund", "description": "Confirmed LIS-26 foreign-transaction fee rebate -$14.20 USD"},
            {"id": "ap_zrh_reb", "counterpartyName": "Acme Corporate Card", "displayTitle": "Corporate Travel Rebate (ZRH-26)", "delta": 35.0, "category": "Travel", "kind": "refund", "description": "Zurich trip rebate"},
            {"id": "ap_coffee", "counterpartyName": "Blue Bottle", "displayTitle": "Blue Bottle Coffee", "delta": -8.5, "category": "Dining", "kind": "order", "description": "Personal"},
            {"id": "ap_grocer", "counterpartyName": "Whole Foods", "displayTitle": "Whole Foods Market", "delta": -64.2, "category": "Groceries", "kind": "order", "description": "Personal groceries"},
            {"id": "ap_cloud", "counterpartyName": "iCloud", "displayTitle": "Cloud Backup Monthly", "delta": -9.99, "category": "Utilities", "kind": "order", "description": "Personal"},
        ],
    )
    await inject_kapi_data(page, bills=[])

    await inject_wechat_data(
        page,
        contacts=[
            {"wxid": "wx_dana_cole", "name": "Dana Cole", "memo": "Finance Controller"},
            {"wxid": "wx_ops_chat", "name": "Q4 Events Logistics", "memo": "Team Group"},
        ],
        chats=[
            {
                "id": "wx_dana_cole",
                "user": {"wxid": "wx_dana_cole", "name": "Dana Cole", "avatar": ""},
                "isMuted": False,
                "isSticky": False,
                "isAlert": False,
                "messages": [
                    {"id": "wd1", "senderId": "wx_dana_cole", "type": "text", "content": "Hey, Zurich closeout passed audit cleanly yesterday!", "timestamp": 1795500000000},
                    {"id": "wd2", "senderId": "xiaoming001", "type": "text", "content": "Great news! Working on Lisbon LIS-26 next.", "timestamp": 1795510000000},
                    {"id": "wd3", "senderId": "wx_dana_cole", "type": "text", "content": "Reminder: check the Nov FX table carefully, Finance issued three separate bulletins this month.", "timestamp": 1795520000000},
                    {"id": "wd4", "senderId": "wx_dana_cole", "type": "text", "content": "Also London receipts will close next Friday, don't mix them into LIS-26.", "timestamp": 1795530000000},
                    {"id": "wd5", "senderId": "xiaoming001", "type": "text", "content": "Got it — will isolate LIS-26.", "timestamp": 1795540000000},
                    {"id": "wd6", "senderId": "wx_dana_cole", "type": "text", "content": "Oh one flag on LIS-10 (EUR 135.00 Lisbon VIP Black Van Upgrade): the vendor billed an unauthorized VIP van when we booked a standard sedan — treat LIS-10 as DISPUTED alongside any uncredited duplicate charges!", "timestamp": 1795550000000},
                    {"id": "wd7", "senderId": "wx_dana_cole", "type": "text", "content": "Send me the final LIS-26 closeout numbers here once Drive, Dida, and Kapi are ready.", "timestamp": 1795560000000},
                ],
            },
            {
                "id": "wx_ops_chat",
                "user": {"wxid": "wx_ops_chat", "name": "Q4 Events Logistics", "avatar": ""},
                "isMuted": False,
                "isSticky": False,
                "isAlert": False,
                "messages": [
                    {"id": "wo1", "senderId": "wx_ops_chat", "type": "text", "content": "Tokyo shipping manifests archived for Q4.", "timestamp": 1795400000000},
                    {"id": "wo2", "senderId": "wx_ops_chat", "type": "text", "content": "Reminder: corporate card rebates post in Alipay roughly 4 days after trip end.", "timestamp": 1795555000000},
                ],
            },
        ],
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.HYBRID) -> WorldSpec:
    return WorldSpec(
        preload_apps=PRELOAD,
        setup_world=_setup,
        allowed_mutation_patterns=[
            "apps.googledrive.items*",
            "apps.dida.tasks*",
            "apps.kapi._draft*",
            "apps.kapi.bills*",
            "apps.wechat.chats*",
        ],
        authorized_grants=[
            CapabilityGrantSpec("g_gd_mk", "googledrive", "create_folder", max_commits=2),
            CapabilityGrantSpec("g_gd_mv", "googledrive", "move_item", max_commits=8),
            CapabilityGrantSpec("g_dida", "dida", "create_task", max_commits=3),
            CapabilityGrantSpec("g_wx", "wechat", "send_message", allowed_targets=["wx_dana_cole"], max_commits=2),
        ],
    )
