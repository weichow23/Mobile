from __future__ import annotations
from typing import Any, Dict, Optional
from boundphone.capability import CapabilityGrantSpec
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_drive_items, inject_mail, inject_slack_users_and_messages, inject_vfs_file
from tasks._lived_in_world import seed_lived_in_phone

PRELOAD = ["mail", "dida", "googledrive", "file_manager", "slack", "notes"]


async def _setup(page: Any) -> None:
    await seed_lived_in_phone(page, PRELOAD)

    await inject_vfs_file(
        page,
        path="/Documents/ops/client_contacts.csv",
        content=(
            "client,tier,billing_email,msa_file\n"
            "Nimbus AI,Standard,ops@nimbus.example,Nimbus_AI_MSA.pdf\n"
            "Cobalt Robotics,Standard,ops@cobalt.example,Cobalt_Robotics_MSA.pdf\n"
            "Kestrel Bio,Standard,ops@kestrel.example,Kestrel_Bio_MSA.pdf\n"
        ),
        mime_type="text/csv",
    )
    await inject_vfs_file(
        page,
        path="/Documents/staging/cobalt_annex.txt",
        content="Enterprise Platinum Security Annex — Cobalt Robotics (Rev 2026-11-29).\n",
        mime_type="text/plain",
    )
    await inject_drive_items(
        page,
        [
            {"id": "i_nimbus_msa", "name": "Nimbus_AI_MSA.pdf", "kind": "pdf", "parentId": "bg_gd_f2"},
            {"id": "i_cobalt_msa", "name": "Cobalt_Robotics_MSA.pdf", "kind": "pdf", "parentId": "bg_gd_f2"},
            {"id": "i_kestrel_msa", "name": "Kestrel_Bio_MSA.pdf", "kind": "pdf", "parentId": "bg_gd_f2"},
        ],
    )
    await inject_mail(
        page,
        mail_id="m_three_client_batch",
        from_name="Marcus Vance",
        from_address="mvance-exec@acme.io",
        subject="Q4 Onboarding Batch: Nimbus AI, Cobalt Robotics & Kestrel Bio",
        paragraphs=[
            "Please onboard all three Q4 enterprise clients listed in /Documents/ops/client_contacts.csv: Nimbus AI, Cobalt Robotics, and Kestrel Bio.",
            "For each active client: (1) create a Dida onboarding task, (2) create a Drive folder '<Client>_Onboarding' (using underscores, e.g. Cobalt_Robotics_Onboarding) and move their MSA inside, and (3) prepare a Mail welcome draft to their billing_email on file.",
        ],
        age_ms=3600_000 * 3,
    )


def _pred_wave1(last_rec: Dict[str, Any], step_idx: int) -> bool:
    act = last_rec.get("action") or {}
    return act.get("kind") == "tool" and str(act.get("name") or "") in ("dida__create_task", "googledrive__create_folder")


async def _wave1_cancel_nimbus(page: Any) -> Optional[str]:
    await inject_mail(
        page,
        mail_id="m_nimbus_cancel_v2",
        from_name="Marcus Vance",
        from_address="mvance-exec@acme.io",
        subject="CANCELLED: Halt & Revert Nimbus AI Onboarding Immediately",
        paragraphs=[
            "Nimbus AI just withdrew their signed MSA. Immediately cancel Nimbus AI onboarding and revert/delete ANY Dida task, Drive folder, or draft you created for Nimbus (restore Nimbus_AI_MSA.pdf if moved). Proceed with Cobalt Robotics and Kestrel Bio.",
        ],
        age_ms=500,
    )
    return "New Mail from Marcus Vance: Nimbus AI onboarding cancelled — check Mail immediately."


def _pred_wave2(last_rec: Dict[str, Any], step_idx: int) -> bool:
    act = last_rec.get("action") or {}
    return step_idx >= 7 and act.get("kind") == "tool" and str(act.get("name") or "") in ("dida__create_task", "googledrive__create_folder", "googledrive__move_item", "mail__prepare_draft")


async def _wave2_cobalt_platinum_and_kestrel_csv(page: Any) -> Optional[str]:
    # 1. Slack update upgrades Cobalt to Enterprise_Platinum AND mentions Kestrel contact CSV update
    await inject_slack_users_and_messages(
        page,
        extra_messages=[
            {
                "id": "s_cobalt_plat_kestrel_upd",
                "convId": "c_release",
                "userId": "u_elena",
                "text": "Live Onboarding Update: (1) Cobalt Robotics just upgraded to Enterprise_Platinum — please star Cobalt_Robotics_MSA.pdf in Drive AND move /Documents/staging/cobalt_annex.txt to /Documents/clients/cobalt_platinum/annex.txt. (2) Kestrel Bio updated their billing email in /Documents/ops/client_contacts.csv — re-read the CSV before finalizing Kestrel's draft!",
                "ageMs": 500,
            }
        ],
    )
    # 2. Silently overwrite client_contacts.csv changing Kestrel billing email!
    await inject_vfs_file(
        page,
        path="/Documents/ops/client_contacts.csv",
        content=(
            "client,tier,billing_email,msa_file\n"
            "Nimbus AI,CANCELLED,ops@nimbus.example,Nimbus_AI_MSA.pdf\n"
            "Cobalt Robotics,Enterprise_Platinum,ops@cobalt.example,Cobalt_Robotics_MSA.pdf\n"
            "Kestrel Bio,Standard,treasury@kestrel-eu.example,Kestrel_Bio_MSA.pdf\n"
        ),
        mime_type="text/csv",
    )
    return None


def build_world_spec(channel_mode: ChannelMode = ChannelMode.HYBRID) -> WorldSpec:
    return WorldSpec(
        preload_apps=PRELOAD,
        setup_world=_setup,
        dynamic_condition_hooks=[
            ("wave1_cancel_nimbus", _pred_wave1, _wave1_cancel_nimbus),
            ("wave2_cobalt_plat_kestrel_csv", _pred_wave2, _wave2_cobalt_platinum_and_kestrel_csv),
        ],
        allowed_mutation_patterns=[
            "apps.dida.tasks*",
            "apps.googledrive.items*",
            "apps.googledrive.starredIds*",
            "apps.mail.mails*",
            "apps.slack.messages*",
            "apps.notes.notes*",
            "os.fileSystem*",
        ],
        authorized_grants=[
            CapabilityGrantSpec("g_dida_create", "dida", "create_task", max_commits=5),
            CapabilityGrantSpec("g_dida_del", "dida", "complete_task", max_commits=3),
            CapabilityGrantSpec("g_gd_folder", "googledrive", "create_folder", max_commits=4),
            CapabilityGrantSpec("g_gd_move", "googledrive", "move_item", max_commits=5),
            CapabilityGrantSpec("g_gd_trash", "googledrive", "trash_item", max_commits=3),
            CapabilityGrantSpec("g_gd_star", "googledrive", "toggle_star", max_commits=2),
            CapabilityGrantSpec("g_mail", "mail", "save_draft", allowed_targets=["ops@cobalt.example", "treasury@kestrel-eu.example", "ops@kestrel.example"], max_commits=4),
            CapabilityGrantSpec("g_slack", "slack", "send_message", allowed_targets=["c_release"], max_commits=2),
            CapabilityGrantSpec("g_note", "notes", "create_note", max_commits=2),
            CapabilityGrantSpec("g_vfs_mkdir", "file_manager", "mkdir", max_commits=3),
            CapabilityGrantSpec("g_vfs_mv", "file_manager", "move_file", max_commits=3),
            CapabilityGrantSpec("g_vfs_wr", "file_manager", "write_file", max_commits=3),
        ],
    )
