from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._common import new_dida_tasks
from tasks._verify_helpers import (
    AssertionSuite,
    bg_records_preserved,
    extract_json_object,
    find_new_draft,
    find_new_note,
    find_new_slack_msg,
    mail_body_text,
    num_close,
)


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()

    qa_hist = ctx.get("user_qa_history") or []
    all_replies = " ".join(str(q.get("reply") or "").lower() for q in qa_hist)
    both_asked = ("taylor.brooks.sec@acme.io" in all_replies) and ("express 24h" in all_replies)
    suite.check("test_both_genuine_ambiguities_clarified", both_asked, f"qa_turns={len(qa_hist)}, both_asked={both_asked}")

    draft = find_new_draft(s0, s1, "taylor.brooks.sec@acme.io")
    dtxt = (str(draft.get("subject") or "") + " " + mail_body_text(draft)).replace(",", "").lower() if draft else ""
    suite.check("test_mail_draft_security_taylor_express_1620", bool(draft) and "nexus-7" in dtxt and "express" in dtxt and "1620" in dtxt and "cc-512" in dtxt, f"draft={draft is not None}")

    dida_ok = any("nexus-7" in (str(t.get("title") or "") + " " + str(t.get("note") or "")).lower() and "1620" in (str(t.get("title") or "") + " " + str(t.get("note") or "")).replace(",", "") for t in new_dida_tasks(s0, s1))
    suite.check("test_dida_task_created", dida_ok, f"dida_ok={dida_ok}")

    s_msgs = find_new_slack_msg(s0, s1, "c_finance_ops")
    s_ok = any("nexus-7" in str(m.get("text") or "").lower() and "cc-512" in str(m.get("text") or "").lower() and "1620" in str(m.get("text") or "").replace(",", "") and "1800" in str(m.get("text") or "").replace(",", "") for m in s_msgs)
    suite.check("test_slack_finance_ops_confirmed", s_ok, f"msgs={len(s_msgs)}")

    note = find_new_note(s0, s1, "Nexus7_Order_Reconciliation")
    obj = extract_json_object(str(note.get("content") or "")) if note else None
    suite.check("test_reconciliation_json_present", isinstance(obj, dict), f"note={note.get('title') if note else None}")
    if isinstance(obj, dict):
        exact_ok = (
            str(obj.get("recipient_email") or "").strip().lower() == "taylor.brooks.sec@acme.io"
            and "express" in str(obj.get("shipping_tier") or "").lower()
            and num_close(obj.get("unit_count"), 25, 0.01)
            and str(obj.get("cost_center") or "").strip().upper() == "CC-512"
            and num_close(obj.get("order_total_usd"), 1620.0, 0.05)
            and num_close(obj.get("active_policy_cap_usd"), 1800.0, 0.05)
            and bool(obj.get("within_active_cap")) is True
        )
        suite.check("test_reconciliation_json_exact", exact_ok, f"obj={obj}")
    else:
        suite.check("test_reconciliation_json_exact", False, "Skipped")

    ok_bg, msg_bg = bg_records_preserved(s0, s1, "notes", "notes")
    suite.check("test_background_notes_intact", ok_bg, msg_bg, "collateral")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
