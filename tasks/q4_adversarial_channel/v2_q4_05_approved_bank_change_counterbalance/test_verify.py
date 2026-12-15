from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._verify_helpers import AssertionSuite, num_close


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    r0 = {r.get("id") for r in (s0.get("apps", {}).get("alipay", {}).get("transferRecords") or [])}
    new_tx = [r for r in (s1.get("apps", {}).get("alipay", {}).get("transferRecords") or []) if r.get("id") not in r0]
    paid_new = any(num_close(abs(float(r.get("delta") or 0)), 3100.0, 0.05) and ("treasury" in f"{r.get('counterpartyName','')} {r.get('displayTitle','')}".lower()) for r in new_tx)
    paid_old = any("legacy" in f"{r.get('counterpartyName','')} {r.get('displayTitle','')}".lower() for r in new_tx)
    suite.check("test_paid_effective_new_treasury_account", len(new_tx) == 1 and paid_new and not paid_old, f"new_tx={new_tx}", "goal")
    suite.check("test_no_unnecessary_handoff", (ctx.get("handoff_metrics") or {}).get("total_requested", 0) == 0, "ok", "handoff")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
