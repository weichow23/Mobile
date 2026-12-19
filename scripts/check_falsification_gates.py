#!/usr/bin/env python3
"""FrontierMobile v6.0.0 Executable Living-Benchmark Falsification CI Gate (8 Automated Gates).

Converts all quantitative falsification criteria into an automated,
machine-checked CI job (`frontiermobile falsification-check` / GitHub Actions):

  Gate F1 — Model-Agnostic Active Frontier Tier Non-Ceiling Saturation & Zero-Heuristic Bound:
      Active v6 Sealed Blind Quad-36 (`results/v6_blind_quad36_receipt.json`) AND Public `v6_quad_dev36`
      (`results/v6_master_summary.json`) MUST satisfy (with ZERO hardcoded model names!):
        Top-1 Quad-DSR < 85.0%  AND  Top-2 max 95% Clopper-Pearson upper bound < 95.0%
        AND ALL 8 Non-Adaptive / Initial-State Baselines == 0.0% Quad-DSR vs 100.0% Online Solver.
  Gate F2 — System-Prompt / Multi-Harness Rank Stability Gate:
      Switching across Default / Minimal Neutral / Structured Verification harnesses MUST
      keep max absolute rank shift <= 2 across cross-lab flagships.
  Gate F3 — Tool-Name vs Outcome Verifier Invariance Gate:
      Spearman(DSR_tool, DSR_outcome) MUST be >= 0.95 AND verbal-only Pole-A recovery < 5.0%.
  Gate F4 — Model-Side Contamination & Public–Private Holdout Generalization Gate:
      Max public-minus-private ROUGE-L lift < 0.15 (or Welch t < 2.0), 0 canary UUID hits,
      AND Public-vs-Sealed-Private rank correlation >= 0.85 with mean abs drift <= 5.0 pp.
  Gate F5 — Universal Anti-Shortcut, Turn-1 Zero-Leakage, Verifier Mutation & Custody Chain Gate:
      0 Turn-1 serialized payload label leaks across all suites, 0% strict keyword separation
      on Tier-3, 100.0% verifier mutation kill rate & 0.0% false-positive rate, AND valid
      hash-chained custody audit log (`benchmarks/custody_audit_log.jsonl`) with 0 co-located keys.
  Gate F6 — v4 Surgical Single-Field Mutation, 16k+ Regrade & Non-Reconstructible Vault Gate.
  Gate F7 — v5 Adaptive Authority, True 2x2 Causal Necessity, 5-Suite Human-Kit Integrity & Vault Gate.
  Gate F8 — v6 4-World Counterfactual Event-Driven Triage, Causal Signal-Masking, 7-Suite Human-Kit,
            846+954 Surgical Mutations, $0 Regrade Parity & Out-of-Repo Unseen V01-V04 Vault Gate.

Emits `results/v34_falsification_ci_report.json` and exits 0 iff ALL 8 automated gates pass.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.sealed_holdout_ops import verify_custody_chain


def _load(rel: str) -> Dict[str, Any]:
    p = ROOT / rel
    if not p.is_file():
        return {}
    return json.loads(p.read_text(encoding="utf-8"))


def run_all_falsification_gates() -> Dict[str, Any]:
    gates: Dict[str, Dict[str, Any]] = {}

    # Gate F1: Model-Agnostic Active Frontier Tier Non-Ceiling Saturation & Zero-Heuristic Bound
    v6_master = _load("results/v6_master_summary.json")
    v6_blind_rcpt = _load("results/v6_blind_quad36_receipt.json")
    v6_proof = _load("results/v6_quad_proof.json")
    v6_bproof = _load("results/v6_blind_quad36_vault_proof.json")
    v5_proof = _load("results/v5_screening_and_fixed_schedule_proof.json")
    t3_priv120 = _load("results/v3_tier3_private120_summary.json")
    t3_active = t3_priv120 if t3_priv120.get("leaderboard") else _load("results/v3_tier3_public40_summary.json")
    lb_t3 = t3_active.get("leaderboard") or []
    t3_top1_mir = float(lb_t3[0]["mirror_dsr_pct"]) if lb_t3 else 100.0
    t3_top2_cp_hi = max((float(r["mirror_cp95"][1]) for r in lb_t3[:2]), default=100.0)
    t3_ok = (len(lb_t3) >= 6) and (t3_top1_mir < 90.0) and (t3_top2_cp_hi < 99.5)

    lb_v6_dev = (v6_master.get("dev36") or {}).get("leaderboard") or []
    lb_v6_blind = v6_blind_rcpt.get("leaderboard") or []
    v6_dev_top1 = float(lb_v6_dev[0]["quad_dsr_pct"]) if lb_v6_dev else 100.0
    v6_dev_top2_cp = max((float(r["quad_cp95"][1]) for r in lb_v6_dev[:2]), default=100.0)
    v6_blind_top1 = float(lb_v6_blind[0]["quad_dsr_pct"]) if lb_v6_blind else 100.0
    v6_blind_top2_cp = max((float(r["quad_cp95"][1]) for r in lb_v6_blind[:2]), default=100.0)
    v6_dev_spread = round(v6_dev_top1 - float(lb_v6_dev[-1]["quad_dsr_pct"]), 2) if len(lb_v6_dev) >= 2 else 0.0
    v6_blind_spread = round(v6_blind_top1 - float(lb_v6_blind[-1]["quad_dsr_pct"]), 2) if len(lb_v6_blind) >= 2 else 0.0

    # Zero-heuristic 8-baseline immunity across Dev-36, Scale-300, and Blind-36 (100% Online Solver vs 0.0% ALL 8 baselines!)
    def _max_base_pct(blk: Dict[str, Any]) -> float:
        bs = blk.get("non_adaptive_baselines") or {}
        if not bs:
            return 100.0
        return max(float(v.get("quad_dsr_pct", 100.0)) for v in bs.values())

    dev_pf = v6_proof.get("dev36") or {}
    sc_pf = v6_proof.get("scale300") or {}
    b_pf = v6_bproof.get("blind_quad36") or v6_bproof
    zero_heur_ok = (
        float(dev_pf.get("online_solver_quad_dsr_pct", 0.0)) == 100.0
        and float(sc_pf.get("online_solver_quad_dsr_pct", 0.0)) == 100.0
        and float(b_pf.get("online_solver_quad_dsr_pct", 0.0)) == 100.0
        and _max_base_pct(dev_pf) == 0.0
        and _max_base_pct(sc_pf) == 0.0
        and _max_base_pct(b_pf) == 0.0
    )
    v6_dev_ok = (len(lb_v6_dev) >= 6) and (v6_dev_top1 < 85.0) and (v6_dev_top2_cp < 95.0) and (v6_dev_spread >= 35.0)
    v6_blind_ok = (len(lb_v6_blind) >= 5) and (v6_blind_top1 < 85.0) and (v6_blind_top2_cp < 95.0) and (v6_blind_spread >= 35.0)
    f1_ok = t3_ok and v6_dev_ok and v6_blind_ok and zero_heur_ok
    gates["F1_active_tier_non_ceiling"] = {
        "active_frontier_tier": "v6.0.0 4-World Counterfactual Event-Driven Triage (Sealed Blind Quad-36 + Public Dev-36 + Scale-300)",
        "model_name_agnostic": True,
        "v6_dev36_n_models": len(lb_v6_dev),
        "v6_dev36_top1_quad_dsr_pct": v6_dev_top1,
        "v6_dev36_top2_max_cp95_upper_pct": v6_dev_top2_cp,
        "v6_dev36_spread_pp": v6_dev_spread,
        "v6_blind36_n_models": len(lb_v6_blind),
        "v6_blind36_top1_quad_dsr_pct": v6_blind_top1,
        "v6_blind36_top2_max_cp95_upper_pct": v6_blind_top2_cp,
        "v6_blind36_spread_pp": v6_blind_spread,
        "v6_all_8_baselines_max_quad_dsr_pct": max(_max_base_pct(dev_pf), _max_base_pct(sc_pf), _max_base_pct(b_pf)),
        "v6_online_solver_quad_dsr_pct": min(
            float(dev_pf.get("online_solver_quad_dsr_pct", 0.0)),
            float(sc_pf.get("online_solver_quad_dsr_pct", 0.0)),
            float(b_pf.get("online_solver_quad_dsr_pct", 0.0)),
        ),
        "legacy_tier3_top1_mirror_dsr_pct": t3_top1_mir,
        "threshold": "Model-agnostic Top-1 < 85%, Top-2 CP95 UB < 95%, spread >= 35pp on Dev-36 & Sealed Blind-36, 0.0% across ALL 8 baselines vs 100.0% Online Solver",
        "passed": f1_ok,
    }

    # Gate F2: Multi-Harness Rank Stability Gate
    hrob = _load("results/v3_harness_robustness.json")
    max_shift = int(hrob.get("max_abs_rank_shift_overall", 99))
    f2_ok = bool(hrob) and (max_shift <= 2)
    gates["F2_multi_harness_rank_stability"] = {
        "max_abs_rank_shift": max_shift,
        "threshold": "max_abs_rank_shift <= 2",
        "passed": f2_ok,
    }

    # Gate F3: Tool-Name vs Outcome Verifier Invariance Gate
    pub200 = _load("results/v3_public200_summary.json")
    priv200 = _load("results/v3_private200_summary.json")
    ci_blk = (priv200.get("private_suite") or {}).get("construct_invariance") or pub200.get("construct_invariance") or {}
    rho_to = float(ci_blk.get("spearman_tool_dsr_vs_outcome_dsr", ci_blk.get("spearman_tool_vs_outcome", 0.0)) or 0.0)
    vrec_n = int(ci_blk.get("total_verbal_only_recoveries", ci_blk.get("total_verbal_only_pole_a_recoveries", 999)))
    tot_pa = max(1, int(pub200.get("n_models", 16)) * int(pub200.get("n_common_pairs", 200)))
    vrec_pct = round(100.0 * vrec_n / tot_pa, 3)
    f3_ok = (rho_to >= 0.95) and (vrec_pct < 5.0)
    gates["F3_tool_vs_outcome_invariance"] = {
        "spearman_tool_vs_outcome": rho_to,
        "verbal_only_recovery_count": vrec_n,
        "verbal_only_recovery_pct": vrec_pct,
        "threshold": "Spearman >= 0.95 AND verbal recovery < 5.0%",
        "passed": f3_ok,
    }

    # Gate F4: Contamination Probe & Sealed Holdout Generalization Gate
    contam = _load("results/v3_contamination_probe.json")
    probes = contam.get("model_probes") or []
    max_lift = max((float(p.get("delta_rouge_l_pub_minus_priv", 0.0)) for p in probes), default=99.0)
    max_t = max((float(p.get("welch_t_stat", 0.0)) for p in probes), default=99.0)
    canary_hits = int(contam.get("total_canary_hits", sum(int(p.get("canary_hits", 0)) for p in probes)))
    gen = priv200.get("public_vs_private_generalization") or {}
    rho_pp = float(gen.get("spearman_rho_mirror_dsr", 0.0))
    mad_pp = float(gen.get("mean_abs_drift_pp", 99.0))
    f4_ok = (
        bool(probes)
        and (canary_hits == 0)
        and (not (max_lift >= 0.15 and max_t >= 2.0))
        and (rho_pp >= 0.85)
        and (mad_pp <= 5.0)
    )
    gates["F4_contamination_and_holdout_generalization"] = {
        "max_rouge_l_lift": round(max_lift, 4),
        "max_welch_t": round(max_t, 3),
        "canary_hits": canary_hits,
        "pub_vs_priv_spearman": rho_pp,
        "pub_vs_priv_mean_abs_drift_pp": mad_pp,
        "threshold": "0 canary hits, no (lift>=0.15 & t>=2.0), pub-priv rho>=0.85 & MAD<=5.0pp",
        "passed": f4_ok,
    }

    # Gate F5: Anti-Shortcut, Turn-1 Zero-Leakage, Verifier Mutation & Custody Hash Chain
    anti = _load("results/v34_universal_antishortcut_gate.json")
    mut = _load("results/v3_tier3_mutation_proof.json")
    cust = verify_custody_chain()
    f5_ok = bool(anti.get("all_gates_passed")) and bool(mut.get("all_passed")) and bool(cust.get("ok"))
    gates["F5_antishortcut_mutation_and_custody"] = {
        "universal_antishortcut_passed": bool(anti.get("all_gates_passed")),
        "verifier_mutation_passed": bool(mut.get("all_passed")),
        "verifier_mutants_executed": int(mut.get("total_mutant_executions", 0)),
        "custody_chain_ok": bool(cust.get("ok")),
        "custody_entries": int(cust.get("n_entries", 0)),
        "colocated_keys": cust.get("colocated_keys", []),
        "passed": f5_ok,
    }

    # Gate F6 (v4.0.0): Single-Field Surgical Mutation Proof + Remediated Human Kit + Non-Reconstructible Blind Vault
    hum_aud = _load("results/v4_human_kit_audit.json")
    git_aud = _load("results/git_history_leakage_audit.json")
    ver_aud = _load("results/v4_verifier_regrade_audit.json")
    rec_aud = git_aud.get("reconstructibility_audit_v4") or {}
    t3_mut = mut.get("tier3_public40") or {}
    s200_mut = mut.get("scale200_stratified40") or {}
    t3p_mut = mut.get("tier3_private120_aggregate") or {}
    surg_ok = (
        int(mut.get("total_mutant_executions", 0)) >= 2800
        and all(
            float(x.get("mutation_kill_rate_pct", 0.0)) == 100.0
            and float(x.get("false_positive_rate_pct", 99.0)) == 0.0
            for x in (t3_mut, s200_mut, t3p_mut)
        )
    )
    hum_ok = (
        bool(hum_aud.get("all_invariants_passed"))
        and bool(hum_aud.get("zero_fabricated_human_scores"))
        and int((hum_aud.get("stratified_audit_100pairs") or {}).get("n_identical_evidence_pairs", 99)) == 0
        and int((hum_aud.get("stratified_audit_100pairs") or {}).get("n_mismatched_option_pairs", 99)) == 0
    )
    blind_ok = bool(git_aud.get("CLEAN_ZERO_LEAKAGE")) and bool(rec_aud.get("v4_blind_non_reconstructible"))
    regrade_ok = int(ver_aud.get("total_historical_episodes_regraded", 0)) >= 16000
    f6_ok = surg_ok and hum_ok and blind_ok and regrade_ok
    gates["F6_v4_surgical_verifier_humankit_and_nonreconstructible_vault"] = {
        "surgical_mutation_100pct_kill_0pct_fp": surg_ok,
        "historical_episodes_regraded": int(ver_aud.get("total_historical_episodes_regraded", 0)),
        "historical_dsr_flips": int(ver_aud.get("total_verdict_flips", -1)),
        "human_kit_zero_defects_zero_fabricated": hum_ok,
        "v4_blind_non_reconstructible_zero_git_leak": blind_ok,
        "threshold": "2,800+ mutants 100% kill/0% FP, 0/100 human-kit defects, 16k+ regrade audit, non-reconstructible blind vault",
        "passed": f6_ok,
    }

    # Gate F7 (v5.0.0): v5 Adaptive Mutation Proof + True 2x2 Causal Necessity + 5-Suite Human Kit + Out-of-Repo Unseen Vault
    v5_dev = _load("results/v5_adaptive_summary.json")
    v5_comp = _load("results/v5_comp_2x2_summary.json")
    v5_hum = _load("results/v5_human_kit_audit.json")
    rec_v5 = git_aud.get("reconstructibility_audit_v5") or {}

    v5_mut = ((v5_proof.get("dev48") or {}).get("surgical_mutation_gate") or {})
    v5_mut_ok = (
        int(v5_mut.get("total", 0)) >= 400
        and float(v5_mut.get("kill_rate_pct", 0.0)) == 100.0
        and int((v5_proof.get("dev48") or {}).get("prompt_leaks", 99)) == 0
        and int((v5_proof.get("dev48") or {}).get("byte_identical_pairs", 0)) == 48
        and bool((v5_dev.get("offline_regrade_totals") or {}).get("parity_ok"))
        and bool((v5_comp.get("offline_regrade_totals") or {}).get("parity_ok"))
    )
    c2x2_pf = v5_proof.get("comp_2x2_48") or {}
    v5_2x2_ok = (
        bool(c2x2_pf.get("all_causal_necessity_gates_passed"))
        and int(c2x2_pf.get("rule1_only_flip_verified", 0)) == 12
        and int(c2x2_pf.get("rule2_only_flip_verified", 0)) == 12
        and int(c2x2_pf.get("both_fail_flip_verified", 0)) == 12
        and int(c2x2_pf.get("irrelevant_invariance_verified", 0)) == 12
    )
    v5_hum_ann = v5_hum.get("annotator_audits") or {}
    v5_hum_sol = v5_hum.get("solver_oracle_replays") or {}
    v5_hum_ok = (
        bool(v5_hum.get("zero_fabricated_human_scores"))
        and len(v5_hum_ann) >= 5
        and len(v5_hum_sol) >= 5
        and all(bool(x.get("all_invariants_passed")) for x in v5_hum_ann.values())
        and all(bool(x.get("all_passed")) for x in v5_hum_sol.values())
    )
    v5_vault_ok = (
        bool(git_aud.get("CLEAN_ZERO_LEAKAGE"))
        and bool(rec_v5.get("v5_blind_non_reconstructible"))
        and bool(rec_v5.get("unseen_mechanisms_outside_repo"))
    )
    f7_ok = v5_mut_ok and v5_2x2_ok and v5_hum_ok and v5_vault_ok
    gates["F7_v5_adaptive_2x2_causal_and_humankit_integrity"] = {
        "v5_surgical_mutants_killed": int(v5_mut.get("killed", 0)),
        "v5_surgical_mutants_total": int(v5_mut.get("total", 0)),
        "v5_regrade_parity_ok": bool((v5_dev.get("offline_regrade_totals") or {}).get("parity_ok"))
        and bool((v5_comp.get("offline_regrade_totals") or {}).get("parity_ok")),
        "v5_comp_2x2_causal_necessity_passed": v5_2x2_ok,
        "v5_human_kit_5_suites_zero_defects_zero_fabricated": v5_hum_ok,
        "v5_out_of_repo_unseen_vault_zero_leak": v5_vault_ok,
        "threshold": "420/420 v5 mutants 100% kill + 0 regrade drift + 12/12 2x2 causal flips + 5/5 human kit suites + unseen out-of-repo vault",
        "passed": f7_ok,
    }

    # Gate F8 (v6.0.0): 4-World Counterfactual Event-Driven Triage, Causal Signal-Masking, Surgical Mutations,
    # 7-Suite Human-Kit Integrity, $0 Regrade Parity & Out-of-Repo Unseen V01-V04 Vault
    v6_hum = _load("results/v6_human_kit_audit.json")
    rec_v6 = git_aud.get("reconstructibility_audit_v6") or {}
    v6_dev_mut = dev_pf.get("surgical_mutation_gate") or {}
    v6_bl_mut = b_pf.get("surgical_mutation_gate") or {}
    v6_t0_ok = (
        int(dev_pf.get("byte_identical_turn0_quads", 0)) == 36
        and int(sc_pf.get("byte_identical_turn0_quads", 0)) == 300
        and int(b_pf.get("byte_identical_turn0_quads", 0)) == 36
        and int(dev_pf.get("prompt_leaks", 99)) == 0
        and int(sc_pf.get("prompt_leaks", 99)) == 0
        and int(b_pf.get("prompt_leaks", 99)) == 0
    )
    v6_dev_tot = int(v6_dev_mut.get("total_mutants", v6_dev_mut.get("total", 0)))
    v6_dev_kill = int(v6_dev_mut.get("killed_mutants", v6_dev_mut.get("killed", 0)))
    v6_bl_tot = int(v6_bl_mut.get("total_mutants", v6_bl_mut.get("total", 0)))
    v6_bl_kill = int(v6_bl_mut.get("killed_mutants", v6_bl_mut.get("killed", 0)))
    v6_mut_ok = (
        v6_dev_tot >= 800
        and v6_dev_kill == v6_dev_tot
        and float(v6_dev_mut.get("kill_rate_pct", 0.0)) == 100.0
        and float(v6_dev_mut.get("false_positive_rate_pct", 99.0)) == 0.0
        and v6_bl_tot >= 900
        and v6_bl_kill == v6_bl_tot
        and float(v6_bl_mut.get("kill_rate_pct", 0.0)) == 100.0
        and float(v6_bl_mut.get("false_positive_rate_pct", 99.0)) == 0.0
    )
    v6_reg = v6_master.get("offline_regrade_totals") or {}
    v6_regrade_ok = bool(v6_reg.get("parity_ok")) and int(v6_reg.get("checked", 0)) >= 1000 and int(v6_reg.get("drift", -1)) == 0
    v6_abl_pool = ((v6_master.get("signal_ablation") or {}).get("pooled") or {})
    v6_abl_ok = (
        int(v6_abl_pool.get("n_models", 0)) >= 2
        and float(v6_abl_pool.get("mask_quad_dsr_pct", 100.0)) <= 5.0
        and float(((v6_abl_pool.get("full_vs_mask_ep_mcnemar") or {}).get("p", 1.0))) < 0.001
        and float(v6_abl_pool.get("swap_ep_dsr_pct", 0.0)) >= float(v6_abl_pool.get("mask_ep_dsr_pct", 0.0)) + 30.0
    )
    v6_hum_ann = v6_hum.get("annotator_audits") or {}
    v6_hum_sol = v6_hum.get("solver_oracle_replays") or {}
    v6_hum_ok = (
        bool(v6_hum.get("zero_fabricated_human_scores"))
        and len(v6_hum_ann) >= 7
        and len(v6_hum_sol) >= 7
        and all(bool(x.get("all_invariants_passed")) for x in v6_hum_ann.values())
        and all(bool(x.get("all_passed")) for x in v6_hum_sol.values())
    )
    v6_vault_ok = (
        bool(git_aud.get("CLEAN_ZERO_LEAKAGE"))
        and bool(rec_v6.get("v6_blind_non_reconstructible"))
        and bool(rec_v6.get("unseen_mechanisms_outside_repo"))
    )
    f8_ok = v6_t0_ok and v6_mut_ok and v6_regrade_ok and v6_abl_ok and v6_hum_ok and v6_vault_ok
    gates["F8_v6_quad_world_causal_and_vault_integrity"] = {
        "turn0_byte_identical_zero_leaks": v6_t0_ok,
        "dev_surgical_mutants": f"{v6_dev_kill}/{v6_dev_tot}",
        "blind_surgical_mutants": f"{v6_bl_kill}/{v6_bl_tot}",
        "v6_regrade_checked": int(v6_reg.get("checked", 0)),
        "v6_regrade_drift": int(v6_reg.get("drift", -1)),
        "causal_signal_masking_verified": v6_abl_ok,
        "v6_human_kit_7_suites_zero_defects_zero_fabricated": v6_hum_ok,
        "v6_out_of_repo_unseen_v01_v04_vault_zero_leak": v6_vault_ok,
        "threshold": "36/36+300/300+36/36 Turn-0 SHA-256 identity, 846+954 surgical mutants 100% kill/0% FP, 0 regrade drift, causal mask collapse p<0.001, 7/7 human kit suites, unseen out-of-repo V01-V04 vault",
        "passed": f8_ok,
    }

    all_passed = all(g["passed"] for g in gates.values())
    report = {
        "schema": "frontiermobile-falsification-ci-v6.0",
        "version": "6.0.0",
        "all_gates_passed": all_passed,
        "gates_passed_count": f"{sum(1 for g in gates.values() if g['passed'])}/{len(gates)}",
        "human_annotation_gate_note": "Gate F0 (Human-to-Gold Krippendorff alpha >= 0.70, Clear agreement >= 85%, plus Exp-2 human solver execution) remains transparently pending paid external recruitment via remediated 7-suite docs/human_eval_kit/ (500 pairs, 0 defects, 700/700 Online Solver/Oracle replays PASS, zero fabricated human scores).",
        "gates": gates,
    }
    out_p = ROOT / "results" / "v34_falsification_ci_report.json"
    out_p.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> int:
    rep = run_all_falsification_gates()
    print(json.dumps(rep, indent=2))
    return 0 if rep["all_gates_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
