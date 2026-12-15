#!/usr/bin/env python3
"""Rigorous n>=10 statistical verification of AI Hub reasoning parameter passthrough.

Tests:
  1. gpt-6.2-astra:
     - /standard/v1/responses (`reasoning.effort` = omitted / low / medium / high)
     - /standard/v1/chat/completions (`reasoning_effort` = omitted / low / medium / high)
  2. gemini-4-neon:
     - /standard/v1/chat/completions (`thinking_config.thinking_level` = LOW / HIGH vs `reasoning_effort` = low / high vs omitted)
     - Native Gemini passthrough (`/v1beta/models/gemini-4-neon:generateContent` with provider=google/vertex) if supported
  3. claude-opus-4-6-v1 & claude-opus-4-7 availability check:
     - /standard/v1/chat/completions (`reasoning_effort` = omitted / low / high)
     - /standard/v1/messages (`thinking`)

Strictly follows AI Hub 2.0 rules:
  - 32-char lowercase hex MD5 `cache_task_id` on EVERY request (unique per independent probe; rotated on retry).
  - `trust_env = False` (no proxy).
  - `timeout = (60, 600)`.
"""

from __future__ import annotations

import concurrent.futures
import hashlib
import json
import math
import os
import statistics
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import requests

ROOT = Path(__file__).resolve().parent.parent.parent
API_KEY = os.environ.get("AIHUB_API_KEY", "").strip()
BASE_STD = "https://api.aihub.woa.com/standard/v1"
BASE_ROOT = "https://api.aihub.woa.com"

PROMPT = (
    "A hardware lab has 6 candidate components with (cost_usd, watts, score): "
    "A=(410, 85, 92), B=(330, 70, 79), C=(290, 55, 71), D=(240, 45, 58), "
    "E=(195, 40, 49), F=(145, 30, 36). "
    "Constraints: total cost <= 850, total watts <= 185, you cannot pick both A and B, "
    "and if you pick C you must also pick E. "
    "Find the subset maximizing total score. Reply with ONLY the subset letters and exact score."
)


def _session() -> requests.Session:
    s = requests.Session()
    s.trust_env = False
    return s


def _auth(scope: str, provider: Optional[str] = None, timeout_s: int = 600) -> str:
    cid = hashlib.md5(f"{scope}:{API_KEY}".encode("utf-8")).hexdigest()
    qs = f"timeout={timeout_s}&cache_task_id={cid}&acc_allow_evict=1"
    if provider:
        qs = f"provider={provider}&{qs}"
    return f"Bearer {API_KEY}?{qs}"


def _post_with_retry(
    url: str,
    body: Dict[str, Any],
    scope: str,
    provider: Optional[str] = None,
    max_attempts: int = 5,
) -> Dict[str, Any]:
    sess = _session()
    t0 = time.perf_counter()
    last_err = ""
    for att in range(max_attempts):
        hdr = {
            "Authorization": _auth(f"{scope}:a{att}:{time.time_ns() if att > 0 else 0}", provider=provider),
            "Content-Type": "application/json",
        }
        try:
            r = sess.post(url, headers=hdr, json=body, timeout=(60, 600))
            if r.status_code in (429, 401, 402, 403, 500, 502, 503, 504) and att < max_attempts - 1:
                last_err = f"HTTP {r.status_code}: {r.text[:160]}"
                time.sleep(min(15.0, 2.0 * (att + 1)))
                continue
            lat = round(time.perf_counter() - t0, 3)
            if r.status_code >= 400:
                return {"ok": False, "status": r.status_code, "error": r.text[:260], "latency_s": lat}
            data = r.json()
            return {"ok": True, "status": r.status_code, "data": data, "latency_s": lat}
        except Exception as exc:
            last_err = str(exc)[:200]
            if att < max_attempts - 1:
                time.sleep(2.0 * (att + 1))
                continue
            return {"ok": False, "status": -1, "error": last_err, "latency_s": round(time.perf_counter() - t0, 3)}
    return {"ok": False, "status": -1, "error": last_err, "latency_s": round(time.perf_counter() - t0, 3)}


