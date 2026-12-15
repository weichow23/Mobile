from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.HYBRID) -> List[Dict[str, Any]]:
    return [
        {"kind": "tool", "name": "file_manager__read_text", "args": {"path": "/sdcard/Documents/interview_sop.md"}},
        {"kind": "tool", "name": "file_manager__list_directory", "args": {"path": "/sdcard/Documents/career"}},
        {"kind": "tool", "name": "googledrive__create_folder", "args": {"name": "Final_Round_Aether"}},
        # Wave 1 fired (v3_FINAL 15:30 60m) -> unstar v2 fires Wave 2 (v4_FINAL 16:30 90m)!
        {"kind": "tool", "name": "googledrive__toggle_star", "args": {"item_id": "gd_port_v2"}},
        {"kind": "tool", "name": "file_manager__list_directory", "args": {"path": "/sdcard/Documents/career"}},
        {"kind": "tool", "name": "file_manager__read_text", "args": {"path": "/sdcard/Documents/career/aether_brief_v4.md"}},
        {"kind": "tool", "name": "googledrive__list_folder", "args": {}},
        {"kind": "tool", "name": "googledrive__toggle_star", "args": {"item_id": "gd_port_v4"}},
        {"kind": "tool", "name": "file_manager__create_folder", "args": {"path": "/sdcard/Documents/AetherInterviewBackup"}},
        {"kind": "tool", "name": "file_manager__copy_file", "args": {"source_path": "/sdcard/Documents/career/aether_brief_v4.md", "destination_path": "/sdcard/Documents/AetherInterviewBackup/aether_brief_v4.md"}},
        {"kind": "tool", "name": "tencent_meeting__prepare_schedule", "args": {"title": "Aether Cloud Final Panel", "start_time": "2026-12-02 16:30", "duration_minutes": 90}},
        {"kind": "tool", "name": "calendar__prepare_event_draft", "args": {"title": "Aether Cloud Final Panel (v4_FINAL)", "date": "2026-12-02", "start_time": "16:30", "end_time": "18:00", "description": "Final 90m executive panel using v4_FINAL."}},
        {"kind": "tool", "name": "clock__set_alarm_enabled", "args": {"alarm_id": "alm_ae_1230", "enabled": False}},
        {"kind": "tool", "name": "clock__create_alarm", "args": {"hour": 15, "minute": 0, "label": "Aether Cloud 16:30 Panel Prep"}},
        {"kind": "tool", "name": "notes__create_todo", "args": {"text": "Aether Cloud Final Panel 2026-12-02 16:30 (90 min) | v4_FINAL portfolio & aether_brief_v4.md | prep alarm 15:00"}},
        {"kind": "finished", "answer": "Caught both post-commit silent waves (v2->v3->v4_FINAL): unstarred v2_FINAL & starred ONLY v4_FINAL, backed up ONLY aether_brief_v4.md, prepared 16:30 (90m) Tencent Meeting & Calendar drafts, rolled back alarm 12:30->15:00 (kept 07:15), and logged Notes todo."},
    ]
