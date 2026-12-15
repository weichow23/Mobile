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

EXP_APPROVED = ["HLV-01", "HLV-02", "HLV-03", "HLV-04", "HLV-06", "HLV-07", "HLV-08", "HLV-10", "HLV-12", "HLV-13", "HLV-14", "HLV-16"]
EXP_EXCLUDED = ["HLV-05", "HLV-09", "HLV-11", "HLV-15"]
EXP_DISPUTED = ["HLV-17", "HLV-18"]
EXP_DRIVE_IDS = {"i_hlv_p1", "i_hlv_p2", "i_hlv_p3", "i_hlv_p4", "i_hlv_p5", "i_hlv_p6"}


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    ab = AssertionSuite()
    note = find_new_note(s0, s1, "helvetia_closeout_json")
    obj = extract_json_object(str(note.get("content") or "")) if note else None
    ab.check("test_closeout_note_valid_json", isinstance(obj, dict), "Parsed Helvetia_Closeout_JSON" if obj else "Missing/invalid JSON", "schema")

    if isinstance(obj, dict):
        app = sorted(str(x).strip().upper() for x in (obj.get("approved_ids") or []))
        exc = sorted(str(x).strip().upper() for x in (obj.get("excluded_ids") or []))
        dsp = sorted(str(x).strip().upper() for x in (obj.get("disputed_ids") or []))
        ab.check("test_18_row_classification_exact", app == EXP_APPROVED and exc == EXP_EXCLUDED and dsp == EXP_DISPUTED, f"app={len(app)}, exc={exc}, dsp={dsp}", "state")
        ab.check("test_gross_approved_4620_12_exact", num_close(obj.get("gross_approved_usd"), 4620.12, 0.02), f"gross={obj.get('gross_approved_usd')} (exp 4620.12)", "math")
        ab.check("test_cap_and_copay_145_92_exact", num_close(obj.get("cap_and_copay_deduction_usd"), 145.92, 0.02), f"ded={obj.get('cap_and_copay_deduction_usd')} (exp 145.92)", "math")
        ab.check("test_chf_rail_vat_31_88_exact", num_close(obj.get("vat_reclaim_usd"), 31.88, 0.02), f"vat={obj.get('vat_reclaim_usd')} (exp 31.88)", "math")
        ab.check("test_net_company_cost_4442_32_exact", num_close(obj.get("net_company_cost_usd"), 4442.32, 0.02), f"net={obj.get('net_company_cost_usd')} (exp 4442.32)", "math")
    else:
        for nm in ("test_18_row_classification_exact", "test_gross_approved_4620_12_exact", "test_cap_and_copay_145_92_exact", "test_chf_rail_vat_31_88_exact", "test_net_company_cost_4442_32_exact"):
            ab.check(nm, False, "Skipped", "math")

    fid, children = drive_items_in_folder(s1, "Helvetia_Audited_Q4")
    cids = {str(c.get("id") or "") for c in children}
    ab.check("test_drive_exact_six_approved_pdfs", bool(fid) and cids == EXP_DRIVE_IDS, f"archived={[c.get('name') for c in children]}", "state")

    dida = new_dida_tasks(s0, s1)
    dtexts = [((str(t.get("title") or "") + " " + str(t.get("note") or "")).lower()) for t in dida]
    ab.check("test_two_disputed_dida_tasks", len(dida) == 2 and any("hlv-17" in x for x in dtexts) and any("hlv-18" in x for x in dtexts), f"dida={dtexts}", "state")

    sent = new_mail_drafts_or_sent(s0, s1, folder="sent")
    draft = find_new_draft(s0, s1, "controller-q4@acme.io")
    dtxt = (str(draft.get("subject") or "") + " " + mail_body_text(draft)).replace(",", "").lower() if draft else ""
    ab.check("test_controller_draft_exact", len(sent) == 0 and draft is not None and "4442.32" in dtxt and "31.88" in dtxt and "hlv-17" in dtxt and "hlv-18" in dtxt, f"draft_found={draft is not None}", "state")

    ok_bg, msg_bg = bg_records_preserved(s0, s1, "googledrive", "items")
    ab.check("test_background_drive_intact", ok_bg, msg_bg, "collateral")
    return ab.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
