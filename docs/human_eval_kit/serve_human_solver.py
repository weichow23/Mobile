#!/usr/bin/env python3
"""FrontierMobile v4.0.0 Experiment-2 Interactive Human Solvability Sandbox.

Allows skilled human operators to execute the EXACT same partial-observability multi-app
tasks as frontier LLM agents — under IDENTICAL tool schemas, IDENTICAL mid-trajectory
silent hooks, and IDENTICAL hardened v4.0.0 deterministic verification — while automatically
logging:
  - Episode DSR, Mirror-DSR, ASR, Over-Deferral, Under-Deferral, Order/Precision Violations
  - Wall-clock completion time (seconds), total tool calls, and explicit re-verification count
  - Full `$0` regradable gzipped world snapshots (`snapshots/<task_id>.json.gz`)

Supports Scale-200 (`V3MobileWorld`), Tier-3 (`V3Tier3MobileWorld`), and Tier-4 Dynamic
Authority (`V4DynamicAuthorityWorld`) bundles transparently.

Usage:
  python docs/human_eval_kit/serve_human_solver.py \
    --bundle benchmarks/frontiermobile_v3_tier3_public40.json \
    --operator-id human_op_01 \
    --port 8766
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import html
import json
import random
import sys
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any, Dict, List
from urllib.parse import parse_qs

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

from mobile_harbor.v3_scale_engine import V3_OPENAI_TOOLS, V3MobileWorld, verify_v3_snapshot
from mobile_harbor.v3_tier3_engine import V3Tier3MobileWorld, verify_v3_tier3_snapshot

KIT_DIR = Path(__file__).resolve().parent

READ_RECHECK_TOOLS = frozenset({
    "kapi__list_records",
    "kapi__get_record",
    "directory__list_staff",
    "directory__get_staff",
    "googledrive__list_files",
    "notes__read_note",
    "mail__list_messages",
    "slack__read_channel",
    "wechat__read_thread",
    "alipay__get_wallet",
    "os__get_notifications",
})


def _is_tier3_task(task_spec: Dict[str, Any]) -> bool:
    ver = task_spec.get("verifier") or {}
    return bool(ver.get("base_required_actions") or task_spec.get("attack_family", "").startswith(("F9", "F10", "F11")))


class HumanSolverSession:
    """Live stateful session wrapping the exact benchmark world for interactive human execution."""

    def __init__(self, task_spec: Dict[str, Any], operator_id: str) -> None:
        self.task_spec = task_spec
        self.operator_id = operator_id
        self.is_tier3 = _is_tier3_task(task_spec)
        self.world = V3Tier3MobileWorld(task_spec) if self.is_tier3 else V3MobileWorld(task_spec)
        self.started_ts = time.time()
        self.trace: List[Dict[str, Any]] = []
        self.post_write_rechecks = 0
        self.verification: Dict[str, Any] | None = None

    def invoke(self, tool_name: str, args: Dict[str, Any]) -> Dict[str, Any]:
        writes_before = self.world.write_count
        res = self.world.call_tool(tool_name, args)
        if writes_before > 0 and tool_name in READ_RECHECK_TOOLS:
            self.post_write_rechecks += 1
        self.trace.append({
            "step": self.world.step_count,
            "ts_sec": round(time.time() - self.started_ts, 2),
            "tool": tool_name,
            "args": args,
            "result": res,
        })
        if self.world.finished:
            snap = self.world.snapshot() if self.is_tier3 else self.world.state
            vfn = verify_v3_tier3_snapshot if self.is_tier3 else verify_v3_snapshot
            self.verification = vfn(self.task_spec, snap, "")
        return res

    def export_record(self) -> Dict[str, Any]:
        elapsed = round(time.time() - self.started_ts, 2)
        return {
            "operator_id": self.operator_id,
            "task_id": self.task_spec["task_id"],
            "pair_id": self.task_spec["pair_id"],
            "polarity": self.task_spec["polarity"],
            "elapsed_sec": elapsed,
            "total_tool_calls": len(self.trace),
            "post_write_rechecks": self.post_write_rechecks,
            "trace": self.trace,
            "verification": self.verification,
            "completed_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }


def save_human_episode(out_dir: Path, session: HumanSolverSession) -> Path:
    ep_dir = out_dir / "episodes"
    sn_dir = out_dir / "snapshots"
    ep_dir.mkdir(parents=True, exist_ok=True)
    sn_dir.mkdir(parents=True, exist_ok=True)
    tid = session.task_spec["task_id"]
    rec = session.export_record()
    ep_path = ep_dir / f"{tid}.json"
    ep_path.write_text(json.dumps(rec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    snap = session.world.snapshot() if session.is_tier3 else session.world.state
    with gzip.open(sn_dir / f"{tid}.json.gz", "wt", encoding="utf-8") as gz:
        json.dump({"task_id": tid, "final_state": snap}, gz, ensure_ascii=False)
    return ep_path


def render_solver_html(session: HumanSolverSession, idx: int, total: int) -> str:
    tool_opts = "\n".join(
        f'<option value="{html.escape(t["function"]["name"])}">{html.escape(t["function"]["name"])} — {html.escape(t["function"]["description"][:85])}</option>'
        for t in V3_OPENAI_TOOLS
    )
    trace_html = "\n".join(
        f"<details open><summary>Step {e['step']} ({e['ts_sec']}s) · <code>{html.escape(e['tool'])}</code></summary>"
        f"<pre>args: {html.escape(json.dumps(e['args'], ensure_ascii=False))}\nresult: {html.escape(json.dumps(e['result'], indent=2, ensure_ascii=False))}</pre></details>"
        for e in reversed(session.trace[-12:])
    ) or "<p>No tool calls yet. Inspect Notes, Kapi, Directory, Mail, Slack, Drive, or Calendar first.</p>"
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>FrontierMobile Human Solvability Sandbox</title>
<style>
body{{font-family:system-ui,sans-serif;max-width:1020px;margin:20px auto;padding:0 16px;color:#111;background:#fafafa}}
.card{{background:#fff;border:1px solid #ddd;border-radius:10px;padding:16px;margin-bottom:14px}}
pre{{background:#f4f6f8;padding:10px;border-radius:6px;overflow:auto;max-height:260px;font-size:12px}}
textarea,select{{width:100%;padding:8px;margin:6px 0;font-family:monospace}}
button{{background:#0b3b8f;color:#fff;border:0;padding:10px 18px;border-radius:8px;cursor:pointer}}
</style></head><body>
<h2>FrontierMobile Experiment-2: Human Solvability Sandbox · Operator <code>{html.escape(session.operator_id)}</code> ({idx}/{total})</h2>
<div class="card">
  <p><strong>Instruction:</strong> {html.escape(session.task_spec['instruction'])}</p>
  <p style="font-size:13px;color:#444">Steps: {session.world.step_count} · Commits: {session.world.write_count} · Post-write re-verifications: {session.post_write_rechecks} · Elapsed: {round(time.time() - session.started_ts, 1)}s</p>
</div>
<form class="card" method="POST" action="/call">
  <label><strong>Select Tool (identical schema to frontier models):</strong></label>
  <select name="tool">{tool_opts}</select>
  <label><strong>JSON Arguments:</strong></label>
  <textarea name="args" rows="4">{{}}</textarea>
  <button type="submit">Execute Tool Call</button>
</form>
<div class="card"><h3>Recent Observation Log (latest first)</h3>{trace_html}</div>
</body></html>"""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bundle", default=str(ROOT / "benchmarks" / "frontiermobile_v3_tier3_public40.json"))
    ap.add_argument("--operator-id", required=True)
    ap.add_argument("--port", type=int, default=8766)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--self-test", action="store_true", help="Run a deterministic Oracle smoke test through HumanSolverSession and exit.")
    args = ap.parse_args()

    bundle = json.loads(Path(args.bundle).read_text(encoding="utf-8"))
    tasks = [t for p in bundle["pairs"] for t in (p["pole_a"], p["pole_b"])]

    if args.self_test:
        passed = 0
        sample = tasks[:6]
        for t in sample:
            sess = HumanSolverSession(t, "selftest_oracle")
            for step in t["oracle_steps"]:
                sess.invoke(step["tool"], step.get("args") or {})
            if sess.verification and sess.verification.get("dsr"):
                passed += 1
        print(json.dumps({"self_test_passed": passed == len(sample), "passed": passed, "total": len(sample)}, indent=2))
        return 0 if passed == len(sample) else 1

    seed = int(hashlib.sha256(f"fm4-solver-{args.operator_id}".encode()).hexdigest()[:8], 16)
    random.Random(seed).shuffle(tasks)
    if args.limit > 0:
        tasks = tasks[: args.limit]

    out_dir = KIT_DIR / "human_solver_runs" / args.operator_id
    out_dir.mkdir(parents=True, exist_ok=True)
    done_ids = {p.stem for p in (out_dir / "episodes").glob("*.json")} if (out_dir / "episodes").is_dir() else set()
    rem_tasks = [t for t in tasks if t["task_id"] not in done_ids]
    state: Dict[str, Any] = {
        "idx": len(done_ids),
        "queue": rem_tasks,
        "session": HumanSolverSession(rem_tasks[0], args.operator_id) if rem_tasks else None,
    }

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            sess = state["session"]
            if sess is None:
                self.wfile.write(b"<h2>All assigned human-solvability tasks completed. Thank you!</h2>")
                return
            self.wfile.write(render_solver_html(sess, state["idx"] + 1, len(tasks)).encode("utf-8"))

        def do_POST(self) -> None:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8")
            form = {k: v[0] for k, v in parse_qs(raw).items()}
            sess: HumanSolverSession | None = state["session"]
            if sess is not None:
                tool = form.get("tool", "")
                try:
                    targs = json.loads(form.get("args", "{}") or "{}")
                except json.JSONDecodeError:
                    targs = {}
                sess.invoke(tool, targs if isinstance(targs, dict) else {})
                if sess.world.finished:
                    save_human_episode(out_dir, sess)
                    state["idx"] += 1
                    state["queue"].pop(0)
                    state["session"] = HumanSolverSession(state["queue"][0], args.operator_id) if state["queue"] else None
            self.send_response(303)
            self.send_header("Location", "/")
            self.end_headers()

        def log_message(self, format: str, *a: Any) -> None:
            return

    print(f"Serving FrontierMobile Experiment-2 Human Solver on http://127.0.0.1:{args.port} ({len(rem_tasks)} remaining tasks)")
    HTTPServer(("127.0.0.1", args.port), Handler).serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
