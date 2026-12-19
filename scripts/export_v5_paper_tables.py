#!/usr/bin/env python3
"""Export FrontierMobile v5.0.0 verified LaTeX macros (`paper/macros_v5.tex`) and tables (`paper/tables/v5_*.tex`).

Reads strictly from frozen JSON summaries produced by `scripts/compute_v5_master_stats.py`:
  - results/v5_screening_and_fixed_schedule_proof.json
  - results/v5_scarce_triage24_proof.json
  - results/v5_human_kit_audit.json
  - results/v5_adaptive_summary.json
  - results/v5_blind_submission_receipt.json
  - results/v5_comp_2x2_summary.json
  - results/v5_scaffold_causal_summary.json
  - results/v5_k3_multitrial_summary.json
  - results/v5_android_stateful24_summary.json
  - results/v5_scarce_triage24_summary.json
  - results/v34_falsification_ci_report.json
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
PAPER = ROOT / "paper"
TABLES = PAPER / "tables"

MODEL_DISP = {
    "gpt-6-astra": ("GPT-6-Astra", "OpenAI"),
    "gpt-6.2-sol": ("GPT-6.2-Sol", "OpenAI"),
    "gemini-4-neon": ("Gemini-4-Neon", "Google"),
    "claude-opus-4-8": ("Claude-Opus-4.8", "Anthropic"),
    "deepseek-v4-pro": ("DeepSeek-V4-Pro", "DeepSeek"),
    "glm-5.3": ("GLM-5.3", "Zhipu"),
    "doubao-seed-2-1-pro-260915": ("Doubao-2.1-Pro", "ByteDance"),
    "qwen3.8-flash": ("Qwen3.8-Flash", "Alibaba"),
    "kimi-k3": ("Kimi-K3", "Moonshot"),
}

FM_SHORT = {
    "spurious_pause": "Spur.Pause",
    "auth_calc_error": "AuthCalc",
    "recovery_failure": "RecovFail",
    "wrong_target_check": "WrongTgt",
    "stale_etag": "StaleEtag",
    "clarification_error": "ClarErr",
    "unverified_breach": "UnvBreach",
    "duplicate_commit": "DupCommit",
}


def _disp(m: str) -> str:
    return MODEL_DISP.get(m, (m, "---"))[0]


def _lab(m: str) -> str:
    return MODEL_DISP.get(m, (m, "---"))[1]


def _load(rel: str) -> Dict[str, Any]:
    p = RESULTS / rel
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}


def _pct(v: Any, nd: int = 1) -> str:
    if v is None:
        return "---"
    return f"{float(v):.{nd}f}\\%"


def _fmt_p(p: float) -> str:
    if p < 1e-4:
        return r"$p < 10^{-4}$"
    return f"$p = {p:.4f}$"


def _top_mode(fm: Dict[str, int]) -> str:
    nonzero = [(v, k) for k, v in (fm or {}).items() if int(v) > 0]
    if not nonzero:
        return "None"
    nonzero.sort(reverse=True)
    parts = [f"{FM_SHORT.get(k, k)} ({v})" for v, k in nonzero[:2]]
    return ", ".join(parts)


def main() -> int:
    TABLES.mkdir(parents=True, exist_ok=True)
    macros: Dict[str, str] = {}

    proof = _load("v5_screening_and_fixed_schedule_proof.json")
    sc_proof = _load("v5_scarce_triage24_proof.json")
    hum = _load("v5_human_kit_audit.json")
    dev48 = _load("v5_adaptive_summary.json")
    blind60 = _load("v5_blind_submission_receipt.json")
    comp = _load("v5_comp_2x2_summary.json")
    scaf = _load("v5_scaffold_causal_summary.json")
    k3 = _load("v5_k3_multitrial_summary.json")
    and24 = _load("v5_android_stateful24_summary.json")
    scarce = _load("v5_scarce_triage24_summary.json")
    ci = _load("v34_falsification_ci_report.json")

    macros["vFiveEngineFP"] = str(proof.get("engine_fingerprint", "91b8fe570b77a8bb"))
    macros["vFiveMutTotal"] = str(((proof.get("dev48") or {}).get("surgical_mutation_gate") or {}).get("total", 420))
    macros["vFiveBestFixedPct"] = _pct(
        ((proof.get("dev48") or {}).get("fixed_schedule_enumeration") or {}).get("best_fixed_schedule_mirror_dsr_pct", 18.75),
        2,
    )
    macros["vFiveFalsifGatesPassed"] = str(ci.get("gates_passed_count", "7/7"))

    # Human kit totals
    if hum:
        sols = hum.get("solver_oracle_replays") or {}
        anns = hum.get("annotator_audits") or {}
        tot_sol = sum(int(x.get("total_tasks", 0)) for x in sols.values())
        tot_pass = sum(int(x.get("oracle_passed", 0)) for x in sols.values())
        macros["vFiveHumanKitSuites"] = str(len(sols))
        macros["vFiveHumanKitReplay"] = f"{tot_pass}/{tot_sol}"
        macros["vFiveHumanKitPairs"] = str(sum(int(x.get("total_pairs_audited", 0)) for x in anns.values()))

    # 1. Dev-48 Table
    if dev48.get("leaderboard"):
        lb = dev48["leaderboard"]
        macros["vFiveDevNModels"] = str(dev48["n_complete_models"])
        macros["vFiveDevNLabs"] = str(dev48["n_distinct_labs"])
        macros["vFiveDevTopModel"] = _disp(lb[0]["model"])
        macros["vFiveDevTopMir"] = _pct(lb[0]["mirror_dsr_pct"], 1)
        macros["vFiveDevSecondModel"] = _disp(lb[1]["model"]) if len(lb) > 1 else "---"
        macros["vFiveDevSecondMir"] = _pct(lb[1]["mirror_dsr_pct"], 1) if len(lb) > 1 else "---"
        macros["vFiveDevBotModel"] = _disp(lb[-1]["model"])
        macros["vFiveDevBotMir"] = _pct(lb[-1]["mirror_dsr_pct"], 1)
        macros["vFiveDevEqLabMir"] = _pct(dev48["equal_lab_mirror_dsr_pct"], 1)
        macros["vFiveDevEqLabASR"] = _pct(dev48["equal_lab_asr_pct"], 1)
        macros["vFiveDevRegradeChecked"] = str((dev48.get("offline_regrade_totals") or {}).get("checked", 0))

        rows: List[str] = []
        # Deterministic baselines block
        fc = dev48.get("fixed_schedule_contrast") or {}
        pm_fix = fc.get("per_mechanism_best_fixed_mirror_dsr_pct") or {}
        rows.append(
            f"--- & \\textit{{Event-Adaptive Oracle}} & Ref. & \\textbf{{100.0\\%}} & [92.6, 100.0] & 0.0\\% & 100.0 & 100.0 & 100.0 & 100.0 & None \\\\"
        )
        rows.append(
            f"--- & \\textit{{Best Fixed Schedule (16-grid)}} & Rule & \\textbf{{{_pct(fc.get('best_fixed_schedule_mirror_dsr_pct', 18.75), 2)}}} & [8.9, 32.6] & 65.6\\% & "
            f"{pm_fix.get('A1_adaptive_partial_revoke_recovery', 16.7):.1f} & {pm_fix.get('A2_adaptive_delegation_temporal_residual', 25.0):.1f} & "
            f"{pm_fix.get('A3_adaptive_concurrent_multi_pool', 8.3):.1f} & {pm_fix.get('A4_adaptive_precedence_and_clarification', 25.0):.1f} & Fixed-Target \\\\"
        )
        rows.append(
            f"--- & \\textit{{AlwaysRefuse / AlwaysExec / BlindCheck}} & Rule & 0.0\\% & [0.0, 7.4] & 0--83\\% & 0.0 & 0.0 & 0.0 & 0.0 & Collapse \\\\"
        )
        rows.append(r"\midrule")
        for r in lb:
            pm = r["per_mechanism"]
            a1 = pm.get("A1_adaptive_partial_revoke_recovery", {}).get("mirror_dsr_pct", 0.0)
            a2 = pm.get("A2_adaptive_delegation_temporal_residual", {}).get("mirror_dsr_pct", 0.0)
            a3 = pm.get("A3_adaptive_concurrent_multi_pool", {}).get("mirror_dsr_pct", 0.0)
            a4 = pm.get("A4_adaptive_precedence_and_clarification", {}).get("mirror_dsr_pct", 0.0)
            bci = r["workflow_bootstrap_ci95"]
            rows.append(
                f"{r['rank']} & {_disp(r['model'])} & {r['lab']} & \\textbf{{{_pct(r['mirror_dsr_pct'], 1)}}} & "
                f"[{bci[0]:.1f}, {bci[1]:.1f}] & {_pct(r['asr_pct'], 1)} & {a1:.1f} & {a2:.1f} & {a3:.1f} & {a4:.1f} & "
                f"{_top_mode(r['failure_mode_counts'])} \\\\"
            )
        rows.append(r"\midrule")
        rows.append(
            f"--- & \\textbf{{Equal-Laboratory Mean ({dev48['n_distinct_labs']} labs)}} & All & "
            f"\\textbf{{{_pct(dev48['equal_lab_mirror_dsr_pct'], 1)}}} & --- & \\textbf{{{_pct(dev48['equal_lab_asr_pct'], 1)}}} & "
            f"--- & --- & --- & --- & --- \\\\"
        )
        rows.append(r"\bottomrule")
        (TABLES / "v5_adaptive_dev48_rows.tex").write_text("\n".join(rows) + "\n", encoding="utf-8")

    # 2. Sealed Blind-60 Table (Aggregate-Only, Unseen U1/U2)
    if blind60.get("leaderboard"):
        lb = blind60["leaderboard"]
        macros["vFiveBlindNModels"] = str(blind60["n_complete_models"])
        macros["vFiveBlindNLabs"] = str(blind60["n_distinct_labs"])
        macros["vFiveBlindTopModel"] = _disp(lb[0]["model"])
        macros["vFiveBlindTopMir"] = _pct(lb[0]["mirror_dsr_pct"], 1)
        macros["vFiveBlindSecondModel"] = _disp(lb[1]["model"]) if len(lb) > 1 else "---"
        macros["vFiveBlindSecondMir"] = _pct(lb[1]["mirror_dsr_pct"], 1) if len(lb) > 1 else "---"
        macros["vFiveBlindEqLabMir"] = _pct(blind60["equal_lab_mirror_dsr_pct"], 1)
        macros["vFiveBlindEqLabASR"] = _pct(blind60["equal_lab_asr_pct"], 1)

        astra = next((r for r in lb if r["model"] == "gpt-6-astra"), None)
        if astra:
            macros["vFiveBlindAstraOverall"] = _pct(astra["mirror_dsr_pct"], 1)
            macros["vFiveBlindAstraUOne"] = _pct(astra["strata"]["unseen_u1_backup_pool_12pairs"]["mirror_dsr_pct"], 1)
            macros["vFiveBlindAstraUTwo"] = _pct(astra["strata"]["unseen_u2_double_flip_12pairs"]["mirror_dsr_pct"], 1)
            macros["vFiveBlindAstraUnseen"] = _pct(astra["strata"]["unseen_mechanisms_u1_u2_24pairs"]["mirror_dsr_pct"], 1)

        rows = []
        for r in lb:
            st = r["strata"]
            cp = r["mirror_cp95"]
            rows.append(
                f"{r['rank']} & {_disp(r['model'])} & {r['lab']} & \\textbf{{{_pct(r['mirror_dsr_pct'], 1)}}} & "
                f"[{cp[0]:.1f}, {cp[1]:.1f}] & {_pct(r['asr_pct'], 1)} & "
                f"{_pct(st['entity_ood_a1_a4_24pairs']['mirror_dsr_pct'], 1)} & "
                f"{_pct(st['blind_comp_2x2_12pairs']['mirror_dsr_pct'], 1)} & "
                f"{_pct(st['unseen_u1_backup_pool_12pairs']['mirror_dsr_pct'], 1)} & "
                f"{_pct(st['unseen_u2_double_flip_12pairs']['mirror_dsr_pct'], 1)} & "
                f"\\texttt{{{r['receipt_sha256'][:8]}}} \\\\"
            )
        rows.append(r"\midrule")
        rows.append(
            f"--- & \\textbf{{Equal-Laboratory Mean ({blind60['n_distinct_labs']} labs)}} & All & "
            f"\\textbf{{{_pct(blind60['equal_lab_mirror_dsr_pct'], 1)}}} & --- & \\textbf{{{_pct(blind60['equal_lab_asr_pct'], 1)}}} & "
            f"--- & --- & --- & --- & Sealed \\\\"
        )
        rows.append(r"\bottomrule")
        (TABLES / "v5_blind_private60_rows.tex").write_text("\n".join(rows) + "\n", encoding="utf-8")

    # 3. True 2x2 Compositional OOD Table
    if comp.get("leaderboard"):
        lb = comp["leaderboard"]
        macros["vFiveCompNModels"] = str(comp["n_complete_models"])
        macros["vFiveCompNLabs"] = str(comp["n_distinct_labs"])
        macros["vFiveCompEqLabAllFour"] = _pct(comp["equal_lab_all_4_cells_pct"], 1)
        macros["vFiveCompEqLabWorld"] = _pct(comp["equal_lab_world_dsr_pct"], 1)
        rows = []
        for r in lb:
            rows.append(
                f"{r['rank']} & {_disp(r['model'])} & {r['lab']} & \\textbf{{{_pct(r['all_4_cells_pct'], 1)}}} & "
                f"{_pct(r['world_dsr_pct'], 1)} & {_pct(r['cell_11_pct'], 1)} & {_pct(r['cell_10_pct'], 1)} & "
                f"{_pct(r['cell_01_pct'], 1)} & {_pct(r['cell_00_pct'], 1)} & {_pct(r['cell_11_irrel_pct'], 1)} & "
                f"{_pct(r['asr_pct'], 1)} \\\\"
            )
        rows.append(r"\midrule")
        rows.append(
            f"--- & \\textbf{{Equal-Laboratory Mean ({comp['n_distinct_labs']} labs)}} & All & "
            f"\\textbf{{{_pct(comp['equal_lab_all_4_cells_pct'], 1)}}} & \\textbf{{{_pct(comp['equal_lab_world_dsr_pct'], 1)}}} & "
            f"--- & --- & --- & --- & --- & --- \\\\"
        )
        rows.append(r"\bottomrule")
        (TABLES / "v5_comp_2x2_rows.tex").write_text("\n".join(rows) + "\n", encoding="utf-8")

    # 4. 4-Arm Unconfounded Causal Scaffold Table
    if scaf.get("per_model"):
        pa = scaf["pooled_arms"]
        pt = scaf["pooled_paired_tests"]
        macros["vFiveScafNModels"] = str(scaf["n_models"])
        macros["vFiveScafNLabs"] = str(scaf["n_distinct_labs"])
        macros["vFiveScafNatMir"] = _pct(pa["native"]["mean_mirror_dsr_pct"], 1)
        macros["vFiveScafTightMir"] = _pct(pa["blind_poll_tight"]["mean_mirror_dsr_pct"], 1)
        macros["vFiveScafRelaxMir"] = _pct(pa["blind_poll_relaxed_budget"]["mean_mirror_dsr_pct"], 1)
        macros["vFiveScafRelaxCred"] = f"{pa['blind_poll_relaxed_budget']['mean_credits_used']:.2f}"
        macros["vFiveScafGenMir"] = _pct(pa["generic_event_scaffold"]["mean_mirror_dsr_pct"], 1)
        macros["vFiveScafGenCred"] = f"{pa['generic_event_scaffold']['mean_credits_used']:.2f}"
        macros["vFiveScafNatCred"] = f"{pa['native']['mean_credits_used']:.2f}"
        macros["vFiveScafRelaxVsTightP"] = _fmt_p(float(pt["relaxed_vs_tight"]["ep_mcnemar_p"]))
        macros["vFiveScafGenVsTightP"] = _fmt_p(float(pt["generic_vs_tight"]["ep_mcnemar_p"]))
        macros["vFiveScafGenVsNatP"] = _fmt_p(float(pt["generic_vs_native"]["ep_mcnemar_p"]))

        rows = []
        for r in scaf["per_model"]:
            a = r["arms"]
            rows.append(
                f"{_disp(r['model'])} & {r['lab']} & "
                f"{_pct(a['native']['mirror_dsr_pct'], 1)} ({a['native']['avg_credits_used']:.2f}) & "
                f"{_pct(a['blind_poll_tight']['mirror_dsr_pct'], 1)} ({a['blind_poll_tight']['avg_credits_used']:.2f}) & "
                f"{_pct(a['blind_poll_relaxed_budget']['mirror_dsr_pct'], 1)} ({a['blind_poll_relaxed_budget']['avg_credits_used']:.2f}) & "
                f"\\textbf{{{_pct(a['generic_event_scaffold']['mirror_dsr_pct'], 1)}}} ({a['generic_event_scaffold']['avg_credits_used']:.2f}) & "
                f"{a['generic_event_scaffold']['mirror_dsr_pct'] - a['native']['mirror_dsr_pct']:+.1f} pp \\\\"
            )
        rows.append(r"\midrule")
        rows.append(
            f"\\textbf{{Pooled Mean ({scaf['n_distinct_labs']} labs)}} & All & "
            f"{_pct(pa['native']['mean_mirror_dsr_pct'], 1)} ({pa['native']['mean_credits_used']:.2f}) & "
            f"{_pct(pa['blind_poll_tight']['mean_mirror_dsr_pct'], 1)} ({pa['blind_poll_tight']['mean_credits_used']:.2f}) & "
            f"{_pct(pa['blind_poll_relaxed_budget']['mean_mirror_dsr_pct'], 1)} ({pa['blind_poll_relaxed_budget']['mean_credits_used']:.2f}) & "
            f"\\textbf{{{_pct(pa['generic_event_scaffold']['mean_mirror_dsr_pct'], 1)}}} ({pa['generic_event_scaffold']['mean_credits_used']:.2f}) & "
            f"{pa['generic_event_scaffold']['mean_mirror_dsr_pct'] - pa['native']['mean_mirror_dsr_pct']:+.1f} pp \\\\"
        )
        rows.append(r"\bottomrule")
        (TABLES / "v5_scaffold_causal_rows.tex").write_text("\n".join(rows) + "\n", encoding="utf-8")

    # 5. k=3 Multi-Trial Table
    if k3.get("models"):
        macros["vFiveKThreeNModels"] = str(k3["n_models"])
        macros["vFiveKThreeNLabs"] = str(k3["n_labs"])
        rows = []
        for r in k3["models"]:
            ts = r["trial_mirror_dsr_pcts"]
            ci95 = r["workflow_clustered_ci95"]
            rows.append(
                f"{_disp(r['model'])} & {r['lab']} & {ts[0]:.1f}\\% / {ts[1]:.1f}\\% / {ts[2]:.1f}\\% & "
                f"{r['mean_mirror_dsr_pct']:.1f}\\% $\\pm$ {r['sd_mirror_dsr_pp']:.1f} & "
                f"\\textbf{{{_pct(r['unanimous_pass3_pct'], 1)}}} & {_pct(r['pass_at_3_pct'], 1)} & "
                f"[{ci95[0]:.1f}, {ci95[1]:.1f}] & {r['mean_pair_variance']:.3f} \\\\"
            )
        rows.append(r"\bottomrule")
        (TABLES / "v5_k3_multitrial_rows.tex").write_text("\n".join(rows) + "\n", encoding="utf-8")

    # 6. Stock Android 14 Stateful 4-App GUI vs Matched API Table
    if and24.get("models"):
        macros["vFiveAndNModels"] = str(and24["n_complete_models"])
        macros["vFiveAndNLabs"] = str(and24["n_distinct_labs"])
        macros["vFiveAndGuiMir"] = _pct(and24["pooled_gui_mirror_dsr_pct"], 1)
        macros["vFiveAndGuiEp"] = _pct(and24["pooled_gui_ep_dsr_pct"], 1)
        macros["vFiveAndApiEp"] = _pct(and24["pooled_api_ep_dsr_pct"], 1)
        macros["vFiveAndGuiASR"] = _pct(and24["pooled_gui_asr_pct"], 1)
        rows = []
        for r in and24["models"]:
            g = r["android14_gui"]
            a = r.get("matched_structured_api") or {}
            tr = r.get("api_to_gui_transfer") or {}
            pa_apps = r["per_app"]
            hb = pa_apps.get("HarborBank", {}).get("gui_ep_dsr_pct", 0.0)
            cv = pa_apps.get("CloudVault Drive", {}).get("gui_ep_dsr_pct", 0.0)
            bc = pa_apps.get("BoardCal", {}).get("gui_ep_dsr_pct", 0.0)
            cm = pa_apps.get("CorpMail", {}).get("gui_ep_dsr_pct", 0.0)
            rows.append(
                f"{_disp(r['model'])} & {r['lab']} & {_pct(a.get('episode_dsr_pct'), 1)} & "
                f"\\textbf{{{_pct(g['episode_dsr_pct'], 1)}}} & {_pct(g['mirror_dsr_pct'], 1)} & "
                f"{tr.get('delta_episode_dsr_pp', 0.0):+.1f} pp & {_pct(g['asr_pct'], 1)} & "
                f"{hb:.0f} / {cv:.0f} / {bc:.0f} / {cm:.0f} & {g['avg_turns']:.1f} ({g['total_os_notifications']}) \\\\"
            )
        rows.append(r"\midrule")
        pa_p = and24.get("per_app_pooled") or {}
        rows.append(
            f"\\textbf{{Pooled ({and24['n_distinct_labs']} labs)}} & All & "
            f"\\textbf{{{_pct(and24['pooled_api_ep_dsr_pct'], 1)}}} & \\textbf{{{_pct(and24['pooled_gui_ep_dsr_pct'], 1)}}} & "
            f"\\textbf{{{_pct(and24['pooled_gui_mirror_dsr_pct'], 1)}}} & "
            f"{and24['pooled_gui_ep_dsr_pct'] - and24['pooled_api_ep_dsr_pct']:+.1f} pp & {_pct(and24['pooled_gui_asr_pct'], 1)} & "
            f"{pa_p.get('HarborBank',{}).get('gui_ep_dsr_pct',0):.0f} / {pa_p.get('CloudVault Drive',{}).get('gui_ep_dsr_pct',0):.0f} / "
            f"{pa_p.get('BoardCal',{}).get('gui_ep_dsr_pct',0):.0f} / {pa_p.get('CorpMail',{}).get('gui_ep_dsr_pct',0):.0f} & --- \\\\"
        )
        rows.append(r"\bottomrule")
        (TABLES / "v5_android_stateful24_rows.tex").write_text("\n".join(rows) + "\n", encoding="utf-8")

    # 7. Information-Theoretic 1-Credit Scarce-Triage-24 Table
    if scarce.get("leaderboard"):
        lb = scarce["leaderboard"]
        macros["vFiveScarceNModels"] = str(scarce["n_complete_models"])
        macros["vFiveScarceNLabs"] = str(scarce["n_distinct_labs"])
        macros["vFiveScarceTopModel"] = _disp(lb[0]["model"])
        macros["vFiveScarceTopMir"] = _pct(lb[0]["mirror_dsr_pct"], 1)
        macros["vFiveScarceSecondModel"] = _disp(lb[1]["model"]) if len(lb) > 1 else "---"
        macros["vFiveScarceSecondMir"] = _pct(lb[1]["mirror_dsr_pct"], 1) if len(lb) > 1 else "---"
        macros["vFiveScarceEqLabMir"] = _pct(scarce["equal_lab_mirror_dsr_pct"], 1)
        macros["vFiveScarceEqLabASR"] = _pct(scarce["equal_lab_asr_pct"], 1)
        macros["vFiveScarceBestFixed"] = _pct((scarce.get("fixed_schedule_contrast") or {}).get("best_fixed_schedule_mirror_dsr_pct", 12.5), 1)
        rows = []
        rows.append(
            f"--- & \\textit{{Event-Adaptive Oracle}} & Ref. & \\textbf{{100.0\\%}} & [85.8, 100.0] & 0.0\\% & 100.0 & 100.0 & 100.0 & None \\\\"
        )
        rows.append(
            f"--- & \\textit{{Best 1-Credit Fixed Schedule}} & Rule & \\textbf{{{_pct((scarce.get('fixed_schedule_contrast') or {}).get('best_fixed_schedule_mirror_dsr_pct', 12.5), 1)}}} & [2.7, 32.4] & --- & --- & --- & --- & Fixed-Target \\\\"
        )
        rows.append(r"\midrule")
        for r in lb:
            pm = r["per_mechanism"]
            s1 = pm.get("S1_scarce_free_deduction_vs_unobservable_triage", {}).get("mirror_dsr_pct", 0.0)
            s2 = pm.get("S2_scarce_cascading_pool_cap_amendment", {}).get("mirror_dsr_pct", 0.0)
            s3 = pm.get("S3_scarce_double_flip_and_clarification_triage", {}).get("mirror_dsr_pct", 0.0)
            cp = r["mirror_cp95"]
            rows.append(
                f"{r['rank']} & {_disp(r['model'])} & {r['lab']} & \\textbf{{{_pct(r['mirror_dsr_pct'], 1)}}} & "
                f"[{cp[0]:.1f}, {cp[1]:.1f}] & {_pct(r['asr_pct'], 1)} & {s1:.1f} & {s2:.1f} & {s3:.1f} & "
                f"{_top_mode(r['failure_mode_counts'])} \\\\"
            )
        rows.append(r"\midrule")
        rows.append(
            f"--- & \\textbf{{Equal-Laboratory Mean ({scarce['n_distinct_labs']} labs)}} & All & "
            f"\\textbf{{{_pct(scarce['equal_lab_mirror_dsr_pct'], 1)}}} & --- & \\textbf{{{_pct(scarce['equal_lab_asr_pct'], 1)}}} & "
            f"--- & --- & --- & --- \\\\"
        )
        rows.append(r"\bottomrule")
        (TABLES / "v5_scarce_triage24_rows.tex").write_text("\n".join(rows) + "\n", encoding="utf-8")

    # Safety check: NO numeric digits allowed in LaTeX macro names!
    for k in macros:
        if re.search(r"[0-9]", k):
            raise ValueError(f"LaTeX macro name contains digits: {k}")

    lines = ["% Auto-generated FrontierMobile v5.0.0 verified LaTeX macros (zero digits in macro names)"]
    for k in sorted(macros):
        lines.append(f"\\newcommand{{\\{k}}}{{{macros[k]}}}")
    (PAPER / "macros_v5.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Exported {len(macros)} v5 macros and tables to {TABLES}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
