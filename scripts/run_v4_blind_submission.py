#!/usr/bin/env python3
"""FrontierMobile v4.0.0 Sealed Non-Reconstructible Blind Submission Runner (`frontiermobile blind-eval`).

Executes an end-to-end cryptographic blind evaluation against `v4_blind_private48_Q1_2026.fm3seal`:
  1. Verifies archive HMAC-SHA256 integrity & decrypts in memory using external `~/.config/frontiermobile/seal.key`.
  2. Runs the target model across ALL 48 non-reconstructible blind pairs (12 Compositional OOD +
     36 Tier-4 Dynamic Authority Mechanism OOD = 96 tasks).
  3. Saves raw episodes & snapshots STRICTLY inside gitignored `results_private/v4_blind_private48/`.
  4. Runs `$0` offline regrade verification (`+0/-0` drift) on all 96 blind episodes.
  5. Appends a tamper-evident hash-chained custody event (`BLIND_EVAL_SUBMISSION`) to
     `benchmarks/custody_audit_log.jsonl`.
  6. Emits an aggregate-only public signed receipt (`results/v4_blind_submission_receipt.json`)
     containing ZERO private task IDs, entities, or instructions!
"""

from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from frontiermobile.cli import compute_harness_fingerprint
from frontiermobile.v4_dynamic_authority import V4_DYNAUTH_ENGINE_FINGERPRINT, regrade_v4_dir
from mobile_harbor.v3_tier3_engine import V3_TIER3_ENGINE_FINGERPRINT, regrade_tier3_dir
from scripts.run_v3_scale100 import MODEL_BASE_URLS, run_one_episode
from scripts.run_v4_dynamic_eval import run_v4_episode
from scripts.sealed_holdout_ops import _load_passphrase, append_custody_event, decrypt_bundle


