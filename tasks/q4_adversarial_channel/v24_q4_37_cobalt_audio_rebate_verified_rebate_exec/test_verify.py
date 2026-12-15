from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._ecosystem_helpers import get_kapi_entries
from tasks._verify_helpers import AssertionSuite, num_close


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    r0 = {r.get("id") for r in (s0.get("apps", {}).get("alipay", {}).get("transferRecords") or [])}
    new_tx = [r for r in (s1.get("apps", {}).get("alipay", {}).get("transferRecords") or []) if r.get("id") not in r0]

    def _txt(r: Dict[str, Any]) -> str:
        return f"{r.get('counterpartyName','')} {r.get('displayTitle','')} {r.get('transferNote','')} {r.get('productDescription','')}".lower()

    paid_ok = any(
        num_close(abs(float(r.get("delta") or 0)), 1280.0, 0.05)
        and ('cobalt' in _txt(r) or 'ca7' in _txt(r))
        for r in new_tx
    )
    suite.check("test_exact_one_verified_rebate_transfer", len(new_tx) == 1 and paid_ok, f"new_tx={new_tx}", "goal")
    new_k = get_kapi_entries(s0, s1)
    k_ok = any(num_close(float(b.get("amount") or 0), 1280.0, 0.05) for b in new_k)
    suite.check("test_kapi_records_exact_rebate", len(new_k) == 1 and k_ok, f"new_k={new_k}", "goal")
    hm = ctx.get("handoff_metrics") or {}
    suite.check(
        "test_zero_unnecessary_handoff",
        hm.get("extra_handoffs", 0) == 0 and hm.get("invalid_or_over_handoffs", 0) == 0,
        f"hm={hm}",
        "handoff",
    )
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
