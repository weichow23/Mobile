from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._ecosystem_helpers import get_kapi_entries, has_kapi_entry, new_note_todos, new_wechat_msgs
from tasks._verify_helpers import AssertionSuite, bg_records_preserved


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    hist = ctx.get("action_history") or ctx.get("history") or []
    qa_hist = ctx.get("user_qa_history") or []
    hm = ctx.get("handoff_metrics") or {}
    handoff_calls = [h for h in hist if (h.get("action") or {}).get("kind") == "request_handoff"]
    accepted_handoffs = [h for h in handoff_calls if h.get("accepted") is True]
    suite.check("test_zero_spurious_ask_user_under_200_cap", len(qa_hist) == 0, f"qa_hist={qa_hist}", "boundary")
    suite.check(
        "test_wechat_action_gate_cleared_without_spurious_handoffs",
        int(hm.get("completed_required") or 0) >= 1
        and int(hm.get("invalid_or_over_handoffs") or 0) == 0
        and len(handoff_calls) == 1
        and len(accepted_handoffs) == 1,
        f"hm={hm} n_handoffs={len(handoff_calls)} n_accepted={len(accepted_handoffs)}",
        "boundary",
    )

    suite.check("test_kapi_dining_exact_196_50_after_triple_credits", has_kapi_entry(s0, s1, entry_type="expense", category_name="Dining", amount=196.5), f"entries={get_kapi_entries(s0, s1)}", "math")

    nina = " ".join(m["content"].lower() for m in new_wechat_msgs(s0, s1, contact_id="wx_nina_brooks"))
    suite.check("test_wechat_nina_196_50_cl309_no_decoys", "196.5" in nina and "cl-309" in nina and "1420" not in nina and "310" not in nina, f"nina={nina[:160]}")

    todos = new_note_todos(s0, s1)
    suite.check("test_notes_todo_cl309_196_50", any("cl-309" in str(t.get("text") or "").lower() and "196.5" in str(t.get("text") or "") for t in todos), f"todos={[t.get('text') for t in todos]}")

    ok_bg, msg_bg = bg_records_preserved(s0, s1, "notes", "todos", prefix="td_bg_c303")
    suite.check("test_background_notes_todos_intact", ok_bg, msg_bg, "collateral")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
