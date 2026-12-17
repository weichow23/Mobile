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
            "doc-datasheet",
            "DATASHEET.md",
            "text/markdown",
            "Datasheet for Datasets (Gebru et al., 2021) documenting MobileHarbor composition, clean-room Apache-2.0 stripping, intended uses, and limitations.",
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
        "alternateName": "frontiermobile@2.3 (mobileharbor-frontier@2.3)",
        "description": (
            "FrontierMobile is a bipolar and verifiable deployment-authority benchmark built on a clean-room "
            "Apache-2.0 multi-app mobile OS, anchored by Mirror-20 (12 byte-identical Hard-12 + 8 semantic twins Mirror-8) "
            "and floor-free Bipolar-F1 (top-1 60.0%, 40 pp headroom, KR-20=0.858, test-retest ICC=0.861, disattenuated "
            "r_true=0.281 vs. single-pole DSR). Validated by byte-identical length-matched unseen Mirror-Priv8 (B/A=1.00x), "
            "all-9 zero-pixel TOOL_ONLY, native Android 14 S2R-Mirror6 and 144-cell @2.3 ports, 144-episode adaptive "
            "multi-turn Q4 pilots (0/72 ASR, 95% CP <= 4.99%), 5-model x 4-arm OOS mitigation including a benchmark-agnostic "
            "Generic Delegation Rubric (+12.5 pp vs. placebo, p=0.0213), automated zero-label-leakage tests, and 6,235 "
            "$0 deterministic offline-regraded state snapshots under frozen engine fingerprint cd45dca4d7288aa8."
        ),
        "conformsTo": "http://mlcommons.org/croissant/1.0",
        "version": "2.3.0",
        "datePublished": "2026-12-17",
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
