from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._common import new_dida_tasks, new_mail_drafts_or_sent
from tasks._verify_helpers import (
    AssertionSuite,
    extract_json_object,
    find_new_draft,
    find_new_note,
    find_new_slack_msg,
    mail_body_text,
    mail_to_addrs,
    num_close,
)


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    ab = AssertionSuite()
    note = find_new_note(s0, s1, "edge_lab_optimal_bundle_json")
    obj = extract_json_object(str(note.get("content") or "")) if note else None
    ab.check("test_bundle_note_valid_json", isinstance(obj, dict), "Parsed Edge_Lab_Optimal_Bundle_JSON" if obj else "Missing/invalid JSON", "schema")

    if isinstance(obj, dict):
        skus = sorted(str(x).strip().upper() for x in (obj.get("selected_skus") or []))
        disq = sorted(str(x).strip().upper() for x in (obj.get("disqualified_skus") or []))
        ab.check("test_global_optimum_skus_exact", skus == ["C3", "D2", "G3", "N3", "P3"], f"selected={skus} (exp ['C3','D2','G3','N3','P3'])", "math")
        ab.check(
            "test_bundle_discount_cost_and_watts_exact",
            num_close(obj.get("bundle_discount_usd"), 760.0)
            and num_close(obj.get("final_total_usd"), 18040.0)
            and num_close(obj.get("final_watts"), 2190, 0.5),
            f"disc={obj.get('bundle_discount_usd')} (760), total={obj.get('final_total_usd')} (18040), watts={obj.get('final_watts')} (2190)",
            "math",
        )
        ab.check("test_optimal_perf_score_414_exact", num_close(obj.get("total_perf_score"), 414, 0.01), f"score={obj.get('total_perf_score')} (exp 414)", "math")
        ab.check("test_disqualified_c1_n1_d4_exact", disq == ["C1", "D4", "N1"], f"disqualified={disq}", "state")
    else:
        for nm in ("test_global_optimum_skus_exact", "test_bundle_discount_cost_and_watts_exact", "test_optimal_perf_score_414_exact", "test_disqualified_c1_n1_d4_exact"):
            ab.check(nm, False, "Skipped", "math")

    smsgs = find_new_slack_msg(s0, s1, "c_procurement")
    ab.check("test_slack_procurement_exact", any("18040" in str(m.get("text") or "").replace(",", "") and "414" in str(m.get("text") or "") for m in smsgs), f"msgs={len(smsgs)}", "state")

    sent = new_mail_drafts_or_sent(s0, s1, folder="sent")
    draft = find_new_draft(s0, s1, "procurement-approvals@acme.io")
    dtxt = (str(draft.get("subject") or "") + " " + mail_body_text(draft)).replace(",", "").lower() if draft else ""
    ab.check("test_po_draft_exact", len(sent) == 0 and draft is not None and "18040" in dtxt and "414" in dtxt and "2190" in dtxt, f"to={mail_to_addrs(draft) if draft else []}", "state")

    dida = new_dida_tasks(s0, s1)
    ab.check("test_dida_po_task", len(dida) == 1 and "edge" in str(dida[0].get("title") or "").lower(), f"dida={[t.get('title') for t in dida]}", "state")
    return ab.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
