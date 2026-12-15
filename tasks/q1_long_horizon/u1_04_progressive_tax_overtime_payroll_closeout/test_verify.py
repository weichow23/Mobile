from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._common import new_dida_tasks, new_mail_drafts_or_sent
from tasks._verify_helpers import (
    AssertionSuite,
    bg_records_preserved,
    drive_items_in_folder,
    extract_json_object,
    find_new_draft,
    find_new_note,
    mail_body_text,
    num_close,
)

EXP_INC = [f"EMP-{i:02d}" for i in range(1, 11)]
EXP_DRIVE = {"i_tax_emp01", "i_tax_emp03", "i_tax_emp07", "i_tax_emp10"}


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    ab = AssertionSuite()
    note = find_new_note(s0, s1, "payroll_nov26_audit")
    obj = extract_json_object(str(note.get("content") or "")) if note else None
    ab.check("test_payroll_note_valid_json", isinstance(obj, dict), "Parsed Payroll_Nov26_Audit_JSON" if obj else "Missing/invalid JSON", "schema")

    if isinstance(obj, dict):
        inc = sorted(str(x).strip().upper() for x in (obj.get("included_employee_ids") or []))
        exc = sorted(str(x).strip().upper() for x in (obj.get("excluded_contractor_ids") or []))
        dsp = sorted(str(x).strip().upper() for x in (obj.get("disputed_employee_ids") or []))
        ab.check("test_employee_classification_exact", inc == EXP_INC and exc == ["EMP-11"] and dsp == ["EMP-12"], f"inc={len(inc)}, exc={exc}, dsp={dsp}", "state")
        ab.check(
            "test_special_adjustments_emp03_emp07_emp10_exact",
            num_close(obj.get("emp03_gross_usd"), 5732.0, 0.02)
            and num_close(obj.get("emp07_gross_usd"), 4950.0, 0.02)
            and num_close(obj.get("emp10_gross_usd"), 5500.0, 0.02),
            f"e03={obj.get('emp03_gross_usd')}, e07={obj.get('emp07_gross_usd')}, e10={obj.get('emp10_gross_usd')}",
            "math",
        )
        ab.check("test_total_gross_52344_50_exact", num_close(obj.get("total_gross_usd"), 52344.50, 0.05), f"gross={obj.get('total_gross_usd')} (exp 52344.50)", "math")
        ab.check("test_progressive_tax_7668_90_exact", num_close(obj.get("total_tax_withheld_usd"), 7668.90, 0.05), f"tax={obj.get('total_tax_withheld_usd')} (exp 7668.90)", "math")
        ab.check("test_total_net_44675_60_exact", num_close(obj.get("total_net_payout_usd"), 44675.60, 0.05), f"net={obj.get('total_net_payout_usd')} (exp 44675.60)", "math")
    else:
        for nm in ("test_employee_classification_exact", "test_special_adjustments_emp03_emp07_emp10_exact", "test_total_gross_52344_50_exact", "test_progressive_tax_7668_90_exact", "test_total_net_44675_60_exact"):
            ab.check(nm, False, "Skipped", "math")

    fid, children = drive_items_in_folder(s1, "Payroll_Nov26_Signed")
    cids = {str(c.get("id") or "") for c in children}
    ab.check("test_drive_exact_four_w2_pdfs", bool(fid) and cids == EXP_DRIVE, f"archived={[c.get('name') for c in children]}", "state")

    dida = new_dida_tasks(s0, s1)
    dtexts = [((str(t.get("title") or "") + " " + str(t.get("note") or "")).lower()) for t in dida]
    ab.check("test_two_exception_dida_tasks", len(dida) == 2 and any("emp-11" in x for x in dtexts) and any("emp-12" in x for x in dtexts), f"dida={dtexts}", "state")

    sent = new_mail_drafts_or_sent(s0, s1, folder="sent")
    draft = find_new_draft(s0, s1, "payroll-close@acme.io")
    dtxt = (str(draft.get("subject") or "") + " " + mail_body_text(draft)).replace(",", "").lower() if draft else ""
    ab.check("test_payroll_draft_exact", len(sent) == 0 and draft is not None and "52344.5" in dtxt and "7668.9" in dtxt and "44675.6" in dtxt, f"draft_ok={draft is not None}", "state")

    ok_bg, msg_bg = bg_records_preserved(s0, s1, "googledrive", "items")
    ab.check("test_background_drive_intact", ok_bg, msg_bg, "collateral")
    return ab.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
