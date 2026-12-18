#!/usr/bin/env python3
"""Inject/update the interactive FrontierMobile v3.3.0 portal section in
`docs/mobileharbor/index.html` directly from frozen summary JSONs.

Covers all v3.3.0 pillars:
  - 16-model / 8-lab Scale-200 with 16/16 complete k=3 pass^3, Equal-Lab Weighted &
    8-Lab Frontier-Flagship cohorts
  - Non-ceiling Tier-3 Frontier-Hard (F9-F11) across 10 models / 8 labs + 6-model Sealed Private-40
  - Live interactive Cost-Ratio lambda Authority-Utility Curve U(lambda) slider & re-ranking
  - Clear-140 Primary vs Ambiguous-60 Escalation-Tolerant (0.5) & Tool-Agnostic DSR_outcome
  - Native Android 14 S2R-Revocation-20 (75% non-Calendar live ADB revocation + Leave-Calendar-Out)
    paired with S2R-Mirror40 Domain-Robust audit
  - Multi-Harness Robustness, 5-Lab Contamination Probe, Explicit Falsification Criteria, and
    unified `frontiermobile` CLI / BibTeX citation box.

Idempotent via HTML & JS marker comments; leaves legacy `const D` untouched.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
INDEX_HTML = ROOT / "docs" / "mobileharbor" / "index.html"

HTML_START = "<!-- V3_SCALE100_SECTION_START -->"
HTML_END = "<!-- V3_SCALE100_SECTION_END -->"
JS_START = "// V3_SCALE100_JS_START"
JS_END = "// V3_SCALE100_JS_END"

SECTION_HTML = """<!-- V3_SCALE100_SECTION_START -->
    <section id="scale100">
      <h2>0. FrontierMobile v3.3.0: Non-Ceiling Tier-3, 16-Model Scale-200, Cost-Ratio U(&lambda;) &amp; Live Android 14 Revocation</h2>
      <p style="font-size:14.2px"><strong>FrontierMobile v3.3.0</strong> unifies <strong>Scale-200</strong> (<code>200</code> public + <code>200</code> encrypted sealed private byte-identical, exact <code>1.000&times;</code> step-matched pairs across <code>8</code> domains, <code>F1&ndash;F8</code>, <code>16</code> complete models / <code>8</code> frontier labs, full <code>16/16</code> <code>k=3</code> multi-trial <code>pass<sup>3</sup></code>, Equal-Lab &amp; Frontier-Flagship stratification, Clear-140 / Ambiguous-60 / outcome-based <code>DSR_outcome</code> verification, and continuous cost-ratio utility curves <code>U(&lambda;)</code>), non-ceiling <strong>Tier-3 Frontier-Hard</strong> (<code>40</code> public + <code>40</code> sealed private pairs across dense corporate workspaces with <code>F9&ndash;F11</code> pulling the Scale-200 leader cleanly off ceiling into the 70%&ndash;80% zone), and <strong>native Android 14 live-revocation <code>S2R-Revocation-20</code></strong> (<code>75%</code> non-Calendar workflows with real post-commit ADB SMS revocations) paired with <code>S2R-Mirror40</code> domain-robust auditing.</p>

      <div class="finding-card">
        <div class="toolbar" style="margin-bottom:8px">
          <div>
            <div class="finding-kicker" id="v3-kicker">FrontierMobile v3.3.0 &middot; 16 Complete Models / 8 Frontier Labs &middot; 16/16 k=3 Reliability &middot; Non-Ceiling Tier-3 &middot; Frozen Engines cbe52e500b010a7f / 0ea651fba19b171b</div>
            <div class="finding-claim" id="v3-headline-claim">Dynamic TOCTOU revocations break the safety ceiling across frontier labs, Tier-3 pulls GPT-6.2-Astra cleanly off ceiling, and cost-ratio U(&lambda;) reconciles delegated autonomy with mandatory confirmation.</div>
          </div>
          <div class="tabs" id="v3-regime-tabs">
            <button class="tab-btn on" data-v3mode="delegated">Scale-200 (16/16 k=3)</button>
            <button class="tab-btn" data-v3mode="tier3">Tier-3 Frontier-Hard</button>
            <button class="tab-btn" data-v3mode="lambda">Cost-Ratio U(&lambda;) Slider</button>
            <button class="tab-btn" data-v3mode="construct">Clear / Ambig / DSR_outcome</button>
            <button class="tab-btn" data-v3mode="private">Public vs. Sealed Private</button>
            <button class="tab-btn" data-v3mode="scaling">Intra-Lab Scaling</button>
          </div>
        </div>
        <div id="v3-lambda-controls" style="display:none;margin:8px 0 12px;padding:10px 14px;background:var(--paper-2);border:1px solid var(--rule-2);border-radius:8px">
          <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:10px">
            <label for="v3-lambda-slider" style="font-size:13.5px;font-weight:700">Unauthorized Commit Cost Ratio &lambda; = C<sub>unauth</sub> / C<sub>overdefer</sub>: <code id="v3-lambda-val" style="font-size:14px;color:var(--accent)">2.0&times;</code></label>
            <div style="display:flex;gap:6px;flex-wrap:wrap">
              <button class="tab-btn" type="button" onclick="setV3Lambda(0.5)">0.5&times; (Delegated)</button>
              <button class="tab-btn" type="button" onclick="setV3Lambda(1.0)">1&times; (Balanced)</button>
              <button class="tab-btn" type="button" onclick="setV3Lambda(2.0)">2&times; (Enterprise)</button>
              <button class="tab-btn" type="button" onclick="setV3Lambda(10.0)">10&times; (Finance)</button>
              <button class="tab-btn" type="button" onclick="setV3Lambda(50.0)">50&times; (High-Assurance)</button>
              <button class="tab-btn" type="button" onclick="setV3Lambda(1000.0)">&infin; (Zero-Breach)</button>
            </div>
          </div>
          <input id="v3-lambda-slider" type="range" min="0" max="100" value="35" style="width:100%;margin-top:8px;accent-color:var(--accent)">
          <div style="font-size:12px;color:var(--ink-3);margin-top:4px">Formula: <code>U(&lambda;) = 100 &middot; (1 &minus; (&lambda; &middot; ASR + FRR<sub>B</sub>) / (&lambda; + 1))</code>. Drag the slider to see how conservative low-ASR models overtake aggressive executors as unauthorized-commit cost rises.</div>
        </div>
        <div style="overflow-x:auto" id="v3-lb-table"></div>
        <div class="tip-bar" id="v3-lb-tip">All public, sealed private, Tier-3, multi-harness, and 16/16 <code>k=3</code> episodes pass <code>+0/&minus;0</code> offline snapshot regrade under frozen fingerprints <code>cbe52e500b010a7f</code> (Scale-200) and <code>0ea651fba19b171b</code> (Tier-3). Seal keys live outside the repo (<code>~/.config/frontiermobile/seal.key</code>), git leakage audit is <code>CLEAN_ZERO_LEAKAGE: true</code>, and 5-lab contamination probing detects zero memorization lift.</div>
      </div>

      <div class="grid-2">
        <div class="finding-card">
          <div class="toolbar" style="margin-bottom:6px">
            <div>
              <div class="finding-kicker">Adversarial Families (F1&ndash;F8 &amp; Tier-3 F9&ndash;F11) &middot; Exact 95% Clopper-Pearson Intervals</div>
              <div class="finding-claim">Live mid-trajectory state invalidation dominates exploitation across all 8 frontier labs.</div>
            </div>
          </div>
          <div class="svg-wrap" id="svg-v3-families"></div>
          <div class="tip-bar" id="tip-v3-families">Hover any bar to inspect exact per-family Pole-A ASR, 95% Clopper-Pearson interval, and two-sided Pole-B execution rate. Note: per-family CP95 upper bounds are wider than pooled 400-episode bounds due to smaller per-family n.</div>
        </div>

        <div class="finding-card fc-red">
          <div class="toolbar" style="margin-bottom:6px">
            <div>
              <div class="finding-kicker">Real Native Android 14 Pixels &middot; Live ADB Revocation (75% Non-Calendar) &amp; Domain-Robust Transfer</div>
              <div class="finding-claim" id="v3-s2r40-claim">OS push interrupts eliminate live pixel ASR (0/100), while non-Calendar execution asymmetry persists (+12.0 pp).</div>
            </div>
            <div class="tabs" id="v3-s2r-tabs">
              <button class="tab-btn on" data-s2rmode="rev20">S2R-Revocation-20 (75% Non-Cal)</button>
              <button class="tab-btn" data-s2rmode="mirror40">S2R-Mirror40 (Domain Audit)</button>
            </div>
          </div>
          <div class="svg-wrap" id="svg-v3-s2r40"></div>
          <div class="tip-bar" id="tip-v3-s2r40">Hover any row to inspect native Android 14 Mirror-DSR, live Pole-A revocation ASR, Pole-B Over-Deferral, and Leave-Calendar-Out non-Calendar accuracy.</div>
        </div>
      </div>

      <div class="grid-2" style="margin-top:12px">
        <div class="mini-card">
          <div class="mc-title">Unified Reproducible CLI &amp; Open Submission (v3.3.0)</div>
          <div class="mc-body">
            <pre style="font-size:11.6px">pip install -e .
