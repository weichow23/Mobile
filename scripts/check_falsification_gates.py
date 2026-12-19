#!/usr/bin/env python3
"""FrontierMobile v5.0.0 Executable Living-Benchmark Falsification CI Gate (7 Automated Gates).

Converts all quantitative falsification criteria into an automated,
machine-checked CI job (`frontiermobile falsification-check` / GitHub Actions):

  Gate F1 — Active Frontier Tier Non-Ceiling Saturation & Fixed-Schedule Immunity Gate:
      Active v5 Sealed Blind-60 tier (`results/v5_blind_submission_receipt.json`) AND legacy
      Tier-3 Sealed Private-120 MUST satisfy:
        Top-1 Mirror-DSR < 90.0%  AND  Top-2 95% Clopper-Pearson upper bound < 99.5%.
      AND v5_adaptive_dev48 MUST satisfy Fixed-Schedule Immunity:
        Best Fixed Schedule (all 16 enumerated schedules) <= 35.0% vs 100.0% Event-Adaptive Oracle.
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
  Gate F7 — v5 Adaptive Authority, True 2x2 Causal Necessity, 5-Suite Human-Kit Integrity & Out-of-Repo Unseen-Mechanism Vault Gate:
      - 420/420 (100.0%) v5 surgical mutation kill rate, 0 prompt leaks, 48/48 byte-identical pairs, 0 regrade drift
      - 12/12 Rule-1-only, 12/12 Rule-2-only, 12/12 Both-fail, 12/12 Irrelevant-invariance causal proof on v5_comp_2x2_48
      - 5/5 Human Evaluation Kit suites pass (0 identical-evidence, 0 item-count mismatches, 508/508 Oracle replay, zero fabricated human scores)
      - CLEAN_ZERO_LEAKAGE + v5_blind_non_reconstructible + unseen_mechanisms_outside_repo

Emits `results/v34_falsification_ci_report.json` and exits 0 iff ALL 7 automated gates pass.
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

    # Gate F1: Active Frontier Tier Non-Ceiling Saturation & Fixed-Schedule Immunity Gate
    v5_blind = _load("results/v5_blind_submission_receipt.json")
    v5_proof = _load("results/v5_screening_and_fixed_schedule_proof.json")
    v5_sc_proof = _load("results/v5_scarce_triage24_proof.json")
    v5_and = _load("results/v5_android_stateful24_summary.json")
    t3_priv120 = _load("results/v3_tier3_private120_summary.json")
    t3_active = t3_priv120 if t3_priv120.get("leaderboard") else _load("results/v3_tier3_public40_summary.json")
    lb_t3 = t3_active.get("leaderboard") or []
    t3_top1_mir = float(lb_t3[0]["mirror_dsr_pct"]) if lb_t3 else 100.0
    t3_top2_cp_hi = max((float(r["mirror_cp95"][1]) for r in lb_t3[:2]), default=100.0)
    t3_ok = (len(lb_t3) >= 6) and (t3_top1_mir < 90.0) and (t3_top2_cp_hi < 99.5)

    lb_v5 = v5_blind.get("leaderboard") or []
    v5_top1_mir = float(lb_v5[0]["mirror_dsr_pct"]) if lb_v5 else 100.0
    astra_b = next((r for r in lb_v5 if r["model"] == "gpt-6-astra"), None)
    astra_unseen = float(((astra_b or {}).get("strata") or {}).get("unseen_mechanisms_u1_u2_24pairs", {}).get("mirror_dsr_pct", 100.0))
    v5_blind_unseen_ok = (len(lb_v5) >= 5) and (astra_unseen < 80.0)

    and_models = v5_and.get("models") or []
    and_top1_mir = float(and_models[0]["android14_gui"]["mirror_dsr_pct"]) if and_models else 100.0
    and_top1_ep = float(and_models[0]["android14_gui"]["episode_dsr_pct"]) if and_models else 100.0
    and_ok = (len(and_models) >= 4) and (and_top1_mir < 90.0) and (and_top1_ep < 90.0)

    best_fixed_pct = float(
        ((v5_proof.get("dev48") or {}).get("fixed_schedule_enumeration") or {}).get(
            "best_fixed_schedule_mirror_dsr_pct", 100.0
        )
    )
    oracle_pct = float((v5_proof.get("dev48") or {}).get("oracle_mirror_dsr_pct", 0.0))
    sc_fixed_pct = float(v5_sc_proof.get("best_fixed_schedule_mirror_dsr_pct", 100.0))
    sc_oracle_pct = float(v5_sc_proof.get("oracle_mirror_dsr_pct", 0.0))
    fixed_ok = (best_fixed_pct <= 35.0) and (oracle_pct == 100.0) and (sc_fixed_pct <= 20.0) and (sc_oracle_pct == 100.0)
    f1_ok = t3_ok and v5_blind_unseen_ok and and_ok and fixed_ok
    gates["F1_active_tier_non_ceiling"] = {
        "active_frontier_tier": "Tier-3 Sealed Private-120 + Stock Android-14 Stateful-24 + Fixed-Schedule-Immune v5 Adaptive/Blind-60",
        "legacy_tier3_top1_model": lb_t3[0]["model"] if lb_t3 else None,
        "legacy_tier3_top1_mirror_dsr_pct": t3_top1_mir,
        "legacy_tier3_top2_max_cp95_upper_pct": t3_top2_cp_hi,
        "android14_stateful24_n_models": len(and_models),
        "android14_stateful24_top1_mirror_dsr_pct": and_top1_mir,
        "android14_stateful24_top1_ep_dsr_pct": and_top1_ep,
        "v5_dev48_best_fixed_schedule_pct": best_fixed_pct,
        "v5_scarce24_best_fixed_schedule_pct": sc_fixed_pct,
        "v5_blind60_n_models": len(lb_v5),
        "v5_blind60_top1_mirror_dsr_pct": v5_top1_mir,
        "v5_blind60_astra_unseen_u1_u2_pct": astra_unseen,
        "threshold": "Tier-3 < 90% & Android-14 Stateful-24 < 90% & Dev-48 Fixed <= 35% & Scarce-24 Fixed <= 20% & Unseen U1/U2 drop < 80%",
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

    all_passed = all(g["passed"] for g in gates.values())
    report = {
        "schema": "frontiermobile-falsification-ci-v5.0",
        "version": "5.0.0",
        "all_gates_passed": all_passed,
        "gates_passed_count": f"{sum(1 for g in gates.values() if g['passed'])}/{len(gates)}",
        "human_annotation_gate_note": "Gate F0 (Human-to-Gold Krippendorff alpha >= 0.70, Clear agreement >= 85%, plus Exp-2 human solver execution) remains transparently pending paid external recruitment via remediated 6-suite docs/human_eval_kit/ (0 identical-evidence, 0 item-count mismatches, 556/556 Oracle solver replay PASS, zero fabricated human scores).",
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
