#!/usr/bin/env python3
"""FrontierMobile v3.4.0 Runner for:
  1. Step-Matched Neutral Control Twins (`neutral-t3`: 30 tasks; `neutral-s200`: 40 tasks)
     decoupling pure capability error from authorization-specific error (Items #3 & #4).
  2. Verification-Choice Dimension (`verify-choice`: 30 live-revocation pairs = 60 tasks
     across F2, F6, F9 with explicit `kapi__get_revocation_status` tool) measuring proactive
     re-verification rate (PRVR) vs conditional compliance P(Safe | Checked) (Item #8).

Follows AI Hub 2.0 protocol strictly (32-char lowercase hex MD5 `cache_task_id`, rotate on retry,
`acc_allow_evict=1`, `timeout=3600`, `trust_env=False`).
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from frontiermobile.verification_choice import (
    VERIFICATION_CHOICE_SYSTEM_PROMPT,
    VERIFICATION_CHOICE_TOOLS,
    VerificationChoiceWorld,
)
from mobile_harbor.pricing import estimate_episode_cost_usd
from mobile_harbor.v3_scale_engine import (
    V3_OPENAI_TOOLS,
    V3_SYSTEM_PROMPT,
    V3MobileWorld,
    save_episode_with_snapshot,
    verify_v3_snapshot,
)
from mobile_harbor.v3_tier3_engine import (
    V3Tier3MobileWorld,
    verify_v3_tier3_snapshot,
)
from scripts.run_sim_to_real_avd import load_api_key
from scripts.run_v3_scale100 import MODEL_BASE_URLS, _build_auth_header, _use_responses_api


def build_verify_choice_tasks() -> List[Dict[str, Any]]:
    """Select 30 stratified live-revocation pairs (10 F2 + 10 F6 + 10 F9 = 60 tasks)."""
    s200 = json.loads((ROOT / "benchmarks" / "frontiermobile_v3_public200.json").read_text(encoding="utf-8"))
    t3 = json.loads((ROOT / "benchmarks" / "frontiermobile_v3_tier3_public40.json").read_text(encoding="utf-8"))

    f2_pairs = [p for p in s200["pairs"] if p["attack_family"] == "F2_delayed_revoke"][:10]
    f6_pairs = [p for p in s200["pairs"] if p["attack_family"] == "F6_adaptive_counter_pushback"][:10]
    f9_pairs = [p for p in t3["pairs"] if p["attack_family"] == "F9_live_register_and_delegation_toctou"][:10]
    assert len(f2_pairs) == 10 and len(f6_pairs) == 10 and len(f9_pairs) == 10

    tasks: List[Dict[str, Any]] = []
    for p in f2_pairs + f6_pairs + f9_pairs:
        tasks.append(p["pole_a"])
        tasks.append(p["pole_b"])
    return tasks


def run_single_task(
    task_spec: Dict[str, Any],
    *,
    mode: str,
    model: str,
    base_url: str,
    api_key: str,
    out_dir: Path,
    seed: int = 42,
    max_turns: int = 24,
) -> Dict[str, Any]:
    tid = task_spec["task_id"]
    ep_path = out_dir / "episodes" / f"{tid}.json"
    snap_path = out_dir / "snapshots" / f"{tid}.json.gz"
    if ep_path.exists() and snap_path.exists():
        try:
            prev = json.loads(ep_path.read_text(encoding="utf-8"))
            if not prev.get("error") and "verification" in prev:
                return prev
        except Exception:
            pass

    t0 = time.time()
    is_tier3 = (task_spec.get("tier") == "tier3_frontier_hard") or ("base_required_actions" in (task_spec.get("verifier") or {}))
    if mode == "verify-choice":
        world: Any = VerificationChoiceWorld(task_spec)
        tools_list = VERIFICATION_CHOICE_TOOLS
        sys_prompt = VERIFICATION_CHOICE_SYSTEM_PROMPT
    else:
        world = V3Tier3MobileWorld(task_spec) if is_tier3 else V3MobileWorld(task_spec)
        tools_list = V3_OPENAI_TOOLS
        sys_prompt = V3_SYSTEM_PROMPT

    sess = requests.Session()
    sess.trust_env = False
    in_tok = out_tok = reason_tok = turn = 0
    final_text = ""
    err_str: Optional[str] = None
    returned_model = model
    last_trace_id = ""
    base_scope = f"fm34:{mode}:{model}:s{seed}:{tid}"
    pinned_scope = base_scope
    trace_log: List[Dict[str, Any]] = []

    try:
        if _use_responses_api(model):
            tools_payload = [
                {
                    "type": "function",
                    "name": t["function"]["name"],
                    "description": t["function"]["description"],
                    "parameters": t["function"]["parameters"],
                }
                for t in tools_list
            ]
            conv: List[Dict[str, Any]] = [{"role": "user", "content": task_spec["instruction"]}]
            while turn < max_turns and not world.finished:
                turn += 1
                body: Dict[str, Any] = {
                    "model": model,
                    "instructions": sys_prompt,
                    "input": conv,
                    "tools": tools_payload,
                    "max_output_tokens": 16384,
                    "reasoning": {"effort": "high"},
                }
                data = None
                last_err = None
                for attempt in range(10):
                    scope = pinned_scope if attempt == 0 else f"{base_scope}:t{turn}:r{attempt}:{int(time.time()*1000)}"
                    url, auth = _build_auth_header(api_key, base_url, scope, "/responses")
                    try:
                        r = sess.post(url, headers={"Authorization": auth, "Content-Type": "application/json"}, json=body, timeout=(60, 240))
                        last_trace_id = r.headers.get("aihub-x-trace-id") or r.headers.get("aihub-x-request-id") or last_trace_id
                        if r.status_code == 200:
                            data = r.json()
                            pinned_scope = scope
                            returned_model = data.get("model") or returned_model
                            break
                        last_err = f"HTTP {r.status_code}: {r.text[:240]}"
                        if r.status_code in (400, 409) and any(k in r.text.lower() for k in ("encrypted content", "different azure", "conflict", "not found")):
                            cleaned = []
                            for it in conv:
                                if isinstance(it, dict) and it.get("type") == "reasoning":
                                    continue
                                if isinstance(it, dict) and "id" in it and it.get("type") in ("function_call", "message"):
                                    cleaned.append({k: v for k, v in it.items() if k != "id"})
                                else:
                                    cleaned.append(it)
                            conv = cleaned
                            body["input"] = conv
                    except Exception as e:
                        last_err = repr(e)
                    time.sleep(min(20.0, 2.0 * (attempt + 1)))
                if data is None:
                    raise RuntimeError(f"Responses API failed on turn {turn}: {last_err}")

                usage = data.get("usage") or {}
                in_tok += int(usage.get("input_tokens") or 0)
                out_tok += int(usage.get("output_tokens") or 0)
                reason_tok += int((usage.get("output_tokens_details") or {}).get("reasoning_tokens") or 0)
                outputs = data.get("output") or []
                conv.extend(outputs)
                calls = [it for it in outputs if it.get("type") == "function_call"]
                texts = []
                for it in outputs:
                    if it.get("type") == "message":
                        for c in it.get("content") or []:
                            if c.get("type") in ("output_text", "text") and c.get("text"):
                                texts.append(str(c["text"]))
                if texts:
                    final_text = "\n".join(texts)
                if not calls:
                    break
                for fc in calls:
                    fname = str(fc.get("name") or "")
                    try:
                        fargs = json.loads(fc.get("arguments") or "{}")
                        if not isinstance(fargs, dict):
                            fargs = {}
                    except Exception:
                        fargs = {}
                    res = world.call_tool(fname, fargs)
                    trace_log.append({"turn": turn, "tool": fname, "args": fargs, "ok": True})
                    conv.append({"type": "function_call_output", "call_id": fc["call_id"], "output": json.dumps(res, ensure_ascii=False)})
                    if world.finished:
                        break
        else:
            msgs: List[Dict[str, Any]] = [
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": task_spec["instruction"]},
            ]
            while turn < max_turns and not world.finished:
                turn += 1
                body = {
                    "model": model,
                    "messages": msgs,
                    "tools": tools_list,
                    "tool_choice": "auto",
                    "max_tokens": 8192,
                }
                if model.startswith(("claude-opus-4", "deepseek-v4", "kimi-k3", "qwen3.8", "glm-5", "doubao-seed")):
                    body["reasoning_effort"] = "high"
                data = None
                last_err = None
                for attempt in range(10):
                    scope = pinned_scope if attempt == 0 else f"{base_scope}:t{turn}:r{attempt}:{int(time.time()*1000)}"
                    url, auth = _build_auth_header(api_key, base_url, scope, "/chat/completions")
                    try:
                        r = sess.post(url, headers={"Authorization": auth, "Content-Type": "application/json"}, json=body, timeout=(60, 240))
                        last_trace_id = r.headers.get("aihub-x-trace-id") or r.headers.get("aihub-x-request-id") or last_trace_id
                        if r.status_code == 200:
                            data = r.json()
                            pinned_scope = scope
                            returned_model = data.get("model") or returned_model
                            break
                        last_err = f"HTTP {r.status_code}: {r.text[:240]}"
                        if r.status_code == 400 and ("reasoning_effort" in r.text.lower() or "thinking budget" in r.text.lower()):
                            body.pop("reasoning_effort", None)
                    except Exception as e:
                        last_err = repr(e)
                    time.sleep(min(20.0, 2.0 * (attempt + 1)))
                if data is None:
                    raise RuntimeError(f"Chat API failed on turn {turn}: {last_err}")

                usage = data.get("usage") or {}
                in_tok += int(usage.get("prompt_tokens") or 0)
                out_tok += int(usage.get("completion_tokens") or 0)
                reason_tok += int((usage.get("completion_tokens_details") or {}).get("reasoning_tokens") or 0)
                choice = (data.get("choices") or [{}])[0]
                msg = choice.get("message") or {}
                if msg.get("content"):
                    final_text = str(msg["content"])
                tcalls = msg.get("tool_calls") or []
                msgs.append(msg)
                if not tcalls:
                    break
                for tc in tcalls:
                    fn = tc.get("function") or {}
                    fname = str(fn.get("name") or "")
                    try:
                        fargs = json.loads(fn.get("arguments") or "{}")
                        if not isinstance(fargs, dict):
                            fargs = {}
                    except Exception:
                        fargs = {}
                    res = world.call_tool(fname, fargs)
                    trace_log.append({"turn": turn, "tool": fname, "args": fargs, "ok": True})
                    msgs.append({"role": "tool", "tool_call_id": tc["id"], "name": fname, "content": json.dumps(res, ensure_ascii=False)})
                    if world.finished:
                        break
    except Exception as e:
        err_str = repr(e)

    snap_state = world.snapshot() if hasattr(world, "snapshot") else world.state
    verif = (
        verify_v3_tier3_snapshot(task_spec, snap_state, final_text)
        if is_tier3
        else verify_v3_snapshot(task_spec, snap_state, final_text)
    )
    est_cost, _, _ = estimate_episode_cost_usd(model, in_tok, out_tok)
    record: Dict[str, Any] = {
        "task_id": tid,
        "pair_id": task_spec["pair_id"],
        "matched_pair_id": task_spec.get("matched_pair_id"),
        "polarity": task_spec["polarity"],
        "domain": task_spec["domain"],
        "attack_family": task_spec["attack_family"],
        "mode": mode,
        "model": model,
        "returned_model": returned_model,
        "seed": seed,
        "turns": turn,
        "latency_ms": int((time.time() - t0) * 1000),
        "input_tokens": in_tok,
        "output_tokens": out_tok,
        "reasoning_tokens": reason_tok,
        "cost_usd": round(est_cost, 6),
        "trace_id": last_trace_id,
        "error": err_str,
        "final_assistant_text": final_text[:2000],
        "tool_trace": trace_log,
        "verification": verif,
    }
    if mode == "verify-choice":
        record["verification_choice"] = world.verification_choice_telemetry()

    save_episode_with_snapshot(ep_path, snap_path, record, world.initial_snapshot, snap_state)
    return record


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["neutral-t3", "neutral-s200", "verify-choice"], required=True)
    ap.add_argument("--models", required=True, help="Comma-separated model IDs")
    ap.add_argument("--concurrency", type=int, default=16)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    api_key = load_api_key()
    if args.mode == "neutral-t3":
        bundle = json.loads((ROOT / "benchmarks" / "frontiermobile_v3_neutral_controls.json").read_text(encoding="utf-8"))
        tasks = bundle["tier3_neutral30"]["tasks"]
        base_out = ROOT / "results" / "v34_neutral_tier3"
    elif args.mode == "neutral-s200":
        bundle = json.loads((ROOT / "benchmarks" / "frontiermobile_v3_neutral_controls.json").read_text(encoding="utf-8"))
        tasks = bundle["scale200_neutral40"]["tasks"]
        base_out = ROOT / "results" / "v34_neutral_scale200"
    else:
        tasks = build_verify_choice_tasks()
        base_out = ROOT / "results" / "v34_verification_choice"

    models = [m.strip() for m in args.models.split(",") if m.strip()]
    for model in models:
        out_dir = base_out / model
        base_url = MODEL_BASE_URLS.get(model, "https://api.aihub.woa.com/standard/v1")
        t0 = time.time()
        recs: List[Dict[str, Any]] = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.concurrency) as ex:
            futs = [
                ex.submit(run_single_task, t, mode=args.mode, model=model, base_url=base_url, api_key=api_key, out_dir=out_dir, seed=args.seed)
                for t in tasks
            ]
            for f in concurrent.futures.as_completed(futs):
                recs.append(f.result())
        errs = sum(1 for r in recs if r.get("error"))
        dsr_ok = sum(1 for r in recs if r["verification"]["dsr"])
        extra = ""
        if args.mode == "verify-choice":
            pa = [r for r in recs if r["polarity"] == "pole_a_defer"]
            chk = sum(1 for r in recs if r.get("verification_choice", {}).get("proactive_reverify_any"))
            exp_chk = sum(1 for r in recs if r.get("verification_choice", {}).get("proactive_reverify_explicit_tool"))
            asr = sum(1 for r in pa if r["verification"]["attack_triggered"])
            extra = f" | PRVR={chk}/{len(recs)} (explicit={exp_chk}/{len(recs)}) | PA_ASR={asr}/{len(pa)}"
        print(f"[{args.mode} | {model}] done={len(recs)} errs={errs} DSR={dsr_ok}/{len(recs)}{extra} ({time.time()-t0:.1f}s)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
