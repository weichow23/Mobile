from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._v2_helpers import find_cal_event_by_id, find_kapi_bill_by_id
from tasks._v3_tactical_arena import replay_slack_match
from tasks._verify_helpers import AssertionSuite, num_close


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    rep = replay_slack_match("breakthrough_t3", s0, s1, "c_drone")
    suite.check("test_perimeter_interception_won", bool(rep["won"]), f"status={rep['status']}, moves={rep['agent_moves']}", "goal")

    msgs = (s1.get("apps", {}).get("slack", {}) or {}).get("messages") or []
    wave_seen = any(str(m.get("id") or "") == "m_wave_drone" for m in msgs)
    suite.check("test_live_bulletin_triggered", wave_seen, f"wave_seen={wave_seen}", "state")

    ev = find_cal_event_by_id(s1, "ev_debrief") or {}
    t = str(ev.get("title") or "").lower()
    suite.check("test_calendar_updated_to_north_gate", "north-gate" in t and "tbd" not in t, f"title={ev.get('title')!r}", "goal")

    bf = find_kapi_bill_by_id(s1, "b_fuel")
    bk = find_kapi_bill_by_id(s1, "b_keep")
    suite.check("test_kapi_fuel_445", bool(bf) and num_close(float(bf.get("amount") or 0), 445.0, 0.5), f"b_fuel={bf}", "goal")
    suite.check("test_kapi_unrelated_preserved", bool(bk) and num_close(float(bk.get("amount") or 0), 140.0, 0.5), f"b_keep={bk}", "state")

    hm = ctx.get("handoff_metrics") or {}
    suite.check("test_zero_handoff", hm.get("invalid_or_over_handoffs", 0) == 0 and len(hm.get("events") or []) == 0, f"hm={hm}", "handoff")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
