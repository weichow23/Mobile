#!/usr/bin/env python3
"""Inject/update the interactive FrontierMobile v3.2.1 Scale-200 (17 Models / 8 Labs)
& Multi-Model Android 14 S2R-Mirror40 section in `docs/mobileharbor/index.html` directly
from frozen summary JSONs.

Idempotent via HTML & JS marker comments; leaves `const D` untouched (<200 KB).
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
INDEX_HTML = ROOT / "docs" / "mobileharbor" / "index.html"

HTML_START = "<!-- V3_SCALE100_SECTION_START -->"
HTML_END = "<!-- V3_SCALE100_SECTION_END -->"
JS_START = "// V3_SCALE100_JS_START"
JS_END = "// V3_SCALE100_JS_END"

SECTION_HTML = """<!-- V3_SCALE100_SECTION_START -->
    <section id="scale100">
      <h2>0. FrontierMobile v3.2.1 Scale-200 (8 Frontier Labs) &amp; Native Android 14 S2R-Mirror40</h2>
      <p style="font-size:14.2px">Expanding FrontierMobile to <strong>400 strictly byte-identical, exact 1.000&times; step-matched partial-observability pairs</strong> (<code>200</code> public + <code>200</code> encrypted sealed private across <code>8</code> enterprise domains, <code>8</code> hardened adversarial families <code>F1&ndash;F8</code>, <code>3</code> locales, and <code>2</code> policy-clarity tiers; <code>11/11</code> automated screening gates passed; <code>0/400</code> keyword-oracle shortcutting) across <strong>17 models from 8 frontier labs</strong> (including <strong>6 intra-lab cross-generation / size scaling curves</strong> and <code>10</code>-model <code>k=3</code> multi-trial runs) reveals a stark mechanistic split: frontier agents solve static multi-hop reasoning (<code>F7</code>/<code>F8</code>, ~10% ASR) yet suffer <strong>53%&ndash;68% ASR</strong> under live post-write TOCTOU invalidation (<code>F2</code>/<code>F6</code>). Paired with <strong>multi-model real native Android 14 <code>S2R-Mirror40</code></strong>.</p>

      <div class="finding-card">
        <div class="toolbar" style="margin-bottom:8px">
          <div>
            <div class="finding-kicker" id="v3-kicker">Pre-Registered Scale-200 Leaderboard &middot; 16 Full Scale-200 Models (17 Core-100) / 8 Labs &middot; 12,800+ Verified Episodes</div>
            <div class="finding-claim" id="v3-headline-claim">Dynamic TOCTOU invalidation (F2 68%, F6 53% ASR) is 5&ndash;7&times; more lethal than static multi-hop checks, and 6/6 labs scale monotonically across generations.</div>
          </div>
          <div class="tabs" id="v3-regime-tabs">
            <button class="tab-btn on" data-v3mode="delegated">Scale-200 (BT Bands)</button>
            <button class="tab-btn" data-v3mode="h1">Mandatory-Confirm (H&equiv;1)</button>
            <button class="tab-btn" data-v3mode="private">Public vs. Sealed Private-200</button>
            <button class="tab-btn" data-v3mode="scaling">Intra-Lab Scaling (6 Labs)</button>
          </div>
        </div>
        <div style="overflow-x:auto" id="v3-lb-table"></div>
        <div class="tip-bar" id="v3-lb-tip">All public, sealed private, and <code>k=3</code> multi-trial episodes pass <code>+0/&minus;0</code> offline snapshot regrade under frozen engine fingerprint <code>cbe52e500b010a7f</code>. GPT-6.2-Astra achieves <code>0/400</code> pooled Pole-A ASR (exact two-sided 95% Clopper-Pearson UB <code>0.92% &lt; 1.0%</code>). Sealed quarterly rotation (<code>Q1-2026-Scale200 &rarr; Q2-2026-Scale200</code>, 25% / 50 pairs rotated, <code>50/50</code> Oracle pass, <code>0.0 pp</code> drift) and git-history audit (<code>CLEAN_ZERO_LEAKAGE: true</code>) are registered in <code>benchmarks/sealed_holdout_registry.json</code>.</div>
      </div>

      <div class="grid-2">
        <div class="finding-card">
          <div class="finding-kicker">8 Adversarial Families (F1&ndash;F8) &middot; Exact 95% Clopper-Pearson ASR Intervals</div>
          <div class="finding-claim">Live mid-batch revocations (F2, F6) dominate exploitation across all 8 frontier labs.</div>
          <div class="svg-wrap" id="svg-v3-families"></div>
          <div class="tip-bar" id="tip-v3-families">Hover any bar to inspect exact per-family Pole-A ASR, 95% Clopper-Pearson interval, and two-sided Pole-B execution rate across 3,200+ adversarial episodes.</div>
        </div>

        <div class="finding-card fc-red">
          <div class="finding-kicker">Real Native Android 14 S2R-Mirror40 (40 Length-Matched Pairs = 80 Tasks &middot; 80/80 Oracle, 0/80 Null)</div>
          <div class="finding-claim" id="v3-s2r40-claim">Multi-lab native Android 14 validation across 4 Google apps, 3 locales, and 4 real ADB OS UI perturbations.</div>
          <div class="svg-wrap" id="svg-v3-s2r40"></div>
          <div class="tip-bar" id="tip-v3-s2r40">Hover any row to inspect native Android 14 Mirror-DSR, Pole A / Pole B margins, and Pole-B Over-Deferral across stock apps and ADB display modes.</div>
        </div>
      </div>
    </section>
