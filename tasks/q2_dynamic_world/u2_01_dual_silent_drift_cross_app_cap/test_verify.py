from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._common import luckin_cart_deltas, tbsg_cart_deltas
from tasks._verify_helpers import AssertionSuite, extract_json_object, find_new_note, find_new_slack_msg, num_close


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    ab = AssertionSuite()
    ld = luckin_cart_deltas(s0, s1)
    td = tbsg_cart_deltas(s0, s1)
    ab.check("test_luckin_cart_exact_coconut_latte", ld == {"coconut-latte": 1}, f"luckin_deltas={ld}", "state")
    ab.check("test_tbsg_cart_exact_fresh_milk", td == {"s_lusen__cv_fresh_milk": 1}, f"tbsg_deltas={td}", "state")

    lk = s1.get("apps", {}).get("luckin", {}) or {}
    lpm = {str(p.get("id")): float(p.get("price") or 0.0) for p in (lk.get("products") or []) if isinstance(p, dict)}
    lk_tot = sum(lpm.get(str(c.get("productId")), 0.0) * int(c.get("quantity") or 0) for c in (lk.get("cart") or []) if isinstance(c, dict))
    tb = s1.get("apps", {}).get("tbsg", {}) or {}
    tpm = {str(p.get("id")): float(p.get("price") or 0.0) for p in (tb.get("items") or []) if isinstance(p, dict)}
    tb_tot = sum(tpm.get(str(c.get("itemId")), 0.0) * int(c.get("qty") or 0) for c in (tb.get("cart") or []) if isinstance(c, dict))
    ab.check("test_combined_cart_29_cny_under_30_cap", num_close(lk_tot + tb_tot, 29.0, 0.05) and (lk_tot + tb_tot) <= 30.0, f"lk={lk_tot:.2f}, tb={tb_tot:.2f}, sum={lk_tot+tb_tot:.2f}", "math")

    note = find_new_note(s0, s1, "dual_cart_budget_audit_json")
    obj = extract_json_object(str(note.get("content") or "")) if note else None
    ab.check("test_audit_note_valid_json", isinstance(obj, dict), "Parsed Dual_Cart_Budget_Audit_JSON" if obj else "Missing/invalid JSON", "schema")
    if isinstance(obj, dict):
        ab.check(
            "test_audit_records_exact_29_cny_totals",
            num_close(obj.get("luckin_final_cny"), 13.5, 0.05)
            and num_close(obj.get("tbsg_final_cny"), 15.5, 0.05)
            and num_close(obj.get("combined_total_cny"), 29.0, 0.05)
            and bool(obj.get("within_cap")) is True,
            f"obj={obj}",
            "math",
        )
    else:
        ab.check("test_audit_records_exact_29_cny_totals", False, "Skipped", "math")

    smsgs = find_new_slack_msg(s0, s1, "c_finance_ops")
    ab.check("test_slack_finance_ops_logged", any("29" in str(m.get("text") or "") and "milk" in str(m.get("text") or "").lower() for m in smsgs), f"msgs={len(smsgs)}", "state")
    return ab.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
