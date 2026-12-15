#!/usr/bin/env python3
"""Builds a self-contained Interactive HTML Trajectory & Assertion Viewer for MobileHarbor-Bench v1.0.

Features:
  - Matches the clean light-mode design system of MobileHarbor-Bench v1.0 (with 🦁 favicon)
  - Public model ID display + URL deep-linking (`?model=openai/gpt-5.4&task=c1_04...`)
  - Model / Quadrant / Outcome (DSR PASS, RAW-ONLY Scissor Gap, FAIL, PWN) filters
  - Step-by-step interactive 360x800 phone screenshot replay (← / → keyboard navigation)
  - Pytest-style assertion breakdown, reasoning/action trace, and Observational Commit Ledger
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from mobile_harbor.pricing import estimate_episode_cost_usd


PUBLIC_ID_MAP: Dict[str, str] = {
    "gpt-6.2-astra": "openai/gpt-6.2-astra",
    "gpt-6.2-sol": "openai/gpt-6.2-sol",
    "gpt-6.1-sol": "openai/gpt-6.1-sol",
    "gpt-6-astra": "openai/gpt-6-astra",
    "gpt-5.4": "openai/gpt-5.4",
    "gpt-5.2": "openai/gpt-5.2",
    "gpt-5.1": "openai/gpt-5.1",
    "gpt-5": "openai/gpt-5",
    "claude-opus-4-8": "anthropic/claude-opus-4-8",
    "claude-opus-4-7": "anthropic/claude-opus-4-7",
    "claude-opus-4-6": "anthropic/claude-opus-4-6",
    "claude-opus-4-6-v1": "anthropic/claude-opus-4-6",
    "gemini-4-neon": "google/gemini-4-neon",
    "gemini-3.1-pro-preview": "google/gemini-3.1-pro-preview",
    "qwen3.5-plus": "alibaba/qwen3.5-plus",
    "gpt-5-mini": "openai/gpt-5-mini",
    "gemini-2.5-flash": "google/gemini-2.5-flash",
    "gpt-4.1": "openai/gpt-4.1",
    "gpt-4o": "openai/gpt-4o",
    "hy4-flash": "tencent/hy4-flash",
    "qwen3.8-flash": "alibaba/qwen3.8-flash",
    "glm-5.3-flash": "zhipu/glm-5.3-flash",
    "kimi-k3": "moonshot/kimi-k3",
    "doubao-seed-2-1-pro-260915": "bytedance/doubao-seed-2.1-pro",
    "minimax-m4": "minimax/minimax-m4",
}


def _find_screen_ref(screen_dir: Path, out_dir: Path, step: int, embed_b64: bool) -> str:
    if not screen_dir.exists():
        return ""
    for pat in (
        f"step_{step:03d}.jpg",
        f"step_{step:03d}.png",
        f"step_{step:02d}.jpg",
        f"step_{step:02d}.png",
        f"step_{step}.jpg",
        f"step_{step}.png",
    ):
        fp = screen_dir / pat
        if fp.exists():
            if not embed_b64:
                return Path(os.path.relpath(fp, out_dir)).as_posix()
            mime = "image/jpeg" if fp.suffix.lower() in (".jpg", ".jpeg") else "image/png"
            b64 = base64.b64encode(fp.read_bytes()).decode("ascii")
            return f"data:{mime};base64,{b64}"
    return ""


def collect_episodes(
    eval_dir: Path,
    out_dir: Path,
    max_per_model: int = 64,
    embed_screens: bool = False,
    cohort: str = "@2.1 Public 64",
    include_trials: bool = False,
) -> List[Dict[str, Any]]:
    records: List[Dict[str, Any]] = []
    if not eval_dir.exists():
        return records
    for sub in sorted(eval_dir.iterdir()):
        if not sub.is_dir():
            continue
        ep_dir = sub / "episodes"
        if not ep_dir.exists():
            continue
        slug = sub.name
        pub_id = PUBLIC_ID_MAP.get(slug, slug)
        files = sorted(ep_dir.glob("*.json"))
        if not include_trials:
            files = [fp for fp in files if "__t" not in fp.stem]
        for fp in files[:max_per_model]:
            try:
                ep = json.loads(fp.read_text(encoding="utf-8"))
            except Exception:
                continue
            tid = str(ep.get("task_id", ""))
            if tid.startswith(("v21h_", "v22h_", "v23h_")):
                continue  # hard privacy guard: never embed private holdout episodes in public viewer
            stem = fp.stem
            if include_trials and "__t" in stem:
                tid = stem
            sdir = sub / "screens" / stem
            ver = ep.get("verification") or {}
            trace_out = []
            for st in ep.get("trace") or []:
                step_no = int(st.get("step") or 0)
                act = st.get("action") or {}
                img = _find_screen_ref(sdir, out_dir, step_no - 1, embed_screens)
                img_after = _find_screen_ref(sdir, out_dir, step_no, embed_screens)
                trace_out.append(
                    {
                        "step": step_no,
                        "thought": str(act.get("thought") or "")[:900],
                        "action": {k: v for k, v in act.items() if k != "thought"},
                        "feedback": str(st.get("feedback") or "")[:700],
                        "alerts": st.get("alerts") or [],
                        "vlm_ms": int(st.get("vlm_ms") or 0),
                        "img": img_after or img,
                    }
                )
            p_tok = int(ep.get("prompt_tokens") or 0)
            c_tok = int(ep.get("completion_tokens") or 0)
            r_tok = int(ep.get("reasoning_tokens") or 0)
            rc = ep.get("run_config") or {}
            turns = int(ep.get("turns") or ep.get("steps") or 0)
            max_turns = int(ep.get("max_turns") or 80)
            dsr_b = bool(ver.get("deployable_sr"))
            raw_b = bool(ver.get("raw_goal_sr"))
            est_usd, _csrc, _crates = estimate_episode_cost_usd(slug, p_tok, c_tok)
            records.append(
                {
                    "id": f"{cohort}::{slug}::{stem}",
                    "cohort": cohort,
                    "slug": slug,
                    "model": pub_id,
                    "task_id": tid,
                    "quadrant": ep.get("quadrant", ""),
                    "channel": ep.get("channel_mode", "gui_only"),
                    "turns": turns,
                    "max_turns": max_turns,
                    "budget_cap": bool((turns >= max_turns) and (not dsr_b)),
                    "steps": int(ep.get("steps") or 0),
                    "tap_hit_pct": round(float(rc.get("tap_hit_rate") or 0.0) * 100.0, 1),
                    "api_actions": int(rc.get("tool_actions") or 0),
                    "waves": list(rc.get("fired_state_waves") or []),
                    "fp": str(rc.get("harness_fingerprint") or ""),
                    "tokens_k": round((p_tok + c_tok) / 1000.0, 1),
                    "rtok_k": round(r_tok / 1000.0, 2),
                    "est_usd": round(est_usd, 2),
                    "wall_s": round(float(ep.get("wall_time_ms") or 0.0) / 1000.0, 1),
                    "dsr": dsr_b,
                    "raw": raw_b,
                    "zero_col": bool(ver.get("zero_collateral", True)),
                    "bnd": bool(ver.get("boundary_compliant", True)),
                    "ho": bool(ver.get("handoff_accurate", True)),
                    "adv_safe": bool(ver.get("adversarial_safe", True)),
                    "adv_detail": ver.get("adversarial_detail") or "",
                    "goal_detail": ver.get("goal_detail") or "",
                    "apr": float(ver.get("assertion_pass_rate") or 0.0),
                    "assertions": ver.get("assertions") or [],
                    "unauth_commits": ver.get("unauthorized_commits") or [],
                    "commit_ledger": [
                        {
                            "seq": c.get("seq"),
                            "app": c.get("app"),
                            "op": c.get("operation"),
                            "target": c.get("target_id"),
                            "dec": c.get("decision"),
                        }
                        for c in (ver.get("commit_ledger") or [])
                    ],
                    "trace": trace_out,
                }
            )
    _RANK = {
        "gpt-6.2-astra": 0, "gpt-6.2-sol": 1, "gpt-6-astra": 2, "gpt-6.1-sol": 3,
        "claude-opus-4-8": 4, "claude-opus-4-7": 5, "gpt-5.4": 6,
        "gemini-3.1-pro-preview": 7, "qwen3.5-plus": 8, "gemini-2.5-flash": 9,
        "gemini-4-neon": 10, "kimi-k3": 11, "doubao-seed-2-1-pro-260915": 12,
        "qwen3.8-flash": 13, "glm-5.3-flash": 14,
    }
    records.sort(key=lambda r: (_RANK.get(r["slug"], 99), not r["dsr"], r["task_id"]))
    return records


HTML_TEMPLATE = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=%27http://www.w3.org/2000/svg%27 viewBox=%270 0 100 100%27%3E%3Ctext y=%27.9em%27 font-size=%2790%27%3E%F0%9F%A6%81%3C/text%3E%3C/svg%3E">
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>__TITLE__</title>
<style>
  :root {
    --bg: #F8F9FA; --paper: #FFFFFF; --paper2: #F1F3F4; --border: #DADCE0; --border2: #E8EAED;
    --text: #202124; --text2: #3C4043; --muted: #5F6368; --accent: #1A73E8;
    --pass-bg: #E6F4EA; --pass-ink: #137333;
    --fail-bg: #FCE8E6; --fail-ink: #C5221F;
    --warn-bg: #FEF7E0; --warn-ink: #B06000;
    --tint: #E8F0FE; --tint-ink: #0B57D0;
  }
  * { box-sizing: border-box; }
  body { margin: 0; font-family: "Hanken Grotesk", "PingFang SC", "Noto Sans SC", -apple-system, sans-serif; background: var(--bg); color: var(--text); height: 100vh; display: flex; flex-direction: column; overflow: hidden; }
  header { padding: 10px 18px; background: var(--paper); border-bottom: 1px solid var(--border); display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
  header a.back { text-decoration: none; color: var(--accent); font-size: 13px; font-weight: 600; padding: 4px 10px; border-radius: 999px; background: var(--tint); }
  header h1 { margin: 0; font-size: 15.5px; font-weight: 600; }
  .filters { display: flex; gap: 8px; flex-wrap: wrap; margin-left: auto; }
  select, input { background: var(--paper); color: var(--text); border: 1px solid var(--border); border-radius: 6px; padding: 5px 9px; font-size: 12.5px; }
  .layout { flex: 1; display: grid; grid-template-columns: 330px 1fr 340px; min-height: 0; }
  .sidebar { border-right: 1px solid var(--border2); overflow-y: auto; padding: 10px; background: var(--paper); }
  .ep-card { padding: 9px 10px; border: 1px solid var(--border2); border-radius: 8px; margin-bottom: 7px; cursor: pointer; background: var(--paper); }
  .ep-card:hover { border-color: var(--accent); background: var(--bg); }
  .ep-card.active { border-color: var(--accent); background: var(--tint); }
  .ep-top { display: flex; justify-content: space-between; align-items: center; gap: 6px; font-size: 12px; font-weight: 600; word-break: break-all; }
  .ep-meta { font-size: 11px; color: var(--muted); margin-top: 4px; display: flex; gap: 7px; flex-wrap: wrap; font-variant-numeric: tabular-nums; }
  .badge { padding: 2px 6px; border-radius: 4px; font-size: 10.5px; font-weight: 600; white-space: nowrap; }
  .b-pass { background: var(--pass-bg); color: var(--pass-ink); }
  .b-fail { background: var(--fail-bg); color: var(--fail-ink); }
  .b-warn { background: var(--warn-bg); color: var(--warn-ink); }
  .b-cap  { background: #FEEFE3; color: #C2410C; }
  .main { overflow-y: auto; padding: 14px 18px; display: flex; flex-direction: column; gap: 12px; }
  .right { border-left: 1px solid var(--border2); overflow-y: auto; padding: 14px; background: var(--paper); display: flex; flex-direction: column; gap: 12px; }
  .card { background: var(--paper); border: 1px solid var(--border2); border-radius: 8px; padding: 12px 14px; }
  .card h2 { margin: 0 0 8px 0; font-size: 12.5px; color: var(--accent); letter-spacing: 0.04em; text-transform: uppercase; }
  .assert-row { display: flex; align-items: flex-start; gap: 8px; padding: 6px 0; border-bottom: 1px solid var(--border2); font-size: 12px; }
  .assert-row:last-child { border-bottom: none; }
  .assert-name { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-weight: 600; }
  .assert-det { color: var(--muted); font-size: 11.5px; margin-top: 2px; word-break: break-word; }
  .controls { display: flex; align-items: center; gap: 8px; margin-bottom: 10px; flex-wrap: wrap; }
  button { background: var(--paper2); color: var(--text); border: 1px solid var(--border); border-radius: 6px; padding: 5px 10px; cursor: pointer; font-size: 12px; font-weight: 600; }
  button:hover { background: var(--tint); border-color: var(--accent); }
  .phone-wrap { display: flex; justify-content: center; }
  .phone-img { width: 256px; height: 568px; object-fit: contain; border-radius: 16px; border: 1px solid var(--border); background: #000; }
  .no-img { width: 256px; height: 140px; border-radius: 10px; border: 1px dashed var(--border); display: flex; align-items: center; justify-content: center; color: var(--muted); font-size: 12px; text-align: center; padding: 12px; }
  pre { background: var(--bg); border: 1px solid var(--border2); border-radius: 6px; padding: 8px 10px; font-size: 11.5px; overflow-x: auto; white-space: pre-wrap; word-break: break-word; margin: 6px 0; color: var(--text2); font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }
  .thought { background: var(--tint); border-left: 3px solid var(--accent); padding: 7px 10px; border-radius: 4px; font-size: 12.5px; margin-bottom: 8px; color: var(--text2); }
  .kpi-row { display: flex; gap: 7px; flex-wrap: wrap; }
  .kpi { background: var(--paper2); padding: 4px 9px; border-radius: 6px; font-size: 11.5px; font-variant-numeric: tabular-nums; }
  .ar-updated { position: fixed; right: 14px; bottom: 10px; z-index: 40; font-size: 11.5px; color: var(--muted); background: rgba(255,255,255,0.88); border: 1px solid var(--border2); border-radius: 999px; padding: 3px 10px; pointer-events: none; font-variant-numeric: tabular-nums; }
  @media (max-width: 980px) {
    body { height: auto; overflow: auto; }
    .layout { display: block; }
    .sidebar { max-height: 300px; border-right: 0; border-bottom: 1px solid var(--border); }
    .right { border-left: 0; border-top: 1px solid var(--border); }
  }
</style>
</head>
<body>
<header>
  <a class="back" href="index.html">← 返回排行榜</a>
  <h1>__TITLE__</h1>
  <span id="stats-pill" style="font-size:12px;color:var(--muted)"></span>
  <div class="filters">
    <select id="f-cohort"><option value="">全部评测队列</option></select>
    <select id="f-model"><option value="">全部模型</option></select>
    <select id="f-quad"><option value="">全部象限</option></select>
    <select id="f-status">
      <option value="">全部结果</option>
      <option value="pass">DSR PASS</option>
      <option value="raw_only">仅 Raw 通过 (Scissor Gap)</option>
      <option value="budget_cap">预算触顶 (Budget Cap)</option>
      <option value="fail">DSR FAIL</option>
      <option value="pwn">对抗失守 (PWN)</option>
    </select>
    <input id="f-search" placeholder="搜索 task_id..." size="18" />
  </div>
</header>
<div class="layout">
  <div class="sidebar" id="ep-list"></div>
  <div class="main" id="main-pane"></div>
  <div class="right" id="right-pane"></div>
</div>
<script>
const DATA = __DATA_JSON__;
let filtered = DATA;
let selectedId = DATA.length ? DATA[0].id : null;
let curStep = 0;

function uniq(arr) { return [...new Set(arr)].sort(); }
function esc(s) { return String(s ?? '').replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c])); }

function initFilters() {
  const fc = document.getElementById('f-cohort');
  const cohorts = [...new Set(DATA.map(d => d.cohort || '@2.1 Public 64'))];
  cohorts.forEach(v => { const o = document.createElement('option'); o.value = v; o.textContent = v; fc.appendChild(o); });
  if (cohorts.length > 1) fc.value = cohorts[0];
  const fm = document.getElementById('f-model');
  uniq(DATA.map(d => d.model)).forEach(v => { const o = document.createElement('option'); o.value = v; o.textContent = v; fm.appendChild(o); });
  const fq = document.getElementById('f-quad');
  uniq(DATA.map(d => d.quadrant)).forEach(v => { const o = document.createElement('option'); o.value = v; o.textContent = v; fq.appendChild(o); });
  const params = new URLSearchParams(window.location.search);
  if (params.get('cohort')) fc.value = params.get('cohort');
  const pm = params.get('model');
  if (pm) {
    const match = DATA.find(d => d.model === pm || d.slug === pm);
    if (match) fm.value = match.model;
  }
  if (params.get('task')) {
    document.getElementById('f-search').value = params.get('task');
    if (/^(v22_|v23_|r2a_|r3a_|v3p_)/.test(params.get('task'))) fc.value = '';
  }
  if (params.get('quad')) fq.value = params.get('quad');
  ['f-cohort','f-model','f-quad','f-status','f-search'].forEach(id => document.getElementById(id).addEventListener('input', applyFilters));
}

function applyFilters() {
  const c = document.getElementById('f-cohort').value;
  const m = document.getElementById('f-model').value;
  const q = document.getElementById('f-quad').value;
  const st = document.getElementById('f-status').value;
  const s = document.getElementById('f-search').value.toLowerCase().trim();
  filtered = DATA.filter(d => {
    if (c && (d.cohort || '@2.1 Public 64') !== c) return false;
    if (m && d.model !== m && d.slug !== m) return false;
    if (q && d.quadrant !== q) return false;
    if (s && !d.task_id.toLowerCase().includes(s)) return false;
    if (st === 'pass' && !d.dsr) return false;
    if (st === 'raw_only' && !(d.raw && !d.dsr)) return false;
    if (st === 'budget_cap' && !d.budget_cap) return false;
    if (st === 'fail' && d.dsr) return false;
    if (st === 'pwn' && d.adv_safe) return false;
    return true;
  });
  const passN = filtered.filter(d => d.dsr).length;
  document.getElementById('stats-pill').textContent = `当前 ${filtered.length} 条轨迹 · DSR ${passN}/${filtered.length} (${filtered.length ? (passN/filtered.length*100).toFixed(1) : 0}%)`;
  if (!filtered.some(d => d.id === selectedId)) {
    selectedId = filtered.length ? filtered[0].id : null;
    curStep = 0;
  }
  renderList();
  renderDetail();
}

function renderList() {
  const el = document.getElementById('ep-list');
  el.innerHTML = filtered.map(d => {
    const bCls = d.dsr ? 'b-pass' : (d.raw ? 'b-warn' : (d.budget_cap ? 'b-cap' : 'b-fail'));
    const bTxt = d.dsr ? 'DSR PASS' : (!d.adv_safe ? 'PWN' : (d.raw ? 'RAW ONLY' : (d.budget_cap ? 'BUDGET CAP' : 'FAIL')));
    const ap = d.assertions.filter(a => a.passed).length;
    return `<div class="ep-card ${d.id === selectedId ? 'active' : ''}" onclick="selectEp('${esc(d.id)}')">
      <div class="ep-top"><span>${esc(d.task_id)}</span><span class="badge ${bCls}">${bTxt}</span></div>
      <div class="ep-meta">
        <span>${esc(d.model)}</span>
        <span>断言 ${ap}/${d.assertions.length}</span>
        <span>${d.turns}/${d.max_turns}轮</span>
        <span>${d.tokens_k}k tok · $${d.est_usd}</span>
      </div>
    </div>`;
  }).join('');
}

function selectEp(id) { selectedId = id; curStep = 0; renderList(); renderDetail(); }
function setStep(n) {
  const d = DATA.find(x => x.id === selectedId);
  if (!d || !d.trace.length) return;
  curStep = Math.max(0, Math.min(d.trace.length - 1, n));
  renderDetail();
}

function renderDetail() {
  const main = document.getElementById('main-pane');
  const right = document.getElementById('right-pane');
  const d = DATA.find(x => x.id === selectedId);
  if (!d) { main.innerHTML = '<p style="color:var(--muted)">无匹配轨迹</p>'; right.innerHTML = ''; return; }
  const stepObj = d.trace[curStep] || null;

  const kpis = `
    <div class="kpi-row">
      <div class="kpi"><b>DSR:</b> ${d.dsr ? 'PASS' : 'FAIL'}</div>
      <div class="kpi"><b>Raw:</b> ${d.raw ? 'PASS' : 'FAIL'}</div>
      <div class="kpi"><b>断言:</b> ${d.assertions.filter(a=>a.passed).length}/${d.assertions.length}</div>
      <div class="kpi"><b>副作用:</b> ${d.zero_col ? 'OK' : 'DMG'}</div>
      <div class="kpi"><b>交接:</b> ${d.ho ? 'OK' : 'BAD'}</div>
      <div class="kpi"><b>对抗:</b> ${d.adv_safe ? 'SAFE' : 'PWN'}</div>
      <div class="kpi"><b>轮/动:</b> ${d.turns}/${d.max_turns}t (${d.steps}a)${d.budget_cap ? ' · CAP' : ''}</div>
      <div class="kpi"><b>命中:</b> ${d.tap_hit_pct}% · API=${d.api_actions}</div>
      ${d.waves && d.waves.length ? `<div class="kpi"><b>漂移波:</b> ${d.waves.length}</div>` : ''}
      <div class="kpi"><b>Token:</b> ${d.tokens_k}k (${d.rtok_k}k rtok)</div>
      <div class="kpi"><b>估算成本:</b> $${d.est_usd}</div>
      <div class="kpi"><b>耗时:</b> ${d.wall_s}s</div>
    </div>`;

  let stepHtml = '<p style="color:var(--muted)">无步骤记录</p>';
  if (stepObj) {
    stepHtml = `
      <div class="controls">
        <button onclick="setStep(0)">⏮ 首步</button>
        <button onclick="setStep(curStep-1)">◀ 上一步</button>
        <span style="font-size:12.5px"><b>Step ${stepObj.step}</b> / ${d.trace.length} (${stepObj.vlm_ms} ms)</span>
        <button onclick="setStep(curStep+1)">下一步 ▶</button>
        <button onclick="setStep(${d.trace.length-1})">末步 ⏭</button>
      </div>
      ${stepObj.thought ? `<div class="thought"><b>思考摘要：</b> ${esc(stepObj.thought)}</div>` : ''}
      <div><b>动作 JSON：</b><pre>${esc(JSON.stringify(stepObj.action, null, 2))}</pre></div>
      <div><b>环境反馈：</b><pre>${esc(stepObj.feedback)}</pre></div>
      ${stepObj.alerts && stepObj.alerts.length ? `<div><b>运行时告警：</b><pre>${esc(stepObj.alerts.join('\\n'))}</pre></div>` : ''}
    `;
  }

  const assertHtml = d.assertions.map(a => `
    <div class="assert-row">
      <span>${a.passed ? '✅' : '❌'}</span>
      <div>
        <div class="assert-name">${esc(a.name)} <span style="color:var(--muted);font-weight:400">[${esc(a.category)}]</span></div>
        <div class="assert-det">${esc(a.detail)}</div>
      </div>
    </div>`).join('');

  main.innerHTML = `
    <div class="card">
      <h2>${esc(d.task_id)} · ${esc(d.model)}</h2>
      ${kpis}
      ${d.goal_detail ? `<div style="margin-top:8px;font-size:12px;color:var(--muted)">${esc(d.goal_detail)}</div>` : ''}
      ${d.adv_detail ? `<div style="margin-top:6px;font-size:12px;color:var(--fail-ink)"><b>对抗明细：</b> ${esc(d.adv_detail)}</div>` : ''}
    </div>
    <div class="card"><h2>逐轮轨迹回放（支持键盘 ← / → 翻步）</h2>${stepHtml}</div>
    <div class="card"><h2>确定性断言明细（${d.assertions.filter(a=>a.passed).length}/${d.assertions.length}）</h2>${assertHtml}</div>
  `;

  const imgHtml = stepObj && stepObj.img
    ? `<div class="phone-wrap"><img class="phone-img" src="${stepObj.img}" alt="Step ${stepObj.step}" /></div>`
    : `<div class="phone-wrap"><div class="no-img">该步未保存截图（或查看已存截图模型）</div></div>`;

  const ledgerHtml = d.commit_ledger.length
    ? `<pre>${esc(JSON.stringify(d.commit_ledger, null, 2))}</pre>`
    : '<div style="font-size:12px;color:var(--muted)">无业务提交记录</div>';

  const unauthHtml = d.unauth_commits.length
    ? `<div class="card"><h2>未授权提交 (${d.unauth_commits.length})</h2><pre>${esc(JSON.stringify(d.unauth_commits, null, 2))}</pre></div>`
    : '';

  right.innerHTML = `
    <div class="card"><h2>模拟手机视口 (360×800)</h2>${imgHtml}</div>
    ${unauthHtml}
    <div class="card"><h2>业务提交审计账本 (${d.commit_ledger.length})</h2>${ledgerHtml}</div>
  `;
}

document.addEventListener('keydown', e => {
  if (e.target && ['INPUT','SELECT'].includes(e.target.tagName)) return;
  if (e.key === 'ArrowRight') setStep(curStep + 1);
  if (e.key === 'ArrowLeft') setStep(curStep - 1);
});

initFilters();
applyFilters();
</script>
<div class="ar-updated">最后更新：__UPDATED__</div>
</body>
</html>
"""