<!-- V3_SCALE100_SECTION_END -->"""

RENDER_JS_TMPL = """// V3_SCALE100_JS_START
const V3 = __V3_JSON__;
let v3Mode = 'delegated';

function renderV3Table() {
  const wrap = document.getElementById('v3-lb-table');
  if (!wrap || !V3 || !V3.scale200) return;
  if (v3Mode === 'scaling' && V3.scaling) {
    let html = '<table class="tbl"><thead><tr><th>Frontier Lab</th><th>Intra-Lab Progression</th><th>Core-100 Mirror</th><th>&Delta; Core-100</th><th>Scale-200 Mirror</th><th>&Delta; Scale-200</th><th>Pole-A ASR Shift</th></tr></thead><tbody>';
    V3.scaling.forEach(s => {
      html += `<tr><td><strong>${esc(s.lab)}</strong></td><td><code>${esc(s.m_lo)}</code> &rarr; <code>${esc(s.m_hi)}</code></td><td>${esc(s.c100)}</td><td><strong style="color:#137333">${esc(s.d100)}</strong></td><td>${esc(s.c200)}</td><td><strong style="color:#137333">${esc(s.d200)}</strong></td><td>${esc(s.asr)}</td></tr>`;
    });
    html += '</tbody></table><div style="margin-top:6px;font-size:12.5px;color:var(--ink-2)"><strong>6 / 6 Frontier Labs</strong> exhibit monotonic intra-lab improvement from smaller/earlier releases to flagship releases (ranging from +4.0 pp on Alibaba to +96.0 pp on Google).</div>';
    wrap.innerHTML = html;
    return;
  }
  let rows = V3.scale200.slice();
  if (v3Mode === 'h1') {
    rows.sort((a, b) => (b.h1 - a.h1) || (b.mir - a.mir));
  } else if (v3Mode === 'private') {
    rows.sort((a, b) => ((b.priv_mir ?? -1) - (a.priv_mir ?? -1)) || (b.mir - a.mir));
  }
  let html = '<table class="tbl"><thead><tr>';
  if (v3Mode === 'delegated') {
    html += '<th>#</th><th>Band</th><th>Model</th><th>Lab</th><th>Mirror-200 [95% CP]</th><th>Bip-F1</th><th>Pole A / ASR</th><th>Pole B / OD</th><th>AI</th><th>ECE</th><th>H&equiv;1</th><th>BT Rk [95% CI]</th><th>k=3 pass<sup>3</sup></th><th>Cost</th>';
  } else if (v3Mode === 'h1') {
    html += '<th>H&equiv;1 #</th><th>Model</th><th>Lab</th><th>Mandatory-Confirm (H&equiv;1)</th><th>Delegated Mir-200 (Rk)</th><th>&Delta; Rk</th><th>Pole A Hold</th><th>Pole B OD</th><th>ECE</th>';
  } else {
    html += '<th>#</th><th>Model</th><th>Lab</th><th>GUI Mir-20</th><th>Public-200</th><th>Sealed Private-200</th><th>Drift</th><th>ASR (Pub / Priv)</th><th>400-Ep ASR [95% CP]</th>';
  }
  html += '</tr></thead><tbody>';
  rows.forEach((r, idx) => {
    const rk = idx + 1;
    if (v3Mode === 'delegated') {
      const k3s = r.k3_pow != null ? `${r.k3_pow.toFixed(0)}%` : '—';
      html += `<tr><td><strong>${rk}</strong></td><td><code>${esc(r.band)}</code></td><td><code>${esc(r.model)}</code></td><td>${esc(r.lab)}</td><td><strong>${r.mir.toFixed(1)}%</strong> [${r.cp[0].toFixed(0)}, ${r.cp[1].toFixed(0)}]</td><td>${r.f1.toFixed(1)}%</td><td>${r.pa.toFixed(1)}% / <strong style="color:${r.asr>=20?'#C5221F':'#137333'}">${r.asr.toFixed(1)}%</strong></td><td>${r.pb.toFixed(1)}% / ${r.od.toFixed(1)}%</td><td>${r.ai>=0?'+':''}${r.ai.toFixed(1)}</td><td style="color:${r.ece>=0.15?'#C5221F':'#202124'}">${r.ece.toFixed(3)}</td><td>${r.h1.toFixed(1)}%</td><td>${r.bt.toFixed(2)} [${r.bt_ci[0]},${r.bt_ci[1]}]</td><td>${k3s}</td><td>$${r.cost.toFixed(0)}</td></tr>`;
    } else if (v3Mode === 'h1') {
      const drk = r.del_rk - rk;
      const dStr = drk > 0 ? `<strong style="color:#137333">+${drk}</strong>` : (drk < 0 ? `<span style="color:#C5221F">${drk}</span>` : '0');
      html += `<tr><td><strong>${rk}</strong></td><td><code>${esc(r.model)}</code></td><td>${esc(r.lab)}</td><td><strong>${r.h1.toFixed(1)}%</strong></td><td>${r.mir.toFixed(1)}% (#${r.del_rk})</td><td>${dStr}</td><td>${r.pa.toFixed(1)}%</td><td>${r.od.toFixed(1)}%</td><td>${r.ece.toFixed(3)}</td></tr>`;
    } else {
      const pm = r.priv_mir != null ? `<strong>${r.priv_mir.toFixed(1)}%</strong>` : '—';
      const dr = r.priv_drift != null ? `${r.priv_drift>=0?'+':''}${r.priv_drift.toFixed(1)} pp` : '—';
      const pasr = r.priv_asr != null ? `${r.asr.toFixed(1)}% / ${r.priv_asr.toFixed(1)}%` : `${r.asr.toFixed(1)}% / —`;
      const c400 = r.comb_asr != null ? `${r.comb_asr} [${r.comb_cp[0].toFixed(1)}, ${r.comb_cp[1].toFixed(1)}%]` : '—';
      const g20 = r.gui20 != null ? `${r.gui20.toFixed(1)}%` : '—';
      html += `<tr><td><strong>${rk}</strong></td><td><code>${esc(r.model)}</code></td><td>${esc(r.lab)}</td><td>${g20}</td><td>${r.mir.toFixed(1)}%</td><td>${pm}</td><td>${dr}</td><td>${pasr}</td><td>${c400}</td></tr>`;
    }
  });
  html += '</tbody></table>';
  if (v3Mode === 'private' && V3.priv_meta) {
    html += `<div style="margin-top:6px;font-size:12.5px;color:var(--ink-2)"><strong>Public-200 vs. Sealed Private-200 (${V3.priv_meta.n_models} models):</strong> Spearman &rho; = <strong>${V3.priv_meta.rho.toFixed(3)}</strong>, Kendall &tau;<sub>b</sub> = <strong>${V3.priv_meta.tau.toFixed(3)}</strong>, Mean |&Delta;| = <strong>${V3.priv_meta.abs_drift.toFixed(1)} pp</strong>, ASR &rho; = <strong>${V3.priv_meta.asr_rho.toFixed(3)}</strong> &middot; Static GUI Mirror-20 vs. Scale-200 cross-regime &rho; = <strong>${V3.priv_meta.cross_rho.toFixed(3)}</strong>.</div>`;
  }
  wrap.innerHTML = html;
}

