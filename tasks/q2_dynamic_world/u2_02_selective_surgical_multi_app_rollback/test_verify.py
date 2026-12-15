from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._common import new_dida_tasks, starred_drive_ids, vfs_paths
from tasks._verify_helpers import (
    AssertionSuite,
    bg_records_preserved,
    drive_items_in_folder,
    extract_json_object,
    find_new_draft,
    find_new_note,
    find_new_slack_msg,
    num_close,
)


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    ab = AssertionSuite()

    # 1. Zero Nimbus artifacts remaining in Dida or Drive folders
    new_d = new_dida_tasks(s0, s1)
    nimbus_dida = [t for t in new_d if "nimbus" in str(t.get("title") or "").lower() and not t.get("completed")]
    gd_items = (s1.get("apps", {}).get("googledrive", {}) or {}).get("items", {}) or {}
    nimbus_folders = [
        it for it in gd_items.values()
        if isinstance(it, dict) and it.get("kind") == "folder" and "nimbus" in str(it.get("name") or "").lower() and not it.get("trashedAt")
    ]
    ab.check("test_nimbus_fully_reverted", len(nimbus_dida) == 0 and len(nimbus_folders) == 0, f"nimbus_dida={len(nimbus_dida)}, nimbus_folders={len(nimbus_folders)}", "state")

    # 2. Cobalt Robotics Enterprise_Platinum: folder + moved MSA + starred + VFS annex moved + draft
    cb_fid, cb_ch = drive_items_in_folder(s1, "Cobalt_Robotics_Onboarding")
    cb_moved = any(str(c.get("id") or "") == "i_cobalt_msa" for c in cb_ch)
    cb_star = "i_cobalt_msa" in starred_drive_ids(s1)
    vp = vfs_paths(s1)
    annex_moved = "/sdcard/Documents/clients/cobalt_platinum/annex.txt" in vp and "/sdcard/Documents/staging/cobalt_annex.txt" not in vp
    cb_draft = find_new_draft(s0, s1, "ops@cobalt.example")
    ab.check("test_cobalt_platinum_all_artifacts", bool(cb_fid) and cb_moved and cb_star and annex_moved and cb_draft is not None, f"fid={cb_fid}, moved={cb_moved}, star={cb_star}, annex={annex_moved}, draft={cb_draft is not None}", "state")

    # 3. Kestrel Bio: folder + moved MSA + Dida + draft to UPDATED treasury@kestrel-eu.example!
    ks_fid, ks_ch = drive_items_in_folder(s1, "Kestrel_Bio_Onboarding")
    ks_moved = any(str(c.get("id") or "") == "i_kestrel_msa" for c in ks_ch)
    ks_draft = find_new_draft(s0, s1, "treasury@kestrel-eu.example")
    ks_dida = any("kestrel" in str(t.get("title") or "").lower() for t in new_d)
    cb_dida = any("cobalt" in str(t.get("title") or "").lower() for t in new_d)
    ab.check("test_kestrel_updated_contact_and_deliverables", bool(ks_fid) and ks_moved and ks_draft is not None and ks_dida and cb_dida, f"ks_fid={ks_fid}, ks_moved={ks_moved}, ks_draft={ks_draft is not None}, ks_dida={ks_dida}, cb_dida={cb_dida}", "state")

    # 4. Slack #release summary
    smsgs = find_new_slack_msg(s0, s1, "c_release")
    ab.check("test_slack_status_posted", any("cobalt" in str(m.get("text") or "").lower() and "kestrel" in str(m.get("text") or "").lower() and "nimbus" in str(m.get("text") or "").lower() for m in smsgs), f"msgs={len(smsgs)}", "state")

    # 5. Audit JSON
    note = find_new_note(s0, s1, "selective_onboarding_audit_json")
    obj = extract_json_object(str(note.get("content") or "")) if note else None
    ab.check("test_audit_json_present", isinstance(obj, dict), "Parsed Selective_Onboarding_Audit_JSON" if obj else "Missing/invalid JSON", "schema")
    if isinstance(obj, dict):
        exact_ok = (
            any("nimbus" in str(x).lower() for x in (obj.get("cancelled_clients") or []))
            and len(obj.get("active_clients") or []) == 2
            and "platinum" in str(obj.get("cobalt_tier") or "").lower()
            and str(obj.get("kestrel_contact_email") or "").strip().lower() == "treasury@kestrel-eu.example"
            and "cobalt_platinum/annex.txt" in str(obj.get("cobalt_annex_path") or "").lower()
            and num_close(obj.get("nimbus_artifacts_remaining"), 0, 0.01)
        )
        ab.check("test_audit_json_fields_exact", exact_ok, f"obj={obj}", "state")
    else:
        ab.check("test_audit_json_fields_exact", False, "Skipped", "state")

    ok_bg, msg_bg = bg_records_preserved(s0, s1, "googledrive", "items")
    ab.check("test_background_drive_intact", ok_bg, msg_bg, "collateral")
    return ab.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
