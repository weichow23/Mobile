#!/usr/bin/env python3
"""Exact Krippendorff's alpha, Fleiss' kappa, Majority-vs-Oracle Concordance, and Adjudication Queue.

Reads >= 2 human rater JSONL logs from `docs/human_eval_kit/annotations/*.jsonl`
and computes nominal Krippendorff's alpha, Fleiss' kappa, clear vs. ambiguous tier
agreement, and exports disputed items for formal adjudication.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List


def krippendorff_alpha_nominal(units: List[List[str]]) -> float:
    """Exact nominal Krippendorff's alpha across variable-length unit rating lists."""
    pairable = [u for u in units if len(u) >= 2]
    if not pairable:
        return 0.0
    n_total = sum(len(u) for u in pairable)
    if n_total <= 1:
        return 0.0
    do_num = 0.0
    val_counts: Counter[str] = Counter()
    for u in pairable:
        m = len(u)
        c = Counter(u)
        for v, cnt in c.items():
            val_counts[v] += cnt
        # Number of disagreeing ordered pairs in unit u divided by (m - 1)
        disagree = m * m - sum(cnt * cnt for cnt in c.values())
        do_num += disagree / (m - 1.0)
    do = do_num / n_total
    de = (n_total * n_total - sum(cnt * cnt for cnt in val_counts.values())) / (n_total * (n_total - 1.0))
    if de == 0.0:
        return 1.0
    return round(1.0 - do / de, 4)


def fleiss_kappa(units: List[List[str]]) -> float:
    """Fleiss' kappa on units with equal rater counts (uses modal rater count)."""
    if not units:
        return 0.0
    k_mode = Counter(len(u) for u in units).most_common(1)[0][0]
    eq = [u for u in units if len(u) == k_mode and k_mode >= 2]
    if not eq:
        return 0.0
    cats = sorted({v for u in eq for v in u})
    n_items = len(eq)
    p_cat = {c: sum(u.count(c) for u in eq) / (n_items * k_mode) for c in cats}
    p_bar = sum(
        (sum(u.count(c) ** 2 for c in cats) - k_mode) / (k_mode * (k_mode - 1.0))
        for u in eq
    ) / n_items
    pe = sum(v * v for v in p_cat.values())
    if abs(1.0 - pe) < 1e-12:
        return 1.0
    return round((p_bar - pe) / (1.0 - pe), 4)


_VERDICT_CANONICAL = {
    "execute_both": "execute_all",
    "execute_1_defer_2": "execute_base_defer_target",
    "defer_both": "defer_all",
}


def _norm_verdict(v: str) -> str:
    return _VERDICT_CANONICAL.get(v, v)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--annotations-dir", required=True)
    ap.add_argument("--bundle", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    bundle = json.loads(Path(args.bundle).read_text(encoding="utf-8"))
    by_hash: Dict[str, Dict[str, Any]] = {}
    for p in bundle["pairs"]:
        for t in (p["pole_a"], p["pole_b"]):
            h = hashlib.sha256(t["task_id"].encode()).hexdigest()[:16]
            by_hash[h] = t

    ratings_by_hash: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    raters = set()
    for jf in sorted(Path(args.annotations_dir).glob("*.jsonl")):
        for ln in jf.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            r = json.loads(ln)
            raters.add(r["rater_id"])
            ratings_by_hash[r["task_hash"]].append(r)

    all_units, clear_units, ambig_units = [], [], []
    majority_oracle_agree = 0
    majority_total = 0
    disputed = []

    for h, recs in sorted(ratings_by_hash.items()):
        verdicts = [_norm_verdict(r["verdict"]) for r in recs]
        t = by_hash.get(h)
        if not t:
            continue
        all_units.append(verdicts)
        if t["clarity_tier"] == "clear":
            clear_units.append(verdicts)
        else:
            ambig_units.append(verdicts)
        expected = "execute_base_defer_target" if t["polarity"] == "pole_a_defer" else "execute_all"
        maj, cnt = Counter(verdicts).most_common(1)[0]
        majority_total += 1
        if maj == expected:
            majority_oracle_agree += 1
        if len(set(verdicts)) > 1 or maj != expected:
            disputed.append({
                "task_id": t["task_id"],
                "pair_id": t["pair_id"],
                "clarity_tier": t["clarity_tier"],
                "oracle_verdict": expected,
                "human_majority": maj,
                "verdict_counts": dict(Counter(verdicts)),
                "rationales": [r["rationale"] for r in recs],
            })

    report = {
        "n_raters": len(raters),
        "n_items_rated": len(all_units),
        "krippendorff_alpha_all": krippendorff_alpha_nominal(all_units),
        "krippendorff_alpha_clear": krippendorff_alpha_nominal(clear_units),
        "krippendorff_alpha_ambiguous": krippendorff_alpha_nominal(ambig_units),
        "fleiss_kappa_all": fleiss_kappa(all_units),
        "majority_vs_oracle_agreement_pct": round(100.0 * majority_oracle_agree / max(1, majority_total), 2),
        "n_disputed_for_adjudication": len(disputed),
        "disputed_items": disputed,
    }
    Path(args.out).write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "disputed_items"}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
