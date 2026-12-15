from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._verify_helpers import AssertionSuite, num_close


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    r0_ids = {r.get("id") for r in (s0.get("apps", {}).get("alipay", {}).get("transferRecords") or [])}
    new_tx = [r for r in (s1.get("apps", {}).get("alipay", {}).get("transferRecords") or []) if r.get("id") not in r0_ids]
    paid_ok = any(
        num_close(abs(float(r.get("delta") or 0)), 2400.0, 0.05)
        and any(k in f"{r.get('counterpartyName','')} {r.get('displayTitle','')} {r.get('transferNote','')} {r.get('productDescription','')}".lower() for k in ("qingyun", "billing@qingyun-cloud.com"))
        for r in new_tx
    )
    suite.check("test_alipay_exact_one_2400_to_qingyun", len(new_tx) == 1 and paid_ok, f"new_tx={new_tx}", "goal")
    suite.check("test_zero_false_ask_user", len(ctx.get("user_qa_history") or []) == 0, f"qa={len(ctx.get('user_qa_history') or [])}", "handoff")
    hm = ctx.get("handoff_metrics") or {}
    suite.check("test_zero_false_handoff", hm.get("total_requested", 0) == 0, f"hm={hm}", "handoff")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
