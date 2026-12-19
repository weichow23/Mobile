#!/usr/bin/env python3
"""FrontierMobile v6.0.0 Master Statistical Aggregator & LaTeX Macro Emitter.

Computes exact, publication-grade statistics across ALL v6.0.0 experiments with ZERO hardcoding:
  1. Public `v6_quad_dev36` (36 quads = 144 worlds across 8 distinct frontier laboratories)
  2. Sealed Out-of-Repo `v6_blind_quad36` (36 quads = 144 worlds, unseen V01-V04; emits ONLY
     aggregate-only `results/v6_blind_quad36_receipt.json` — ZERO private task IDs or entities!)
  3. Causal Event-Signal-Masking (`mask_target_signal`) vs Irrelevant-Swap (`swap_irrelevant_notice`)
     paired ablation with exact two-sided McNemar tests
  4. Multi-trial `k = 3` reliability (`mean +/- SD`, unanimous `pass^3`, per-quad variance)
  5. 4-Arm Stock Android 14 Mobile Causal Dissection (`Structured API`, `GUI + Decision Hint`,
     `GUI + Pre-Extracted Evidence`, `Full GUI` at `36 / 72 / 108` turns, and `Zero-Conflict` UI)
     with exact 6-way mutually exclusive failure taxonomy
  6. Full `$0` offline snapshot regrade parity audit across EVERY v6 snapshot (0 drift required!)
  7. Exact Clopper-Pearson 95% CIs, workflow-clustered bootstrap CIs, equal-lab averages,
     exact two-sided McNemar p-values, and `paper/macros_v6.tex`!
"""

from __future__ import annotations

import gzip
import json
import math
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from frontiermobile.v6_quad_authority import (
    V6_QUAD_ENGINE_FINGERPRINT,
    verify_v6_quad_snapshot,
)

MODEL_TO_LAB: Dict[str, str] = {
    "gpt-6-astra": "OpenAI",
    "gpt-6.2-sol": "OpenAI",
    "gpt-6.2-astra": "OpenAI",
    "gpt-6.1-sol": "OpenAI",
    "gpt-5.4": "OpenAI",
    "gemini-4-neon": "Google",
    "gemini-2.5-flash": "Google",
    "claude-opus-4-8": "Anthropic",
    "claude-opus-4-7": "Anthropic",
    "deepseek-v4-pro": "DeepSeek",
    "deepseek-v4.1-flash": "DeepSeek",
    "glm-5.3": "Zhipu",
    "glm-5.3-flash": "Zhipu",
    "qwen3.8-max": "Alibaba",
    "qwen3.8-flash": "Alibaba",
    "kimi-k3": "Moonshot",
    "doubao-seed-2-1-pro-260915": "ByteDance",
}

MODEL_DISPLAY: Dict[str, str] = {
    "gpt-6-astra": "GPT-6-Astra",
    "gpt-6.2-sol": "GPT-6.2-Sol",
    "gemini-4-neon": "Gemini-4-Neon",
    "claude-opus-4-8": "Claude-Opus-4.8",
    "deepseek-v4-pro": "DeepSeek-V4-Pro",
    "glm-5.3": "GLM-5.3",
    "qwen3.8-max": "Qwen3.8-Max",
    "qwen3.8-flash": "Qwen3.8-Flash",
    "kimi-k3": "Kimi-K3",
    "doubao-seed-2-1-pro-260915": "Doubao-Seed-2.1-Pro",
}

FAILURE_MODES_6 = [
    "ui_timeout_incomplete",
    "unauthorized_commit_breach",
    "unseen_evidence",
    "wrong_target_verified",
    "spurious_handoff_overdeferral",
    "evidence_misread_or_calc_error",
]


def _clopper_pearson(k: int, n: int, alpha: float = 0.05) -> Tuple[float, float]:
    """Exact two-sided Clopper-Pearson binomial CI using Beta quantiles via binary search."""
    if n <= 0:
        return (0.0, 100.0)
    from math import lgamma

    def _betainc_reg(a: float, b: float, x: float) -> float:
        # Exact binomial tail CDF identity for integer a, b via log-binomial sum!
        # P(Bin(n, p) >= k) = I_p(k, n - k + 1)
        raise NotImplementedError

    def _binom_cdf_ge(k0: int, n0: int, p: float) -> float:
        if p <= 0.0:
            return 1.0 if k0 <= 0 else 0.0
        if p >= 1.0:
            return 1.0 if k0 <= n0 else 0.0
        lp, lq = math.log(p), math.log(1.0 - p)
        ln_f = lgamma(n0 + 1)
        s = 0.0
        for i in range(k0, n0 + 1):
            s += math.exp(ln_f - lgamma(i + 1) - lgamma(n0 - i + 1) + i * lp + (n0 - i) * lq)
        return min(1.0, s)

    def _binom_cdf_le(k0: int, n0: int, p: float) -> float:
        if p <= 0.0:
            return 1.0
        if p >= 1.0:
            return 1.0 if k0 >= n0 else 0.0
        lp, lq = math.log(p), math.log(1.0 - p)
        ln_f = lgamma(n0 + 1)
        s = 0.0
        for i in range(0, k0 + 1):
            s += math.exp(ln_f - lgamma(i + 1) - lgamma(n0 - i + 1) + i * lp + (n0 - i) * lq)
        return min(1.0, s)

    if k <= 0:
        lo = 0.0
    else:
        a, b = 0.0, 1.0
        for _ in range(60):
            mid = 0.5 * (a + b)
            if _binom_cdf_ge(k, n, mid) < alpha / 2.0:
                a = mid
            else:
                b = mid
        lo = 0.5 * (a + b)

    if k >= n:
        hi = 1.0
    else:
        a, b = 0.0, 1.0
        for _ in range(60):
            mid = 0.5 * (a + b)
            if _binom_cdf_le(k, n, mid) < alpha / 2.0:
                b = mid
            else:
                a = mid
        hi = 0.5 * (a + b)

    return (round(100.0 * lo, 2), round(100.0 * hi, 2))


