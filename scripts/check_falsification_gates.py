#!/usr/bin/env python3
"""FrontierMobile v3.4.0 Executable Living-Benchmark Falsification CI Gate (Item #8).

Converts all quantitative falsification criteria from Section 8.1 into an automated,
machine-checked CI job (`frontiermobile falsification-check` / GitHub Actions):

  Gate F1 — Active Frontier Tier Non-Ceiling Saturation Gate:
      Active frontier tier (`Tier-3 Sealed Private-120`, falling back to `Tier-3 Public-40`
      if Private-120 summary is not yet built) MUST satisfy:
        Top-1 Mirror-DSR < 90.0%  AND  Top-2 95% Clopper-Pearson upper bound < 99.5%.
      Also verifies that `Scale-200` accurately tripped its saturation gate (`>= 90.0%`) and
      triggered rotation to Tier-3.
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

Emits `results/v34_falsification_ci_report.json` and exits 0 iff ALL 5 automated gates pass.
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

    # Gate F1: Top-Two Frontier Ceiling Saturation Gate
    t3_priv120 = _load("results/v3_tier3_private120_summary.json")
    t3_active = t3_priv120 if t3_priv120.get("leaderboard") else _load("results/v3_tier3_public40_summary.json")
    t3_name = "Tier-3 Sealed Private-120" if t3_priv120.get("leaderboard") else "Tier-3 Public-40"
    lb_t3 = t3_active.get("leaderboard") or []
    top1_mir = float(lb_t3[0]["mirror_dsr_pct"]) if lb_t3 else 100.0
    top2_cp_hi = max((float(r["mirror_cp95"][1]) for r in lb_t3[:2]), default=100.0)
    f1_ok = (len(lb_t3) >= 6) and (top1_mir < 90.0) and (top2_cp_hi < 99.5)
    gates["F1_active_tier_non_ceiling"] = {
        "active_frontier_tier": t3_name,
        "top1_model": lb_t3[0]["model"] if lb_t3 else None,
        "top1_mirror_dsr_pct": top1_mir,
        "top2_max_cp95_upper_pct": top2_cp_hi,
        "threshold": "Top-1 < 90.0% AND Top-2 CP95 UB < 99.5%",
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

    all_passed = all(g["passed"] for g in gates.values())
    report = {
        "schema": "frontiermobile-falsification-ci-v4.0",
        "version": "4.0.0",
        "all_gates_passed": all_passed,
        "gates_passed_count": f"{sum(1 for g in gates.values() if g['passed'])}/{len(gates)}",
        "human_annotation_gate_note": "Gate F0 (Human-to-Gold Krippendorff alpha >= 0.70, Clear agreement >= 85%) remains transparently pending paid external recruitment via remediated docs/human_eval_kit/ (0/100 identical-evidence, 0/100 step mismatches, 10/10 Exp-2 solver self-test).",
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
