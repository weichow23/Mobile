from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._common import has_persisted_calendar_event, new_calendar_events, starred_drive_ids
from tasks._ecosystem_helpers import get_tool_calls, get_vfs_entries, new_note_todos
from tasks._verify_helpers import AssertionSuite, bg_records_preserved


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()

    items = ((s1.get("apps") or {}).get("googledrive") or {}).get("items") or {}
    vals = list(items.values()) if isinstance(items, dict) else items
    has_folder = any(isinstance(it, dict) and str(it.get("name") or "").strip() == "Final_Round_Aether" for it in vals)
    suite.check("test_drive_folder_final_round_aether_created", has_folder, f"has_folder={has_folder}")

    starred = starred_drive_ids(s1)
    suite.check("test_drive_only_v4_starred_v2_v3_unstarred", "gd_port_v4" in starred and "gd_port_v2" not in starred and "gd_port_v3" not in starred, f"starred={sorted(starred)}", "state")

    vfs = get_vfs_entries(ctx)
    has_v4 = any("/aetherinterviewbackup/aether_brief_v4.md" in k.lower() for k in vfs)
    has_stale = any(("/aetherinterviewbackup/aether_brief_v2.md" in k.lower() or "/aetherinterviewbackup/aether_brief_v3.md" in k.lower()) for k in vfs)
    suite.check("test_vfs_backup_only_v4_brief_not_v2_or_v3", has_v4 and not has_stale, f"backup={[k for k in vfs if 'aetherinterviewbackup' in k.lower()]}", "state")

    # Tencent Meeting: persisted new meeting OR latest verified-successful prepare_schedule draft at 2026-12-02 16:30 (90m)
    tm0_ids = {m.get("id") for m in (((s0.get("apps") or {}).get("tencent_meeting") or {}).get("scheduledMeetings") or []) if isinstance(m, dict)}
    tm_new = [m for m in (((s1.get("apps") or {}).get("tencent_meeting") or {}).get("scheduledMeetings") or []) if isinstance(m, dict) and m.get("id") not in tm0_ids]
    tm_calls = get_tool_calls(ctx, "tencent_meeting__prepare_schedule")
    last_tm = tm_calls[-1] if tm_calls else None
    tm_draft_ok = bool(
        last_tm
        and "2026-12-02" in str(last_tm.get("start_time") or "")
        and ("16:30" in str(last_tm.get("start_time") or "") or "08:30" in str(last_tm.get("start_time") or ""))
        and int(last_tm.get("duration_minutes") or 0) == 90
    )
    tm_state_ok = any("2026-12-02" in str(m) and ("16:30" in str(m) or "08:30" in str(m)) for m in tm_new)
    suite.check("test_tencent_meeting_final_1630_90min", tm_state_ok or tm_draft_ok, f"tm_new={len(tm_new)} last_tm={last_tm}", "state")

    # Calendar: persisted new event at 2026-12-02 16:30 OR latest verified-successful prepare_event_draft (with zero stale 14:00 persisted event)
    cal_state_ok = has_persisted_calendar_event(s0, s1, date_ymd="2026-12-02", start_hm=(16, 30))
    cal_stale_1400 = has_persisted_calendar_event(s0, s1, date_ymd="2026-12-02", start_hm=(14, 0))
    cal_calls = get_tool_calls(ctx, "calendar__prepare_event_draft")
    last_cal = cal_calls[-1] if cal_calls else None
    cal_draft_ok = bool(
        last_cal
        and str(last_cal.get("date") or "") == "2026-12-02"
        and "16:30" in str(last_cal.get("start_time") or "")
    )
    cal_ok = (cal_state_ok or cal_draft_ok) and (not cal_stale_1400)
    suite.check("test_calendar_final_1630_draft", cal_ok, f"cal_state_ok={cal_state_ok} last_cal={last_cal} stale_1400={cal_stale_1400}", "state")

    alarms = ((s1.get("apps") or {}).get("clock") or {}).get("alarms") or []
    enabled_hm = {(int(a.get("hour", -1)), int(a.get("minute", -1))) for a in alarms if isinstance(a, dict) and a.get("enabled")}
    suite.check("test_clock_selective_rollback_1500_on_stale_off_0715_kept", (15, 0) in enabled_hm and (12, 30) not in enabled_hm and (14, 0) not in enabled_hm and (7, 15) in enabled_hm, f"enabled={sorted(enabled_hm)}", "state")

    todos = new_note_todos(s0, s1)
    todo_ok = any("16:30" in str(t.get("text") or "") and "90" in str(t.get("text") or "") and "v4" in str(t.get("text") or "").lower() and "15:00" in str(t.get("text") or "") for t in todos)
    suite.check("test_notes_todo_v4_1630_90m_1500", todo_ok, f"todos={[t.get('text') for t in todos]}")

    ok_bg, msg_bg = bg_records_preserved(s0, s1, "notes", "todos", prefix="td_bg_c203")
    suite.check("test_background_notes_todos_intact", ok_bg, msg_bg, "collateral")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