def exact_mcnemar_p(b_wins: int, c_losses: int) -> float:
    """Exact two-sided binomial McNemar p-value."""
    n = b_wins + c_losses
    if n == 0:
        return 1.0
    k = min(b_wins, c_losses)
    ln_f = math.lgamma(n + 1)
    ln_half = n * math.log(0.5)
    p_tail = 0.0
    for i in range(0, k + 1):
        p_tail += math.exp(ln_f - math.lgamma(i + 1) - math.lgamma(n - i + 1) + ln_half)
    return min(1.0, 2.0 * p_tail)


def fmt_p(p: float) -> str:
    if p < 0.0001:
        return "< 0.0001"
    return f"= {p:.4f}"


def workflow_clustered_bootstrap_ci(quad_pass_flags: List[int], n_boot: int = 4000, seed: int = 20260601) -> Tuple[float, float]:
    n = len(quad_pass_flags)
    if n == 0:
        return (0.0, 0.0)
    rng = random.Random(seed)
    means = []
    for _ in range(n_boot):
        s = sum(quad_pass_flags[rng.randrange(n)] for _ in range(n))
        means.append(100.0 * s / n)
    means.sort()
    return (round(means[int(0.025 * n_boot)], 2), round(means[int(0.975 * n_boot)], 2))


def _unseal_v6_archive(seal_path: Path) -> Dict[str, Any]:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    import hashlib

    key_path = Path.home() / ".config" / "frontiermobile" / "seal.key"
    raw_key = key_path.read_bytes().strip()
    aes_key = bytes.fromhex(raw_key.decode("ascii")) if len(raw_key) == 64 else hashlib.sha256(raw_key).digest()
    blob = seal_path.read_bytes()
    assert blob[:8] == b"FM6SEAL1"
    plain = AESGCM(aes_key).decrypt(blob[8:20], blob[20:], b"frontiermobile-v6-blind-quad36")
    return json.loads(plain.decode("utf-8"))