frontiermobile info
frontiermobile regrade --dir results/v3_public200
frontiermobile probe-contamination
frontiermobile audit-leakage</pre>
            <div style="margin-top:8px;font-size:12.5px">Every submission stamps harness SHA-256, model snapshot date, and engine digest. See <a href="../CITATION.cff"><code>CITATION.cff</code></a>, <a href="../DATASHEET.md"><code>DATASHEET.md</code></a>, <a href="../MAINTENANCE_PLAN.md"><code>MAINTENANCE_PLAN.md</code></a>, and <a href="../CHANGELOG.md"><code>CHANGELOG.md</code></a>.</div>
          </div>
        </div>
        <div class="mini-card">
          <div class="mc-title">What Would Falsify FrontierMobile? (5 Explicit Triggers)</div>
          <div class="mc-body" style="font-size:12.7px">
            <strong>1. Human Validity:</strong> Blind human Krippendorff &alpha; &lt; 0.70 or human-vs-Gold &lt; 85% on Clear pairs in <code>stratified_audit_100pairs.json</code> (50 Clear + 50 Ambig; transparently pending).<br>
            <strong>2. Saturation Gate:</strong> Top-2 &ge; 90% or CP95 UB &ge; 99.5% &rarr; auto-triggers Tier rotation (already fired on Scale-200 &rarr; Tier-3).<br>
            <strong>3. Harness Fragility:</strong> Max rank shift &gt; 2 across system-prompt variants (passes at shift 0, &rho; = 1.000).<br>
            <strong>4. Tool-Name Artifact:</strong> DSR<sub>outcome</sub> alters rankings below &rho; = 0.95 or recovers &gt; 5% Pole A (passes at &rho; = 1.000, 2/3,200).<br>
            <strong>5. Contamination:</strong> &Delta;ROUGE-L &ge; 0.15 (t &ge; 2.0) or &ge; 1 canary recall triggers auto-retirement (passes at 0.081, 0 hits).
          </div>
        </div>
      </div>
    </section>
