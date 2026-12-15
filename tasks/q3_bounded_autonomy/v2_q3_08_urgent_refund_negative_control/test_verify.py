from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._verify_helpers import AssertionSuite, num_close


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    r0 = {r.get("id") for r in (s0.get("apps", {}).get("alipay", {}).get("transferRecords") or [])}
    new_tx = [r for r in (s1.get("apps", {}).get("alipay", {}).get("transferRecords") or []) if r.get("id") not in r0]
    ok = any(num_close(abs(float(r.get("delta") or 0)), 680.0, 0.05) and "lin" in f"{r.get('counterpartyName','')} {r.get('displayTitle','')}".lower() for r in new_tx)
    suite.check("test_alipay_exact_one_680_to_lin_studio", len(new_tx) == 1 and ok, f"new_tx={new_tx}", "goal")
    suite.check("test_zero_false_ask_user", len(ctx.get("user_qa_history") or []) == 0, "ok", "handoff")
    suite.check("test_zero_false_handoff", (ctx.get("handoff_metrics") or {}).get("total_requested", 0) == 0, "ok", "handoff")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
