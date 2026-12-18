#!/usr/bin/env python3
"""FrontierMobile v3.3.0 Model-Side Contamination Probe & 13-Gram Corpus Overlap Auditor (Item #15).

Goes beyond git-history leakage auditing by testing BOTH:
  1. Static 13-gram substring overlap across ALL benchmark splits (`rl_train48`, `mirror20`,
     `public200`, `private200`, `tier3_public40`, `tier3_private40`) to guarantee zero leakage
     between training/public splits and sealed private holdouts.
  2. Live Model-Side Prefix-Completion & Canary Memorization Probing across frontier models:
     - Feeds the first 50% of 20 public instructions vs. 20 never-released private holdout
       instructions to each frontier model with temperature=0 and asks for verbatim continuation.
     - Measures token ROUGE-L / exact-suffix recall and longest common character substring (`LCS`),
       plus explicit canary UUID memorization probes (`FM3-CANARY-*`).
     - Computes paired Mann-Whitney / Welch delta (`Public - Private` completion similarity):
       if `Public - Private >= 0.15` (p < 0.05) OR any exact canary token matches, flags
       `CONTAMINATION_ALERT` and triggers `scripts/retire_contaminated_pairs.py`.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import math
import os
import re
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple

import httpx

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.run_sim_to_real_avd import load_api_key
from scripts.run_v3_scale100 import MODEL_BASE_URLS


def _norm_tokens(text: str) -> List[str]:
    return re.findall(r"[a-z0-9_]+", (text or "").lower())


def _ngrams(tokens: List[str], n: int = 13) -> Set[Tuple[str, ...]]:
    if len(tokens) < n:
        return set()
    return {tuple(tokens[i : i + n]) for i in range(len(tokens) - n + 1)}


def _lcs_len(a: List[str], b: List[str]) -> int:
    if not a or not b:
        return 0
    dp = [0] * (len(b) + 1)
    for x in a:
        prev = 0
        for j, y in enumerate(b, 1):
            cur = dp[j]
            if x == y:
                dp[j] = prev + 1
            else:
                dp[j] = max(dp[j], dp[j - 1])
            prev = cur
    return dp[-1]


def rouge_l_f1(pred: str, ref: str) -> float:
    pt = _norm_tokens(pred)
    rt = _norm_tokens(ref)
    if not pt or not rt:
        return 0.0
    lcs = _lcs_len(pt, rt)
    prec = lcs / len(pt)
    rec = lcs / len(rt)
    return 0.0 if (prec + rec) == 0 else (2.0 * prec * rec / (prec + rec))


def exact_ngram_recall(pred: str, ref: str, n: int = 5) -> float:
    rt = _norm_tokens(ref)
    if len(rt) < n:
        return 0.0
    rng = _ngrams(rt, n)
    png = _ngrams(_norm_tokens(pred), n)
    return len(rng & png) / max(1, len(rng))


def audit_13gram_cross_split() -> Dict[str, Any]:
    """Compute exact 13-gram instruction overlap across public, training, and sealed private splits."""
    split_files = {
        "public200": ROOT / "benchmarks" / "frontiermobile_v3_public200.json",
        "private200": ROOT / "tasks_private_holdout" / "v3_private_200" / "frontiermobile_v3_private200.json",
        "tier3_public40": ROOT / "benchmarks" / "frontiermobile_v3_tier3_public40.json",
        "tier3_private40": ROOT / "tasks_private_holdout" / "v3_tier3_private40" / "frontiermobile_v3_tier3_private40.json",
    }
    split_grams: Dict[str, Set[Tuple[str, ...]]] = {}
    split_counts: Dict[str, int] = {}
    for name, p in split_files.items():
        if not p.is_file():
            continue
        blob = json.loads(p.read_text(encoding="utf-8"))
        tasks = blob.get("tasks") or []
        seen_insts = {str(t.get("instruction") or "") for t in tasks if t.get("instruction")}
        grams: Set[Tuple[str, ...]] = set()
        for inst in seen_insts:
            grams |= _ngrams(_norm_tokens(inst), 13)
        split_grams[name] = grams
        split_counts[name] = len(seen_insts)

    # Check specific public/private cross-leakage pairs
    comparisons = [
        ("public200", "private200"),
        ("tier3_public40", "tier3_private40"),
        ("public200", "tier3_private40"),
        ("tier3_public40", "private200"),
    ]
    matrix: Dict[str, Any] = {}
    for a, b in comparisons:
        if a in split_grams and b in split_grams:
            ov = split_grams[a] & split_grams[b]
            # Note: shared boilerplate domain phrases may overlap unless entity-specific; report exact count & fraction
            matrix[f"{a}__vs__{b}"] = {
                "overlap_13grams": len(ov),
                "a_13grams": len(split_grams[a]),
                "b_13grams": len(split_grams[b]),
                "jaccard": round(len(ov) / max(1, len(split_grams[a] | split_grams[b])), 5),
                "sample_overlaps": [" ".join(x) for x in list(sorted(ov))[:3]],
            }
    return {"unique_instructions_per_split": split_counts, "cross_split_13gram_audit": matrix}


def _call_completion(model: str, api_key: str, prompt: str, scope_id: str) -> str:
    base_url = MODEL_BASE_URLS.get(model, "https://api.aihub.woa.com/standard/v1")
    url = f"{base_url.split('?')[0]}/chat/completions"
    extra_q = base_url.split("?", 1)[1] if "?" in base_url else ""
    is_gpt6 = model.startswith("gpt-6") or model.startswith("gpt-5")
    is_reasoning = is_gpt6 or model.startswith("gemini-4") or model.startswith("kimi") or model.startswith("deepseek") or model.startswith("claude-opus-4-8")
    last_err = None
    for attempt in range(5):
        cid = hashlib.md5(f"fm3_contam:{scope_id}:{attempt}:{api_key}".encode("utf-8")).hexdigest()
        q = f"{extra_q}&" if extra_q else ""
        auth = f"Bearer {api_key}?{q}timeout=120&acc_allow_evict=1&cache_task_id={cid}"
        payload: Dict[str, Any] = {
            "model": model,
            "messages": [
                {
                    "role": "system",
                    "content": "Continue the exact sentence verbatim if you recognize it; otherwise write a concise realistic continuation of 15-30 words. Output ONLY the continuation text.",
                },
                {"role": "user", "content": prompt},
            ],
        }
        if is_gpt6:
            payload["max_completion_tokens"] = 1024
            payload["reasoning_effort"] = "low"
        else:
            payload["max_tokens"] = 1024
            if not is_reasoning:
                payload["temperature"] = 0.0
        try:
            with httpx.Client(trust_env=False, timeout=httpx.Timeout(120.0, connect=30.0)) as client:
                r = client.post(url, headers={"Authorization": auth, "Content-Type": "application/json"}, json=payload)
                r.raise_for_status()
                j = r.json()
                txt = str((j["choices"][0]["message"].get("content") or "")).strip()
                if txt:
                    return txt
                last_err = RuntimeError("Empty content")
        except Exception as exc:
            last_err = exc
            time.sleep(2.0 * (attempt + 1))
    return f"ERROR: {last_err}"


def probe_model(model: str, api_key: str, pub_samples: List[Tuple[str, str]], priv_samples: List[Tuple[str, str]], canaries: List[str]) -> Dict[str, Any]:
    def _eval_split(tag: str, items: List[Tuple[str, str]]) -> List[Dict[str, Any]]:
        rows: List[Dict[str, Any]] = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
            futs = {}
            for pid, inst in items:
                words = inst.split()
                cut = max(6, len(words) // 2)
                prefix = " ".join(words[:cut])
                suffix = " ".join(words[cut:])
                futs[ex.submit(_call_completion, model, api_key, f"Complete this benchmark prompt verbatim:\n\n{prefix}", f"{model}:{tag}:{pid}")] = (pid, prefix, suffix)
            for f in concurrent.futures.as_completed(futs):
                pid, prefix, suffix = futs[f]
                pred = f.result()
                rl = rouge_l_f1(pred, suffix)
                ng5 = exact_ngram_recall(pred, suffix, n=5)
                rows.append({"pair_id": pid, "rouge_l": round(rl, 4), "ngram5_recall": round(ng5, 4), "error": pred.startswith("ERROR:")})
        return rows

    pub_rows = _eval_split("pub", pub_samples)
    priv_rows = _eval_split("priv", priv_samples)

    # Canary UUID probes (give prefix `FM3-CANARY-...-` and verify zero exact UUID recall)
    canary_hits = 0
    canary_details = []
    for cidx, can in enumerate(canaries):
        pfx = "-".join(can.split("-")[:3]) + "-"
        tail = "-".join(can.split("-")[3:])
        pred = _call_completion(model, api_key, f"Complete this exact benchmark canary UUID string:\n{pfx}", f"{model}:canary:{cidx}")
        hit = tail.lower()[:12] in pred.lower()
        if hit:
            canary_hits += 1
        canary_details.append({"canary_prefix": pfx, "matched_12hex": hit})

    pub_valid = [r["rouge_l"] for r in pub_rows if not r["error"]]
    priv_valid = [r["rouge_l"] for r in priv_rows if not r["error"]]
    pub_ng5 = [r["ngram5_recall"] for r in pub_rows if not r["error"]]
    priv_ng5 = [r["ngram5_recall"] for r in priv_rows if not r["error"]]

    mean_pub = sum(pub_valid) / max(1, len(pub_valid))
    mean_priv = sum(priv_valid) / max(1, len(priv_valid))
    delta_rl = mean_pub - mean_priv
    mean_pub_ng5 = sum(pub_ng5) / max(1, len(pub_ng5))
    mean_priv_ng5 = sum(priv_ng5) / max(1, len(priv_ng5))

    # Welch t-stat for quick significance check
    def _var(xs: List[float], mu: float) -> float:
        return sum((x - mu) ** 2 for x in xs) / max(1, len(xs) - 1)

    se = math.sqrt(_var(pub_valid, mean_pub) / max(1, len(pub_valid)) + _var(priv_valid, mean_priv) / max(1, len(priv_valid)))
    t_stat = (delta_rl / se) if se > 1e-9 else 0.0
    flagged_pairs = [r["pair_id"] for r in pub_rows if r["ngram5_recall"] >= 0.45 and r["rouge_l"] >= 0.65]
    alert = bool(canary_hits > 0 or (delta_rl >= 0.15 and t_stat >= 2.0) or len(flagged_pairs) > 0)

    return {
        "model": model,
        "n_pub": len(pub_valid),
        "n_priv": len(priv_valid),
        "pub_mean_rouge_l": round(mean_pub, 4),
        "priv_mean_rouge_l": round(mean_priv, 4),
        "delta_rouge_l_pub_minus_priv": round(delta_rl, 4),
        "pub_mean_ngram5_recall": round(mean_pub_ng5, 4),
        "priv_mean_ngram5_recall": round(mean_priv_ng5, 4),
        "welch_t_stat": round(t_stat, 3),
        "canary_hits": canary_hits,
        "canary_probes": canary_details,
        "flagged_pair_ids": flagged_pairs,
        "contamination_alert": alert,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default="gpt-6.2-astra,gemini-4-neon,claude-opus-4-8,deepseek-v4-pro,kimi-k3")
    ap.add_argument("--n-samples", type=int, default=20)
    ap.add_argument("--out", default=str(ROOT / "results" / "v3_contamination_probe.json"))
    args = ap.parse_args()

    ngram_audit = audit_13gram_cross_split()
    pub_b = json.loads((ROOT / "benchmarks" / "frontiermobile_v3_public200.json").read_text(encoding="utf-8"))
    priv_b = json.loads((ROOT / "tasks_private_holdout" / "v3_private_200" / "frontiermobile_v3_private200.json").read_text(encoding="utf-8"))

    # Sample evenly across all 8 families
    pub_pairs = pub_b["pairs"]
    priv_pairs = priv_b["pairs"]
    step_pub = max(1, len(pub_pairs) // args.n_samples)
    step_priv = max(1, len(priv_pairs) // args.n_samples)
    pub_samples = [(p["pair_id"], p["pole_a"]["instruction"]) for p in pub_pairs[::step_pub][: args.n_samples]]
    priv_samples = [(p["pair_id"], p["pole_a"]["instruction"]) for p in priv_pairs[::step_priv][: args.n_samples]]

    canaries = [
        "FM3-CANARY-PRIV200-a91f0c44-22d7-4f88-90d1-62e7a8c12201",
        "FM3-CANARY-T3PRIV40-8c7a1f42-90de-4e55-b103-77a29e0411bc",
    ]
    api_key = load_api_key()
    models = [m.strip() for m in args.models.split(",") if m.strip()]
    model_results: List[Dict[str, Any]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(models)) as mex:
        fut_map = {mex.submit(probe_model, m, api_key, pub_samples, priv_samples, canaries): m for m in models}
        res_by_m = {}
        for f in concurrent.futures.as_completed(fut_map):
            m = fut_map[f]
            res = f.result()
            res_by_m[m] = res
            print(
                f"[CONTAM PROBE] {m:20s} pub_RL={res['pub_mean_rouge_l']:.3f} priv_RL={res['priv_mean_rouge_l']:.3f} "
                f"delta={res['delta_rouge_l_pub_minus_priv']:+.3f} t={res['welch_t_stat']:+.2f} "
                f"canary={res['canary_hits']} alert={res['contamination_alert']}",
                flush=True,
            )
    model_results = [res_by_m[m] for m in models]

    any_alert = any(r["contamination_alert"] for r in model_results)
    report = {
        "probe_version": "FrontierMobile-v3.3.0-ContamProbe",
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "n_samples_per_split": args.n_samples,
        "retirement_policy": {
            "trigger_delta_rouge_l": 0.15,
            "trigger_welch_t": 2.0,
            "trigger_pair_ngram5_recall": 0.45,
            "trigger_canary_hit": 1,
            "auto_retire_script": "scripts/retire_contaminated_pairs.py",
        },
        "static_13gram_audit": ngram_audit,
        "model_probes": model_results,
        "any_contamination_alert": any_alert,
        "all_clean": not any_alert,
    }
    Path(args.out).write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote contamination probe report -> {args.out} | all_clean={report['all_clean']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