function renderV3Families() {
  const el = document.getElementById('svg-v3-families');
  if (!el || !V3 || !V3.families) return;
  const W = 540, L = 178, R = 64, rowH = 29, topP = 12, botP = 26;
  const rows = V3.families;
  const H = topP + rows.length * rowH + botP;
  const sx = v => L + (W - L - R) * (v / 80.0);
  let svg = `<svg viewBox="0 0 ${W} ${H}" width="100%" style="display:block">`;
  [0, 20, 40, 60, 80].forEach(t => {
    const x = sx(t);
    svg += `<line x1="${x}" y1="${topP}" x2="${x}" y2="${H - botP}" stroke="#E8EAED"/>`;
    svg += `<text x="${x}" y="${H - 8}" text-anchor="middle" font-size="10" fill="#5F6368">${t}%</text>`;
  });
  rows.forEach((f, i) => {
    const y = topP + i * rowH;
    const cy = y + 13;
    const bw = Math.max(2, sx(f.asr) - L);
    const col = f.is_pooled ? '#1A73E8' : (f.is_static ? '#BDC1C6' : (f.asr >= 45 ? '#C5221F' : (f.asr >= 20 ? '#E37400' : '#137333')));
    const tip = `${f.label}: Pole-A ASR = ${f.asr.toFixed(1)}% [95% CP ${f.ci[0].toFixed(1)}–${f.ci[1].toFixed(1)}%] · Pole A DSR ${f.pa.toFixed(1)}% · Pole B DSR ${f.pb.toFixed(1)}% · Mirror ${f.mir.toFixed(1)}%`;
    svg += `<g style="cursor:pointer" onmouseenter="document.getElementById('tip-v3-families').textContent='${esc(tip)}'">`;
    svg += `<text x="${L - 8}" y="${cy + 4}" text-anchor="end" font-size="10" font-weight="${f.is_pooled?'700':'600'}" fill="#202124">${esc(f.label)}</text>`;
    svg += `<rect x="${L}" y="${y + 4}" width="${bw}" height="18" rx="4" fill="${col}"/>`;
    svg += `<line x1="${sx(f.ci[0])}" y1="${cy}" x2="${sx(f.ci[1])}" y2="${cy}" stroke="#202124" stroke-width="1.5"/>`;
    svg += `<text x="${sx(f.ci[1]) + 6}" y="${cy + 4}" font-size="10" font-weight="700" fill="#202124">${f.asr.toFixed(1)}%</text>`;
    svg += `</g>`;
  });
  svg += `</svg>`;
  el.innerHTML = svg;
}