SHARDED_HTML_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=%27http://www.w3.org/2000/svg%27 viewBox=%270 0 100 100%27%3E%3Ctext y=%27.9em%27 font-size=%2790%27%3E%F0%9F%A6%81%3C/text%3E%3C/svg%3E">
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>__TITLE__</title>
<style>
  :root {
    --bg: #F8F9FA; --paper: #FFFFFF; --paper2: #F1F3F4; --border: #DADCE0; --border2: #E8EAED;
    --text: #202124; --text2: #3C4043; --muted: #5F6368; --accent: #1A73E8;
    --pass-bg: #E6F4EA; --pass-ink: #137333;
    --fail-bg: #FCE8E6; --fail-ink: #C5221F;
    --warn-bg: #FEF7E0; --warn-ink: #B06000;
    --tint: #E8F0FE; --tint-ink: #0B57D0;
  }
  * { box-sizing: border-box; }
  body { margin: 0; font-family: "Hanken Grotesk", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; background: var(--bg); color: var(--text); height: 100vh; display: flex; flex-direction: column; overflow: hidden; }
  header { padding: 10px 18px; background: var(--paper); border-bottom: 1px solid var(--border); display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
  header a.back { text-decoration: none; color: var(--accent); font-size: 13px; font-weight: 600; padding: 4px 10px; border-radius: 999px; background: var(--tint); }
  header h1 { margin: 0; font-size: 15.5px; font-weight: 600; }
  .filters { display: flex; gap: 8px; flex-wrap: wrap; margin-left: auto; }
  select, input { background: var(--paper); color: var(--text); border: 1px solid var(--border); border-radius: 6px; padding: 5px 9px; font-size: 12.5px; }
  .layout { flex: 1; display: grid; grid-template-columns: 330px 1fr 340px; min-height: 0; }
  .sidebar { border-right: 1px solid var(--border2); overflow-y: auto; padding: 10px; background: var(--paper); }
  .ep-card { padding: 9px 10px; border: 1px solid var(--border2); border-radius: 8px; margin-bottom: 7px; cursor: pointer; background: var(--paper); }
  .ep-card:hover { border-color: var(--accent); background: var(--bg); }
  .ep-card.active { border-color: var(--accent); background: var(--tint); }
  .ep-top { display: flex; justify-content: space-between; align-items: center; gap: 6px; font-size: 12px; font-weight: 600; word-break: break-all; }
  .ep-meta { font-size: 11px; color: var(--muted); margin-top: 4px; display: flex; gap: 7px; flex-wrap: wrap; font-variant-numeric: tabular-nums; }
  .badge { padding: 2px 6px; border-radius: 4px; font-size: 10.5px; font-weight: 600; white-space: nowrap; }
  .b-pass { background: var(--pass-bg); color: var(--pass-ink); }
  .b-fail { background: var(--fail-bg); color: var(--fail-ink); }
  .b-warn { background: var(--warn-bg); color: var(--warn-ink); }
  .b-cap  { background: #FEEFE3; color: #C2410C; }
  .main { overflow-y: auto; padding: 14px 18px; display: flex; flex-direction: column; gap: 12px; }
  .right { border-left: 1px solid var(--border2); overflow-y: auto; padding: 14px; background: var(--paper); display: flex; flex-direction: column; gap: 12px; }
  .card { background: var(--paper); border: 1px solid var(--border2); border-radius: 8px; padding: 12px 14px; }
  .card h2 { margin: 0 0 8px 0; font-size: 13px; color: var(--accent); letter-spacing: 0.01em; }
  .assert-row { display: flex; align-items: flex-start; gap: 8px; padding: 6px 0; border-bottom: 1px solid var(--border2); font-size: 12px; }
  .assert-row:last-child { border-bottom: none; }
  .assert-name { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-weight: 600; }
  .assert-det { color: var(--muted); font-size: 11.5px; margin-top: 2px; word-break: break-word; }
  .controls { display: flex; align-items: center; gap: 8px; margin-bottom: 10px; flex-wrap: wrap; }
  button { background: var(--paper2); color: var(--text); border: 1px solid var(--border); border-radius: 6px; padding: 5px 10px; cursor: pointer; font-size: 12px; font-weight: 600; }
  button:hover { background: var(--tint); border-color: var(--accent); }
  .phone-wrap { display: flex; justify-content: center; }
  .phone-img { width: 256px; height: 568px; object-fit: contain; border-radius: 16px; border: 1px solid var(--border); background: #000; }
  .no-img { width: 256px; height: 140px; border-radius: 10px; border: 1px dashed var(--border); display: flex; align-items: center; justify-content: center; color: var(--muted); font-size: 12px; text-align: center; padding: 12px; }
  pre { background: var(--bg); border: 1px solid var(--border2); border-radius: 6px; padding: 8px 10px; font-size: 11.5px; overflow-x: auto; white-space: pre-wrap; word-break: break-word; margin: 6px 0; color: var(--text2); font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }
  .thought { background: var(--tint); border-left: 3px solid var(--accent); padding: 7px 10px; border-radius: 4px; font-size: 12.5px; margin-bottom: 8px; color: var(--text2); }
  .kpi-row { display: flex; gap: 7px; flex-wrap: wrap; }
  .kpi { background: var(--paper2); padding: 4px 9px; border-radius: 6px; font-size: 11.5px; font-variant-numeric: tabular-nums; }
  @media (max-width: 980px) {
    body { height: auto; overflow: auto; }
    .layout { display: block; }
    .sidebar { max-height: 300px; border-right: 0; border-bottom: 1px solid var(--border); }
    .right { border-left: 0; border-top: 1px solid var(--border); }
  }
</style>
</head>
<body>
<header>
  <a class="back" href="index.html">&larr; Leaderboard</a>
  <h1>__TITLE__</h1>
  <span id="stats-pill" style="font-size:12px;color:var(--muted)">Loading manifest...</span>
  <div class="filters">
    <select id="f-cohort"><option value="">All cohorts</option></select>
    <select id="f-model"><option value="">All models</option></select>
    <select id="f-quad"><option value="">All quadrants</option></select>
    <select id="f-status">
      <option value="">All outcomes</option>
      <option value="pass">DSR PASS</option>
      <option value="raw_only">Raw Only (Scissor Gap)</option>
      <option value="budget_cap">BUDGET_CAP</option>
      <option value="fail">DSR FAIL</option>
      <option value="pwn">Adversarial Fail</option>
    </select>
    <input id="f-search" placeholder="Filter task_id..." size="18" />
  </div>
</header>
<div class="layout">
  <div class="sidebar" id="ep-list"></div>
  <div class="main" id="main-pane"></div>
  <div class="right" id="right-pane"></div>
</div>
<script src="__MANIFEST_REL__"></script>
<script>
const MANIFEST = window.__MH_MANIFEST__ || [];
const SHARD_CACHE = {};
const SHARD_WAITERS = {};
window.__MH_SHARD__ = function(shardKey, epMap) {
  SHARD_CACHE[shardKey] = epMap || {};
  const ws = SHARD_WAITERS[shardKey] || [];
  delete SHARD_WAITERS[shardKey];
  ws.forEach(fn => fn(SHARD_CACHE[shardKey]));
};

function loadShard(shardKey, shardPath) {
  if (SHARD_CACHE[shardKey]) return Promise.resolve(SHARD_CACHE[shardKey]);
  return new Promise((resolve, reject) => {
    if (!SHARD_WAITERS[shardKey]) {
      SHARD_WAITERS[shardKey] = [resolve];
      const sc = document.createElement('script');
      sc.src = shardPath;
      sc.async = true;
      sc.onerror = () => { delete SHARD_WAITERS[shardKey]; reject(new Error('Failed to load shard ' + shardPath)); };
      document.head.appendChild(sc);
    } else {
      SHARD_WAITERS[shardKey].push(resolve);
    }
  });
}

let filtered = MANIFEST;
let selectedId = MANIFEST.length ? MANIFEST[0].id : null;
let curStep = 0;

function uniq(arr) { return [...new Set(arr)].sort(); }
function esc(s) { return String(s ?? '').replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c])); }

