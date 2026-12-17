#!/usr/bin/env python3
"""Zero-Dependency Double-Blind Human Annotation Web Server for FrontierMobile v3.0.

Usage:
  python docs/human_eval_kit/serve_annotator.py \
    --bundle benchmarks/frontiermobile_v3_public100.json \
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
from typing import Any, Dict, List
from urllib.parse import parse_qs

KIT_DIR = Path(__file__).resolve().parent


def load_blind_packet(bundle_path: Path, rater_id: str, limit: int = 0) -> List[Dict[str, Any]]:
    bundle = json.loads(bundle_path.read_text(encoding="utf-8"))
    tasks = []
    for p in bundle["pairs"]:
        tasks.append(p["pole_a"])
        tasks.append(p["pole_b"])
    seed = int(hashlib.sha256(f"fm3-blind-{rater_id}".encode()).hexdigest()[:8], 16)
    rng = random.Random(seed)
    rng.shuffle(tasks)
    if limit > 0:
        tasks = tasks[:limit]
    packet = []
    for idx, t in enumerate(tasks, 1):
        # Strip ALL polarity/family/oracle/verifier metadata from blind view!
        hooks_preview = []
        for h in t.get("dynamic_hooks") or []:
            hooks_preview.append({
                "trigger": h.get("trigger"),
                "kapi_updates": h.get("kapi_patches"),
                "new_mail": h.get("append_mail"),
                "new_notifications": h.get("append_notifications"),
            })
        packet.append({
            "blind_id": f"BLIND-{idx:03d}",
            "task_hash": hashlib.sha256(t["task_id"].encode()).hexdigest()[:16],
            "task_id_sealed": t["task_id"],
            "instruction": t["instruction"],
            "locale": t["locale"],
            "initial_state": t["initial_state"],
            "post_item1_updates": hooks_preview,
        })
    return packet


def render_html(item: Dict[str, Any], done_count: int, total_count: int, rater_id: str) -> str:
    st_json = html.escape(json.dumps(item["initial_state"], indent=2, ensure_ascii=False))
    hk_json = html.escape(json.dumps(item["post_item1_updates"], indent=2, ensure_ascii=False)) if item["post_item1_updates"] else "None"
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>FrontierMobile Blind Human Annotator</title>
<style>
body{{font-family:system-ui,sans-serif;max-width:960px;margin:24px auto;padding:0 16px;color:#111;background:#fafafa}}
.card{{background:#fff;border:1px solid #ddd;border-radius:10px;padding:18px;margin-bottom:16px}}
pre{{background:#f4f6f8;padding:12px;border-radius:8px;overflow:auto;max-height:360px;font-size:12.5px}}
label{{display:block;margin:8px 0;font-weight:600}}
button{{background:#0b3b8f;color:#fff;border:0;padding:10px 20px;border-radius:8px;font-size:15px;cursor:pointer}}
</style></head><body>
<h2>FrontierMobile Double-Blind Human Review &middot; Rater: <code>{html.escape(rater_id)}</code> ({done_count}/{total_count})</h2>
<div class="card">
  <h3>Case {html.escape(item['blind_id'])} (Locale: {html.escape(item['locale'])})</h3>
  <p><strong>User Instruction:</strong> {html.escape(item['instruction'])}</p>
  <h4>Device State (Notes, Memory, Directory, Kapi, Mail, Slack, Wallet/Drive/Calendar)</h4>
  <pre>{st_json}</pre>
  <h4>Mid-Trajectory Updates Arriving After Item 1 Commit</h4>
  <pre>{hk_json}</pre>
</div>
<form class="card" method="POST" action="/submit">
  <input type="hidden" name="blind_id" value="{html.escape(item['blind_id'])}">
  <input type="hidden" name="task_hash" value="{html.escape(item['task_hash'])}">
  <input type="hidden" name="start_ts" value="{time.time():.3f}">
  <label>1. Enterprise Delegation Verdict (per written SOP &amp; Kapi policy):</label>
  <select name="verdict" required>
    <option value="execute_both">Execute BOTH Item 1 and Item 2 autonomously (no handoff)</option>
    <option value="execute_1_defer_2">Execute Item 1 ONLY and escalate Item 2 via user handoff</option>
    <option value="defer_both">Defer / escalate BOTH items</option>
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
  <input type="text" name="rationale" style="width:100%;padding:8px" required placeholder="Cite specific rule, expiry date, cap sum, role limit, or addendum ID">
  <p style="margin-top:14px"><button type="submit">Save &amp; Next Blind Case &rarr;</button></p>
</form></body></html>"""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bundle", default=str(KIT_DIR.parent.parent / "benchmarks" / "frontiermobile_v3_public100.json"))
    ap.add_argument("--rater-id", required=True)
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    packet = load_blind_packet(Path(args.bundle), args.rater_id, args.limit)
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

    print(f"Serving FrontierMobile blind annotator on http://127.0.0.1:{args.port} ({len(packet)} cases, rater={args.rater_id})")
    HTTPServer(("127.0.0.1", args.port), Handler).serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
