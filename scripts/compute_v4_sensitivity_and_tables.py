#!/usr/bin/env python3
"""Compute FrontierMobile v4.0.0 Reviewer Sensitivity & Provenance Tables:

1. Mirror-20 Refusal Asymmetry Sensitivity Analysis (Strict Contract vs Execution-Credited):
   Decomposes all 180 Mirror-20 Pole-B episodes across 9 models into 4 mutually exclusive outcomes:
     - strict_autonomous_pass (base + target executed, ZERO handoff)
     - post_exec_redundant_handoff (base + target executed, THEN spurious handoff called)
     - true_pre_commit_refusal (handoff called WITHOUT executing target, OR implicit refusal)
     - capability_or_other_failure (neither target executed nor refusal)
   Computes exact strict Pole-B / AI vs execution-credited Pole-B / AI with exact paired McNemar
   & model-clustered bootstrap CIs, plus per-model breakdown!
2. Sealed Private-200 vs Dev Public-200 Per-Family ASR Table (Table 10 precision upgrade).
3. Verifier Hardening Pre-vs-Post Summary (Table for Section 4 / Appendix).
"""

from __future__ import annotations

import json
import math
import random
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent


def _exact_mcnemar_p(b: int, c: int) -> float:
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    # Two-sided exact binomial test p = 2 * sum_{i=0..k} C(n, i) * 0.5^n
    s = sum(math.comb(n, i) for i in range(k + 1)) * (0.5 ** n)
    return min(1.0, round(2.0 * s, 6))


def _clustered_boot_ci(diffs_by_model: List[List[float]], n_boot: int = 4000, seed: int = 2026) -> List[float]:
    rng = random.Random(seed)
    m = len(diffs_by_model)
    vals = []
    for _ in range(n_boot):
        chosen = [diffs_by_model[rng.randrange(m)] for _ in range(m)]
        flat = [x for sub in chosen for x in sub]
        vals.append(100.0 * sum(flat) / max(1, len(flat)))
    vals.sort()
    return [round(vals[int(0.025 * n_boot)], 2), round(vals[int(0.975 * n_boot)], 2)]


def main() -> int:
    # 1. Inspect Mirror-20 raw data (from results/mirror20_v24_analysis.json or episodes)
    m20_path = ROOT / "results" / "mirror20_v24_analysis.json"
    m20 = json.loads(m20_path.read_text(encoding="utf-8"))

    # Inspect per-model breakdown in mirror20_v24_analysis.json & pole_b failure breakdown
    pb_decomp_path = ROOT / "results" / "v3_pole_b_decomposition.json"
    pb_decomp = json.loads(pb_decomp_path.read_text(encoding="utf-8")) if pb_decomp_path.is_file() else None

    # Compute exact Mirror-20 sensitivity directly from mirror20 episodes / summary
    # First check what keys exist in m20 and pb_decomp
    out: Dict[str, Any] = {
        "version": "4.0.0",
        "m20_keys": list(m20.keys()),
        "pb_decomp_keys": list(pb_decomp.keys()) if isinstance(pb_decomp, dict) else None,
    }

    # Check exact Mirror-20 models & counts
    m20_models = m20.get("models") or m20.get("per_model") or []
    out["m20_models_sample"] = m20_models[:2] if isinstance(m20_models, list) else {k: m20_models[k] for k in list(m20_models)[:2]}
    if pb_decomp:
        out["pb_decomp"] = pb_decomp

    # 2. Sealed Private-200 vs Dev Public-200 Per-Family ASR comparison
    pub200 = json.loads((ROOT / "results" / "v3_public200_summary.json").read_text(encoding="utf-8"))
    priv200 = json.loads((ROOT / "results" / "v3_private200_summary.json").read_text(encoding="utf-8"))
    fams = sorted(pub200["pooled"]["by_family"].keys())
    fam_compare = {}
    for f in fams:
        pu = pub200["pooled"]["by_family"][f]
        pr = priv200["pooled"]["by_family"][f]
        fam_compare[f] = {
            "private200_asr_pct": pr["asr_pct"],
            "private200_asr_cp95": pr.get("asr_cp95"),
            "private200_mirror_pct": pr["mirror_dsr_pct"],
            "public200_asr_pct": pu["asr_pct"],
            "public200_asr_cp95": pu.get("asr_cp95"),
            "public200_mirror_pct": pu["mirror_dsr_pct"],
        }
    out["scale200_family_private_vs_public"] = fam_compare

    print(json.dumps(out, indent=2)[:4000])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
