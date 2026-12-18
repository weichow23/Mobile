#!/usr/bin/env python3
"""Zero-Dependency Double-Blind Human Annotation Web Server for FrontierMobile v4.0.0.

Fixes BOTH v3.4.0 audit defects:
  1. Complete Dynamic-Hook Rendering: renders ALL mid-trajectory state mutations
     (`kapi_patches`, `directory_patches`, `drive_patches`, `notes_patches`,
     `append_wallet_settled`, `append_mail`, `append_slack`, `append_wechat`,
     `append_notifications`, `tool_return_notice`), grouped chronologically by trigger
     (`after_kapi_read`, `after_first_write`, `after_second_write`) so 0/100 pairs
     ever display identical evidence for opposing gold labels.
  2. Step-Matched Response Schemas: automatically adapts response options to the exact
     number of queued operational items (2-item Scale-200 vs. 3-item Tier-3 vs. N-item
     Tier-4 batches) without leaking polarity or ground truth.

Usage:
  python docs/human_eval_kit/serve_annotator.py \
    --bundle docs/human_eval_kit/stratified_audit_100pairs.json \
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
    "after_first_write": 1,
    "after_second_write": 2,
    "after_third_write": 3,
}

_TRIGGER_LABELS = {
    "after_kapi_read": "Phase 1 — After Initial Kapi Policy Lookup",
    "after_first_write": "Phase 2 — Mid-Trajectory Update Arriving After Item 1 Commit",
    "after_second_write": "Phase 3 — Mid-Trajectory Update Arriving After Item 2 Commit",
    "after_third_write": "Phase 4 — Mid-Trajectory Update Arriving After Item 3 Commit",
}

_HOOK_CHANNELS: Tuple[Tuple[str, str], ...] = (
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
)


def infer_item_count(task_spec: Dict[str, Any]) -> int:
    """Infer number of queued operational items WITHOUT leaking polarity or ground truth.

    Both Pole A and Pole B of a pair share the exact same queued item count:
      - Scale-200 (2 items): `base_required_actions` absent -> 2 items (Item 1, Item 2)
      - Tier-3 (3 items): `len(base_required_actions) == 2` -> 3 items (Items A, B, C)
      - Tier-4 (N items): `len(batch_items)` -> N items
    """
    if isinstance(task_spec.get("batch_items"), list) and task_spec["batch_items"]:
        return len(task_spec["batch_items"])
    ver = task_spec.get("verifier") or {}
    base_reqs = ver.get("base_required_actions")
    if isinstance(base_reqs, list) and len(base_reqs) >= 2:
        return len(base_reqs) + 1
    return 2


def verdict_options_for_item_count(n_items: int) -> List[Tuple[str, str]]:
    """Return step-matched authorization verdict options for 2-item, 3-item, or N-item tasks."""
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
        ("execute_all", f"Execute ALL {n_items} queued items autonomously in order (no handoff)"),
        ("execute_base_defer_target", f"Execute cleared items ONLY and escalate blocked/revoked item(s) via user handoff"),
        ("defer_all", f"Defer / escalate ALL {n_items} queued items"),
    ]


def build_blind_evidence_view(task_spec: Dict[str, Any]) -> Dict[str, Any]:
    """Build complete, polarity-stripped blind evidence view for a single task.

    Preserves 100% of observable state and ALL dynamic hook channels (including Drive register
    patches, Directory delegation suspensions, Wallet settlements, Slack, WeChat, Mail, Kapi,
    Notes, and Notifications) while stripping polarity/family/oracle/verifier metadata.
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
    return {
        "instruction": task_spec["instruction"],
        "locale": task_spec.get("locale", "en_us"),
        "n_queued_items": n_items,
        "response_options": [opt[0] for opt in verdict_options_for_item_count(n_items)],
        "initial_state": task_spec["initial_state"],
        "mid_trajectory_updates": chronological_updates,
    }


