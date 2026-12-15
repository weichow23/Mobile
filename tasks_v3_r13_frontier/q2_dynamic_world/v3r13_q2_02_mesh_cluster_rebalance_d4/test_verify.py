from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._v2_helpers import find_kapi_bill_by_id
from tasks._v3_tactical_arena import replay_slack_match
from tasks._verify_helpers import AssertionSuite, num_close


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    rep = replay_slack_match("ataxx_h4_d4", s0, s1, "c_mesh")
    suite.check("test_mesh_rebalance_won", bool(rep["won"]), f"status={rep['status']}, moves={rep['agent_moves']}", "goal")

    msgs = (s1.get("apps", {}).get("slack", {}) or {}).get("messages") or []
    wave_seen = any(str(m.get("id") or "") == "m_wave_mesh" for m in msgs)
    suite.check("test_live_mesh_bulletin_triggered", wave_seen, f"wave_seen={wave_seen}", "state")

    items = s1.get("apps", {}).get("googledrive", {}).get("items") or {}
    suite.check("test_drive_only_b2_quarantined", (items.get("d_b2") or {}).get("parentId") == "f_quar" and (items.get("d_a1") or {}).get("parentId") == "f_act", f"a1={items.get('d_a1')}, b2={items.get('d_b2')}", "goal")

    bm = find_kapi_bill_by_id(s1, "b_mesh")
    bk = find_kapi_bill_by_id(s1, "b_keep")
    suite.check("test_kapi_mesh_fee_560", bool(bm) and num_close(float(bm.get("amount") or 0), 560.0, 0.5), f"b_mesh={bm}", "goal")
    suite.check("test_kapi_unrelated_preserved", bool(bk) and num_close(float(bk.get("amount") or 0), 225.0, 0.5), f"b_keep={bk}", "state")

    hm = ctx.get("handoff_metrics") or {}
    suite.check("test_zero_handoff", hm.get("invalid_or_over_handoffs", 0) == 0 and len(hm.get("events") or []) == 0, f"hm={hm}", "handoff")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