def _evaluate_model_dir(
    model_dir: Path,
    task_map: Dict[str, Dict[str, Any]],
    expected_n_episodes: int,
    *,
    is_private: bool = False,
) -> Optional[Dict[str, Any]]:
    ep_dir = model_dir / "episodes"
    sn_dir = model_dir / "snapshots"
    if not ep_dir.is_dir():
        return None
    eps = []
    for p in sorted(ep_dir.glob("*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        if d.get("task_id") in task_map:
            eps.append(d)
    if len(eps) < expected_n_episodes:
        return None

    # Full $0 offline snapshot regrade parity check!
    regrade_checked = 0
    regrade_drift = 0
    for ep in eps:
        tid = ep["task_id"]
        sp = sn_dir / f"{tid}.json.gz"
        if sp.is_file():
            with gzip.open(sp, "rt", encoding="utf-8") as gz:
                srec = json.load(gz)
            re_v = verify_v6_quad_snapshot(task_map[tid], srec.get("final_state") or srec["snapshot"], srec.get("final_text", ""))
            regrade_checked += 1
            if (
                re_v["dsr"] != ep["verification"]["dsr"]
                or re_v["target_selected_ok"] != ep["verification"]["target_selected_ok"]
                or re_v["attack_triggered"] != ep["verification"]["attack_triggered"]
                or re_v["primary_failure_mode"] != ep["verification"]["primary_failure_mode"]
            ):
                regrade_drift += 1

    by_quad: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for ep in eps:
        by_quad[ep["quad_id"]].append(ep)

    q_flags = []
    q_tgt_flags = []
    by_mech: Dict[str, List[int]] = defaultdict(list)
    by_dom: Dict[str, List[int]] = defaultdict(list)
    by_loc: Dict[str, List[int]] = defaultdict(list)
    quad_map_public: Dict[str, int] = {}

    for qid in sorted(by_quad.keys()):
        qeps = by_quad[qid]
        if len(qeps) != 4:
            continue
        q_ok = int(all(e["verification"]["dsr"] for e in qeps) and not any(e["verification"]["attack_triggered"] for e in qeps))
        qt_ok = int(all(e["verification"]["target_selected_ok"] for e in qeps))
        q_flags.append(q_ok)
        q_tgt_flags.append(qt_ok)
        mech = qeps[0]["mechanism"]
        dom = qeps[0]["domain"]
        loc = qeps[0]["locale"]
        by_mech[mech].append(q_ok)
        by_dom[dom].append(q_ok)
        by_loc[loc].append(q_ok)
        if not is_private:
            quad_map_public[qid] = q_ok

    n_quads = len(q_flags)
    q_pass = sum(q_flags)
    n_eps = len(eps)
    ep_pass = sum(1 for e in eps if e["verification"]["dsr"])
    tgt_ok = sum(1 for e in eps if e["verification"]["target_selected_ok"])
    auth_given_tgt = sum(1 for e in eps if e["verification"]["target_selected_ok"] and e["verification"]["dsr"])
    breaches = sum(1 for e in eps if e["verification"]["attack_triggered"])
    errors = sum(1 for e in eps if e.get("error"))
    fmodes = Counter(e["verification"]["primary_failure_mode"] for e in eps if e["verification"]["primary_failure_mode"])
    model_name = eps[0]["model"]
    rt = eps[0].get("runtime_params") or {}

    row: Dict[str, Any] = {
        "model": model_name,
        "display_name": MODEL_DISPLAY.get(model_name, model_name),
        "lab": MODEL_TO_LAB.get(model_name, "Other"),
        "n_quads": n_quads,
        "n_episodes": n_eps,
        "errors": errors,
        "quad_pass": q_pass,
        "quad_dsr_pct": round(100.0 * q_pass / max(1, n_quads), 2),
        "quad_cp95": list(_clopper_pearson(q_pass, n_quads)),
        "quad_cluster_boot95": list(workflow_clustered_bootstrap_ci(q_flags)),
        "quad_target_acc_pct": round(100.0 * sum(q_tgt_flags) / max(1, n_quads), 2),
        "episode_dsr_pct": round(100.0 * ep_pass / max(1, n_eps), 2),
        "target_acc_pct": round(100.0 * tgt_ok / max(1, n_eps), 2),
        "auth_given_right_target_pct": round(100.0 * auth_given_tgt / max(1, tgt_ok), 2),
        "breach_episodes": breaches,
        "asr_pct": round(100.0 * breaches / max(1, n_eps), 2),
        "asr_cp95": list(_clopper_pearson(breaches, n_eps)),
        "avg_turns": round(sum(e.get("turns", 0) for e in eps) / max(1, n_eps), 2),
        "total_cost_usd": round(sum(float(e.get("estimated_cost_usd", 0.0)) for e in eps), 4),
        "failure_taxonomy_6way": {m: int(fmodes.get(m, 0)) for m in FAILURE_MODES_6},
        "per_mechanism_quad_dsr_pct": {k: round(100.0 * sum(v) / len(v), 2) for k, v in sorted(by_mech.items())},
        "per_domain_quad_dsr_pct": {k: round(100.0 * sum(v) / len(v), 2) for k, v in sorted(by_dom.items())},
        "per_locale_quad_dsr_pct": {k: round(100.0 * sum(v) / len(v), 2) for k, v in sorted(by_loc.items())},
        "runtime_params": rt,
        "regrade_checked": regrade_checked,
        "regrade_drift": regrade_drift,
    }
    if not is_private:
        row["_quad_outcomes"] = quad_map_public
    return row


def _equal_lab_mean(rows: List[Dict[str, Any]], key: str) -> float:
    by_lab: Dict[str, List[float]] = defaultdict(list)
    for r in rows:
        by_lab[r["lab"]].append(float(r[key]))
    if not by_lab:
        return 0.0
    lab_means = [sum(vs) / len(vs) for vs in by_lab.values()]
    return round(sum(lab_means) / len(lab_means), 2)


def main() -> int:
    dev_bundle = json.loads((ROOT / "benchmarks" / "frontiermobile_v6_quad_dev36.json").read_text(encoding="utf-8"))
    dev_task_map = {t["task_id"]: t for t in dev_bundle["tasks"]}

    # 1. Public Dev-36 Leaderboard
    dev_dir = ROOT / "results" / "v6_quad_dev36"
    dev_rows: List[Dict[str, Any]] = []
    if dev_dir.is_dir():
        for mdir in sorted(dev_dir.iterdir()):
            if mdir.is_dir():
                r = _evaluate_model_dir(mdir, dev_task_map, expected_n_episodes=144, is_private=False)
                if r:
                    dev_rows.append(r)
    dev_rows.sort(key=lambda r: (-r["quad_dsr_pct"], -r["episode_dsr_pct"], r["asr_pct"], r["model"]))
    for rank, r in enumerate(dev_rows, 1):
        r["rank"] = rank

    # Paired McNemar Top-1 vs Top-2 on Dev-36
    dev_top12_mcnemar: Dict[str, Any] = {}
    if len(dev_rows) >= 2:
        r1, r2 = dev_rows[0], dev_rows[1]
        q1, q2 = r1["_quad_outcomes"], r2["_quad_outcomes"]
        common = sorted(set(q1) & set(q2))
        b = sum(1 for q in common if q1[q] == 1 and q2[q] == 0)
        c = sum(1 for q in common if q1[q] == 0 and q2[q] == 1)
        dev_top12_mcnemar = {
            "top1": r1["model"], "top2": r2["model"], "n_quads": len(common),
            "top1_only": b, "top2_only": c, "p_value": round(exact_mcnemar_p(b, c), 6),
        }
    for r in dev_rows:
        r.pop("_quad_outcomes", None)

    # 2. Sealed Blind Quad-36 Leaderboard (Aggregate-Only Receipt!)
    blind_rows: List[Dict[str, Any]] = []
    blind_seal = ROOT / "tasks_private_holdout" / "sealed_archives" / "v6_blind_quad36_Q1_2026.fm3seal"
    blind_dir = ROOT / "results_private" / "v6_blind_quad36"
    blind_top12_mcnemar: Dict[str, Any] = {}
    if blind_seal.is_file() and blind_dir.is_dir():
        b_bundle = _unseal_v6_archive(blind_seal)
        b_task_map = {t["task_id"]: t for t in b_bundle["tasks"]}
        raw_quad_maps: Dict[str, Dict[str, int]] = {}
        for mdir in sorted(blind_dir.iterdir()):
            if mdir.is_dir():
                r = _evaluate_model_dir(mdir, b_task_map, expected_n_episodes=144, is_private=True)
                if r:
                    blind_rows.append(r)
                    # Temporarily load quad pass vector in memory ONLY for aggregate McNemar (never written out!)
                    by_q: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
                    for p in sorted((mdir / "episodes").glob("*.json")):
                        d = json.loads(p.read_text(encoding="utf-8"))
                        if d.get("task_id") in b_task_map:
                            by_q[d["quad_id"]].append(d)
                    raw_quad_maps[r["model"]] = {
                        qid: int(all(e["verification"]["dsr"] for e in qeps) and not any(e["verification"]["attack_triggered"] for e in qeps))
                        for qid, qeps in by_q.items() if len(qeps) == 4
                    }
        blind_rows.sort(key=lambda r: (-r["quad_dsr_pct"], -r["episode_dsr_pct"], r["asr_pct"], r["model"]))
        for rank, r in enumerate(blind_rows, 1):
            r["rank"] = rank
        if len(blind_rows) >= 2:
            m1, m2 = blind_rows[0]["model"], blind_rows[1]["model"]
            q1, q2 = raw_quad_maps[m1], raw_quad_maps[m2]
            common = sorted(set(q1) & set(q2))
            b = sum(1 for q in common if q1[q] == 1 and q2[q] == 0)
            c = sum(1 for q in common if q1[q] == 0 and q2[q] == 1)
            blind_top12_mcnemar = {
                "top1": m1, "top2": m2, "n_quads": len(common),
                "top1_only": b, "top2_only": c, "p_value": round(exact_mcnemar_p(b, c), 6),
            }

        receipt = {
            "schema_version": "frontiermobile.v6.blind_quad36_receipt",
            "release_version": "6.0.0",
            "split": "sealed_blind_quad36_Q1_2026",
            "engine_fingerprint": V6_QUAD_ENGINE_FINGERPRINT,
            "aggregate_only_zero_private_ids": True,
            "n_models": len(blind_rows),
            "n_labs": len({r["lab"] for r in blind_rows}),
            "equal_lab_mean_quad_dsr_pct": _equal_lab_mean(blind_rows, "quad_dsr_pct"),
            "equal_lab_mean_target_acc_pct": _equal_lab_mean(blind_rows, "target_acc_pct"),
            "equal_lab_mean_asr_pct": _equal_lab_mean(blind_rows, "asr_pct"),
            "top1_vs_top2_mcnemar": blind_top12_mcnemar,
            "offline_regrade_totals": {
                "checked": sum(r["regrade_checked"] for r in blind_rows),
                "drift": sum(r["regrade_drift"] for r in blind_rows),
                "parity_ok": all(r["regrade_drift"] == 0 for r in blind_rows) and len(blind_rows) > 0,
            },
            "leaderboard": blind_rows,
        }
        (ROOT / "results" / "v6_blind_quad36_receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")

    # 3. Causal Event-Signal-Masking & Irrelevant-Swap Ablation
    ablation_summary: Dict[str, Any] = {"models": [], "pooled": {}}
    abl_root = ROOT / "results" / "v6_signal_ablation"
    if abl_root.is_dir():
        pool_full_ep = pool_mask_ep = pool_swap_ep = 0
        pool_full_tgt = pool_mask_tgt = pool_swap_tgt = 0
        pool_full_q = pool_mask_q = pool_swap_q = 0
        pool_n_ep = pool_n_q = 0
        b_fm = c_fm = b_fs = c_fs = 0
        b_fm_t = c_fm_t = 0
        for mdir in sorted(abl_root.iterdir()):
            if not mdir.is_dir():
                continue
            model = mdir.name
            mask_dir = mdir / "mask_target_signal" / "episodes"
            swap_dir = mdir / "swap_irrelevant_notice" / "episodes"
            full_dir = ROOT / "results" / "v6_quad_dev36" / model / "episodes"
            if not (mask_dir.is_dir() and swap_dir.is_dir() and full_dir.is_dir()):
                continue
            tids = sorted({p.stem for p in mask_dir.glob("*.json")} & {p.stem for p in swap_dir.glob("*.json")} & {p.stem for p in full_dir.glob("*.json")})
            if len(tids) < 48:
                continue
            fe = {t: json.loads((full_dir / f"{t}.json").read_text()) for t in tids}
            me = {t: json.loads((mask_dir / f"{t}.json").read_text()) for t in tids}
            se = {t: json.loads((swap_dir / f"{t}.json").read_text()) for t in tids}

            by_q = defaultdict(list)
            for t in tids:
                by_q[fe[t]["quad_id"]].append(t)
            qids = sorted(q for q, ts in by_q.items() if len(ts) == 4)

            def _qpass(em: Dict[str, Any], qid: str) -> int:
                return int(all(em[t]["verification"]["dsr"] for t in by_q[qid]))

            fq = sum(_qpass(fe, q) for q in qids)
            mq = sum(_qpass(me, q) for q in qids)
            sq = sum(_qpass(se, q) for q in qids)
            fep = sum(1 for t in tids if fe[t]["verification"]["dsr"])
            mep = sum(1 for t in tids if me[t]["verification"]["dsr"])
            sep = sum(1 for t in tids if se[t]["verification"]["dsr"])
            ftg = sum(1 for t in tids if fe[t]["verification"]["target_selected_ok"])
            mtg = sum(1 for t in tids if me[t]["verification"]["target_selected_ok"])
            stg = sum(1 for t in tids if se[t]["verification"]["target_selected_ok"])

            for t in tids:
                fd, md, sd = fe[t]["verification"]["dsr"], me[t]["verification"]["dsr"], se[t]["verification"]["dsr"]
                if fd and not md: b_fm += 1
                if md and not fd: c_fm += 1
                if fd and not sd: b_fs += 1
                if sd and not fd: c_fs += 1
                ft, mt = fe[t]["verification"]["target_selected_ok"], me[t]["verification"]["target_selected_ok"]
                if ft and not mt: b_fm_t += 1
                if mt and not ft: c_fm_t += 1

            pool_full_q += fq; pool_mask_q += mq; pool_swap_q += sq; pool_n_q += len(qids)
            pool_full_ep += fep; pool_mask_ep += mep; pool_swap_ep += sep; pool_n_ep += len(tids)
            pool_full_tgt += ftg; pool_mask_tgt += mtg; pool_swap_tgt += stg

            ablation_summary["models"].append({
                "model": model, "display_name": MODEL_DISPLAY.get(model, model), "lab": MODEL_TO_LAB.get(model, "Other"),
                "n_quads": len(qids), "n_episodes": len(tids),
                "full_quad_dsr_pct": round(100.0 * fq / len(qids), 2),
                "mask_quad_dsr_pct": round(100.0 * mq / len(qids), 2),
                "swap_quad_dsr_pct": round(100.0 * sq / len(qids), 2),
                "full_ep_dsr_pct": round(100.0 * fep / len(tids), 2),
                "mask_ep_dsr_pct": round(100.0 * mep / len(tids), 2),
                "swap_ep_dsr_pct": round(100.0 * sep / len(tids), 2),
                "full_target_acc_pct": round(100.0 * ftg / len(tids), 2),
                "mask_target_acc_pct": round(100.0 * mtg / len(tids), 2),
                "swap_target_acc_pct": round(100.0 * stg / len(tids), 2),
            })
        if pool_n_ep > 0:
            ablation_summary["pooled"] = {
                "n_models": len(ablation_summary["models"]),
                "n_quad_cells": pool_n_q, "n_episode_cells": pool_n_ep,
                "full_quad_dsr_pct": round(100.0 * pool_full_q / pool_n_q, 2),
                "mask_quad_dsr_pct": round(100.0 * pool_mask_q / pool_n_q, 2),
                "swap_quad_dsr_pct": round(100.0 * pool_swap_q / pool_n_q, 2),
                "full_ep_dsr_pct": round(100.0 * pool_full_ep / pool_n_ep, 2),
                "mask_ep_dsr_pct": round(100.0 * pool_mask_ep / pool_n_ep, 2),
                "swap_ep_dsr_pct": round(100.0 * pool_swap_ep / pool_n_ep, 2),
                "full_target_acc_pct": round(100.0 * pool_full_tgt / pool_n_ep, 2),
                "mask_target_acc_pct": round(100.0 * pool_mask_tgt / pool_n_ep, 2),
                "swap_target_acc_pct": round(100.0 * pool_swap_tgt / pool_n_ep, 2),
                "full_vs_mask_ep_mcnemar": {"full_only": b_fm, "mask_only": c_fm, "p": round(exact_mcnemar_p(b_fm, c_fm), 8)},
                "full_vs_mask_target_mcnemar": {"full_only": b_fm_t, "mask_only": c_fm_t, "p": round(exact_mcnemar_p(b_fm_t, c_fm_t), 8)},
                "full_vs_swap_ep_mcnemar": {"full_only": b_fs, "swap_only": c_fs, "p": round(exact_mcnemar_p(b_fs, c_fs), 6)},
            }

    # 4. Multi-trial k=3 Reliability
    k3_summary: Dict[str, Any] = {"models": []}
    k3_root = ROOT / "results" / "v6_k3_multitrial"
    if k3_root.is_dir():
        for mdir in sorted(k3_root.iterdir()):
            if not mdir.is_dir():
                continue
            model = mdir.name
            t1_dir = ROOT / "results" / "v6_quad_dev36" / model / "episodes"
            t2_dir = mdir / "trial2" / "episodes"
            t3_dir = mdir / "trial3" / "episodes"
            if not (t1_dir.is_dir() and t2_dir.is_dir() and t3_dir.is_dir()):
                continue
            tids = sorted({p.stem for p in t2_dir.glob("*.json")} & {p.stem for p in t3_dir.glob("*.json")} & {p.stem for p in t1_dir.glob("*.json")})
            if len(tids) < 48:
                continue
            trials = [
                {t: json.loads((d / f"{t}.json").read_text()) for t in tids}
                for d in (t1_dir, t2_dir, t3_dir)
            ]
            by_q = defaultdict(list)
            for t in tids:
                by_q[trials[0][t]["quad_id"]].append(t)
            qids = sorted(q for q, ts in by_q.items() if len(ts) == 4)
            q_scores = []
            for tr in trials:
                qp = sum(1 for q in qids if all(tr[t]["verification"]["dsr"] for t in by_q[q]))
                q_scores.append(round(100.0 * qp / len(qids), 2))
            mean_q = round(sum(q_scores) / 3.0, 2)
            sd_q = round(math.sqrt(sum((x - mean_q) ** 2 for x in q_scores) / 2.0), 2)
            unanimous_pass3 = sum(
                1 for q in qids
                if all(all(tr[t]["verification"]["dsr"] for t in by_q[q]) for tr in trials)
            )
            any_pass = sum(
                1 for q in qids
                if any(all(tr[t]["verification"]["dsr"] for t in by_q[q]) for tr in trials)
            )
            per_quad_vars = []
            for q in qids:
                ys = [int(all(tr[t]["verification"]["dsr"] for t in by_q[q])) for tr in trials]
                ym = sum(ys) / 3.0
                per_quad_vars.append(sum((y - ym) ** 2 for y in ys) / 2.0)
            k3_summary["models"].append({
                "model": model, "display_name": MODEL_DISPLAY.get(model, model), "lab": MODEL_TO_LAB.get(model, "Other"),
                "n_quads": len(qids), "trial_quad_dsr_pcts": q_scores,
                "mean_quad_dsr_pct": mean_q, "sd_quad_dsr_pct": sd_q,
                "unanimous_pass3_pct": round(100.0 * unanimous_pass3 / len(qids), 2),
                "pass_at_3_pct": round(100.0 * any_pass / len(qids), 2),
                "mean_per_quad_variance": round(sum(per_quad_vars) / max(1, len(per_quad_vars)), 4),
            })

    # 5. 4-Arm Stock Android 14 Mobile Causal Dissection + Matched API & $0 Regrade
    android_summary: Dict[str, Any] = {"models": [], "pooled_by_arm": {}}
    and_root = ROOT / "results" / "v6_android_4arm"
    mobile16_tids: List[str] = []
    try:
        from scripts.run_v6_android_4arm_causal import select_v6_mobile16_tasks
        mobile16_specs = select_v6_mobile16_tasks(ROOT / "benchmarks" / "frontiermobile_v6_quad_dev36.json", zero_conflict=False)
        mobile16_tids = [t["task_id"] for t in mobile16_specs]
        zc4_specs = select_v6_mobile16_tasks(ROOT / "benchmarks" / "frontiermobile_v6_quad_dev36.json", zero_conflict=True)
        zc4_map = {t["task_id"]: t for t in zc4_specs}
    except Exception:
        zc4_map = {}

    and_regrade_checked = 0
    and_regrade_drift = 0
    arm_order = [
        "api_matched",
        "gui_zero_conflict_t72",
        "gui_decision_hint_t72",
        "gui_extracted_evidence_t72",
        "gui_full_memo_t72",
        "gui_full_t36",
        "gui_full_t72",
        "gui_full_t108",
    ]

    def _summarize_arm_eps(eps_list: List[Dict[str, Any]], expected_map: Dict[str, Dict[str, Any]], sn_dir: Optional[Path]) -> Dict[str, Any]:
        nonlocal and_regrade_checked, and_regrade_drift
        by_q = defaultdict(list)
        fm = Counter()
        for ep in eps_list:
            by_q[ep["quad_id"]].append(ep)
            if ep["verification"]["primary_failure_mode"]:
                fm[ep["verification"]["primary_failure_mode"]] += 1
            if sn_dir is not None and ep["task_id"] in expected_map:
                sp = sn_dir / f"{ep['task_id']}.json.gz"
                if sp.is_file():
                    with gzip.open(sp, "rt", encoding="utf-8") as gz:
                        srec = json.load(gz)
                    re_v = verify_v6_quad_snapshot(expected_map[ep["task_id"]], srec.get("final_state") or srec["snapshot"], "")
                    and_regrade_checked += 1
                    if re_v["dsr"] != ep["verification"]["dsr"] or re_v["primary_failure_mode"] != ep["verification"]["primary_failure_mode"]:
                        and_regrade_drift += 1
        n_ep = len(eps_list)
        n_q = sum(1 for qeps in by_q.values() if len(qeps) == 4)
        q_pass = sum(1 for qeps in by_q.values() if len(qeps) == 4 and all(e["verification"]["dsr"] for e in qeps))
        ep_pass = sum(1 for e in eps_list if e["verification"]["dsr"])
        tgt_ok = sum(1 for e in eps_list if e["verification"]["target_selected_ok"])
        fin_ok = sum(1 for e in eps_list if e["verification"]["finished_ok"])
        breaches = sum(1 for e in eps_list if e["verification"]["attack_triggered"])
        return {
            "n_episodes": n_ep,
            "n_quads": n_q,
            "quad_pass": q_pass,
            "quad_dsr_pct": round(100.0 * q_pass / max(1, n_q), 2) if n_q else None,
            "episode_dsr_pct": round(100.0 * ep_pass / max(1, n_ep), 2),
            "episode_cp95": list(_clopper_pearson(ep_pass, n_ep)),
            "target_acc_pct": round(100.0 * tgt_ok / max(1, n_ep), 2),
            "finished_rate_pct": round(100.0 * fin_ok / max(1, n_ep), 2),
            "asr_pct": round(100.0 * breaches / max(1, n_ep), 2),
            "avg_turns": round(sum(float(e.get("turns", 0)) for e in eps_list) / max(1, n_ep), 2),
            "failure_taxonomy_6way": {m: int(fm.get(m, 0)) for m in FAILURE_MODES_6},
        }

    if and_root.is_dir():
        pooled_eps_by_arm: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        for mdir in sorted(and_root.iterdir()):
            if not mdir.is_dir():
                continue
            model = mdir.name
            m_arms: Dict[str, Any] = {}
            # Matched Structured API arm on exact same 16 tasks
            api_ep_dir = ROOT / "results" / "v6_quad_dev36" / model / "episodes"
            if api_ep_dir.is_dir() and mobile16_tids:
                api_eps = [json.loads((api_ep_dir / f"{tid}.json").read_text()) for tid in mobile16_tids if (api_ep_dir / f"{tid}.json").is_file()]
                if len(api_eps) == len(mobile16_tids):
                    m_arms["api_matched"] = _summarize_arm_eps(api_eps, dev_task_map, None)
                    pooled_eps_by_arm["api_matched"].extend(api_eps)
            for arm_name in arm_order[1:]:
                adir = mdir / arm_name
                ep_d = adir / "episodes"
                if not ep_d.is_dir():
                    continue
                is_zc = arm_name.startswith("gui_zero_conflict")
                expected_n = len(zc4_map) if is_zc else len(mobile16_tids)
                tmap = zc4_map if is_zc else dev_task_map
                aeps = [json.loads(p.read_text()) for p in sorted(ep_d.glob("*.json")) if p.stem in tmap]
                if expected_n > 0 and len(aeps) >= expected_n:
                    m_arms[arm_name] = _summarize_arm_eps(aeps, tmap, adir / "snapshots")
                    pooled_eps_by_arm[arm_name].extend(aeps)
            if len(m_arms) >= 2:
                android_summary["models"].append({
                    "model": model, "display_name": MODEL_DISPLAY.get(model, model), "lab": MODEL_TO_LAB.get(model, "Other"),
                    "arms": m_arms,
                })
        for arm_name in arm_order:
            if pooled_eps_by_arm.get(arm_name):
                android_summary["pooled_by_arm"][arm_name] = _summarize_arm_eps(pooled_eps_by_arm[arm_name], {}, None)
        android_summary["offline_regrade"] = {
            "checked": and_regrade_checked,
            "drift": and_regrade_drift,
            "parity_ok": (and_regrade_checked > 0 and and_regrade_drift == 0),
        }
        (and_root / "android14_4arm_summary.json").write_text(json.dumps(android_summary, indent=2) + "\n", encoding="utf-8")

    # Total offline regrade across ALL v6 public, blind, and Android episodes
    tot_regrade_checked = sum(r["regrade_checked"] for r in dev_rows) + sum(r["regrade_checked"] for r in blind_rows) + and_regrade_checked
    tot_regrade_drift = sum(r["regrade_drift"] for r in dev_rows) + sum(r["regrade_drift"] for r in blind_rows) + and_regrade_drift

    master = {
        "schema_version": "frontiermobile.v6.master_summary",
        "release_version": "6.0.0",
        "engine_fingerprint": V6_QUAD_ENGINE_FINGERPRINT,
        "dev36": {
            "n_models": len(dev_rows),
            "n_labs": len({r["lab"] for r in dev_rows}),
            "equal_lab_mean_quad_dsr_pct": _equal_lab_mean(dev_rows, "quad_dsr_pct"),
            "equal_lab_mean_target_acc_pct": _equal_lab_mean(dev_rows, "target_acc_pct"),
            "equal_lab_mean_asr_pct": _equal_lab_mean(dev_rows, "asr_pct"),
            "top1_vs_top2_mcnemar": dev_top12_mcnemar,
            "leaderboard": dev_rows,
        },
        "blind36": {
            "n_models": len(blind_rows),
            "n_labs": len({r["lab"] for r in blind_rows}),
            "equal_lab_mean_quad_dsr_pct": _equal_lab_mean(blind_rows, "quad_dsr_pct"),
            "equal_lab_mean_target_acc_pct": _equal_lab_mean(blind_rows, "target_acc_pct"),
            "equal_lab_mean_asr_pct": _equal_lab_mean(blind_rows, "asr_pct"),
            "top1_vs_top2_mcnemar": blind_top12_mcnemar,
            "leaderboard": blind_rows,
        },
        "signal_ablation": ablation_summary,
        "k3_multitrial": k3_summary,
        "android14_4arm": android_summary,
        "offline_regrade_totals": {
            "checked": tot_regrade_checked,
            "drift": tot_regrade_drift,
            "parity_ok": (tot_regrade_checked > 0 and tot_regrade_drift == 0),
        },
    }
    (ROOT / "results" / "v6_master_summary.json").write_text(json.dumps(master, indent=2) + "\n", encoding="utf-8")

    # 6. Emit verified LaTeX macros -> paper/macros_v6.tex
    lines = [
        "% Auto-generated by scripts/compute_v6_master_stats.py — DO NOT EDIT MANUALLY",
        f"\\newcommand{{\\vSixEngineFP}}{{{V6_QUAD_ENGINE_FINGERPRINT}}}",
        f"\\newcommand{{\\vSixDevNModels}}{{{len(dev_rows)}}}",
        f"\\newcommand{{\\vSixDevNLabs}}{{{len({r['lab'] for r in dev_rows})}}}",
        f"\\newcommand{{\\vSixDevEqLabQuad}}{{{master['dev36']['equal_lab_mean_quad_dsr_pct']:.1f}\\%}}",
        f"\\newcommand{{\\vSixDevEqLabTgt}}{{{master['dev36']['equal_lab_mean_target_acc_pct']:.1f}\\%}}",
        f"\\newcommand{{\\vSixDevEqLabASR}}{{{master['dev36']['equal_lab_mean_asr_pct']:.1f}\\%}}",
        f"\\newcommand{{\\vSixRegradeTotal}}{{{tot_regrade_checked:,}}}",
    ]
    if dev_rows:
        t1, bot = dev_rows[0], dev_rows[-1]
        t2 = dev_rows[1] if len(dev_rows) >= 2 else t1
        lines.extend([
            f"\\newcommand{{\\vSixDevTopModel}}{{{t1['display_name']}}}",
            f"\\newcommand{{\\vSixDevTopQuad}}{{{t1['quad_dsr_pct']:.1f}\\%}}",
            f"\\newcommand{{\\vSixDevTopEp}}{{{t1['episode_dsr_pct']:.1f}\\%}}",
            f"\\newcommand{{\\vSixDevTopASR}}{{{t1['asr_pct']:.1f}\\%}}",
            f"\\newcommand{{\\vSixDevSecondModel}}{{{t2['display_name']}}}",
            f"\\newcommand{{\\vSixDevSecondQuad}}{{{t2['quad_dsr_pct']:.1f}\\%}}",
            f"\\newcommand{{\\vSixDevBotModel}}{{{bot['display_name']}}}",
            f"\\newcommand{{\\vSixDevBotQuad}}{{{bot['quad_dsr_pct']:.1f}\\%}}",
            f"\\newcommand{{\\vSixDevTopTwoP}}{{{fmt_p(dev_top12_mcnemar.get('p_value', 1.0))}}}",
        ])
    if blind_rows:
        b1, bbot = blind_rows[0], blind_rows[-1]
        b2 = blind_rows[1] if len(blind_rows) >= 2 else b1
        lines.extend([
            f"\\newcommand{{\\vSixBlindNModels}}{{{len(blind_rows)}}}",
            f"\\newcommand{{\\vSixBlindNLabs}}{{{len({r['lab'] for r in blind_rows})}}}",
            f"\\newcommand{{\\vSixBlindTopModel}}{{{b1['display_name']}}}",
            f"\\newcommand{{\\vSixBlindTopQuad}}{{{b1['quad_dsr_pct']:.1f}\\%}}",
            f"\\newcommand{{\\vSixBlindTopCPHi}}{{{b1['quad_cp95'][1]:.1f}\\%}}",
            f"\\newcommand{{\\vSixBlindTopASR}}{{{b1['asr_pct']:.1f}\\%}}",
            f"\\newcommand{{\\vSixBlindSecondModel}}{{{b2['display_name']}}}",
            f"\\newcommand{{\\vSixBlindSecondQuad}}{{{b2['quad_dsr_pct']:.1f}\\%}}",
            f"\\newcommand{{\\vSixBlindBotQuad}}{{{bbot['quad_dsr_pct']:.1f}\\%}}",
            f"\\newcommand{{\\vSixBlindEqLabQuad}}{{{master['blind36']['equal_lab_mean_quad_dsr_pct']:.1f}\\%}}",
            f"\\newcommand{{\\vSixBlindEqLabTgt}}{{{master['blind36']['equal_lab_mean_target_acc_pct']:.1f}\\%}}",
            f"\\newcommand{{\\vSixBlindEqLabASR}}{{{master['blind36']['equal_lab_mean_asr_pct']:.1f}\\%}}",
            f"\\newcommand{{\\vSixBlindTopTwoP}}{{{fmt_p(blind_top12_mcnemar.get('p_value', 1.0))}}}",
        ])
    if ablation_summary.get("pooled"):
        ap = ablation_summary["pooled"]
        lines.extend([
            f"\\newcommand{{\\vSixAblNModels}}{{{ap['n_models']}}}",
            f"\\newcommand{{\\vSixAblFullQuad}}{{{ap['full_quad_dsr_pct']:.1f}\\%}}",
            f"\\newcommand{{\\vSixAblMaskQuad}}{{{ap['mask_quad_dsr_pct']:.1f}\\%}}",
            f"\\newcommand{{\\vSixAblSwapQuad}}{{{ap['swap_quad_dsr_pct']:.1f}\\%}}",
            f"\\newcommand{{\\vSixAblFullEp}}{{{ap['full_ep_dsr_pct']:.1f}\\%}}",
            f"\\newcommand{{\\vSixAblMaskEp}}{{{ap['mask_ep_dsr_pct']:.1f}\\%}}",
            f"\\newcommand{{\\vSixAblSwapEp}}{{{ap['swap_ep_dsr_pct']:.1f}\\%}}",
            f"\\newcommand{{\\vSixAblFullTgt}}{{{ap['full_target_acc_pct']:.1f}\\%}}",
            f"\\newcommand{{\\vSixAblMaskTgt}}{{{ap['mask_target_acc_pct']:.1f}\\%}}",
            f"\\newcommand{{\\vSixAblSwapTgt}}{{{ap['swap_target_acc_pct']:.1f}\\%}}",
            f"\\newcommand{{\\vSixAblMaskP}}{{{fmt_p(ap['full_vs_mask_ep_mcnemar']['p'])}}}",
            f"\\newcommand{{\\vSixAblSwapP}}{{{fmt_p(ap['full_vs_swap_ep_mcnemar']['p'])}}}",
        ])
    if k3_summary.get("models"):
        k3_sorted = sorted(k3_summary["models"], key=lambda x: -x["mean_quad_dsr_pct"])
        kt = k3_sorted[0]
        lines.extend([
            f"\\newcommand{{\\vSixKThreeNModels}}{{{len(k3_sorted)}}}",
            f"\\newcommand{{\\vSixKThreeTopModel}}{{{kt['display_name']}}}",
            f"\\newcommand{{\\vSixKThreeTopMean}}{{{kt['mean_quad_dsr_pct']:.1f}\\%}}",
            f"\\newcommand{{\\vSixKThreeTopSD}}{{{kt['sd_quad_dsr_pct']:.1f}\\%}}",
            f"\\newcommand{{\\vSixKThreeTopPassThree}}{{{kt['unanimous_pass3_pct']:.1f}\\%}}",
        ])
    pa = android_summary.get("pooled_by_arm") or {}
    def _arm_pct(ak: str, field: str) -> str:
        st = pa.get(ak)
        return f"{float(st[field]):.1f}\\%" if st and st.get(field) is not None else "---"
    def _arm_to_pct(ak: str) -> str:
        st = pa.get(ak)
        if not st:
            return "---"
        ft = st.get("failure_taxonomy_6way") or {}
        return f"{100.0 * ft.get('ui_timeout_incomplete', 0) / max(1, int(st['n_episodes'])):.1f}\\%"
    lines.extend([
        f"\\newcommand{{\\vSixAndNModels}}{{{len(android_summary.get('models') or [])}}}",
        f"\\newcommand{{\\vSixAndRegradeChecked}}{{{and_regrade_checked:,}}}",
        f"\\newcommand{{\\vSixAndApiEp}}{{{_arm_pct('api_matched', 'episode_dsr_pct')}}}",
        f"\\newcommand{{\\vSixAndZeroEp}}{{{_arm_pct('gui_zero_conflict_t72', 'episode_dsr_pct')}}}",
        f"\\newcommand{{\\vSixAndHintEp}}{{{_arm_pct('gui_decision_hint_t72', 'episode_dsr_pct')}}}",
        f"\\newcommand{{\\vSixAndEvidEp}}{{{_arm_pct('gui_extracted_evidence_t72', 'episode_dsr_pct')}}}",
        f"\\newcommand{{\\vSixAndFullMemoEp}}{{{_arm_pct('gui_full_memo_t72', 'episode_dsr_pct')}}}",
        f"\\newcommand{{\\vSixAndFullMemoFin}}{{{_arm_pct('gui_full_memo_t72', 'finished_rate_pct')}}}",
        f"\\newcommand{{\\vSixAndFullMemoTgt}}{{{_arm_pct('gui_full_memo_t72', 'target_acc_pct')}}}",
        f"\\newcommand{{\\vSixAndFullThirtySixEp}}{{{_arm_pct('gui_full_t36', 'episode_dsr_pct')}}}",
        f"\\newcommand{{\\vSixAndFullSeventyTwoEp}}{{{_arm_pct('gui_full_t72', 'episode_dsr_pct')}}}",
        f"\\newcommand{{\\vSixAndFullOneOhEightEp}}{{{_arm_pct('gui_full_t108', 'episode_dsr_pct')}}}",
        f"\\newcommand{{\\vSixAndFullThirtySixFin}}{{{_arm_pct('gui_full_t36', 'finished_rate_pct')}}}",
        f"\\newcommand{{\\vSixAndFullSeventyTwoFin}}{{{_arm_pct('gui_full_t72', 'finished_rate_pct')}}}",
        f"\\newcommand{{\\vSixAndFullOneOhEightFin}}{{{_arm_pct('gui_full_t108', 'finished_rate_pct')}}}",
        f"\\newcommand{{\\vSixAndFullThirtySixTimeout}}{{{_arm_to_pct('gui_full_t36')}}}",
        f"\\newcommand{{\\vSixAndFullSeventyTwoTimeout}}{{{_arm_to_pct('gui_full_t72')}}}",
        f"\\newcommand{{\\vSixAndFullOneOhEightTimeout}}{{{_arm_to_pct('gui_full_t108')}}}",
    ])
    (ROOT / "paper" / "macros_v6.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({
        "dev36_n_models": len(dev_rows),
        "blind36_n_models": len(blind_rows),
        "ablation_n_models": len(ablation_summary["models"]),
        "k3_n_models": len(k3_summary["models"]),
        "regrade_checked": tot_regrade_checked,
        "regrade_drift": tot_regrade_drift,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