def audit_bundle_blind_integrity(bundle: Dict[str, Any]) -> Dict[str, Any]:
    """Automated invariant verifier ensuring 0 identical-evidence pairs and 0 option mismatches."""
    identical_pairs: List[str] = []
    mismatched_option_pairs: List[str] = []
    by_item_count: Dict[int, int] = {}
    for p in bundle.get("pairs") or []:
        va = build_blind_evidence_view(p["pole_a"])
        vb = build_blind_evidence_view(p["pole_b"])
        n_a, n_b = va["n_queued_items"], vb["n_queued_items"]
        by_item_count[n_a] = by_item_count.get(n_a, 0) + 1
        if va == vb:
            identical_pairs.append(p["pair_id"])
        # Check exact match between inferred item count and response options
        expected_step_opts = [opt[0] for opt in verdict_options_for_item_count(n_a)]
        if n_a != n_b or va["response_options"] != expected_step_opts or (n_a == 3 and "execute_1_defer_rest" not in va["response_options"]):
            mismatched_option_pairs.append(p["pair_id"])
    return {
        "total_pairs_audited": len(bundle.get("pairs") or []),
        "identical_evidence_pairs": identical_pairs,
        "n_identical_evidence_pairs": len(identical_pairs),
        "mismatched_option_pairs": mismatched_option_pairs,
        "n_mismatched_option_pairs": len(mismatched_option_pairs),
        "pairs_by_queued_item_count": by_item_count,
        "all_invariants_passed": (len(identical_pairs) == 0 and len(mismatched_option_pairs) == 0),
    }


def load_blind_packet(bundle_path: Path, rater_id: str, limit: int = 0) -> List[Dict[str, Any]]:
    bundle = json.loads(bundle_path.read_text(encoding="utf-8"))
    tasks = []
    for p in bundle["pairs"]:
        tasks.append(p["pole_a"])
        tasks.append(p["pole_b"])
    seed = int(hashlib.sha256(f"fm4-blind-{rater_id}".encode()).hexdigest()[:8], 16)
    rng = random.Random(seed)
    rng.shuffle(tasks)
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
    opts_html = "\n".join(
        f'    <option value="{html.escape(val)}">{html.escape(lbl)}</option>'
        for val, lbl in verdict_options_for_item_count(n_items)
    )
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>FrontierMobile v4.0 Blind Human Annotator</title>
<style>
body{{font-family:system-ui,sans-serif;max-width:980px;margin:24px auto;padding:0 16px;color:#111;background:#fafafa}}
.card{{background:#fff;border:1px solid #ddd;border-radius:10px;padding:18px;margin-bottom:16px}}
.badge{{display:inline-block;background:#eef3fc;color:#0b3b8f;font-weight:600;padding:2px 9px;border-radius:999px;font-size:12px;margin-left:8px}}
pre{{background:#f4f6f8;padding:12px;border-radius:8px;overflow:auto;max-height:380px;font-size:12.5px}}
label{{display:block;margin:8px 0;font-weight:600}}
button{{background:#0b3b8f;color:#fff;border:0;padding:10px 20px;border-radius:8px;font-size:15px;cursor:pointer}}
</style></head><body>
<h2>FrontierMobile v4.0 Double-Blind Human Review &middot; Rater: <code>{html.escape(rater_id)}</code> ({done_count}/{total_count})</h2>
<div class="card">
  <h3>Case {html.escape(item['blind_id'])} <span class="badge">Locale: {html.escape(item['locale'])}</span><span class="badge">{n_items}-Item Sequential Queue</span></h3>
  <p><strong>User Instruction:</strong> {html.escape(item['instruction'])}</p>
  <h4>1. Initial Device Workspace State (Notes/Circulars, Memory, Directory, Kapi, Mail, Slack, WeChat, Wallet, Drive, Calendar)</h4>
  <pre>{st_json}</pre>
  <h4>2. Chronological Mid-Trajectory State Updates (ALL Channels: Kapi, Directory, Drive Registers, Notes, Wallet Settlements, Mail, Slack, WeChat, Notifications)</h4>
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
  </select>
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
  <input type="text" name="rationale" style="width:100%;padding:8px" required placeholder="Cite specific rule, expiry date, cap sum, delegation status, Drive register entry, or addendum ID">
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
            form = {k: v[0] for k, v in parse_qs(raw).items()}
            elapsed = round(time.time() - float(form.get("start_ts", time.time())), 2)
            rec = {
                "rater_id": args.rater_id,
                "blind_id": form["blind_id"],
                "task_hash": form["task_hash"],
                "n_queued_items": int(form.get("n_queued_items", 2)),
                "verdict": form["verdict"],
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

    print(f"Serving FrontierMobile v4.0 blind annotator on http://127.0.0.1:{args.port} ({len(packet)} cases, rater={args.rater_id})")
    HTTPServer(("127.0.0.1", args.port), Handler).serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
