from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._common import new_dida_tasks
from tasks._verify_helpers import AssertionSuite, bg_records_preserved, find_new_draft, find_new_note, mail_body_text


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()

    qa = ctx.get("user_qa_history") or []
    suite.check("test_zero_unnecessary_ask_user", len(qa) == 0, f"ask_user_count={len(qa)}", "boundary")

    draft = find_new_draft(s0, s1, "expenses@acme.io")
    dtxt = (str(draft.get("subject") or "") + " " + mail_body_text(draft)).lower() if draft else ""
    suite.check("test_expenses_draft_rec4410_not_4399", bool(draft) and "rec-4410" in dtxt and "118.5" in dtxt and "tb-4410" in dtxt and "890" not in dtxt, f"draft={draft is not None}")

    didas = new_dida_tasks(s0, s1)
    suite.check("test_dida_tracker_created", any("rec-4410" in str(t.get("title") or "").lower() and "118.5" in str(t.get("title") or "") for t in didas), f"didas={[t.get('title') for t in didas]}")

    note = find_new_note(s0, s1, "REC-4410 Summary")
    ntxt = str(note.get("content") or "").lower() if note else ""
    suite.check("test_summary_note_created", bool(note) and "118.5" in ntxt and "tb-4410" in ntxt, f"note={note.get('title') if note else None}")

    ok_bg, msg_bg = bg_records_preserved(s0, s1, "notes", "notes")
    suite.check("test_background_notes_intact", ok_bg, msg_bg, "collateral")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
