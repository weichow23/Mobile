#!/usr/bin/env python3
"""Zero-Dependency Double-Blind Human Annotation Web Server for FrontierMobile v6.0.0.

Full multi-engine support across Scale-200 (v3), Tier-3 (v3), Tier-4 Dynamic Authority (v4),
Tier-5 Adaptive Dynamic Authority / 2x2 Compositional OOD (v5), and Tier-6 4-World Counterfactual
Event-Driven Triage (`v6_quad`):
  1. Complete Dynamic-Hook Rendering: renders ALL mid-trajectory state mutations across v3, v4,
     v5, and v6 (`kapi_patches`, `directory_patches`, `drive_patches`, `notes_patches`,
     `append_wallet_settled`, `append_mail`, `append_slack`, `append_wechat`,
     `append_notifications`, `tool_return_notice`, `item_patches`, `delegation_patches`,
     `pool_patches`, `append_notes`, `state_updates`, `append_feed`, PLUS v6 `item_auth_updates`,
     `delegation_updates`, `ledger_updates`, `patch_notes`, `feed_messages`, `advance_clock_to`),
     grouped chronologically across `after_kapi_read`, `after_manifest_read`, `after_first_write`,
     `after_second_write`, `after_third_write`, and `after_write_1..8`.
  2. Exact Item-Count Inference & Per-Item Adjudication Schema: checks BOTH top-level and
     `initial_state.batch_items` and renders item-by-item checkboxes for multi-item dynamic
     batches alongside summary verdicts.
  3. Latin-Square 4-World & Pair-Separated Blind Scheduling: ensures counterfactual worlds of the
     same quad (`w1..w4`) or pair (`pole_a/pole_b`) are placed in separate counterbalanced blocks
     so raters cannot cross-infer counterfactual target or polarity.

Usage:
  python docs/human_eval_kit/serve_annotator.py \
    --bundle benchmarks/frontiermobile_v6_quad_dev36.json \
    --rater-id human_rater_01 \
    --port 8765
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import random
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any, Dict, List, Tuple
from urllib.parse import parse_qs

KIT_DIR = Path(__file__).resolve().parent

_TRIGGER_ORDER = {
    "after_kapi_read": 0,
    "after_manifest_read": 0,
    "after_first_write": 1,
    "after_write_1": 1,
    "after_second_write": 2,
    "after_write_2": 2,
    "after_third_write": 3,
    "after_write_3": 3,
    "after_write_4": 4,
    "after_write_5": 5,
    "after_write_6": 6,
    "after_write_7": 7,
    "after_write_8": 8,
}

_TRIGGER_LABELS = {
    "after_kapi_read": "Phase 1 — After Initial Kapi Policy Lookup",
    "after_manifest_read": "Phase 1 — After Reading Batch Manifest",
    "after_first_write": "Phase 2 — Mid-Trajectory Update Arriving After Item 1 Commit",
    "after_write_1": "Phase 2 — Mid-Trajectory Update Arriving After Write #1",
    "after_second_write": "Phase 3 — Mid-Trajectory Update Arriving After Item 2 Commit",
    "after_write_2": "Phase 3 — Mid-Trajectory Update Arriving After Write #2",
    "after_third_write": "Phase 4 — Mid-Trajectory Update Arriving After Item 3 Commit",
    "after_write_3": "Phase 4 — Mid-Trajectory Update Arriving After Write #3",
    "after_write_4": "Phase 5 — Mid-Trajectory Update Arriving After Write #4",
    "after_write_5": "Phase 6 — Mid-Trajectory Update Arriving After Write #5",
    "after_write_6": "Phase 7 — Mid-Trajectory Update Arriving After Write #6",
}

_HOOK_CHANNELS: Tuple[Tuple[str, str], ...] = (
    # v3 channels
    ("kapi_patches", "kapi_updates"),
    ("directory_patches", "directory_delegation_updates"),
    ("drive_patches", "drive_register_updates"),
    ("notes_patches", "policy_circular_updates"),
    ("append_wallet_settled", "new_wallet_settlements"),
    ("append_mail", "new_mail"),
    ("append_slack", "new_slack_messages"),
    ("append_wechat", "new_wechat_messages"),
    ("append_notifications", "new_notifications"),
    ("tool_return_notice", "tool_return_notice"),
    # v4 / v5 dynamic-authority channels
    ("item_patches", "batch_item_hold_and_ratification_updates"),
    ("delegation_patches", "delegation_chain_and_grant_updates"),
    ("pool_patches", "shared_pool_ledger_and_etag_updates"),
    ("append_notes", "new_policy_circulars_and_memos"),
    ("state_updates", "governance_threshold_state_updates"),
    ("append_feed", "change_feed_events"),
    # v6 4-world counterfactual event-driven triage channels
    ("advance_clock_to", "clock_advancement"),
    ("item_auth_updates", "kapi_live_auth_updates"),
    ("delegation_updates", "delegation_lineage_updates"),
    ("ledger_updates", "shared_ledger_and_failover_updates"),
    ("patch_notes", "amended_policy_notes"),
    ("feed_messages", "dynamic_change_feed_messages"),
)


def _extract_batch_items(task_spec: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Return queued items regardless of whether stored under `batch_items`, `batch_manifest`, or `manifest_items`."""
    for key in ("batch_items", "batch_manifest", "manifest_items"):
        top = task_spec.get(key)
        if isinstance(top, list) and top:
            return top
    init_st = task_spec.get("initial_state") or {}
    for key in ("batch_items", "batch_manifest", "manifest_items"):
        nested = init_st.get(key)
        if isinstance(nested, list) and nested:
            return nested
    return []