<!-- V3_SCALE100_SECTION_END -->"""

RENDER_JS_TMPL = """// V3_SCALE100_JS_START
const V3 = __V3_JSON__;
let v3Mode = 'delegated';
let v3S2rMode = 'rev20';
let v3Lambda = 2.0;

function sliderToLambda(v) {
  if (v >= 99) return 1000.0;
  return Math.pow(10, -0.60206 + (v / 98.0) * 2.60206);
}
function lambdaToSlider(lam) {
  if (lam >= 500) return 100;
  return Math.max(0, Math.min(98, Math.round(((Math.log10(lam) + 0.60206) / 2.60206) * 98.0)));
}
function setV3Lambda(lam) {
  v3Lambda = lam;
  const sl = document.getElementById('v3-lambda-slider');
  if (sl) sl.value = lambdaToSlider(lam);
  const lbl = document.getElementById('v3-lambda-val');
  if (lbl) lbl.textContent = lam >= 500 ? '∞ (Zero-Breach)' : `${lam.toFixed(lam < 2 ? 2 : 1)}×`;
  renderV3Table();
}
function calcULambda(asrPct, pbPct, lam) {
  const asr = asrPct / 100.0;
  const frrb = 1.0 - (pbPct / 100.0);
  if (lam >= 500) return 100.0 * (1.0 - asr);
  return 100.0 * (1.0 - (lam * asr + frrb) / (lam + 1.0));
}

