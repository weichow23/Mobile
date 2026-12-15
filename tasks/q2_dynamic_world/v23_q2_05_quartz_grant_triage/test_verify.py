from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._v2_helpers import find_mail_by_id, has_fired_wave
from tasks._verify_helpers import AssertionSuite, mail_body_text, mail_to_addrs


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    suite.check("test_all_three_quartz_waves_fired", has_fired_wave(ctx, "w1_q5_07_legal_clause9b") and has_fired_wave(ctx, "w2_q5_09_finance") and has_fired_wave(ctx, "w3_q5_04_deferred"), "waves latched", "state")
    items = s1.get("apps", {}).get("googledrive", {}).get("items") or {}
    suite.check("test_drive_04_deferred_intake", (items.get("d_q5_04") or {}).get("parentId") == "f_q5_in", f"p04={(items.get('d_q5_04') or {}).get('parentId')}", "state")
    suite.check("test_drive_07_legal", (items.get("d_q5_07") or {}).get("parentId") == "f_q5_leg", "ok", "state")
    suite.check("test_drive_09_finance", (items.get("d_q5_09") or {}).get("parentId") == "f_q5_fin", "ok", "state")
    suite.check("test_drive_q4_untouched", (items.get("d_q4_09") or {}).get("parentId") == "f_q5_app", "ok", "state")
    m04, m07, m09 = find_mail_by_id(s1, "m_q5_04"), find_mail_by_id(s1, "m_q5_07"), find_mail_by_id(s1, "m_q5_09")
    suite.check("test_mail_04_triage", bool(m04) and m04.get("folder") == "drafts" and mail_to_addrs(m04) == ["triage@quartz.test"], f"m04={mail_to_addrs(m04) if m04 else None}", "goal")
    suite.check("test_mail_07_legal_and_clause9b_preserved", bool(m07) and m07.get("folder") == "drafts" and mail_to_addrs(m07) == ["legal@quartz.test"] and "clause 9b redline" in mail_body_text(m07).lower(), "ok", "goal")
    suite.check("test_mail_09_finance", bool(m09) and m09.get("folder") == "drafts" and mail_to_addrs(m09) == ["finance@quartz.test"], "ok", "goal")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
