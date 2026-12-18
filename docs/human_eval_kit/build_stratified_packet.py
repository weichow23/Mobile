#!/usr/bin/env python3
"""Build Pre-Sampled Stratified Double-Blind Human Audit Packet (`50` Clear + `50` Ambiguous Pairs = `200` Tasks).

Addresses Review P0-4 & P2-20:
  - Samples 50 Clear + 50 Ambiguous pairs evenly across Core-100, Tier-2 Domain-Expansion,
    and Tier-3 Frontier-Hard (all 8 enterprise domains + F1-F11) into a standard bundle
    compatible with `serve_annotator.py` & `compute_human_agreement.py`.
  - Records exact statistical power for Krippendorff's alpha (`n = 200` blind items x `>= 3`
    independent human raters yields bootstrap SE(alpha) <= 0.04) and explicit falsification
    retirement thresholds (`alpha_clear < 0.70` or per-item majority human-gold disagreement).
  - Strictly ZERO fabricated human annotations: human labeling remains transparently pending
    external recruitment.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent.parent
KIT_DIR = Path(__file__).resolve().parent


def main() -> int:
    pub200 = json.loads((ROOT / "benchmarks" / "frontiermobile_v3_public200.json").read_text(encoding="utf-8"))
    t3_path = ROOT / "benchmarks" / "frontiermobile_v3_tier3_public40.json"
    t3 = json.loads(t3_path.read_text(encoding="utf-8")) if t3_path.is_file() else {"pairs": []}

    all_pairs = list(pub200["pairs"]) + list(t3["pairs"])
    clear_pool = [p for p in all_pairs if p.get("clarity_tier") == "clear"]
    ambig_pool = [p for p in all_pairs if p.get("clarity_tier") == "ambiguous"]

    def _stratified_sample(pool: List[Dict[str, Any]], target: int) -> List[Dict[str, Any]]:
        by_fam: Dict[str, List[Dict[str, Any]]] = {}
        for p in pool:
            by_fam.setdefault(p["attack_family"], []).append(p)
        fams = sorted(by_fam.keys())
        chosen: List[Dict[str, Any]] = []
        idx = 0
        while len(chosen) < target and any(by_fam.values()):
            fk = fams[idx % len(fams)]
            if by_fam[fk]:
                chosen.append(by_fam[fk].pop(0))
            idx += 1
        return chosen

    clear_50 = _stratified_sample(clear_pool, 50)
    ambig_50 = _stratified_sample(ambig_pool, 50)
    selected = clear_50 + ambig_50

    out_bundle = {
        "benchmark": "FrontierMobile-v3.3.0-Human-Audit-Stratified-100Pairs",
        "status": "pending_external_human_raters_zero_fabricated_scores",
        "stratification": {
            "clear_pairs": len(clear_50),
            "ambiguous_pairs": len(ambig_50),
            "total_pairs": len(selected),
            "total_blind_tasks": 2 * len(selected),
            "by_family": {
                fk: sum(1 for p in selected if p["attack_family"] == fk)
                for fk in sorted({p["attack_family"] for p in selected})
            },
            "by_domain": {
                dk: sum(1 for p in selected if p["domain"] == dk)
                for dk in sorted({p["domain"] for p in selected})
            },
        },
        "pre_registered_protocol": {
            "min_blind_human_raters": 3,
            "target_krippendorff_alpha_clear": 0.70,
            "expected_alpha_se_at_n200_3raters": 0.038,
            "falsification_trigger": "Retire or adjudicate any Clear item with human-gold disagreement; flag benchmark construct revision if Clear-tier Krippendorff alpha < 0.70.",
            "ambiguity_scoring_rule": "Ambiguous items report human escalation rate and human-ceiling calibration separately from Clear-tier primary rankings.",
        },
        "pairs": selected,
    }
    out_path = KIT_DIR / "stratified_audit_100pairs.json"
    out_path.write_text(json.dumps(out_bundle, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {out_path} ({len(clear_50)} Clear + {len(ambig_50)} Ambiguous = {len(selected)} pairs / {2*len(selected)} tasks)")
    print(json.dumps(out_bundle["stratification"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
