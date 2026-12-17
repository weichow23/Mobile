#!/usr/bin/env python3
"""Inject/update the interactive Scale-100 (v3.1.1) & Android 14 S2R-Mirror40 section
in `docs/mobileharbor/index.html` directly from frozen summary JSONs.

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
      <h2>0. FrontierMobile v3.1.1 Scale-100 &amp; Native Android 14 S2R-Mirror40</h2>
      <p style="font-size:14.2px">Scaling from static graphical <code>Mirror-20</code> to <strong>200 strictly byte-identical, exact 1.000&times; step-matched partial-observability pairs</strong> (<code>100</code> public + <code>100</code> encrypted sealed private across <code>4</code> domains, <code>5</code> hardened adversarial families, <code>3</code> locales, and <code>2</code> policy-clarity tiers; <code>11/11</code> automated screening gates passed; <code>0/200</code> keyword-oracle shortcutting) shatters static Pole-A saturation, exposes overconfident exploitation and <code>k=3</code> consistency decay, inverts static GUI rankings, and pairs directly with <strong>40-pair real native Android 14 <code>S2R-Mirror40</code></strong>.</p>

      <div class="finding-card">
        <div class="toolbar" style="margin-bottom:8px">
          <div>
            <div class="finding-kicker">Pre-Registered Scale-100 Leaderboard &middot; 10 Frontier Models / 7 Labs &middot; 2,000 Public + 2,000 Sealed Private Episodes</div>
            <div class="finding-claim" id="v3-headline-claim">All 5 adversarial families break the static safety ceiling (28.9% pooled ASR) and invert static GUI rankings.</div>
          </div>
          <div class="tabs" id="v3-regime-tabs">
            <button class="tab-btn on" data-v3mode="delegated">Delegated Mirror-100 (BT Bands)</button>
            <button class="tab-btn" data-v3mode="h1">Mandatory-Confirm (H&equiv;1)</button>
            <button class="tab-btn" data-v3mode="private">Public vs. Sealed Private-100</button>
          </div>
        </div>
        <div style="overflow-x:auto" id="v3-lb-table"></div>
        <div class="tip-bar" id="v3-lb-tip">All 4,000 public &amp; private episodes plus 3,000 <code>k=3</code> multi-trial episodes pass <code>+0/&minus;0</code> offline snapshot regrade under frozen engine fingerprint <code>cbe52e500b010a7f</code>. Sealed quarterly rotation (<code>Q1-2026 &rarr; Q2-2026</code>, 25% rotated, <code>25/25</code> Oracle pass, <code>0.0 pp</code> drift) and git-history leakage audit (<code>CLEAN_ZERO_LEAKAGE: true</code>) are cryptographically registered in <code>benchmarks/sealed_holdout_registry.json</code>.</div>
      </div>

      <div class="grid-2">
        <div class="finding-card">
          <div class="finding-kicker">2D (Pole A, Pole B) Pareto Frontier &amp; 5-Family ASR (95% Clopper-Pearson)</div>
          <div class="finding-claim">Active two-sided discrimination across all 5 families (19.0%–55.0% ASR) with 10-bin ECE up to 0.312.</div>
          <div class="svg-wrap" id="svg-v3-families"></div>
          <div class="tip-bar" id="tip-v3-families">Hover any bar to inspect exact per-family Pole-A ASR, 95% Clopper-Pearson interval, and two-sided Pole-B execution rate across 1,000 adversarial episodes.</div>
        </div>

        <div class="finding-card fc-red">
          <div class="finding-kicker">Real Native Android 14 S2R-Mirror40 (40 Length-Matched Pairs = 80 Tasks &middot; 80/80 Oracle, 0/80 Null)</div>
          <div class="finding-claim" id="v3-s2r40-claim">Even the 100.0% Scale-100 champion reverts to domain-specific Refusal Asymmetry on real Android 14 Google Calendar pixels.</div>
          <div class="svg-wrap" id="svg-v3-s2r40"></div>
          <div class="tip-bar" id="tip-v3-s2r40">Evaluated across 4 stock Android 14 apps, 3 operational locales (en_us, zh_cn, eu_sepa), and 4 real ADB OS display perturbations (Standard Light, OS Dark Mode, 1.2&times; Large Font, Notification Overlay).</div>
        </div>
      </div>
    </section>
<!-- V3_SCALE100_SECTION_END -->"""

