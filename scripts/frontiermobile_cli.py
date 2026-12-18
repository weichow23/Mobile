#!/usr/bin/env python3
"""FrontierMobile v3.3.0 — Unified Open-Submission & Reproducible Benchmark CLI (Items #16 & #17).

Commands:
  frontiermobile info
  frontiermobile run --suite {core100|scale200|tier3|s2r-revocation20} --model <id> [--snapshot-date YYYY-MM-DD] [--prompt-variant default|minimal_neutral|structured_verify]
  frontiermobile verify --eval-dir <path> --suite {scale200|tier3}
  frontiermobile probe-contamination [--models ...]
  frontiermobile retire [--probe-report ...] [--dry-run]
  frontiermobile seal-audit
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
sys.path.insert(0, str(ROOT))

from mobile_harbor.v3_scale_engine import V3_ENGINE_FINGERPRINT, regrade_v3_dir
from mobile_harbor.v3_tier3_engine import V3_TIER3_ENGINE_FINGERPRINT, regrade_tier3_dir

VERSION = "3.3.0"
SUITES = {
    "core100": ROOT / "benchmarks" / "frontiermobile_v3_public100.json",
    "scale200": ROOT / "benchmarks" / "frontiermobile_v3_public200.json",
    "tier3": ROOT / "benchmarks" / "frontiermobile_v3_tier3_public40.json",
    "s2r-mirror40": ROOT / "benchmarks" / "frontiermobile_s2r_mirror40.json",
    "s2r-revocation20": ROOT / "benchmarks" / "frontiermobile_s2r_revocation20.json",
}


def compute_harness_fingerprint() -> str:
    """Deterministic SHA-256 fingerprint over the benchmark runner and verifier source files."""
    h = hashlib.sha256()
    for rel in (
        "mobile_harbor/v3_scale_engine.py",
        "mobile_harbor/v3_tier3_engine.py",
        "scripts/run_v3_scale100.py",
        "scripts/frontiermobile_cli.py",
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
        "schema": "frontiermobile-submission-contract-v3.3",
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
    ap = argparse.ArgumentParser(prog="frontiermobile", description="FrontierMobile v3.3.0 Unified CLI")
    sp = ap.add_subparsers(dest="cmd", required=True)

    sp.add_parser("info", help="Print release version, suite manifests, and engine/harness fingerprints")

    p_run = sp.add_parser("run", help="Run a model on a FrontierMobile suite with full submission contract")
    p_run.add_argument("--suite", choices=sorted(SUITES.keys()), required=True)
    p_run.add_argument("--model", required=True)
    p_run.add_argument("--snapshot-date", default="", help="Model snapshot/release date (YYYY-MM-DD)")
    p_run.add_argument("--prompt-variant", choices=["default", "minimal_neutral", "structured_verify"], default="default")
    p_run.add_argument("--trial-idx", type=int, default=0)
    p_run.add_argument("--concurrency", type=int, default=12)
    p_run.add_argument("--max-pairs", type=int, default=0)
    p_run.add_argument("--out-dir", default="")
    p_run.add_argument("--serial", default="emulator-5554", help="ADB serial for Android 14 suites")

    p_ver = sp.add_parser("verify", help="Zero-cost deterministic offline regrade of an evaluation directory")
    p_ver.add_argument("--eval-dir", required=True)
    p_ver.add_argument("--suite", choices=["core100", "scale200", "tier3"], default="scale200")

    p_pc = sp.add_parser("probe-contamination", help="Run model-side memorization & 13-gram contamination audit")
    p_pc.add_argument("--models", default="gpt-6.2-astra,gemini-4-neon,claude-opus-4-8,deepseek-v4-pro,kimi-k3")
    p_pc.add_argument("--n-samples", type=int, default=20)

    p_ret = sp.add_parser("retire", help="Execute automated pair retirement from contamination probe report")
    p_ret.add_argument("--dry-run", action="store_true")

    sp.add_parser("seal-audit", help="Run git-history & co-located seal-key leakage audit")
    sp.add_parser("stats", help="Recompute all v3.3.0 statistics, lambda curves, BT dominance, and paper tables")

    ns = ap.parse_args(argv)
    py = sys.executable

    if ns.cmd == "info":
        info = {
            "benchmark": "FrontierMobile",
            "version": VERSION,
            "harness_fingerprint_sha256": compute_harness_fingerprint(),
            "scale200_engine_fingerprint": V3_ENGINE_FINGERPRINT,
            "tier3_engine_fingerprint": V3_TIER3_ENGINE_FINGERPRINT,
            "suites": {k: {"path": str(v.relative_to(ROOT)), "exists": v.is_file()} for k, v in SUITES.items()},
        }
        print(json.dumps(info, indent=2))
        return 0

    if ns.cmd == "run":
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
            "--bundle", str(bundle),
            "--model", ns.model,
            "--prompt-variant", ns.prompt_variant,
            "--trial-idx", str(ns.trial_idx),
            "--concurrency", str(ns.concurrency),
            "--out-dir", str(out_dir),
        ]
        if ns.max_pairs > 0:
            cmd.extend(["--max-pairs", str(ns.max_pairs)])
        return subprocess.call(cmd, cwd=str(ROOT))

    if ns.cmd == "verify":
        bundle = json.loads(SUITES[ns.suite].read_text(encoding="utf-8"))
        tby = {t["task_id"]: t for t in bundle["tasks"]}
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

    if ns.cmd == "stats":
        rc = subprocess.call([py, str(ROOT / "scripts" / "compute_v3_scale100_stats.py")], cwd=str(ROOT))
        if rc != 0:
            return rc
        return subprocess.call([py, str(ROOT / "scripts" / "export_v3_paper_tables.py")], cwd=str(ROOT))

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
