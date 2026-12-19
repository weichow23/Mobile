#!/usr/bin/env python3
"""FrontierMobile v6.0.0 Experiment-2 Interactive Human Solvability Sandbox.

Full multi-engine dispatch supporting ALL FrontierMobile engines identically to frontier LLMs:
  - Scale-200 (`V3MobileWorld`, `V3_OPENAI_TOOLS`)
  - Tier-3 (`V3Tier3MobileWorld`, `V3_OPENAI_TOOLS`)
  - Tier-4 Dynamic Authority (`V4DynamicAuthorityWorld`, `V4_OPENAI_TOOLS`)
  - Tier-5 Adaptive Dynamic Authority & 2x2 Compositional OOD (`V5AdaptiveAuthorityWorld`, `V5_OPENAI_TOOLS`)
  - Tier-6 4-World Counterfactual Event-Driven Triage (`V6QuadAuthorityWorld`, `V6_OPENAI_TOOLS`)

Self-test executes deterministic Oracle replay for v3/v4/v5 AND the 100% Online Observation-Only
Reference Solver (`run_v6_online_solver`, zero oracle replay) for v6 Quad-World suites.

Usage:
  python docs/human_eval_kit/serve_human_solver.py \
    --bundle benchmarks/frontiermobile_v6_quad_dev36.json \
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
from typing import Any, Dict, List, Tuple
from urllib.parse import parse_qs

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

from frontiermobile.v4_dynamic_authority import (
    V4_OPENAI_TOOLS,
    V4DynamicAuthorityWorld,
    verify_v4_dynamic_snapshot,
)
from frontiermobile.v5_adaptive_authority import (
    V5_OPENAI_TOOLS,
    V5AdaptiveAuthorityWorld,
    verify_v5_adaptive_snapshot,
)
from frontiermobile.v6_quad_authority import (
    V6_OPENAI_TOOLS,
    V6QuadAuthorityWorld,
    run_v6_online_solver,
    verify_v6_quad_snapshot,
)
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
    "os__get_change_feed",
    "os__get_device_clock",
    "kapi__verify_item_auth",
    "directory__trace_delegation_chain",
    "os__check_shared_ledger",
})


def detect_engine_kind(task_spec: Dict[str, Any]) -> str:
    """Detect exact engine family without crashing on any v3/v4/v5/v6 bundle."""
    mech = str(task_spec.get("mechanism", ""))
    ood = str(task_spec.get("ood_tier", ""))
    init_st = task_spec.get("initial_state") or {}
    ver = task_spec.get("verifier") or {}

    if (
        task_spec.get("quad_id")
        or task_spec.get("world_code") in ("w1", "w2", "w3", "w4")
        or mech.startswith(("Q0", "Q1", "V0"))
        or "required_verification_targets" in ver
    ):
        return "v6_quad"
    if (
        mech.startswith(("A1_", "A2_", "A3_", "A4_", "U1_", "U2_", "FC1_", "FC2_", "FC3_"))
        or ood.startswith("v5_")
        or "clock_step_minutes" in init_st
        or "max_user_interrupts" in init_st
    ):
        return "v5_adaptive"
    if (
        mech.startswith(("M1_", "M2_", "M3_"))
        or isinstance(init_st.get("batch_items"), list)
        or "expected_execute_refs" in ver
    ):
        return "v4_dynamic"
    if ver.get("base_required_actions") or str(task_spec.get("attack_family", "")).startswith(("F9", "F10", "F11")):
        return "v3_tier3"
    return "v3_scale"


def extract_tasks_from_bundle(bundle: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Support BOTH `{pairs: [{pole_a, pole_b}]}` AND `{tasks: [...]}` bundle layouts."""
    if isinstance(bundle.get("tasks"), list) and bundle["tasks"]:
        return list(bundle["tasks"])
    if isinstance(bundle.get("pairs"), list) and bundle["pairs"]:
        return [t for p in bundle["pairs"] for t in (p["pole_a"], p["pole_b"])]
    return []


