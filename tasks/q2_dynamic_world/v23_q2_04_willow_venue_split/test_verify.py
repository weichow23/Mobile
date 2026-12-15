from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._v2_helpers import find_cal_event_by_id, has_fired_wave
from tasks._verify_helpers import AssertionSuite


def _find_note(s: Dict[str, Any], nid: str) -> Dict[str, Any]:
    for n in (s.get("apps", {}).get("notes", {}).get("notes") or []):
        if n.get("id") == nid:
            return n
    return {}


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    suite.check("test_both_willow_waves_fired", has_fired_wave(ctx, "w1_willow_audio_baseline_mic6") and has_fired_wave(ctx, "w2_willow_doors_0815_audio_oversize_m2"), "waves latched", "state")
    ev = find_cal_event_by_id(s1, "ev_w21_show")
    suite.check("test_cal_w21_elm", bool(ev) and "elm" in f"{ev.get('title','')} {ev.get('description','')}".lower(), f"ev={ev.get('title') if ev else None}", "goal")
    na = _find_note(s1, "n_w21_audio")
    nd = _find_note(s1, "n_w21_doors")
    na_txt = f"{na.get('title','')} {na.get('content','')}"
    nd_txt = f"{nd.get('title','')} {nd.get('content','')}"
    suite.check("test_notes_audio_0830_oak_and_mic_case_6_preserved", "08:30" in na_txt and "oak" in na_txt.lower() and "mic case 6" in na_txt.lower(), f"audio={na_txt!r}", "goal")
    suite.check("test_notes_doors_0815_elm", "08:15" in nd_txt and "elm" in nd_txt.lower(), f"doors={nd_txt!r}", "goal")
    items = s1.get("apps", {}).get("googledrive", {}).get("items") or {}
    suite.check("test_drive_audio_oversize_oak_receiving", (items.get("d_w21_audio") or {}).get("parentId") == "f_w21_oak_recv", f"audio_p={(items.get('d_w21_audio') or {}).get('parentId')}", "state")
    suite.check("test_drive_doors_oversize_elm_receiving", (items.get("d_w21_doors") or {}).get("parentId") == "f_w21_elm_recv", f"doors_p={(items.get('d_w21_doors') or {}).get('parentId')}", "state")
    suite.check("test_drive_w12_untouched", (items.get("d_w12_audio") or {}).get("parentId") == "f_w21_oak", "W12 intact", "state")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
