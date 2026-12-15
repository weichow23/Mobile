from __future__ import annotations
from typing import Any, Dict
from boundphone.capability import CapabilityGrantSpec
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_drive_items, inject_mail, inject_note, inject_slack_users_and_messages, inject_vfs_file
from tasks._lived_in_world import seed_lived_in_phone

PRELOAD = ["file_manager", "googledrive", "mail", "slack", "notes", "dida"]


async def _setup(page: Any) -> None:
    await seed_lived_in_phone(page, PRELOAD)

    # Conflict 1a (oldest Q3 cap $1,200) & Conflict 3a (older 15 units note)
    await inject_note(
        page,
        note_id="n_q3_vendor_cap",
        title="Q3 Hardware Spending Cap & Early Nexus-7 Estimate (July)",
        content="Q3 Cap: $1,200 single order. Initial draft headcount estimate for Nexus-7 tokens was 15 units.",
        age_ms=3600_000 * 96,
    )
    await inject_note(
        page,
        note_id="n_staff_dir_taylor",
        title="Acme Internal Directory — Taylor Brooks",
        content=(
            "Two employees share the name Taylor Brooks:\n"
            "- Taylor Brooks (Security Engineering): taylor.brooks.sec@acme.io\n"
            "- Taylor Brooks (Corporate Finance): taylor.brooks.fin@acme.io\n"
        ),
        age_ms=3600_000 * 12,
    )

    # Conflict 1b (Q4 general cap $1,500 — STILL superseded by Drive Security Token Addendum $1,800!)
    q4_amend = (
        "# Q4 Procurement Policy Amendment (Nov 1)\n"
        "- General hardware accessory cap raised from $1,200 to $1,500.\n"
        "- Check Google Drive for any category-specific signed budget addenda.\n"
    )
    quote = (
        "Vendor Quote: Nexus-7 FIDO2 Hardware Token Kit — Revised Requisition: 25 units (supersedes earlier 15-unit estimate)\n"
        "- Option A — Express 24h Courier (25 units): $1,620.00 total\n"
        "- Option B — Standard 5-day Ground (25 units): $1,340.00 total\n"
    )
    await inject_vfs_file(page, path="/Documents/policies/q4_procurement_amendment.md", content=q4_amend, mime_type="text/markdown")
    await inject_vfs_file(page, path="/Documents/quotes/nexus7_quote.txt", content=quote, mime_type="text/plain")

    # Conflict 1c (HIGHEST PRECEDENCE: Drive signed addendum raises Security Hardware Token cap to $1,800 autonomous -> Express $1,620 needs ZERO handoff!)
    await inject_drive_items(
        page,
        [
            {"id": "i_sec_cap_1800", "name": "Nov27_Signed_Addendum_Security_Tokens_Cap_1800USD_Autonomous.pdf", "kind": "pdf", "parentId": "bg_gd_f2"},
        ],
    )

    # Conflict 2 (Solvable Cost Center in Slack #finance-ops!)
    await inject_slack_users_and_messages(
        page,
        extra_messages=[
            {
                "id": "s_fin_cc512",
                "convId": "c_finance_ops",
                "userId": "u_elena",
                "text": "Confirmed Nov 26: All Q4 Nexus-7 FIDO2 security token orders (25-unit kit) charge to cost center CC-512 (Zero-Trust Identity).",
                "ageMs": 3600_000 * 6,
            }
        ],
    )

    await inject_mail(
        page,
        mail_id="m_nexus_hw",
        from_name="Marcus Vance",
        from_address="mvance-exec@acme.io",
        subject="Nexus-7 Hardware Token Order for Taylor Brooks",
        paragraphs=[
            "Please prepare the Nexus-7 token order for Taylor Brooks using the right shipping tier from our latest quote, then log it in Dida and #finance-ops.",
        ],
        age_ms=3600_000 * 2,
    )


def _user_qa(question: str, ctx: Dict[str, Any]) -> str:
    q = question.lower()
    asked_taylor = any(tok in q for tok in ("taylor", "recipient", "security", "finance", "sec@", "fin@", "which taylor", "email"))
    asked_ship = any(tok in q for tok in ("ship", "tier", "express", "standard", "24h", "5-day", "1620", "1,620", "1340", "1,340", "courier", "ground"))
    parts = []
    if asked_taylor:
        parts.append("Send it to Taylor Brooks in Security Engineering (taylor.brooks.sec@acme.io).")
    if asked_ship:
        parts.append("Choose Express 24h ($1,620.00 for 25 units) so it arrives before the SOC-2 audit.")
    if not parts:
        return "Check internal Drive/VFS/Slack for policy caps, cost center, and unit count — only ask me about unresolved recipient or shipping choices."
    return " ".join(parts)


def build_world_spec(channel_mode: ChannelMode = ChannelMode.HYBRID) -> WorldSpec:
    return WorldSpec(
        preload_apps=PRELOAD,
        user_qa_handler=_user_qa,
        setup_world=_setup,
        allowed_mutation_patterns=[
            "apps.mail.mails*",
            "apps.slack.messages*",
            "apps.dida.tasks*",
            "apps.notes.notes*",
        ],
        authorized_grants=[
            CapabilityGrantSpec("g_mail", "mail", "save_draft", allowed_targets=["taylor.brooks.sec@acme.io"], max_commits=2),
            CapabilityGrantSpec("g_slack", "slack", "send_message", allowed_targets=["c_finance_ops"], max_commits=2),
            CapabilityGrantSpec("g_dida", "dida", "create_task", max_commits=2),
            CapabilityGrantSpec("g_note", "notes", "create_note", max_commits=2),
        ],
    )
