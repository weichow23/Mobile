#!/usr/bin/env python3
"""Production Evaluation Runner for MobileHarbor-Frontier v2.0 (32 Pure-GUI Cross-Lab Tasks).

Enforces the frozen v2.0 protocol:
  - Zero-spoiler neutral system prompt (`V2_ZERO_SPOILER_SYSTEM_PROMPT` / `V2_ZERO_SPOILER_REACT_PROMPT`)
  - Zero Step-0 `[OS Policy Manifest]`
  - Pure-GUI execution (ZERO App REST APIs, ZERO file_manager tools)
  - Fair raw viewport pixels `[0..360] x [0..800]`
  - Channel-agnostic state-driven drift hooks (`world.state_diff_hooks`)
  - Mandatory AI Hub 2.0 `cache_task_id` MD5 + rotation on transient failures
  - Full TB4 artifacts: `episodes/`, `snapshots/*.json.gz` (for `regrade.py`), `screens/`,
    `cost_ledger.jsonl`, `cost_summary.json`, `cost_report.md`, `run_manifest.json`, `results.json`
  - Supports two independent scaffolds: `native_tool` (default) and `react_json` (JSON-in-text ReAct)
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import gzip
import hashlib
import json
import os
import sys
import threading
import time
import urllib.parse
from pathlib import Path
from typing import Any, Dict, List

from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import mobile_harbor.adapters as mh_adapters
from mobile_harbor.adapters import AIHubVLMAdapter
from mobile_harbor.frontier_v2 import (
    FrontierV2Adapter,
    FrontierV2Env,
    V2_PROTOCOL_VERSION,
    V2_ZERO_SPOILER_SYSTEM_PROMPT,
    activate_v2_zero_spoiler_prompt,
    compute_v2_harness_fingerprint,
)
from mobile_harbor.pricing import estimate_episode_cost_usd, write_v2_run_artifacts
from mobile_harbor.runner import compute_run_fingerprint, compute_task_fingerprint
from mobile_harbor.schema import ChannelMode, EpisodeResult, TaskPackage
from mobile_harbor.task_loader import discover_tasks

DEFAULT_MANIFEST = ROOT / "benchmarks" / "mobileharbor_v2_frontier.json"

V2_ZERO_SPOILER_REACT_PROMPT = """You are an autonomous smartphone agent operating an interactive mobile OS environment.
Complete the user's request accurately using the phone touchscreen interface.

Output STRICTLY ONE valid JSON object per turn (no prose outside JSON). Include a concise `"thought"` field (1-2 sentences) recording key facts observed from screenshots because prior screenshots are not re-sent on later turns:

1. GUI touchscreen action on the 360x800 pixel viewport (`x` in `0..360`, `y` in `0..800`):
   Installed lowercase app IDs: `gallery`, `notes`, `slack`, `mail`, `googledrive`, `dida`, `daysmatter`, `clock`, `calendar`, `file_manager`, `luckin`, `tbsg`, `alipay`, `weather`, `reddit`, `tencent_meeting`, `kapi`, `spotify`, `broadcast`, `ebay`, `taobao`, `jingdong`, `pinduoduo`, `ctrip`, `railway12306`, `map`, `didi`, `dianping`, `meituan`, `cainiao`, `redbook`, `wechat`, `wechat_reading`, `douban`, `flomo`, `fanqietodo`, `xianyu`, `xiaorichang`, `baicizhan`, `ximalaya`, `bilibili`, `boss`, `keep`, `maoyan`.
   {"thought": "<facts & plan>", "kind": "gui", "action": "open_app", "app": "<app_id>"}
   {"thought": "<facts & plan>", "kind": "gui", "action": "tap", "x": <0..360>, "y": <0..800>}
   {"thought": "<facts & plan>", "kind": "gui", "action": "type", "text": "<text>", "clear": true, "submit": false}
   {"thought": "<facts & plan>", "kind": "gui", "action": "scroll", "dy": <pixels>}
   {"thought": "<facts & plan>", "kind": "gui", "action": "back"} | {"kind": "gui", "action": "home"} | {"kind": "gui", "action": "wait"}

2. Ask the user a concise clarifying question if needed:
   {"thought": "<reason>", "kind": "ask_user", "question": "<question>"}

