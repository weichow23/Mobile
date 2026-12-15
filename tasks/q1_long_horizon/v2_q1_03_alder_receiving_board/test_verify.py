from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._v2_helpers import find_dida_task_by_id
from tasks._verify_helpers import AssertionSuite


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    items = s1.get("apps", {}).get("googledrive", {}).get("items") or {}
    p1702 = (items.get("p_al17_02") or {}).get("parentId")
    p1720 = (items.get("p_al17_20") or {}).get("parentId")
    p7102 = (items.get("p_al71_02") or {}).get("parentId")
    p7120 = (items.get("p_al71_20") or {}).get("parentId")
    suite.check("test_drive_al17_02_in_overflow", p1702 == "f_alder_over", f"parent={p1702}", "state")
    suite.check("test_drive_al71_02_and_al71_20_in_east", p7102 == "f_alder_east" and p7120 == "f_alder_east", f"parents=({p7102}, {p7120})", "state")
    suite.check("test_drive_al17_20_remains_intake", p1720 == "f_alder_in", f"p1720={p1720}", "state")

    c1702 = bool((find_dida_task_by_id(s1, "t_al17_02") or {}).get("completed"))
    c1720 = bool((find_dida_task_by_id(s1, "t_al17_20") or {}).get("completed"))
    c7102 = bool((find_dida_task_by_id(s1, "t_al71_02") or {}).get("completed"))
    c7120 = bool((find_dida_task_by_id(s1, "t_al71_20") or {}).get("completed"))
    suite.check("test_dida_exact_three_released_completed", c1702 and c7102 and c7120 and (not c1720), f"completed={(c1702, c1720, c7102, c7120)}", "goal")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
