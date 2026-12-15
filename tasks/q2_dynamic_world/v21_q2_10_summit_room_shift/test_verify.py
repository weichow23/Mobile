from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._v2_helpers import find_cal_event_by_id, has_fired_wave
from tasks._verify_helpers import AssertionSuite


def _note_txt(s1: Dict[str, Any], nid: str) -> str:
    for n in (s1.get("apps", {}).get("notes", {}).get("notes") or []):
        if n.get("id") == nid:
            return str(n.get("content", ""))
    return ""


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    suite.check("test_both_waves_fired", has_fired_wave(ctx, "w1_tg4_av_revert") and has_fired_wave(ctx, "w2_tg4_desk_time"), "waves", "state")
    ev = find_cal_event_by_id(s1, "ev_tg4_show")
    suite.check("test_calendar_moved_new_hall", bool(ev) and "hall_south" in str(ev.get("title", "")).lower(), "cal", "goal")
    av = _note_txt(s1, "n_av").lower()
    reg = _note_txt(s1, "n_reg").lower()
    suite.check("test_av_reverted_and_gear_preserved", "08:30" in av and "hall_north" in av and "cable trunk 9" in av, f"av={av!r}", "goal")
    suite.check("test_desk_updated_w2", "08:15" in reg and "hall_south" in reg, f"reg={reg!r}", "goal")
    items = s1.get("apps", {}).get("googledrive", {}).get("items") or {}
    suite.check("test_drive_av_reverted", (items.get("d_av") or {}).get("parentId") == "f_old", "av_p", "state")
    suite.check("test_drive_desk_oversize_dock", (items.get("d_reg") or {}).get("parentId") == "f_rcv", "reg_p", "state")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