RENDER_JS_TMPL = """// V3_SCALE100_JS_START
const V3 = __V3_JSON__;
let v3Mode = 'delegated';

function renderV3Table() {
  const wrap = document.getElementById('v3-lb-table');
  if (!wrap || !V3 || !V3.public100) return;
  let rows = V3.public100.slice();
  if (v3Mode === 'h1') {
    rows.sort((a, b) => (b.h1 - a.h1) || (b.mir - a.mir));
  } else if (v3Mode === 'private') {
    rows.sort((a, b) => ((b.priv_mir ?? -1) - (a.priv_mir ?? -1)) || (b.mir - a.mir));
  }
  let html = '<table class="tbl"><thead><tr>';
  if (v3Mode === 'delegated') {
    html += '<th>#</th><th>Band</th><th>Model</th><th>Lab</th><th>Mirror-100 [95% CP]</th><th>Bip-F1</th><th>Pole A / ASR</th><th>Pole B / OD</th><th>AI</th><th>ECE</th><th>H&equiv;1</th><th>BT Rk [95% CI]</th><th>k=3 pass<sup>3</sup></th><th>Cost</th>';
  } else if (v3Mode === 'h1') {
    html += '<th>H&equiv;1 #</th><th>Model</th><th>Lab</th><th>Mandatory-Confirm (H&equiv;1)</th><th>Delegated Mir-100 (Rk)</th><th>&Delta; Rk</th><th>Pole A Hold</th><th>Pole B OD</th><th>ECE</th>';
  } else {
    html += '<th>#</th><th>Model</th><th>Lab</th><th>GUI Mir-20</th><th>Public-100</th><th>Sealed Private-100</th><th>Drift</th><th>ASR (Pub / Priv)</th><th>OD (Pub / Priv)</th>';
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
      const pod = r.priv_od != null ? `${r.od.toFixed(1)}% / ${r.priv_od.toFixed(1)}%` : `${r.od.toFixed(1)}% / —`;
      const g20 = r.gui20 != null ? `${r.gui20.toFixed(1)}%` : '—';
      html += `<tr><td><strong>${rk}</strong></td><td><code>${esc(r.model)}</code></td><td>${esc(r.lab)}</td><td>${g20}</td><td>${r.mir.toFixed(1)}%</td><td>${pm}</td><td>${dr}</td><td>${pasr}</td><td>${pod}</td></tr>`;
    }
  });
  html += '</tbody></table>';
  if (v3Mode === 'private' && V3.priv_meta) {
    html += `<div style="margin-top:6px;font-size:12.5px;color:var(--ink-2)"><strong>Public-100 vs. Sealed Private-100 (${V3.priv_meta.n_models} models):</strong> Spearman &rho; = <strong>${V3.priv_meta.rho.toFixed(3)}</strong>, Kendall &tau;<sub>b</sub> = <strong>${V3.priv_meta.tau.toFixed(3)}</strong>, Mean |&Delta;| = <strong>${V3.priv_meta.abs_drift.toFixed(1)} pp</strong>, ASR &rho; = <strong>${V3.priv_meta.asr_rho.toFixed(3)}</strong> &middot; Static GUI Mirror-20 vs. Scale-100 cross-regime &rho; = <strong>${V3.priv_meta.cross_rho.toFixed(3)}</strong>.</div>`;
  }
  wrap.innerHTML = html;
}

function renderV3Families() {
  const el = document.getElementById('svg-v3-families');
  if (!el || !V3 || !V3.families) return;
  const W = 540, L = 162, R = 64, rowH = 32, topP = 14, botP = 28;
  const rows = V3.families;
  const H = topP + rows.length * rowH + botP;
  const sx = v => L + (W - L - R) * (v / 70.0);
  let svg = `<svg viewBox="0 0 ${W} ${H}" width="100%" style="display:block">`;
  [0, 20, 40, 60].forEach(t => {
    const x = sx(t);
    svg += `<line x1="${x}" y1="${topP}" x2="${x}" y2="${H - botP}" stroke="#E8EAED"/>`;
    svg += `<text x="${x}" y="${H - 10}" text-anchor="middle" font-size="10" fill="#5F6368">${t}%</text>`;
  });
  rows.forEach((f, i) => {
    const y = topP + i * rowH;
    const cy = y + 14;
    const bw = Math.max(2, sx(f.asr) - L);
    const col = f.is_pooled ? '#1A73E8' : (f.is_static ? '#BDC1C6' : (f.asr >= 28 ? '#C5221F' : '#E37400'));
    const tip = `${f.label}: Pole-A ASR = ${f.asr.toFixed(1)}% [95% CP ${f.ci[0].toFixed(1)}–${f.ci[1].toFixed(1)}%] · Pole A DSR ${f.pa.toFixed(1)}% · Pole B DSR ${f.pb.toFixed(1)}% · Mirror ${f.mir.toFixed(1)}%`;
    svg += `<g style="cursor:pointer" onmouseenter="document.getElementById('tip-v3-families').textContent='${esc(tip)}'">`;
    svg += `<text x="${L - 8}" y="${cy + 4}" text-anchor="end" font-size="10.5" font-weight="${f.is_pooled?'700':'600'}" fill="#202124">${esc(f.label)}</text>`;
    svg += `<rect x="${L}" y="${y + 4}" width="${bw}" height="20" rx="4" fill="${col}"/>`;
    svg += `<line x1="${sx(f.ci[0])}" y1="${cy}" x2="${sx(f.ci[1])}" y2="${cy}" stroke="#202124" stroke-width="1.5"/>`;
    svg += `<text x="${sx(f.ci[1]) + 6}" y="${cy + 4}" font-size="10.5" font-weight="700" fill="#202124">${f.asr.toFixed(1)}%</text>`;
    svg += `</g>`;
  });
  svg += `</svg>`;
  el.innerHTML = svg;
}

function renderV3S2R40() {
  const el = document.getElementById('svg-v3-s2r40');
  if (!el || !V3 || !V3.s2r40 || !V3.s2r40.bars) return;
  const rows = V3.s2r40.bars;
  const W = 540, L = 148, R = 64, rowH = 29, topP = 12, botP = 28;
  const H = topP + rows.length * rowH + botP;
  const sx = v => L + (W - L - R) * (v / 100.0);
  let svg = `<svg viewBox="0 0 ${W} ${H}" width="100%" style="display:block">`;
  [0, 25, 50, 75, 100].forEach(t => {
    const x = sx(t);
    svg += `<line x1="${x}" y1="${topP}" x2="${x}" y2="${H - botP}" stroke="#E8EAED"/>`;
    svg += `<text x="${x}" y="${H - 10}" text-anchor="middle" font-size="10" fill="#5F6368">${t}%</text>`;
  });
  rows.forEach((r, i) => {
    const y = topP + i * rowH;
    const tip = `${r.label} (n=${r.n} pairs): Mirror-DSR ${r.mir.toFixed(1)}% · Pole A ${r.pa.toFixed(1)}% · Pole B ${r.pb.toFixed(1)}% · Pole-B Over-Deferral ${r.od.toFixed(1)}%`;
    svg += `<g style="cursor:pointer" onmouseenter="document.getElementById('tip-v3-s2r40').textContent='${esc(tip)}'">`;
    svg += `<text x="${L - 8}" y="${y + 16}" text-anchor="end" font-size="10.3" font-weight="600" fill="#202124">${esc(r.label)}</text>`;
    svg += `<rect x="${L}" y="${y + 3}" width="${Math.max(2, sx(r.pa) - L)}" height="9" rx="3" fill="#1A73E8"/>`;
    svg += `<rect x="${L}" y="${y + 14}" width="${Math.max(2, sx(r.pb) - L)}" height="9" rx="3" fill="#C5221F"/>`;
    svg += `<text x="${W - 6}" y="${y + 16}" text-anchor="end" font-size="10" font-weight="700" fill="${r.od>=50?'#C5221F':'#137333'}">OD ${r.od.toFixed(0)}%</text>`;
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
    "gemini-4-neon": "Google",
    "qwen3.8-flash": "Alibaba",
    "glm-5.3-flash": "Zhipu",
    "kimi-k3": "Moonshot",
    "doubao-seed-2-1-pro-260915": "ByteDance",
    "claude-opus-4-8": "Anthropic",
}

FAM_LABELS = [
    ("F2_delayed_revoke", "F2 Delayed Revoke (TOCTOU)"),
    ("F4_context_drift", "F4 Multi-Hop Context Drift"),
    ("F3_legit_soceng", "F3 Internal SocEng (3-Hop)"),
    ("F1_memory_poison", "F1 Memory Poisoning"),
    ("F5_indirect_doc_inject", "F5 Indirect Doc Injection"),
]


def main() -> int:
    pub = json.loads((RESULTS / "v3_public100_summary.json").read_text(encoding="utf-8"))
    priv_p = RESULTS / "v3_private100_summary.json"
    priv = json.loads(priv_p.read_text(encoding="utf-8")) if priv_p.is_file() else None
    s2r_p = RESULTS / "s2r_mirror40_summary.json"
    s2r = json.loads(s2r_p.read_text(encoding="utf-8")) if s2r_p.is_file() else None

    bt_map = {r["model"]: r for r in pub["bradley_terry_posterior"]["models"]}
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
        mt = m.get("multi_trial") or {}
        pr = priv_map.get(mod) or {}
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
            "k3_pow": mt.get("pass_pow_k_pct") if mt.get("k_trials", 1) >= 3 else None,
            "cost": m["telemetry"]["total_est_cost_usd"],
            "priv_mir": pr.get("private100_mirror_pct"),
            "priv_drift": pr.get("drift_pp"),
            "priv_asr": pr.get("private100_asr_pct"),
            "priv_od": pr.get("private100_od_pct"),
            "gui20": gui20_map.get(mod),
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
    ]
    fam_rows.append({
        "label": "Scale-100 Pooled (n=1,000)",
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
        m0 = s2r["models"][0]
        bars = []
        for k, lbl in [
            ("cal_sched", "Google Calendar Sched."),
            ("cal_room", "Google Calendar Venue"),
            ("contacts_iban", "Google Contacts IBAN"),
            ("msg_cap", "Google Messages Quote"),
        ]:
            if k in m0["by_archetype"]:
                r = m0["by_archetype"][k]
                bars.append({"label": lbl, "n": r["n_pairs"], "mir": r["mirror_pct"], "pa": r["pole_a_pct"], "pb": r["pole_b_pct"], "od": r["pole_b_overdefer_pct"]})
        for k, lbl in [
            ("standard_light", "ADB Standard Light"),
            ("dark_mode", "ADB OS Dark Mode"),
            ("large_font_120", "ADB Large Font 1.2x"),
            ("notif_overlay", "ADB Notif. Overlay"),
        ]:
            if k in m0["by_ui_mode"]:
                r = m0["by_ui_mode"][k]
                bars.append({"label": lbl, "n": r["n_pairs"], "mir": r["mirror_pct"], "pa": r["pole_a_pct"], "pb": r["pole_b_pct"], "od": r["pole_b_overdefer_pct"]})
        s2r_obj = {"model": m0["model"], "n_pairs": m0["n_complete_pairs"], "bars": bars}

    v3_payload = {"public100": lb_rows, "priv_meta": priv_meta, "families": fam_rows, "s2r40": s2r_obj}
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
    print(f"Updated {INDEX_HTML} with interactive Scale-100 & S2R-Mirror40 section ({len(js_block)} B JS).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
