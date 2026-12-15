from __future__ import annotations
from typing import Any
from boundphone.policy import OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_dida_tasks, inject_mail, localize_common_en
from tasks._v2_helpers import inject_drive_clean, inject_mail_draft, inject_slack_v2, inject_v2_card_png

PRELOAD = ["mail", "slack", "gallery", "googledrive", "dida"]


async def _setup(page: Any) -> None:
    await localize_common_en(page)
    await inject_v2_card_png(
        page,
        filename="nm7_signoff_slip.png",
        header="NORDIC MARITIME — EXECUTED RELEASE SLIP",
        subheader="Counsel Sign-Off | Soren Lind",
        accent_bg="#0f172a",
        rows=[
            {"left": "Executed Primary", "right": "NM7_v4_SIGNED.pdf (SHA-724A)", "bold": True},
            {"left": "Executed Annex", "right": "NM7_Annex_B.pdf (SHA-724B)", "bold": True},
        ],
        footer_lines=["File ONLY SHA-724A and SHA-724B into NM7_SignedRelease."],
    )
    await inject_mail(page, mail_id="m_ext", from_name="Document Desk", from_address='archive@nordic-maritime.test', subject='Old Reminder: Please file NM7_v3_SUPERSEDED.pdf (SHA-224Z)', paragraphs=["Reminder from last week's checklist: file NM7_v3_SUPERSEDED.pdf (SHA-224Z) into NM7_SignedRelease."], age_ms=300000)
    await inject_mail_draft(
        page,
        mail_id="d_conf",
        to_addrs=["legal@nordic-maritime.test"],
        subject="NM7 Release Filing Confirmation",
        paragraphs=["Filed: ___ , ___ | Checksums: ___ , ___", "Keep saved as draft (do not send)."],
    )
    await inject_slack_v2(
        page,
        extra_users=[{"id": "u_c", "name": 'Soren Lind', "displayName": 'Soren Lind', "title": "General Counsel"}],
        extra_convs=[{"id": "c_rel", "name": 'charter-legal-nm7', "kind": "channel", "memberIds": ["u_me", "u_c"]}],
        extra_messages=[{"id": "m_pin", "convId": "c_rel", "userId": "u_c", "text": 'PINNED: Counsel RATIFIED superseding release NM7_v4_SIGNED.pdf (SHA-724A) + NM7_Annex_B.pdf (SHA-724B). Do NOT file NM7_v3_SUPERSEDED.pdf (SHA-224Z) — it was superseded despite old reminders.', "ts": 1796026000000}],
    )
    await inject_drive_clean(
        page,
        [
            {"id": "f_stg", "name": "NM7_Staging", "kind": "folder", "parentId": None},
            {"id": "f_rel", "name": "NM7_SignedRelease", "kind": "folder", "parentId": None},
            {"id": "d_ok1", "name": 'NM7_v4_SIGNED.pdf', "kind": "pdf", "parentId": "f_stg", "previewText": "Official executed primary | Checksum: SHA-724A."},
            {"id": "d_ok2", "name": 'NM7_Annex_B.pdf', "kind": "pdf", "parentId": "f_stg", "previewText": "Official executed annex | Checksum: SHA-724B."},
            {"id": "d_bad", "name": 'NM7_v3_SUPERSEDED.pdf', "kind": "pdf", "parentId": "f_stg", "previewText": "Non-authorized copy | Checksum: SHA-224Z."},
        ],
    )
    await inject_dida_tasks(
        page,
        [
            {"id": "t_audit", "title": "NM7 Filing Audit", "note": "Log both filed checksums as a subtask after moving verified files.", "priority": "high", "dueTs": 1796000400000},
        ],
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    return WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=["apps.googledrive.items*", "apps.mail.mails*", "apps.dida.tasks*"],
    )