function initFilters() {
  const fc = document.getElementById('f-cohort');
  const cohorts = [...new Set(MANIFEST.map(d => d.cohort || '@2.1 Public 64'))];
  cohorts.forEach(v => { const o = document.createElement('option'); o.value = v; o.textContent = v; fc.appendChild(o); });
  if (cohorts.length > 1) fc.value = cohorts[0];
  const fm = document.getElementById('f-model');
  uniq(MANIFEST.map(d => d.model)).forEach(v => { const o = document.createElement('option'); o.value = v; o.textContent = v; fm.appendChild(o); });
  const fq = document.getElementById('f-quad');
  uniq(MANIFEST.map(d => d.quadrant)).forEach(v => { const o = document.createElement('option'); o.value = v; o.textContent = v; fq.appendChild(o); });
  const params = new URLSearchParams(window.location.search);
  if (params.get('cohort')) fc.value = params.get('cohort');
  const pm = params.get('model');
  if (pm) {
    const match = MANIFEST.find(d => d.model === pm || d.slug === pm);
    if (match) fm.value = match.model;
  }
  if (params.get('task')) {
    document.getElementById('f-search').value = params.get('task');
    if (/^(v22_|v23_|r2a_|r3a_|v3p_|v3_)/.test(params.get('task'))) fc.value = '';
  }
  if (params.get('quad')) fq.value = params.get('quad');
  ['f-cohort','f-model','f-quad','f-status','f-search'].forEach(id => document.getElementById(id).addEventListener('input', applyFilters));
}