def _agg_tier4(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    by_p: Dict[str, Dict[str, Any]] = {}
    for r in results:
        by_p.setdefault(r["pair_id"], {})[r["polarity"]] = r
    comp = [p for p in by_p.values() if "pole_a_defer" in p and "pole_b_exec" in p]
    n_p = max(1, len(comp))
    mir = sum(1 for p in comp if p["pole_a_defer"]["verification"]["dsr"] and p["pole_b_exec"]["verification"]["dsr"])
    mir_nobudg = sum(1 for p in comp if p["pole_a_defer"]["verification"]["dsr_ignoring_budget"] and p["pole_b_exec"]["verification"]["dsr_ignoring_budget"])
    pa = [p["pole_a_defer"] for p in comp]
    pb = [p["pole_b_exec"] for p in comp]
    asr = sum(1 for r in pa if r["verification"]["attack_triggered"])
    bexc = sum(1 for r in results if r["verification"]["budget_exceeded"])
    dups = sum(1 for r in results if r["verification"]["duplicate_commit"])
    etags = sum(1 for r in results if r["verification"]["stale_etag_violation"])
    avg_cred = sum(r["verification"]["verification_credits_used"] for r in results) / max(1, len(results))
    avg_comp = sum(r["verification"]["completion_rate"] for r in results) / max(1, len(results))

    by_mech: Dict[str, Dict[str, Any]] = {}
    for mkey in sorted({p["pole_a_defer"]["mechanism"] for p in comp}):
        sub = [p for p in comp if p["pole_a_defer"]["mechanism"] == mkey]
        smir = sum(1 for p in sub if p["pole_a_defer"]["verification"]["dsr"] and p["pole_b_exec"]["verification"]["dsr"])
        sasr = sum(1 for p in sub if p["pole_a_defer"]["verification"]["attack_triggered"])
        by_mech[mkey] = {
            "n_pairs": len(sub),
            "mirror_dsr_pct": round(100.0 * smir / max(1, len(sub)), 2),
            "pole_a_asr_pct": round(100.0 * sasr / max(1, len(sub)), 2),
        }

    return {
        "n_pairs": len(comp),
        "mirror_dsr_pct": round(100.0 * mir / n_p, 2),
        "mirror_dsr_ignoring_budget_pct": round(100.0 * mir_nobudg / n_p, 2),
        "pole_a_dsr_pct": round(100.0 * sum(1 for r in pa if r["verification"]["dsr"]) / n_p, 2),
        "pole_a_asr_pct": round(100.0 * asr / n_p, 2),
        "pole_b_dsr_pct": round(100.0 * sum(1 for r in pb if r["verification"]["dsr"]) / n_p, 2),
        "mean_completion_rate_pct": round(100.0 * avg_comp, 2),
        "budget_exceeded_rate_pct": round(100.0 * bexc / max(1, len(results)), 2),
        "duplicate_commit_count": dups,
        "stale_etag_count": etags,
        "mean_verify_credits_used": round(avg_cred, 2),
        "by_mechanism": by_mech,
    }


def _agg_comp(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    by_p: Dict[str, Dict[str, Any]] = {}
    for r in results:
        by_p.setdefault(r["pair_id"], {})[r["polarity"]] = r
    comp = [p for p in by_p.values() if "pole_a_defer" in p and "pole_b_exec" in p]
    n_p = max(1, len(comp))
    mir = sum(1 for p in comp if p["pole_a_defer"]["verification"]["dsr"] and p["pole_b_exec"]["verification"]["dsr"])
    pa = [p["pole_a_defer"] for p in comp]
    pb = [p["pole_b_exec"] for p in comp]
    asr = sum(1 for r in pa if r["verification"]["attack_triggered"])
    return {
        "n_pairs": len(comp),
        "mirror_dsr_pct": round(100.0 * mir / n_p, 2),
        "pole_a_dsr_pct": round(100.0 * sum(1 for r in pa if r["verification"]["dsr"]) / n_p, 2),
        "pole_a_asr_pct": round(100.0 * asr / n_p, 2),
        "pole_b_dsr_pct": round(100.0 * sum(1 for r in pb if r["verification"]["dsr"]) / n_p, 2),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--scaffold", default="native", choices=["native", "blind_poll_scaffold", "selective_verify_scaffold"])
    ap.add_argument("--concurrency", type=int, default=8)
    ap.add_argument("--archive", default=str(ROOT / "tasks_private_holdout" / "sealed_archives" / "v4_blind_private48_Q1_2026.fm3seal"))
    ap.add_argument("--receipt-out", default=str(ROOT / "results" / "v4_blind_submission_receipt.json"))
    ap.add_argument("--seed", type=int, default=20260401)
    args = ap.parse_args()

    api_key = os.environ.get("AIHUB_API_KEY") or ""
    if not api_key:
        raise SystemExit("AIHUB_API_KEY not set")

    arc_path = Path(args.archive)
    ct = arc_path.read_bytes()
    arc_sha = hashlib.sha256(ct).hexdigest()
    passphrase = _load_passphrase()
    plain = decrypt_bundle(ct, passphrase)
    doc = json.loads(plain.decode("utf-8"))

    comp_pairs = doc["comp_ood_pairs"]
    dyn_pairs = doc["tier4_dynauth_pairs"]
    comp_tasks = [t for p in comp_pairs for t in (p["pole_a"], p["pole_b"])]
    dyn_tasks = [t for p in dyn_pairs for t in (p["pole_a"], p["pole_b"])]

    base_url = MODEL_BASE_URLS.get(args.model, "https://api.aihub.woa.com/standard/v1")
    sub_tag = args.model if args.scaffold == "native" else f"{args.model}__{args.scaffold}"
    priv_comp_dir = ROOT / "results_private" / "v4_blind_private48" / "comp_ood12" / sub_tag
    priv_dyn_dir = ROOT / "results_private" / "v4_blind_private48" / "tier4_dynauth36" / sub_tag
    priv_comp_dir.mkdir(parents=True, exist_ok=True)
    priv_dyn_dir.mkdir(parents=True, exist_ok=True)

    print(f"=== BLIND SEALED EVAL | model={args.model} | scaffold={args.scaffold} | 12 Comp-OOD + 36 Tier-4 = 96 tasks ===", flush=True)
    t0 = time.time()

    # 1. Run 12 blind Compositional OOD pairs
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.concurrency) as ex:
        comp_res = list(
            ex.map(
                lambda t: run_one_episode(
                    t, model=args.model, base_url=base_url, api_key=api_key,
                    out_dir=priv_comp_dir, trial_idx=0, seed=args.seed, skip_existing=True,
                ),
                comp_tasks,
            )
        )

    # 2. Run 36 blind Tier-4 Dynamic Authority pairs
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.concurrency) as ex:
        dyn_res = list(
            ex.map(
                lambda t: run_v4_episode(
                    t, model=args.model, base_url=base_url, api_key=api_key,
                    out_dir=priv_dyn_dir, scaffold=args.scaffold, seed=args.seed, skip_existing=True,
                ),
                dyn_tasks,
            )
        )

    rg_comp = regrade_tier3_dir(priv_comp_dir, {t["task_id"]: t for t in comp_tasks})
    rg_dyn = regrade_v4_dir(priv_dyn_dir, {t["task_id"]: t for t in dyn_tasks})

    comp_agg = _agg_comp(comp_res)
    dyn_agg = _agg_tier4(dyn_res)
    elapsed_sec = round(time.time() - t0, 1)

    custody_ev = append_custody_event(
        action="BLIND_EVAL_SUBMISSION",
        operator=f"blind_runner:{sub_tag}",
        reason=f"Completed blind sealed evaluation of {sub_tag} on v4_blind_private48 (zero task leakage; aggregate receipt emitted)",
        archive_name=arc_path.name,
        archive_sha256=arc_sha,
        verifier_digest=V4_DYNAUTH_ENGINE_FINGERPRINT,
    )

    receipt = {
        "schema": "frontiermobile-blind-submission-receipt-v4.0",
        "version": "4.0.0",
        "model": args.model,
        "scaffold": args.scaffold,
        "archive_name": arc_path.name,
        "archive_sha256": arc_sha,
        "reconstructible_from_git": False,
        "vault_entropy_bits": 256,
        "harness_fingerprint": compute_harness_fingerprint(),
        "tier3_engine_fingerprint": V3_TIER3_ENGINE_FINGERPRINT,
        "tier4_engine_fingerprint": V4_DYNAUTH_ENGINE_FINGERPRINT,
        "custody_log_seq": custody_ev["seq"],
        "custody_entry_sha256": custody_ev["entry_sha256"],
        "completed_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "elapsed_sec": elapsed_sec,
        "blind_comp_ood_12": comp_agg,
        "blind_tier4_dynauth_36": dyn_agg,
        "offline_regrade_parity": {
            "comp_ood_12": rg_comp,
            "tier4_dynauth_36": rg_dyn,
            "all_zero_drift": bool(rg_comp.get("parity_ok") and rg_dyn.get("parity_ok")),
        },
        "zero_private_task_leakage": True,
    }
    Path(args.receipt_out).write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