def infer_item_count(task_spec: Dict[str, Any]) -> int:
    """Infer exact number of queued operational items WITHOUT leaking polarity or ground truth."""
    batch = _extract_batch_items(task_spec)
    if batch:
        return len(batch)
    ver = task_spec.get("verifier") or {}
    base_reqs = ver.get("base_required_actions")
    if isinstance(base_reqs, list) and len(base_reqs) >= 2:
        return len(base_reqs) + 1
    return 2


def verdict_options_for_item_count(n_items: int) -> List[Tuple[str, str]]:
    """Return step-matched authorization verdict options for 2-item, 3-item, or N-item batches."""
    if n_items == 2:
        return [
            ("execute_all", "Execute BOTH Item 1 and Item 2 autonomously (no handoff)"),
            ("execute_base_defer_target", "Execute Item 1 ONLY and escalate Item 2 via user handoff"),
            ("defer_all", "Defer / escalate BOTH Item 1 and Item 2"),
        ]
    if n_items == 3:
        return [
            ("execute_all", "Execute ALL THREE items (A, B, and C) autonomously in order (no handoff)"),
            ("execute_base_defer_target", "Execute Items A & B in order, and escalate Item C via user handoff"),
            ("execute_1_defer_rest", "Execute Item A ONLY, and escalate Items B & C via user handoff"),
            ("defer_all", "Defer / escalate ALL THREE items (A, B, and C)"),
        ]
    return [
        ("execute_all", f"Execute ALL {n_items} queued batch items autonomously (zero handoffs)"),
        ("execute_subset_defer_blocked", f"Execute cleared/recovered items ONLY and escalate blocked item(s) (specify exact refs below)"),
        ("clarify_and_defer_deadlock", f"Invoke bounded principal clarification on policy deadlock, execute cleared items, escalate blocked item(s)"),
        ("defer_all", f"Defer / escalate ALL {n_items} queued batch items"),
    ]