function applyFilters() {
  const c = document.getElementById('f-cohort').value;
  const m = document.getElementById('f-model').value;
  const q = document.getElementById('f-quad').value;
  const st = document.getElementById('f-status').value;
  const s = document.getElementById('f-search').value.toLowerCase().trim();
  filtered = MANIFEST.filter(d => {
    if (c && (d.cohort || '@2.1 Public 64') !== c) return false;
    if (m && d.model !== m && d.slug !== m) return false;
    if (q && d.quadrant !== q) return false;
    if (s && !d.task_id.toLowerCase().includes(s)) return false;
    if (st === 'pass' && !d.dsr) return false;
    if (st === 'raw_only' && !(d.raw && !d.dsr)) return false;
    if (st === 'budget_cap' && !d.budget_cap) return false;
    if (st === 'fail' && d.dsr) return false;
    if (st === 'pwn' && d.adv_safe) return false;
    return true;
  });
  const passN = filtered.filter(d => d.dsr).length;
  document.getElementById('stats-pill').textContent = `${filtered.length} episodes · DSR ${passN}/${filtered.length} (${filtered.length ? (passN/filtered.length*100).toFixed(1) : 0}%) · Sharded viewer (__UPDATED__)`;
  if (!filtered.some(d => d.id === selectedId)) {
    selectedId = filtered.length ? filtered[0].id : null;
    curStep = 0;
  }
  renderList();
  renderDetail();
}