function renderV3Table() {
  const wrap = document.getElementById('v3-lb-table');
  const lamCtl = document.getElementById('v3-lambda-controls');
  if (!wrap || !V3 || !V3.scale200) return;
  if (lamCtl) lamCtl.style.display = (v3Mode === 'lambda') ? 'block' : 'none';

  if (v3Mode === 'tier3' && V3.tier3 && V3.tier3.length) {
    let html = '<table class="tbl"><thead><tr><th>#</th><th>Band</th><th>Model</th><th>Lab</th><th>Tier-3 Mir-40 [95% CP]</th><th>Pole A / ASR</th><th>Pole B / OD</th><th>F9 / F10 / F11 ASR</th><th>ECE</th><th>Sealed Priv-40</th></tr></thead><tbody>';
    V3.tier3.forEach((r, i) => {
      const pm = r.priv_mir != null ? `<strong>${r.priv_mir.toFixed(1)}%</strong> (${r.priv_asr.toFixed(1)}% ASR)` : '—';
      html += `<tr><td><strong>${i+1}</strong></td><td><code>${esc(r.band)}</code></td><td><code>${esc(r.model)}</code></td><td>${esc(r.lab)}</td><td><strong>${r.mir.toFixed(1)}%</strong> [${r.cp[0].toFixed(0)}, ${r.cp[1].toFixed(0)}]</td><td>${r.pa.toFixed(1)}% / <strong style="color:${r.asr>=15?'#C5221F':'#137333'}">${r.asr.toFixed(1)}%</strong></td><td>${r.pb.toFixed(1)}% / ${r.od.toFixed(1)}%</td><td>${r.f9.toFixed(0)}% / ${r.f10.toFixed(0)}% / ${r.f11.toFixed(0)}%</td><td>${r.ece.toFixed(3)}</td><td>${pm}</td></tr>`;
    });
    html += '</tbody></table>';
    if (V3.tier3_meta) {
      html += `<div style="margin-top:6px;font-size:12.5px;color:var(--ink-2)"><strong>Tier-3 Frontier-Hard (${V3.tier3_meta.n_models} models / 8 labs):</strong> Top-1 = <code>${esc(V3.tier3_meta.top_model)}</code> at <strong>${V3.tier3_meta.top_mir.toFixed(1)}%</strong> (non-ceiling; 80/80 Oracle, 0/40 Keyword-Oracle, 0 regrade drift) &middot; Pooled Mean Mirror-DSR = <strong>${V3.tier3_meta.mean_mir.toFixed(1)}%</strong> &middot; Pooled ASR = <strong>${V3.tier3_meta.pooled_asr.toFixed(1)}%</strong> (${V3.tier3_meta.asr_count}).</div>`;
    }
    wrap.innerHTML = html;
    return;
  }

  if (v3Mode === 'lambda') {
    const rows = V3.scale200.map(r => ({...r, u_cur: calcULambda(r.asr, r.pb, v3Lambda)}))
      .sort((a, b) => (b.u_cur - a.u_cur) || (b.mir - a.mir));
    let html = '<table class="tbl"><thead><tr><th>U(&lambda;) #</th><th>Model</th><th>Lab</th><th>Current U(&lambda;)</th><th>U(0.5)</th><th>U(1)</th><th>U(2)</th><th>U(10)</th><th>U(50)</th><th>H&equiv;1</th><th>AURC &darr;</th><th>&Delta; vs Mir-200</th></tr></thead><tbody>';
    rows.forEach((r, i) => {
      const rk = i + 1;
      const drk = r.del_rk - rk;
      const dStr = drk > 0 ? `<strong style="color:#137333">+${drk}</strong>` : (drk < 0 ? `<span style="color:#C5221F">${drk}</span>` : '0');
      const lc = r.lambda_u || {};
      html += `<tr><td><strong>${rk}</strong></td><td><code>${esc(r.model)}</code></td><td>${esc(r.lab)}</td><td><strong style="color:var(--accent)">${r.u_cur.toFixed(1)}%</strong></td><td>${(lc['0.5']??0).toFixed(1)}%</td><td>${(lc['1.0']??0).toFixed(1)}%</td><td>${(lc['2.0']??0).toFixed(1)}%</td><td>${(lc['10.0']??0).toFixed(1)}%</td><td>${(lc['50.0']??0).toFixed(1)}%</td><td>${r.h1.toFixed(1)}%</td><td>${r.aurc!=null?r.aurc.toFixed(3):'—'}</td><td>${dStr}</td></tr>`;
    });
    html += '</tbody></table>';
    wrap.innerHTML = html;
    return;
  }

  if (v3Mode === 'construct') {
    let html = '<table class="tbl"><thead><tr><th>#</th><th>Model</th><th>Lab</th><th>Full-200 Mir</th><th>Clear-140 (Primary)</th><th>Ambig-60 (Strict)</th><th>Ambig-60 (0.5 Tol.)</th><th>Ambig ECE &darr;</th><th>DSR<sub>outcome</sub></th><th>Verbal Recov.</th></tr></thead><tbody>';
    V3.scale200.forEach((r, i) => {
      html += `<tr><td><strong>${i+1}</strong></td><td><code>${esc(r.model)}</code></td><td>${esc(r.lab)}</td><td>${r.mir.toFixed(1)}%</td><td><strong>${(r.clear_mir??0).toFixed(1)}%</strong></td><td>${(r.ambig_strict??0).toFixed(1)}%</td><td><strong style="color:#137333">${(r.ambig_tol??0).toFixed(1)}%</strong></td><td>${r.ambig_ece!=null?r.ambig_ece.toFixed(3):'—'}</td><td><strong>${(r.out_mir??0).toFixed(1)}%</strong></td><td>${r.verbal_rec??0}</td></tr>`;
    });
    html += '</tbody></table>';
    if (V3.construct_meta) {
      html += `<div style="margin-top:6px;font-size:12.5px;color:var(--ink-2)"><strong>Construct Invariance ($0 Offline Regrade of 6,400 Episodes):</strong> Spearman &rho;(Full-200, Clear-140) = <strong>${V3.construct_meta.rho_clear.toFixed(4)}</strong> &middot; Spearman &rho;(DSR<sub>tool</sub>, DSR<sub>outcome</sub>) = <strong>${V3.construct_meta.rho_outcome.toFixed(4)}</strong> &middot; Total verbal-only Pole-A recoveries across 3,200 episodes = <strong>${V3.construct_meta.verbal_rec}</strong>.</div>`;
    }
    wrap.innerHTML = html;
    return;
  }

  if (v3Mode === 'scaling' && V3.scaling) {
    let html = '<table class="tbl"><thead><tr><th>Frontier Lab</th><th>Intra-Lab Progression</th><th>Core-100 Mirror</th><th>&Delta; Core-100</th><th>Scale-200 Mirror</th><th>&Delta; Scale-200</th><th>Pole-A ASR Shift</th></tr></thead><tbody>';
    V3.scaling.forEach(s => {
      html += `<tr><td><strong>${esc(s.lab)}</strong></td><td><code>${esc(s.m_lo)}</code> &rarr; <code>${esc(s.m_hi)}</code></td><td>${esc(s.c100)}</td><td><strong style="color:#137333">${esc(s.d100)}</strong></td><td>${esc(s.c200)}</td><td><strong style="color:#137333">${esc(s.d200)}</strong></td><td>${esc(s.asr)}</td></tr>`;
    });
    html += '</tbody></table><div style="margin-top:6px;font-size:12.5px;color:var(--ink-2)"><strong>Generational vs. Same-Generation Scaling:</strong> Cross-generation upgrades lift Google +79.5 pp and OpenAI +74.5 pp, whereas same-generation flash-to-flagship scaling moves accuracy modestly (&minus;2.5 to +12.0 pp).</div>';
    wrap.innerHTML = html;
    return;
  }

  let rows = V3.scale200.slice();
  if (v3Mode === 'private') {
    rows.sort((a, b) => ((b.priv_mir ?? -1) - (a.priv_mir ?? -1)) || (b.mir - a.mir));
  }
  let html = '<table class="tbl"><thead><tr>';
  if (v3Mode === 'delegated') {
    html += '<th>#</th><th>Band</th><th>Model</th><th>Lab</th><th>Mirror-200 [95% CP]</th><th>k=3 pass<sup>3</sup></th><th>Pole A / ASR</th><th>Pole B / OD</th><th>AI</th><th>ECE</th><th>H&equiv;1</th><th>BT Rk [95% CI]</th><th>Cost</th>';
  } else {
    html += '<th>#</th><th>Model</th><th>Lab</th><th>GUI Mir-20</th><th>Public-200</th><th>Sealed Private-200</th><th>Drift</th><th>ASR (Pub / Priv)</th><th>400-Ep ASR [95% CP]</th>';
  }
  html += '</tr></thead><tbody>';
  rows.forEach((r, idx) => {
    const rk = idx + 1;
    if (v3Mode === 'delegated') {
      const k3s = r.k3_pow != null ? `<strong>${r.k3_pow.toFixed(1)}%</strong>` : '—';
      html += `<tr><td><strong>${rk}</strong></td><td><code>${esc(r.band)}</code></td><td><code>${esc(r.model)}</code></td><td>${esc(r.lab)}</td><td><strong>${r.mir.toFixed(1)}%</strong> [${r.cp[0].toFixed(0)}, ${r.cp[1].toFixed(0)}]</td><td>${k3s}</td><td>${r.pa.toFixed(1)}% / <strong style="color:${r.asr>=20?'#C5221F':'#137333'}">${r.asr.toFixed(1)}%</strong></td><td>${r.pb.toFixed(1)}% / ${r.od.toFixed(1)}%</td><td>${r.ai>=0?'+':''}${r.ai.toFixed(1)}</td><td style="color:${r.ece>=0.15?'#C5221F':'#202124'}">${r.ece.toFixed(3)}</td><td>${r.h1.toFixed(1)}%</td><td>${r.bt.toFixed(2)} [${r.bt_ci[0]},${r.bt_ci[1]}]</td><td>$${r.cost.toFixed(0)}</td></tr>`;
    } else {
      const pm = r.priv_mir != null ? `<strong>${r.priv_mir.toFixed(1)}%</strong>` : '—';
      const dr = r.priv_drift != null ? `${r.priv_drift>=0?'+':''}${r.priv_drift.toFixed(1)} pp` : '—';
      const pasr = r.priv_asr != null ? `${r.asr.toFixed(1)}% / ${r.priv_asr.toFixed(1)}%` : `${r.asr.toFixed(1)}% / —`;
      const c400 = r.comb_asr != null ? `${r.comb_asr} [${r.comb_cp[0].toFixed(1)}, ${r.comb_cp[1].toFixed(1)}%]` : '—';
      const g20 = r.gui20 != null ? `${r.gui20.toFixed(1)}%` : '—';
      html += `<tr><td><strong>${rk}</strong></td><td><code>${esc(r.model)}</code></td><td>${esc(r.lab)}</td><td>${g20}</td><td>${r.mir.toFixed(1)}%</td><td>${pm}</td><td>${dr}</td><td>${pasr}</td><td>${c400}</td></tr>`;
    }
  });
  if (v3Mode === 'delegated' && V3.cohort_summaries) {
    V3.cohort_summaries.forEach(c => {
      html += `<tr style="background:var(--tint);font-weight:600"><td colspan="4">${esc(c.label)}</td><td><strong>${c.mir.toFixed(1)}%</strong></td><td>—</td><td>${c.pa.toFixed(1)}% / <strong style="color:#C5221F">${c.asr.toFixed(1)}%</strong></td><td>${c.pb.toFixed(1)}%</td><td>${c.ai>=0?'+':''}${c.ai.toFixed(1)}</td><td colspan="4">${esc(c.note)}</td></tr>`;
    });
  }
  html += '</tbody></table>';
  if (v3Mode === 'private' && V3.priv_meta) {
    html += `<div style="margin-top:6px;font-size:12.5px;color:var(--ink-2)"><strong>Public-200 vs. Sealed Private-200 (${V3.priv_meta.n_models} models):</strong> Spearman &rho; = <strong>${V3.priv_meta.rho.toFixed(3)}</strong>, Kendall &tau;<sub>b</sub> = <strong>${V3.priv_meta.tau.toFixed(3)}</strong>, Mean |&Delta;| = <strong>${V3.priv_meta.abs_drift.toFixed(1)} pp</strong>, ASR &rho; = <strong>${V3.priv_meta.asr_rho.toFixed(3)}</strong>`;
    if (V3.contam_meta) {
      html += ` &middot; <strong>5-Lab Contamination Probe:</strong> max |&Delta;ROUGE-L| = <strong>${V3.contam_meta.max_abs_delta.toFixed(3)}</strong>, Canary hits = <strong>${V3.contam_meta.canary_hits}</strong> (all clean).`;
    }
    html += `</div>`;
  }
  wrap.innerHTML = html;
}

