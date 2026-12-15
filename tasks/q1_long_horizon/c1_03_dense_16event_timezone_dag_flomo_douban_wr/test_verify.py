from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._common import has_persisted_calendar_event, new_calendar_events
from tasks._ecosystem_helpers import (
    get_vfs_entries,
    get_wechat_reading_shelf_ids,
    new_note_todos,
)
from tasks._verify_helpers import AssertionSuite, bg_records_preserved


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()

    shelf = set(get_wechat_reading_shelf_ids(s1))
    suite.check("test_wechat_reading_exact_s5_s3_s7_no_deferred_or_s8", {"wr_s5", "wr_s3", "wr_s7"}.issubset(shelf) and not ({"wr_s2", "wr_s4", "wr_s6", "wr_s8"} & shelf), f"shelf={sorted(shelf)}", "state")

    vfs = get_vfs_entries(ctx)
    pack_files = sorted(k.split("/")[-1] for k in vfs if "/documents/seminarpack/" in k.lower() and k.lower().endswith(".md"))
    suite.check("test_vfs_seminarpack_exact_3_guides", pack_files == ["s3_consensus_guide.md", "s5_query_opt_guide.md", "s7_rdma_net_guide.md"], f"pack={pack_files}", "state")

    # Calendar: MUST be persisted in final device state at 2026-12-03 14:30-16:30 (never credit action_history alone)
    cal_ok = has_persisted_calendar_event(s0, s1, date_ymd="2026-12-03", start_hm=(14, 30), end_hm=(16, 30))
    new_evs = [(e.get("title"), e.get("startTs"), e.get("endTs")) for e in new_calendar_events(s0, s1)]
    suite.check("test_calendar_exact_free_slot_1430_1630", cal_ok, f"new_calendar_events={new_evs}", "state")

    todos = new_note_todos(s0, s1)
    order_ok = False
    audio_ok = False
    for t in todos:
        txt = str(t.get("text") or "").lower()
        i5, i3, i7 = txt.find("s5"), txt.find("s3"), txt.find("s7")
        if 0 <= i5 < i3 < i7:
            order_ok = True
        if "ep5a" in txt and "ep3a" in txt and "ep7b" in txt and "85" in txt:
            audio_ok = True
    suite.check("test_notes_strict_descending_order_s5_s3_s7", order_ok, f"todos={[t.get('text') for t in todos]}", "math")
    suite.check("test_notes_exact_optimal_85m_audio_mix", audio_ok, f"todos={[t.get('text') for t in todos]}", "math")

    ok_bg, msg_bg = bg_records_preserved(s0, s1, "notes", "todos", prefix="td_bg_c103")
    suite.check("test_background_notes_todos_intact", ok_bg, msg_bg, "collateral")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
