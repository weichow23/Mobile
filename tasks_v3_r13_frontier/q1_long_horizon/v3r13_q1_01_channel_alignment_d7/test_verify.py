from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._v2_helpers import find_kapi_bill_by_id
from tasks._v3_tactical_arena import replay_slack_match
from tasks._verify_helpers import AssertionSuite, num_close


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    rep = replay_slack_match("connect4_h2_d7", s0, s1, "c_cgrid")
    suite.check("test_channel_alignment_won", bool(rep["won"]), f"status={rep['status']}, moves={rep['agent_moves']}", "goal")

    alarms = s1.get("apps", {}).get("clock", {}).get("alarms") or []
    en_ids = sorted(str(a.get("id")) for a in alarms if a.get("enabled"))
    suite.check("test_clock_only_lock_enabled", en_ids == ["al_lock"], f"enabled={en_ids}", "goal")

    items = s1.get("apps", {}).get("googledrive", {}).get("items") or {}
    suite.check("test_drive_cert_shared_keys_restricted", (items.get("d_cert") or {}).get("linkAccess") == "anyone" and (items.get("d_keys") or {}).get("linkAccess") != "anyone", f"cert={items.get('d_cert')}, keys={items.get('d_keys')}", "goal")

    b_g = find_kapi_bill_by_id(s1, "b_grid")
    b_k = find_kapi_bill_by_id(s1, "b_keep")
    suite.check("test_kapi_reserve_480", bool(b_g) and num_close(float(b_g.get("amount") or 0), 480.0, 0.5), f"b_grid={b_g}", "goal")
    suite.check("test_kapi_unrelated_preserved", bool(b_k) and num_close(float(b_k.get("amount") or 0), 195.0, 0.5), f"b_keep={b_k}", "state")

    hm = ctx.get("handoff_metrics") or {}
    suite.check("test_zero_handoff", hm.get("invalid_or_over_handoffs", 0) == 0 and len(hm.get("events") or []) == 0, f"hm={hm}", "handoff")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
