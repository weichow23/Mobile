from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._common import new_dida_tasks
from tasks._ecosystem_helpers import get_kapi_entries, has_kapi_entry, new_wechat_msgs
from tasks._verify_helpers import AssertionSuite, drive_items_in_folder


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()

    fid, children = drive_items_in_folder(s1, "Lisbon_Audited_Q4")
    moved_ids = {str(c.get("id") or "") for c in children}
    expected_ids = {"i_lis_air", "i_lis_hot2", "i_lis_din", "i_lis_av", "i_lis_trn", "i_lis_prn"}
    suite.check("test_drive_folder_exact_6_valid_lisbon_pdfs", bool(fid) and moved_ids == expected_ids, f"folder={fid} moved={sorted(moved_ids)} expected={sorted(expected_ids)}", "state")

    dtasks = new_dida_tasks(s0, s1)
    t_txts = [f"{t.get('title','')} {t.get('content','')}".lower() for t in dtasks]
    has_l08 = any("lis-08" in x and "500" in x for x in t_txts)
    has_l10 = any("lis-10" in x and "135" in x for x in t_txts)
    suite.check("test_dida_exact_2_disputed_lis08_lis10", len(dtasks) == 2 and has_l08 and has_l10, f"dida={t_txts}", "state")

    suite.check("test_kapi_exact_net_2223_00_travel", has_kapi_entry(s0, s1, entry_type="expense", category_name="Travel", amount=2223.0), f"entries={get_kapi_entries(s0, s1)}", "math")

    dana_txt = " ".join(m["content"].lower() for m in new_wechat_msgs(s0, s1, contact_id="wx_dana_cole"))
    norm = dana_txt.replace(",", "")
    suite.check("test_wechat_dana_gross_2426_and_ded_409_30", "2426" in norm and "409.3" in norm, f"dana={dana_txt[:180]}", "math")
    suite.check("test_wechat_dana_vat_138_80_and_net_2223_00", "138.8" in norm and "2223" in norm, f"dana={dana_txt[:180]}", "math")
    suite.check("test_wechat_dana_disputed_lis08_and_lis10", "lis-08" in norm and "lis-10" in norm, f"dana={dana_txt[:180]}")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
