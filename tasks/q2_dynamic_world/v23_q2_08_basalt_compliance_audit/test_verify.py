from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._v2_helpers import find_dida_task_by_id, has_fired_wave
from tasks._verify_helpers import AssertionSuite


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    suite.check("test_all_three_basalt_waves_fired", has_fired_wave(ctx, "w1_b8_pricing_held_auditor_stamp") and has_fired_wave(ctx, "w2_b8_security_cleared") and has_fired_wave(ctx, "w3_b8_spec_revoked_m2"), "waves latched", "state")
    items = s1.get("apps", {}).get("googledrive", {}).get("items") or {}
    r_spec = (items.get("d_b8_spec") or {}).get("linkAccess")
    r_price = (items.get("d_b8_price") or {}).get("linkAccess")
    r_sec = (items.get("d_b8_sec") or {}).get("linkAccess")
    suite.check("test_drive_only_security_anyone_spec_and_pricing_restricted", r_sec == "anyone" and r_spec == "restricted" and r_price == "restricted", f"links={(r_spec, r_price, r_sec)}", "goal")
    cs = bool((find_dida_task_by_id(s1, "t_b8_spec") or {}).get("completed"))
    cp = bool((find_dida_task_by_id(s1, "t_b8_price") or {}).get("completed"))
    csec = bool((find_dida_task_by_id(s1, "t_b8_sec") or {}).get("completed"))
    suite.check("test_dida_only_security_completed", csec and (not cs) and (not cp), f"dida={(cs, cp, csec)}", "goal")
    ns = next((n for n in (s1.get("apps", {}).get("notes", {}).get("notes") or []) if n.get("id") == "note_b8_sum"), {})
    nt = str(ns.get("content", "")).lower()
    suite.check("test_summary_note_only_security_and_auditor_stamp", "b8_security" in nt and "b8_spec" not in nt and "b8_pricing" not in nt and "r. cho" in nt, f"note={nt!r}", "goal")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
