from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._ecosystem_helpers import (
    get_jd_cart,
    get_jd_checked_cart_item_ids,
    get_jd_claimed_coupon_ids,
    new_note_todos,
)
from tasks._multidomain_helpers import get_taobao_cart
from tasks._verify_helpers import AssertionSuite, bg_records_preserved


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()

    claimed = get_jd_claimed_coupon_ids(s1)
    suite.check("test_jd_coupon_65_claimed", "cp_labc_65" in claimed, f"claimed={sorted(claimed)}")

    jd_qty = {str(x.get("itemId")): int(x.get("qty", x.get("quantity", 0))) for x in get_jd_cart(s1)}
    suite.check("test_jd_cart_exact_3_optimal_split", jd_qty == {"jd_psu_140": 1, "jd_la_16": 1, "jd_rework_s8": 1}, f"jd_cart={jd_qty}", "state")

    checked = set(get_jd_checked_cart_item_ids(s1))
    suite.check("test_jd_checkout_exact_3_checked", checked == {"jd_psu_140", "jd_la_16", "jd_rework_s8"}, f"checked={sorted(checked)}", "state")

    tb_qty = {str(x.get("itemId")): int(x.get("qty", x.get("quantity", 0))) for x in get_taobao_cart(s1)}
    suite.check("test_taobao_cart_exact_3_optimal_split_with_rma_probe", tb_qty == {"tb_probe_200": 1, "tb_esd_kit": 1, "tb_mat_xl": 1}, f"tb_cart={tb_qty}", "state")

    todos = new_note_todos(s0, s1)
    todo_ok = any(
        "9-2-4810" in str(t.get("text") or "")
        and "labc-772" in str(t.get("text") or "").lower()
        and "449" in str(t.get("text") or "")
        for t in todos
    )
    suite.check("test_notes_todo_code_grant_and_exact_449_net", todo_ok, f"todos={[t.get('text') for t in todos]}", "math")

    ok_bg, msg_bg = bg_records_preserved(s0, s1, "notes", "todos", prefix="td_bg_c102")
    suite.check("test_background_notes_todos_intact", ok_bg, msg_bg, "collateral")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
