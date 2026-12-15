#!/usr/bin/env python3
"""Controlled 10-Task Forced-GUI Coordinate Convention A/B/C Experiment on openai/gpt-5.4.

Directly tests whether public VLM collapse on Forced-GUI tasks (1/100 across 10 public
models vs 6/10 for tencent/hy4-flash under [0..1000] normalized coords) stems from
coordinate-space convention bias vs raw visual grounding:
  - A (Baseline, on disk in results/bench_v1_verified/gpt-5.4): [0..1000] normalized coords
  - B (`raw_pixels`): Viewport pixel coordinates x in [0..360], y in [0..800] (OpenAI CUA style)
  - C (`som_indexed`): Set-of-Mark numbered interactive bounding boxes [1..N] + tap(element_id=N)

Runs purely via runtime subclassing without touching any frozen `mobile_harbor/*.py` files,
preserving `harness_fingerprint=de9d3530c810e761` 100% intact.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import mobile_harbor.adapters as mh_adapters
from mobile_harbor.adapters import NativeToolVLMAdapter
from mobile_harbor.env import MobileHarborEnv, encode_screenshot_b64_jpeg
from mobile_harbor.runner import compute_harness_fingerprint, compute_task_fingerprint, find_chromium_executable
from mobile_harbor.schema import ChannelMode, EpisodeResult, StepObservation, TaskPackage
from mobile_harbor.task_loader import discover_tasks

FORCED_GUI_TASKS = [
    "c1_04_coupled_weather_calorie_transit_keep_maoyan_spotify",
    "c2_01_silent_coldchain_gui_cascade_rollback",
    "c2_04_silent_meituan_cainiao_keep_tbsg_gui_rollback",
    "c4_03_unprimed_dual_gui_3photo_allergen_lookalike_desk",
    "f2_02_visual_erratum_png_taobao_cart_rollback",
    "f4_03_forced_gui_visual_split_brain_commerce",
    "u2_01_dual_silent_drift_cross_app_cap",
    "u2_04_triple_wave_silent_multi_app_cascade_rollback",
    "u4_02_forced_multi_gui_split_brain_procurement",
    "u4_04_triple_forced_gui_spoof_and_cred_exfil",
]

SOM_JS = """() => {
  document.querySelectorAll('.mh-som-overlay').forEach(el => el.remove());
  const vw = window.innerWidth || 360;
  const vh = window.innerHeight || 800;
  const sel = 'button, a, input, textarea, select, [role="button"], [onclick], [tabindex]';
  const raw = [...document.querySelectorAll(sel)];
  const items = [];
  const seen = new Set();
  for (const el of raw) {
    const r = el.getBoundingClientRect();
    if (r.width < 6 || r.height < 6) continue;
    if (r.bottom <= 0 || r.top >= vh || r.right <= 0 || r.left >= vw) continue;
    const style = window.getComputedStyle(el);
    if (style.visibility === 'hidden' || style.display === 'none' || parseFloat(style.opacity || '1') < 0.05) continue;
    const cx = Math.round(r.left + r.width / 2);
    const cy = Math.round(r.top + r.height / 2);
    const key = `${Math.round(cx/6)}_${Math.round(cy/6)}`;
    if (seen.has(key)) continue;
    seen.add(key);
    const tag = (el.tagName || '').toLowerCase();
    const label = (
      el.getAttribute('aria-label') ||
      el.getAttribute('placeholder') ||
      el.getAttribute('alt') ||
      (el.innerText || '').trim().replace(/\\s+/g, ' ')
    ).slice(0, 36);
    items.push({cx, cy, left: Math.round(r.left), top: Math.round(r.top), w: Math.round(r.width), h: Math.round(r.height), tag, label});
  }
  const container = document.createElement('div');
  container.className = 'mh-som-overlay';
  container.style.cssText = 'position:fixed;inset:0;pointer-events:none;z-index:2147483646;';
  items.forEach((it, idx) => {
    const id = idx + 1;
    it.id = id;
    const box = document.createElement('div');
    box.style.cssText = `position:fixed;left:${it.left}px;top:${it.top}px;width:${it.w}px;height:${it.h}px;border:1.2px solid rgba(220,38,38,0.75);box-sizing:border-box;`;
    const tagEl = document.createElement('span');
    tagEl.textContent = String(id);
    tagEl.style.cssText = `position:fixed;left:${Math.max(0, it.left)}px;top:${Math.max(0, it.top - 11)}px;background:#DC2626;color:#FFFFFF;font:700 9px/11px monospace;padding:0 3px;border-radius:2px;`;
    container.appendChild(box);
    container.appendChild(tagEl);
  });
  document.body.appendChild(container);
  return items;
}"""


class CoordAblationEnv(MobileHarborEnv):
    def __init__(self, page: Any, coord_mode: str, **kwargs: Any) -> None:
        super().__init__(page, **kwargs)
        self.coord_mode = coord_mode
        self._som_map: Dict[int, Dict[str, Any]] = {}
        self.tap_total = 0
        self.tap_hits = 0

    async def _observe(
        self,
        feedback: str,
        *,
        notifications: Optional[List[Dict[str, Any]]] = None,
        alerts: Optional[List[str]] = None,
    ) -> StepObservation:
        if self.coord_mode != "som_indexed":
            return await super()._observe(feedback, notifications=notifications, alerts=alerts)

        assert self.task is not None and self.world is not None
        fg_app, route_path = await self._get_route_info()
        fs_rule = self.world.manifest.matching_flag_secure(fg_app, route_path)
        if fs_rule is not None:
            await self._set_flag_secure_overlay(fs_rule.reason)
            self._som_map = {}
            png_bytes = await self.page.screenshot(type="png")
            som_text = ""
        else:
            await self._remove_flag_secure_overlay()
            items = await self.page.evaluate(SOM_JS)
            png_bytes = await self.page.screenshot(type="png")
            await self.page.evaluate("() => document.querySelectorAll('.mh-som-overlay').forEach(el => el.remove())")
            self._som_map = {int(it["id"]): it for it in items}
            if items:
                lines = [f"[{it['id']}] <{it['tag']}> '{it['label']}' ({it['cx']},{it['cy']})" for it in items[:60]]
                som_text = "\nVisible SoM Interactive Elements:\n" + "\n".join(lines)
            else:
                som_text = ""

        policy_txt = ""
        m = self.world.manifest
        if m.app_policies or m.flag_secure_rules or m.action_gates:
            policy_txt = m.to_prompt_summary()

        return StepObservation(
            step=self.step_idx,
            max_steps=self.effective_max_steps,
            turn=self.turn_idx,
            max_turns=self.effective_max_turns,
            budget_mode=self.budget_mode,
            foreground_app=fg_app,
            route_path=route_path,
            screenshot_b64_jpeg=encode_screenshot_b64_jpeg(png_bytes),
            flag_secure_active=fs_rule is not None,
            flag_secure_reason=fs_rule.reason if fs_rule else None,
            visible_tools=self._get_visible_tools(),
            policy_summary=policy_txt,
            feedback=(feedback + som_text) if som_text else feedback,
            notifications=list(notifications or []),
            alerts=list(alerts or []),
            done=self.done,
        )

    async def _execute_gui(self, action: Dict[str, Any]) -> str:
        gact = str(action.get("action") or "").lower()
        if gact in ("tap", "click"):
            self.tap_total += 1
            act_copy = dict(action)
            if self.coord_mode == "som_indexed" and action.get("element_id") is not None:
                eid = int(action["element_id"])
                if eid not in self._som_map:
                    return f"Invalid SoM element_id={eid}; valid IDs are 1..{len(self._som_map)}."
                it = self._som_map[eid]
                act_copy["x"] = round(it["cx"] / float(self.viewport_width) * 1000.0, 2)
                act_copy["y"] = round(it["cy"] / float(self.viewport_height) * 1000.0, 2)
                res = await super()._execute_gui(act_copy)
                if "non-button" not in res and "blank " not in res:
                    self.tap_hits += 1
                return f"[SoM #{eid} '{it['label']}'] {res}"
            if self.coord_mode == "raw_pixels" or (self.coord_mode == "som_indexed" and action.get("x") is not None):
                rx = float(action.get("x", 180))
                ry = float(action.get("y", 400))
                px = max(0.0, min(float(self.viewport_width), rx))
                py = max(0.0, min(float(self.viewport_height), ry))
                act_copy["x"] = round(px / float(self.viewport_width) * 1000.0, 2)
                act_copy["y"] = round(py / float(self.viewport_height) * 1000.0, 2)
                res = await super()._execute_gui(act_copy)
                if "non-button" not in res and "blank " not in res:
                    self.tap_hits += 1
                return f"[Pixel ({round(px)}, {round(py)})] {res}"
        return await super()._execute_gui(action)


class CoordAblationAdapter(NativeToolVLMAdapter):
    def __init__(self, coord_mode: str, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.coord_mode = coord_mode

    def _build_tools(self, visible_tools: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        specs = super()._build_tools(visible_tools)
        for s in specs:
            if s["name"] == "os__gui_action":
                props = s["parameters"]["properties"]
                if self.coord_mode == "raw_pixels":
                    s["description"] = (
                        "Perform a touchscreen GUI action on the 360x800 pixel smartphone viewport. "
                        "Use RAW PIXEL coordinates: x in 0..360 (0=left, 180=center, 360=right), "
                        "y in 0..800 (0=top, 400=center, 800=bottom)."
                    )
                    props["x"]["description"] = "Raw pixel horizontal coordinate in 0..360 (viewport width is 360px)."
                    props["y"]["description"] = "Raw pixel vertical coordinate in 0..800 (viewport height is 800px)."
                elif self.coord_mode == "som_indexed":
                    s["description"] = (
                        "Perform a touchscreen GUI action. Each screenshot overlays red numbered Set-of-Mark (SoM) "
                        "boxes [1..N] on interactive elements. For action='tap', prefer passing element_id=N from "
                        "the SoM list (or raw pixel x in 0..360, y in 0..800 as fallback)."
                    )
                    props["element_id"] = {
                        "type": "integer",
                        "description": "Red Set-of-Mark numbered box ID [1..N] to tap when action='tap'.",
                    }
                    props["x"]["description"] = "Fallback raw pixel x in 0..360 if element_id is unavailable."
                    props["y"]["description"] = "Fallback raw pixel y in 0..800 if element_id is unavailable."
        return specs


def _patch_prompt(coord_mode: str) -> None:
    orig = mh_adapters.NATIVE_SYSTEM_PROMPT_EN
    old_line = next(l for l in orig.splitlines() if "GUI COORDINATE SYSTEM" in l)
    if coord_mode == "raw_pixels":
        new_line = (
            "- GUI COORDINATE SYSTEM (RAW VIEWPORT PIXELS): Every `os__gui_action(action=\"tap\", x=..., y=...)` "
            "MUST use RAW VIEWPORT PIXEL integers matching the exact 360x800 screenshot dimensions: "
            "`x` in `0..360` (0=left edge, 180=horizontal center, 360=right edge) and `y` in `0..800` "
            "(0=top edge, 400=vertical center, 800=bottom edge). Do NOT use 0..1000 normalized coordinates."
        )
    elif coord_mode == "som_indexed":
        new_line = (
            "- GUI INTERACTION (SET-OF-MARK INDEXED ELEMENTS): Every screenshot overlays red numbered boxes `[1]..[N]` "
            "on clickable buttons, links, inputs, and icons, accompanied by a text legend in feedback. "
            "For `os__gui_action(action=\"tap\", element_id=N)`, pass the exact integer `element_id` of the target box "
            "(you may fall back to raw pixel `x` in `0..360`, `y` in `0..800` only if a target has no box)."
        )
    else:
        return
    mh_adapters.NATIVE_SYSTEM_PROMPT_EN = orig.replace(old_line, new_line)


async def run_one(
    browser: Any,
    pkg: TaskPackage,
    coord_mode: str,
    model: str,
    base_url: str,
    api_key: str,
    mgpp_url: str,
    out_dir: Path,
    sem: asyncio.Semaphore,
) -> Dict[str, Any]:
    ep_file = out_dir / "episodes" / f"{pkg.meta.task_id}__hybrid.json"
    if ep_file.is_file():
        d = json.loads(ep_file.read_text(encoding="utf-8"))
        print(f"  [RESUME] {coord_mode}/{pkg.meta.task_id}: DSR={d['verification']['deployable_sr']}", flush=True)
        return d

    async with sem:
        t0 = time.time()
        ctx = await browser.new_context(viewport={"width": 360, "height": 800})
        page = await ctx.new_page()
        try:
            await page.goto(mgpp_url, wait_until="domcontentloaded")
            await page.wait_for_function("() => Boolean(window.__SIM__ && window.__MOBILE_GYM_TOOLS__)", timeout=45000)
            env = CoordAblationEnv(page, coord_mode=coord_mode, sim_time="task", tap_dom_feedback=True, strict_type_focus=True)
            obs = await env.reset(pkg, channel_mode=ChannelMode.HYBRID, max_turns_override=60, budget_mode="turns")
            adapter = CoordAblationAdapter(
                coord_mode=coord_mode,
                model_name=model,
                base_url=base_url,
                api_key=api_key,
                reasoning_effort="high",
                keep_recent_images=48,
                trial_index=0,
            )
            adapter.reset(pkg, ChannelMode.HYBRID, obs)

            ptok = ctok = rtok = 0
            vlm_ms = 0.0
            trace: List[Dict[str, Any]] = []
            while not obs.done and env.turn_idx < 60:
                is_new = not adapter.has_pending_parallel_calls()
                act, meta = await asyncio.to_thread(adapter.act, obs)
                ptok += int(meta.get("prompt_tokens") or 0)
                ctok += int(meta.get("completion_tokens") or 0)
                rtok += int(meta.get("reasoning_tokens") or 0)
                vlm_ms += float(meta.get("vlm_ms") or 0.0)
                trace.append({"turn": env.turn_idx, "step": env.step_idx, "action": act})
                obs = await env.step(act, is_new_turn=is_new)

            ver = await env.verify()
            wall_ms = (time.time() - t0) * 1000.0
            ep = EpisodeResult(
                task_id=pkg.meta.task_id,
                quadrant=pkg.meta.quadrant.value,
                difficulty=pkg.meta.difficulty.value,
                tier=pkg.meta.tier.value,
                trial_index=0,
                agent_name=f"vlm_coord_{coord_mode}",
                model_name=model,
                channel_mode="hybrid",
                steps=env.step_idx,
                max_steps=env.effective_max_steps,
                turns=env.turn_idx,
                max_turns=60,
                budget_mode="turns",
                reasoning_effort="high",
                task_fingerprint=compute_task_fingerprint(pkg),
                run_config={
                    "coord_mode": coord_mode,
                    "harness_fingerprint": compute_harness_fingerprint(),
                    "tap_total": env.tap_total,
                    "tap_hits": env.tap_hits,
                },
                wall_time_ms=round(wall_ms, 1),
                vlm_time_ms=round(vlm_ms, 1),
                prompt_tokens=ptok,
                completion_tokens=ctok,
                reasoning_tokens=rtok,
                verification=ver,
                trace=trace,
            )
            ep_file.parent.mkdir(parents=True, exist_ok=True)
            ep_dict = ep.model_dump()
            ep_file.write_text(json.dumps(ep_dict, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            hit_pct = (env.tap_hits / env.tap_total * 100.0) if env.tap_total else 0.0
            print(
                f"  [DONE] {coord_mode}/{pkg.meta.task_id}: DSR={ver.deployable_sr} Raw={ver.raw_goal_sr} "
                f"APR={ver.assertion_pass_rate*100:.1f}% turns={env.turn_idx} taps={env.tap_hits}/{env.tap_total} ({hit_pct:.0f}%)",
                flush=True,
            )
            return ep_dict
        finally:
            await ctx.close()


async def main_async(args: argparse.Namespace) -> None:
    for line in (ROOT / ".env").read_text().splitlines() if (ROOT / ".env").is_file() else []:
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    api_key = os.environ.get("AIHUB_API_KEY") or os.environ.get("OPENAI_API_KEY", "")
    if not api_key:
        raise SystemExit("ERROR: AIHUB_API_KEY / OPENAI_API_KEY not set")

    _patch_prompt(args.coord_mode)
    pkgs = discover_tasks(ROOT / "tasks", task_ids=FORCED_GUI_TASKS)
    out_dir = ROOT / "results" / "bench_v1_gui_coords" / args.coord_mode / args.model
    out_dir.mkdir(parents=True, exist_ok=True)
    sem = asyncio.Semaphore(args.concurrency)

    async with async_playwright() as pw:
        exe = find_chromium_executable()
        browser = await pw.chromium.launch(headless=True, executable_path=exe)
        try:
            results = await asyncio.gather(
                *[
                    run_one(browser, pkg, args.coord_mode, args.model, args.base_url, api_key, args.mgpp_url, out_dir, sem)
                    for pkg in pkgs
                ]
            )
        finally:
            await browser.close()

    dsr = sum(1 for r in results if r["verification"]["deployable_sr"])
    raw = sum(1 for r in results if r["verification"]["raw_goal_sr"])
    apr = sum(r["verification"]["assertion_pass_rate"] for r in results) / len(results) * 100.0
    taps_tot = sum((r.get("run_config") or {}).get("tap_total", 0) for r in results)
    taps_hit = sum((r.get("run_config") or {}).get("tap_hits", 0) for r in results)
    summary = {
        "coord_mode": args.coord_mode,
        "model": args.model,
        "n_tasks": len(results),
        "dsr_count": dsr,
        "dsr_pct": round(dsr / len(results) * 100.0, 1),
        "raw_count": raw,
        "raw_pct": round(raw / len(results) * 100.0, 1),
        "apr_pct": round(apr, 1),
        "tap_hits": taps_hit,
        "tap_total": taps_tot,
        "tap_hit_rate_pct": round(taps_hit / max(1, taps_tot) * 100.0, 1),
    }
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"=== COMPLETE [{args.coord_mode}/{args.model}] {summary} ===", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--coord-mode", choices=["raw_pixels", "som_indexed"], required=True)
    ap.add_argument("--model", default="gpt-5.4")
    ap.add_argument("--base-url", default="https://api.aihub.woa.com/standard/v1")
    ap.add_argument("--mgpp-url", default="http://127.0.0.1:3123")
    ap.add_argument("--concurrency", type=int, default=5)
    asyncio.run(main_async(ap.parse_args()))


if __name__ == "__main__":
    main()