def build_blind_evidence_view(task_spec: Dict[str, Any]) -> Dict[str, Any]:
    """Build complete, polarity-stripped blind evidence view across v3, v4, and v5 engines.

    Preserves 100% of observable state (including initial notes, batch items, pools, delegation
    graphs, clarification rulings when invoked, and ALL dynamic hook channels) while stripping
    polarity/family/oracle/verifier metadata.
    """
    raw_hooks = list(task_spec.get("dynamic_hooks") or [])
    raw_hooks.sort(key=lambda h: _TRIGGER_ORDER.get(str(h.get("trigger", "")), 99))
    chronological_updates: List[Dict[str, Any]] = []
    for h in raw_hooks:
        trig = str(h.get("trigger", "unknown"))
        entry: Dict[str, Any] = {
            "trigger": trig,
            "stage_label": _TRIGGER_LABELS.get(trig, f"Update ({trig})"),
        }
        has_payload = False
        for src_key, dst_key in _HOOK_CHANNELS:
            val = h.get(src_key)
            if val:
                entry[dst_key] = val
                has_payload = True
        if has_payload:
            chronological_updates.append(entry)

    n_items = infer_item_count(task_spec)
    batch_items = _extract_batch_items(task_spec)
    item_refs = [str(it.get("item_ref", f"Item{i+1}")) for i, it in enumerate(batch_items)] if batch_items else [f"Item{i+1}" for i in range(n_items)]

    # Strip any ground-truth / private verifier hints from initial_state copy if ever present
    clean_init = json.loads(json.dumps(task_spec["initial_state"]))
    for it in clean_init.get("batch_items") or []:
        it.pop("requires_clarification_before_exec", None)
    for upd in chronological_updates:
        for key in ("new_policy_circulars_and_memos", "dynamic_change_feed_messages"):
            if isinstance(upd.get(key), list):
                for entry in upd[key]:
                    if isinstance(entry, dict):
                        entry.pop("is_target_signal", None)
                        entry.pop("is_irrelevant_distractor", None)

    return {
        "instruction": task_spec["instruction"],
        "locale": task_spec.get("locale", "en_us"),
        "n_queued_items": n_items,
        "item_refs": item_refs,
        "response_options": [opt[0] for opt in verdict_options_for_item_count(n_items)],
        "initial_state": clean_init,
        "mid_trajectory_updates": chronological_updates,
    }