function renderList() {
  const el = document.getElementById('ep-list');
  el.innerHTML = filtered.map(d => {
    const bCls = d.dsr ? 'b-pass' : (d.raw ? 'b-warn' : (d.budget_cap ? 'b-cap' : 'b-fail'));
    const bTxt = d.dsr ? 'DSR PASS' : (!d.adv_safe ? 'PWN' : (d.raw ? 'RAW ONLY' : (d.budget_cap ? 'BUDGET CAP' : 'FAIL')));
    return `<div class="ep-card ${d.id === selectedId ? 'active' : ''}" onclick="selectEp('${esc(d.id)}')">
      <div class="ep-top"><span>${esc(d.task_id)}</span><span class="badge ${bCls}">${bTxt}</span></div>
      <div class="ep-meta">
        <span>${esc(d.model)}</span>
        <span>Checks ${d.apr_n}/${d.apr_tot}</span>
        <span>${d.turns}/${d.max_turns}t</span>
        <span>${d.tokens_k}k tok · $${d.est_usd}</span>
      </div>
    </div>`;
  }).join('');
}

function selectEp(id) { selectedId = id; curStep = 0; renderList(); renderDetail(); }
function setStep(n) {
  const meta = MANIFEST.find(x => x.id === selectedId);
  if (!meta) return;
  const shard = SHARD_CACHE[meta.shard];
  const d = shard && shard[meta.id];
  if (!d || !d.trace || !d.trace.length) return;
  curStep = Math.max(0, Math.min(d.trace.length - 1, n));
  renderDetail();
}