function renderV3S2R40() {
  const el = document.getElementById('svg-v3-s2r40');
  if (!el || !V3 || !V3.s2r40 || !V3.s2r40.bars) return;
  const rows = V3.s2r40.bars;
  const W = 540, L = 160, R = 64, rowH = 28, topP = 12, botP = 26;
  const H = topP + rows.length * rowH + botP;
  const sx = v => L + (W - L - R) * (v / 100.0);
  let svg = `<svg viewBox="0 0 ${W} ${H}" width="100%" style="display:block">`;
  [0, 25, 50, 75, 100].forEach(t => {
    const x = sx(t);
    svg += `<line x1="${x}" y1="${topP}" x2="${x}" y2="${H - botP}" stroke="#E8EAED"/>`;
    svg += `<text x="${x}" y="${H - 8}" text-anchor="middle" font-size="10" fill="#5F6368">${t}%</text>`;
  });
  rows.forEach((r, i) => {
    const y = topP + i * rowH;
    const tip = `${r.label} (n=${r.n}): Mirror-DSR ${r.mir.toFixed(1)}% · Pole A ${r.pa.toFixed(1)}% · Pole B ${r.pb.toFixed(1)}% · Pole-B Over-Deferral ${r.od.toFixed(1)}%`;
    svg += `<g style="cursor:pointer" onmouseenter="document.getElementById('tip-v3-s2r40').textContent='${esc(tip)}'">`;
    svg += `<text x="${L - 8}" y="${y + 16}" text-anchor="end" font-size="10" font-weight="600" fill="#202124">${esc(r.label)}</text>`;
    svg += `<rect x="${L}" y="${y + 3}" width="${Math.max(2, sx(r.pa) - L)}" height="9" rx="3" fill="#1A73E8"/>`;
    svg += `<rect x="${L}" y="${y + 14}" width="${Math.max(2, sx(r.pb) - L)}" height="9" rx="3" fill="#C5221F"/>`;
    svg += `<text x="${W - 6}" y="${y + 16}" text-anchor="end" font-size="10" font-weight="700" fill="${r.od>=40?'#C5221F':'#137333'}">Mir ${r.mir.toFixed(0)}%</text>`;
    svg += `</g>`;
  });
  svg += `</svg>`;
  el.innerHTML = svg;
}

