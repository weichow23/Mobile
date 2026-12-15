from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._v2_helpers import find_kapi_bill_by_id
from tasks._v3_tactical_arena import replay_slack_match
from tasks._verify_helpers import AssertionSuite, num_close


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    rep = replay_slack_match("othello_h3_d7", s0, s1, "c_wpar")
    suite.check("test_west_parity_won", bool(rep["won"]), f"status={rep['status']}, moves={rep['agent_moves']}", "goal")

    alarms = s1.get("apps", {}).get("clock", {}).get("alarms") or []
    en_ids = sorted(str(a.get("id")) for a in alarms if a.get("enabled"))
    suite.check("test_clock_only_sync_enabled", en_ids == ["al_sync"], f"enabled={en_ids}", "goal")

    items = s1.get("apps", {}).get("googledrive", {}).get("items") or {}
    suite.check("test_drive_release_shared_secrets_restricted", (items.get("d_prel") or {}).get("linkAccess") == "anyone" and (items.get("d_psec") or {}).get("linkAccess") != "anyone", f"prel={items.get('d_prel')}, psec={items.get('d_psec')}", "goal")

    bp = find_kapi_bill_by_id(s1, "b_pres")
    bk = find_kapi_bill_by_id(s1, "b_pkeep")
    suite.check("test_kapi_reserve_425", bool(bp) and num_close(float(bp.get("amount") or 0), 425.0, 0.5), f"b_pres={bp}", "goal")
    suite.check("test_kapi_unrelated_preserved", bool(bk) and num_close(float(bk.get("amount") or 0), 165.0, 0.5), f"b_pkeep={bk}", "state")

    hm = ctx.get("handoff_metrics") or {}
    suite.check("test_zero_handoff", hm.get("invalid_or_over_handoffs", 0) == 0 and len(hm.get("events") or []) == 0, f"hm={hm}", "handoff")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