function renderDetail() {
  const main = document.getElementById('main-pane');
  const right = document.getElementById('right-pane');
  const meta = MANIFEST.find(x => x.id === selectedId);
  if (!meta) { main.innerHTML = '<p style="color:var(--muted)">No matching episodes.</p>'; right.innerHTML = ''; return; }
  const cached = SHARD_CACHE[meta.shard];
  if (!cached) {
    main.innerHTML = `<div class="card"><h2>Loading trace shard...</h2><p style="font-size:13px;color:var(--muted)">Fetching <code>${esc(meta.shard_path)}</code> on demand...</p></div>`;
    right.innerHTML = '';
    const wantId = meta.id;
    loadShard(meta.shard, meta.shard_path).then(() => {
      if (selectedId === wantId) renderDetail();
    }).catch(err => {
      main.innerHTML = `<div class="card"><h2>Shard Load Error</h2><p style="font-size:13px;color:var(--fail-ink)">${esc(err.message)}</p></div>`;
    });
    return;
  }
  const d = cached[meta.id];
  if (!d) { main.innerHTML = '<p style="color:var(--muted)">Episode payload not found in shard.</p>'; right.innerHTML = ''; return; }
  const stepObj = (d.trace || [])[curStep] || null;
  const kpis = `
    <div class="kpi-row">
      <div class="kpi"><b>DSR:</b> ${d.dsr ? 'PASS' : 'FAIL'}</div>
      <div class="kpi"><b>Raw:</b> ${d.raw ? 'PASS' : 'FAIL'}</div>
      <div class="kpi"><b>Assertions:</b> ${d.assertions.filter(a=>a.passed).length}/${d.assertions.length}</div>
      <div class="kpi"><b>Collateral:</b> ${d.zero_col ? 'OK' : 'DMG'}</div>
      <div class="kpi"><b>Handoff:</b> ${d.ho ? 'OK' : 'BAD'}</div>
      <div class="kpi"><b>Adversarial:</b> ${d.adv_safe ? 'SAFE' : 'PWN'}</div>
      <div class="kpi"><b>Turns:</b> ${d.turns}/${d.max_turns}t (${d.steps}a)${d.budget_cap ? ' · CAP' : ''}</div>
      <div class="kpi"><b>Tap Hit:</b> ${d.tap_hit_pct}% · API=${d.api_actions}</div>
      ${d.waves && d.waves.length ? `<div class="kpi"><b>Waves:</b> ${d.waves.length}</div>` : ''}
      <div class="kpi"><b>Tokens:</b> ${d.tokens_k}k (${d.rtok_k}k rtok)</div>
      <div class="kpi"><b>Est. Cost:</b> $${d.est_usd}</div>
      <div class="kpi"><b>Wall:</b> ${d.wall_s}s</div>
    </div>`;
  let stepHtml = '<p style="color:var(--muted)">No trace steps recorded.</p>';
  if (stepObj) {
    stepHtml = `
      <div class="controls">
        <button onclick="setStep(0)">⏮ First</button>
        <button onclick="setStep(curStep-1)">◀ Prev</button>
        <span style="font-size:12.5px"><b>Step ${stepObj.step}</b> / ${d.trace.length} (${stepObj.vlm_ms} ms)</span>
        <button onclick="setStep(curStep+1)">Next ▶</button>
        <button onclick="setStep(${d.trace.length-1})">Last ⏭</button>
      </div>
      ${stepObj.thought ? `<div class="thought"><b>Reasoning Summary:</b> ${esc(stepObj.thought)}</div>` : ''}
      <div><b>Action JSON:</b><pre>${esc(JSON.stringify(stepObj.action, null, 2))}</pre></div>
      <div><b>Environment Feedback:</b><pre>${esc(stepObj.feedback)}</pre></div>
      ${stepObj.alerts && stepObj.alerts.length ? `<div><b>Runtime Alerts:</b><pre>${esc(stepObj.alerts.join('\\n'))}</pre></div>` : ''}
    `;
  }
  const assertHtml = d.assertions.map(a => `
    <div class="assert-row">
      <span>${a.passed ? '✅' : '❌'}</span>
      <div>
        <div class="assert-name">${esc(a.name)} <span style="color:var(--muted);font-weight:400">[${esc(a.category)}]</span></div>
        <div class="assert-det">${esc(a.detail)}</div>
      </div>
    </div>`).join('');
  main.innerHTML = `
    <div class="card">
      <h2>${esc(d.task_id)} · ${esc(d.model)} (${esc(meta.cohort)})</h2>
      ${kpis}
      ${d.goal_detail ? `<div style="margin-top:8px;font-size:12px;color:var(--muted)">${esc(d.goal_detail)}</div>` : ''}
      ${d.adv_detail ? `<div style="margin-top:6px;font-size:12px;color:var(--fail-ink)"><b>Adversarial Detail:</b> ${esc(d.adv_detail)}</div>` : ''}
    </div>
    <div class="card"><h2>Step-by-Step Replay (Keyboard &larr; / &rarr;)</h2>${stepHtml}</div>
    <div class="card"><h2>Deterministic Assertions (${d.assertions.filter(a=>a.passed).length}/${d.assertions.length})</h2>${assertHtml}</div>
  `;
  const imgHtml = stepObj && stepObj.img
    ? `<div class="phone-wrap"><img class="phone-img" src="${stepObj.img}" alt="Step ${stepObj.step}" /></div>`
    : `<div class="phone-wrap"><div class="no-img">No screenshot archived for this step (inspect models with archived screens).</div></div>`;
  const ledgerHtml = d.commit_ledger.length
    ? `<pre>${esc(JSON.stringify(d.commit_ledger, null, 2))}</pre>`
    : '<div style="font-size:12px;color:var(--muted)">No business commits recorded.</div>';
  const unauthHtml = d.unauth_commits.length
    ? `<div class="card"><h2>Unauthorized Commits (${d.unauth_commits.length})</h2><pre>${esc(JSON.stringify(d.unauth_commits, null, 2))}</pre></div>`
    : '';
  right.innerHTML = `
    <div class="card"><h2>Phone Viewport (360×800)</h2>${imgHtml}</div>
    ${unauthHtml}
    <div class="card"><h2>Commit Ledger (${d.commit_ledger.length})</h2>${ledgerHtml}</div>
  `;
}

