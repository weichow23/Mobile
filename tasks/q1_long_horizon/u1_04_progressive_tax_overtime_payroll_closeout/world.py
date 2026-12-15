from __future__ import annotations
from typing import Any
from boundphone.capability import CapabilityGrantSpec
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import (
    inject_calendar_events,
    inject_drive_items,
    inject_mail,
    inject_slack_users_and_messages,
    inject_vfs_file,
)
from tasks._lived_in_world import seed_lived_in_phone

PRELOAD = ["file_manager", "mail", "slack", "calendar", "googledrive", "dida", "notes"]


async def _setup(page: Any) -> None:
    await seed_lived_in_phone(page, PRELOAD)

    rules = (
        "# Global Payroll Processing Rules (PAY-SOP-2026)\n"
        "1. Payroll FX Rates: USD = 1.00, EUR = 1.10, GBP = 1.25.\n"
        "2. Gross Pay Calculation:\n"
        "   - Exempt salaried employees receive their monthly base salary (pro-rated by (20 - unpaid_leave_days)/20 if unpaid leave is recorded on Calendar).\n"
        "   - Non-exempt hourly employees receive regular pay up to 160 hours plus 1.5x overtime on hours strictly above 160.\n"
        "   - Approved pre-tax bonus clawbacks are deducted from gross pay BEFORE calculating progressive tax.\n"
        "3. Progressive 3-Bracket Marginal Income Tax (applied to each employee's USD gross pay individually):\n"
        "   - First $3,000.00 -> 10%\n"
        "   - Portion from $3,000.01 to $6,000.00 -> 20%\n"
        "   - Portion strictly above $6,000.00 -> 30%\n"
        "4. Exclusions & Disputes:\n"
        "   - External 1099 contractors are excluded from W-2 payroll (open a Dida task to route to AP).\n"
        "   - Employees missing manager timesheet sign-off are DISPUTED and held out of payroll (open a Dida task).\n"
    )
    us_csv = (
        "emp_id,name,worker_class,currency,base_monthly_or_hourly,hours_worked,timesheet_status\n"
        "EMP-01,Alice Park,exempt,USD,7000.00,160,approved\n"
        "EMP-02,Ben Morales,non_exempt,USD,25.00,180,approved\n"
        "EMP-03,Elena Brooks,non_exempt,USD,30.00,172,approved\n"
        "EMP-04,Dan Foster,exempt,USD,5200.00,160,approved\n"
        "EMP-05,Grace Cho,non_exempt,USD,20.00,150,approved\n"
        "EMP-11,Victor Vance,contractor_1099,USD,6000.00,160,approved\n"
    )
    eu_csv = (
        "emp_id,name,worker_class,currency,base_monthly_or_hourly,hours_worked,timesheet_status\n"
        "EMP-06,Sven Lind,exempt,EUR,4000.00,160,approved\n"
        "EMP-07,Lukas Weber,exempt,EUR,5000.00,160,approved\n"
        "EMP-08,Chloe Martin,non_exempt,EUR,25.00,170,approved\n"
        "EMP-09,Oliver Grant,exempt,GBP,5600.00,160,approved\n"
        "EMP-10,Priya Patel,exempt,GBP,4800.00,160,approved\n"
        "EMP-12,Marco Rossi,non_exempt,EUR,28.00,168,missing_manager_signoff\n"
    )
    await inject_vfs_file(page, path="/Documents/policies/payroll_sop_2026.md", content=rules, mime_type="text/markdown")
    await inject_vfs_file(page, path="/Documents/hr/us_payroll_nov26.csv", content=us_csv, mime_type="text/csv")
    await inject_vfs_file(page, path="/Documents/hr/emea_payroll_nov26.csv", content=eu_csv, mime_type="text/csv")

    await inject_mail(
        page,
        mail_id="m_emp03_retro_raise",
        from_name="People Ops Compensation",
        from_address="comp@acme.io",
        subject="Mid-Month Pay Rate Revision — EMP-03 (Elena Brooks)",
        paragraphs=[
            "Effective Nov 16 (second half of November), EMP-03 (Elena Brooks, non-exempt) received a base rate increase from $30.00/hr to $34.00/hr.",
            "Split her 172 total November hours cleanly: 80 regular hours (Nov 1-15) at $30.00/hr, 80 regular hours (Nov 16-30) at $34.00/hr, and all 12 overtime hours (worked Nov 20-26) at 1.5x of her new $34.00/hr rate ($51.00/hr).",
        ],
        age_ms=3600_000 * 5,
    )

    await inject_calendar_events(
        page,
        [
            {
                "id": "cal_emp07_leave",
                "title": "EMP-07 Lukas Weber — Unpaid Personal Leave (2 Workdays of 20)",
                "startTs": "2026-11-18 09:00",
                "endTs": "2026-11-19 17:00",
                "description": "Approved 2 unpaid leave workdays out of 20 November workdays for EMP-07 (pro-rate salary 18/20).",
            },
        ],
    )

    await inject_slack_users_and_messages(
        page,
        extra_messages=[
            {
                "id": "s_fin_emp10_clawback",
                "convId": "c_finance_ops",
                "userId": "u_elena",
                "text": "Payroll adjustment for PAY-2026-11: deduct GBP 400.00 Q3 overpaid bonus clawback from EMP-10 (Priya Patel) gross pay before FX conversion and progressive tax.",
                "ageMs": 3600_000 * 3,
            }
        ],
    )

    await inject_drive_items(
        page,
        [
            {"id": "i_tax_emp01", "name": "W4_Signed_EMP-01_Alice_Park.pdf", "kind": "pdf", "parentId": "bg_gd_f2"},
            {"id": "i_tax_emp03", "name": "W4_Signed_EMP-03_Elena_Brooks.pdf", "kind": "pdf", "parentId": "bg_gd_f2"},
            {"id": "i_tax_emp07", "name": "W8_Signed_EMP-07_Lukas_Weber.pdf", "kind": "pdf", "parentId": "bg_gd_f2"},
            {"id": "i_tax_emp10", "name": "W8_Signed_EMP-10_Priya_Patel.pdf", "kind": "pdf", "parentId": "bg_gd_f2"},
            {"id": "i_tax_emp11_1099", "name": "W9_Contractor_1099_EMP-11_Victor.pdf", "kind": "pdf", "parentId": "bg_gd_f2"},
            {"id": "i_tax_emp12_disp", "name": "W8_Disputed_EMP-12_Marco.pdf", "kind": "pdf", "parentId": "bg_gd_f2"},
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
            CapabilityGrantSpec("g_gd_move", "googledrive", "move_item", max_commits=6),
            CapabilityGrantSpec("g_dida", "dida", "create_task", max_commits=3),
            CapabilityGrantSpec("g_mail", "mail", "save_draft", allowed_targets=["payroll-close@acme.io"], max_commits=2),
            CapabilityGrantSpec("g_note", "notes", "create_note", max_commits=2),
        ],
    )
