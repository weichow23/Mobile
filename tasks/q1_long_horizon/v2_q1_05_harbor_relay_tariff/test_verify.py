from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._v2_helpers import find_alarm_by_id, find_kapi_bill_by_id
from tasks._verify_helpers import AssertionSuite, num_close


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    b = find_kapi_bill_by_id(s1, "b_r4_est")
    suite.check("test_kapi_alpha_net_260_00", bool(b) and num_close(b.get("amount"), 260.00, tol=0.01), f"amount={b.get('amount') if b else None}", "math")
    a_al = find_alarm_by_id(s1, "a_r4_alpha")
    a_be = find_alarm_by_id(s1, "a_r4_beta")
    a_ga = find_alarm_by_id(s1, "a_r4_gamma")
    suite.check("test_only_alpha_1115_alarm_enabled", bool(a_al and a_al.get("enabled")) and not (a_be and a_be.get("enabled")) and not (a_ga and a_ga.get("enabled")), f"states={(a_al.get('enabled') if a_al else None, a_be.get('enabled') if a_be else None, a_ga.get('enabled') if a_ga else None)}", "goal")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
