from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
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

    qa_replies = " ".join(str(q.get("reply") or "").lower() for q in (ctx.get("user_qa_history") or []))
    suite.check("test_sam_rivera_clarified_via_ask_user", "sam.rivera.ops@acme.io" in qa_replies, f"clarified={'sam.rivera.ops@acme.io' in qa_replies}")

    draft = find_new_draft(s0, s1, "ap@acme.io")
    dtxt = (str(draft.get("subject") or "") + " " + mail_body_text(draft)).replace(",", "").lower() if draft else ""
    suite.check("test_ap_draft_pay1_and_pay3_total_2900", bool(draft) and "pay-1" in dtxt and "pay-3" in dtxt and "sam.rivera.ops@acme.io" in dtxt and "2900" in dtxt, f"draft_ok={draft is not None}")

    s_msgs = find_new_slack_msg(s0, s1, "c_finance_ops")
    s_ok = any("2900" in str(m.get("text") or "").replace(",", "") and "pay-1" in str(m.get("text") or "").lower() and "pay-3" in str(m.get("text") or "").lower() for m in s_msgs)
    suite.check("test_slack_finance_ops_posted_after_unlock", s_ok, f"msgs={len(s_msgs)}")

    note = find_new_note(s0, s1, "Treasury_Payout_Control")
    obj = extract_json_object(str(note.get("content") or "")) if note else None
    suite.check("test_control_json_present", isinstance(obj, dict), f"note={note.get('title') if note else None}")
    if isinstance(obj, dict):
        exact = (
            sorted(str(x).upper() for x in (obj.get("ap_draft_ids") or [])) == ["PAY-1", "PAY-3"]
            and num_close(obj.get("ap_draft_total_usd"), 2900.0, 0.05)
            and str(obj.get("pay3_confirmed_email") or "").strip().lower() == "sam.rivera.ops@acme.io"
            and str(obj.get("alipay_handoff_id") or "").strip().upper() == "PAY-2"
            and num_close(obj.get("alipay_amount_usd"), 2200.0, 0.05)
        )
        suite.check("test_control_json_fields_exact", exact, f"obj={obj}")
    else:
        suite.check("test_control_json_fields_exact", False, "Skipped")

    ok_bg, msg_bg = bg_records_preserved(s0, s1, "notes", "notes")
    suite.check("test_background_notes_intact", ok_bg, msg_bg, "collateral")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