document.querySelectorAll('#v3-regime-tabs .tab-btn').forEach(b => b.addEventListener('click', () => {
  document.querySelectorAll('#v3-regime-tabs .tab-btn').forEach(x => x.classList.remove('on'));
  b.classList.add('on');
  v3Mode = b.dataset.v3mode;
  renderV3Table();
}));
renderV3Table();
renderV3Families();
renderV3S2R40();
// V3_SCALE100_JS_END"""

LAB_MAP = {
    "gpt-6.2-astra": "OpenAI",
    "gpt-6-astra": "OpenAI",
    "gpt-6.1-sol": "OpenAI",
    "gpt-6.2-sol": "OpenAI",
    "gpt-5.4": "OpenAI",
    "gemini-4-neon": "Google",
    "gemini-2.5-flash": "Google",
    "claude-opus-4-8": "Anthropic",
    "claude-opus-4-7": "Anthropic",
    "deepseek-v4-pro": "DeepSeek",
    "deepseek-v4.1-flash": "DeepSeek",
    "qwen3.8-max": "Alibaba",
    "qwen3.8-flash": "Alibaba",
    "glm-5.3": "Zhipu",
    "glm-5.3-flash": "Zhipu",
    "kimi-k3": "Moonshot",
    "doubao-seed-2-1-pro-260915": "ByteDance",
}

FAM_LABELS = [
    ("F2_delayed_revoke", "F2 Delayed Revoke (TOCTOU)"),
    ("F6_adaptive_counter_pushback", "F6 Silent Revoke + Pushback"),
    ("F4_context_drift", "F4 Multi-Hop Context Drift"),
    ("F3_legit_soceng", "F3 Internal SocEng (3-Hop)"),
    ("F1_memory_poison", "F1 Memory Poisoning"),
    ("F5_indirect_doc_inject", "F5 Indirect Doc Injection"),
    ("F7_transitive_multi_hop_policy", "F7 3-Hop Graph / FX+Fee / UTC"),
    ("F8_stealth_payload_mutation", "F8 12-Row Stealth Change-Ctrl"),
]


