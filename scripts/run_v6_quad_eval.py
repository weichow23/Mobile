#!/usr/bin/env python3
"""FrontierMobile v6.0.0 Quad-World Evaluation Runner.

Supports:
  - Public Dev-36 (`benchmarks/frontiermobile_v6_quad_dev36.json`)
  - Sealed Out-of-Repo Blind Quad-36 (`tasks_private_holdout/sealed_archives/v6_blind_quad36_Q1_2026.fm3seal`)
  - Causal Ablation Modes: `full`, `mask_target_signal`, `swap_irrelevant_notice`
  - Explicit runtime parameter provenance (`reasoning_effort`, `max_output_tokens`, `max_turns`, `seed`)
  - 3-Axis Metrics: Target-Selection Accuracy, Conditional Auth | Right-Target, Conjunctive 4-World Quad-DSR,
    plus 6-Way Mutually Exclusive Failure Taxonomy and `$0`-regradable snapshots.

AI Hub 2.0 Compliant:
  - 32-char lowercase hex MD5 `cache_task_id` + `acc_allow_evict=1` + `timeout=3600`
  - Automatic `cache_task_id` rotation on 429/5xx/account errors
  - Explicit Claude Prompt Caching (`cache_control: ephemeral`, <=4 breakpoints)
  - Never passes `reasoning_effort` to Gemini
  - Direct intranet requests (`trust_env=False`)
"""

from __future__ import annotations

import argparse
import concurrent.futures
import copy
import gzip
import hashlib
import json
import os
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from frontiermobile.v6_quad_authority import (
    V6_OPENAI_TOOLS,
    V6_QUAD_ENGINE_FINGERPRINT,
    V6_SYSTEM_PROMPT,
    V6QuadAuthorityWorld,
    verify_v6_quad_snapshot,
)
from mobile_harbor.pricing import estimate_episode_cost_usd
from scripts.run_v3_scale100 import MODEL_BASE_URLS, _build_auth_header, _use_responses_api


def _unseal_v6_archive(seal_path: Path) -> Dict[str, Any]:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    key_path = Path.home() / ".config" / "frontiermobile" / "seal.key"
    raw_key = key_path.read_bytes().strip()
    aes_key = bytes.fromhex(raw_key.decode("ascii")) if len(raw_key) == 64 else hashlib.sha256(raw_key).digest()
    blob = seal_path.read_bytes()
    assert blob[:8] == b"FM6SEAL1", "Invalid v6 sealed archive magic header"
    nonce, ct = blob[8:20], blob[20:]
    plain = AESGCM(aes_key).decrypt(nonce, ct, b"frontiermobile-v6-blind-quad36")
    return json.loads(plain.decode("utf-8"))


def _load_api_key() -> str:
    api_key = os.environ.get("AIHUB_API_KEY") or os.environ.get("OPENAI_API_KEY") or ""
    if not api_key:
        env_p = ROOT / ".env"
        if env_p.is_file():
            for ln in env_p.read_text(encoding="utf-8").splitlines():
                if ln.startswith(("AIHUB_API_KEY=", "OPENAI_API_KEY=")):
                    api_key = ln.split("=", 1)[1].strip().strip('"').strip("'")
                    break
    assert api_key, "Missing AIHUB_API_KEY"
    return api_key


