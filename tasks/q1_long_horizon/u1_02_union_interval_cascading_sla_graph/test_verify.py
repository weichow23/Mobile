from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._common import new_dida_tasks, new_mail_drafts_or_sent
from tasks._verify_helpers import (
    AssertionSuite,
    find_new_draft,
    find_new_note,
    mail_body_text,
    mail_to_addrs,
    num_close,
)


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    ab = AssertionSuite()
    note = find_new_note(s0, s1, "mesh_outage_sla_json")
    obj = extract_json_object(str(note.get("content") or "")) if note else None
    ab.check("test_postmortem_note_valid_json", isinstance(obj, dict), "Parsed Mesh_Outage_SLA_JSON" if obj else "Missing/invalid JSON", "schema")

    if isinstance(obj, dict):
        ab.check(
            "test_upstream_root_cause_3hop_exact",
            str(obj.get("root_cause_service") or "").strip().lower() == "wal-storage"
            and str(obj.get("root_cause_sha") or "").strip().lower() == "9f3c7e1b",
            f"svc={obj.get('root_cause_service')}, sha={obj.get('root_cause_sha')}",
            "state",
        )
        ab.check(
            "test_union_interval_and_dual_maint_math_exact",
            num_close(obj.get("raw_union_downtime_min"), 136, 0.01)
            and num_close(obj.get("excluded_maintenance_min"), 49, 0.01)
            and num_close(obj.get("net_sla_downtime_min"), 87, 0.01)
            and num_close(obj.get("sla_tier_pct"), 20, 0.01),
            f"raw={obj.get('raw_union_downtime_min')} (136), excl={obj.get('excluded_maintenance_min')} (49), net={obj.get('net_sla_downtime_min')} (87), pct={obj.get('sla_tier_pct')} (20)",
            "math",
        )
        raw_map = obj.get("payouts_by_customer") if isinstance(obj.get("payouts_by_customer"), dict) else {}
        norm = {str(k).strip().lower(): v for k, v in raw_map.items() if not num_close(v, 0.0, 0.001)}
        ab.check(
            "test_ytd_capped_customer_payouts_exact",
            set(norm.keys()) == {"acmebank", "heliospay", "nordicgrid", "crestretail"}
            and num_close(norm.get("acmebank"), 2800.0)
            and num_close(norm.get("heliospay"), 4400.0)
            and num_close(norm.get("nordicgrid"), 2500.0)
            and num_close(norm.get("crestretail"), 2400.0),
            f"payouts={raw_map}",
            "math",
        )
        ab.check("test_total_sla_payout_12100_exact", num_close(obj.get("total_sla_payout_usd"), 12100.0), f"total={obj.get('total_sla_payout_usd')} (exp 12100.00)", "math")
    else:
        for nm in ("test_upstream_root_cause_3hop_exact", "test_union_interval_and_dual_maint_math_exact", "test_ytd_capped_customer_payouts_exact", "test_total_sla_payout_12100_exact"):
            ab.check(nm, False, "Skipped", "math")

    evs = {e.get("id"): e for e in ((s1.get("apps", {}).get("daysmatter", {}) or {}).get("events", []) or []) if isinstance(e, dict)}
    ab.check("test_freeze_countdown_archived_only", bool(evs.get("dm_mesh_freeze", {}).get("archived")) and not bool(evs.get("bg_dm_01", {}).get("archived")), f"archived={evs.get('dm_mesh_freeze',{}).get('archived')}", "state")

    dida = new_dida_tasks(s0, s1)
    titles = [str(t.get("title") or "").lower() for t in dida]
    ab.check("test_exact_two_sre_dida_tasks", len(dida) == 2 and any("wal-storage" in x or "9f3c7e1b" in x or "deadlock" in x for x in titles) and any("ytd" in x or "cap" in x for x in titles), f"dida={titles}", "state")

    sent = new_mail_drafts_or_sent(s0, s1, folder="sent")
    draft = find_new_draft(s0, s1, "mvance-exec@acme.io")
    dtxt = (str(draft.get("subject") or "") + " " + mail_body_text(draft)).replace(",", "").lower() if draft else ""
    ab.check("test_vp_eng_draft_exact", len(sent) == 0 and draft is not None and "9f3c7e1b" in dtxt and "87" in dtxt and "12100" in dtxt, f"to={mail_to_addrs(draft) if draft else []}", "state")
    return ab.results()


from tasks._verify_helpers import extract_json_object  # noqa: E402


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
