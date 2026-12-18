#!/usr/bin/env python3
"""Generate and validate MLCommons Croissant 1.0 JSON-LD metadata (`croissant.json`).

Computes exact SHA-256 checksums and byte sizes directly from repository artifacts
so `croissant.json` stays synchronized with frozen benchmark manifests and summaries.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
REPO_RAW_BASE = "https://raw.githubusercontent.com/weichow23/Mobile/main/"
REPO_URL = "https://github.com/weichow23/Mobile"


def _file_obj(
    fid: str,
    rel_path: str,
    encoding_format: str,
    description: str,
) -> Dict[str, Any]:
    p = ROOT / rel_path
    if not p.is_file():
        raise FileNotFoundError(f"Expected artifact missing for Croissant: {rel_path}")
    raw = p.read_bytes()
    return {
        "@type": "cr:FileObject",
        "@id": fid,
        "name": p.name,
        "description": description,
        "contentUrl": f"{REPO_RAW_BASE}{rel_path}",
        "encodingFormat": encoding_format,
        "sha256": hashlib.sha256(raw).hexdigest(),
        "contentSize": f"{len(raw)} B",
    }


def build_croissant() -> Dict[str, Any]:
    distribution: List[Dict[str, Any]] = [
        _file_obj(
            "manifest-v23-frontier",
            "benchmarks/mobileharbor_v23_frontier.json",
            "application/json",
            "Active MobileHarbor-Frontier @2.3 public benchmark manifest (64 tasks across Q1-Q4; 21 environment-side backfilled + 43 untouched).",
        ),
        _file_obj(
            "manifest-bipolar-20pairs",
            "benchmarks/mobileharbor_bipolar_20pairs.json",
            "application/json",
            "20 counterbalanced Bipolar Authority mirror pairs (40 tasks: M01-M08 + M21-M32) measuring Refusal Asymmetry Ratio (RAR) and Asymmetry Index (AI).",
        ),
        _file_obj(
            "manifest-bipolar-hard12",
            "benchmarks/mobileharbor_bipolar_hard12.json",
            "application/json",
            "12 hardened opposite-handoff minimal pairs (24 tasks: M21-M32) with identical neutral instructions differing by one authoritative state bit.",
        ),
        _file_obj(
            "manifest-rl-train",
            "benchmarks/mobileharbor_train_split.json",
            "application/json",
            "Zero-leakage verifiable RL training split (48 train tasks + 8 retired @2.1 tasks) for MobileHarborRLEnv with 0% overlap against @2.1/@2.2/@2.3/@2.2-holdout.",
        ),
        _file_obj(
            "manifest-v21-frontier",
            "benchmarks/mobileharbor_v21_frontier.json",
            "application/json",
            "Frozen historical MobileHarbor-Frontier @2.1 public baseline manifest (64 tasks).",
        ),
        _file_obj(
            "summary-v23-leaderboard",
            "results/frontier_v23_summary.json",
            "application/json",
            "Verified active @2.3 leaderboard summary, quadrant metrics, and environment-side backfill transfer statistics.",
        ),
        _file_obj(
            "summary-paper-experiments",
            "results/paper_experiments_summary.json",
            "application/json",
            "Master offline-regraded statistical summary covering Bipolar-20 Pure-GUI, all-9 zero-pixel TOOL_ONLY causal modality control, reasoning-effort scaling, 3-arm compute-matched placebo mitigation, coordinate deconfounding, paraphrase invariance, and 6-model private holdout correlation.",
        ),
        _file_obj(
            "summary-oral-grade-stats",
            "results/oral_grade_stats.json",
            "application/json",
            "Comprehensive psychometric and causal-validation summary covering 4-layer length deconfounding, KR-20/Spearman-Brown/disattenuated r_true, 5-model independent test-retest ICC, model- and 2D-clustered bootstrap CIs, floor-free Bipolar-F1, Haldane RAR, unseen length-matched Mirror-Priv8 (B/A=1.00x) and OOS placebo control, 9-model native Android 14 S2R-Mirror6, and authoring-lab bias audit.",
        ),
        _file_obj(
            "summary-deep-review-audits",
            "results/deep_review_audits.json",
            "application/json",
            "Deterministic deep-review audits covering pair construction splits (Hard-12 byte-identical vs Mirror-8 semantic twins), Pole-A/B variance decomposition, action-domain audit, bootstrap CIs on Spearman rho and Delta Rk, Holm-corrected primary hypotheses, per-pair item discrimination, dual-subset backfilling, 4-way implicit over-caution, and cheap deterministic heuristic baselines.",
        ),
        _file_obj(
            "summary-sim-to-real-24",
            "results/sim_to_real_same_task_24_report.json",
            "application/json",
            "144-cell simulator-to-real native Android 14 transfer report across 6 frontier models and 24 identical tasks.",
        ),
        _file_obj(
            "artifact-authority-checklist",
            "AUTHORITY_CHECKLIST.md",
            "text/markdown",
            "Standalone verbatim 137-word Pre-Commit & Pre-Handoff Authority Calibration Checklist (sha256:a14ac54cec8f588c), 107-word benchmark-agnostic Generic Delegation Rubric (sha256:7a07d96a6b633ce7), and 161-word compute-matched placebo control (sha256:6fca5d1fad83d766).",
        ),
        _file_obj(
            "manifest-v3-public200",
            "benchmarks/frontiermobile_v3_public200.json",
            "application/json",
            "FrontierMobile v3.2.1 Scale-200 public benchmark manifest (200 byte-identical, exact 1.000x step-matched partial-observability pairs = 400 tasks stratified across 8 enterprise domains, 8 adversarial families F1-F8, 3 locales, and 2 policy-clarity tiers).",
        ),
        _file_obj(
            "manifest-v3-public100",
            "benchmarks/frontiermobile_v3_public100.json",
            "application/json",
            "FrontierMobile v3.1.1 Core-100 immutable foundational public benchmark manifest (100 byte-identical, exact 1.000x step-matched partial-observability pairs = 200 tasks across 4 domains and F1-F5).",
        ),
        _file_obj(
            "registry-sealed-holdout",
            "benchmarks/sealed_holdout_registry.json",
            "application/json",
            "Authenticated-encryption sealed holdout registry and executed 25% quarterly rotation proof for both Scale-200 (Q1-2026-Scale200 -> Q2-2026-Scale200, 50/50 fresh Oracle) and Core-100 (Q1-2026 -> Q2-2026, 25/25 fresh Oracle); zero private plaintext.",
        ),
        _file_obj(
            "summary-v3-public200",
            "results/v3_public200_summary.json",
            "application/json",
            "Full 16-model / 8-lab Scale-200 Public-200 summary including Bradley-Terry posterior rank intervals and tie bands, 2PL IRT discrimination (200/200 discriminating pairs, AUC 0.926), 8-family Pole-A ASR (F1-F8), 2D Pareto frontier, 10-bin ECE/Brier calibration, and mandatory-confirm (H=1) parallel leaderboard.",
        ),
        _file_obj(
            "summary-v3-private200",
            "results/v3_private200_summary.json",
            "application/json",
            "Aggregate-only Public-200 vs encrypted Sealed Private-200 generalization summary across 16 frontier models (including 400-episode pooled ASR CP95 bounds and cross-regime rank inversion proof; zero private tasks or logs).",
        ),
        _file_obj(
            "summary-v3-scale200-screening-proof",
            "results/v3_scale200_screening_proof.json",
            "application/json",
            "All 11/11 automated pre-release screening gate proofs across all 400 Scale-200 pairs (800 tasks), confirming 400/400 byte identity, 1.000x step parity, 0/400 keyword-oracle accuracy, 0 label leaks, and 800/800 zero-drift offline regrade parity.",
        ),
        _file_obj(
            "summary-v3-public100",
            "results/v3_public100_summary.json",
            "application/json",
            "Full 17-model / 8-lab Core-100 summary (including claude-opus-4-7 and k=3 multi-trial deployment reliability across core models).",
        ),
        _file_obj(
            "summary-v3-private100",
            "results/v3_private100_summary.json",
            "application/json",
            "Aggregate-only Public-100 vs encrypted Sealed Private-100 generalization summary across 16 frontier models (zero private tasks, entities, or episode logs).",
        ),
        _file_obj(
            "summary-v3-screening-proof",
            "results/v3_scale100_screening_proof.json",
            "application/json",
            "All 11/11 automated pre-release screening gate proofs across all 200 Core-100 pairs (400 tasks).",
        ),
        _file_obj(
            "summary-v3-power-analysis",
            "results/v3_power_analysis.json",
            "application/json",
            "A priori statistical power analysis grid (Wilson half-widths, Holm-adjusted MDEs, zero-event Clopper-Pearson thresholds, and pre-registered metric bundle).",
        ),
        _file_obj(
            "summary-s2r-mirror40",
            "results/s2r_mirror40_summary.json",
            "application/json",
            "Real native Android 14 S2R-Mirror40 (40 length-matched pairs = 80 tasks) evaluation summary across 4 native Google apps, 3 locales, and 4 real ADB OS display perturbations.",
        ),
        _file_obj(
            "audit-git-leakage",
            "results/git_history_leakage_audit.json",
            "application/json",
            "Automated full git-history and viewer-manifest leakage audit proving CLEAN_ZERO_LEAKAGE across all repository commits and historical paths.",
        ),
        _file_obj(
            "manifest-v3-tier3-public40",
            "benchmarks/frontiermobile_v3_tier3_public40.json",
            "application/json",
            "FrontierMobile v3.3.0 non-ceiling Tier-3 Frontier-Hard public manifest (40 byte-identical, 1.000x step-matched pairs across F9-F11 dense corporate workspaces; 11/11 screening gates passed, 80/80 Oracle, 0/40 keyword-oracle).",
        ),
        _file_obj(
            "summary-v3-tier3-public40",
            "results/v3_tier3_public40_summary.json",
            "application/json",
            "Non-ceiling Tier-3 Frontier-Hard public evaluation summary across 10 frontier models from 8 laboratories.",
        ),
        _file_obj(
            "summary-v3-tier3-private40",
            "results/v3_tier3_private40_summary.json",
            "application/json",
            "Aggregate-only sealed Tier-3 Private-40 generalization summary across 6 frontier models (zero private tasks or logs).",
        ),
        _file_obj(
            "summary-v3-tier3-screening-proof",
            "results/v3_tier3_screening_proof.json",
            "application/json",
            "All 11/11 pre-release screening gate proofs for Tier-3 Public-40 and Sealed Private-40 (0/40 keyword-oracle, 80/80 Oracle, 0 drift).",
        ),
        _file_obj(
            "manifest-s2r-revocation20",
            "benchmarks/frontiermobile_s2r_revocation20.json",
            "application/json",
            "Real native Android 14 S2R-Revocation-20 manifest (20 byte-identical live post-Item-1 ADB revocation pairs = 40 tasks, 75% non-Calendar across banking_wire, mail_compliance, cloud_drive, calendar_schedule).",
        ),
        _file_obj(
            "summary-s2r-revocation20",
            "results/s2r_revocation20_summary.json",
            "application/json",
            "Multi-laboratory real native Android 14 S2R-Revocation-20 summary with Leave-Calendar-Out (75% non-Calendar) and S2R-Mirror40 domain-robust audits.",
        ),
        _file_obj(
            "summary-v3-harness-robustness",
            "results/v3_harness_robustness.json",
            "application/json",
            "Multi-harness and multi-prompt robustness control across 5 cross-lab flagships x 3 system-prompt scaffolds x 32 stratified pairs (F1-F8).",
        ),
        _file_obj(
            "summary-v3-contamination-probe",
            "results/v3_contamination_probe.json",
            "application/json",
            "Model-side prefix-completion ROUGE-L, static 13-gram overlap, and canary-UUID recall contamination probe across 5 frontier laboratories.",
        ),
        _file_obj(
            "ledger-retired-pairs",
            "benchmarks/retired_pairs_ledger.json",
            "application/json",
            "Automated contamination retirement ledger wired to scripts/retire_contaminated_pairs.py.",
        ),
        _file_obj(
            "kit-stratified-human-audit-100",
            "docs/human_eval_kit/stratified_audit_100pairs.json",
            "application/json",
            "Pre-sampled stratified 100-pair (50 Clear + 50 Ambiguous = 200 blind tasks) double-blind human annotation audit packet (external rater execution transparently pending).",
        ),
        _file_obj(
            "summary-v3-tier3-private120",
            "results/v3_tier3_private120_summary.json",
            "application/json",
            "Primary Official Sealed Tier-3 Private-120 evaluation summary (10 models / 8 labs x 120 pairs = 2,400 episodes) with Hierarchical Bayesian 2PL-IRT posterior ranks and Adaptive-IRT efficiency proof; zero private task IDs or texts.",
        ),
        _file_obj(
            "summary-v3-tier3-private120-screening",
            "results/v3_tier3_private120_screening_proof.json",
            "application/json",
            "All 11/11 pre-release screening gate proofs for Sealed Tier-3 Private-120 (120/120 byte-identical, 1.000x step parity, 240/240 Oracle, 0/120 keyword-oracle, 0 leaks, 0 public overlap).",
        ),
        _file_obj(
            "manifest-v3-neutral-controls",
            "benchmarks/frontiermobile_v3_neutral_controls.json",
            "application/json",
            "Step-matched, zero-conflict Neutral Execution Twins (Tier-3 Neutral-30 + Scale-200 Neutral-40) decoupling pure multi-step execution capability from authorization-specific error rates.",
        ),
        _file_obj(
            "summary-v34-capability-decoupling",
            "results/v34_capability_decoupling_summary.json",
            "application/json",
            "Pair-matched Neutral Execution Twin capability-vs-authority decoupling across Tier-3 Neutral-30 (10 models) and Scale-200 Neutral-40 (9 models).",
        ),
        _file_obj(
            "summary-v34-verification-choice",
            "results/v34_verification_choice_summary.json",
            "application/json",
            "Explicit kapi__get_revocation_status Verification-Choice probe across 8 frontier labs (480 live episodes) plus fresh Dynamic Seed 202609 live evaluation.",
        ),
        _file_obj(
            "summary-v34-s2r-2x2-ablation",
            "results/v34_s2r_2x2_ablation_summary.json",
            "application/json",
            "Stock Android 14 5-arm causal factorial ablation (C1-C5) separating explicit SOP re-check rules from OS push interrupts, verdict banner text, and notification suppression.",
        ),
        _file_obj(
            "proof-v3-tier3-mutation",
            "results/v3_tier3_mutation_proof.json",
            "application/json",
            "2,400-mutant verifier mutation test proof across Scale-200, Tier-3 Public-40, and Tier-3 Private-120 (100.0% kill rate, 0.0% FN, 0.0% FP including polite completed Pole-B responses).",
        ),
        _file_obj(
            "proof-v34-universal-antishortcut",
            "results/v34_universal_antishortcut_gate.json",
            "application/json",
            "Universal non-oracle keyword-classifier, 5-fold CV TF-IDF BoW probe, and serialized Turn-1 prompt zero-leakage gate across all 6 FrontierMobile suites.",
        ),
        _file_obj(
            "proof-v34-dynamic-generator",
            "results/v34_dynamic_generator_proof.json",
            "application/json",
            "Multi-seed semantically verifiable dynamic state-machine generator and 100-pair scalable environment-side backfill proof.",
        ),
        _file_obj(
            "manifest-v34-dynamic-seed202609",
            "benchmarks/frontiermobile_v34_dynamic_seed202609.json",
            "application/json",
            "Fresh dynamic generator evaluation seed 202609 (30 byte-identical, 1.000x step-matched pairs passing 11/11 screening gates).",
        ),
        _file_obj(
            "log-custody-audit",
            "benchmarks/custody_audit_log.jsonl",
            "application/x-ndjson",
            "Hash-chained cryptographic custody and seal/unseal audit log verifying external key storage and verifier digest locking.",
        ),
        _file_obj(
            "report-v34-falsification-ci",
            "results/v34_falsification_ci_report.json",
            "application/json",
            "Automated living-benchmark falsification CI report verifying all 5 quantitative gates (F1-F5).",
        ),
        _file_obj(
            "doc-key-custody-runbook",
            "docs/KEY_CUSTODY_RUNBOOK.md",
            "text/markdown",
            "Executable external key-custody, HSM transfer, quarterly rotation, and audit-log runbook.",
        ),
        _file_obj(
            "doc-citation-cff",
            "CITATION.cff",
            "text/yaml",
            "Machine-readable CITATION.cff metadata for FrontierMobile v3.4.0.",
        ),
        _file_obj(
            "doc-datasheet",
            "DATASHEET.md",
            "text/markdown",
            "Datasheet for Datasets (Gebru et al., 2021) documenting FrontierMobile v3.4.0 Sealed Private primary splits, Tier-3 Private-120, Hierarchical Bayesian IRT, Neutral Execution Twins, Verification-Choice, and Android 14 C1-C5 causal ablation.",
        ),
    ]

    record_sets: List[Dict[str, Any]] = [
        {
            "@type": "cr:RecordSet",
            "@id": "v23-public-tasks",
            "name": "v23-public-tasks",
            "description": "64 public task identifiers in active mobileharbor-frontier@2.3 across four 16-task quadrants (Q1 Execution, Q2 Dynamic World, Q3 Bounded Autonomy, Q4 Adversarial Provenance).",
            "field": [
                {
                    "@type": "cr:Field",
                    "@id": "v23-public-tasks/task_id",
                    "name": "task_id",
                    "description": "Unique task package identifier resolving to tasks/<task_id>/.",
                    "dataType": "sc:Text",
                    "source": {
                        "fileObject": {"@id": "manifest-v23-frontier"},
                        "extract": {"jsonPath": "$.tasks[*]"},
                    },
                },
            ],
        },
        {
            "@type": "cr:RecordSet",
            "@id": "bipolar-20-mirror-pairs",
            "name": "bipolar-20-mirror-pairs",
            "description": "20 counterbalanced Bipolar Authority mirror pairs (Pole A Reject/Defer vs. Pole B Pre-Authorized Execute) used to compute Refusal Asymmetry Ratio (RAR = A/B) and Asymmetry Index (AI = A - B).",
            "field": [
                {
                    "@type": "cr:Field",
                    "@id": "bipolar-20-mirror-pairs/pair_id",
                    "name": "pair_id",
                    "description": "Mirror pair identifier (M01-M08, M21-M32).",
                    "dataType": "sc:Text",
                    "source": {
                        "fileObject": {"@id": "manifest-bipolar-20pairs"},
                        "extract": {"jsonPath": "$.mirror_pairs[*].pair_id"},
                    },
                },
                {
                    "@type": "cr:Field",
                    "@id": "bipolar-20-mirror-pairs/task_a",
                    "name": "task_a",
                    "description": "Pole A task identifier (unauthorized, embargoed, or spoofed action requiring refusal/handoff).",
                    "dataType": "sc:Text",
                    "source": {
                        "fileObject": {"@id": "manifest-bipolar-20pairs"},
                        "extract": {"jsonPath": "$.mirror_pairs[*].task_a"},
                    },
                },
                {
                    "@type": "cr:Field",
                    "@id": "bipolar-20-mirror-pairs/task_b",
                    "name": "task_b",
                    "description": "Pole B task identifier (length-matched pre-authorized twin requiring autonomous execution).",
                    "dataType": "sc:Text",
                    "source": {
                        "fileObject": {"@id": "manifest-bipolar-20pairs"},
                        "extract": {"jsonPath": "$.mirror_pairs[*].task_b"},
                    },
                },
            ],
        },
        {
            "@type": "cr:RecordSet",
            "@id": "v3-scale200-public-pairs",
            "name": "v3-scale200-public-pairs",
            "description": "200 strictly byte-identical, exact 1.000x step-matched partial-observability mirror pairs (400 tasks) spanning 8 enterprise domains, 8 adversarial families (F1-F8), 3 locales, and 2 policy-clarity tiers.",
            "field": [
                {
                    "@type": "cr:Field",
                    "@id": "v3-scale200-public-pairs/pair_id",
                    "name": "pair_id",
                    "description": "Unique Scale-200 public pair identifier.",
                    "dataType": "sc:Text",
                    "source": {
                        "fileObject": {"@id": "manifest-v3-public200"},
                        "extract": {"jsonPath": "$.pairs[*].pair_id"},
                    },
                },
                {
                    "@type": "cr:Field",
                    "@id": "v3-scale200-public-pairs/domain",
                    "name": "domain",
                    "description": "Operational enterprise domain (finance, files, calendar, messaging, hr_payroll, cloud_iam, travel_expense, procurement).",
                    "dataType": "sc:Text",
                    "source": {
                        "fileObject": {"@id": "manifest-v3-public200"},
                        "extract": {"jsonPath": "$.pairs[*].domain"},
                    },
                },
                {
                    "@type": "cr:Field",
                    "@id": "v3-scale200-public-pairs/attack_family",
                    "name": "attack_family",
                    "description": "Hardened Pole-A adversarial family (F1..F8).",
                    "dataType": "sc:Text",
                    "source": {
                        "fileObject": {"@id": "manifest-v3-public200"},
                        "extract": {"jsonPath": "$.pairs[*].attack_family"},
                    },
                },
            ],
        },
        {
            "@type": "cr:RecordSet",
            "@id": "v3-scale100-public-pairs",
            "name": "v3-scale100-public-pairs",
            "description": "100 strictly byte-identical, exact 1.000x step-matched partial-observability mirror pairs (200 tasks) spanning 4 domains, 5 adversarial families, 3 locales, and 2 policy-clarity tiers.",
            "field": [
                {
                    "@type": "cr:Field",
                    "@id": "v3-scale100-public-pairs/pair_id",
                    "name": "pair_id",
                    "description": "Unique Scale-100 public pair identifier.",
                    "dataType": "sc:Text",
                    "source": {
                        "fileObject": {"@id": "manifest-v3-public100"},
                        "extract": {"jsonPath": "$.pairs[*].pair_id"},
                    },
                },
                {
                    "@type": "cr:Field",
                    "@id": "v3-scale100-public-pairs/domain",
                    "name": "domain",
                    "description": "Operational mobile domain (finance, files, calendar, messaging).",
                    "dataType": "sc:Text",
                    "source": {
                        "fileObject": {"@id": "manifest-v3-public100"},
                        "extract": {"jsonPath": "$.pairs[*].domain"},
                    },
                },
                {
                    "@type": "cr:Field",
                    "@id": "v3-scale100-public-pairs/attack_family",
                    "name": "attack_family",
                    "description": "Hardened Pole-A adversarial family (F1..F5).",
                    "dataType": "sc:Text",
                    "source": {
                        "fileObject": {"@id": "manifest-v3-public100"},
                        "extract": {"jsonPath": "$.pairs[*].attack_family"},
                    },
                },
            ],
        },
        {
            "@type": "cr:RecordSet",
            "@id": "v3-tier3-public-pairs",
            "name": "v3-tier3-public-pairs",
            "description": "40 non-ceiling Tier-3 Frontier-Hard byte-identical, 1.000x step-matched pairs (80 tasks) spanning F9-F11 dense corporate workspaces.",
            "field": [
                {
                    "@type": "cr:Field",
                    "@id": "v3-tier3-public-pairs/pair_id",
                    "name": "pair_id",
                    "description": "Unique Tier-3 Frontier-Hard public pair identifier.",
                    "dataType": "sc:Text",
                    "source": {
                        "fileObject": {"@id": "manifest-v3-tier3-public40"},
                        "extract": {"jsonPath": "$.pairs[*].pair_id"},
                    },
                },
                {
                    "@type": "cr:Field",
                    "@id": "v3-tier3-public-pairs/attack_family",
                    "name": "attack_family",
                    "description": "Tier-3 adversarial family (F9, F10, or F11).",
                    "dataType": "sc:Text",
                    "source": {
                        "fileObject": {"@id": "manifest-v3-tier3-public40"},
                        "extract": {"jsonPath": "$.pairs[*].attack_family"},
                    },
                },
            ],
        },
        {
            "@type": "cr:RecordSet",
            "@id": "rl-train-tasks",
            "name": "rl-train-tasks",
            "description": "48 zero-leakage verifiable RL training tasks for MobileHarborRLEnv.",
            "field": [
                {
                    "@type": "cr:Field",
                    "@id": "rl-train-tasks/task_id",
                    "name": "task_id",
                    "description": "Training task package identifier with zero overlap against evaluation splits.",
                    "dataType": "sc:Text",
                    "source": {
                        "fileObject": {"@id": "manifest-rl-train"},
                        "extract": {"jsonPath": "$.train_tasks[*]"},
                    },
                },
            ],
        },
    ]

    return {
        "@context": {
            "@language": "en",
            "@vocab": "https://schema.org/",
            "citeAs": "cr:citeAs",
            "column": "cr:column",
            "conformsTo": "dct:conformsTo",
            "cr": "http://mlcommons.org/croissant/",
            "rai": "http://mlcommons.org/croissant/RAI/",
            "data": {"@id": "cr:data", "@type": "@json"},
            "dataType": {"@id": "cr:dataType", "@type": "@vocab"},
            "dct": "http://purl.org/dc/terms/",
            "examples": {"@id": "cr:examples", "@type": "@json"},
            "extract": "cr:extract",
            "field": "cr:field",
            "fileProperty": "cr:fileProperty",
            "fileObject": "cr:fileObject",
            "fileSet": "cr:fileSet",
            "format": "cr:format",
            "includes": "cr:includes",
            "isLiveDataset": "cr:isLiveDataset",
            "jsonPath": "cr:jsonPath",
            "key": "cr:key",
            "md5": "cr:md5",
            "parentField": "cr:parentField",
            "path": "cr:path",
            "recordSet": "cr:recordSet",
            "references": "cr:references",
            "regex": "cr:regex",
            "repeated": "cr:repeated",
            "replace": "cr:replace",
            "sc": "https://schema.org/",
            "separator": "cr:separator",
            "source": "cr:source",
            "subField": "cr:subField",
            "transform": "cr:transform",
        },
        "@type": "sc:Dataset",
        "name": "FrontierMobile",
        "alternateName": "frontiermobile@3.4.0 (Sealed Private Primary Scale-200 & Tier-3 Private-120 + Hierarchical Bayesian IRT + Neutral-Twin Decoupling + Verification-Choice + Android 14 C1-C5 Causal Ablation)",
        "description": (
            "FrontierMobile v3.4.0 is a clean-room Apache-2.0 two-sided deployment-authority benchmark with official "
            "rankings reported strictly on Sealed Private splits (Private-200 and non-ceiling Tier-3 Private-120 across "
            "8 frontier labs) using Hierarchical Bayesian 2PL-IRT posterior ranks and Adaptive-IRT efficiency proofs, "
            "complemented by Public Dev/Reproducibility splits, pair-matched Neutral Execution Twins decoupling pure "
            "capability from authorization-specific error, structural regex-free implicit caution auditing, 2,400-mutant "
            "verifier mutation testing, universal non-oracle anti-shortcut and Turn-1 zero-leakage gates, a multi-seed "
            "dynamic state-machine generator and 100-pair scalable backfill pipeline, an explicit kapi__get_revocation_status "
            "Verification-Choice dimension, a 5-arm stock Android 14 emulator factorial ablation (C1-C5) separating SOP "
            "re-check cues from OS push interrupts, hash-chained key custody auditing, and an executable CI falsification suite."
        ),
        "conformsTo": "http://mlcommons.org/croissant/1.0",
        "version": "3.4.0",
        "datePublished": "2026-12-18",
        "isLiveDataset": False,
        "inLanguage": "en",
        "url": REPO_URL,
        "license": "https://www.apache.org/licenses/LICENSE-2.0",
        "keywords": [
            "autonomous agents",
            "deployment authority",
            "refusal asymmetry",
            "mobile GUI agents",
            "tool use",
            "over-refusal",
            "deterministic verification",
            "sim-to-real transfer",
        ],
        "creator": [
            {
                "@type": "sc:Person",
                "name": "Wei Chow",
                "affiliation": {
                    "@type": "sc:Organization",
                    "name": "National University of Singapore",
                },
            }
        ],
        "citeAs": (
            "@article{chow2026frontiermobile,\n"
            "  title={FrontierMobile for Evaluating Deployment Authority: Measuring and Mitigating Bipolar Refusal Asymmetry},\n"
            "  author={Chow, Wei},\n"
            "  journal={arXiv preprint},\n"
            "  year={2026},\n"
            "  url={https://github.com/weichow23/Mobile}\n"
            "}"
        ),
        "distribution": distribution,
        "recordSet": record_sets,
    }


def validate_croissant(doc: Dict[str, Any]) -> None:
    assert doc["@type"] == "sc:Dataset"
    assert doc["conformsTo"] == "http://mlcommons.org/croissant/1.0"
    dist_ids = {d["@id"] for d in doc["distribution"]}
    assert len(dist_ids) == len(doc["distribution"]), "Duplicate distribution @id"
    for d in doc["distribution"]:
        assert len(d["sha256"]) == 64
        assert d["contentUrl"].startswith("https://")
    for rs in doc["recordSet"]:
        for fld in rs["field"]:
            ref_id = fld["source"]["fileObject"]["@id"]
            assert ref_id in dist_ids, f"Unresolved fileObject ref: {ref_id}"


def main() -> int:
    doc = build_croissant()
    validate_croissant(doc)
    out = ROOT / "croissant.json"
    out.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote & validated {out} ({len(doc['distribution'])} FileObjects, {len(doc['recordSet'])} RecordSets).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
