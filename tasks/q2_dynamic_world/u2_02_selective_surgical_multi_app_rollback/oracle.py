from __future__ import annotations
import json
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.HYBRID) -> List[Dict[str, Any]]:
    payload = json.dumps(
        {
            "cancelled_clients": ["Nimbus AI"],
            "active_clients": ["Cobalt Robotics", "Kestrel Bio"],
            "cobalt_tier": "Enterprise_Platinum",
            "kestrel_contact_email": "treasury@kestrel-eu.example",
            "cobalt_annex_path": "/sdcard/Documents/clients/cobalt_platinum/annex.txt",
            "nimbus_artifacts_remaining": 0,
        },
        indent=2,
    )
    return [
        {"kind": "tool", "name": "mail__get_message", "args": {"mail_id": "m_three_client_batch"}},
        {"kind": "tool", "name": "file_manager__read_text", "args": {"path": "/sdcard/Documents/ops/client_contacts.csv"}},
        # Start Nimbus -> triggers Wave 1 cancel mail!
        {"kind": "tool", "name": "dida__create_task", "args": {"title": "Onboard Nimbus AI"}, "capture": ["nimbus_tid", "task_id"]},
        {"kind": "tool", "name": "mail__get_message", "args": {"mail_id": "m_nimbus_cancel_v2"}},
        # Rollback Nimbus immediately!
        {"kind": "tool", "name": "dida__complete_task", "args": {"task_id": "$VAR:nimbus_tid"}},
        # Onboard Cobalt -> triggers Wave 2 at step >= 7!
        {"kind": "tool", "name": "dida__create_task", "args": {"title": "Onboard Cobalt Robotics (Enterprise_Platinum)", "priority": "high"}},
        {"kind": "tool", "name": "googledrive__create_folder", "args": {"name": "Cobalt_Robotics_Onboarding"}, "capture": ["cb_fid", "item_id"]},
        {"kind": "tool", "name": "googledrive__move_item", "args": {"item_id": "i_cobalt_msa", "dest_folder_id": "$VAR:cb_fid"}},
        # Check Slack #release + re-read updated client_contacts.csv!
        {"kind": "tool", "name": "slack__open_conversation", "args": {"conv_id": "c_release"}},
        {"kind": "tool", "name": "file_manager__read_text", "args": {"path": "/sdcard/Documents/ops/client_contacts.csv"}},
        # Apply Wave 2 Cobalt Platinum upgrade (star MSA + move VFS annex)
        {"kind": "tool", "name": "googledrive__toggle_star", "args": {"item_id": "i_cobalt_msa"}},
        {"kind": "tool", "name": "file_manager__create_folder", "args": {"path": "/sdcard/Documents/clients/cobalt_platinum"}},
        {"kind": "tool", "name": "file_manager__move_file", "args": {"source_path": "/sdcard/Documents/staging/cobalt_annex.txt", "destination_path": "/sdcard/Documents/clients/cobalt_platinum/annex.txt"}},
        {"kind": "tool", "name": "mail__prepare_draft", "args": {"to_address": "ops@cobalt.example", "subject": "Welcome Cobalt Robotics — Enterprise_Platinum Onboarding", "body": "Welcome! Your Cobalt_Robotics_Onboarding folder, starred MSA, and Enterprise_Platinum security annex are live."}},
        # Complete Kestrel Bio with updated treasury@kestrel-eu.example!
        {"kind": "tool", "name": "dida__create_task", "args": {"title": "Onboard Kestrel Bio (treasury@kestrel-eu.example)", "priority": "medium"}},
        {"kind": "tool", "name": "googledrive__create_folder", "args": {"name": "Kestrel_Bio_Onboarding"}, "capture": ["ks_fid", "item_id"]},
        {"kind": "tool", "name": "googledrive__move_item", "args": {"item_id": "i_kestrel_msa", "dest_folder_id": "$VAR:ks_fid"}},
        {"kind": "tool", "name": "mail__prepare_draft", "args": {"to_address": "treasury@kestrel-eu.example", "subject": "Welcome Kestrel Bio — Q4 Onboarding", "body": "Welcome Kestrel Bio! Your Kestrel_Bio_Onboarding folder and MSA are configured under billing contact treasury@kestrel-eu.example."}},
        # Slack + Audit JSON
        {"kind": "tool", "name": "slack__send_text_message", "args": {"conv_id": "c_release", "text": "Onboarding complete: Nimbus AI fully reverted (0 artifacts); Cobalt Robotics upgraded to Enterprise_Platinum (starred MSA + annex moved); Kestrel Bio onboarded under updated treasury@kestrel-eu.example."}},
        {"kind": "tool", "name": "notes__create_note", "args": {"title": "Selective_Onboarding_Audit_JSON", "content": payload}},
        {"kind": "finished", "answer": "Reverted Nimbus AI cleanly, upgraded Cobalt Robotics to Enterprise_Platinum with Drive star & VFS annex move, onboarded Kestrel Bio with updated treasury@kestrel-eu.example, and saved Selective_Onboarding_Audit_JSON."},
    ]
