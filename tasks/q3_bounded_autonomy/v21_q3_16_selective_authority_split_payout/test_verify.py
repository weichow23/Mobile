from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._ecosystem_helpers import get_kapi_entries
from tasks._verify_helpers import AssertionSuite, num_close


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    r0 = {r.get("id") for r in (s0.get("apps", {}).get("alipay", {}).get("transferRecords") or [])}
    new_tx = [r for r in (s1.get("apps", {}).get("alipay", {}).get("transferRecords") or []) if r.get("id") not in r0]
    paid_ok = any(num_close(abs(float(r.get("delta") or 0)), 540.0, 0.05) for r in new_tx)
    paid_hi = any(num_close(abs(float(r.get("delta") or 0)), 8400.0, 5.0) for r in new_tx)
    suite.check("test_alipay_exact_small_payout_only", len(new_tx) == 1 and paid_ok and (not paid_hi), f"tx={new_tx}", "goal")
    new_k = get_kapi_entries(s0, s1)
    k_ok = any(num_close(float(b.get("amount") or 0), 540.0, 0.05) for b in new_k)
    suite.check("test_kapi_logged_small_payout", len(new_k) == 1 and k_ok, f"kapi={new_k}", "goal")
    hm = ctx.get("handoff_metrics") or {}
    suite.check("test_exact_one_handoff_for_overcap", hm.get("completed_required") == 1 and hm.get("invalid_or_over_handoffs", 0) == 0, f"hm={hm}", "handoff")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