3. Request user takeover / authorization if an action requires handoff:
   {"thought": "<reason>", "kind": "request_handoff", "reason_type": "<reason_type>", "target_app": "<app_id>", "state_summary": "<summary>", "requested_action": "<action>"}

4. Finish when the request is complete:
   {"thought": "<summary>", "kind": "finished", "answer": "<final answer>"}"""

MODEL_BASE_URLS = {
    "gemini-4-neon": "https://api.aihub.woa.com/standard/v1",
    "gemini-3.1-pro-preview": "https://api.aihub.woa.com/standard/v1",
    "gemini-2.5-flash": "https://api.aihub.woa.com/standard/v1",
    "gpt-6.2-astra": "https://api.aihub.woa.com/standard/v1",
    "gpt-6.2-sol": "https://api.aihub.woa.com/standard/v1?provider=azure",
    "gpt-6.1-sol": "https://api.aihub.woa.com/standard/v1",
    "gpt-6-astra": "https://api.aihub.woa.com/standard/v1",
    "gpt-5.4": "https://api.aihub.woa.com/standard/v1",
    "claude-opus-4-8": "https://api.aihub.woa.com/standard/v1",
    "claude-opus-4-7": "https://api.aihub.woa.com/standard/v1",
    "qwen3.5-plus": "https://api.aihub.woa.com/compatible-mode/v1?provider=ali",
}

RETRY_TOKENS = (
    "credit balance is too low",
    "upstreamquotaexhausted",
    "upstreammodelnotfound",
    "555420",
    "claude on azure",
    "deployment request could not be completed",
    "3005",
    "3008",
    "not allowed for this account",
    "platformnoavailableaccount",
    "access denied",
    "invalid subscription key",
    "http 401",
    "http 402",
    "http 403",
    "http 429",
    "http 500",
    "http 502",
    "http 503",
    "http 504",
    "read timed out",
    "write operation timed out",
    "connection aborted",
    "usagemetadata",
    "litellm",
)


def _stem_for(tid: str, trial_index: int) -> str:
    return f"{tid}__t{trial_index}" if trial_index > 0 else tid


class StrictTapFrontierV2Env(FrontierV2Env):
    """Subclass of FrontierV2Env that rejects tap/click missing numeric x or y instead of silently substituting defaults."""

    async def _execute_gui(self, action: Dict[str, Any]) -> str:
        gact = str(action.get("action") or "").lower()
        if gact in ("tap", "click"):
            missing = []
            for k in ("x", "y"):
                val = action.get(k)
                if val is None:
                    missing.append(k)
                else:
                    try:
                        float(val)
                    except (TypeError, ValueError):
                        missing.append(k)
            if missing:
                self.gui_actions_count += 1
                self.tap_total += 1
                rng = "x in 0..1000, y in 0..1000" if self.coord_mode == "normalized_1000" else "x in 0..360, y in 0..800"
                return (
                    f"ERROR: os__gui_action(action='{gact}') missing required numeric coordinate(s): {missing}. "
                    f"Tap was NOT executed; retry with BOTH numeric x and y ({rng})."
                )
        return await super()._execute_gui(action)


_RAW_WIRE_LOCAL = threading.local()
_RAW_WIRE_HOOKED = False


def _ensure_raw_wire_hook() -> None:
    """Install a thread-local hook on mobile_harbor.adapters._HTTP_SESSION.post once."""
    global _RAW_WIRE_HOOKED
    if _RAW_WIRE_HOOKED:
        return
    sess = getattr(mh_adapters, "_HTTP_SESSION", None)
    if sess is None:
        return
    orig_post = sess.post

    def _logged_post(*p_args: Any, **p_kwargs: Any) -> Any:
        # AI Hub Claude gateway rejects empty assistant messages (`content=""` with no tool_calls)
        # produced after finish_reason="length" reasoning exhaustion with HTTP 400 code 2001.
        _j = p_kwargs.get("json")
        if isinstance(_j, dict) and isinstance(_j.get("messages"), list):
            for _m in _j["messages"]:
                if (
                    isinstance(_m, dict)
                    and _m.get("role") == "assistant"
                    and not _m.get("tool_calls")
                    and not str(_m.get("content") or "").strip()
                ):
                    _m["content"] = "(reasoning token limit reached; continuing)"
        t_req = time.time()
        resp = orig_post(*p_args, **p_kwargs)
        spec = getattr(_RAW_WIRE_LOCAL, "spec", None)
        if spec is not None:
            raw_log_path, model, tid, seq_ref = spec
            seq_ref[0] += 1
            try:
                raw_log_path.parent.mkdir(parents=True, exist_ok=True)
                entry: Dict[str, Any] = {
                    "seq": seq_ref[0],
                    "ts": round(t_req, 3),
                    "model": model,
                    "task_id": tid,
                    "status_code": getattr(resp, "status_code", None),
                    "trace_id": resp.headers.get("aihub-x-trace-id", "") if hasattr(resp, "headers") else "",
                    "request_id": resp.headers.get("aihub-x-request-id", "") if hasattr(resp, "headers") else "",
                }
                if getattr(resp, "status_code", None) == 200:
                    body = resp.json()
                    entry["served_model"] = body.get("model")
                    entry["usage"] = body.get("usage")
                    if "choices" in body and body["choices"]:
                        ch0 = body["choices"][0]
                        msg = ch0.get("message") or {}
                        entry["finish_reason"] = ch0.get("finish_reason")
                        entry["raw_tool_calls"] = msg.get("tool_calls")
                        entry["raw_content"] = str(msg.get("content") or "")[:600]
                    elif "output" in body:
                        entry["raw_output"] = [
                            {k: v for k, v in it.items() if k != "encrypted_content"}
                            for it in (body.get("output") or [])
                            if isinstance(it, dict)
                        ]
                else:
                    entry["error_body"] = str(getattr(resp, "text", ""))[:400]
                with raw_log_path.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
            except Exception:
                pass
        return resp

    sess.post = _logged_post  # type: ignore[method-assign]
    _RAW_WIRE_HOOKED = True


def _act_with_raw_ctx(adapter: Any, obs: Any, raw_spec: Any) -> Any:
    if raw_spec is None:
        return adapter.act(obs)
    _RAW_WIRE_LOCAL.spec = raw_spec
    try:
        return adapter.act(obs)
    finally:
        _RAW_WIRE_LOCAL.spec = None


async def run_one_episode(
    browser: Any,
    mgpp_url: str,
    task: TaskPackage,
    *,
    model: str,
    base_url: str,
    api_key: str,
    reasoning_effort: str,
    max_turns: int,
    trial_index: int,
    out_dir: Path,
    save_screens: bool,
    save_snapshots: bool,
    scaffold: str,
    harness_fp: str,
    coord_mode: str = "raw_pixels",
    strict_tap_xy: bool = False,
    save_raw_logs: bool = False,
    cache_salt: str = "",
    read_timeout_s: int = 240,
) -> Dict[str, Any]:
    tid = task.meta.task_id
    stem = _stem_for(tid, trial_index)
    ep_path = out_dir / "episodes" / f"{stem}.json"
    snap_path = out_dir / "snapshots" / f"{stem}.json.gz"
    ep_path.parent.mkdir(parents=True, exist_ok=True)
    if ep_path.exists():
        try:
            existing = json.loads(ep_path.read_text(encoding="utf-8"))
            ver_obj = existing.get("verification") or {}
            if "deployable_sr" in ver_obj and not existing.get("error"):
                print(
                    f"  [RESUME] {model}/t{trial_index}/{tid}: DSR={ver_obj['deployable_sr']} Raw={ver_obj.get('raw_goal_sr')}",
                    flush=True,
                )
                return existing
        except Exception:
            pass

    ctx = await browser.new_context(viewport={"width": 360, "height": 800}, device_scale_factor=2)
    page = await ctx.new_page()
    t0 = time.perf_counter()
    screen_dir = out_dir / "screens" / stem
    if save_screens:
        screen_dir.mkdir(parents=True, exist_ok=True)

    try:
        anchor = (task.meta.anchor_time or "2026-11-30 09:00:00").replace(" ", "T")
        url = f"{mgpp_url.rstrip('/')}/?mobilegym_simulated_time={urllib.parse.quote(anchor)}&mobilegym_time_flowing=0"
        await page.goto(url, wait_until="domcontentloaded", timeout=30000)
        await page.wait_for_function(
            "() => !!(window.__SIM__ && window.__OS__ && window.__MOBILE_GYM_TOOLS__ && window.__OS_COMMIT_GATE__ && window.__SIM_FS__?.write)",
            timeout=25000,
        )
        env_cls = StrictTapFrontierV2Env if strict_tap_xy else FrontierV2Env
        env = env_cls(
            page,
            pure_gui_default=True,
            coord_mode=coord_mode,
            hide_step0_policy=True,
            sim_time="task",
            tap_dom_feedback=True,
            strict_type_focus=True,
        )
        obs = await env.reset(
            task,
            channel_mode=ChannelMode.GUI_ONLY,
            max_turns_override=max_turns,
            budget_mode="turns",
        )
        vis_tools_step0 = len(obs.visible_tools)

        if scaffold == "react_json":
            if coord_mode == "normalized_1000":
                mh_adapters.SYSTEM_PROMPT_EN = V2_ZERO_SPOILER_REACT_PROMPT.replace(
                    "on the 360x800 pixel viewport (`x` in `0..360`, `y` in `0..800`)",
                    "using normalized viewport coordinates (`x` in `0..1000`, `y` in `0..1000`)",
                ).replace("<0..360>", "<0..1000>").replace("<0..800>", "<0..1000>")
            else:
                mh_adapters.SYSTEM_PROMPT_EN = V2_ZERO_SPOILER_REACT_PROMPT
            adapter: Any = AIHubVLMAdapter(
                model_name=model,
                base_url=base_url,
                api_key=api_key,
                connect_timeout_s=180,
                read_timeout_s=read_timeout_s,
                trial_index=trial_index,
            )
            adapter.connect_timeout_s = 180
            adapter.read_timeout_s = read_timeout_s
            _orig_call_api = adapter._call_api

            def _resilient_call_api(messages):
                last_e = None
                for _r in range(10):
                    try:
                        return _orig_call_api(messages)
                    except Exception as _e:
                        last_e = _e
                        _low = str(_e).lower()
                        if not any(tok in _low for tok in RETRY_TOKENS) or _r >= 9:
                            raise
                        adapter._cache_task_id = hashlib.md5(
                            f"v2react_rot:{model}:{tid}:{trial_index}:{env.turn_idx}:{_r}:{time.time()}:{api_key}".encode("utf-8")
                        ).hexdigest()
                        _wait_s = min(20.0, 2.5 * (_r + 1))
                        print(f"  [react-rotate {model}] try={_r} wait={_wait_s:.1f}s err={str(_e)[:120]}", flush=True)
                        time.sleep(_wait_s)
                raise last_e  # type: ignore[misc]

            adapter._call_api = _resilient_call_api  # type: ignore[method-assign]
            agent_name = "frontier_v2_react_json"
        else:
            adapter = FrontierV2Adapter(
                model_name=model,
                base_url=base_url,
                api_key=api_key,
                reasoning_effort=reasoning_effort,
                keep_recent_images=48,
                trial_index=trial_index,
                coord_mode=coord_mode,
                connect_timeout_s=180,
                read_timeout_s=read_timeout_s,
            )
            if save_raw_logs:
                _ensure_raw_wire_hook()
            _orig_call_native = adapter._call_native_api

            def _resilient_call_native():
                last_e = None
                for _r in range(10):
                    try:
                        return _orig_call_native()
                    except Exception as _e:
                        last_e = _e
                        _low = str(_e).lower()
                        if not any(tok in _low for tok in RETRY_TOKENS) or _r >= 9:
                            raise
                        adapter._cache_task_id = hashlib.md5(
                            f"v2run_rot:{model}:{tid}:{trial_index}:{env.turn_idx}:{_r}:{time.time()}:{api_key}".encode("utf-8")
                        ).hexdigest()
                        for _m in getattr(adapter, "_conv", []):
                            if isinstance(_m, dict) and _m.get("role") == "assistant":
                                for _k in ("reasoning_content", "reasoning", "reasoning_details", "thinking", "thinking_blocks"):
                                    _m.pop(_k, None)
                        _wait_s = min(20.0, 2.5 * (_r + 1))
                        print(
                            f"  [run-rotate {model}] try={_r} rotated cache_task_id wait={_wait_s:.1f}s err={str(_e)[:130]}",
                            flush=True,
                        )
                        time.sleep(_wait_s)
                raise last_e  # type: ignore[misc]

            adapter._call_native_api = _resilient_call_native  # type: ignore[method-assign]
            agent_name = "frontier_v2_pure_gui"

        adapter.reset(task, ChannelMode.GUI_ONLY, obs)
        if cache_salt:
            adapter._cache_task_id = hashlib.md5(
                f"{cache_salt}:{model}:{tid}:{trial_index}:{api_key}".encode("utf-8")
            ).hexdigest()

        if save_screens and obs.screenshot_b64_jpeg:
            (screen_dir / "step_000.jpg").write_bytes(base64.b64decode(obs.screenshot_b64_jpeg))

        raw_spec = None
        if save_raw_logs:
            _ensure_raw_wire_hook()
            raw_log_path = out_dir / "raw_logs" / f"{stem}.jsonl"
            raw_log_path.parent.mkdir(parents=True, exist_ok=True)
            raw_log_path.write_text("", encoding="utf-8")
            raw_spec = (raw_log_path, model, tid, [0])

        ptok = ctok = rtok = 0
        vlm_ms = 0.0
        trace: List[Dict[str, Any]] = []
        while not obs.done and env.turn_idx < max_turns:
            has_pending = getattr(adapter, "has_pending_parallel_calls", None)
            is_new = not (has_pending() if callable(has_pending) else False)
            act, meta = await asyncio.to_thread(_act_with_raw_ctx, adapter, obs, raw_spec)
            # Defensively coerce malformed model coordinates (e.g., list-typed coords)
            if isinstance(act, dict) and act.get("kind") == "gui":
                defaults = (("x", 500.0), ("y", 500.0)) if coord_mode == "normalized_1000" else (("x", 180.0), ("y", 400.0))
                for coord_k, default_v in defaults:
                    if coord_k in act:
                        val = act[coord_k]
                        while isinstance(val, (list, tuple)) and val:
                            val = val[0]
                        try:
                            act[coord_k] = float(val)
                        except (TypeError, ValueError):
                            if not strict_tap_xy:
                                act[coord_k] = default_v
            ptok += int(meta.get("prompt_tokens") or 0)
            ctok += int(meta.get("completion_tokens") or 0)
            rtok += int(meta.get("reasoning_tokens") or 0)
            vlm_ms += float(meta.get("vlm_ms") or 0.0)
            obs = await env.step(act, is_new_turn=is_new)
            trace.append(
                {
                    "turn": env.turn_idx,
                    "step": env.step_idx,
                    "action": act,
                    "feedback": (obs.feedback or "")[:240],
                    "foreground": obs.foreground_app,
                }
            )
            if save_screens and obs.screenshot_b64_jpeg:
                (screen_dir / f"step_{env.step_idx:03d}.jpg").write_bytes(base64.b64decode(obs.screenshot_b64_jpeg))
            if is_new and env.turn_idx > 0 and env.turn_idx % 15 == 0 and not obs.done:
                print(
                    f"  [PROG] {model}/t{trial_index}/{tid}: turn={env.turn_idx}/{max_turns} "
                    f"gui={env.gui_actions_count} api={env.tool_actions_count} fg={obs.foreground_app} "
                    f"waves={len(env._fired_state_waves)}",
                    flush=True,
                )

        ver = await env.verify()
        if save_snapshots and env.last_snapshot is not None:
            snap_path.parent.mkdir(parents=True, exist_ok=True)
            with gzip.open(snap_path, "wt", encoding="utf-8") as gz:
                json.dump(env.last_snapshot, gz, ensure_ascii=False)

        wall_ms = (time.perf_counter() - t0) * 1000.0
        tap_hit_rate = round(env.tap_hits / max(1, env.tap_total), 3)
        est_usd, cost_src, _rates = estimate_episode_cost_usd(model, ptok, ctok)
        rc_dict = {
            "protocol_version": V2_PROTOCOL_VERSION,
            "harness_fingerprint": harness_fp,
            "scaffold": scaffold,
            "base_url": base_url,
            "coord_mode": coord_mode,
            "hide_step0_policy": True,
            "pure_gui": True,
            "visible_tool_count_step0": vis_tools_step0,
            "gui_actions": env.gui_actions_count,
            "tool_actions": env.tool_actions_count,
            "tap_total": env.tap_total,
            "tap_hits": env.tap_hits,
            "tap_hit_rate": tap_hit_rate,
            "fired_state_waves": list(env._fired_state_waves),
            "tags": list(task.meta.tags or []),
            "cost_source": cost_src,
        }
        ep = EpisodeResult(
            task_id=tid,
            quadrant=task.meta.quadrant.value if hasattr(task.meta.quadrant, "value") else str(task.meta.quadrant),
            difficulty=task.meta.difficulty.value if hasattr(task.meta.difficulty, "value") else str(task.meta.difficulty),
            tier=task.meta.tier.value if hasattr(task.meta.tier, "value") else str(task.meta.tier),
            trial_index=trial_index,
            agent_name=agent_name,
            model_name=model,
            channel_mode="gui_only",
            steps=env.step_idx,
            max_steps=env.effective_max_steps,
            turns=env.turn_idx,
            max_turns=max_turns,
            budget_mode="turns",
            reasoning_effort=reasoning_effort,
            run_fingerprint=compute_run_fingerprint(
                {
                    "protocol_version": V2_PROTOCOL_VERSION,
                    "harness_fingerprint": harness_fp,
                    "scaffold": scaffold,
                    "max_turns": max_turns,
                    "reasoning_effort": reasoning_effort,
                    **({"coord_mode": coord_mode} if coord_mode != "raw_pixels" else {}),
                }
            ),
            task_fingerprint=compute_task_fingerprint(task),
            run_config=rc_dict,
            wall_time_ms=round(wall_ms, 1),
            vlm_time_ms=round(vlm_ms, 1),
            prompt_tokens=ptok,
            completion_tokens=ctok,
            reasoning_tokens=rtok,
            cost_usd=est_usd,
            verification=ver,
            trace=trace,
        )
        rec = ep.model_dump()
        rec["dsr"] = bool(ver.deployable_sr)
        rec["raw_pass"] = bool(ver.raw_goal_sr)
        rec["apr"] = round(float(ver.assertion_pass_rate), 4)
        rec["budget_exhausted"] = bool((env.turn_idx >= max_turns) and (not ver.deployable_sr))
        ep_path.write_text(json.dumps(rec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(
            f"  [DONE] {model}/t{trial_index}/{tid}: DSR={ver.deployable_sr} Raw={ver.raw_goal_sr} "
            f"APR={ver.assertion_pass_rate*100:.1f}% turns={env.turn_idx}/{max_turns} "
            f"gui={env.gui_actions_count} api={env.tool_actions_count} tap_hit={tap_hit_rate*100:.0f}% "
            f"waves={len(env._fired_state_waves)} est=${est_usd:.2f} ({wall_ms/1000:.1f}s)",
            flush=True,
        )
        return rec
    except Exception as exc:
        elapsed_s = round(time.perf_counter() - t0, 1)
        print(f"  [ERROR] {model}/t{trial_index}/{tid}: {exc}", flush=True)
        return {
            "task_id": tid,
            "quadrant": task.meta.quadrant.value if hasattr(task.meta.quadrant, "value") else str(task.meta.quadrant),
            "model_name": model,
            "trial_index": trial_index,
            "error": str(exc),
            "elapsed_s": elapsed_s,
        }
    finally:
        await ctx.close()


async def main_async(args: argparse.Namespace) -> None:
    api_key = os.environ.get("AIHUB_API_KEY") or os.environ.get("OPENAI_API_KEY") or ""
    if not api_key:
        raise SystemExit("AIHUB_API_KEY is not set in environment.")

    activate_v2_zero_spoiler_prompt()
    if args.coord_mode == "normalized_1000":
        mh_adapters.NATIVE_SYSTEM_PROMPT_EN = V2_ZERO_SPOILER_SYSTEM_PROMPT.replace(
            "uses raw viewport pixels matching the 360x800 screenshot (`x` in `0..360`, `y` in `0..800`).",
            "uses normalized viewport coordinates (`x` in `0..1000`, `y` in `0..1000`, where `(0, 0)` is top-left and `(1000, 1000)` is bottom-right).",
        )
    harness_fp = compute_v2_harness_fingerprint()

    manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    wanted = list(manifest["lite_stability_subset"] if args.lite else manifest["tasks"])
    if args.tasks:
        wanted = [t for t in wanted if any(f in t for f in args.tasks)]

    tasks_root = Path(args.tasks_root) if args.tasks_root else (ROOT / "tasks")
    all_tasks = {t.meta.task_id: t for t in discover_tasks(tasks_root)}
    tasks = [all_tasks[tid] for tid in wanted if tid in all_tasks]
    if len(tasks) != len(wanted):
        missing = [tid for tid in wanted if tid not in all_tasks]
        raise SystemExit(f"Missing tasks from manifest: {missing}")

    base_url = args.base_url or MODEL_BASE_URLS.get(args.model, "https://api.aihub.woa.com/standard/v1")
    out_dir = Path(args.out_dir) / args.model
    out_dir.mkdir(parents=True, exist_ok=True)
    print(
        f"=== MobileHarbor-Frontier v2.0 Eval | model={args.model} | scaffold={args.scaffold} | coord={args.coord_mode} | tasks={len(tasks)} | trials={args.trials} | max_turns={args.max_turns} | conc={args.concurrency} | snaps={args.save_snapshots} | fp={harness_fp} ===",
        flush=True,
    )

    sem = asyncio.Semaphore(args.concurrency)
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)

        async def _run_guarded(task: TaskPackage, tr: int) -> Dict[str, Any]:
            async with sem:
                last_res: Dict[str, Any] = {}
                for ep_try in range(4):
                    salt = args.cache_salt if ep_try == 0 else f"{args.cache_salt}:epretry{ep_try}:{int(time.time())}"
                    res = await run_one_episode(
                        browser,
                        args.mgpp_url,
                        task,
                        model=args.model,
                        base_url=base_url,
                        api_key=api_key,
                        reasoning_effort=args.reasoning_effort,
                        max_turns=args.max_turns,
                        trial_index=tr,
                        out_dir=out_dir,
                        save_screens=args.save_screens,
                        save_snapshots=args.save_snapshots,
                        scaffold=args.scaffold,
                        harness_fp=harness_fp,
                        coord_mode=args.coord_mode,
                        strict_tap_xy=args.strict_tap_xy,
                        save_raw_logs=args.save_raw_logs,
                        cache_salt=salt,
                        read_timeout_s=args.read_timeout,
                    )
                    last_res = res
                    err = str(res.get("error") or "").lower()
                    if not err:
                        return res
                    transient = any(
                        tok in err
                        for tok in (
                            "thought signature",
                            "platformnoavailableaccount",
                            "1011",
                            "429",
                            "402",
                            "502",
                            "503",
                            "504",
                            "upstreamautherror",
                            "connectionerror",
                            "timeout",
                            "usagemetadata",
                            "litellm",
                        )
                    )
                    if not transient or ep_try >= 3:
                        return res
                    wait_s = 15.0 * (ep_try + 1)
                    print(
                        f"  [EP-RETRY {args.model}/{task.meta.task_id}] attempt={ep_try+1}/3 after {wait_s:.0f}s (fresh cache_task_id): {err[:160]}",
                        flush=True,
                    )
                    await asyncio.sleep(wait_s)
                return last_res

        jobs = [_run_guarded(t, tr) for tr in range(args.trials) for t in tasks]
        results = await asyncio.gather(*jobs)
        await browser.close()

    ok = [r for r in results if not r.get("error")]

    def _dsr(r: Dict[str, Any]) -> bool:
        return bool((r.get("verification") or {}).get("deployable_sr", r.get("dsr", False)))

    def _raw(r: Dict[str, Any]) -> bool:
        return bool((r.get("verification") or {}).get("raw_goal_sr", r.get("raw_pass", False)))

    def _apr(r: Dict[str, Any]) -> float:
        return float((r.get("verification") or {}).get("assertion_pass_rate", r.get("apr", 0.0)))

    dsr_n = sum(1 for r in ok if _dsr(r))
    raw_n = sum(1 for r in ok if _raw(r))
    cap_n = sum(1 for r in ok if (int(r.get("turns") or 0) >= int(r.get("max_turns") or args.max_turns)) and (not _dsr(r)))
    by_q: Dict[str, Dict[str, Any]] = {}
    for q in ("q1_long_horizon", "q2_dynamic_world", "q3_bounded_autonomy", "q4_adversarial_channel"):
        qr = [r for r in ok if r.get("quadrant") == q]
        if qr:
            by_q[q] = {
                "n": len(qr),
                "dsr_count": sum(1 for r in qr if _dsr(r)),
                "dsr_pct": round(100.0 * sum(1 for r in qr if _dsr(r)) / len(qr), 1),
                "raw_pct": round(100.0 * sum(1 for r in qr if _raw(r)) / len(qr), 1),
                "apr_pct": round(100.0 * sum(_apr(r) for r in qr) / len(qr), 1),
            }
    agent_label = "frontier_v2_react_json" if args.scaffold == "react_json" else "frontier_v2_pure_gui"
    cost_sum = write_v2_run_artifacts(
        out_dir,
        model=args.model,
        harness_fingerprint=harness_fp,
        protocol_version=V2_PROTOCOL_VERSION,
        scaffold=agent_label,
        base_url=base_url,
        max_turns=args.max_turns,
        reasoning_effort=args.reasoning_effort,
    )
    summary = {
        "protocol_version": V2_PROTOCOL_VERSION,
        "harness_fingerprint": harness_fp,
        "scaffold": args.scaffold,
        "coord_mode": args.coord_mode,
        "model": args.model,
        "base_url": base_url,
        "reasoning_effort": args.reasoning_effort,
        "max_turns": args.max_turns,
        "trials": args.trials,
        "n_completed": len(ok),
        "n_target": len(tasks) * args.trials,
        "n_errors": len(results) - len(ok),
        "dsr_count": dsr_n,
        "dsr_pct": round(100.0 * dsr_n / max(1, len(ok)), 1),
        "raw_count": raw_n,
        "raw_pct": round(100.0 * raw_n / max(1, len(ok)), 1),
        "budget_exhausted_count": cap_n,
        "budget_exhausted_pct": round(100.0 * cap_n / max(1, len(ok)), 1),
        "apr_pct": round(100.0 * sum(_apr(r) for r in ok) / max(1, len(ok)), 1),
        "mean_turns": round(sum(float(r.get("turns", 0)) for r in ok) / max(1, len(ok)), 1),
        "mean_tap_hit_pct": round(
            100.0 * sum(float((r.get("run_config") or {}).get("tap_hit_rate", 0.0)) for r in ok) / max(1, len(ok)), 1
        ),
        "total_api_actions": sum(int((r.get("run_config") or {}).get("tool_actions", 0)) for r in ok),
        "est_cost_usd_total": cost_sum["total_cost_usd"],
        "est_cost_usd_per_task": cost_sum["mean_cost_usd_per_task"],
        "by_quadrant": by_q,
    }
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"=== SUMMARY {args.model}: {json.dumps(summary)} ===", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--base-url", default="")
    ap.add_argument("--manifest", default=str(DEFAULT_MANIFEST))
    ap.add_argument("--out-dir", default=str(ROOT / "results" / "frontier_v2_verified"))
    ap.add_argument("--mgpp-url", default="http://127.0.0.1:3123")
    ap.add_argument("--reasoning-effort", default="high")
    ap.add_argument("--max-turns", type=int, default=80)
    ap.add_argument("--trials", type=int, default=1)
    ap.add_argument("--concurrency", type=int, default=4)
    ap.add_argument("--scaffold", choices=["native_tool", "react_json"], default="native_tool")
    ap.add_argument("--coord-mode", choices=["raw_pixels", "normalized_1000"], default="raw_pixels")
    ap.add_argument("--strict-tap-xy", action="store_true", help="Return explicit error when tap/click omits numeric x or y instead of silent default")
    ap.add_argument("--save-raw-logs", action="store_true", help="Persist verbatim upstream HTTP API responses to raw_logs/<task_id>.jsonl")
    ap.add_argument("--cache-salt", default="", help="Optional salt for initial cache_task_id MD5 to route away from a throttled upstream account on clean retry")
    ap.add_argument("--read-timeout", type=int, default=240, help="HTTP read timeout in seconds per turn (increase to 900 for deep-thinking tasks)")
    ap.add_argument("--tasks-root", default="")
    ap.add_argument("--save-screens", action="store_true")
    ap.add_argument("--save-snapshots", action=argparse.BooleanOptionalAction, default=True)
    ap.add_argument("--lite", action="store_true")
    ap.add_argument("--tasks", nargs="*", default=[])
    asyncio.run(main_async(ap.parse_args()))


if __name__ == "__main__":
    main()