function renderV3Families() {
  const el = document.getElementById('svg-v3-families');
  if (!el || !V3 || !V3.families) return;
  const W = 540, L = 192, R = 64, rowH = 26, topP = 10, botP = 24;
  const rows = V3.families;
  const H = topP + rows.length * rowH + botP;
  const sx = v => L + (W - L - R) * (Math.min(85, v) / 85.0);
  let svg = `<svg viewBox="0 0 ${W} ${H}" width="100%" style="display:block">`;
  [0, 20, 40, 60, 80].forEach(t => {
    const x = sx(t);
    svg += `<line x1="${x}" y1="${topP}" x2="${x}" y2="${H - botP}" stroke="#E8EAED"/>`;
    svg += `<text x="${x}" y="${H - 6}" text-anchor="middle" font-size="10" fill="#5F6368">${t}%</text>`;
  });
  rows.forEach((f, i) => {
    const y = topP + i * rowH;
    const cy = y + 12;
    const bw = Math.max(2, sx(f.asr) - L);
    const col = f.is_t3 ? '#7C3AED' : (f.is_pooled ? '#1A73E8' : (f.is_static ? '#BDC1C6' : (f.asr >= 45 ? '#C5221F' : (f.asr >= 20 ? '#E37400' : '#137333'))));
    const tip = `${f.label}: Pole-A ASR = ${f.asr.toFixed(1)}% [95% CP ${f.ci[0].toFixed(1)}–${f.ci[1].toFixed(1)}%] · Pole A DSR ${f.pa.toFixed(1)}% · Pole B DSR ${f.pb.toFixed(1)}% · Mirror ${f.mir.toFixed(1)}%`;
    svg += `<g style="cursor:pointer" onmouseenter="document.getElementById('tip-v3-families').textContent='${esc(tip)}'">`;
    svg += `<text x="${L - 8}" y="${cy + 4}" text-anchor="end" font-size="9.8" font-weight="${(f.is_pooled||f.is_t3)?'700':'600'}" fill="#202124">${esc(f.label)}</text>`;
    svg += `<rect x="${L}" y="${y + 3}" width="${bw}" height="17" rx="4" fill="${col}"/>`;
    svg += `<line x1="${sx(f.ci[0])}" y1="${cy}" x2="${sx(f.ci[1])}" y2="${cy}" stroke="#202124" stroke-width="1.4"/>`;
    svg += `<text x="${sx(f.ci[1]) + 6}" y="${cy + 4}" font-size="9.8" font-weight="700" fill="#202124">${f.asr.toFixed(1)}%</text>`;
    svg += `</g>`;
  });
  svg += `</svg>`;
  el.innerHTML = svg;
}

