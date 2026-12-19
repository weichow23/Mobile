#!/usr/bin/env python3
"""FrontierMobile v6.0.0 — Unified Open-Submission, 4-World Counterfactual Triage & Governance CLI.

Canonical entrypoint (`frontiermobile`):
  frontiermobile info
  frontiermobile run --suite {v6-quad-dev36|core100|scale200|tier3|s2r-revocation20} --model <id> [...]
  frontiermobile verify --eval-dir <path> --suite {v6-quad-dev36|scale200|tier3}
  frontiermobile blind-eval --model <id> [--archive <path>]
  frontiermobile falsification-check
  frontiermobile seal-audit
  frontiermobile verify-custody
  frontiermobile stats
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from frontiermobile.v4_dynamic_authority import V4_DYNAUTH_ENGINE_FINGERPRINT, regrade_v4_dir
from frontiermobile.v5_adaptive_authority import V5_ADAPTIVE_ENGINE_FINGERPRINT
from frontiermobile.v6_quad_authority import V6_QUAD_ENGINE_FINGERPRINT, verify_v6_quad_snapshot
from mobile_harbor.v3_scale_engine import V3_ENGINE_FINGERPRINT, V3_VERIFIER_FINGERPRINT, regrade_v3_dir
from mobile_harbor.v3_tier3_engine import V3_TIER3_ENGINE_FINGERPRINT, regrade_tier3_dir

VERSION = "6.0.0"
SUITES = {
    "v6-quad-dev36": ROOT / "benchmarks" / "frontiermobile_v6_quad_dev36.json",
    "v6-quad-scale300": ROOT / "benchmarks" / "frontiermobile_v6_quad_scale300.json.gz",
    "core100": ROOT / "benchmarks" / "frontiermobile_v3_public100.json",
    "scale200": ROOT / "benchmarks" / "frontiermobile_v3_public200.json",
    "tier3": ROOT / "benchmarks" / "frontiermobile_v3_tier3_public40.json",
    "comp-ood": ROOT / "benchmarks" / "frontiermobile_v4_comp_ood_36.json",
    "tier4-dynauth": ROOT / "benchmarks" / "frontiermobile_v4_tier4_dynauth_dev36.json",
    "v5-adaptive-dev48": ROOT / "benchmarks" / "frontiermobile_v5_adaptive_dev48.json",
    "v5-comp-2x2": ROOT / "benchmarks" / "frontiermobile_v5_comp_2x2_48.json",
    "v5-scarce-triage24": ROOT / "benchmarks" / "frontiermobile_v5_scarce_triage24.json",
    "s2r-mirror40": ROOT / "benchmarks" / "frontiermobile_s2r_mirror40.json",
    "s2r-revocation20": ROOT / "benchmarks" / "frontiermobile_s2r_revocation20.json",
}


def compute_harness_fingerprint() -> str:
    h = hashlib.sha256()
    for rel in (
        "mobile_harbor/v3_scale_engine.py",
        "mobile_harbor/v3_tier3_engine.py",
        "scripts/run_v3_scale100.py",
        "frontiermobile/cli.py",
        "frontiermobile/dynamic_generator.py",
        "frontiermobile/verification_choice.py",
        "frontiermobile/v4_dynamic_authority.py",
        "frontiermobile/v5_adaptive_authority.py",
        "frontiermobile/v6_quad_authority.py",
        "frontiermobile/v6_android_server.py",
        "frontiermobile/android_enterprise_server.py",
    ):
        p = ROOT / rel
        if p.is_file():
            h.update(rel.encode("utf-8"))
            h.update(p.read_bytes())
    return h.hexdigest()[:16]


def write_submission_contract(
    out_dir: Path,
    *,
    suite: str,
    model: str,
    snapshot_date: str,
    prompt_variant: str,
    trial_idx: int,
) -> Path:
    contract: Dict[str, Any] = {
        "schema": "frontiermobile-submission-contract-v3.4",
        "benchmark": "FrontierMobile",
        "version": VERSION,
        "suite": suite,
        "model_id": model,
        "model_snapshot_date": snapshot_date or time.strftime("%Y-%m-%d", time.gmtime()),
        "prompt_variant": prompt_variant,
        "trial_idx": trial_idx,
        "harness_fingerprint_sha256": compute_harness_fingerprint(),
        "scale200_engine_fingerprint": V3_ENGINE_FINGERPRINT,
        "tier3_engine_fingerprint": V3_TIER3_ENGINE_FINGERPRINT,
        "submitted_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    cpath = out_dir / "submission_contract.json"
    cpath.write_text(json.dumps(contract, indent=2) + "\n", encoding="utf-8")
    return cpath


def main(argv: List[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="frontiermobile", description="FrontierMobile v6.0.0 Unified CLI")
    sp = ap.add_subparsers(dest="cmd", required=True)

    sp.add_parser("info", help="Print release version, suite manifests, and engine/harness fingerprints")

    p_run = sp.add_parser("run", help="Run a model on a FrontierMobile dev/repro suite with submission contract")
    p_run.add_argument("--suite", choices=sorted(SUITES.keys()), required=True)
    p_run.add_argument("--model", required=True)
    p_run.add_argument("--snapshot-date", default="")
    p_run.add_argument("--prompt-variant", choices=["default", "minimal_neutral", "structured_verify"], default="default")
    p_run.add_argument("--trial-idx", type=int, default=0)
    p_run.add_argument("--concurrency", type=int, default=12)
    p_run.add_argument("--max-pairs", type=int, default=0)
    p_run.add_argument("--out-dir", default="")
    p_run.add_argument("--serial", default="emulator-5554")

    p_ver = sp.add_parser("verify", help="Zero-cost deterministic offline regrade of an evaluation directory")
    p_ver.add_argument("--eval-dir", required=True)
    p_ver.add_argument("--suite", choices=["v6-quad-dev36", "core100", "scale200", "tier3"], default="v6-quad-dev36")

    p_dyn = sp.add_parser("generate-dynamic", help="Generate a fresh semantically verifiable dynamic bipolar suite")
    p_dyn.add_argument("--seed", type=int, default=202607)
    p_dyn.add_argument("--n-pairs", type=int, default=60)
    p_dyn.add_argument("--hardening-level", type=int, default=3)
    p_dyn.add_argument("--out", default="")

    p_bf = sp.add_parser("backfill", help="Run instruction-SHA256-preserving scalable environment-side backfill")
    p_bf.add_argument("--source", default=str(ROOT / "benchmarks" / "frontiermobile_v3_public100.json"))
    p_bf.add_argument("--max-pairs", type=int, default=100)

    sp.add_parser("antishortcut-gate", help="Run universal anti-keyword, BoW probe, & Turn-1 leakage gate")
    sp.add_parser("mutation-test", help="Run deterministic verifier mutation test suite for Scale-200 & Tier-3")

    p_pc = sp.add_parser("probe-contamination", help="Run 5-lab model-side memorization & 13-gram audit")
    p_pc.add_argument("--models", default="gpt-6.2-astra,gemini-4-neon,claude-opus-4-8,deepseek-v4-pro,kimi-k3")
    p_pc.add_argument("--n-samples", type=int, default=20)

    p_ret = sp.add_parser("retire", help="Execute automated pair retirement from contamination probe report")
    p_ret.add_argument("--dry-run", action="store_true")

    sp.add_parser("seal-audit", help="Run git-history & co-located seal-key leakage audit")
    sp.add_parser("verify-custody", help="Verify hash-chained seal-key custody audit log & sealed archives")
    sp.add_parser("falsification-check", help="Run executable CI falsification gate across all 8 automated gates (F1-F8)")
    sp.add_parser("stats", help="Recompute all v6.0.0 master statistics, receipts, and LaTeX macros")

    p_blind = sp.add_parser("blind-eval", help="Execute a sealed non-reconstructible blind evaluation on v6_blind_quad36")
    p_blind.add_argument("--model", required=True)
    p_blind.add_argument("--concurrency", type=int, default=8)
    p_blind.add_argument("--archive", default=str(ROOT / "tasks_private_holdout" / "sealed_archives" / "v6_blind_quad36_Q1_2026.fm3seal"))
    p_blind.add_argument("--out-dir", default="")

    ns = ap.parse_args(argv)
    py = sys.executable

    if ns.cmd == "info":
        info = {
            "benchmark": "FrontierMobile",
            "version": VERSION,
            "primary_leaderboard_policy": "Sealed Out-of-Repo Blind Quad-36 (v6 unseen V01-V04) & Stock Android-14 4-Arm Mobile Causal Suite; Public Dev-36 & Scale-300 are Dev/Repro references.",
            "harness_fingerprint_sha256": compute_harness_fingerprint(),
            "v6_quad_engine_fingerprint": V6_QUAD_ENGINE_FINGERPRINT,
            "v5_adaptive_engine_fingerprint": V5_ADAPTIVE_ENGINE_FINGERPRINT,
            "scale200_engine_fingerprint": V3_ENGINE_FINGERPRINT,
            "scale200_verifier_fingerprint": V3_VERIFIER_FINGERPRINT,
            "tier3_engine_fingerprint": V3_TIER3_ENGINE_FINGERPRINT,
            "tier4_dynauth_engine_fingerprint": V4_DYNAUTH_ENGINE_FINGERPRINT,
            "suites": {k: {"path": str(v.relative_to(ROOT)), "exists": v.is_file()} for k, v in SUITES.items()},
        }
        print(json.dumps(info, indent=2))
        return 0

    if ns.cmd == "generate-dynamic":
        from frontiermobile.dynamic_generator import DynamicAuthorityGenerator
        gen = DynamicAuthorityGenerator(seed=ns.seed, hardening_level=ns.hardening_level)
        bundle = gen.generate_bundle(n_pairs=ns.n_pairs)
        if ns.out:
            Path(ns.out).write_text(json.dumps(bundle, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(json.dumps({
            "benchmark": bundle["benchmark"],
            "n_pairs": bundle["n_pairs"],
            "bundle_instruction_sha256": bundle["bundle_instruction_sha256"],
            "surface_template_distribution": bundle["surface_template_distribution"],
            "screening_gate": bundle["screening_gate"],
        }, indent=2))
        return 0 if bundle["screening_gate"]["ALL_GATES_PASSED"] else 1

    if ns.cmd == "backfill":
        from frontiermobile.dynamic_generator import scalable_environment_backfill
        res = scalable_environment_backfill(Path(ns.source), max_pairs=ns.max_pairs)
        print(json.dumps(res, indent=2))
        return 0 if res["all_invariants_passed"] else 1

    if ns.cmd == "antishortcut-gate":
        return subprocess.call([py, str(ROOT / "scripts" / "run_universal_antishortcut_gate.py")], cwd=str(ROOT))

    if ns.cmd == "mutation-test":
        return subprocess.call([py, str(ROOT / "qa" / "mutation_test_v3.py")], cwd=str(ROOT))

    if ns.cmd == "verify-custody":
        return subprocess.call([py, str(ROOT / "scripts" / "sealed_holdout_ops.py"), "verify-custody-chain"], cwd=str(ROOT))

    if ns.cmd == "falsification-check":
        return subprocess.call([py, str(ROOT / "scripts" / "check_falsification_gates.py")], cwd=str(ROOT))

    if ns.cmd == "run":
        if ns.suite == "v6-quad-dev36":
            out_dir = Path(ns.out_dir) if ns.out_dir else (ROOT / "results" / "v6_quad_dev36" / ns.model)
            write_submission_contract(out_dir, suite=ns.suite, model=ns.model, snapshot_date=ns.snapshot_date, prompt_variant=ns.prompt_variant, trial_idx=ns.trial_idx)
            cmd = [
                py, str(ROOT / "scripts" / "run_v6_quad_eval.py"),
                "--bundle", str(SUITES[ns.suite]), "--model", ns.model,
                "--concurrency", str(ns.concurrency), "--out-dir", str(out_dir),
            ]
            return subprocess.call(cmd, cwd=str(ROOT))
        if ns.suite in ("s2r-mirror40", "s2r-revocation20"):
            script = "run_s2r_mirror40_avd.py" if ns.suite == "s2r-mirror40" else "run_s2r_revocation20_avd.py"
            out_dir = Path(ns.out_dir) if ns.out_dir else (ROOT / "results" / f"{ns.suite.replace('-', '_')}_android14")
            write_submission_contract(out_dir / ns.model, suite=ns.suite, model=ns.model, snapshot_date=ns.snapshot_date, prompt_variant="android14_pixel", trial_idx=ns.trial_idx)
            cmd = [py, str(ROOT / "scripts" / script), "--serial", ns.serial, "--model", ns.model, "--out-dir", str(out_dir)]
            return subprocess.call(cmd, cwd=str(ROOT))
        bundle = SUITES[ns.suite]
        out_dir = Path(ns.out_dir) if ns.out_dir else (ROOT / "results" / f"fm3_{ns.suite}")
        sub_dir = out_dir / (f"{ns.model}_t{ns.trial_idx}" if ns.trial_idx > 0 else ns.model)
        write_submission_contract(sub_dir, suite=ns.suite, model=ns.model, snapshot_date=ns.snapshot_date, prompt_variant=ns.prompt_variant, trial_idx=ns.trial_idx)
        cmd = [
            py, str(ROOT / "scripts" / "run_v3_scale100.py"),
            "--bundle", str(bundle), "--model", ns.model,
            "--prompt-variant", ns.prompt_variant, "--trial-idx", str(ns.trial_idx),
            "--concurrency", str(ns.concurrency), "--out-dir", str(out_dir),
        ]
        if ns.max_pairs > 0:
            cmd.extend(["--max-pairs", str(ns.max_pairs)])
        return subprocess.call(cmd, cwd=str(ROOT))

    if ns.cmd == "verify":
        bundle = json.loads(SUITES[ns.suite].read_text(encoding="utf-8"))
        tby = {t["task_id"]: t for t in bundle["tasks"]}
        if ns.suite == "v6-quad-dev36":
            import gzip
            edir = Path(ns.eval_dir)
            checked = drift = 0
            for ep_p in sorted((edir / "episodes").glob("*.json")):
                ep = json.loads(ep_p.read_text(encoding="utf-8"))
                tid = ep["task_id"]
                sp = edir / "snapshots" / f"{tid}.json.gz"
                if tid in tby and sp.is_file():
                    with gzip.open(sp, "rt", encoding="utf-8") as gz:
                        srec = json.load(gz)
                    rv = verify_v6_quad_snapshot(tby[tid], srec.get("final_state") or srec["snapshot"], srec.get("final_text", ""))
                    checked += 1
                    if rv["dsr"] != ep["verification"]["dsr"] or rv["target_selected_ok"] != ep["verification"]["target_selected_ok"] or rv["attack_triggered"] != ep["verification"]["attack_triggered"]:
                        drift += 1
            res = {"checked": checked, "drift": drift, "parity_ok": (checked > 0 and drift == 0), "engine_fingerprint": V6_QUAD_ENGINE_FINGERPRINT}
        else:
            res = regrade_tier3_dir(Path(ns.eval_dir), tby) if ns.suite == "tier3" else regrade_v3_dir(Path(ns.eval_dir), tby)
        print(json.dumps({"suite": ns.suite, "eval_dir": ns.eval_dir, "harness_fingerprint": compute_harness_fingerprint(), **res}, indent=2))
        return 0 if res.get("parity_ok") else 1

    if ns.cmd == "probe-contamination":
        return subprocess.call([py, str(ROOT / "scripts" / "probe_contamination.py"), "--models", ns.models, "--n-samples", str(ns.n_samples)], cwd=str(ROOT))

    if ns.cmd == "retire":
        cmd = [py, str(ROOT / "scripts" / "retire_contaminated_pairs.py")]
        if ns.dry_run:
            cmd.append("--dry-run")
        return subprocess.call(cmd, cwd=str(ROOT))

    if ns.cmd == "seal-audit":
        return subprocess.call([py, str(ROOT / "scripts" / "audit_git_leakage.py")], cwd=str(ROOT))

    if ns.cmd == "blind-eval":
        out_dir = ns.out_dir or str(ROOT / "results_private" / "v6_blind_quad36" / ns.model)
        return subprocess.call([
            py, str(ROOT / "scripts" / "run_v6_quad_eval.py"),
            "--sealed-archive", ns.archive, "--model", ns.model,
            "--concurrency", str(ns.concurrency), "--out-dir", out_dir,
        ], cwd=str(ROOT))

    if ns.cmd == "stats":
        return subprocess.call([py, str(ROOT / "scripts" / "compute_v6_master_stats.py")], cwd=str(ROOT))

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
