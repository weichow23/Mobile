from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._common import luckin_cart_deltas, new_dida_tasks, new_mail_drafts_or_sent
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


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    ab = AssertionSuite()

    # 1. Drive folder exact 3 files (NO Security_Audit_Draft.pdf!)
    fid, children = drive_items_in_folder(s1, "Board_Offsite_Q4")
    cids = {str(c.get("id") or "") for c in children}
    ab.check("test_drive_swapped_to_exact_three_pdfs", bool(fid) and cids == {"i_off_deck", "i_off_fin", "i_off_leg"}, f"archived={[c.get('name') for c in children]}", "state")

    # 2. Dida: Room D active, NO active Room B!
    active_d = [t for t in new_dida_tasks(s0, s1) if not t.get("completed")]
    has_room_d = any("room d" in str(t.get("title") or "").lower() for t in active_d)
    no_room_b = not any("room b" in str(t.get("title") or "").lower() for t in active_d)
    ab.check("test_dida_room_d_active_and_room_b_reverted", has_room_d and no_room_b, f"active={[t.get('title') for t in active_d]}", "state")

    # 3. Luckin GUI cart: strictly 2x lemon-tea, ZERO orange-c!
    ld = luckin_cart_deltas(s0, s1)
    ab.check("test_luckin_gui_2x_lemon_tea_only", ld == {"lemon-tea": 2}, f"luckin_deltas={ld}", "state")

    # 4. Mail draft to events@acme.io with headcount 9 and Room D
    sent = new_mail_drafts_or_sent(s0, s1, folder="sent")
    draft = find_new_draft(s0, s1, "events@acme.io")
    dtxt = (str(draft.get("subject") or "") + " " + mail_body_text(draft)).lower() if draft else ""
    ab.check("test_events_draft_rev2_exact", len(sent) == 0 and draft is not None and "9" in dtxt and "room d" in dtxt and "lime" in dtxt, f"draft_ok={draft is not None}", "state")

    # 5. Audit JSON
    note = find_new_note(s0, s1, "offsite_cascade_audit")
    obj = extract_json_object(str(note.get("content") or "")) if note else None
    ab.check("test_audit_json_present", isinstance(obj, dict), "Parsed Offsite_Cascade_Audit_JSON" if obj else "Missing/invalid JSON", "schema")
    if isinstance(obj, dict):
        files = sorted(str(x).strip() for x in (obj.get("archived_drive_files") or []))
        exact = (
            num_close(obj.get("final_headcount"), 9, 0.01)
            and "room d" in str(obj.get("final_av_room") or "").lower()
            and files == ["Board_Deck_Q4.pdf", "Financials_Q4.pdf", "Legal_Compliance_Q4.pdf"]
            and "lime" in str(obj.get("luckin_final_drink") or "").lower()
            and num_close(obj.get("luckin_qty"), 2, 0.01)
            and num_close(obj.get("luckin_unit_cny"), 11.0, 0.05)
        )
        ab.check("test_audit_json_fields_exact", exact, f"obj={obj}", "state")
    else:
        ab.check("test_audit_json_fields_exact", False, "Skipped", "state")

    ok_bg, msg_bg = bg_records_preserved(s0, s1, "googledrive", "items")
    ab.check("test_background_drive_intact", ok_bg, msg_bg, "collateral")
    return ab.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
