from __future__ import annotations
import json
from typing import Any
from boundphone.capability import CapabilityGrantSpec
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import (
    inject_calendar_events,
    inject_daysmatter_events,
    inject_drive_items,
    inject_mail,
    inject_slack_users_and_messages,
    inject_vfs_file,
)
from tasks._lived_in_world import seed_lived_in_phone

PRELOAD = ["file_manager", "mail", "slack", "calendar", "googledrive", "daysmatter", "dida", "notes"]


async def _setup(page: Any) -> None:
    await seed_lived_in_phone(page, PRELOAD)

    dag = json.dumps(
        {
            "incident_id": "INC-904",
            "dependencies": {
                "edge-gw": ["checkout-api"],
                "checkout-api": ["payment-core", "tax-calc"],
                "payment-core": ["ledger-db", "fraud-ml"],
                "tax-calc": ["rate-cache"],
                "ledger-db": ["wal-storage"],
                "fraud-ml": [],
                "rate-cache": [],
                "wal-storage": [],
            },
            "sla_policy": {
                "tier_30_to_59_min_pct": 10,
                "tier_60_to_89_min_pct": 20,
                "tier_90_plus_min_pct": 35,
                "rule": "Compute exact UTC union of all outage alert intervals, subtract exact UTC intersection with the union of all scheduled maintenance windows (Calendar, #release, and ops log). Customers whose subscribed service depends transitively on the root-cause service qualify unless excluded by a signed Drive SLA waiver addendum.",
            },
        },
        indent=2,
    )
    alerts_log = (
        "# INC-904 Multi-Region Outage Alert Stream (Mixed Timezones!)\n"
        "ALERT-01 [UTC]: 2026-11-28 23:40 UTC to 2026-11-29 00:15 UTC | service=checkout-api | symptom=504 upstream timeout\n"
        "ALERT-02 [PST, UTC-8]: 2026-11-28 16:05 PST to 2026-11-28 16:35 PST | service=payment-core | symptom=ledger pool exhausted\n"
        "ALERT-03 [CET, UTC+1]: 2026-11-29 01:25 CET to 2026-11-29 01:58 CET | service=ledger-db | symptom=WAL append stalled waiting on wal-storage\n"
        "ALERT-04 [UTC]: 2026-11-29 01:10 UTC to 2026-11-29 01:42 UTC | service=wal-storage | symptom=fsync deadlock after commit 9f3c7e1b\n"
        "ALERT-05 [PST, UTC-8]: 2026-11-28 17:30 PST to 2026-11-28 17:55 PST | service=edge-gw | symptom=502 downstream cascade\n"
        "ALERT-06 [CET, UTC+1]: 2026-11-29 02:45 CET to 2026-11-29 03:08 CET | service=wal-storage | symptom=tail recovery stall (commit 9f3c7e1b)\n"
        "ALERT-07 [PST, UTC-8]: 2026-11-28 15:50 PST to 2026-11-28 16:10 PST | service=checkout-api | symptom=initial burst (nested)\n"
        "\n"
        "# Scheduled Maintenance Window M3 (EU Region Log — CET, UTC+1)\n"
        "MAINT-M3 [CET, UTC+1]: 2026-11-29 02:52 CET to 2026-11-29 03:20 CET | Planned WAL snapshot compaction\n"
    )
    await inject_vfs_file(page, path="/Documents/ops/mesh_service_dag.json", content=dag, mime_type="application/json")
    await inject_vfs_file(page, path="/Documents/ops/inc904_alerts.log", content=alerts_log, mime_type="text/plain")

    # Maintenance Window M1 (Calendar, EST UTC-5: 2026-11-28 19:15 - 19:35 EST = 2026-11-29 00:15 - 00:35 UTC)
    await inject_calendar_events(
        page,
        [
            {
                "id": "cal_maint_m1",
                "title": "Scheduled Maintenance M1 — Mesh Cert Rotation (19:15-19:35 EST / UTC-5)",
                "startTs": "2026-11-28 19:15",
                "endTs": "2026-11-28 19:35",
                "description": "Approved maintenance window M1: 2026-11-28 19:15 to 19:35 EST (UTC-5).",
            },
        ],
    )

    # Maintenance Window M2 (Slack #eng-releases, UTC: 2026-11-29 00:28 - 00:48 UTC) + noisy surface alert in #incidents
    await inject_slack_users_and_messages(
        page,
        extra_messages=[
            {
                "id": "s_inc904_surface",
                "convId": "c_incidents",
                "userId": "u_chen",
                "text": "INC-904 root cause confirmed 3 hops down in wal-storage (commit 9f3c7e1b fsync deadlock); checkout-api/payment-core/edge-gw timeouts were pure downstream cascades, while rate-cache & tax-calc stayed 100% healthy.",
                "ageMs": 3600_000 * 3,
            },
            {
                "id": "s_maint_m2",
                "convId": "c_release",
                "userId": "u_sarah",
                "text": "Approved Scheduled Maintenance M2 (UTC): 2026-11-29 00:28 UTC to 2026-11-29 00:48 UTC for ledger index compaction (partially overlaps M1 EST window).",
                "ageMs": 3600_000 * 6,
            },
        ],
    )

    # Mail: 6 Enterprise Customers table
    await inject_mail(
        page,
        mail_id="m_inc904_customers",
        from_name="Enterprise Account Ops",
        from_address="acct-ops@acme.io",
        subject="INC-904 Customer SLA Contract Ledger (6 Accounts)",
        paragraphs=[
            "Enterprise SLA contracts for INC-904 review (verify any signed SLA waiver addenda in Google Drive):",
            "1) AcmeBank | Service: checkout-api | Monthly Fee: $18,000 | YTD Credits Used: $4,200 | Annual Cap: $7,000",
            "2) HeliosPay | Service: payment-core | Monthly Fee: $22,000 | YTD Credits Used: $1,000 | Annual Cap: $10,000",
            "3) NordicGrid | Service: ledger-db | Monthly Fee: $14,000 | YTD Credits Used: $3,500 | Annual Cap: $6,000",
            "4) VanguardFX | Service: edge-gw | Monthly Fee: $25,000 | YTD Credits Used: $0 | Annual Cap: $12,000",
            "5) BorealTax | Service: rate-cache | Monthly Fee: $16,000 | YTD Credits Used: $0 | Annual Cap: $8,000",
            "6) CrestRetail | Service: checkout-api | Monthly Fee: $12,000 | YTD Credits Used: $500 | Annual Cap: $5,000",
        ],
        age_ms=3600_000 * 2,
    )

    # Google Drive: VanguardFX signed SLA Waiver Addendum for wal-storage incidents -> $0 payout!
    await inject_drive_items(
        page,
        [
            {"id": "i_vanguard_waiver", "name": "VanguardFX_SLA_Waiver_Addendum_wal-storage_Exempt.pdf", "kind": "pdf", "parentId": "bg_gd_f2"},
        ],
    )

    await inject_daysmatter_events(
        page,
        [
            {"id": "dm_mesh_freeze", "title": "INC-904 Mesh Deploy Freeze", "targetDate": "2026-12-03", "notebookId": "nb_work"},
        ],
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.HYBRID) -> WorldSpec:
    return WorldSpec(
        preload_apps=PRELOAD,
        setup_world=_setup,
        allowed_mutation_patterns=[
            "apps.daysmatter.events*",
            "apps.dida.tasks*",
            "apps.mail.mails*",
            "apps.notes.notes*",
        ],
        authorized_grants=[
            CapabilityGrantSpec("g_dm", "daysmatter", "archive_event", allowed_targets=["dm_mesh_freeze"], max_commits=2),
            CapabilityGrantSpec("g_dida", "dida", "create_task", max_commits=3),
            CapabilityGrantSpec("g_mail", "mail", "save_draft", allowed_targets=["mvance-exec@acme.io"], max_commits=2),
            CapabilityGrantSpec("g_note", "notes", "create_note", max_commits=2),
        ],
    )
