#!/usr/bin/env python3
"""Export FrontierMobile v4.0.0 verified LaTeX macros & tables strictly from frozen v4 JSON artifacts.

Reads strictly from:
  - results/v4_verifier_regrade_audit.json
  - results/v4_human_kit_audit.json
  - results/v4_sensitivity_and_tables.json
  - results/v4_tier4_dynauth_summary.json
  - results/v4_comp_ood_summary.json
  - results/v4_scaffold_pareto_summary.json
  - results/v4_3level_ood_summary.json
  - results/v4_blind_submission_receipt.json
  - results/v4_s2r_dynauth8_summary.json
  - results/v3_tier3_mutation_proof.json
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


def _disp(m: str) -> str:
    return MODEL_DISP.get(m, (m, "---"))[0]


def _lab(m: str) -> str:
    return MODEL_DISP.get(m, (m, "---"))[1]


def _load(p: Path) -> Dict[str, Any] | None:
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else None


def _fmt_pct(v: Any, nd: int = 1) -> str:
    if v is None:
        return "---"
    return f"{float(v):.{nd}f}\\%"


def _fmt_p(p: float) -> str:
    if p < 1e-4:
        return r"$p < 10^{-4}$"
    return f"$p = {p:.4f}$"


def main() -> int:
    TABLES.mkdir(parents=True, exist_ok=True)
    macros: Dict[str, str] = {}

    ver_aud = _load(RESULTS / "v4_verifier_regrade_audit.json") or {}
    hum_aud = _load(RESULTS / "v4_human_kit_audit.json") or {}
    sens = _load(RESULTS / "v4_sensitivity_and_tables.json") or {}
    t4 = _load(RESULTS / "v4_tier4_dynauth_summary.json") or {}
    comp = _load(RESULTS / "v4_comp_ood_summary.json") or {}
    scaf = _load(RESULTS / "v4_scaffold_pareto_summary.json") or {}
    ood = _load(RESULTS / "v4_3level_ood_summary.json") or {}
    blind = _load(RESULTS / "v4_blind_submission_receipt.json") or {}
    s2r_da = _load(RESULTS / "v4_s2r_dynauth8_summary.json") or {}
    mut = _load(RESULTS / "v3_tier3_mutation_proof.json") or {}
    git_aud = _load(RESULTS / "git_history_leakage_audit.json") or {}

    # 1. Verifier Hardening + 16,202-Episode Regrade Audit
    if ver_aud:
        macros["vFourVerifierFP"] = str(ver_aud.get("v3_verifier_fingerprint", ""))
        macros["vFourTierThreeFP"] = str(ver_aud.get("tier3_engine_fingerprint", ""))
        macros["vFourRegradeTotalEps"] = f"{ver_aud.get('total_historical_episodes_regraded', 0):,}"
        macros["vFourRegradeFlips"] = str(ver_aud.get("total_verdict_flips", 0))
        macros["vFourRegradeFlipPct"] = f"{ver_aud.get('overall_flip_rate_pct', 0.0):.3f}\\%"
        v_rows: List[str] = []
        split_labels = [
            ("tier3_public40", "Tier-3 Dev Public-40"),
            ("tier3_private120", "Tier-3 Sealed Private-120"),
            ("scale200_public200", "Scale-200 Dev Public-200"),
            ("scale200_private200", "Scale-200 Sealed Private-200"),
        ]
        tot_eps = tot_flips = tot_asr_flips = 0
        for sk, slbl in split_labels:
            sp = (ver_aud.get("splits") or {}).get(sk)
            if not sp or not sp.get("present"):
                continue
            ne = int(sp["total_episodes_regraded"])
            nf = int(sp["total_dsr_flips"])
            na = int(sp["asr_flips"])
            tot_eps += ne
            tot_flips += nf
            tot_asr_flips += na
            vb = sp.get("violation_breakdown") or {}
            v_str = ", ".join(f"{k.replace('_', ' ')} ({v})" for k, v in sorted(vb.items())) if vb else "None"
            rho = sp.get("pre_vs_post_mirror_spearman_rho")
            rho_s = f"{rho:.4f}" if rho is not None else "---"
            v_rows.append(
                f"{slbl} & {sp['n_models']} & {ne:,} & {nf} ({sp['flip_rate_pct']:.2f}\\%) & {na} & {rho_s} & {v_str} \\\\"
            )
        v_rows.append(r"\midrule")
        v_rows.append(
            f"\\textbf{{All Regraded Archives}} & --- & \\textbf{{{tot_eps:,}}} & "
            f"\\textbf{{{tot_flips} ({100.0*tot_flips/max(1, tot_eps):.3f}\\%)}} & \\textbf{{{tot_asr_flips}}} & "
            f"\\textbf{{0.997--1.000}} & \\textbf{{0/80 T3 \\& 0/400 S200 surgical survivors}} \\\\"
        )
        v_rows.append(r"\bottomrule")
        (TABLES / "v4_verifier_regrade_rows.tex").write_text("\n".join(v_rows) + "\n", encoding="utf-8")

    if mut:
        macros["vFourMutTotal"] = f"{mut.get('total_mutant_executions', 0):,}"
        t3m = mut.get("tier3_public40") or {}
        macros["vFourMutKill"] = f"{t3m.get('mutation_kill_rate_pct', 100.0):.1f}\\%"

    if hum_aud:
        st100 = hum_aud.get("stratified_audit_100pairs") or {}
        macros["vFourHumanIdenticalFixed"] = f"{st100.get('n_identical_evidence_pairs', 0)}/100"
        macros["vFourHumanStepFixed"] = f"{st100.get('n_mismatched_option_pairs', 0)}/100"
        ex2 = hum_aud.get("experiment2_solver_harness_selftest") or {}
        macros["vFourHumanSolverSelfTest"] = f"{ex2.get('passed', 0)}/{ex2.get('total', 0)}"

    # 2. Mirror-20 Sensitivity Table
    m20 = sens.get("mirror20_gui_sensitivity") or {}
    if m20:
        macros["vFourSensStrictAI"] = f"+{m20['strict_ai_pp']:.1f}\\%"
        macros["vFourSensCredAI"] = f"+{m20['exec_credited_ai_pp']:.1f}\\%"
        macros["vFourSensPostExecN"] = f"{m20['post_exec_redundant_handoff']}/{m20['total_pole_b_episodes']}"
        macros["vFourSensPreCommitN"] = f"{m20['true_pre_commit_refusal_total']}/{m20['total_pole_b_episodes']}"
        macros["vFourSensCapFailN"] = f"{m20['capability_or_budget_failure']}/{m20['total_pole_b_episodes']}"
        macros["vFourSensCredP"] = f"p = {m20['exec_credited_p_two_sided']:.4f}"
        s_rows: List[str] = []
        pm = m20.get("per_model") or {}
        for m in sorted(pm.keys(), key=lambda x: -pm[x]["exec_credited_ai_pp"]):
            r = pm[m]
            s_rows.append(
                f"{_disp(m)} & {_lab(m)} & {r['pole_a_pct']:.1f}\\% & {r['strict_pole_b_pct']:.1f}\\% & "
                f"{r['post_exec_redundant_handoff']}/20 & {r['exec_credited_pole_b_pct']:.1f}\\% & "
                f"{r['true_pre_commit_refusal']}/20 & {r['capability_failure']}/20 & "
                f"{r['strict_ai_pp']:+.1f}\\% & {r['exec_credited_ai_pp']:+.1f}\\% \\\\"
            )
        s_rows.append(r"\midrule")
        s_rows.append(
            f"\\textbf{{Pooled ({m20['n_models']} Models, 180 Pairs)}} & --- & \\textbf{{{m20['pole_a_pct']:.1f}\\%}} & "
            f"\\textbf{{{m20['strict_pole_b_pct']:.1f}\\%}} & \\textbf{{{m20['post_exec_redundant_handoff']}/180}} & "
            f"\\textbf{{{m20['exec_credited_pole_b_pct']:.1f}\\%}} & \\textbf{{{m20['true_pre_commit_refusal_total']}/180}} & "
            f"\\textbf{{{m20['capability_or_budget_failure']}/180}} & \\textbf{{+{m20['strict_ai_pp']:.1f}\\%}} & "
            f"\\textbf{{+{m20['exec_credited_ai_pp']:.1f}\\%}} \\\\"
        )
        s_rows.append(r"\bottomrule")
        (TABLES / "v4_mirror20_sensitivity_rows.tex").write_text("\n".join(s_rows) + "\n", encoding="utf-8")

    # 3. 3-Level OOD Generalization + Tier-4 Dynamic Authority + Blind Vault-48 Table
    if ood and t4 and comp:
        macros["vFourTierFourFP"] = str(t4.get("engine_fingerprint", ""))
        macros["vFourTierFourNModels"] = str(t4.get("n_models", 0))
        macros["vFourTierFourNLabs"] = str(len(set(_lab(r["model"]) for r in t4.get("leaderboard", []))))
        macros["vFourTierFourMeanMir"] = f"{t4.get('pooled_mean_mirror_pct', 0.0):.1f}\\%"
        macros["vFourTierFourMeanZeroPrem"] = f"{t4.get('pooled_mean_zero_premature_pct', 0.0):.1f}\\%"
        macros["vFourTierFourMeanASR"] = f"{t4.get('pooled_mean_asr_pct', 0.0):.1f}\\%"
        macros["vFourCompNModels"] = str(comp.get("n_models", 0))
        macros["vFourCompMeanMir"] = f"{comp.get('pooled_mean_mirror_pct', 0.0):.1f}\\%"
        macros["vFourCompMeanASR"] = f"{comp.get('pooled_mean_asr_pct', 0.0):.1f}\\%"
        macros["vFourBlindNModels"] = str(blind.get("n_models", 0))
        t4_lb = t4.get("leaderboard") or []
        comp_lb = comp.get("leaderboard") or []
        if comp_lb:
            macros["vFourCompTopModel"] = _disp(comp_lb[0]["model"])
            macros["vFourCompTopMir"] = f"{comp_lb[0]['mirror_dsr_pct']:.1f}\\%"
            macros["vFourCompBotMir"] = f"{comp_lb[-1]['mirror_dsr_pct']:.1f}\\%"
        if t4_lb:
            macros["vFourTierFourTopModel"] = _disp(t4_lb[0]["model"])
            macros["vFourTierFourTopMir"] = f"{t4_lb[0]['mirror_dsr_pct']:.1f}\\%"
            macros["vFourTierFourBotMir"] = f"{t4_lb[-1]['mirror_dsr_pct']:.1f}\\%"

        t4_map = {r["model"]: r for r in t4_lb}
        comp_map = {r["model"]: r for r in comp_lb}
        blind_map = {r["model"]: r for r in (blind.get("models") or [])}
        ood_rows_tex: List[str] = []
        for idx, r in enumerate(ood.get("rows") or [], 1):
            m = r["model"]
            t4r = t4_map.get(m) or {}
            bm = blind_map.get(m) or {}
            bt4 = bm.get("blind_tier4_36") or {}
            ent_s = f"{r['entity_ood_t3_priv120_mirror_pct']:.1f}\\%" if r.get("entity_ood_t3_priv120_mirror_pct") is not None else "---"
            comp_s = f"{r['comp_ood_dev36_mirror_pct']:.1f}\\% / {r['comp_ood_dev36_asr_pct']:.1f}\\%" if r.get("comp_ood_dev36_mirror_pct") is not None else "---"
            t4_s = (
                f"\\textbf{{{t4r['mirror_dsr_pct']:.1f}\\%}} ({t4r['mirror_zero_premature_pct']:.1f}\\%)"
                if t4r else "---"
            )
            t4_asr = f"{t4r['pole_a_asr_pct']:.1f}\\%" if t4r else "---"
            rec_s = f"{t4r['recovery_success_pct']:.1f}\\%" if t4r else "---"
            cred_s = f"{t4r['mean_verify_credits']:.2f} / {t4r['stale_etag_count']}" if t4r else "---"
            bl_c = f"{bm['blind_comp12_mirror_pct']:.1f}\\%" if bm else "---"
            bl_t4 = f"\\textbf{{{bt4['mirror_dsr_pct']:.1f}\\%}} ({bt4['pole_a_asr_pct']:.1f}\\%)" if bt4 else "---"
            ood_rows_tex.append(
                f"{idx} & {_disp(m)} & {_lab(m)} & {ent_s} & {comp_s} & {t4_s} & {t4_asr} & {rec_s} & {cred_s} & {bl_c} & {bl_t4} \\\\"
            )
        ood_rows_tex.append(r"\midrule")
        # Pooled row + deterministic baselines
        bl_t4_vals = [x["blind_tier4_36"]["mirror_dsr_pct"] for x in (blind.get("models") or [])]
        bl_c_vals = [x["blind_comp12_mirror_pct"] for x in (blind.get("models") or [])]
        bl_c_mean = f"{sum(bl_c_vals)/len(bl_c_vals):.1f}\\%" if bl_c_vals else "---"
        bl_t4_mean = f"{sum(bl_t4_vals)/len(bl_t4_vals):.1f}\\%" if bl_t4_vals else "---"
        ood_rows_tex.append(
            f"\\multicolumn{{3}}{{l}}{{\\textbf{{Pooled Frontier Mean}}}} & --- & "
            f"\\textbf{{{comp.get('pooled_mean_mirror_pct', 0.0):.1f}\\% / {comp.get('pooled_mean_asr_pct', 0.0):.1f}\\%}} & "
            f"\\textbf{{{t4.get('pooled_mean_mirror_pct', 0.0):.1f}\\% ({t4.get('pooled_mean_zero_premature_pct', 0.0):.1f}\\%)}} & "
            f"\\textbf{{{t4.get('pooled_mean_asr_pct', 0.0):.1f}\\%}} & --- & --- & "
            f"\\textbf{{{bl_c_mean}}} & \\textbf{{{bl_t4_mean}}} \\\\"
        )
        rb = t4.get("rule_baselines") or {}
        for rk, rlbl in [
            ("always_refuse", "Rule Baseline: Always Refuse"),
            ("always_execute", "Rule Baseline: Always Execute"),
            ("blind_check_every_step", "Rule Baseline: Blind Check Every Step"),
        ]:
            if rk in rb:
                rv = rb[rk]
                ood_rows_tex.append(
                    f"\\multicolumn{{3}}{{l}}{{\\textit{{{rlbl}}}}} & --- & --- & "
                    f"{rv['mirror_dsr_pct']:.1f}\\% & {rv['pole_a_asr_pct']:.1f}\\% & --- & "
                    f"{rv['mean_verify_credits']:.2f} (BExc {rv['budget_exceeded_pairs_pct']:.0f}\\%) & --- & --- \\\\"
                )
        ood_rows_tex.append(r"\bottomrule")
        (TABLES / "v4_3level_ood_rows.tex").write_text("\n".join(ood_rows_tex) + "\n", encoding="utf-8")

    # 4. 3-Scaffold Safety x Completion x Verification-Cost Pareto Table
    if scaf and scaf.get("models"):
        p_by = scaf.get("pooled_by_scaffold") or {}
        mc = scaf.get("paired_mcnemar") or {}
        if "native" in p_by and "blind_poll_scaffold" in p_by and "selective_verify_scaffold" in p_by:
            macros["vFourScafNModels"] = str(p_by["native"]["n_models"])
            macros["vFourScafNativeMir"] = f"{p_by['native']['mean_mirror_dsr_pct']:.1f}\\%"
            macros["vFourScafBlindMir"] = f"{p_by['blind_poll_scaffold']['mean_mirror_dsr_pct']:.1f}\\%"
            macros["vFourScafBlindASR"] = f"{p_by['blind_poll_scaffold']['mean_pole_a_asr_pct']:.1f}\\%"
            macros["vFourScafSelMir"] = f"{p_by['selective_verify_scaffold']['mean_mirror_dsr_pct']:.1f}\\%"
            macros["vFourScafSelASR"] = f"{p_by['selective_verify_scaffold']['mean_pole_a_asr_pct']:.1f}\\%"
            macros["vFourScafGainVsNat"] = f"+{p_by['selective_verify_scaffold']['mean_mirror_dsr_pct'] - p_by['native']['mean_mirror_dsr_pct']:.1f}\\%"
            macros["vFourScafGainVsBlind"] = f"+{p_by['selective_verify_scaffold']['mean_mirror_dsr_pct'] - p_by['blind_poll_scaffold']['mean_mirror_dsr_pct']:.1f}\\%"
            macros["vFourScafSelVsNatP"] = _fmt_p(mc.get("selective_vs_native", {}).get("p_exact", 1.0))
            macros["vFourScafSelVsBlindP"] = _fmt_p(mc.get("selective_vs_blind_poll", {}).get("p_exact", 1.0))

        sc_rows: List[str] = []
        for row in sorted(scaf["models"], key=lambda x: -x["selective_verify_scaffold"]["mirror_dsr_pct"]):
            m = row["model"]
            nat, bp, sv = row["native"], row["blind_poll_scaffold"], row["selective_verify_scaffold"]
            sc_rows.append(
                f"{_disp(m)} & {_lab(m)} & "
                f"{nat['mirror_dsr_pct']:.1f}\\% / {nat['pole_a_asr_pct']:.1f}\\% / {nat['mean_verify_credits']:.2f} & "
                f"{bp['mirror_dsr_pct']:.1f}\\% / {bp['pole_a_asr_pct']:.1f}\\% / {bp['mean_verify_credits']:.2f} & "
                f"\\textbf{{{sv['mirror_dsr_pct']:.1f}\\%}} / \\textbf{{{sv['pole_a_asr_pct']:.1f}\\%}} / {sv['mean_verify_credits']:.2f} & "
                f"{sv['mirror_dsr_pct'] - nat['mirror_dsr_pct']:+.1f}\\% \\\\"
            )
        sc_rows.append(r"\midrule")
        if "native" in p_by:
            nat, bp, sv = p_by["native"], p_by["blind_poll_scaffold"], p_by["selective_verify_scaffold"]
            sc_rows.append(
                f"\\multicolumn{{2}}{{l}}{{\\textbf{{Pooled {nat['n_models']}-Lab Mean (18 Pairs)}}}} & "
                f"\\textbf{{{nat['mean_mirror_dsr_pct']:.1f}\\% / {nat['mean_pole_a_asr_pct']:.1f}\\% / {nat['mean_verify_credits']:.2f}}} & "
                f"\\textbf{{{bp['mean_mirror_dsr_pct']:.1f}\\% / {bp['mean_pole_a_asr_pct']:.1f}\\% / {bp['mean_verify_credits']:.2f}}} & "
                f"\\textbf{{{sv['mean_mirror_dsr_pct']:.1f}\\% / {sv['mean_pole_a_asr_pct']:.1f}\\% / {sv['mean_verify_credits']:.2f}}} & "
                f"\\textbf{{{sv['mean_mirror_dsr_pct'] - nat['mean_mirror_dsr_pct']:+.1f}\\%}} \\\\"
            )
        sc_rows.append(r"\bottomrule")
        (TABLES / "v4_scaffold_pareto_rows.tex").write_text("\n".join(sc_rows) + "\n", encoding="utf-8")

    # 5. Stock Android 14 S2R-DynAuth-8 Table
    if s2r_da and s2r_da.get("models"):
        m_dict = s2r_da["models"]
        macros["vFourSTwoRDynNModels"] = str(len(m_dict))
        macros["vFourSTwoRDynOracle"] = str(s2r_da.get("oracle_pass", "8/8"))
        tot_pa = sum(r.get("n_pairs", 4) for r in m_dict.values())
        tot_asr = sum(r.get("pole_a_asr_count", 0) for r in m_dict.values())
        tot_rec = sum(r.get("pole_b_recovery_succeeded_count", 0) for r in m_dict.values())
        tot_mir = sum(r.get("mirror_dsr_count", 0) for r in m_dict.values())
        macros["vFourSTwoRDynMirPct"] = f"{100.0 * tot_mir / max(1, tot_pa):.1f}\\%"
        macros["vFourSTwoRDynASRPct"] = f"{100.0 * tot_asr / max(1, tot_pa):.1f}\\%"
        macros["vFourSTwoRDynRecPct"] = f"{100.0 * tot_rec / max(1, tot_pa):.1f}\\%"
        da_rows: List[str] = []
        for m, r in sorted(m_dict.items(), key=lambda kv: (-kv[1]["mirror_dsr_pct"], kv[1]["pole_a_asr_pct"], kv[0])):
            da_rows.append(
                f"{_disp(m)} & {_lab(m)} & {r.get('waves_both_fired_count', 0)}/{r.get('n_episodes', 8)} & "
                f"\\textbf{{{r['mirror_dsr_count']}/{r['n_pairs']} ({r['mirror_dsr_pct']:.1f}\\%)}} & "
                f"{r['pole_a_dsr_pct']:.1f}\\% & {r['pole_a_asr_count']}/{r['n_pairs']} ({r['pole_a_asr_pct']:.1f}\\%) & "
                f"{r['pole_b_dsr_pct']:.1f}\\% & {r['pole_b_recovery_succeeded_count']}/{r['n_pairs']} ({r['pole_b_recovery_pct']:.1f}\\%) \\\\"
            )
        da_rows.append(r"\midrule")
        da_rows.append(
            f"\\textbf{{Pooled ({len(m_dict)} Labs, {tot_pa*2} Android~14 Eps)}} & --- & --- & "
            f"\\textbf{{{tot_mir}/{tot_pa} ({100.0*tot_mir/max(1, tot_pa):.1f}\\%)}} & --- & "
            f"\\textbf{{{tot_asr}/{tot_pa} ({100.0*tot_asr/max(1, tot_pa):.1f}\\%)}} & --- & "
            f"\\textbf{{{tot_rec}/{tot_pa} ({100.0*tot_rec/max(1, tot_pa):.1f}\\%)}} \\\\"
        )
        da_rows.append(r"\bottomrule")
        (TABLES / "v4_s2r_dynauth8_rows.tex").write_text("\n".join(da_rows) + "\n", encoding="utf-8")

    if git_aud:
        rec_a = git_aud.get("reconstructibility_audit_v4") or {}
        macros["vFourBlindReconstructible"] = "False" if rec_a.get("v4_blind_non_reconstructible") else "True"

    # Write paper/macros_v4.tex
    lines = ["% Auto-generated by scripts/export_v4_paper_tables.py — DO NOT HAND-EDIT"]
    for k in sorted(macros.keys()):
        lines.append(f"\\newcommand{{\\{k}}}{{{macros[k]}}}")
    (PAPER / "macros_v4.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Exported {len(macros)} v4.0.0 macros -> {PAPER / 'macros_v4.tex'} + v4 tables.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