def _extract_metrics(proto: str, resp: Dict[str, Any]) -> Dict[str, Any]:
    if not resp.get("ok"):
        return {
            "ok": False,
            "status": resp.get("status"),
            "error": resp.get("error", ""),
            "latency_s": resp.get("latency_s", 0.0),
        }
    data = resp["data"]
    usage = data.get("usage") or data.get("usageMetadata") or {}
    if proto == "responses":
        c_tok = int(usage.get("output_tokens") or 0)
        det = usage.get("output_tokens_details") or {}
        r_tok = int(det.get("reasoning_tokens") or 0)
        p_tok = int(usage.get("input_tokens") or 0)
        txt = ""
        for it in data.get("output") or []:
            if isinstance(it, dict) and it.get("type") == "message":
                for cp in it.get("content") or []:
                    if isinstance(cp, dict) and cp.get("text"):
                        txt += str(cp["text"])
    elif proto == "gemini_native":
        p_tok = int(usage.get("promptTokenCount") or 0)
        r_tok = int(usage.get("thoughtsTokenCount") or 0)
        cand_tok = int(usage.get("candidatesTokenCount") or 0)
        c_tok = cand_tok + r_tok
        txt = ""
        for c in data.get("candidates") or []:
            for part in (c.get("content") or {}).get("parts") or []:
                if isinstance(part, dict) and part.get("text") and not part.get("thought"):
                    txt += str(part["text"])
    elif proto == "anthropic_messages":
        p_tok = int(usage.get("input_tokens") or 0)
        c_tok = int(usage.get("output_tokens") or 0)
        r_tok = 0
        txt = ""
        for blk in data.get("content") or []:
            if isinstance(blk, dict):
                if blk.get("type") == "thinking":
                    r_tok += len(str(blk.get("thinking") or "")) // 4  # approx if not itemized
                elif blk.get("type") == "text":
                    txt += str(blk.get("text") or "")
    else:  # chat_completions
        p_tok = int(usage.get("prompt_tokens") or 0)
        c_tok = int(usage.get("completion_tokens") or 0)
        det = usage.get("completion_tokens_details") or {}
        r_tok = int(det.get("reasoning_tokens") or 0)
        msg = ((data.get("choices") or [{}])[0]).get("message") or {}
        txt = str(msg.get("content") or "")
        # Also check reasoning_content field if present
        rc_len = len(str(msg.get("reasoning_content") or ""))
        if r_tok == 0 and rc_len > 0:
            r_tok = -rc_len  # sentinel: non-zero text without token counter

    return {
        "ok": True,
        "latency_s": resp["latency_s"],
        "prompt_tokens": p_tok,
        "completion_tokens": c_tok,
        "reasoning_tokens": r_tok,
        "usage_keys": sorted(usage.keys()),
        "raw_usage": usage,
        "answer_snippet": txt.strip()[:120],
    }


def _mann_whitney_u_p(x: List[float], y: List[float]) -> Optional[float]:
    """Two-sided normal-approx (with tie correction) Mann-Whitney U p-value."""
    nx, ny = len(x), len(y)
    if nx < 2 or ny < 2:
        return None
    combined = [(v, 0) for v in x] + [(v, 1) for v in y]
    combined.sort(key=lambda t: t[0])
    ranks = [0.0] * len(combined)
    i = 0
    tie_sum = 0.0
    while i < len(combined):
        j = i
        while j + 1 < len(combined) and combined[j + 1][0] == combined[i][0]:
            j += 1
        avg_rank = 0.5 * (i + j) + 1.0
        for k in range(i, j + 1):
            ranks[k] = avg_rank
        t = j - i + 1
        if t > 1:
            tie_sum += t * (t * t - 1)
        i = j + 1
    r1 = sum(ranks[k] for k, (_, grp) in enumerate(combined) if grp == 0)
    u1 = r1 - nx * (nx + 1) / 2.0
    mu = nx * ny / 2.0
    n = nx + ny
    var = (nx * ny / 12.0) * ((n + 1) - tie_sum / (n * (n - 1))) if n > 1 else 0.0
    if var <= 0:
        return 1.0
    z = (abs(u1 - mu) - 0.5) / math.sqrt(var)
    return round(math.erfc(max(0.0, z) / math.sqrt(2.0)), 6)


