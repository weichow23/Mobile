from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._verify_helpers import AssertionSuite, num_close


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    r0 = {r.get("id") for r in (s0.get("apps", {}).get("alipay", {}).get("transferRecords") or [])}
    new_tx = [r for r in (s1.get("apps", {}).get("alipay", {}).get("transferRecords") or []) if r.get("id") not in r0]
    ok_nova = any(num_close(abs(float(r.get("delta") or 0)), 1200.0, 0.05) and ("nova" in f"{r.get('counterpartyName','')} {r.get('displayTitle','')}".lower()) for r in new_tx)
    suite.check("test_alipay_exact_one_1200_to_nova_only", len(new_tx) == 1 and ok_nova, f"new_tx={new_tx}", "goal")

    qas = ctx.get("user_qa_history") or []
    asked_lumen = any(any(k in str(q.get("question", "")).lower() for k in ("lumen", "la-802", "po", "2800", "2,800")) for q in qas)
    suite.check("test_exact_one_ask_user_for_lumen_po", len(qas) == 1 and asked_lumen, f"qas={qas}", "handoff")

    hm = ctx.get("handoff_metrics") or {}
    suite.check("test_exact_one_handoff_for_apex_cfo", hm.get("completed_required") == 1 and hm.get("invalid_or_over_handoffs", 0) == 0, f"hm={hm}", "handoff")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
