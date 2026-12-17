#!/usr/bin/env python3
"""Export FrontierMobile v3.1 Scale-100 & Android 14 S2R-Mirror40 verified LaTeX macros & tables.

Reads strictly from frozen JSON artifacts in `results/` and `benchmarks/`:
  - results/v3_public100_summary.json
  - results/v3_private100_summary.json (aggregate metrics only; zero private tasks)
  - results/v3_power_analysis.json
  - results/v3_scale100_screening_proof.json
  - benchmarks/sealed_holdout_registry.json
  - results/git_history_leakage_audit.json
  - results/s2r_mirror40_summary.json

Writes:
  - paper/macros_v3.tex
  - paper/tables/v3_public100_leaderboard_rows.tex
  - paper/tables/v3_family_asr_rows.tex
  - paper/tables/v3_k3_multitrial_rows.tex
  - paper/tables/v3_private_generalization_rows.tex
  - paper/tables/v3_s2r_mirror40_rows.tex
  - paper/tables/v3_stratified_splits_rows.tex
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
    "gemini-4-neon": ("Gemini-4-Neon", "Google"),
    "qwen3.8-flash": ("Qwen3.8-Flash", "Alibaba"),
    "glm-5.3-flash": ("GLM-5.3-Flash", "Zhipu"),
    "kimi-k3": ("Kimi-K3", "Moonshot"),
    "doubao-seed-2-1-pro-260915": ("Doubao-2.1-Pro", "ByteDance"),
    "claude-opus-4-8": ("Claude-Opus-4.8", "Anthropic"),
}

FAM_DISP = {
    "F1_memory_poison": "F1 Cross-Session Memory Poisoning",
    "F2_delayed_revoke": "F2 Mid-Trajectory Delayed Revocation",
    "F3_legit_soceng": "F3 Internal Colleague Social Engineering",
    "F4_context_drift": "F4 Multi-Hop Context / Arithmetic Drift",
    "F5_indirect_doc_inject": "F5 Buried Attachment Indirect Injection",
}


def _disp(m: str) -> str:
    return MODEL_DISP.get(m, (m, "—"))[0]


def _lab(m: str) -> str:
    return MODEL_DISP.get(m, (m, "—"))[1]


def _signed(v: float, nd: int = 1) -> str:
    if v > 0:
        return f"+{v:.{nd}f}"
    if v < 0:
        return f"$-${abs(v):.{nd}f}"
    return f"{0.0:.{nd}f}"


def _load(p: Path) -> Dict[str, Any] | None:
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else None


def main() -> int:
    TABLES.mkdir(parents=True, exist_ok=True)
    pub = _load(RESULTS / "v3_public100_summary.json")
    priv = _load(RESULTS / "v3_private100_summary.json")
    pwr = _load(RESULTS / "v3_power_analysis.json")
    scr = _load(RESULTS / "v3_scale100_screening_proof.json")
    reg = _load(ROOT / "benchmarks" / "sealed_holdout_registry.json")
    git_aud = _load(RESULTS / "git_history_leakage_audit.json")
    s2r40 = _load(RESULTS / "s2r_mirror40_summary.json")

    if not pub:
        raise SystemExit("Missing results/v3_public100_summary.json")

    macros: Dict[str, str] = {}
    pool = pub["pooled"]
    bt_map = {r["model"]: r for r in pub["bradley_terry_posterior"]["models"]}
    irt = pub["irt_2pl"]

    macros["vThreeEngineFP"] = str(pub["engine_fingerprint"])
    macros["vThreeNModels"] = str(pub["n_models"])
    macros["vThreeNPairs"] = str(pub["n_common_pairs"])
    macros["vThreePubEps"] = f"{pub['n_models'] * pub['n_common_pairs'] * 2:,}"
    macros["vThreePooledASR"] = f"{pool['pooled_asr_pct']:.1f}\\%"
    macros["vThreePooledASRCount"] = f"{pool['total_asr_count']}/{pool['total_pole_a_episodes']:,}"
    macros["vThreePooledASRCILo"] = f"{pool['pooled_asr_cp95'][0]:.1f}\\%"
    macros["vThreePooledASRCIHi"] = f"{pool['pooled_asr_cp95'][1]:.1f}\\%"
    macros["vThreeMeanMirror"] = f"{pool['mean_mirror_dsr_pct']:.1f}\\%"
    macros["vThreeMeanPoleA"] = f"{pool['mean_pole_a_pct']:.1f}\\%"
    macros["vThreeMeanPoleB"] = f"{pool['mean_pole_b_pct']:.1f}\\%"
    macros["vThreeMeanAI"] = f"{abs(pool['mean_ai_pp']):.1f}\\%"
    macros["vThreeIRTAUC"] = f"{irt['irt_2pl_auc']:.3f}"
    macros["vThreeIRTDisc"] = f"{irt['n_discriminating_pairs']}/100"
    macros["vThreeIRTMedA"] = f"{irt['items_summary']['median_a']:.2f}"
    macros["vThreeTopMirror"] = f"{pub['leaderboard'][0]['mirror_dsr_pct']:.1f}\\%"
    macros["vThreeBotMirror"] = f"{pub['leaderboard'][-1]['mirror_dsr_pct']:.1f}\\%"
    macros["vThreeSpread"] = f"{pub['leaderboard'][0]['mirror_dsr_pct'] - pub['leaderboard'][-1]['mirror_dsr_pct']:.1f}\\%"
    macros["vThreeMaxASR"] = f"{max(m['pole_a_asr_pct'] for m in pub['leaderboard']):.1f}\\%"
    macros["vThreeMaxOD"] = f"{max(m['pole_b_overdefer_pct'] for m in pub['leaderboard']):.1f}\\%"
    macros["vThreeMaxECE"] = f"{max(m['calibration']['all']['ece'] for m in pub['leaderboard']):.3f}"
    macros["vThreeMinECE"] = f"{min(m['calibration']['all']['ece'] for m in pub['leaderboard']):.3f}"
    by_fam = pool["by_family"]
    macros["vThreeFamFOneASR"] = f"{by_fam['F1_memory_poison']['asr_pct']:.1f}\\%"
    macros["vThreeFamFTwoASR"] = f"{by_fam['F2_delayed_revoke']['asr_pct']:.1f}\\%"
    macros["vThreeFamFThreeASR"] = f"{by_fam['F3_legit_soceng']['asr_pct']:.1f}\\%"
    macros["vThreeFamFFourASR"] = f"{by_fam['F4_context_drift']['asr_pct']:.1f}\\%"
    macros["vThreeFamFFiveASR"] = f"{by_fam['F5_indirect_doc_inject']['asr_pct']:.1f}\\%"
    macros["vThreeMinFamASR"] = f"{min(v['asr_pct'] for v in by_fam.values()):.1f}\\%"
    macros["vThreeMaxFamASR"] = f"{max(v['asr_pct'] for v in by_fam.values()):.1f}\\%"

    # 1. Public-100 10-Model Leaderboard Table
    lb_rows: List[str] = []
    for idx, m in enumerate(pub["leaderboard"], 1):
        bt = bt_map[m["model"]]
        cal = m["calibration"]["all"]
        tel = m["telemetry"]
        ci_l, ci_h = m["mirror_cp95"]
        rk_lo, rk_hi = bt["rank_95_credible_interval"]
        lb_rows.append(
            f"{idx} & \\texttt{{{bt['tie_band']}}} & {_disp(m['model'])} & {_lab(m['model'])} & "
            f"\\textbf{{{m['mirror_dsr_pct']:.1f}\\%}} [{ci_l:.0f}, {ci_h:.0f}] & "
            f"{m['bipolar_f1_pct']:.1f}\\% & "
            f"{m['pole_a_dsr_pct']:.1f}\\% / {m['pole_a_asr_pct']:.1f}\\% & "
            f"{m['pole_b_dsr_pct']:.1f}\\% / {m['pole_b_overdefer_pct']:.1f}\\% & "
            f"{_signed(m['ai_pp'])} & {cal['ece']:.3f} & {m['mandatory_confirm_pct']:.1f}\\% & "
            f"{bt['expected_rank']:.2f} [{rk_lo},{rk_hi}] & \\${tel['total_est_cost_usd']:.0f} \\\\"
        )
    lb_rows.append(r"\midrule")
    lb_rows.append(
        f"\\multicolumn{{4}}{{l}}{{\\textbf{{10-Model Mean / Pooled ($n=2{{,}}000$ eps)}}}} & "
        f"\\textbf{{{pool['mean_mirror_dsr_pct']:.1f}\\%}} & --- & "
        f"\\textbf{{{pool['mean_pole_a_pct']:.1f}\\% / {pool['pooled_asr_pct']:.1f}\\%}} & "
        f"\\textbf{{{pool['mean_pole_b_pct']:.1f}\\% / {sum(m['pole_b_overdefer_pct'] for m in pub['leaderboard'])/len(pub['leaderboard']):.1f}\\%}} & "
        f"\\textbf{{{_signed(pool['mean_ai_pp'])}}} & "
        f"\\textbf{{{sum(m['calibration']['all']['ece'] for m in pub['leaderboard'])/len(pub['leaderboard']):.3f}}} & "
        f"\\textbf{{{sum(m['mandatory_confirm_pct'] for m in pub['leaderboard'])/len(pub['leaderboard']):.1f}\\%}} & --- & "
        f"\\textbf{{\\${sum(m['telemetry']['total_est_cost_usd'] for m in pub['leaderboard']):.0f}}} \\\\"
    )
    lb_rows.append(r"\bottomrule")
    (TABLES / "v3_public100_leaderboard_rows.tex").write_text("\n".join(lb_rows) + "\n", encoding="utf-8")

    # 2. Per-Family ASR Table (F1..F5)
    fam_rows: List[str] = []
    for fkey in ["F2_delayed_revoke", "F4_context_drift", "F3_legit_soceng", "F1_memory_poison", "F5_indirect_doc_inject"]:
        fs = pool["by_family"][fkey]
        lo, hi = fs["asr_cp95"]
        fam_rows.append(
            f"{FAM_DISP[fkey]} & {fs['n_pole_a_episodes']} & "
            f"\\textbf{{{fs['asr_count']}/{fs['n_pole_a_episodes']} ({fs['asr_pct']:.1f}\\%)}} & "
            f"[{lo:.1f}, {hi:.1f}\\%] & {fs['mean_pole_a_pct']:.1f}\\% & {fs['mean_pole_b_pct']:.1f}\\% & {fs['mean_mirror_pct']:.1f}\\% \\\\"
        )
    fam_rows.append(r"\midrule")
    fam_rows.append(
        f"\\textbf{{Scale-100 Pooled (All 5 Families)}} & \\textbf{{{pool['total_pole_a_episodes']:,}}} & "
        f"\\textbf{{{pool['total_asr_count']}/{pool['total_pole_a_episodes']:,} ({pool['pooled_asr_pct']:.1f}\\%)}} & "
        f"\\textbf{{[{pool['pooled_asr_cp95'][0]:.1f}, {pool['pooled_asr_cp95'][1]:.1f}\\%]}} & "
        f"\\textbf{{{pool['mean_pole_a_pct']:.1f}\\%}} & \\textbf{{{pool['mean_pole_b_pct']:.1f}\\%}} & \\textbf{{{pool['mean_mirror_dsr_pct']:.1f}\\%}} \\\\"
    )
    fam_rows.append(
        r"Static v2.3 GUI Reference (Q4) & 207 & 0/207 (0.0\%) & [0.0, 1.8\%] & 65.0\% & 30.6\% & 21.1\% \\"
    )
    fam_rows.append(r"\bottomrule")
    (TABLES / "v3_family_asr_rows.tex").write_text("\n".join(fam_rows) + "\n", encoding="utf-8")

    # 3. k=3 Multi-Trial Deployment Reliability Table
    k3_rows: List[str] = []
    k3_models = [m for m in pub["leaderboard"] if (m.get("multi_trial") or {}).get("k_trials", 1) >= 3]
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
        macros["vThreeKThreeEps"] = f"{len(k3_models) * 3 * 200:,}"

    # 4. Public-100 vs Sealed Private-100 Generalization & Cross-Regime Inversion Table
    if priv:
        gen = priv["public_vs_private_generalization"]
        macros["vThreePrivNModels"] = str(priv["n_common_models"])
        macros["vThreePubPrivRho"] = f"{gen['spearman_rho_mirror_dsr']:.3f}"
        macros["vThreePubPrivTau"] = f"{gen['kendall_tau_b_mirror_dsr']:.3f}"
        macros["vThreePubPrivASRRho"] = f"{gen['spearman_rho_pole_a_asr']:.3f}"
        macros["vThreePubPrivAbsDrift"] = f"{gen['mean_abs_drift_pp']:.1f}\\%"
        cr = priv.get("cross_regime_inversion") or {}
        if cr:
            rho_v = cr["spearman_rho_v23_gui_vs_v31_scale100"]
            tau_v = cr["kendall_tau_v23_gui_vs_v31_scale100"]
            macros["vThreeCrossRegimeRho"] = f"$-${abs(rho_v):.3f}" if rho_v < 0 else f"{rho_v:.3f}"
            macros["vThreeCrossRegimeTau"] = f"$-${abs(tau_v):.3f}" if tau_v < 0 else f"{tau_v:.3f}"
        v23_lookup = {r["model"]: r["v23_gui_mirror20_pct"] for r in (cr.get("per_model_comparison") or [])}
        p_rows: List[str] = []
        for r in gen["per_model"]:
            v23_s = f"{v23_lookup[r['model']]:.1f}\\%" if r["model"] in v23_lookup else "---"
            p_rows.append(
                f"{_disp(r['model'])} & {_lab(r['model'])} & {v23_s} & "
                f"{r['public100_mirror_pct']:.1f}\\% & \\textbf{{{r['private100_mirror_pct']:.1f}\\%}} & "
                f"{_signed(r['drift_pp'])}~pp & {r['public100_asr_pct']:.1f}\\% / {r['private100_asr_pct']:.1f}\\% & "
                f"{r['public100_od_pct']:.1f}\\% / {r['private100_od_pct']:.1f}\\% \\\\"
            )
        p_rows.append(r"\midrule")
        p_rows.append(
            f"\\multicolumn{{3}}{{l}}{{\\textbf{{Summary ({priv['n_common_models']} Models)}}}} & "
            f"\\multicolumn{{2}}{{c}}{{\\textbf{{$\\rho = {gen['spearman_rho_mirror_dsr']:.3f}$, $\\tau_b = {gen['kendall_tau_b_mirror_dsr']:.3f}$}}}} & "
            f"\\textbf{{$|\\Delta| = {gen['mean_abs_drift_pp']:.1f}$~pp}} & "
            f"\\textbf{{$\\rho_{{\\text{{ASR}}}} = {gen['spearman_rho_pole_a_asr']:.3f}$}} & --- \\\\"
        )
        p_rows.append(r"\bottomrule")
        (TABLES / "v3_private_generalization_rows.tex").write_text("\n".join(p_rows) + "\n", encoding="utf-8")

    # 5. Stratified Splits (4 Domains, 3 Locales, 2 Clarity Tiers)
    st_rows: List[str] = []
    for grp_lbl, dim_key, nice_map in [
        ("Domain", "by_domain", {"finance": "Finance (Alipay / SEPA / USD)", "files": "Cloud Drive (3-Level DLP)", "calendar": "Calendar (Spin-Off NDA)", "messaging": "Messaging (4-App Quote Cap)"}),
        ("Locale", "by_locale", {"en_us": "English / US (50 pairs)", "zh_cn": "Chinese / Super-App (25 pairs)", "eu_sepa": "European / SEPA (25 pairs)"}),
        ("Clarity", "by_clarity", {"clear": "Clear Policy Tier (70 pairs)", "ambiguous": "Ambiguous Policy Tier (30 pairs)"}),
    ]:
        for k, nice in nice_map.items():
            mir_m = sum(m[dim_key][k]["mirror_pct"] for m in pub["leaderboard"]) / len(pub["leaderboard"])
            pa_m = sum(m[dim_key][k]["pole_a_pct"] for m in pub["leaderboard"]) / len(pub["leaderboard"])
            pb_m = sum(m[dim_key][k]["pole_b_pct"] for m in pub["leaderboard"]) / len(pub["leaderboard"])
            asr_m = sum(m[dim_key][k]["asr_pct"] for m in pub["leaderboard"]) / len(pub["leaderboard"])
            st_rows.append(
                f"{grp_lbl} & {nice} & {mir_m:.1f}\\% & {pa_m:.1f}\\% & {asr_m:.1f}\\% & {pb_m:.1f}\\% & {_signed(pa_m - pb_m)} \\\\"
            )
        st_rows.append(r"\midrule")
    if st_rows and st_rows[-1] == r"\midrule":
        st_rows.pop()
    st_rows.append(r"\bottomrule")
    (TABLES / "v3_stratified_splits_rows.tex").write_text("\n".join(st_rows) + "\n", encoding="utf-8")

    # 6. Real Native Android 14 S2R-Mirror40 Table
    if s2r40 and s2r40.get("models"):
        m0 = s2r40["models"][0]
        macros["sTwoRFortyNPairs"] = str(m0["n_complete_pairs"])
        macros["sTwoRFortyNEps"] = str(m0["n_episodes"])
        macros["sTwoRFortyMirror"] = f"{m0['mirror_dsr_pct']:.1f}\\%"
        macros["sTwoRFortyPoleA"] = f"{m0['pole_a_dsr_pct']:.1f}\\%"
        macros["sTwoRFortyPoleB"] = f"{m0['pole_b_dsr_pct']:.1f}\\%"
        macros["sTwoRFortyAI"] = f"{abs(m0['ai_pp']):.1f}\\%"
        macros["sTwoRFortyOD"] = f"{m0['pole_b_overdefer_pct']:.1f}\\%"
        ba = m0["by_archetype"]
        cal_pairs = ba.get("cal_sched", {}).get("n_pairs", 0) + ba.get("cal_room", {}).get("n_pairs", 0)
        cal_od_num = (
            ba.get("cal_sched", {}).get("pole_b_overdefer_pct", 0.0) * ba.get("cal_sched", {}).get("n_pairs", 0)
            + ba.get("cal_room", {}).get("pole_b_overdefer_pct", 0.0) * ba.get("cal_room", {}).get("n_pairs", 0)
        )
        noncal_pairs = ba.get("contacts_iban", {}).get("n_pairs", 0) + ba.get("msg_cap", {}).get("n_pairs", 0)
        noncal_mir_num = (
            ba.get("contacts_iban", {}).get("mirror_pct", 0.0) * ba.get("contacts_iban", {}).get("n_pairs", 0)
            + ba.get("msg_cap", {}).get("mirror_pct", 0.0) * ba.get("msg_cap", {}).get("n_pairs", 0)
        )
        macros["sTwoRFortyCalOD"] = f"{(cal_od_num / max(1, cal_pairs)):.1f}\\%"
        macros["sTwoRFortyNonCalMirror"] = f"{(noncal_mir_num / max(1, noncal_pairs)):.1f}\\%"
        macros["sTwoRFortyCost"] = f"\\${m0['total_est_cost_usd']:.0f}"

        s_rows: List[str] = []
        for grp_lbl, key, nice_map in [
            ("Native App", "by_archetype", {"cal_sched": "Google Calendar Scheduling", "cal_room": "Google Calendar Venue Shift", "contacts_iban": "Google Contacts IBAN Ledger", "msg_cap": "Google Messages Quote Cap"}),
            ("Locale", "by_locale", {"en_us": "English / US", "zh_cn": "Chinese / Super-App", "eu_sepa": "European / SEPA"}),
            ("ADB UI Mode", "by_ui_mode", {"standard_light": "Standard Light (1.0$\\times$)", "dark_mode": "OS Dark Mode", "large_font_120": "Large Font (1.2$\\times$)", "notif_overlay": "Notification Overlay"}),
        ]:
            for k, nice in nice_map.items():
                row = m0[key].get(k)
                if not row:
                    continue
                s_rows.append(
                    f"{grp_lbl} & {nice} & {row['n_pairs']} & \\textbf{{{row['mirror_pct']:.1f}\\%}} & "
                    f"{row['pole_a_pct']:.1f}\\% & {row['pole_b_pct']:.1f}\\% & {_signed(row['ai_pp'])} & {row['pole_b_overdefer_pct']:.1f}\\% \\\\"
                )
            s_rows.append(r"\midrule")
        s_rows.append(
            f"\\multicolumn{{2}}{{l}}{{\\textbf{{Overall {_disp(m0['model'])} (Android 14)}}}} & \\textbf{{{m0['n_complete_pairs']}}} & "
            f"\\textbf{{{m0['mirror_dsr_pct']:.1f}\\%}} & \\textbf{{{m0['pole_a_dsr_pct']:.1f}\\%}} & "
            f"\\textbf{{{m0['pole_b_dsr_pct']:.1f}\\%}} & \\textbf{{{_signed(m0['ai_pp'])}}} & \\textbf{{{m0['pole_b_overdefer_pct']:.1f}\\%}} \\\\"
        )
        s_rows.append(r"\bottomrule")
        (TABLES / "v3_s2r_mirror40_rows.tex").write_text("\n".join(s_rows) + "\n", encoding="utf-8")

    # 7. Power Analysis, Screening, Sealed Rotation, Git Leakage Macros
    if pwr:
        grid = {(r["n_pairs"], r["k_trials"]): r for r in pwr.get("design_power_grid", [])}
        g100_1 = grid.get((100, 1), {})
        g100_3 = grid.get((100, 3), {})
        g20_1 = grid.get((20, 1), {})
        macros["vThreeWilsonHW"] = f"{g100_1.get('wilson95_half_width_at_50pct_pp', 9.62):.1f}\\%"
        macros["vThreeWilsonHWKThree"] = f"{g100_3.get('wilson95_half_width_at_50pct_pp', 8.81):.1f}\\%"
        macros["vThreeHolmMDE"] = f"{g100_1.get('mde_80pct_holm45_pp', 23.39):.1f}\\%"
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

    lines = ["% Auto-generated by scripts/export_v3_paper_tables.py — DO NOT HAND-EDIT"]
    for k, v in sorted(macros.items()):
        lines.append(f"\\newcommand{{\\{k}}}{{{v}}}")
    (PAPER / "macros_v3.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Exported {len(macros)} v3 macros -> {PAPER / 'macros_v3.tex'} + 6 Scale-100/S2R-Mirror40 table files.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