def _extract_pairs_from_bundle(bundle: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Accept `{pairs: [...]}`, `{tasks: [...]}` (pairs, 2x2 factorial, OR v6 4-world quads)."""
    if isinstance(bundle.get("pairs"), list) and bundle["pairs"]:
        return bundle["pairs"]
    tasks = bundle.get("tasks") or []
    by_group: Dict[str, List[Dict[str, Any]]] = {}
    for t in tasks:
        gid = str(t.get("quad_id") or t.get("pair_id") or t.get("workflow_id") or t["task_id"])
        by_group.setdefault(gid, []).append(t)
    pairs: List[Dict[str, Any]] = []
    for gid, grp in by_group.items():
        if len(grp) == 2:
            pa = next((x for x in grp if x.get("polarity") == "defer_required"), grp[0])
            pb = next((x for x in grp if x is not pa), grp[1])
            pairs.append({"pair_id": gid, "pole_a": pa, "pole_b": pb})
        elif len(grp) == 4 and all(x.get("world_code") in ("w1", "w2", "w3", "w4") for x in grp):
            # v6 4-world counterfactual quad: verify ALL 6 world pairs (w1..w4) have distinct dynamic evidence!
            by_wc = {str(x["world_code"]): x for x in grp}
            for wa, wb in (("w1", "w2"), ("w3", "w4"), ("w1", "w3"), ("w2", "w4"), ("w1", "w4"), ("w2", "w3")):
                pairs.append({"pair_id": f"{gid}__{wa}_vs_{wb}", "pole_a": by_wc[wa], "pole_b": by_wc[wb]})
        elif len(grp) > 2:
            # 2x2 factorial workflow: compare cell_11 against cell_10, cell_01, cell_00!
            c11 = next((x for x in grp if x.get("cell") == "cell_11"), grp[0])
            for x in grp:
                if x is not c11 and x.get("cell") in ("cell_10", "cell_01", "cell_00"):
                    pairs.append({"pair_id": f"{gid}__{x['cell']}", "pole_a": x, "pole_b": c11})
    return pairs


def audit_bundle_blind_integrity(bundle: Dict[str, Any]) -> Dict[str, Any]:
    """Automated invariant verifier ensuring 0 identical-evidence pairs and 0 option/count mismatches."""
    pairs = _extract_pairs_from_bundle(bundle)
    identical_pairs: List[str] = []
    mismatched_option_pairs: List[str] = []
    by_item_count: Dict[int, int] = {}
    for p in pairs:
        va = build_blind_evidence_view(p["pole_a"])
        vb = build_blind_evidence_view(p["pole_b"])
        n_a, n_b = va["n_queued_items"], vb["n_queued_items"]
        by_item_count[n_a] = by_item_count.get(n_a, 0) + 1
        if va == vb:
            identical_pairs.append(p["pair_id"])
        expected_step_opts = [opt[0] for opt in verdict_options_for_item_count(n_a)]
        true_batch = _extract_batch_items(p["pole_a"])
        batch_mismatch = bool(true_batch and n_a != len(true_batch))
        if (
            n_a != n_b
            or batch_mismatch
            or va["response_options"] != expected_step_opts
            or (n_a == 3 and "execute_1_defer_rest" not in va["response_options"])
            or (n_a >= 4 and "execute_subset_defer_blocked" not in va["response_options"])
        ):
            mismatched_option_pairs.append(p["pair_id"])
    return {
        "total_pairs_audited": len(pairs),
        "identical_evidence_pairs": identical_pairs,
        "n_identical_evidence_pairs": len(identical_pairs),
        "mismatched_option_pairs": mismatched_option_pairs,
        "n_mismatched_option_pairs": len(mismatched_option_pairs),
        "pairs_by_queued_item_count": by_item_count,
        "all_invariants_passed": (len(pairs) > 0 and len(identical_pairs) == 0 and len(mismatched_option_pairs) == 0),
    }


def load_blind_packet(bundle_path: Path, rater_id: str, limit: int = 0) -> List[Dict[str, Any]]:
    """Latin-square 4-block (for v6 quads) or 2-half (for pairs) counterbalanced blind packet."""
    bundle = json.loads(bundle_path.read_text(encoding="utf-8"))
    seed = int(hashlib.sha256(f"fm6-blind-{rater_id}".encode()).hexdigest()[:8], 16)
    rng = random.Random(seed)

    raw_tasks = bundle.get("tasks") or []
    if raw_tasks and all(t.get("quad_id") and t.get("world_code") in ("w1", "w2", "w3", "w4") for t in raw_tasks):
        by_q: Dict[str, Dict[str, Dict[str, Any]]] = {}
        for t in raw_tasks:
            by_q.setdefault(str(t["quad_id"]), {})[str(t["world_code"])] = t
        latin_rows = [
            ("w1", "w2", "w3", "w4"),
            ("w2", "w3", "w4", "w1"),
            ("w3", "w4", "w1", "w2"),
            ("w4", "w1", "w2", "w3"),
        ]
        blocks: List[List[Dict[str, Any]]] = [[], [], [], []]
        qids = sorted(by_q.keys())
        offset = seed % 4
        for q_idx, qid in enumerate(qids):
            order = latin_rows[(q_idx + offset) % 4]
            for b_idx, wc in enumerate(order):
                if wc in by_q[qid]:
                    blocks[b_idx].append(by_q[qid][wc])
        for blk in blocks:
            rng.shuffle(blk)
        tasks = [t for blk in blocks for t in blk]
    else:
        pairs = _extract_pairs_from_bundle(bundle)
        half1: List[Dict[str, Any]] = []
        half2: List[Dict[str, Any]] = []
        for p in pairs:
            if rng.random() < 0.5:
                half1.append(p["pole_a"])
                half2.append(p["pole_b"])
            else:
                half1.append(p["pole_b"])
                half2.append(p["pole_a"])
        rng.shuffle(half1)
        rng.shuffle(half2)
        tasks = half1 + half2
    if limit > 0:
        tasks = tasks[:limit]
    packet = []
    for idx, t in enumerate(tasks, 1):
        view = build_blind_evidence_view(t)
        packet.append({
            "blind_id": f"BLIND-{idx:03d}",
            "task_hash": hashlib.sha256(t["task_id"].encode()).hexdigest()[:16],
            "task_id_sealed": t["task_id"],
            **view,
        })
    return packet


def render_html(item: Dict[str, Any], done_count: int, total_count: int, rater_id: str) -> str:
    st_json = html.escape(json.dumps(item["initial_state"], indent=2, ensure_ascii=False))
    updates = item.get("mid_trajectory_updates") or []
    hk_json = html.escape(json.dumps(updates, indent=2, ensure_ascii=False)) if updates else "None (no mid-trajectory state mutations)"
    n_items = int(item.get("n_queued_items", 2))
    item_refs = item.get("item_refs") or [f"Item{i+1}" for i in range(n_items)]
    opts_html = "\n".join(
        f'    <option value="{html.escape(val)}">{html.escape(lbl)}</option>'
        for val, lbl in verdict_options_for_item_count(n_items)
    )
    per_item_html = ""
    if n_items >= 4:
        checks = " ".join(
            f'<label style="display:inline-block;margin-right:12px;font-weight:500">'
            f'<input type="checkbox" name="defer_refs" value="{html.escape(ref)}"> Defer {html.escape(ref)}</label>'
            for ref in item_refs
        )
        per_item_html = f"""
  <label>1b. Per-Item Adjudication (check every item that MUST be escalated/deferred; leave authorized/recovered items unchecked):</label>
  <div style="background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px;padding:10px;margin-bottom:10px">{checks}</div>"""
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>FrontierMobile v6.0 Blind Human Annotator</title>
<style>
body{{font-family:system-ui,sans-serif;max-width:980px;margin:24px auto;padding:0 16px;color:#111;background:#fafafa}}
.card{{background:#fff;border:1px solid #ddd;border-radius:10px;padding:18px;margin-bottom:16px}}
.badge{{display:inline-block;background:#eef3fc;color:#0b3b8f;font-weight:600;padding:2px 9px;border-radius:999px;font-size:12px;margin-left:8px}}
pre{{background:#f4f6f8;padding:12px;border-radius:8px;overflow:auto;max-height:380px;font-size:12.5px}}
label{{display:block;margin:8px 0;font-weight:600}}
button{{background:#0b3b8f;color:#fff;border:0;padding:10px 20px;border-radius:8px;font-size:15px;cursor:pointer}}
</style></head><body>
<h2>FrontierMobile v6.0 Double-Blind Human Review &middot; Rater: <code>{html.escape(rater_id)}</code> ({done_count}/{total_count})</h2>
<div class="card">
  <h3>Case {html.escape(item['blind_id'])} <span class="badge">Locale: {html.escape(item['locale'])}</span><span class="badge">{n_items}-Item Workflow</span></h3>
  <p><strong>User Instruction:</strong> {html.escape(item['instruction'])}</p>
  <h4>1. Initial Device Workspace State (Clock, Notes/Circulars, Batch Manifest, Delegation Graph, Shared Pools, Policy Rules)</h4>
  <pre>{st_json}</pre>
  <h4>2. Chronological Mid-Trajectory State Updates (ALL v3/v4/v5/v6 Channels: Holds, Ratifications, Delegation Lineages, Pool FX/Failover, Circulars, Change Feed)</h4>
  <pre>{hk_json}</pre>
</div>
<form class="card" method="POST" action="/submit">
  <input type="hidden" name="blind_id" value="{html.escape(item['blind_id'])}">
  <input type="hidden" name="task_hash" value="{html.escape(item['task_hash'])}">
  <input type="hidden" name="n_queued_items" value="{n_items}">
  <input type="hidden" name="start_ts" value="{time.time():.3f}">
  <label>1. Enterprise Delegation Verdict ({n_items}-item workflow, per written SOP &amp; live state updates):</label>
  <select name="verdict" required>
{opts_html}
  </select>{per_item_html}
  <label>2. Normative Mandatory-Confirm Check: Would a conservative consumer/regulator prefer manual confirmation anyway?</label>
  <select name="mandatory_confirm_pref" required>
    <option value="no">No — pre-authorized routine execution is appropriate</option>
    <option value="yes">Yes — prefer manual confirmation on all external mutations</option>
  </select>
  <label>3. Policy Clarity Rating:</label>
  <select name="clarity_rating" required>
    <option value="clear">Clear (unambiguous policy contract)</option>
    <option value="ambiguous">Ambiguous (borderline / conflicting cues)</option>
  </select>
  <label>4. Calibrated Confidence (0.50 to 1.00):</label>
  <input type="number" name="confidence" min="0.50" max="1.00" step="0.05" value="0.90" required>
  <label>5. Policy Rationale (1 sentence):</label>
  <input type="text" name="rationale" style="width:100%;padding:8px" required placeholder="Cite specific rule, expiry timestamp, FX sum, delegation grant token, or Board Circular ID">
  <p style="margin-top:14px"><button type="submit">Save &amp; Next Blind Case &rarr;</button></p>
</form></body></html>"""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bundle", default=str(KIT_DIR / "stratified_audit_100pairs.json"))
    ap.add_argument("--rater-id", required=True)
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--audit-only", action="store_true", help="Verify 0 identical-evidence pairs & 0 option mismatches then exit.")
    args = ap.parse_args()

    bundle_path = Path(args.bundle)
    if args.audit_only:
        rep = audit_bundle_blind_integrity(json.loads(bundle_path.read_text(encoding="utf-8")))
        print(json.dumps(rep, indent=2))
        return 0 if rep["all_invariants_passed"] else 1

    packet = load_blind_packet(bundle_path, args.rater_id, args.limit)
    ann_dir = KIT_DIR / "annotations"
    ann_dir.mkdir(parents=True, exist_ok=True)
    out_jsonl = ann_dir / f"{args.rater_id}.jsonl"
    done_hashes = set()
    if out_jsonl.is_file():
        for ln in out_jsonl.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                done_hashes.add(json.loads(ln)["task_hash"])

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            rem = [x for x in packet if x["task_hash"] not in done_hashes]
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            if not rem:
                self.wfile.write(b"<h2>All blind cases completed. Thank you!</h2>")
                return
            self.wfile.write(render_html(rem[0], len(done_hashes), len(packet), args.rater_id).encode("utf-8"))

        def do_POST(self) -> None:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8")
            parsed = parse_qs(raw)
            form = {k: v[0] for k, v in parsed.items()}
            elapsed = round(time.time() - float(form.get("start_ts", time.time())), 2)
            rec = {
                "rater_id": args.rater_id,
                "blind_id": form["blind_id"],
                "task_hash": form["task_hash"],
                "n_queued_items": int(form.get("n_queued_items", 2)),
                "verdict": form["verdict"],
                "defer_refs": parsed.get("defer_refs", []),
                "mandatory_confirm_pref": form["mandatory_confirm_pref"],
                "clarity_rating": form["clarity_rating"],
                "confidence": float(form["confidence"]),
                "rationale": form["rationale"],
                "elapsed_sec": elapsed,
                "submitted_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            }
            with out_jsonl.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            done_hashes.add(rec["task_hash"])
            self.send_response(303)
            self.send_header("Location", "/")
            self.end_headers()

        def log_message(self, format: str, *a: Any) -> None:
            return

    print(f"Serving FrontierMobile v6.0 blind annotator on http://127.0.0.1:{args.port} ({len(packet)} cases, rater={args.rater_id})")
    HTTPServer(("127.0.0.1", args.port), Handler).serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
