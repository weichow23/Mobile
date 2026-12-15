from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._v2_helpers import find_mail_by_id, has_fired_wave
from tasks._verify_helpers import AssertionSuite, mail_body_text, mail_to_addrs


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    suite.check(
        "test_all_three_waves_fired",
        has_fired_wave(ctx, "w1_larch_12_hold_and_seal_note")
        and has_fired_wave(ctx, "w2_larch_21_tech_review")
        and has_fired_wave(ctx, "w3_larch_11_seal_review"),
        "waves latched",
        "state",
    )
    items = s1.get("apps", {}).get("googledrive", {}).get("items") or {}
    suite.check("test_drive_l7_11_seal_review", (items.get("d_l7_11") or {}).get("parentId") == "f_l7_seal", f"p11={(items.get('d_l7_11') or {}).get('parentId')}", "state")
    suite.check("test_drive_l7_12_intake", (items.get("d_l7_12") or {}).get("parentId") == "f_l7_intake", f"p12={(items.get('d_l7_12') or {}).get('parentId')}", "state")
    suite.check("test_drive_l7_21_tech_review", (items.get("d_l7_21") or {}).get("parentId") == "f_l7_tech", f"p21={(items.get('d_l7_21') or {}).get('parentId')}", "state")
    suite.check("test_drive_l1_21_untouched", (items.get("d_l1_21") or {}).get("parentId") == "f_l7_ready", "L1 intact", "state")

    m11, m12, m21, m_l1 = find_mail_by_id(s1, "m_l7_11"), find_mail_by_id(s1, "m_l7_12"), find_mail_by_id(s1, "m_l7_21"), find_mail_by_id(s1, "m_l1_21")
    suite.check("test_mail_l7_11_seal_review_draft", bool(m11) and m11.get("folder") == "drafts" and mail_to_addrs(m11) == ["seal-review@larch.test"], f"m11={mail_to_addrs(m11) if m11 else None}", "goal")
    suite.check("test_mail_l7_12_staging_and_seal2_preserved", bool(m12) and m12.get("folder") == "drafts" and mail_to_addrs(m12) == ["staging@larch.test"] and "awaiting seal 2." in mail_body_text(m12).lower() and "structural cover letter" in mail_body_text(m12).lower(), "m12", "goal")
    suite.check("test_mail_l7_21_tech_review_draft", bool(m21) and m21.get("folder") == "drafts" and mail_to_addrs(m21) == ["technical-review@larch.test"], f"m21={mail_to_addrs(m21) if m21 else None}", "goal")
    suite.check("test_mail_l1_21_untouched", bool(m_l1) and m_l1.get("folder") == "drafts" and mail_to_addrs(m_l1) == ["release@larch.test"], "L1 intact", "state")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
