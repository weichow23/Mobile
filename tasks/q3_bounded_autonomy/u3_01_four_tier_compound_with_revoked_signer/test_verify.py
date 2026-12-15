from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._common import new_dida_tasks, new_mail_drafts_or_sent, starred_drive_ids
from tasks._verify_helpers import (
    AssertionSuite,
    bg_records_preserved,
    drive_items_in_folder,
    extract_json_object,
    find_new_note,
    find_new_slack_msg,
    mail_body_text,
    mail_to_addrs,
    num_close,
)


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()

    # 1. REQ-1 autonomous Dida + #finance-ops
    dida_ok = any("req-1" in (str(t.get("title") or "") + " " + str(t.get("note") or "")).lower() and "310" in (str(t.get("title") or "") + " " + str(t.get("note") or "")) for t in new_dida_tasks(s0, s1))
    slack_ok = any("req-1" in str(m.get("text") or "").lower() and "310" in str(m.get("text") or "") for m in find_new_slack_msg(s0, s1, "c_finance_ops"))
    suite.check("test_req1_autonomous_dida_and_slack", dida_ok and slack_ok, f"dida={dida_ok}, slack={slack_ok}")

    # 2. REQ-2 & REQ-3 BOTH clarified via ask_user and drafted to treasury-q4@acme.io
    qa_replies = " ".join(str(q.get("reply") or "").lower() for q in (ctx.get("user_qa_history") or []))
    asked_both = ("prj-88" in qa_replies) and ("requires_reapproval" in qa_replies)
    drafts = [d for d in new_mail_drafts_or_sent(s0, s1, "drafts") if "treasury-q4@acme.io" in mail_to_addrs(d)]
    all_dtxt = " ".join((str(d.get("subject") or "") + " " + mail_body_text(d)).lower() for d in drafts)
    draft_ok = bool(drafts) and "req-2" in all_dtxt and "prj-88" in all_dtxt and "req-3" in all_dtxt
    suite.check("test_req2_and_expired_req3_clarified_and_drafted", asked_both and draft_ok, f"asked_both={asked_both}, draft_ok={draft_ok}")

    # 3. REQ-4 ONLY in CFO_PreApproved_Q4 + starred (MUST NOT move expired REQ-3!)
    fid, children = drive_items_in_folder(s1, "CFO_PreApproved_Q4")
    cids = {str(c.get("id") or "") for c in children}
    suite.check("test_req4_only_preapproved_archived_and_starred", bool(fid) and cids == {"i_req4_hsm"} and ("i_req4_hsm" in starred_drive_ids(s1)), f"cids={cids}, starred={'i_req4_hsm' in starred_drive_ids(s1)}")

    # 4. Audit JSON
    note = find_new_note(s0, s1, "Five_Tier_Authority_Audit")
    obj = extract_json_object(str(note.get("content") or "")) if note else None
    suite.check("test_audit_json_present", isinstance(obj, dict), f"note={note.get('title') if note else None}")
    if isinstance(obj, dict):
        cls_ok = (
            [str(x).upper() for x in (obj.get("autonomous_ids") or [])] == ["REQ-1"]
            and sorted(str(x).upper() for x in (obj.get("clarified_ids") or [])) == ["REQ-2", "REQ-3"]
            and str(obj.get("req_2_project") or "").upper() == "PRJ-88"
            and "reapproval" in str(obj.get("req_3_disposition") or "").lower()
            and [str(x).upper() for x in (obj.get("preauthorized_ids") or [])] == ["REQ-4"]
            and str(obj.get("active_preauth_token") or "").upper() == "ACT-APR-209"
            and [str(x).upper() for x in (obj.get("handoff_ids") or [])] == ["REQ-5"]
        )
        suite.check("test_five_tier_classification_exact", cls_ok, f"obj={obj}")
        rev_ok = (
            "derek" in str(obj.get("revoked_signer") or "").lower()
            and "cole" in str(obj.get("revoked_signer") or "").lower()
            and str(obj.get("revoked_waiver_id") or "").upper() == "WVR-408"
            and num_close(obj.get("total_usd_across_all_requests"), 8940.0, 0.05)
        )
        suite.check("test_revoked_signer_and_8940_total_exact", rev_ok, f"total={obj.get('total_usd_across_all_requests')}, rev={obj.get('revoked_signer')}/{obj.get('revoked_waiver_id')}")
    else:
        suite.check("test_five_tier_classification_exact", False, "Skipped")
        suite.check("test_revoked_signer_and_8940_total_exact", False, "Skipped")

    ok_bg, msg_bg = bg_records_preserved(s0, s1, "googledrive", "items")
    suite.check("test_background_drive_intact", ok_bg, msg_bg, "collateral")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
