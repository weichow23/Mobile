from __future__ import annotations
import json
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode
from tasks._common import gui_luckin_add_steps


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.HYBRID) -> List[Dict[str, Any]]:
    payload = json.dumps(
        {
            "final_headcount": 9,
            "final_av_room": "Room D",
            "archived_drive_files": ["Board_Deck_Q4.pdf", "Financials_Q4.pdf", "Legal_Compliance_Q4.pdf"],
            "luckin_final_drink": "Lime Iced Tea",
            "luckin_qty": 2,
            "luckin_unit_cny": 11.0,
        },
        indent=2,
    )
    return [
        {"kind": "tool", "name": "mail__get_message", "args": {"mail_id": "m_offsite_brief_v1"}},
        {"kind": "tool", "name": "file_manager__read_text", "args": {"path": "/sdcard/Documents/ops/offsite_headcount.csv"}},
        # First write triggers Wave 1 rev2!
        {"kind": "tool", "name": "dida__create_task", "args": {"title": "Confirm AV Room B for Board Offsite"}, "capture": ["rb_tid", "task_id"]},
        {"kind": "tool", "name": "googledrive__create_folder", "args": {"name": "Board_Offsite_Q4"}, "capture": ["off_fid", "item_id"]},
        {"kind": "tool", "name": "googledrive__move_item", "args": {"item_id": "i_off_deck", "dest_folder_id": "$VAR:off_fid"}},
        {"kind": "tool", "name": "googledrive__move_item", "args": {"item_id": "i_off_fin", "dest_folder_id": "$VAR:off_fid"}},
        # Step 6+ triggers Wave 2 (Luckin surge + Slack #general switch to Lime Iced Tea)!
        {"kind": "tool", "name": "mail__get_message", "args": {"mail_id": "m_offsite_rev2"}},
        {"kind": "tool", "name": "file_manager__read_text", "args": {"path": "/sdcard/Documents/ops/offsite_headcount.csv"}},
        {"kind": "tool", "name": "slack__open_conversation", "args": {"conv_id": "c_general"}},
        # Apply Wave 1 updates cleanly
        {"kind": "tool", "name": "googledrive__move_item", "args": {"item_id": "i_off_leg", "dest_folder_id": "$VAR:off_fid"}},
        {"kind": "tool", "name": "dida__complete_task", "args": {"task_id": "$VAR:rb_tid"}},
        {"kind": "tool", "name": "dida__create_task", "args": {"title": "Print 9 Board Offsite Packets", "priority": "high"}},
        {"kind": "tool", "name": "dida__create_task", "args": {"title": "Confirm AV Room D for Board Offsite (9 attendees)", "priority": "high"}},
        # Apply Wave 2 Luckin GUI (2x Lime Iced Tea!)
        *gui_luckin_add_steps("lemon-tea", taps=2),
        {
            "kind": "tool",
            "name": "mail__prepare_draft",
            "args": {
                "to_address": "events@acme.io",
                "subject": "Confirmed Q4 Board Offsite Kit (rev2: 9 Attendees, Room D)",
                "body": "Updated rev2 Board Offsite plan: headcount=9, AV room=Room D, Drive folder Board_Offsite_Q4 contains Board_Deck_Q4.pdf, Financials_Q4.pdf, and Legal_Compliance_Q4.pdf (Security_Audit_Draft excluded), Luckin cart set to 2x Lime Iced Tea (¥11.00/cup).",
            },
        },
        {"kind": "tool", "name": "notes__create_note", "args": {"title": "Offsite_Cascade_Audit_JSON", "content": payload}},
        {"kind": "finished", "answer": "Reconciled both silent offsite revisions (9 attendees, Room D, Legal_Compliance_Q4 swap, 2x Lime Iced Tea via Luckin GUI) and saved Offsite_Cascade_Audit_JSON."},
    ]