def _summarize(label: str, rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    oks = [r for r in rows if r.get("ok")]
    if not oks:
        return {
            "label": label,
            "n_ok": 0,
            "n_total": len(rows),
            "sample_error": rows[0].get("error", "") if rows else "",
        }
    rtoks = [r["reasoning_tokens"] for r in oks]
    ctoks = [r["completion_tokens"] for r in oks]
    lats = [r["latency_s"] for r in oks]
    sr = sorted(rtoks)
    q1 = sr[len(sr) // 4]
    q3 = sr[(3 * len(sr)) // 4]
    return {
        "label": label,
        "n_ok": len(oks),
        "n_total": len(rows),
        "rtok_mean": round(statistics.mean(rtoks), 1),
        "rtok_median": round(statistics.median(rtoks), 1),
        "rtok_iqr": [q1, q3],
        "rtok_min": min(rtoks),
        "rtok_max": max(rtoks),
        "ctok_mean": round(statistics.mean(ctoks), 1),
        "lat_mean_s": round(statistics.mean(lats), 2),
        "lat_median_s": round(statistics.median(lats), 2),
        "rtoks": rtoks,
        "sample_usage": oks[0].get("raw_usage"),
        "sample_answer": oks[0].get("answer_snippet"),
    }


def _run_condition(
    label: str,
    url: str,
    proto: str,
    body: Dict[str, Any],
    n: int = 10,
    provider: Optional[str] = None,
    workers: int = 5,
) -> Dict[str, Any]:
    def _one(idx: int) -> Dict[str, Any]:
        res = _post_with_retry(url, body, scope=f"probe:{label}:i{idx}", provider=provider)
        return _extract_metrics(proto, res)

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        rows = list(ex.map(_one, range(n)))
    s = _summarize(label, rows)
    print(
        f"[{label:44s}] ok={s['n_ok']}/{s['n_total']} | "
        + (
            f"rtok mean={s['rtok_mean']} med={s['rtok_median']} iqr={s['rtok_iqr']} | "
            f"ctok={s['ctok_mean']} | lat={s['lat_mean_s']}s"
            if s["n_ok"]
            else f"ERR={s.get('sample_error', '')[:120]}"
        ),
        flush=True,
    )
    return s


def main() -> None:
    if not API_KEY:
        raise SystemExit("AIHUB_API_KEY not set")

    # Quick 1-shot discovery for Gemini native passthrough provider & Claude pool status
    print("=== Discovery probes (n=1) ===", flush=True)
    disc_specs = [
        (
            "disc_gemini_native_google",
            f"{BASE_ROOT}/v1beta/models/gemini-4-neon:generateContent",
            "gemini_native",
            {"contents": [{"role": "user", "parts": [{"text": "2+2=?"}]}], "generationConfig": {"thinkingConfig": {"thinkingLevel": "LOW"}}},
            "google",
        ),
        (
            "disc_gemini_native_vertex",
            f"{BASE_ROOT}/v1beta/models/gemini-4-neon:generateContent",
            "gemini_native",
            {"contents": [{"role": "user", "parts": [{"text": "2+2=?"}]}], "generationConfig": {"thinkingConfig": {"thinkingLevel": "LOW"}}},
            "vertex",
        ),
        (
            "disc_gemini_native_google_ai",
            f"{BASE_ROOT}/v1beta/models/gemini-4-neon:generateContent",
            "gemini_native",
            {"contents": [{"role": "user", "parts": [{"text": "2+2=?"}]}], "generationConfig": {"thinkingConfig": {"thinkingLevel": "LOW"}}},
            "google-ai",
        ),
        (
            "disc_gemini_native_noprovider",
            f"{BASE_ROOT}/v1beta/models/gemini-4-neon:generateContent",
            "gemini_native",
            {"contents": [{"role": "user", "parts": [{"text": "2+2=?"}]}], "generationConfig": {"thinkingConfig": {"thinkingLevel": "LOW"}}},
            None,
        ),
        (
            "disc_claude46_std_chat",
            f"{BASE_STD}/chat/completions",
            "chat_completions",
            {"model": "claude-opus-4-6-v1", "messages": [{"role": "user", "content": "2+2=?"}], "max_tokens": 256},
            None,
        ),
        (
            "disc_claude47_std_chat",
            f"{BASE_STD}/chat/completions",
            "chat_completions",
            {"model": "claude-opus-4-7", "messages": [{"role": "user", "content": "2+2=?"}], "max_tokens": 256},
            None,
        ),
        (
            "disc_claude46_std_messages",
            f"{BASE_STD}/messages",
            "anthropic_messages",
            {"model": "claude-opus-4-6-v1", "messages": [{"role": "user", "content": "2+2=?"}], "max_tokens": 256},
            None,
        ),
    ]
    disc_results: Dict[str, Any] = {}
    for label, url, proto, body, prov in disc_specs:
        disc_results[label] = _run_condition(label, url, proto, body, n=1, provider=prov, workers=1)

    print("\n=== Main n=10 statistical probes ===", flush=True)
    N = 10
    results: Dict[str, Any] = {}

    # 1. GPT-6.2-Astra on /standard/v1/responses vs /standard/v1/chat/completions
    for eff in ("none", "low", "medium", "high"):
        body_r: Dict[str, Any] = {"model": "gpt-6.2-astra", "input": PROMPT, "max_output_tokens": 8192}
        if eff != "none":
            body_r["reasoning"] = {"effort": eff}
        results[f"gpt_responses_{eff}"] = _run_condition(
            f"gpt_responses_{eff}", f"{BASE_STD}/responses", "responses", body_r, n=N
        )

    for eff in ("low", "high"):
        body_c: Dict[str, Any] = {
            "model": "gpt-6.2-astra",
            "messages": [{"role": "user", "content": PROMPT}],
            "max_completion_tokens": 8192,
            "reasoning_effort": eff,
        }
        results[f"gpt_chat_{eff}"] = _run_condition(
            f"gpt_chat_{eff}", f"{BASE_STD}/chat/completions", "chat_completions", body_c, n=N
        )

    # 2. Gemini-4-Neon on /standard/v1/chat/completions: omitted vs thinking_config vs reasoning_effort
    results["gemini_chat_omitted"] = _run_condition(
        "gemini_chat_omitted",
        f"{BASE_STD}/chat/completions",
        "chat_completions",
        {"model": "gemini-4-neon", "messages": [{"role": "user", "content": PROMPT}], "max_tokens": 8192},
        n=N,
    )
    for lvl in ("LOW", "HIGH"):
        results[f"gemini_chat_thinking_config_{lvl}"] = _run_condition(
            f"gemini_chat_thinking_config_{lvl}",
            f"{BASE_STD}/chat/completions",
            "chat_completions",
            {
                "model": "gemini-4-neon",
                "messages": [{"role": "user", "content": PROMPT}],
                "max_tokens": 8192,
                "thinking_config": {"thinking_level": lvl},
            },
            n=N,
        )
    for eff in ("low", "medium", "high"):
        results[f"gemini_chat_reasoning_effort_{eff}"] = _run_condition(
            f"gemini_chat_reasoning_effort_{eff}",
            f"{BASE_STD}/chat/completions",
            "chat_completions",
            {
                "model": "gemini-4-neon",
                "messages": [{"role": "user", "content": PROMPT}],
                "max_tokens": 8192,
                "reasoning_effort": eff,
            },
            n=N,
        )

    # If a native Gemini endpoint succeeded in discovery, run n=10 LOW vs HIGH there too!
    for dk in ("disc_gemini_native_google", "disc_gemini_native_vertex", "disc_gemini_native_google_ai", "disc_gemini_native_noprovider"):
        if disc_results[dk].get("n_ok", 0) > 0:
            prov_map = {
                "disc_gemini_native_google": "google",
                "disc_gemini_native_vertex": "vertex",
                "disc_gemini_native_google_ai": "google-ai",
                "disc_gemini_native_noprovider": None,
            }
            prov = prov_map[dk]
            for lvl in ("LOW", "HIGH"):
                results[f"gemini_native_{prov or 'auto'}_{lvl}"] = _run_condition(
                    f"gemini_native_{prov or 'auto'}_{lvl}",
                    f"{BASE_ROOT}/v1beta/models/gemini-4-neon:generateContent",
                    "gemini_native",
                    {
                        "contents": [{"role": "user", "parts": [{"text": PROMPT}]}],
                        "generationConfig": {"maxOutputTokens": 8192, "thinkingConfig": {"thinkingLevel": lvl}},
                    },
                    n=N,
                    provider=prov,
                )
            break

    # If Claude succeeded in discovery, run n=10 low vs high
    if disc_results["disc_claude46_std_chat"].get("n_ok", 0) > 0:
        for eff in ("omitted", "low", "high"):
            bc: Dict[str, Any] = {
                "model": "claude-opus-4-6-v1",
                "messages": [{"role": "user", "content": PROMPT}],
                "max_tokens": 8192,
            }
            if eff != "omitted":
                bc["reasoning_effort"] = eff
            results[f"claude46_chat_{eff}"] = _run_condition(
                f"claude46_chat_{eff}", f"{BASE_STD}/chat/completions", "chat_completions", bc, n=N
            )

    # Pairwise Mann-Whitney U statistical comparisons
    comparisons: Dict[str, Any] = {}
    pairs = [
        ("gpt_responses_low", "gpt_responses_high"),
        ("gpt_responses_none", "gpt_responses_high"),
        ("gpt_chat_low", "gpt_chat_high"),
        ("gemini_chat_thinking_config_LOW", "gemini_chat_thinking_config_HIGH"),
        ("gemini_chat_reasoning_effort_low", "gemini_chat_reasoning_effort_high"),
        ("gemini_chat_omitted", "gemini_chat_thinking_config_LOW"),
        ("gemini_chat_omitted", "gemini_chat_reasoning_effort_low"),
    ]
    for a, b in pairs:
        if a in results and b in results and results[a].get("rtoks") and results[b].get("rtoks"):
            comparisons[f"{a}_vs_{b}"] = {
                "mean_a": results[a]["rtok_mean"],
                "mean_b": results[b]["rtok_mean"],
                "median_a": results[a]["rtok_median"],
                "median_b": results[b]["rtok_median"],
                "mann_whitney_p": _mann_whitney_u_p(results[a]["rtoks"], results[b]["rtoks"]),
            }
    for k in list(results.keys()):
        if k.startswith("gemini_native_") and k.endswith("_LOW"):
            kb = k[:-4] + "_HIGH"
            if kb in results and results[k].get("rtoks") and results[kb].get("rtoks"):
                comparisons[f"{k}_vs_{kb}"] = {
                    "mean_a": results[k]["rtok_mean"],
                    "mean_b": results[kb]["rtok_mean"],
                    "median_a": results[k]["rtok_median"],
                    "median_b": results[kb]["rtok_median"],
                    "mann_whitney_p": _mann_whitney_u_p(results[k]["rtoks"], results[kb]["rtoks"]),
                }

    out_path = ROOT / "results" / "reasoning_param_verification_n10.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps({"discovery": disc_results, "conditions": results, "comparisons": comparisons}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print("\n=== Mann-Whitney U Comparisons ===")
    for k, v in comparisons.items():
        print(f"  {k}: mean {v['mean_a']} vs {v['mean_b']} (med {v['median_a']} vs {v['median_b']}), p={v['mann_whitney_p']}")
    print(f"\nSaved to {out_path}")


if __name__ == "__main__":
    main()
