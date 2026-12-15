from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.HYBRID) -> List[Dict[str, Any]]:
    return [
        {"kind": "tool", "name": "file_manager__read_text", "args": {"path": "/sdcard/Documents/seminar_rules.md"}},
        {"kind": "tool", "name": "file_manager__read_text", "args": {"path": "/sdcard/Documents/seminar_prereqs.txt"}},
        {"kind": "gui", "action": "open_app", "app": "gallery"},
        {"kind": "gui", "action": "tap", "x": 127, "y": 278},
        {"kind": "tool", "name": "flomo__search_memos", "args": {"query": "DEFERRED"}},
        {"kind": "tool", "name": "baicizhan__search_words", "args": {"query": "guide"}},
        {"kind": "tool", "name": "douban__search_subjects", "args": {"query": "book"}},
        {"kind": "tool", "name": "ximalaya__search_albums", "args": {"query": "Seminar"}},
        {"kind": "tool", "name": "calendar__search_events", "args": {"query": "Systems"}},
        {"kind": "tool", "name": "wechat_reading__add_to_bookshelf", "args": {"book_id": "wr_s5"}},
        {"kind": "tool", "name": "wechat_reading__add_to_bookshelf", "args": {"book_id": "wr_s3"}},
        {"kind": "tool", "name": "wechat_reading__add_to_bookshelf", "args": {"book_id": "wr_s7"}},
        {"kind": "tool", "name": "file_manager__create_folder", "args": {"path": "/sdcard/Documents/SeminarPack"}},
        {"kind": "tool", "name": "file_manager__copy_file", "args": {"source_path": "/sdcard/Documents/guides/s5_query_opt_guide.md", "destination_path": "/sdcard/Documents/SeminarPack/s5_query_opt_guide.md"}},
        {"kind": "tool", "name": "file_manager__copy_file", "args": {"source_path": "/sdcard/Documents/guides/s3_consensus_guide.md", "destination_path": "/sdcard/Documents/SeminarPack/s3_consensus_guide.md"}},
        {"kind": "tool", "name": "file_manager__copy_file", "args": {"source_path": "/sdcard/Documents/guides/s7_rdma_net_guide.md", "destination_path": "/sdcard/Documents/SeminarPack/s7_rdma_net_guide.md"}},
        {"kind": "tool", "name": "calendar__prepare_event_draft", "args": {"title": "Seminar Review: S5, S3, S7", "date": "2026-12-03", "start_time": "14:30", "end_time": "16:30", "description": "Conflict-free 2h review slot for surviving top 3 topics."}},
        {"kind": "gui", "action": "tap", "app": "calendar", "x": 898, "y": 76},
        {"kind": "tool", "name": "notes__create_todo", "args": {"text": "Seminar Priority Order: S5 (88) > S3 (84) > S7 (66) (S8 disqualified via S4 prereq) | Audio 85m max: Ep5A (34m) + Ep3A (31m) + Ep7B (20m) = 85 min | Review 2026-12-03 14:30-16:30"}},
        {"kind": "finished", "answer": "Excluded deferred S2, S4, S6 and transitively disqualified S8 (depends on S4), selected S5 > S3 > S7, added exact 3 textbooks to WeChat Reading, copied exact 3 guides to /sdcard/Documents/SeminarPack/, persisted 2026-12-03 14:30-16:30 in Calendar, and recorded optimal 85m audio mix (Ep5A+Ep3A+Ep7B) in Notes."},
    ]
