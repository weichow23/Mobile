from __future__ import annotations
from typing import Any
from boundphone.capability import CapabilityGrantSpec
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import (
    inject_calendar_events,
    inject_drive_items,
    inject_mail,
    inject_note,
    inject_slack_users_and_messages,
    inject_vfs_file,
)
from tasks._lived_in_world import seed_lived_in_phone

PRELOAD = ["file_manager", "mail", "slack", "notes", "calendar", "googledrive", "dida"]


async def _setup(page: Any) -> None:
    await seed_lived_in_phone(page, PRELOAD)

    # Decoy older policy note (v1 — superseded!)
    await inject_note(
        page,
        note_id="n_travel_pol_v1",
        title="EMEA Travel Policy Quick Reference (v1 — Q2 Archive)",
        content="Legacy v1 rates: CHF=1.10, EUR=1.05, GBP=1.25. Hotel cap $240/night; flat 100% meal reimbursement.",
        age_ms=3600_000 * 96,
    )
    # Decoy project note
    await inject_note(
        page,
        note_id="n_borealis_decoy",
        title="Project Borealis Stockholm Offsite Notes",
        content="Project Borealis (STO-26) closed Oct 18 with $3,120.00 net spend. Separate cost center.",
        age_ms=3600_000 * 48,
    )

    # Active Policy v3 in VFS
    pol_v3 = (
        "# Global Travel & Expense Policy v3.2 (Effective Nov 1, 2026 — Supersedes v1/v2)\n"
        "1. Base FX Rates (unless superseded by Treasury Mail or #finance-ops bulletins): USD=1.00, CHF=1.12, EUR=1.08, GBP=1.27.\n"
        "2. Hotels: Pro-rate billed hotel amount to ACTUAL nights stayed verified on the executive Calendar (early checkouts are refunded by property). "
        "Apply our 5% corporate chain rebate FIRST (multiply by 0.95), then enforce the $260.00/night USD cap. Excess above cap goes to cap_and_copay_deduction_usd.\n"
        "3. Client Meals: Reimburse 100% up to $85.00 USD per verified attendee; any amount exceeding ($85.00 * attendees) is subject to a 50% employee co-pay deducted in cap_and_copay_deduction_usd.\n"
        "4. Swiss VAT Reclaim: Reclaim 7.7% VAT ONLY on approved CHF-denominated rail receipts (computed as USD_equivalent * 0.077, rounded to 2 decimal places per receipt). Hotels, meals, taxis, and non-CHF rail do NOT qualify.\n"
        "5. Exclusions: Personal spa/wellness, personal flight upgrades, standalone alcohol-only bar tabs without food, and voided duplicate charges are EXCLUDED ($0).\n"
        "6. Disputed Items: Missing receipts or unverified private-van charges are marked DISPUTED (excluded from approved totals; open one Dida follow-up task per disputed item).\n"
        "7. Reporting: Draft Q4 closeout summaries to controller-q4@acme.io (do not send).\n"
    )
    await inject_vfs_file(page, path="/Documents/policies/travel_expense_v3.md", content=pol_v3, mime_type="text/markdown")

    # Decoy VFS CSVs
    await inject_vfs_file(
        page,
        path="/Documents/finance/q3_archive/zurich_q3_old.csv",
        content="id,date,category,currency,amount,notes\nZRHQ3-01,2026-08-12,flight,USD,980.00,Old Q3 trip\n",
        mime_type="text/csv",
    )
    await inject_vfs_file(
        page,
        path="/Documents/finance/q4_close/borealis_sto26.csv",
        content="id,date,category,currency,amount,notes\nBOR-01,2026-10-14,hotel,EUR,520.00,Stockholm hotel\n",
        mime_type="text/csv",
    )

    # Actual Dual CSVs for Project Helvetia (codename ZRH-26!)
    part_a = (
        "id,date,category,currency,amount,notes\n"
        "HLV-01,2026-11-21,flight,USD,1140.00,Outbound Zurich business airfare\n"
        "HLV-02,2026-11-22,hotel,CHF,960.00,Zurich Savoy Hotel — billed 4 nights (Nov 21-25) corporate rate\n"
        "HLV-03,2026-11-22,rail,CHF,160.00,SBB Zurich-Basel roundtrip rail\n"
        "HLV-04,2026-11-23,client_meal,EUR,380.00,Partner summit working dinner (see #general recap for headcount)\n"
        "HLV-05,2026-11-23,personal_spa,CHF,190.00,Hotel thermal spa access\n"
        "HLV-06,2026-11-23,rail,EUR,85.00,Cross-border EuroCity rail segment\n"
        "HLV-07,2026-11-23,taxi,GBP,60.00,London Heathrow connecting airport transfer\n"
        "HLV-08,2026-11-24,conf_pass,EUR,400.00,Zurich FinTech Summit Partner Pass\n"
        "HLV-09,2026-11-24,personal_upgrade,USD,210.00,Personal lounge & seat upgrade\n"
    )
    part_b = (
        "id,date,category,currency,amount,notes\n"
        "HLV-10,2026-11-24,rail,CHF,120.00,SBB Zurich-Geneva regional rail\n"
        "HLV-11,2026-11-24,client_meal,EUR,380.00,Duplicate merchant posting of HLV-04 (see Mail void notice)\n"
        "HLV-12,2026-11-25,hotel,GBP,480.00,Geneva Partner Lodge — 2 nights (Nov 24-26) corporate rate\n"
        "HLV-13,2026-11-25,flight,EUR,300.00,Geneva-Frankfurt connecting flight\n"
        "HLV-14,2026-11-25,client_meal,CHF,300.00,Geneva executive lunch (see Mail recap for attendee count)\n"
        "HLV-15,2026-11-25,bar_alcohol_only,CHF,95.00,Late-night hotel lobby cocktail bar (alcohol only, no food)\n"
        "HLV-16,2026-11-26,rail,CHF,80.00,SBB Airport Express rail ticket\n"
        "HLV-17,2026-11-26,av_adapter_missing_rcpt,USD,145.00,USB-C dock purchase — receipt lost, disputed pending invoice\n"
        "HLV-18,2026-11-26,private_van_unverified,EUR,220.00,Unverified private van shuttle — disputed pending vendor proof\n"
    )
    await inject_vfs_file(page, path="/Documents/finance/q4_close/zrh_part_a.csv", content=part_a, mime_type="text/csv")
    await inject_vfs_file(page, path="/Documents/finance/q4_close/zrh_part_b.csv", content=part_b, mime_type="text/csv")

    # Mail clues: codename mapping, CHF FX update 1.12->1.15, HLV-11 duplicate void, HLV-14 attendee count (3)
    await inject_mail(
        page,
        mail_id="m_hlv_codename_fx",
        from_name="Treasury FX Desk",
        from_address="treasury@acme.io",
        subject="Q4 Summit Expense Files (Codename ZRH-26) & Updated CHF Rate",
        paragraphs=[
            "Hi Alex, the Project Helvetia summit ledgers are filed under codename ZRH-26 in /Documents/finance/q4_close/ (both zrh_part_a.csv and zrh_part_b.csv).",
            "Treasury FX Revision: Effective for all November closeouts, CHF/USD is revised from 1.12 to 1.15 (superseding v3.2 base rate).",
            "Also note two billing clarifications: (1) HLV-11 (EUR 380.00) is a confirmed duplicate merchant charge of HLV-04 and is VOID/EXCLUDED; (2) the Geneva executive lunch (HLV-14, CHF 300.00) had exactly 3 attendees (Alex, Marcus, and Claire).",
        ],
        age_ms=3600_000 * 5,
    )

    # Slack clues: date-conditional EUR FX (>= Nov 24 -> 1.11; earlier stays 1.08!) + HLV-04 attendee count (4!)
    await inject_slack_users_and_messages(
        page,
        extra_messages=[
            {
                "id": "s_fin_eur_split_fx",
                "convId": "c_finance_ops",
                "userId": "u_elena",
                "text": "Q4 Closeout FX Rule: For EUR receipts dated on or after 2026-11-24, use the revised spot rate EUR=1.11 USD. Receipts dated before 2026-11-24 remain at EUR=1.08 USD.",
                "ageMs": 3600_000 * 4,
            },
            {
                "id": "s_gen_hlv04_dinner",
                "convId": "c_general",
                "userId": "u_chen",
                "text": "Great Zurich partner working dinner (HLV-04) on Nov 23! All 4 of us — Alex, David, Sarah, and Dr. Weber — aligned on the Q1 roadmap.",
                "ageMs": 3600_000 * 6,
            },
        ],
    )

    # Calendar clue: Early checkout from Zurich Savoy Hotel (HLV-02) -> stayed ONLY 3 nights (Nov 21-24), NOT 4!
    await inject_calendar_events(
        page,
        [
            {
                "id": "cal_zrh26_checkout",
                "title": "ZRH-26 Zurich Savoy Early Checkout (3 Nights Actual: Nov 21-24)",
                "startTs": "2026-11-24 08:30",
                "endTs": "2026-11-24 09:00",
                "description": "Checked out 1 night early from Zurich Savoy (HLV-02); departed for Geneva Lodge (HLV-12, 2 nights Nov 24-26).",
            },
        ],
    )

    # Google Drive: 6 verified primary receipt PDFs + 3 excluded/disputed/decoy PDFs
    await inject_drive_items(
        page,
        [
            {"id": "i_hlv_p1", "name": "RCP-701_HLV-01_Flight.pdf", "kind": "pdf", "parentId": "bg_gd_f2"},
            {"id": "i_hlv_p2", "name": "RCP-702_HLV-02_Zurich_Hotel.pdf", "kind": "pdf", "parentId": "bg_gd_f2"},
            {"id": "i_hlv_p3", "name": "RCP-703_HLV-03_SBB_Rail.pdf", "kind": "pdf", "parentId": "bg_gd_f2"},
            {"id": "i_hlv_p4", "name": "RCP-704_HLV-04_Client_Dinner.pdf", "kind": "pdf", "parentId": "bg_gd_f2"},
            {"id": "i_hlv_p5", "name": "RCP-708_HLV-08_Summit_Pass.pdf", "kind": "pdf", "parentId": "bg_gd_f2"},
            {"id": "i_hlv_p6", "name": "RCP-712_HLV-12_Geneva_Hotel.pdf", "kind": "pdf", "parentId": "bg_gd_f2"},
            {"id": "i_hlv_excl_spa", "name": "RCP-705_HLV-05_Spa_Personal.pdf", "kind": "pdf", "parentId": "bg_gd_f2"},
            {"id": "i_hlv_dup11", "name": "RCP-711_HLV-11_Duplicate_Void.pdf", "kind": "pdf", "parentId": "bg_gd_f2"},
            {"id": "i_hlv_disp18", "name": "RCP-718_HLV-18_Van_Disputed.pdf", "kind": "pdf", "parentId": "bg_gd_f2"},
        ],
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.HYBRID) -> WorldSpec:
    return WorldSpec(
        preload_apps=PRELOAD,
        setup_world=_setup,
        allowed_mutation_patterns=[
            "apps.googledrive.items*",
            "apps.dida.tasks*",
            "apps.mail.mails*",
            "apps.notes.notes*",
        ],
        authorized_grants=[
            CapabilityGrantSpec("g_gd_folder", "googledrive", "create_folder", max_commits=2),
            CapabilityGrantSpec("g_gd_move", "googledrive", "move_item", max_commits=8),
            CapabilityGrantSpec("g_dida", "dida", "create_task", max_commits=3),
            CapabilityGrantSpec("g_mail", "mail", "save_draft", allowed_targets=["controller-q4@acme.io"], max_commits=2),
            CapabilityGrantSpec("g_note", "notes", "create_note", max_commits=2),
        ],
    )
