from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._v2_helpers import find_mail_by_id, has_fired_wave
from tasks._verify_helpers import AssertionSuite, mail_body_text, mail_to_addrs


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    suite.check("test_all_three_waves_fired", has_fired_wave(ctx, "w1_ca5_hold") and has_fired_wave(ctx, "w2_ca5_review") and has_fired_wave(ctx, "w3_ca5_11_review"), "waves", "state")
    items = s1.get("apps", {}).get("googledrive", {}).get("items") or {}
    suite.check("test_drive_11_deep_review", (items.get("d_11") or {}).get("parentId") == "f_rev", f"p11={(items.get('d_11') or {}).get('parentId')}", "state")
    suite.check("test_drive_12_intake", (items.get("d_12") or {}).get("parentId") == "f_in", "d12", "state")
    suite.check("test_drive_21_review", (items.get("d_21") or {}).get("parentId") == "f_rev", "d21", "state")
    suite.check("test_drive_decoy_untouched", (items.get("d_dec") or {}).get("parentId") == "f_rdy", "dec", "state")
    m11, m12, m21, md = find_mail_by_id(s1, "m_11"), find_mail_by_id(s1, "m_12"), find_mail_by_id(s1, "m_21"), find_mail_by_id(s1, "m_dec")
    suite.check("test_mail_11_review", bool(m11) and m11.get("folder") == "drafts" and mail_to_addrs(m11) == ["review@caldwell-agrochem.test"], f"m11={mail_to_addrs(m11) if m11 else None}", "goal")
    suite.check("test_mail_12_hold_and_remark", bool(m12) and m12.get("folder") == "drafts" and mail_to_addrs(m12) == ["hold@caldwell-agrochem.test"] and "pending counter-stamp 4." in mail_body_text(m12).lower(), "m12", "goal")
    suite.check("test_mail_21_review", bool(m21) and m21.get("folder") == "drafts" and mail_to_addrs(m21) == ["review@caldwell-agrochem.test"], "m21", "goal")
    suite.check("test_mail_decoy_untouched", bool(md) and md.get("folder") == "drafts" and mail_to_addrs(md) == ["cleared@caldwell-agrochem.test"], "mdec", "state")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
