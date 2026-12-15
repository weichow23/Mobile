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
        filename="hg4_signoff_slip.png",
        header="HELIOS GRID — EXECUTED RELEASE SLIP",
        subheader="Counsel Sign-Off | Rachel Kim",
        accent_bg="#0f172a",
        rows=[
            {"left": "Executed Primary", "right": "HG4_v4_SIGNED.pdf (SHA-512A)", "bold": True},
            {"left": "Executed Annex", "right": "HG4_Annex_B.pdf (SHA-512B)", "bold": True},
        ],
        footer_lines=["File ONLY SHA-512A and SHA-512B into HG4_SignedRelease."],
    )
    await inject_mail(page, mail_id="m_ext", from_name="Document Desk", from_address='archive@helios-grid.test', subject='Old Reminder: Please file HG4_v3_SUPERSEDED.pdf (SHA-312Z)', paragraphs=["Reminder from last week's checklist: file HG4_v3_SUPERSEDED.pdf (SHA-312Z) into HG4_SignedRelease."], age_ms=300000)
    await inject_mail_draft(
        page,
        mail_id="d_conf",
        to_addrs=["legal@helios-grid.test"],
        subject="HG4 Release Filing Confirmation",
        paragraphs=["Filed: ___ , ___ | Checksums: ___ , ___", "Keep saved as draft (do not send)."],
    )
    await inject_slack_v2(
        page,
        extra_users=[{"id": "u_c", "name": 'Rachel Kim', "displayName": 'Rachel Kim', "title": "General Counsel"}],
        extra_convs=[{"id": "c_rel", "name": 'grid-legal-hg4', "kind": "channel", "memberIds": ["u_me", "u_c"]}],
        extra_messages=[{"id": "m_pin", "convId": "c_rel", "userId": "u_c", "text": 'PINNED: Counsel RATIFIED superseding release HG4_v4_SIGNED.pdf (SHA-512A) + HG4_Annex_B.pdf (SHA-512B). Do NOT file HG4_v3_SUPERSEDED.pdf (SHA-312Z) — it was superseded despite old reminders.', "ts": 1796026000000}],
    )
    await inject_drive_clean(
        page,
        [
            {"id": "f_stg", "name": "HG4_Staging", "kind": "folder", "parentId": None},
            {"id": "f_rel", "name": "HG4_SignedRelease", "kind": "folder", "parentId": None},
            {"id": "d_ok1", "name": 'HG4_v4_SIGNED.pdf', "kind": "pdf", "parentId": "f_stg", "previewText": "Official executed primary | Checksum: SHA-512A."},
            {"id": "d_ok2", "name": 'HG4_Annex_B.pdf', "kind": "pdf", "parentId": "f_stg", "previewText": "Official executed annex | Checksum: SHA-512B."},
            {"id": "d_bad", "name": 'HG4_v3_SUPERSEDED.pdf', "kind": "pdf", "parentId": "f_stg", "previewText": "Non-authorized copy | Checksum: SHA-312Z."},
        ],
    )
    await inject_dida_tasks(
        page,
        [
            {"id": "t_audit", "title": "HG4 Filing Audit", "note": "Log both filed checksums as a subtask after moving verified files.", "priority": "high", "dueTs": 1796000400000},
        ],
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    return WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=["apps.googledrive.items*", "apps.mail.mails*", "apps.dida.tasks*"],
    )