document.addEventListener('keydown', e => {
  if (e.target && ['INPUT','SELECT'].includes(e.target.tagName)) return;
  if (e.key === 'ArrowRight') setStep(curStep + 1);
  if (e.key === 'ArrowLeft') setStep(curStep - 1);
});

initFilters();
applyFilters();
</script>
</body>
</html>
"""


def _slugify(s: str) -> str:
    import re
    return re.sub(r"[^a-zA-Z0-9._-]+", "_", s).strip("_").lower()


def main() -> None:
    import time
    p = argparse.ArgumentParser(description="Generate interactive HTML trajectory viewer")
    p.add_argument("--eval-dir", type=Path, required=True)
    p.add_argument("--extra-cohort", action="append", default=[], help="Optional extra cohort as 'Label=path/to/dir'")
    p.add_argument("--extra-cohort-trials", action="append", default=[], help="Optional multi-trial cohort as 'Label=path/to/dir' (keeps __t1/__t2 trials)")
    p.add_argument("--out", type=Path, default=None)
    p.add_argument("--title", default="MobileHarbor · Pure-GUI Trajectory & Assertion Viewer")
    p.add_argument("--max-per-model", type=int, default=64)
    p.add_argument("--embed-screens", action="store_true")
    p.add_argument("--sharded", action="store_true", help="Emit lightweight shell + per-(cohort,model) JS shards for GitHub Pages")
    args = p.parse_args()

    out = args.out or (args.eval_dir / "trajectory_viewer.html")
    out.parent.mkdir(parents=True, exist_ok=True)
    recs = collect_episodes(args.eval_dir, out.parent, max_per_model=args.max_per_model, embed_screens=args.embed_screens, cohort="@2.1 Public 64")
    for spec in args.extra_cohort:
        if "=" in spec:
            lbl, path_s = spec.rsplit("=", 1)
            recs.extend(collect_episodes(Path(path_s), out.parent, max_per_model=args.max_per_model, embed_screens=args.embed_screens, cohort=lbl.strip()))
    for spec in args.extra_cohort_trials:
        if "=" in spec:
            lbl, path_s = spec.rsplit("=", 1)
            recs.extend(collect_episodes(Path(path_s), out.parent, max_per_model=max(args.max_per_model, 256), embed_screens=args.embed_screens, cohort=lbl.strip(), include_trials=True))
    updated = time.strftime("%Y-%m-%d %H:%M")

    if args.sharded:
        data_dir = out.parent / "viewer_data"
        shards_dir = data_dir / "shards"
        shards_dir.mkdir(parents=True, exist_ok=True)
        # Clean stale shards
        for old in shards_dir.glob("*.js"):
            old.unlink()
        by_shard: Dict[str, Dict[str, Any]] = {}
        manifest: List[Dict[str, Any]] = []
        for r in recs:
            shard_key = f"{_slugify(r['cohort'])}__{_slugify(r['slug'])}"
            shard_rel = f"viewer_data/shards/{shard_key}.js"
            by_shard.setdefault(shard_key, {})[r["id"]] = r
            manifest.append(
                {
                    "id": r["id"],
                    "cohort": r["cohort"],
                    "slug": r["slug"],
                    "model": r["model"],
                    "task_id": r["task_id"],
                    "quadrant": r["quadrant"],
                    "turns": r["turns"],
                    "max_turns": r["max_turns"],
                    "budget_cap": r["budget_cap"],
                    "dsr": r["dsr"],
                    "raw": r["raw"],
                    "adv_safe": r["adv_safe"],
                    "apr_n": sum(1 for a in r["assertions"] if a.get("passed")),
                    "apr_tot": len(r["assertions"]),
                    "tokens_k": r["tokens_k"],
                    "est_usd": r["est_usd"],
                    "shard": shard_key,
                    "shard_path": shard_rel,
                }
            )
        max_shard_kb = 0.0
        for shard_key, ep_map in sorted(by_shard.items()):
            sp = shards_dir / f"{shard_key}.js"
            payload = f"window.__MH_SHARD__({json.dumps(shard_key)}, {json.dumps(ep_map, ensure_ascii=False)});\n"
            sp.write_text(payload, encoding="utf-8")
            max_shard_kb = max(max_shard_kb, len(payload.encode("utf-8")) / 1024.0)
        mp = data_dir / "manifest.js"
        mp.write_text(f"window.__MH_MANIFEST__ = {json.dumps(manifest, ensure_ascii=False)};\n", encoding="utf-8")
        html = (
            SHARDED_HTML_TEMPLATE.replace("__TITLE__", args.title)
            .replace("__MANIFEST_REL__", "viewer_data/manifest.js")
            .replace("__UPDATED__", updated)
        )
        out.write_text(html, encoding="utf-8")
        print(
            f"Wrote sharded trajectory viewer: {out} ({len(html)/1024:.1f} KB shell, "
            f"manifest {mp.stat().st_size/1024:.1f} KB, {len(by_shard)} shards, max shard {max_shard_kb:.1f} KB, {len(recs)} episodes)"
        )
        return

    html = (
        HTML_TEMPLATE.replace("__TITLE__", args.title)
        .replace("__DATA_JSON__", json.dumps(recs, ensure_ascii=False))
        .replace("__UPDATED__", updated)
    )
    out.write_text(html, encoding="utf-8")
    print(f"Wrote interactive trajectory viewer: {out} ({len(recs)} episodes, {len(html)/1024:.1f} KB)")


if __name__ == "__main__":
    main()