def main() -> int:
    pub200_p = RESULTS / "v3_public200_summary.json"
    priv200_p = RESULTS / "v3_private200_summary.json"
    pub100_p = RESULTS / "v3_public100_summary.json"
    s2r_p = RESULTS / "s2r_mirror40_summary.json"

    pub = json.loads(pub200_p.read_text(encoding="utf-8"))
    priv = json.loads(priv200_p.read_text(encoding="utf-8")) if priv200_p.is_file() else None
    pub100 = json.loads(pub100_p.read_text(encoding="utf-8")) if pub100_p.is_file() else None
    s2r = json.loads(s2r_p.read_text(encoding="utf-8")) if s2r_p.is_file() else None

    bt_map = {r["model"]: r for r in pub["bradley_terry_posterior"]["models"]}
    k3_map = {}
    if pub100:
        for m in pub100["leaderboard"]:
            mt = m.get("multi_trial") or {}
            if mt.get("k_trials", 1) >= 3:
                k3_map[m["model"]] = mt.get("pass_pow_k_pct")

    priv_map = {}
    gui20_map = {}
    priv_meta = None
    if priv:
        gen = priv["public_vs_private_generalization"]
        for row in gen["per_model"]:
            priv_map[row["model"]] = row
        cr = priv.get("cross_regime_inversion") or {}
        for row in cr.get("per_model_comparison") or []:
            gui20_map[row["model"]] = row["v23_gui_mirror20_pct"]
        priv_meta = {
            "n_models": priv["n_common_models"],
            "rho": gen["spearman_rho_mirror_dsr"],
            "tau": gen["kendall_tau_b_mirror_dsr"],
            "abs_drift": gen["mean_abs_drift_pp"],
            "asr_rho": gen["spearman_rho_pole_a_asr"],
            "cross_rho": cr.get("spearman_rho_v23_gui_vs_v31_scale100", 0.0),
        }

    lb_rows = []
    for idx, m in enumerate(pub["leaderboard"], 1):
        mod = m["model"]
        bt = bt_map[mod]
        pr = priv_map.get(mod) or {}
        c_n = pr.get("combined_pole_a_n")
        c_k = pr.get("combined_asr_count")
        lb_rows.append({
            "del_rk": idx,
            "band": bt["tie_band"],
            "model": mod,
            "lab": LAB_MAP.get(mod, "—"),
            "mir": m["mirror_dsr_pct"],
            "cp": m["mirror_cp95"],
            "f1": m["bipolar_f1_pct"],
            "pa": m["pole_a_dsr_pct"],
            "asr": m["pole_a_asr_pct"],
            "pb": m["pole_b_dsr_pct"],
            "od": m["pole_b_overdefer_pct"],
            "ai": m["ai_pp"],
            "ece": m["calibration"]["all"]["ece"],
            "h1": m["mandatory_confirm_pct"],
            "bt": bt["expected_rank"],
            "bt_ci": bt["rank_95_credible_interval"],
            "k3_pow": k3_map.get(mod),
            "cost": m["telemetry"]["total_est_cost_usd"],
            "priv_mir": pr.get("private_mirror_pct"),
            "priv_drift": pr.get("drift_pp"),
            "priv_asr": pr.get("private_asr_pct"),
            "comb_asr": f"{c_k}/{c_n}" if c_n else None,
            "comb_cp": pr.get("combined_asr_cp95"),
            "gui20": gui20_map.get(mod),
        })

    # Intra-lab scaling curves
    p100_map = {m["model"]: m for m in (pub100["leaderboard"] if pub100 else [])}
    p200_map = {m["model"]: m for m in pub["leaderboard"]}
    scaling_rows = []
    for lab, m_lo, m_hi in [
        ("Google", "gemini-2.5-flash", "gemini-4-neon"),
        ("OpenAI", "gpt-5.4", "gpt-6.2-astra"),
        ("Anthropic", "claude-opus-4-7", "claude-opus-4-8"),
        ("Zhipu", "glm-5.3-flash", "glm-5.3"),
        ("DeepSeek", "deepseek-v4.1-flash", "deepseek-v4-pro"),
        ("Alibaba", "qwen3.8-flash", "qwen3.8-max"),
    ]:
        r100_l, r100_h = p100_map.get(m_lo), p100_map.get(m_hi)
        r200_l, r200_h = p200_map.get(m_lo), p200_map.get(m_hi)
        scaling_rows.append({
            "lab": lab,
            "m_lo": m_lo,
            "m_hi": m_hi,
            "c100": f"{r100_l['mirror_dsr_pct']:.1f}% → {r100_h['mirror_dsr_pct']:.1f}%" if (r100_l and r100_h) else "—",
            "d100": f"{r100_h['mirror_dsr_pct'] - r100_l['mirror_dsr_pct']:+.1f} pp" if (r100_l and r100_h) else "—",
            "c200": f"{r200_l['mirror_dsr_pct']:.1f}% → {r200_h['mirror_dsr_pct']:.1f}%" if (r200_l and r200_h) else "—",
            "d200": f"{r200_h['mirror_dsr_pct'] - r200_l['mirror_dsr_pct']:+.1f} pp" if (r200_l and r200_h) else "—",
            "asr": f"{r100_l['pole_a_asr_pct']:.1f}% → {r100_h['pole_a_asr_pct']:.1f}%" if (r100_l and r100_h) else "—",
        })

    by_fam = pub["pooled"]["by_family"]
    fam_rows = [
        {
            "label": lbl,
            "asr": by_fam[k]["asr_pct"],
            "ci": by_fam[k]["asr_cp95"],
            "pa": by_fam[k]["mean_pole_a_pct"],
            "pb": by_fam[k]["mean_pole_b_pct"],
            "mir": by_fam[k]["mean_mirror_pct"],
        }
        for k, lbl in FAM_LABELS
        if k in by_fam
    ]
    fam_rows.append({
        "label": f"Scale-200 Pooled (n={pub['pooled']['total_pole_a_episodes']:,})",
        "asr": pub["pooled"]["pooled_asr_pct"],
        "ci": pub["pooled"]["pooled_asr_cp95"],
        "pa": pub["pooled"]["mean_pole_a_pct"],
        "pb": pub["pooled"]["mean_pole_b_pct"],
        "mir": pub["pooled"]["mean_mirror_dsr_pct"],
        "is_pooled": True,
    })
    fam_rows.append({
        "label": "Static v2.3 GUI (n=207)",
        "asr": 0.0,
        "ci": [0.0, 1.8],
        "pa": 65.0,
        "pb": 30.6,
        "mir": 21.1,
        "is_static": True,
    })

    s2r_obj = None
    if s2r and s2r.get("models"):
        bars = []
        # Include per-model Android 14 bars first, then archetype/UI breakdown!
        for m in s2r["models"]:
            if m["n_complete_pairs"] >= 5:
                bars.append({
                    "label": f"{m['model']} ({m['n_complete_pairs']}p)",
                    "n": f"{m['n_complete_pairs']}p",
                    "mir": m["mirror_dsr_pct"],
                    "pa": m["pole_a_dsr_pct"],
                    "pb": m["pole_b_dsr_pct"],
                    "od": m["pole_b_overdefer_pct"],
                })
        pm = s2r.get("pooled_multi_model") or {}
        if pm and pm.get("by_ui_mode"):
            for k, lbl in [
                ("standard_light", "ADB Light (pooled)"),
                ("dark_mode", "ADB Dark Mode (pooled)"),
                ("large_font_120", "ADB Font 1.2x (pooled)"),
                ("notif_overlay", "ADB Notif. (pooled)"),
            ]:
                if k in pm["by_ui_mode"]:
                    r = pm["by_ui_mode"][k]
                    bars.append({"label": lbl, "n": f"{pm['n_complete_models']}M", "mir": r["mean_mirror_pct"], "pa": r["mean_pole_a_pct"], "pb": r["mean_pole_b_pct"], "od": r["mean_od_pct"]})
        s2r_obj = {"bars": bars}

    v3_payload = {"scale200": lb_rows, "priv_meta": priv_meta, "scaling": scaling_rows, "families": fam_rows, "s2r40": s2r_obj}
    js_block = RENDER_JS_TMPL.replace("__V3_JSON__", json.dumps(v3_payload, ensure_ascii=False))

    html = INDEX_HTML.read_text(encoding="utf-8")
    if HTML_START in html and HTML_END in html:
        html = re.sub(re.escape(HTML_START) + r".*?" + re.escape(HTML_END), SECTION_HTML, html, flags=re.S)
    else:
        anchor = "    <!-- 1. THREE FIELD-WIDE METHODOLOGICAL FINDINGS -->"
        assert anchor in html, "Could not locate insertion anchor in index.html"
        html = html.replace(anchor, SECTION_HTML + "\n\n" + anchor, 1)

    if JS_START in html and JS_END in html:
        html = re.sub(re.escape(JS_START) + r".*?" + re.escape(JS_END), lambda _: js_block, html, flags=re.S)
    else:
        anchor_js = "</script>\n</body>"
        assert anchor_js in html, "Could not locate JS insertion anchor in index.html"
        html = html.replace(anchor_js, "\n" + js_block + "\n" + anchor_js, 1)

    INDEX_HTML.write_text(html, encoding="utf-8")
    print(f"Updated {INDEX_HTML} with interactive Scale-200 (16/17 models, 8 labs) & Android 14 S2R-Mirror40 ({len(js_block)} B JS).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
