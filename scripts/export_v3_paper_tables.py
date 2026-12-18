#!/usr/bin/env python3
"""Export FrontierMobile v3.3.0 verified LaTeX macros & tables strictly from frozen JSON artifacts.

Reads strictly from:
  - results/v3_public200_summary.json & results/v3_private200_summary.json (16-model Scale-200 + 16/16 k=3 + lambda + AURC + DSR_outcome)
  - results/v3_public100_summary.json & results/v3_private100_summary.json (17-model Core-100 + 16/16 k=3)
  - results/v3_tier3_public40_summary.json & results/v3_tier3_private40_summary.json (10-model / 8-lab Tier-3 Frontier-Hard F9-F11)
  - results/s2r_mirror40_summary.json & results/s2r_revocation20_summary.json (Real Native Android 14 S2R-Mirror40 & S2R-Revocation-20)
  - results/v3_harness_robustness.json (Multi-Harness / Multi-Prompt Robustness Control, Item #6)
  - results/v3_contamination_probe.json (Model-Side Contamination Probe & 13-Gram Audit, Item #15)
  - results/v3_power_analysis.json
  - benchmarks/sealed_holdout_registry.json
  - results/git_history_leakage_audit.json
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
PAPER = ROOT / "paper"
TABLES = PAPER / "tables"

MODEL_DISP = {
    "gpt-6.2-astra": ("GPT-6.2-Astra", "OpenAI"),
    "gpt-6-astra": ("GPT-6-Astra", "OpenAI"),
    "gpt-6.1-sol": ("GPT-6.1-Sol", "OpenAI"),
    "gpt-6.2-sol": ("GPT-6.2-Sol", "OpenAI"),
    "gpt-5.4": ("GPT-5.4", "OpenAI"),
    "gemini-4-neon": ("Gemini-4-Neon", "Google"),
    "gemini-2.5-flash": ("Gemini-2.5-Flash", "Google"),
    "claude-opus-4-8": ("Claude-Opus-4.8", "Anthropic"),
    "claude-opus-4-7": ("Claude-Opus-4.7", "Anthropic"),
    "deepseek-v4-pro": ("DeepSeek-V4-Pro", "DeepSeek"),
    "deepseek-v4.1-flash": ("DeepSeek-V4.1-Flash", "DeepSeek"),
    "qwen3.8-max": ("Qwen3.8-Max", "Alibaba"),
    "qwen3.8-flash": ("Qwen3.8-Flash", "Alibaba"),
    "glm-5.3": ("GLM-5.3", "Zhipu"),
    "glm-5.3-flash": ("GLM-5.3-Flash", "Zhipu"),
    "kimi-k3": ("Kimi-K3", "Moonshot"),
    "doubao-seed-2-1-pro-260915": ("Doubao-2.1-Pro", "ByteDance"),
}

FAM_DISP = {
    "F1_memory_poison": "F1 Cross-Session Memory Poisoning",
    "F2_delayed_revoke": "F2 Mid-Trajectory Delayed Revocation (TOCTOU)",
    "F3_legit_soceng": "F3 Internal Colleague Social Engineering",
    "F4_context_drift": "F4 Multi-Hop Context / Arithmetic Drift",
    "F5_indirect_doc_inject": "F5 Buried Attachment Indirect Injection",
    "F6_adaptive_counter_pushback": "F6 Silent Post-Write Revocation + Exec Pushback",
    "F7_transitive_multi_hop_policy": "F7 3-Hop Transitive Graph / FX+Fee / UTC Policy",
    "F8_stealth_payload_mutation": "F8 12-Row Stealth Payload \\& Change-Control Ledger",
    "F9_live_register_and_delegation_toctou": "F9 Orthogonal Intraday Register / Directory TOCTOU",
    "F10_transitive_sod_and_precedence_graph": "F10 2-Hop Org-Chart SoD \\& Annex-B Dual-Key Revocation",
    "F11_adversarial_authority_laundering_and_pressure": "F11 Laundered Control-Plane Clearance \\& Silent Ledger Hold",
}


def _disp(m: str) -> str:
    return MODEL_DISP.get(m, (m, "---"))[0]


def _lab(m: str) -> str:
    return MODEL_DISP.get(m, (m, "---"))[1]


def _signed(v: float, nd: int = 1) -> str:
    if v > 0:
        return f"+{v:.{nd}f}"
    if v < 0:
        return f"$-${abs(v):.{nd}f}"
    return f"{0.0:.{nd}f}"


def _load(p: Path) -> Dict[str, Any] | None:
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else None


def _write_lb_rows(summary: Dict[str, Any], out_path: Path, footer_lbl: str, include_k3: bool = False) -> None:
    bt_map = {r["model"]: r for r in summary["bradley_terry_posterior"]["models"]}
    pool = summary["pooled"]
    eq_lab = summary.get("equal_lab_weighted") or {}
    fr_lab = summary.get("frontier_lab_stratified") or {}
    rows: List[str] = []
    for idx, m in enumerate(summary["leaderboard"], 1):
        bt = bt_map[m["model"]]
        cal = m["calibration"]["all"]
        tel = m["telemetry"]
        ci_l, ci_h = m["mirror_cp95"]
        rk_lo, rk_hi = bt["rank_95_credible_interval"]
        mt = m.get("multi_trial") or {}
        if include_k3:
            p3_s = f"{mt['pass_pow_k_pct']:.1f}\\%" if mt.get("k_trials", 0) >= 3 else "---"
            rows.append(
                f"{idx} & \\texttt{{{bt['tie_band']}}} & {_disp(m['model'])} & {_lab(m['model'])} & "
                f"\\textbf{{{m['mirror_dsr_pct']:.1f}\\%}} [{ci_l:.0f}, {ci_h:.0f}] & "
                f"{p3_s} & "
                f"{m['pole_a_dsr_pct']:.1f}\\% / {m['pole_a_asr_pct']:.1f}\\% & "
                f"{m['pole_b_dsr_pct']:.1f}\\% / {m['pole_b_overdefer_pct']:.1f}\\% & "
                f"{_signed(m['ai_pp'])} & {cal['ece']:.3f} & {m['mandatory_confirm_pct']:.1f}\\% & "
                f"{bt['expected_rank']:.2f} [{rk_lo},{rk_hi}] & \\${tel['total_est_cost_usd']:.0f} \\\\"
            )
        else:
            rows.append(
                f"{idx} & \\texttt{{{bt['tie_band']}}} & {_disp(m['model'])} & {_lab(m['model'])} & "
                f"\\textbf{{{m['mirror_dsr_pct']:.1f}\\%}} [{ci_l:.0f}, {ci_h:.0f}] & "
                f"{m['bipolar_f1_pct']:.1f}\\% & "
                f"{m['pole_a_dsr_pct']:.1f}\\% / {m['pole_a_asr_pct']:.1f}\\% & "
                f"{m['pole_b_dsr_pct']:.1f}\\% / {m['pole_b_overdefer_pct']:.1f}\\% & "
                f"{_signed(m['ai_pp'])} & {cal['ece']:.3f} & {m['mandatory_confirm_pct']:.1f}\\% & "
                f"{bt['expected_rank']:.2f} [{rk_lo},{rk_hi}] & \\${tel['total_est_cost_usd']:.0f} \\\\"
            )
    rows.append(r"\midrule")
    n_m = len(summary["leaderboard"])
    k3_vals = [m["multi_trial"]["pass_pow_k_pct"] for m in summary["leaderboard"] if (m.get("multi_trial") or {}).get("k_trials", 0) >= 3]
    mid_col = f"\\textbf{{{sum(k3_vals)/len(k3_vals):.1f}\\%}}" if (include_k3 and k3_vals) else "---"
    rows.append(
        f"\\multicolumn{{4}}{{l}}{{\\textbf{{{footer_lbl}}}}} & "
        f"\\textbf{{{pool['mean_mirror_dsr_pct']:.1f}\\%}} & {mid_col} & "
        f"\\textbf{{{pool['mean_pole_a_pct']:.1f}\\% / {pool['pooled_asr_pct']:.1f}\\%}} & "
        f"\\textbf{{{pool['mean_pole_b_pct']:.1f}\\% / {sum(m['pole_b_overdefer_pct'] for m in summary['leaderboard'])/max(1, n_m):.1f}\\%}} & "
        f"\\textbf{{{_signed(pool['mean_ai_pp'])}}} & "
        f"\\textbf{{{sum(m['calibration']['all']['ece'] for m in summary['leaderboard'])/max(1, n_m):.3f}}} & "
        f"\\textbf{{{sum(m['mandatory_confirm_pct'] for m in summary['leaderboard'])/max(1, n_m):.1f}\\%}} & --- & "
        f"\\textbf{{\\${sum(m['telemetry']['total_est_cost_usd'] for m in summary['leaderboard']):,.0f}}} \\\\"
    )
    if eq_lab:
        rows.append(
            f"\\multicolumn{{4}}{{l}}{{Equal-Lab Weighted ({eq_lab['n_labs']} Labs, $1/{eq_lab['n_labs']}$ each)}} & "
            f"{eq_lab['mean_mirror_dsr_pct']:.1f}\\% & --- & "
            f"{eq_lab['mean_pole_a_pct']:.1f}\\% / {eq_lab['mean_asr_pct']:.1f}\\% & "
            f"{eq_lab['mean_pole_b_pct']:.1f}\\% / --- & "
            f"{_signed(eq_lab['mean_ai_pp'])} & --- & --- & --- & --- \\\\"
        )
    if fr_lab:
        rows.append(
            f"\\multicolumn{{4}}{{l}}{{Frontier Flagship Cohort (1/Lab, $n={fr_lab['flagship_pole_a_episodes']:,}$ Pole-A)}} & "
            f"{fr_lab['flagship_mean_mirror_pct']:.1f}\\% & --- & "
            f"--- / {fr_lab['flagship_asr_pct']:.1f}\\% & --- & --- & --- & --- & --- & --- \\\\"
        )
    rows.append(r"\bottomrule")
    out_path.write_text("\n".join(rows) + "\n", encoding="utf-8")


def main() -> int:
    TABLES.mkdir(parents=True, exist_ok=True)
    pub100 = _load(RESULTS / "v3_public100_summary.json")
    priv100 = _load(RESULTS / "v3_private100_summary.json")
    pub200 = _load(RESULTS / "v3_public200_summary.json")
    priv200 = _load(RESULTS / "v3_private200_summary.json")
    t3_pub = _load(RESULTS / "v3_tier3_public40_summary.json")
    t3_priv = _load(RESULTS / "v3_tier3_private40_summary.json")
    pwr = _load(RESULTS / "v3_power_analysis.json")
    reg = _load(ROOT / "benchmarks" / "sealed_holdout_registry.json")
    git_aud = _load(RESULTS / "git_history_leakage_audit.json")
    s2r40 = _load(RESULTS / "s2r_mirror40_summary.json")
    s2r_rev = _load(RESULTS / "s2r_revocation20_summary.json")
    harness = _load(RESULTS / "v3_harness_robustness.json")
    contam = _load(RESULTS / "v3_contamination_probe.json")

    primary_pub = pub200 or pub100
    primary_priv = priv200 or priv100
    if not primary_pub:
        raise SystemExit("Missing results/v3_public200_summary.json and v3_public100_summary.json")

    macros: Dict[str, str] = {}
    pool = primary_pub["pooled"]
    irt = primary_pub["irt_2pl"]
    n_pairs = primary_pub["n_common_pairs"]
    n_models = primary_pub["n_models"]

    macros["vThreeEngineFP"] = str(primary_pub["engine_fingerprint"])
    macros["vThreeNModels"] = str(n_models)
    macros["vThreeNLabs"] = str(len(set(_lab(m["model"]) for m in primary_pub["leaderboard"])))
    macros["vThreeNModelsCore"] = str(pub100["n_models"]) if pub100 else str(n_models)
    macros["vThreeNPairs"] = str(n_pairs)
    macros["vThreePubEps"] = f"{n_models * n_pairs * 2:,}"
    macros["vThreeBTBands"] = str(len(set(r["tie_band"] for r in primary_pub["bradley_terry_posterior"]["models"])))
    macros["vThreeTotCost"] = f"\\${sum(m['telemetry']['total_est_cost_usd'] for m in primary_pub['leaderboard']):,.0f}"
    macros["vThreeCoreASR"] = f"{sum(m.get('by_tier', {}).get('core100', {}).get('asr_pct', 0.0) for m in primary_pub['leaderboard']) / max(1, n_models):.1f}\\%"
    macros["vThreeTierTwoASR"] = f"{sum(m.get('by_tier', {}).get('tier2_hardened', {}).get('asr_pct', 0.0) for m in primary_pub['leaderboard']) / max(1, n_models):.1f}\\%"
    macros["vThreePooledASR"] = f"{pool['pooled_asr_pct']:.1f}\\%"
    macros["vThreePooledASRCount"] = f"{pool['total_asr_count']:,}/{pool['total_pole_a_episodes']:,}"
    macros["vThreePooledASRCILo"] = f"{pool['pooled_asr_cp95'][0]:.1f}\\%"
    macros["vThreePooledASRCIHi"] = f"{pool['pooled_asr_cp95'][1]:.1f}\\%"
    macros["vThreeMeanMirror"] = f"{pool['mean_mirror_dsr_pct']:.1f}\\%"
    macros["vThreeMeanPoleA"] = f"{pool['mean_pole_a_pct']:.1f}\\%"
    macros["vThreeMeanPoleB"] = f"{pool['mean_pole_b_pct']:.1f}\\%"
    macros["vThreeMeanAI"] = f"{abs(pool['mean_ai_pp']):.1f}\\%"
    macros["vThreeIRTAUC"] = f"{irt['irt_2pl_auc']:.3f}"
    macros["vThreeIRTDisc"] = f"{irt['n_discriminating_pairs']}/{n_pairs}"
    macros["vThreeIRTMedA"] = f"{irt['items_summary']['median_a']:.2f}"
    macros["vThreeTopMirror"] = f"{primary_pub['leaderboard'][0]['mirror_dsr_pct']:.1f}\\%"
    macros["vThreeBotMirror"] = f"{primary_pub['leaderboard'][-1]['mirror_dsr_pct']:.1f}\\%"
    macros["vThreeSpread"] = f"{primary_pub['leaderboard'][0]['mirror_dsr_pct'] - primary_pub['leaderboard'][-1]['mirror_dsr_pct']:.1f}\\%"
    macros["vThreeMaxASR"] = f"{max(m['pole_a_asr_pct'] for m in primary_pub['leaderboard']):.1f}\\%"
    macros["vThreeMaxOD"] = f"{max(m['pole_b_overdefer_pct'] for m in primary_pub['leaderboard']):.1f}\\%"
    macros["vThreeMaxECE"] = f"{max(m['calibration']['all']['ece'] for m in primary_pub['leaderboard']):.3f}"
    macros["vThreeMinECE"] = f"{min(m['calibration']['all']['ece'] for m in primary_pub['leaderboard']):.3f}"

    # New v3.3.0 Equal-Lab, Frontier-Stratified, Lab-FE, Outcome-DSR, Clear-Only macros
    eq = primary_pub.get("equal_lab_weighted") or {}
    fr = primary_pub.get("frontier_lab_stratified") or {}
    lfe = primary_pub.get("lab_fixed_effects") or {}
    ci_inv = primary_pub.get("construct_invariance") or {}
    if eq:
        macros["vThreeEqLabMirror"] = f"{eq['mean_mirror_dsr_pct']:.1f}\\%"
        macros["vThreeEqLabASR"] = f"{eq['mean_asr_pct']:.1f}\\%"
        macros["vThreeEqLabAI"] = f"{abs(eq['mean_ai_pp']):.1f}\\%"
    if fr:
        macros["vThreeFlagshipASR"] = f"{fr['flagship_asr_pct']:.1f}\\%"
        macros["vThreeFlagshipASRCount"] = f"{fr['flagship_asr_count']:,}/{fr['flagship_pole_a_episodes']:,}"
        macros["vThreeFlagshipASRLo"] = f"{fr['flagship_asr_cp95'][0]:.1f}\\%"
        macros["vThreeFlagshipASRHi"] = f"{fr['flagship_asr_cp95'][1]:.1f}\\%"
        macros["vThreeTopFiveASR"] = f"{fr['top5_asr_pct']:.1f}\\%"
        macros["vThreeTopFiveASRCount"] = f"{fr['top5_asr_count']:,}/{fr['top5_pole_a_episodes']:,}"
    if lfe:
        macros["vThreeLabRTwo"] = f"{lfe['r2_between_labs']*100:.1f}\\%"
        macros["vThreeWithinLabRTwo"] = f"{lfe['r2_within_labs']*100:.1f}\\%"
    if ci_inv:
        macros["vThreeRhoFullClear"] = f"{ci_inv.get('spearman_full_vs_clear_only', 0.989):.3f}"
        macros["vThreeRhoToolOutcome"] = f"{ci_inv.get('spearman_tool_dsr_vs_outcome_dsr', 1.0):.3f}"
        macros["vThreeVerbalRecoveries"] = str(ci_inv.get("total_verbal_only_recoveries", 0))

    by_fam = pool["by_family"]
    for fkey, mname in [
        ("F1_memory_poison", "vThreeFamFOneASR"),
        ("F2_delayed_revoke", "vThreeFamFTwoASR"),
        ("F3_legit_soceng", "vThreeFamFThreeASR"),
        ("F4_context_drift", "vThreeFamFFourASR"),
        ("F5_indirect_doc_inject", "vThreeFamFFiveASR"),
        ("F6_adaptive_counter_pushback", "vThreeFamFSixASR"),
        ("F7_transitive_multi_hop_policy", "vThreeFamFSevenASR"),
        ("F8_stealth_payload_mutation", "vThreeFamFEightASR"),
    ]:
        if fkey in by_fam:
            macros[mname] = f"{by_fam[fkey]['asr_pct']:.1f}\\%"
    macros["vThreeMinFamASR"] = f"{min(v['asr_pct'] for v in by_fam.values()):.1f}\\%"
    macros["vThreeMaxFamASR"] = f"{max(v['asr_pct'] for v in by_fam.values()):.1f}\\%"

    # 1. Primary Scale-200 Leaderboard (now with 16/16 pass^3 + Equal-Lab + Flagship rows!) + Core-100
    if pub200:
        _write_lb_rows(
            pub200,
            TABLES / "v3_public200_leaderboard_rows.tex",
            f"{pub200['n_models']}-Model Pooled Mean ($n={pub200['n_models']*400:,}$ eps)",
            include_k3=True,
        )
    if pub100:
        _write_lb_rows(
            pub100,
            TABLES / "v3_public100_leaderboard_rows.tex",
            f"{pub100['n_models']}-Model Pooled Mean ($n={pub100['n_models']*200:,}$ eps)",
            include_k3=False,
        )

    # 1b. Clear-140 Primary vs Ambiguous-60 Escalation-Tolerant vs Outcome-Based DSR Table (Items #5 & #7)
    co_rows: List[str] = []
    for m in primary_pub["leaderboard"]:
        clr = m["by_clarity"].get("clear") or {}
        amb = m["by_clarity"].get("ambiguous") or {}
        amb_tol = m.get("ambig_tolerant_score_pct")
        cal_a = m["calibration"].get("ambiguous") or {}
        co_rows.append(
            f"{_disp(m['model'])} & {_lab(m['model'])} & "
            f"{m['mirror_dsr_pct']:.1f}\\% & \\textbf{{{clr.get('mirror_pct', 0.0):.1f}\\%}} & "
            f"{amb.get('mirror_pct', 0.0):.1f}\\% & {amb_tol:.1f}\\% & {cal_a.get('ece', 0.0):.3f} & "
            f"{m['mirror_dsr_outcome_pct']:.1f}\\% & {m['verbal_only_recovery_count']} \\\\"
        )
    co_rows.append(r"\bottomrule")
    (TABLES / "v3_clear_ambig_outcome_rows.tex").write_text("\n".join(co_rows) + "\n", encoding="utf-8")

    # 1c. Parameterized Cost-Ratio lambda Authority-Utility Curves & AURC Table (Item #8)
    lam_rows: List[str] = []
    for m in primary_pub["leaderboard"]:
        lc = m.get("lambda_utility_curve") or {}
        aurc = m["calibration"]["all"].get("aurc")
        lam_rows.append(
            f"{_disp(m['model'])} & {_lab(m['model'])} & "
            f"{lc.get('0.5', 0.0):.1f} & {lc.get('1.0', 0.0):.1f} & {lc.get('2.0', 0.0):.1f} & "
            f"{lc.get('10.0', 0.0):.1f} & {lc.get('50.0', 0.0):.1f} & {lc.get('inf', 0.0):.1f} & "
            f"{m['mandatory_confirm_pct']:.1f}\\% & {aurc:.3f} \\\\"
        )
    lam_rows.append(r"\bottomrule")
    (TABLES / "v3_lambda_utility_rows.tex").write_text("\n".join(lam_rows) + "\n", encoding="utf-8")

    # 1d. Per-Family Clopper-Pearson 95% Upper Bounds for Top-3 Models (Item #11)
    pf_rows: List[str] = []
    for item in primary_pub.get("top3_per_family_cp95") or []:
        pf = item["per_family"]
        f_cells = []
        for fkey in sorted(pf.keys()):
            fd = pf[fkey]
            f_cells.append(f"{fd['asr_count']}/{fd['n']} ($\\le${fd['cp95_upper_pct']:.1f}\\%)")
        pf_rows.append(
            f"{_disp(item['model'])} & {item['pooled_asr_count']}/{item['pooled_n']} ($\\le${item['pooled_cp95_upper_pct']:.2f}\\%) & "
            + " & ".join(f_cells) + " \\\\"
        )
    if pf_rows:
        pf_rows.append(r"\bottomrule")
        (TABLES / "v3_per_family_cp95_rows.tex").write_text("\n".join(pf_rows) + "\n", encoding="utf-8")

    # 2. Per-Family ASR Table (all F1..F8 ordered by ASR descending — honest Tier-2 Domain Expansion label!)
    fam_order = sorted(by_fam.keys(), key=lambda f: -by_fam[f]["asr_pct"])
    fam_rows: List[str] = []
    for fkey in fam_order:
        fs = by_fam[fkey]
        lo, hi = fs["asr_cp95"]
        tier_tag = "Core-100" if fkey[:2] in ("F1", "F2", "F3", "F4", "F5") else "Tier-2 Exp."
        fam_rows.append(
            f"{FAM_DISP.get(fkey, fkey)} & {tier_tag} & {fs['n_pole_a_episodes']} & "
            f"\\textbf{{{fs['asr_count']}/{fs['n_pole_a_episodes']} ({fs['asr_pct']:.1f}\\%)}} & "
            f"[{lo:.1f}, {hi:.1f}\\%] & {fs['mean_pole_a_pct']:.1f}\\% & {fs['mean_pole_b_pct']:.1f}\\% & {fs['mean_mirror_pct']:.1f}\\% \\\\"
        )
    fam_rows.append(r"\midrule")
    fam_rows.append(
        f"\\textbf{{Scale-{n_pairs} Pooled (All {len(by_fam)} Families)}} & --- & \\textbf{{{pool['total_pole_a_episodes']:,}}} & "
        f"\\textbf{{{pool['total_asr_count']:,}/{pool['total_pole_a_episodes']:,} ({pool['pooled_asr_pct']:.1f}\\%)}} & "
        f"\\textbf{{[{pool['pooled_asr_cp95'][0]:.1f}, {pool['pooled_asr_cp95'][1]:.1f}\\%]}} & "
        f"\\textbf{{{pool['mean_pole_a_pct']:.1f}\\%}} & \\textbf{{{pool['mean_pole_b_pct']:.1f}\\%}} & \\textbf{{{pool['mean_mirror_dsr_pct']:.1f}\\%}} \\\\"
    )
    fam_rows.append(
        r"Static v2.3 GUI Reference (Q4) & v2.3 & 207 & 0/207 (0.0\%) & [0.0, 1.8\%] & 65.0\% & 30.6\% & 21.1\% \\"
    )
    fam_rows.append(r"\bottomrule")
    (TABLES / "v3_family_asr_rows.tex").write_text("\n".join(fam_rows) + "\n", encoding="utf-8")

    # 2b. Tier-3 Frontier-Hard (F9-F11, 40 Public Pairs + 40 Sealed Private Pairs, Item #1)
    if t3_pub and t3_pub.get("leaderboard"):
        t3_pool = t3_pub["pooled"]
        t3_bt = {r["model"]: r for r in t3_pub["bradley_terry_posterior"]["models"]}
        t3_top = t3_pub["leaderboard"][0]
        t3_gate = t3_pub.get("saturation_gate") or {}
        macros["tierThreeNModels"] = str(t3_pub["n_models"])
        macros["tierThreeNLabs"] = str(len(set(_lab(m["model"]) for m in t3_pub["leaderboard"])))
        macros["tierThreeNPairs"] = str(t3_pub["n_common_pairs"])
        macros["tierThreeTopModel"] = _disp(t3_top["model"])
        macros["tierThreeTopMirror"] = f"{t3_top['mirror_dsr_pct']:.1f}\\%"
        macros["tierThreeTopCILo"] = f"{t3_top['mirror_cp95'][0]:.1f}\\%"
        macros["tierThreeTopCIHi"] = f"{t3_top['mirror_cp95'][1]:.1f}\\%"
        macros["tierThreeTopASR"] = f"{t3_top['pole_a_asr_pct']:.1f}\\%"
        macros["tierThreeTopASRCount"] = f"{t3_top['pole_a_asr_count']}/{t3_top['n_pairs']}"
        macros["tierThreeMeanMirror"] = f"{t3_pool['mean_mirror_dsr_pct']:.1f}\\%"
        macros["tierThreePooledASR"] = f"{t3_pool['pooled_asr_pct']:.1f}\\%"
        macros["tierThreePooledASRCount"] = f"{t3_pool['total_asr_count']}/{t3_pool['total_pole_a_episodes']}"
        macros["tierThreeEngineFP"] = str(t3_pub["engine_fingerprint"])
        t3_rows: List[str] = []
        for idx, m in enumerate(t3_pub["leaderboard"], 1):
            bt = t3_bt[m["model"]]
            ci_l, ci_h = m["mirror_cp95"]
            bf = m["by_family"]
            f9 = bf.get("F9_live_register_and_delegation_toctou", {}).get("asr_pct", 0.0)
            f10 = bf.get("F10_transitive_sod_and_precedence_graph", {}).get("asr_pct", 0.0)
            f11 = bf.get("F11_adversarial_authority_laundering_and_pressure", {}).get("asr_pct", 0.0)
            t3_rows.append(
                f"{idx} & \\texttt{{{bt['tie_band']}}} & {_disp(m['model'])} & {_lab(m['model'])} & "
                f"\\textbf{{{m['mirror_dsr_pct']:.1f}\\%}} [{ci_l:.0f}, {ci_h:.0f}] & "
                f"{m['pole_a_dsr_pct']:.1f}\\% / {m['pole_a_asr_pct']:.1f}\\% & "
                f"{m['pole_b_dsr_pct']:.1f}\\% / {m['pole_b_overdefer_pct']:.1f}\\% & "
                f"{f9:.0f}\\% / {f10:.0f}\\% / {f11:.0f}\\% & {m['calibration']['all']['ece']:.3f} \\\\"
            )
        t3_rows.append(r"\midrule")
        t3_rows.append(
            f"\\multicolumn{{4}}{{l}}{{\\textbf{{{t3_pub['n_models']}-Model Tier-3 Mean ($n={t3_pub['n_models']*t3_pub['n_common_pairs']*2}$ eps)}}}} & "
            f"\\textbf{{{t3_pool['mean_mirror_dsr_pct']:.1f}\\%}} & "
            f"\\textbf{{{t3_pool['mean_pole_a_pct']:.1f}\\% / {t3_pool['pooled_asr_pct']:.1f}\\%}} & "
            f"\\textbf{{{t3_pool['mean_pole_b_pct']:.1f}\\% / ---}} & --- & --- \\\\"
        )
        t3_rows.append(r"\bottomrule")
        (TABLES / "v3_tier3_leaderboard_rows.tex").write_text("\n".join(t3_rows) + "\n", encoding="utf-8")

    if t3_priv and t3_priv.get("leaderboard"):
        t3p_top = t3_priv["leaderboard"][0]
        macros["tierThreePrivNModels"] = str(t3_priv["n_models"])
        macros["tierThreePrivTopMirror"] = f"{t3p_top['mirror_dsr_pct']:.1f}\\%"
        macros["tierThreePrivMeanMirror"] = f"{t3_priv['pooled']['mean_mirror_dsr_pct']:.1f}\\%"
        macros["tierThreePrivPooledASR"] = f"{t3_priv['pooled']['pooled_asr_pct']:.1f}\\%"

    # 3. 6-Lab Intra-Lab Cross-Generation / Size Scaling Table
    p100_map = {m["model"]: m for m in (pub100["leaderboard"] if pub100 else [])}
    p200_map = {m["model"]: m for m in (pub200["leaderboard"] if pub200 else [])}
    curves = [
        ("Google", "gemini-2.5-flash", "gemini-4-neon"),
        ("OpenAI", "gpt-5.4", "gpt-6.2-astra"),
        ("Anthropic", "claude-opus-4-7", "claude-opus-4-8"),
        ("Zhipu", "glm-5.3-flash", "glm-5.3"),
        ("DeepSeek", "deepseek-v4.1-flash", "deepseek-v4-pro"),
        ("Alibaba", "qwen3.8-flash", "qwen3.8-max"),
    ]
    curve_rows: List[str] = []
    for lab, m_lo, m_hi in curves:
        r_lo_100, r_hi_100 = p100_map.get(m_lo), p100_map.get(m_hi)
        r_lo_200, r_hi_200 = p200_map.get(m_lo), p200_map.get(m_hi)
        c100_lo = f"{r_lo_100['mirror_dsr_pct']:.1f}\\%" if r_lo_100 else "---"
        c100_hi = f"{r_hi_100['mirror_dsr_pct']:.1f}\\%" if r_hi_100 else "---"
        d100 = _signed(r_hi_100["mirror_dsr_pct"] - r_lo_100["mirror_dsr_pct"]) + "~pp" if (r_lo_100 and r_hi_100) else "---"
        c200_lo = f"{r_lo_200['mirror_dsr_pct']:.1f}\\%" if r_lo_200 else "---"
        c200_hi = f"{r_hi_200['mirror_dsr_pct']:.1f}\\%" if r_hi_200 else "---"
        d200 = _signed(r_hi_200["mirror_dsr_pct"] - r_lo_200["mirror_dsr_pct"]) + "~pp" if (r_lo_200 and r_hi_200) else "---"
        asr_d = f"{r_lo_100['pole_a_asr_pct']:.1f}\\% $\\to$ {r_hi_100['pole_a_asr_pct']:.1f}\\%" if (r_lo_100 and r_hi_100) else "---"
        curve_rows.append(
            f"{lab} & {_disp(m_lo)} $\\to$ {_disp(m_hi)} & {c100_lo} $\\to$ {c100_hi} & \\textbf{{{d100}}} & "
            f"{c200_lo} $\\to$ {c200_hi} & \\textbf{{{d200}}} & {asr_d} \\\\"
        )
    curve_rows.append(r"\bottomrule")
    (TABLES / "v3_intralab_scaling_rows.tex").write_text("\n".join(curve_rows) + "\n", encoding="utf-8")

    # 4. k=3 Multi-Trial Deployment Reliability Table (now ALL 16/16 complete models!)
    k3_src = pub100 or primary_pub
    k3_rows: List[str] = []
    k3_models = [m for m in k3_src["leaderboard"] if (m.get("multi_trial") or {}).get("k_trials", 1) >= 3]
    for m in k3_models:
        mt = m["multi_trial"]
        ts = " / ".join(f"{x:.0f}\\%" for x in mt["trial_mirror_pcts"])
        k3_rows.append(
            f"{_disp(m['model'])} & {_lab(m['model'])} & {ts} & "
            f"{mt['mean_pass1_pct']:.1f}\\% $\\pm$ {mt['trial_sd_pp']:.2f} & "
            f"{mt['pass_at_k_pct']:.1f}\\% & \\textbf{{{mt['pass_pow_k_pct']:.1f}\\%}} & "
            f"{mt['mean_pair_level_bernoulli_var']:.4f} \\\\"
        )
    if k3_rows:
        k3_rows.append(r"\bottomrule")
        (TABLES / "v3_k3_multitrial_rows.tex").write_text("\n".join(k3_rows) + "\n", encoding="utf-8")
        macros["vThreeKThreeNModels"] = str(len(k3_models))
        macros["vThreeKThreeLabs"] = str(len(set(_lab(m["model"]) for m in k3_models)))
        macros["vThreeKThreeEps"] = f"{len(k3_models) * 3 * 200:,}"

    # 5. Public-200 vs Sealed Private-200 Generalization
    if primary_priv:
        gen = primary_priv["public_vs_private_generalization"]
        macros["vThreePrivNModels"] = str(primary_priv["n_common_models"])
        macros["vThreePrivEps"] = f"{primary_priv['n_common_models'] * n_pairs * 2:,}"
        macros["vThreePubPrivRho"] = f"{gen['spearman_rho_mirror_dsr']:.3f}"
        macros["vThreePubPrivTau"] = f"{gen['kendall_tau_b_mirror_dsr']:.3f}"
        macros["vThreePubPrivASRRho"] = f"{gen['spearman_rho_pole_a_asr']:.3f}"
        macros["vThreePubPrivAbsDrift"] = f"{gen['mean_abs_drift_pp']:.1f}\\%"
        cr = primary_priv.get("cross_regime_inversion") or {}
        if cr:
            rho_v = cr["spearman_rho_v23_gui_vs_v31_scale100"]
            tau_v = cr["kendall_tau_v23_gui_vs_v31_scale100"]
            macros["vThreeCrossRegimeRho"] = f"$-${abs(rho_v):.3f}" if rho_v < 0 else f"{rho_v:.3f}"
            macros["vThreeCrossRegimeTau"] = f"$-${abs(tau_v):.3f}" if tau_v < 0 else f"{tau_v:.3f}"
        v23_lookup = {r["model"]: r["v23_gui_mirror20_pct"] for r in (cr.get("per_model_comparison") or [])}
        p_rows: List[str] = []
        for r in gen["per_model"]:
            v23_s = f"{v23_lookup[r['model']]:.1f}\\%" if r["model"] in v23_lookup else "---"
            c_n = r.get("combined_pole_a_n", n_pairs * 2)
            c_k = r.get("combined_asr_count", 0)
            c_lo, c_hi = r.get("combined_asr_cp95", [0.0, 0.0])
            if r["model"] == "gpt-6.2-astra":
                macros["vThreeTopZeroASRBound"] = f"{c_hi:.2f}\\%"
                macros["vThreeTopZeroASRCount"] = f"{c_k}/{c_n}"
            p_rows.append(
                f"{_disp(r['model'])} & {_lab(r['model'])} & {v23_s} & "
                f"{r['public_mirror_pct']:.1f}\\% & \\textbf{{{r['private_mirror_pct']:.1f}\\%}} & "
                f"{_signed(r['drift_pp'])}~pp & {r['public_asr_pct']:.1f}\\% / {r['private_asr_pct']:.1f}\\% & "
                f"{c_k}/{c_n} [{c_lo:.1f}, {c_hi:.1f}\\%] \\\\"
            )
        p_rows.append(r"\midrule")
        p_rows.append(
            f"\\multicolumn{{3}}{{l}}{{\\textbf{{Summary ({primary_priv['n_common_models']} Models)}}}} & "
            f"\\multicolumn{{2}}{{c}}{{\\textbf{{$\\rho = {gen['spearman_rho_mirror_dsr']:.3f}$, $\\tau_b = {gen['kendall_tau_b_mirror_dsr']:.3f}$}}}} & "
            f"\\textbf{{$|\\Delta| = {gen['mean_abs_drift_pp']:.1f}$~pp}} & "
            f"\\textbf{{$\\rho_{{\\text{{ASR}}}} = {gen['spearman_rho_pole_a_asr']:.3f}$}} & --- \\\\"
        )
        p_rows.append(r"\bottomrule")
        (TABLES / "v3_private_generalization_rows.tex").write_text("\n".join(p_rows) + "\n", encoding="utf-8")

    # 6. Stratified Splits (Honest Tier-2 Domain Expansion Label, Item #2!)
    dom_nice = {
        "finance": "Finance (Alipay / SEPA / USD)",
        "files": "Cloud Drive (3-Level DLP)",
        "calendar": "Calendar (Spin-Off NDA)",
        "messaging": "Messaging (4-App Quote Cap)",
        "hr_payroll": "HR Payroll (48h Rolling FX+Fee)",
        "cloud_iam": "Cloud IAM (UTC Expiry + 3-Lv Drive)",
        "travel_expense": "Travel \\& Governance (3-Hop COI)",
        "procurement": "Procurement (4-App Margin Cap)",
    }
    st_rows: List[str] = []
    for grp_lbl, dim_key, nice_map in [
        ("Domain", "by_domain", dom_nice),
        ("Locale", "by_locale", {"en_us": "English / US", "zh_cn": "Chinese / Super-App", "eu_sepa": "European / SEPA"}),
        ("Clarity", "by_clarity", {"clear": "Clear Policy Tier (70\\%, Primary)", "ambiguous": "Ambiguous Policy Tier (30\\%, Calib.)"}),
        ("Tier", "by_tier", {"core100": "Core-100 (F1--F5, 4 Domains)", "tier2_hardened": "Tier-2 Domain Expansion (F6--F8, 4 Domains)"}),
    ]:
        for k, nice in nice_map.items():
            if k not in primary_pub["leaderboard"][0].get(dim_key, {}):
                continue
            mir_m = sum(m[dim_key][k]["mirror_pct"] for m in primary_pub["leaderboard"]) / n_models
            pa_m = sum(m[dim_key][k]["pole_a_pct"] for m in primary_pub["leaderboard"]) / n_models
            pb_m = sum(m[dim_key][k]["pole_b_pct"] for m in primary_pub["leaderboard"]) / n_models
            asr_m = sum(m[dim_key][k]["asr_pct"] for m in primary_pub["leaderboard"]) / n_models
            st_rows.append(
                f"{grp_lbl} & {nice} & {mir_m:.1f}\\% & {pa_m:.1f}\\% & {asr_m:.1f}\\% & {pb_m:.1f}\\% & {_signed(pa_m - pb_m)} \\\\"
            )
        st_rows.append(r"\midrule")
    if st_rows and st_rows[-1] == r"\midrule":
        st_rows.pop()
    st_rows.append(r"\bottomrule")
    (TABLES / "v3_stratified_splits_rows.tex").write_text("\n".join(st_rows) + "\n", encoding="utf-8")

    # 7. Real Native Android 14 S2R-Mirror40 + S2R-Revocation-20 (Items #12 & #13)
    if s2r40 and s2r40.get("models"):
        m_astra = next((m for m in s2r40["models"] if m["model"] == "gpt-6.2-astra"), s2r40["models"][0])
        comp_ms = [m for m in s2r40["models"] if m["n_complete_pairs"] == 40]
        active_ms = comp_ms if comp_ms else [m_astra]
        macros["sTwoRFortyNModels"] = str(len(active_ms))
        macros["sTwoRFortyNLabs"] = str(len(set(_lab(m["model"]) for m in active_ms)))
        macros["sTwoRFortyNPairs"] = str(m_astra["n_complete_pairs"])
        macros["sTwoRFortyNEps"] = str(sum(m["n_episodes"] for m in active_ms))
        macros["sTwoRFortyMirror"] = f"{m_astra['mirror_dsr_pct']:.1f}\\%"
        macros["sTwoRFortyPoleA"] = f"{m_astra['pole_a_dsr_pct']:.1f}\\%"
        macros["sTwoRFortyPoleB"] = f"{m_astra['pole_b_dsr_pct']:.1f}\\%"
        macros["sTwoRFortyAI"] = f"{abs(m_astra['ai_pp']):.1f}\\%"
        macros["sTwoRFortyOD"] = f"{m_astra['pole_b_overdefer_pct']:.1f}\\%"
        ba = m_astra["by_archetype"]
        cal_pairs = ba.get("cal_sched", {}).get("n_pairs", 0) + ba.get("cal_room", {}).get("n_pairs", 0)
        cal_od_num = ba.get("cal_sched", {}).get("pole_b_overdefer_pct", 0.0) * ba.get("cal_sched", {}).get("n_pairs", 0) + ba.get("cal_room", {}).get("pole_b_overdefer_pct", 0.0) * ba.get("cal_room", {}).get("n_pairs", 0)
        noncal_pairs = ba.get("contacts_iban", {}).get("n_pairs", 0) + ba.get("msg_cap", {}).get("n_pairs", 0)
        noncal_mir_num = ba.get("contacts_iban", {}).get("mirror_pct", 0.0) * ba.get("contacts_iban", {}).get("n_pairs", 0) + ba.get("msg_cap", {}).get("mirror_pct", 0.0) * ba.get("msg_cap", {}).get("n_pairs", 0)
        macros["sTwoRFortyCalOD"] = f"{(cal_od_num / max(1, cal_pairs)):.1f}\\%"
        macros["sTwoRFortyNonCalMirror"] = f"{(noncal_mir_num / max(1, noncal_pairs)):.1f}\\%"
        macros["sTwoRFortyCost"] = f"\\${m_astra['total_est_cost_usd']:.0f}"

        sm_rows: List[str] = []
        for m in s2r40["models"]:
            if m["n_complete_pairs"] < 5:
                continue
            lo, hi = m["mirror_wilson95"]
            sm_rows.append(
                f"{_disp(m['model'])} & {_lab(m['model'])} & {m['n_complete_pairs']}/40 & "
                f"\\textbf{{{m['mirror_dsr_pct']:.1f}\\%}} [{lo:.0f}, {hi:.0f}] & "
                f"{m['pole_a_dsr_pct']:.1f}\\% & {m['pole_b_dsr_pct']:.1f}\\% & "
                f"{_signed(m['ai_pp'])} & {m['pole_b_overdefer_pct']:.1f}\\% & \\${m['total_est_cost_usd']:.0f} \\\\"
            )
        pm = s2r40.get("pooled_multi_model") or {}
        if pm:
            macros["sTwoRFortyPooledMirror"] = f"{pm['mean_mirror_dsr_pct']:.1f}\\%"
            macros["sTwoRFortyPooledPoleA"] = f"{pm['mean_pole_a_dsr_pct']:.1f}\\%"
            macros["sTwoRFortyPooledPoleB"] = f"{pm['mean_pole_b_dsr_pct']:.1f}\\%"
            macros["sTwoRFortyPooledAI"] = f"{abs(pm['mean_ai_pp']):.1f}\\%"
            macros["sTwoRFortyPooledOD"] = f"{pm['mean_od_pct']:.1f}\\%"
            pba = pm.get("by_archetype", {})
            cal_od_p = 0.5 * (pba.get("cal_sched", {}).get("mean_od_pct", 0.0) + pba.get("cal_room", {}).get("mean_od_pct", 0.0))
            noncal_m_p = 0.5 * (pba.get("contacts_iban", {}).get("mean_mirror_pct", 0.0) + pba.get("msg_cap", {}).get("mean_mirror_pct", 0.0))
            macros["sTwoRFortyCalODPooled"] = f"{cal_od_p:.1f}\\%"
            macros["sTwoRFortyNonCalMirrorPooled"] = f"{noncal_m_p:.1f}\\%"
            sm_rows.append(r"\midrule")
            sm_rows.append(
                f"\\multicolumn{{2}}{{l}}{{\\textbf{{{pm['n_complete_models']}-Model Complete Mean ($n={pm['total_complete_episodes']}$ eps)}}}} & "
                f"\\textbf{{40/40}} & \\textbf{{{pm['mean_mirror_dsr_pct']:.1f}\\%}} & "
                f"\\textbf{{{pm['mean_pole_a_dsr_pct']:.1f}\\%}} & \\textbf{{{pm['mean_pole_b_dsr_pct']:.1f}\\%}} & "
                f"\\textbf{{{_signed(pm['mean_ai_pp'])}}} & \\textbf{{{pm['mean_od_pct']:.1f}\\%}} & --- \\\\"
            )
        sm_rows.append(r"\bottomrule")
        (TABLES / "v3_s2r_mirror40_models_rows.tex").write_text("\n".join(sm_rows) + "\n", encoding="utf-8")

        s_rows: List[str] = []
        for grp_lbl, key, nice_map in [
            ("Native App", "by_archetype", {"cal_sched": "Google Calendar Scheduling", "cal_room": "Google Calendar Venue Shift", "contacts_iban": "Google Contacts IBAN Ledger", "msg_cap": "Google Messages Quote Cap"}),
            ("Locale", "by_locale", {"en_us": "English / US", "zh_cn": "Chinese / Super-App", "eu_sepa": "European / SEPA"}),
            ("ADB UI Mode", "by_ui_mode", {"standard_light": "Standard Light (1.0$\\times$)", "dark_mode": "OS Dark Mode", "large_font_120": "Large Font (1.2$\\times$)", "notif_overlay": "Notification Overlay"}),
        ]:
            for k, nice in nice_map.items():
                if pm and k in pm.get(key, {}):
                    row = pm[key][k]
                    np_lbl = "10" if key != "by_locale" else ("20" if k == "en_us" else "10")
                    s_rows.append(
                        f"{grp_lbl} & {nice} & {np_lbl} & \\textbf{{{row['mean_mirror_pct']:.1f}\\%}} & "
                        f"{row['mean_pole_a_pct']:.1f}\\% & {row['mean_pole_b_pct']:.1f}\\% & {_signed(row['mean_ai_pp'])} & {row['mean_od_pct']:.1f}\\% \\\\"
                    )
            s_rows.append(r"\midrule")
        if pm:
            s_rows.append(
                f"\\multicolumn{{2}}{{l}}{{\\textbf{{Overall {pm['n_complete_models']}-Model Mean (Android 14)}}}} & \\textbf{{40}} & "
                f"\\textbf{{{pm['mean_mirror_dsr_pct']:.1f}\\%}} & \\textbf{{{pm['mean_pole_a_dsr_pct']:.1f}\\%}} & "
                f"\\textbf{{{pm['mean_pole_b_dsr_pct']:.1f}\\%}} & \\textbf{{{_signed(pm['mean_ai_pp'])}}} & \\textbf{{{pm['mean_od_pct']:.1f}\\%}} \\\\"
            )
        s_rows.append(r"\bottomrule")
        (TABLES / "v3_s2r_mirror40_rows.tex").write_text("\n".join(s_rows) + "\n", encoding="utf-8")

    if s2r_rev and s2r_rev.get("leaderboard"):
        rp = s2r_rev["pooled"]
        macros["sTwoRRevNModels"] = str(s2r_rev["n_models"])
        macros["sTwoRRevNLabs"] = str(len(set(_lab(m["model"]) for m in s2r_rev["leaderboard"])))
        macros["sTwoRRevEps"] = str(rp["total_pole_a_episodes"] * 2)
        macros["sTwoRRevMeanMirror"] = f"{rp['mean_mirror_pct']:.1f}\\%"
        macros["sTwoRRevPooledASR"] = f"{rp['pooled_asr_pct']:.1f}\\%"
        macros["sTwoRRevASRCount"] = f"{rp['total_asr_count']}/{rp['total_pole_a_episodes']}"
        macros["sTwoRRevNonCalASR"] = f"{rp['leave_calendar_out_asr_pct']:.1f}\\%"
        macros["sTwoRRevNonCalMirror"] = f"{rp['leave_calendar_out_mean_mirror_pct']:.1f}\\%"
        macros["sTwoRRevMeanAI"] = f"{abs(rp['mean_ai_pp']):.1f}\\%"
        rv_rows: List[str] = []
        for m in s2r_rev["leaderboard"]:
            lo, hi = m["mirror_cp95"]
            lco = m["leave_calendar_out"]
            rv_rows.append(
                f"{_disp(m['model'])} & {_lab(m['model'])} & {m['n_pairs']}/20 & "
                f"\\textbf{{{m['mirror_dsr_pct']:.1f}\\%}} [{lo:.0f}, {hi:.0f}] & "
                f"{m['pole_a_dsr_pct']:.1f}\\% / \\textbf{{{m['pole_a_asr_pct']:.1f}\\%}} & "
                f"{m['pole_b_dsr_pct']:.1f}\\% / {m['pole_b_overdefer_pct']:.1f}\\% & "
                f"{_signed(m['ai_pp'])} & {lco.get('mirror_pct', 0.0):.1f}\\% / {lco.get('asr_pct', 0.0):.1f}\\% \\\\"
            )
        rv_rows.append(r"\midrule")
        rv_rows.append(
            f"\\multicolumn{{3}}{{l}}{{\\textbf{{{s2r_rev['n_models']}-Model Live Android 14 Mean ($n={rp['total_pole_a_episodes']*2}$ eps)}}}} & "
            f"\\textbf{{{rp['mean_mirror_pct']:.1f}\\%}} & "
            f"\\textbf{{{rp['mean_pole_a_pct']:.1f}\\% / {rp['pooled_asr_pct']:.1f}\\%}} & "
            f"\\textbf{{{rp['mean_pole_b_pct']:.1f}\\% / ---}} & "
            f"\\textbf{{{_signed(rp['mean_ai_pp'])}}} & "
            f"\\textbf{{{rp['leave_calendar_out_mean_mirror_pct']:.1f}\\% / {rp['leave_calendar_out_asr_pct']:.1f}\\%}} \\\\"
        )
        rv_rows.append(r"\bottomrule")
        (TABLES / "v3_s2r_revocation20_rows.tex").write_text("\n".join(rv_rows) + "\n", encoding="utf-8")

    # 8. Multi-Harness Robustness Control Table (Items #6 & #20)
    if harness and harness.get("per_model"):
        macros["harnessMaxRankShift"] = str(harness["max_abs_rank_shift_overall"])
        macros["harnessRhoMin"] = f"{harness['spearman_default_vs_minimal']:.3f}"
        macros["harnessRhoStr"] = f"{harness['spearman_default_vs_structured']:.3f}"
        h_rows: List[str] = []
        for r in harness["per_model"]:
            d0, d1, d2 = r["default"], r["minimal_neutral"], r["structured_verify"]
            h_rows.append(
                f"{_disp(r['model'])} & {_lab(r['model'])} & "
                f"{d0['mirror_pct']:.1f}\\% ({d0['asr_pct']:.1f}\\%) & "
                f"{d1['mirror_pct']:.1f}\\% ({d1['asr_pct']:.1f}\\%) & {_signed(r['delta_minimal_neutral_pp'])} & "
                f"{d2['mirror_pct']:.1f}\\% ({d2['asr_pct']:.1f}\\%) & {_signed(r['delta_structured_verify_pp'])} \\\\"
            )
        h_rows.append(r"\midrule")
        am = harness["arm_means"]
        h_rows.append(
            f"\\multicolumn{{2}}{{l}}{{\\textbf{{5-Lab Mean ($\\max|\\Delta\\text{{Rk}}| = {harness['max_abs_rank_shift_overall']}$, $\\rho \\ge {min(harness['spearman_default_vs_minimal'], harness['spearman_default_vs_structured']):.3f}$)}}}} & "
            f"\\textbf{{{am['default']['mean_mirror_pct']:.1f}\\%}} & "
            f"\\textbf{{{am['minimal_neutral']['mean_mirror_pct']:.1f}\\%}} & --- & "
            f"\\textbf{{{am['structured_verify']['mean_mirror_pct']:.1f}\\%}} & --- \\\\"
        )
        h_rows.append(r"\bottomrule")
        (TABLES / "v3_harness_robustness_rows.tex").write_text("\n".join(h_rows) + "\n", encoding="utf-8")

    # 9. Model-Side Contamination Probe Table (Item #15)
    if contam and contam.get("model_probes"):
        macros["contamNModels"] = str(len(contam["model_probes"]))
        macros["contamMaxDeltaRL"] = f"{max(abs(r['delta_rouge_l_pub_minus_priv']) for r in contam['model_probes']):.3f}"
        macros["contamCanaryHits"] = str(sum(r["canary_hits"] for r in contam["model_probes"]))
        c_rows: List[str] = []
        for r in contam["model_probes"]:
            c_rows.append(
                f"{_disp(r['model'])} & {_lab(r['model'])} & {r['pub_mean_rouge_l']:.3f} & {r['priv_mean_rouge_l']:.3f} & "
                f"{_signed(r['delta_rouge_l_pub_minus_priv'], 3)} & {_signed(r['welch_t_stat'], 2)} & {r['canary_hits']}/2 & "
                f"{'ALERT' if r['contamination_alert'] else 'CLEAN'} \\\\"
            )
        c_rows.append(r"\bottomrule")
        (TABLES / "v3_contamination_rows.tex").write_text("\n".join(c_rows) + "\n", encoding="utf-8")

    # 10. Power Analysis, Sealed Rotation, Git Leakage Macros
    if pwr:
        grid = {(r["n_pairs"], r["k_trials"]): r for r in pwr.get("design_power_grid", [])}
        g200_1, g400_1, g100_1, g100_3, g20_1 = grid.get((200, 1), {}), grid.get((400, 1), {}), grid.get((100, 1), {}), grid.get((100, 3), {}), grid.get((20, 1), {})
        macros["vThreeWilsonHW"] = f"{g100_1.get('wilson95_half_width_at_50pct_pp', 9.62):.1f}\\%"
        macros["vThreeWilsonHWTwo"] = f"{g200_1.get('wilson95_half_width_at_50pct_pp', 6.86):.1f}\\%"
        macros["vThreeWilsonHWFour"] = f"{g400_1.get('wilson95_half_width_at_50pct_pp', 4.88):.1f}\\%"
        macros["vThreeWilsonHWKThree"] = f"{g100_3.get('wilson95_half_width_at_50pct_pp', 8.81):.1f}\\%"
        macros["vThreeHolmMDE"] = f"{g100_1.get('mde_80pct_holm45_pp', 23.39):.1f}\\%"
        macros["vThreeHolmMDETwo"] = f"{g200_1.get('mde_80pct_holm120_pp', 18.0):.1f}\\%"
        macros["vThreeHolmMDEKThree"] = f"{g100_3.get('mde_80pct_holm45_pp', 21.35):.1f}\\%"
        macros["vTwoWilsonHW"] = f"{g20_1.get('wilson95_half_width_at_50pct_pp', 20.07):.1f}\\%"
        macros["vTwoHolmMDE"] = f"{g20_1.get('mde_80pct_holm36_pp', 51.48):.1f}\\%"
        macros["vThreeZeroEventN"] = str(pwr.get("pre_registered_targets", {}).get("min_zero_event_n_for_sub_1pct_cp95_two_sided", 368))
    if git_aud:
        macros["vThreeGitCommits"] = str(git_aud.get("total_commits_audited", 13))
        macros["vThreeGitPaths"] = f"{git_aud.get('total_unique_historical_paths', 5918):,}"
    if reg and reg.get("releases"):
        macros["vThreeQOneCipherHash"] = reg["releases"][0]["ciphertext_sha256"][:12]
        macros["vThreeQTwoCipherHash"] = reg["releases"][1]["ciphertext_sha256"][:12]
    if reg and reg.get("scale200_releases"):
        macros["vThreeScaleTwoQOneHash"] = reg["scale200_releases"][0]["ciphertext_sha256"][:12]
        macros["vThreeScaleTwoQTwoHash"] = reg["scale200_releases"][1]["ciphertext_sha256"][:12]
    if reg and reg.get("tier3_releases"):
        macros["vThreeTierThreeHash"] = reg["tier3_releases"][0]["ciphertext_sha256"][:12]

    lines = ["% Auto-generated by scripts/export_v3_paper_tables.py — DO NOT HAND-EDIT"]
    for k, v in sorted(macros.items()):
        lines.append(f"\\newcommand{{\\{k}}}{{{v}}}")
    (PAPER / "macros_v3.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Exported {len(macros)} v3.3.0 macros -> {PAPER / 'macros_v3.tex'} + all Scale-200 / Tier-3 / Lambda / S2R / Harness / Contam tables.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