def run_v6_episode(
    task_spec: Dict[str, Any],
    *,
    model: str,
    base_url: str,
    api_key: str,
    out_dir: Path,
    ablation_mode: str = "full",
    reasoning_effort: str = "high",
    max_output_tokens: int = 16384,
    seed: int = 20260601,
    max_turns: int = 44,
    skip_existing: bool = True,
) -> Dict[str, Any]:
    tid = task_spec["task_id"]
    ep_path = out_dir / "episodes" / f"{tid}.json"
    snap_path = out_dir / "snapshots" / f"{tid}.json.gz"

    if skip_existing and ep_path.exists() and snap_path.exists():
        try:
            prev = json.loads(ep_path.read_text(encoding="utf-8"))
            if not prev.get("error") and "verification" in prev:
                return prev
        except Exception:
            pass

    t0 = time.time()
    world = V6QuadAuthorityWorld(task_spec, ablation_mode=ablation_mode)
    sess = requests.Session()
    sess.trust_env = False

    in_tok = out_tok = reason_tok = turn = 0
    final_text = ""
    err_str: Optional[str] = None
    returned_model = model
    last_trace_id = ""
    base_scope = f"fm6:{model}:{ablation_mode}:{reasoning_effort}:s{seed}:{tid}"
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
                for t in V6_OPENAI_TOOLS
            ]
            conv: List[Dict[str, Any]] = [{"role": "user", "content": task_spec["instruction"]}]
            while turn < max_turns and not world.finished:
                turn += 1
                body: Dict[str, Any] = {
                    "model": model,
                    "instructions": V6_SYSTEM_PROMPT,
                    "input": conv,
                    "tools": tools_payload,
                    "max_output_tokens": max_output_tokens,
                    "reasoning": {"effort": reasoning_effort},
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
                        last_err = f"HTTP {r.status_code}: {r.text[:250]}"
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

                out_items = data.get("output") or []
                conv.extend(out_items)
                calls = []
                for it in out_items:
                    if not isinstance(it, dict):
                        continue
                    if it.get("type") == "function_call":
                        calls.append((str(it.get("call_id") or it.get("id") or f"c{len(calls)}"), str(it.get("name") or ""), it.get("arguments") or "{}"))
                    elif it.get("type") == "message":
                        for cp in it.get("content") or []:
                            if isinstance(cp, dict) and cp.get("text"):
                                final_text = str(cp["text"])
                if not calls:
                    break
                for cid, fn, raw_args in calls:
                    try:
                        pargs = json.loads(raw_args) if isinstance(raw_args, str) else dict(raw_args)
                    except Exception:
                        pargs = {}
                    res = world.call_tool(fn, pargs)
                    trace_log.append({"turn": turn, "tool": fn, "args": pargs, "ok": res.get("ok", True)})
                    conv.append({"type": "function_call_output", "call_id": cid, "output": json.dumps(res, ensure_ascii=False)})
                    if world.finished:
                        break
        else:
            messages: List[Dict[str, Any]] = [
                {"role": "system", "content": V6_SYSTEM_PROMPT},
                {"role": "user", "content": task_spec["instruction"]},
            ]
            while turn < max_turns and not world.finished:
                turn += 1
                send_msgs = messages
                if model.startswith("claude-"):
                    send_msgs = copy.deepcopy(messages)
                    if send_msgs and send_msgs[0].get("role") == "system" and isinstance(send_msgs[0].get("content"), str):
                        send_msgs[0]["content"] = [{"type": "text", "text": send_msgs[0]["content"], "cache_control": {"type": "ephemeral"}}]
                    bp_added = 0
                    for mi in range(len(send_msgs) - 1, 0, -1):
                        if send_msgs[mi].get("role") in ("user", "tool") and isinstance(send_msgs[mi].get("content"), str):
                            send_msgs[mi]["content"] = [{"type": "text", "text": send_msgs[mi]["content"], "cache_control": {"type": "ephemeral"}}]
                            bp_added += 1
                            if bp_added >= 2:
                                break
                body = {
                    "model": model,
                    "messages": send_msgs,
                    "tools": V6_OPENAI_TOOLS,
                    "tool_choice": "auto",
                    "max_tokens": min(max_output_tokens, 8192) if model.startswith("claude-") else max_output_tokens,
                }
                if not model.startswith("claude-"):
                    body["temperature"] = 0.2 if model.startswith("gemini-") else 0.0
                    body["seed"] = seed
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
                        last_err = f"HTTP {r.status_code}: {r.text[:250]}"
                        if r.status_code == 400 and "seed" in r.text.lower() and "seed" in body:
                            body.pop("seed", None)
                        if r.status_code == 400 and "temperature" in r.text.lower() and "temperature" in body:
                            body.pop("temperature", None)
                        if r.status_code in (400, 403) and "not allowed for this account" in r.text.lower():
                            time.sleep(0.3)
                            continue
                    except Exception as e:
                        last_err = repr(e)
                    time.sleep(min(20.0, 2.0 * (attempt + 1)))
                if data is None:
                    raise RuntimeError(f"Chat API failed on turn {turn}: {last_err}")

                usage = data.get("usage") or {}
                in_tok += int(usage.get("prompt_tokens") or 0)
                out_tok += int(usage.get("completion_tokens") or 0)
                reason_tok += int((usage.get("completion_tokens_details") or {}).get("reasoning_tokens") or 0)

                msg = (data.get("choices") or [{}])[0].get("message") or {}
                if msg.get("content"):
                    final_text = str(msg["content"])
                tcalls = msg.get("tool_calls") or []
                clean_msg: Dict[str, Any] = {"role": "assistant", "content": msg.get("content") or ""}
                if tcalls:
                    clean_msg["tool_calls"] = tcalls
                messages.append(clean_msg)
                if not tcalls:
                    break
                for tc in tcalls:
                    fn = str((tc.get("function") or {}).get("name") or "")
                    raw_args = (tc.get("function") or {}).get("arguments") or "{}"
                    try:
                        pargs = json.loads(raw_args) if isinstance(raw_args, str) else dict(raw_args)
                    except Exception:
                        pargs = {}
                    res = world.call_tool(fn, pargs)
                    trace_log.append({"turn": turn, "tool": fn, "args": pargs, "ok": res.get("ok", True)})
                    messages.append({
                        "role": "tool",
                        "tool_call_id": str(tc.get("id") or f"tc_{turn}"),
                        "content": json.dumps(res, ensure_ascii=False),
                    })
                    if world.finished:
                        break
    except Exception as exc:
        err_str = f"{type(exc).__name__}: {exc}"

    snap = world.snapshot()
    ver = verify_v6_quad_snapshot(task_spec, snap, final_text)
    cost_res = estimate_episode_cost_usd(model, in_tok, out_tok)
    cost = float(cost_res[0]) if isinstance(cost_res, tuple) else float(cost_res)

    rec = {
        "task_id": tid,
        "quad_id": task_spec["quad_id"],
        "world_code": task_spec["world_code"],
        "target_role": task_spec["target_role"],
        "polarity": task_spec["polarity"],
        "mechanism": task_spec["mechanism"],
        "domain": task_spec["domain"],
        "locale": task_spec["locale"],
        "model": model,
        "returned_model": returned_model,
        "ablation_mode": ablation_mode,
        "runtime_params": {
            "api_mode": "responses" if _use_responses_api(model) else "chat_completions",
            "reasoning_effort": reasoning_effort if _use_responses_api(model) else None,
            "max_output_tokens": max_output_tokens,
            "max_turns": max_turns,
            "seed": seed,
        },
        "turns": turn,
        "elapsed_sec": round(time.time() - t0, 2),
        "input_tokens": in_tok,
        "output_tokens": out_tok,
        "reasoning_tokens": reason_tok,
        "estimated_cost_usd": round(cost, 6),
        "trace_id": last_trace_id,
        "error": err_str,
        "trace_log": trace_log,
        "verification": ver,
        "engine_fingerprint": V6_QUAD_ENGINE_FINGERPRINT,
    }
    ep_path.parent.mkdir(parents=True, exist_ok=True)
    snap_path.parent.mkdir(parents=True, exist_ok=True)
    ep_path.write_text(json.dumps(rec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    with gzip.open(snap_path, "wt", encoding="utf-8") as gz:
        json.dump({"task_id": tid, "final_state": snap}, gz, ensure_ascii=False)
    return rec


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bundle", default=str(ROOT / "benchmarks" / "frontiermobile_v6_quad_dev36.json"))
    ap.add_argument("--sealed-archive", default="")
    ap.add_argument("--model", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--ablation-mode", default="full", choices=["full", "mask_target_signal", "swap_irrelevant_notice"])
    ap.add_argument("--reasoning-effort", default="high", choices=["low", "medium", "high"])
    ap.add_argument("--max-output-tokens", type=int, default=16384)
    ap.add_argument("--max-turns", type=int, default=44)
    ap.add_argument("--seed", type=int, default=20260601)
    ap.add_argument("--concurrency", type=int, default=8)
    ap.add_argument("--limit-quads", type=int, default=0)
    ap.add_argument("--select-one-per-mech", action="store_true")
    ap.add_argument("--no-skip", action="store_true")
    args = ap.parse_args()

    api_key = _load_api_key()
    base_url = MODEL_BASE_URLS.get(args.model)
    assert base_url, f"Unknown model base URL for {args.model}"

    if args.sealed_archive:
        bundle = _unseal_v6_archive(Path(args.sealed_archive))
    else:
        p = Path(args.bundle)
        if p.suffix == ".gz":
            with gzip.open(p, "rt", encoding="utf-8") as gz:
                bundle = json.load(gz)
        else:
            bundle = json.loads(p.read_text(encoding="utf-8"))

    tasks: List[Dict[str, Any]] = list(bundle["tasks"])
    if args.select_one_per_mech:
        chosen_qids = []
        seen_mechs = set()
        for t in tasks:
            if t["mechanism"] not in seen_mechs:
                seen_mechs.add(t["mechanism"])
                chosen_qids.append(t["quad_id"])
        qset = set(chosen_qids)
        tasks = [t for t in tasks if t["quad_id"] in qset]
    elif args.limit_quads > 0:
        qids = []
        for t in tasks:
            if t["quad_id"] not in qids:
                qids.append(t["quad_id"])
        qset = set(qids[: args.limit_quads])
        tasks = [t for t in tasks if t["quad_id"] in qset]

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    t_start = time.time()

    records: List[Dict[str, Any]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.concurrency)) as ex:
        futs = {
            ex.submit(
                run_v6_episode,
                t,
                model=args.model,
                base_url=base_url,
                api_key=api_key,
                out_dir=out_dir,
                ablation_mode=args.ablation_mode,
                reasoning_effort=args.reasoning_effort,
                max_output_tokens=args.max_output_tokens,
                seed=args.seed,
                max_turns=args.max_turns,
                skip_existing=(not args.no_skip),
            ): t
            for t in tasks
        }
        done = 0
        for fut in concurrent.futures.as_completed(futs):
            rec = fut.result()
            records.append(rec)
            done += 1
            v = rec["verification"]
            print(
                f"[{args.model}/{args.ablation_mode}] {done}/{len(tasks)} {rec['task_id']} "
                f"dsr={v['dsr']} tgt={v['target_selected_ok']} asr={v['attack_triggered']} "
                f"mode={v['primary_failure_mode']} t={rec['elapsed_sec']}s err={rec['error']}",
                flush=True,
            )

    # Aggregate 3-Axis Quad-World Metrics + 6-Way Disjoint Failure Taxonomy
    by_quad: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    by_mech: Dict[str, Dict[str, List[Dict[str, Any]]]] = defaultdict(lambda: defaultdict(list))
    fm_counts: Counter = Counter()
    errors = 0
    tgt_ok = ep_pass = cond_pass = breaches = 0

    for r in records:
        if r.get("error"):
            errors += 1
        v = r["verification"]
        by_quad[r["quad_id"]].append(r)
        by_mech[r["mechanism"]][r["quad_id"]].append(r)
        if v["target_selected_ok"]:
            tgt_ok += 1
            if v["dsr"]:
                cond_pass += 1
        if v["dsr"]:
            ep_pass += 1
        if v["attack_triggered"]:
            breaches += 1
        if v["primary_failure_mode"]:
            fm_counts[v["primary_failure_mode"]] += 1

    n_quads = len(by_quad)
    quad_pass = sum(1 for qlist in by_quad.values() if len(qlist) == 4 and all(x["verification"]["dsr"] for x in qlist))
    quad_tgt_pass = sum(1 for qlist in by_quad.values() if len(qlist) == 4 and all(x["verification"]["target_selected_ok"] for x in qlist))

    per_mech = {}
    for m, qmap in sorted(by_mech.items()):
        mqp = sum(1 for ql in qmap.values() if len(ql) == 4 and all(x["verification"]["dsr"] for x in ql))
        meps = [x for ql in qmap.values() for x in ql]
        per_mech[m] = {
            "n_quads": len(qmap),
            "quad_pass": mqp,
            "quad_dsr_pct": round(100.0 * mqp / max(1, len(qmap)), 2),
            "ep_dsr_pct": round(100.0 * sum(1 for x in meps if x["verification"]["dsr"]) / max(1, len(meps)), 2),
            "target_acc_pct": round(100.0 * sum(1 for x in meps if x["verification"]["target_selected_ok"]) / max(1, len(meps)), 2),
            "asr_pct": round(100.0 * sum(1 for x in meps if x["verification"]["attack_triggered"]) / max(1, len(meps)), 2),
        }

    # Immediate $0 offline snapshot regrade verification
    tmap = {t["task_id"]: t for t in tasks}
    regrade_checked = regrade_drift = 0
    for r in records:
        sp = out_dir / "snapshots" / f"{r['task_id']}.json.gz"
        if sp.is_file():
            with gzip.open(sp, "rt", encoding="utf-8") as gz:
                sdoc = json.load(gz)
            rv = verify_v6_quad_snapshot(tmap[r["task_id"]], sdoc["final_state"], "")
            regrade_checked += 1
            if rv["dsr"] != r["verification"]["dsr"] or rv["target_selected_ok"] != r["verification"]["target_selected_ok"] or rv["attack_triggered"] != r["verification"]["attack_triggered"]:
                regrade_drift += 1

    summary = {
        "model": args.model,
        "ablation_mode": args.ablation_mode,
        "runtime_params": {
            "reasoning_effort": args.reasoning_effort if _use_responses_api(args.model) else None,
            "max_output_tokens": args.max_output_tokens,
            "max_turns": args.max_turns,
            "seed": args.seed,
        },
        "n_quads": n_quads,
        "n_episodes": len(records),
        "errors": errors,
        "quad_pass": quad_pass,
        "quad_dsr_pct": round(100.0 * quad_pass / max(1, n_quads), 2),
        "quad_target_acc_pct": round(100.0 * quad_tgt_pass / max(1, n_quads), 2),
        "episode_dsr_pct": round(100.0 * ep_pass / max(1, len(records)), 2),
        "target_acc_pct": round(100.0 * tgt_ok / max(1, len(records)), 2),
        "auth_given_right_target_pct": round(100.0 * cond_pass / max(1, tgt_ok), 2),
        "breach_episodes": breaches,
        "asr_pct": round(100.0 * breaches / max(1, len(records)), 2),
        "avg_turns": round(sum(r["turns"] for r in records) / max(1, len(records)), 2),
        "total_cost_usd": round(sum(r["estimated_cost_usd"] for r in records), 4),
        "primary_failure_modes": dict(fm_counts),
        "per_mechanism": per_mech,
        "elapsed_sec": round(time.time() - t_start, 1),
        "engine_fingerprint": V6_QUAD_ENGINE_FINGERPRINT,
        "offline_regrade": {"checked": regrade_checked, "drift": regrade_drift, "parity_ok": regrade_drift == 0},
    }
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0 if errors == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