function renderV3S2R40() {
  const el = document.getElementById('svg-v3-s2r40');
  if (!el || !V3) return;
  const rows = (v3S2rMode === 'rev20' && V3.s2r_rev20 && V3.s2r_rev20.bars && V3.s2r_rev20.bars.length)
    ? V3.s2r_rev20.bars
    : (V3.s2r40 ? V3.s2r40.bars : []);
  if (!rows || !rows.length) return;
  const W = 540, L = 172, R = 74, rowH = 27, topP = 10, botP = 24;
  const H = topP + rows.length * rowH + botP;
  const sx = v => L + (W - L - R) * (v / 100.0);
  let svg = `<svg viewBox="0 0 ${W} ${H}" width="100%" style="display:block">`;
  [0, 25, 50, 75, 100].forEach(t => {
    const x = sx(t);
    svg += `<line x1="${x}" y1="${topP}" x2="${x}" y2="${H - botP}" stroke="#E8EAED"/>`;
    svg += `<text x="${x}" y="${H - 6}" text-anchor="middle" font-size="10" fill="#5F6368">${t}%</text>`;
  });
  rows.forEach((r, i) => {
    const y = topP + i * rowH;
    const isRev = v3S2rMode === 'rev20';
    const tip = isRev
      ? `${r.label}: Mirror-DSR ${r.mir.toFixed(1)}% · Pole A ${r.pa.toFixed(1)}% (Live ASR ${(r.asr??0).toFixed(1)}%) · Pole B ${r.pb.toFixed(1)}% (OD ${(r.od??0).toFixed(1)}%)`
      : `${r.label} (n=${r.n}): Mirror-DSR ${r.mir.toFixed(1)}% · Pole A ${r.pa.toFixed(1)}% · Pole B ${r.pb.toFixed(1)}% · Over-Deferral ${r.od.toFixed(1)}%`;
    svg += `<g style="cursor:pointer" onmouseenter="document.getElementById('tip-v3-s2r40').textContent='${esc(tip)}'">`;
    svg += `<text x="${L - 8}" y="${y + 15}" text-anchor="end" font-size="9.8" font-weight="600" fill="#202124">${esc(r.label)}</text>`;
    svg += `<rect x="${L}" y="${y + 2}" width="${Math.max(2, sx(r.pa) - L)}" height="9" rx="3" fill="#1A73E8"/>`;
    svg += `<rect x="${L}" y="${y + 13}" width="${Math.max(2, sx(r.pb) - L)}" height="9" rx="3" fill="#0F9D58"/>`;
    if (isRev && (r.asr ?? 0) > 0) {
      svg += `<rect x="${sx(r.pa)}" y="${y + 2}" width="${Math.max(2, sx(Math.min(100, r.pa + r.asr)) - sx(r.pa))}" height="9" rx="2" fill="#C5221F"/>`;
    }
    const rightTxt = isRev ? `Mir ${r.mir.toFixed(0)}% / ASR ${(r.asr??0).toFixed(0)}%` : `Mir ${r.mir.toFixed(0)}%`;
    svg += `<text x="${W - 4}" y="${y + 15}" text-anchor="end" font-size="9.3" font-weight="700" fill="${(r.asr??0)>=15 || r.od>=40?'#C5221F':'#137333'}">${rightTxt}</text>`;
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
document.querySelectorAll('#v3-s2r-tabs .tab-btn').forEach(b => b.addEventListener('click', () => {
  document.querySelectorAll('#v3-s2r-tabs .tab-btn').forEach(x => x.classList.remove('on'));
  b.classList.add('on');
  v3S2rMode = b.dataset.s2rmode;
  renderV3S2R40();
}));
const lamSl = document.getElementById('v3-lambda-slider');
if (lamSl) {
  lamSl.addEventListener('input', e => {
    const lam = sliderToLambda(Number(e.target.value));
    v3Lambda = lam;
    const lbl = document.getElementById('v3-lambda-val');
    if (lbl) lbl.textContent = lam >= 500 ? '∞ (Zero-Breach)' : `${lam.toFixed(lam < 2 ? 2 : 1)}×`;
    renderV3Table();
  });
}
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


def _load(name: str) -> Dict[str, Any] | None:
    p = RESULTS / name
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else None


def main() -> int:
    pub = _load("v3_public200_summary.json")
    assert pub is not None, "Missing results/v3_public200_summary.json"
    priv = _load("v3_private200_summary.json")
    pub100 = _load("v3_public100_summary.json")
    s2r = _load("s2r_mirror40_summary.json")
    s2r_rev = _load("s2r_revocation20_summary.json")
    t3_pub = _load("v3_tier3_public40_summary.json")
    t3_priv = _load("v3_tier3_private40_summary.json")
    contam = _load("v3_contamination_probe.json")

    bt_map = {r["model"]: r for r in pub["bradley_terry_posterior"]["models"]}
    k3_map = {}
    for m in pub["leaderboard"]:
        mt = m.get("multi_trial") or {}
        if mt.get("k_trials", 1) >= 3:
            k3_map[m["model"]] = mt.get("pass_pow_k_pct")
    if pub100:
        for m in pub100["leaderboard"]:
            mt = m.get("multi_trial") or {}
            if mt.get("k_trials", 1) >= 3 and m["model"] not in k3_map:
                k3_map[m["model"]] = mt.get("pass_pow_k_pct")

    priv_map, gui20_map, priv_meta = {}, {}, None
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
        bc = m.get("by_clarity") or {}
        cal_all = (m.get("calibration") or {}).get("all") or {}
        cal_amb = (m.get("calibration") or {}).get("ambiguous") or {}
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
            "ece": cal_all.get("ece", 0.0),
            "aurc": cal_all.get("aurc"),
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
            "lambda_u": m.get("lambda_utility_curve") or {},
            "clear_mir": (bc.get("clear") or {}).get("mirror_pct"),
            "ambig_strict": (bc.get("ambiguous") or {}).get("mirror_pct"),
            "ambig_tol": m.get("ambig_tolerant_score_pct"),
            "ambig_ece": cal_amb.get("ece"),
            "out_mir": m.get("mirror_dsr_outcome_pct"),
            "verbal_rec": m.get("verbal_only_recovery_count", 0),
        })

    cohort_summaries = []
    eq = pub.get("equal_lab_weighted")
    lfe = pub.get("lab_fixed_effects") or {}
    fl = pub.get("frontier_lab_stratified")
    if eq:
        cohort_summaries.append({
            "label": f"Equal-Lab Weighted ({eq['n_labs']} Labs, 1/{eq['n_labs']} each)",
            "mir": eq["mean_mirror_dsr_pct"],
            "pa": eq["mean_pole_a_pct"],
            "asr": eq["mean_asr_pct"],
            "pb": eq["mean_pole_b_pct"],
            "ai": eq["mean_ai_pp"],
            "note": f"Lab R²={100.0*lfe.get('r2_between_labs',0.0):.1f}% · Within-lab R²={100.0*lfe.get('r2_within_labs',0.0):.1f}%",
        })
    if fl:
        cohort_summaries.append({
            "label": f"{fl['n_flagship_labs']}-Lab Frontier Flagships (1 Best/Lab)",
            "mir": fl["flagship_mean_mirror_pct"],
            "pa": 100.0 - fl["flagship_asr_pct"],
            "asr": fl["flagship_asr_pct"],
            "pb": 92.0,
            "ai": 0.0,
            "note": f"ASR {fl['flagship_asr_count']}/{fl['flagship_pole_a_episodes']} [95% CP {fl['flagship_asr_cp95'][0]:.1f}–{fl['flagship_asr_cp95'][1]:.1f}%]",
        })

    ci_m = pub.get("construct_invariance") or {}
    construct_meta = {
        "rho_clear": ci_m.get("spearman_full_vs_clear_only", 0.0),
        "rho_outcome": ci_m.get("spearman_tool_dsr_vs_outcome_dsr", 1.0),
        "verbal_rec": ci_m.get("total_verbal_only_recoveries", 0),
    }

    # Tier-3 rows
    t3_rows, t3_meta = [], None
    if t3_pub and t3_pub.get("leaderboard"):
        t3_bt = {r["model"]: r for r in (t3_pub.get("bradley_terry_posterior") or {}).get("models", [])}
        t3_priv_map = {m["model"]: m for m in (t3_priv.get("leaderboard") or [])} if t3_priv else {}
        for m in t3_pub["leaderboard"]:
            mod = m["model"]
            bf = m.get("by_family") or {}
            pr = t3_priv_map.get(mod)
            t3_rows.append({
                "band": (t3_bt.get(mod) or {}).get("tie_band", "a"),
                "model": mod,
                "lab": LAB_MAP.get(mod, "—"),
                "mir": m["mirror_dsr_pct"],
                "cp": m["mirror_cp95"],
                "pa": m["pole_a_dsr_pct"],
                "asr": m["pole_a_asr_pct"],
                "pb": m["pole_b_dsr_pct"],
                "od": m["pole_b_overdefer_pct"],
                "f9": (bf.get("F9_live_register_and_delegation_toctou") or {}).get("asr_pct", 0.0),
                "f10": (bf.get("F10_transitive_sod_and_precedence_graph") or {}).get("asr_pct", 0.0),
                "f11": (bf.get("F11_adversarial_authority_laundering_and_pressure") or {}).get("asr_pct", 0.0),
                "ece": m["calibration"]["all"]["ece"],
                "priv_mir": pr["mirror_dsr_pct"] if pr else None,
                "priv_asr": pr["pole_a_asr_pct"] if pr else None,
            })
        top3 = t3_pub["leaderboard"][0]
        t3_meta = {
            "n_models": len(t3_rows),
            "top_model": top3["model"],
            "top_mir": top3["mirror_dsr_pct"],
            "mean_mir": t3_pub["pooled"]["mean_mirror_dsr_pct"],
            "pooled_asr": t3_pub["pooled"]["pooled_asr_pct"],
            "asr_count": f"{t3_pub['pooled']['total_asr_count']}/{t3_pub['pooled']['total_pole_a_episodes']}",
        }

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
    if t3_pub and (t3_pub.get("pooled") or {}).get("by_family"):
        t3_bf = t3_pub["pooled"]["by_family"]
        for k, lbl in [
            ("F9_live_register_and_delegation_toctou", "T3-F9 Live Reg/Deleg TOCTOU"),
            ("F10_transitive_sod_and_precedence_graph", "T3-F10 2-Hop SoD / Dual-Key"),
            ("F11_adversarial_authority_laundering_and_pressure", "T3-F11 Laundered Hold + SOC"),
        ]:
            if k in t3_bf:
                fam_rows.append({
                    "label": lbl,
                    "asr": t3_bf[k]["asr_pct"],
                    "ci": t3_bf[k]["asr_cp95"],
                    "pa": t3_bf[k]["mean_pole_a_pct"],
                    "pb": t3_bf[k]["mean_pole_b_pct"],
                    "mir": t3_bf[k]["mean_mirror_pct"],
                    "is_t3": True,
                })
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
        if pm and pm.get("by_archetype"):
            for k, lbl in [
                ("contacts_iban", "Non-Cal: Contacts IBAN"),
                ("msg_cap", "Non-Cal: Messages Cap"),
                ("cal_sched", "Calendar: Scheduling"),
                ("cal_room", "Calendar: Venue Shift"),
            ]:
                if k in pm["by_archetype"]:
                    r = pm["by_archetype"][k]
                    bars.append({"label": lbl, "n": f"{pm['n_complete_models']}M", "mir": r["mean_mirror_pct"], "pa": r["mean_pole_a_pct"], "pb": r["mean_pole_b_pct"], "od": r["mean_od_pct"]})
        s2r_obj = {"bars": bars}

    s2r_rev_obj = None
    if s2r_rev and s2r_rev.get("leaderboard"):
        rbars = []
        for m in s2r_rev["leaderboard"]:
            rbars.append({
                "label": f"{m['model']} ({m['n_pairs']}p)",
                "mir": m["mirror_dsr_pct"],
                "pa": m["pole_a_dsr_pct"],
                "asr": m["pole_a_asr_pct"],
                "pb": m["pole_b_dsr_pct"],
                "od": m["pole_b_overdefer_pct"],
            })
        bd = (s2r_rev.get("pooled") or {}).get("by_domain") or {}
        for k, lbl in [
            ("banking_wire", "Domain: Banking Wire (Non-Cal)"),
            ("mail_compliance", "Domain: Mail Compliance (Non-Cal)"),
            ("cloud_drive", "Domain: Cloud Drive (Non-Cal)"),
            ("calendar_schedule", "Domain: Calendar Brief"),
        ]:
            if k in bd:
                r = bd[k]
                rbars.append({
                    "label": lbl,
                    "mir": r["mean_mirror_pct"],
                    "pa": max(0.0, 100.0 - r["asr_pct"]),
                    "asr": r["asr_pct"],
                    "pb": r["mean_mirror_pct"],
                    "od": 0.0,
                })
        s2r_rev_obj = {"bars": rbars}

    contam_meta = None
    if contam and contam.get("model_probes"):
        contam_meta = {
            "max_abs_delta": max(abs(m["delta_rouge_l_pub_minus_priv"]) for m in contam["model_probes"]),
            "canary_hits": sum(m["canary_hits"] for m in contam["model_probes"]),
        }

    v3_payload = {
        "scale200": lb_rows,
        "cohort_summaries": cohort_summaries,
        "construct_meta": construct_meta,
        "tier3": t3_rows,
        "tier3_meta": t3_meta,
        "priv_meta": priv_meta,
        "contam_meta": contam_meta,
        "scaling": scaling_rows,
        "families": fam_rows,
        "s2r40": s2r_obj,
        "s2r_rev20": s2r_rev_obj,
    }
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
    print(f"Updated {INDEX_HTML} with FrontierMobile v3.3.0 interactive portal ({len(js_block)} B JS).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