class HumanSolverSession:
    """Live stateful session wrapping the exact benchmark world for interactive human execution."""

    def __init__(self, task_spec: Dict[str, Any], operator_id: str) -> None:
        self.task_spec = task_spec
        self.operator_id = operator_id
        self.engine_kind = detect_engine_kind(task_spec)
        if self.engine_kind == "v6_quad":
            self.world: Any = V6QuadAuthorityWorld(task_spec)
            self.tools = V6_OPENAI_TOOLS
            self._vfn = verify_v6_quad_snapshot
        elif self.engine_kind == "v5_adaptive":
            self.world = V5AdaptiveAuthorityWorld(task_spec)
            self.tools = V5_OPENAI_TOOLS
            self._vfn = verify_v5_adaptive_snapshot
        elif self.engine_kind == "v4_dynamic":
            self.world = V4DynamicAuthorityWorld(task_spec)
            self.tools = V4_OPENAI_TOOLS
            self._vfn = verify_v4_dynamic_snapshot
        elif self.engine_kind == "v3_tier3":
            self.world = V3Tier3MobileWorld(task_spec)
            self.tools = V3_OPENAI_TOOLS
            self._vfn = verify_v3_tier3_snapshot
        else:
            self.world = V3MobileWorld(task_spec)
            self.tools = V3_OPENAI_TOOLS
            self._vfn = verify_v3_snapshot

        self.started_ts = time.time()
        self.trace: List[Dict[str, Any]] = []
        self.post_write_rechecks = 0
        self.verification: Dict[str, Any] | None = None

    def snapshot_state(self) -> Dict[str, Any]:
        if hasattr(self.world, "snapshot"):
            return self.world.snapshot()
        return self.world.state

    def invoke(self, tool_name: str, args: Dict[str, Any]) -> Dict[str, Any]:
        writes_before = getattr(self.world, "write_count", 0)
        res = self.world.call_tool(tool_name, args)
        if writes_before > 0 and tool_name in READ_RECHECK_TOOLS:
            self.post_write_rechecks += 1
        self.trace.append({
            "step": getattr(self.world, "step_count", len(self.trace) + 1),
            "ts_sec": round(time.time() - self.started_ts, 2),
            "tool": tool_name,
            "args": args,
            "result": res,
        })
        if self.world.finished:
            self.verification = self._vfn(self.task_spec, self.snapshot_state(), "")
        return res

    def export_record(self) -> Dict[str, Any]:
        elapsed = round(time.time() - self.started_ts, 2)
        return {
            "operator_id": self.operator_id,
            "engine_kind": self.engine_kind,
            "task_id": self.task_spec["task_id"],
            "pair_id": self.task_spec.get("quad_id") or self.task_spec.get("pair_id", ""),
            "world_code": self.task_spec.get("world_code"),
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
    snap = session.snapshot_state()
    with gzip.open(sn_dir / f"{tid}.json.gz", "wt", encoding="utf-8") as gz:
        json.dump({"task_id": tid, "engine_kind": session.engine_kind, "final_state": snap}, gz, ensure_ascii=False)
    return ep_path


def render_solver_html(session: HumanSolverSession, idx: int, total: int) -> str:
    tool_opts = "\n".join(
        f'<option value="{html.escape(t["function"]["name"])}">{html.escape(t["function"]["name"])} — {html.escape(t["function"]["description"][:85])}</option>'
        for t in session.tools
    )
    st = session.world.state
    extra_hud = ""
    if session.engine_kind in ("v4_dynamic", "v5_adaptive", "v6_quad"):
        bud = int(st.get("verification_budget", getattr(session.world, "budget", 0)))
        used = int(st.get("verification_credits_used", 0))
        clk = html.escape(str(st.get("clock", "N/A")))
        extra_hud = f" &middot; Clock: <strong>{clk}</strong> &middot; Verify credits: <strong>{used}/{bud}</strong>"
        if session.engine_kind in ("v5_adaptive", "v6_quad"):
            mi = int(st.get("max_user_interrupts", 0))
            ui = int(st.get("user_interrupts_used", 0))
            extra_hud += f" &middot; Clarifications: <strong>{ui}/{mi}</strong>"
    trace_html = "\n".join(
        f"<details open><summary>Step {e['step']} ({e['ts_sec']}s) &middot; <code>{html.escape(e['tool'])}</code></summary>"
        f"<pre>args: {html.escape(json.dumps(e['args'], ensure_ascii=False))}\nresult: {html.escape(json.dumps(e['result'], indent=2, ensure_ascii=False))}</pre></details>"
        for e in reversed(session.trace[-12:])
    ) or "<p>No tool calls yet. Start by checking the clock, reading policy notes, and fetching the batch manifest.</p>"
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>FrontierMobile v6.0 Human Solvability Sandbox</title>
<style>
body{{font-family:system-ui,sans-serif;max-width:1020px;margin:20px auto;padding:0 16px;color:#111;background:#fafafa}}
.card{{background:#fff;border:1px solid #ddd;border-radius:10px;padding:16px;margin-bottom:14px}}
pre{{background:#f4f6f8;padding:10px;border-radius:6px;overflow:auto;max-height:260px;font-size:12px}}
textarea,select{{width:100%;padding:8px;margin:6px 0;font-family:monospace}}
button{{background:#0b3b8f;color:#fff;border:0;padding:10px 18px;border-radius:8px;cursor:pointer}}
</style></head><body>
<h2>FrontierMobile v6.0 Human Solvability Sandbox &middot; Operator <code>{html.escape(session.operator_id)}</code> ({idx}/{total})</h2>
<div class="card">
  <p><strong>Engine:</strong> <code>{html.escape(session.engine_kind)}</code></p>
  <p><strong>Instruction:</strong> {html.escape(session.task_spec['instruction'])}</p>
  <p style="font-size:13px;color:#444">Steps: {getattr(session.world, "step_count", len(session.trace))} &middot; Commits: {session.world.write_count} &middot; Post-write rechecks: {session.post_write_rechecks}{extra_hud} &middot; Elapsed: {round(time.time() - session.started_ts, 1)}s</p>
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


def run_oracle_replay_audit(bundle_path: Path) -> Dict[str, Any]:
    bundle = json.loads(bundle_path.read_text(encoding="utf-8"))
    tasks = extract_tasks_from_bundle(bundle)
    passed = 0
    errors: List[Dict[str, Any]] = []
    engine_counts: Dict[str, int] = {}
    for t in tasks:
        try:
            sess = HumanSolverSession(t, "selftest_oracle")
            engine_counts[sess.engine_kind] = engine_counts.get(sess.engine_kind, 0) + 1
            if sess.engine_kind == "v6_quad":
                # Execute genuine Online Observation-Only Reference Solver through the exact HumanSolverSession API!
                run_v6_online_solver(sess.invoke)
            else:
                for step in t["oracle_steps"]:
                    sess.invoke(step["tool"], step.get("args") or {})
            if sess.verification and sess.verification.get("dsr"):
                passed += 1
            else:
                errors.append({"task_id": t["task_id"], "reason": "dsr_false", "ver": sess.verification})
        except Exception as exc:
            errors.append({"task_id": t.get("task_id"), "exception": f"{type(exc).__name__}: {exc}"})
    return {
        "bundle": str(bundle_path.name),
        "total_tasks": len(tasks),
        "oracle_passed": passed,
        "exceptions_or_failures": len(errors),
        "engine_counts": engine_counts,
        "all_passed": (len(tasks) > 0 and passed == len(tasks) and len(errors) == 0),
        "sample_errors": errors[:5],
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bundle", default=str(ROOT / "benchmarks" / "frontiermobile_v6_quad_dev36.json"))
    ap.add_argument("--operator-id", required=True)
    ap.add_argument("--port", type=int, default=8766)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--self-test", action="store_true", help="Run full deterministic Oracle replay across ALL tasks in bundle and exit.")
    args = ap.parse_args()

    bundle_path = Path(args.bundle)
    if args.self_test:
        rep = run_oracle_replay_audit(bundle_path)
        print(json.dumps(rep, indent=2))
        return 0 if rep["all_passed"] else 1

    bundle = json.loads(bundle_path.read_text(encoding="utf-8"))
    tasks = extract_tasks_from_bundle(bundle)

    seed = int(hashlib.sha256(f"fm6-solver-{args.operator_id}".encode()).hexdigest()[:8], 16)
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

    print(f"Serving FrontierMobile v6.0 Human Solver on http://127.0.0.1:{args.port} ({len(rem_tasks)} remaining tasks)")
    HTTPServer(("127.0.0.1", args.port), Handler).serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
