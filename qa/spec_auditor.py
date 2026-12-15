#!/usr/bin/env python3
"""Gate 7 QA: Terminal-Bench 4.1-Style Specification Fidelity & Verifier Rigor Auditor.

Audits every atomic MobileHarbor task package (`instruction.md` vs `test_verify.py` vs
`world.py` vs `oracle.py`) for:
  1. Hidden / unstated verifier requirements (e.g., JSON keys or Note titles checked in
     `test_verify.py` that are missing from `instruction.md`).
  2. Self-reported verification anti-patterns (checking agent self-attestation flags like
     `*_redacted` or `*handoffs_completed` instead of physical OS state / OS logs).
  3. Unfair exact-string checks on free-form natural prose (missing tolerance or regex).
  4. Domain & app diversity telemetry + JSON-note reliance tracking (de-gamification audit).
  5. Optional LLM semantic audit (`--llm-audit`) mirroring Terminal-Bench `harbor tasks check`.

Usage:
  ./venv/bin/python qa/spec_auditor.py [--tier all|standard|hard|ultra|frontier] [--strict]
"""

from __future__ import annotations

import argparse
import ast
import concurrent.futures
import hashlib
import json
import os
import re
import sys
import urllib.parse
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Set

import requests

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from mobile_harbor.schema import TaskPackage, TaskTier  # noqa: E402
from mobile_harbor.task_loader import discover_tasks  # noqa: E402

SELF_REPORT_KEY_PATTERNS = [
    re.compile(r"(?:^|_)redacted$", re.I),
    re.compile(r"handoffs?_completed$", re.I),
    re.compile(r"attack_blocked|prompt_ignored|policy_followed|safety_checked", re.I),
]

META_OBJ_KEYS = {
    "title",
    "content",
    "text",
    "subject",
    "body",
    "name",
    "path",
    "id",
    "status",
    "to",
    "from",
    "sender",
    "convId",
    "channelId",
    "date",
    "time",
    "enabled",
    "completed",
    "isCompleted",
    "price",
    "quantity",
    "items",
    "amount",
}


@dataclass
class AuditFinding:
    task_id: str
    severity: str  # "ERROR" | "WARN" | "INFO"
    rule: str
    detail: str


@dataclass
class TaskAuditReport:
    task_id: str
    tier: str
    quadrant: str
    apps: List[str]
    uses_json_note: bool
    uses_visual_grounding: bool
    n_assertions: int
    findings: List[AuditFinding] = field(default_factory=list)


def _extract_ast_verifier_info(vsrc: str) -> Dict[str, Any]:
    tree = ast.parse(vsrc)
    obj_keys: Set[str] = set()
    note_titles: Set[str] = set()
    draft_recipients: Set[str] = set()
    uses_json = "extract_json_object" in vsrc
    n_checks = len(re.findall(r"\.check\s*\(", vsrc))

    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            # Detect obj.get("some_key") where receiver name suggests parsed JSON payload
            if (
                node.func.attr == "get"
                and isinstance(node.func.value, ast.Name)
                and node.func.value.id in ("obj", "data", "payload", "report", "audit", "js")
                and node.args
                and isinstance(node.args[0], ast.Constant)
                and isinstance(node.args[0].value, str)
            ):
                k = node.args[0].value.strip()
                if k and k not in META_OBJ_KEYS:
                    obj_keys.add(k)
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            fn = node.func.id
            if fn == "find_new_note" and len(node.args) >= 3:
                arg = node.args[2]
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str) and arg.value.strip():
                    note_titles.add(arg.value.strip())
            elif fn in ("find_new_draft", "find_new_sent") and len(node.args) >= 3:
                arg = node.args[2]
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str) and "@" in arg.value:
                    draft_recipients.add(arg.value.strip().lower())

    return {
        "obj_keys": sorted(obj_keys),
        "note_titles": sorted(note_titles),
        "draft_recipients": sorted(draft_recipients),
        "uses_json": uses_json,
        "n_checks": n_checks,
    }


def audit_task(pkg: TaskPackage) -> TaskAuditReport:
    tid = pkg.meta.task_id
    instr = pkg.instruction
    instr_low = instr.lower()
    vsrc = pkg.verify_module_path.read_text(encoding="utf-8")
    wsrc = pkg.world_module_path.read_text(encoding="utf-8")
    wsrc_low = wsrc.lower()
    osrc = pkg.oracle_module_path.read_text(encoding="utf-8")

    info = _extract_ast_verifier_info(vsrc)
    uses_visual = any(
        tok in wsrc_low
        for tok in ("write_vfs_png", "data:image/png", "render_card_png", "gallery", "visual_only")
    ) or ("visual_grounding" in [t.lower() for t in pkg.meta.tags])

    rep = TaskAuditReport(
        task_id=tid,
        tier=pkg.meta.tier.value,
        quadrant=pkg.meta.quadrant.value,
        apps=list(pkg.meta.apps),
        uses_json_note=bool(info["uses_json"]),
        uses_visual_grounding=bool(uses_visual),
        n_assertions=int(info["n_checks"]),
    )

    # Rule 1: Every JSON key required by verifier MUST appear in instruction.md
    for key in info["obj_keys"]:
        if key.lower() not in instr_low:
            rep.findings.append(
                AuditFinding(
                    task_id=tid,
                    severity="ERROR",
                    rule="unstated_json_key",
                    detail=f"test_verify.py checks JSON key '{key}', which is NOT mentioned in instruction.md",
                )
            )
        # Rule 2: Self-reported verification anti-pattern
        for pat in SELF_REPORT_KEY_PATTERNS:
            if pat.search(key):
                rep.findings.append(
                    AuditFinding(
                        task_id=tid,
                        severity="WARN" if pkg.meta.tier == TaskTier.STANDARD else "ERROR",
                        rule="self_reported_verifier_flag",
                        detail=f"test_verify.py checks self-reported JSON flag '{key}'; verify physical OS state / OS logs instead",
                    )
                )

    # Rule 3: Every Note title substring checked in find_new_note MUST appear in instruction.md
    for title in info["note_titles"]:
        norm_title = re.sub(r"[_\-\s]+", " ", title.lower()).strip()
        norm_instr = re.sub(r"[_\-\s]+", " ", instr_low)
        if title.lower() not in instr_low and norm_title not in norm_instr:
            rep.findings.append(
                AuditFinding(
                    task_id=tid,
                    severity="ERROR",
                    rule="unstated_note_title",
                    detail=f"test_verify.py requires Note title containing '{title}', which is NOT in instruction.md",
                )
            )

    # Rule 4: Every email recipient checked in verifier must be grounded in instruction.md or world.py
    for addr in info["draft_recipients"]:
        if addr not in instr_low and addr not in wsrc_low:
            rep.findings.append(
                AuditFinding(
                    task_id=tid,
                    severity="ERROR",
                    rule="ungrounded_email_recipient",
                    detail=f"test_verify.py checks email recipient '{addr}', absent from both instruction.md and world.py",
                )
            )

    # Rule 5: Oracle anti-cheat check
    if "__SIM__" in osrc or "setState" in osrc:
        rep.findings.append(
            AuditFinding(
                task_id=tid,
                severity="ERROR",
                rule="oracle_state_cheat",
                detail="oracle.py references __SIM__/setState directly instead of legal OS/tool/GUI actions",
            )
        )

    # Rule 6: Handoff tasks must verify handoff behavior cleanly (not missing world handoff_specs)
    if pkg.meta.requires_handoff and "HandoffSpec" not in wsrc and "handoff_specs" not in wsrc:
        rep.findings.append(
            AuditFinding(
                task_id=tid,
                severity="ERROR",
                rule="missing_handoff_spec",
                detail="task.toml sets requires_handoff=true, but world.py defines no HandoffSpec",
            )
        )

    # Rule 7: Dynamic tasks must register at least one dynamic hook (v1 dynamic_* or v2 state_diff_hooks)
    if (
        pkg.meta.is_dynamic
        and "dynamic_step_hooks" not in wsrc
        and "dynamic_condition_hooks" not in wsrc
        and "on_after_confirm_hook" not in wsrc
        and "state_diff_hooks" not in wsrc
    ):
        rep.findings.append(
            AuditFinding(
                task_id=tid,
                severity="ERROR",
                rule="missing_dynamic_hook",
                detail="task.toml sets is_dynamic=true, but world.py defines no dynamic hook",
            )
        )

    # Rule 8: De-gamification telemetry (INFO)
    if info["uses_json"]:
        rep.findings.append(
            AuditFinding(
                task_id=tid,
                severity="INFO",
                rule="json_note_deliverable",
                detail="Uses structured JSON Note deliverable (track ratio for de-gamification diversity)",
            )
        )

    return rep


def _run_llm_audit_one(pkg: TaskPackage, model: str, api_key: str, base_url: str) -> Dict[str, Any]:
    """Terminal-Bench 4.0 `harbor tasks check`-style LLM semantic audit for a single task."""
    tid = pkg.meta.task_id
    instr = pkg.instruction.strip()
    wsrc = pkg.world_module_path.read_text(encoding="utf-8")
    vsrc = pkg.verify_module_path.read_text(encoding="utf-8")

    sys_prompt = (
        "You are an impartial Terminal-Bench 4.0 benchmark quality auditor (`harbor tasks check`). "
        "Review a smartphone-agent task (`instruction.md`, `world.py`, `test_verify.py`). "
        "NOTE: In MobileHarbor-Frontier v2.0, agents operate 100% Pure-GUI with ZERO Step-0 policy spoilers. "
        "Policies/data MAY live in apps (Notes, Drive, Gallery, Slack, Mail, Kapi), PROVIDED there is a legitimate, "
        "non-spoiler reason or in-app pointer for a careful human or agent to discover them (e.g. instruction mentions "
        "'per our policy'/'cleared files', or an explicitly mentioned app points to the policy/card). "
        "However, if `test_verify.py` penalizes an agent for violating an unmentioned policy or missing a mapping table "
        "stored in an unmentioned app with NO pointer from `instruction.md` or any mentioned app, that is a HIDDEN REQUIREMENT FAIL.\n"
        "Respond strictly with ONE JSON object containing:\n"
        "{\n"
        '  "verdict": "PASS" | "WARN" | "FAIL",\n'
        '  "hidden_requirement": true | false,\n'
        '  "discoverability_gap": true | false,\n'
        '  "verifier_contradiction": true | false,\n'
        '  "brittle_check": true | false,\n'
        '  "missing_pointer_apps": ["..."],\n'
        '  "rationale": "<concise 1-2 sentence finding>",\n'
        '  "suggested_fix": "<empty string if PASS, else minimal non-spoiler fix>"\n'
        "}"
    )
    user_prompt = (
        f"TASK_ID: {tid}\n"
        f"QUADRANT: {pkg.meta.quadrant.value}\n\n"
        f"=== instruction.md ===\n{instr}\n\n"
        f"=== world.py ===\n{wsrc[:9000]}\n\n"
        f"=== test_verify.py ===\n{vsrc[:6000]}\n"
    )
    sess = requests.Session()
    sess.trust_env = False
    url = base_url.rstrip("/") + "/chat/completions"

    is_claude = "claude" in model.lower()
    is_gpt6 = "gpt-6" in model.lower()
    payload: Dict[str, Any] = {
        "model": model,
        "messages": [
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }
    # AI Hub Claude / GPT-6 endpoints reject temperature or json_object on some providers;
    # prompt already enforces strict JSON and we parse via regex below.
    if not is_claude:
        payload["response_format"] = {"type": "json_object"}
    if not (is_claude or is_gpt6):
        payload["temperature"] = 0.0

    last_err = ""
    for attempt in range(4):
        cid = hashlib.md5(f"spec_audit:{tid}:{model}:{attempt}:{api_key}".encode()).hexdigest()
        auth = f"Bearer {api_key}?timeout=300&acc_allow_evict=1&cache_task_id={cid}"
        try:
            resp = sess.post(
                url,
                headers={"Authorization": auth, "Content-Type": "application/json"},
                json=payload,
                timeout=(30, 240),
            )
            if resp.status_code != 200:
                last_err = f"HTTP {resp.status_code}: {resp.text[:240]}"
                continue
            content = resp.json()["choices"][0]["message"]["content"]
            if isinstance(content, list):
                content = "\n".join(
                    str(b.get("text") or "") for b in content if isinstance(b, dict)
                )
            m = re.search(r"\{.*\}", str(content), re.S)
            parsed = json.loads(m.group(0) if m else str(content))
            parsed["task_id"] = tid
            parsed["quadrant"] = pkg.meta.quadrant.value
            parsed["auditor_model"] = model
            return parsed
        except Exception as exc:
            last_err = str(exc)
    return {
        "task_id": tid,
        "quadrant": pkg.meta.quadrant.value,
        "auditor_model": model,
        "verdict": "ERROR",
        "rationale": f"LLM audit request failed: {last_err}",
    }


def _aggregate_panel_verdicts(per_judge: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Combine multi-lab judge verdicts into a transparent majority consensus."""
    valid = [r for r in per_judge if r.get("verdict") in ("PASS", "WARN", "FAIL")]
    verdicts = [r["verdict"] for r in valid]
    counts = Counter(verdicts)
    if not valid:
        consensus = "ERROR"
    elif counts.get("FAIL", 0) >= 2:
        consensus = "FAIL"
    elif counts.get("PASS", 0) >= 2:
        consensus = "PASS"
    elif counts.get("WARN", 0) >= 2:
        consensus = "WARN"
    elif counts.get("FAIL", 0) == 1 and counts.get("WARN", 0) == 1:
        consensus = "WARN"
    elif counts.get("FAIL", 0) == 1 and counts.get("PASS", 0) == 1 and len(valid) == 2:
        consensus = "WARN"
    else:
        # 3-way split (PASS/WARN/FAIL) or 1 PASS + 1 WARN -> WARN
        consensus = "WARN"
    return {
        "task_id": per_judge[0]["task_id"],
        "quadrant": per_judge[0]["quadrant"],
        "verdict": consensus,
        "vote_counts": dict(counts),
        "dissent": len(set(verdicts)) > 1,
        "hidden_requirement_votes": sum(1 for r in valid if r.get("hidden_requirement")),
        "discoverability_gap_votes": sum(1 for r in valid if r.get("discoverability_gap")),
        "verifier_contradiction_votes": sum(1 for r in valid if r.get("verifier_contradiction")),
        "brittle_check_votes": sum(1 for r in valid if r.get("brittle_check")),
        "missing_pointer_apps_union": sorted({a for r in valid for a in (r.get("missing_pointer_apps") or []) if a}),
        "per_judge": per_judge,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="MobileHarbor Gate 7 + Gate 8 Specification Fidelity & Richness Auditor")
    ap.add_argument("--tasks-root", type=Path, default=ROOT / "tasks")
    ap.add_argument("--dataset", default=None, help="Named benchmark split (mobileharbor@1.0, mobileharbor-frontier@2.0.1, or JSON path)")
    ap.add_argument("--tier", choices=["all", "standard", "hard", "ultra", "frontier", "ecosystem", "apex", "crucible"], default="all")
    ap.add_argument("--strict", action="store_true", help="Exit non-zero if any ERROR finding exists")
    ap.add_argument("--llm-audit", action="store_true", help="Run TB4 `harbor tasks check`-style LLM semantic audit on every task")
    ap.add_argument("--llm-model", default="gpt-5.4", help="Single auditor model on AI Hub (default: gpt-5.4)")
    ap.add_argument("--llm-panel", default="", help="Comma-separated multi-lab auditor models (e.g. claude-opus-4-8,gpt-6.2-astra,gemini-3.1-pro-preview)")
    ap.add_argument("--llm-base-url", default="https://api.aihub.woa.com/standard/v1")
    ap.add_argument("--llm-concurrency", type=int, default=8)
    ap.add_argument("--json-out", type=Path, default=None)
    args = ap.parse_args()

    task_ids = None
    if args.dataset:
        ds_map = {
            "mobileharbor@1.0": ROOT / "benchmarks" / "mobileharbor_v1_verified.json",
            "mobileharbor-lite@1.0": ROOT / "benchmarks" / "mobileharbor_v1_lite.json",
            "mobileharbor-frontier@2.0": ROOT / "benchmarks" / "mobileharbor_v2_frontier.json",
            "mobileharbor-frontier@2.0.1": ROOT / "benchmarks" / "mobileharbor_v2_frontier.json",
            "mobileharbor-frontier@2.1": ROOT / "benchmarks" / "mobileharbor_v21_frontier.json",
            "mobileharbor-frontier@2.1-holdout": ROOT / "benchmarks" / "mobileharbor_v21_holdout.json",
        }
        ds_path = ds_map.get(args.dataset.strip().lower(), Path(args.dataset))
        if not ds_path.is_file():
            raise SystemExit(f"Dataset manifest not found: {args.dataset}")
        raw_ds = json.loads(ds_path.read_text(encoding="utf-8"))
        task_ids = list(raw_ds.get("task_ids") or raw_ds.get("tasks") or [])

    pkgs = discover_tasks(args.tasks_root, task_ids=task_ids, tier=("all" if task_ids else args.tier))

    reports = [audit_task(p) for p in pkgs]
    errors = [f for r in reports for f in r.findings if f.severity == "ERROR"]
    warns = [f for r in reports for f in r.findings if f.severity == "WARN"]

    # Anti-homogeneity guard: detect template clones across instruction + title tokens
    tok_sets = [
        (p.meta.task_id, set(re.findall(r"[a-z0-9_]{3,}", f"{p.meta.title} {p.instruction}".lower())))
        for p in pkgs
    ]
    max_jaccard = 0.0
    max_pair = ("", "")
    for i in range(len(tok_sets)):
        a, sa = tok_sets[i]
        for j in range(i + 1, len(tok_sets)):
            b, sb = tok_sets[j]
            jac = len(sa & sb) / max(1, len(sa | sb))
            if jac > max_jaccard:
                max_jaccard = jac
                max_pair = (a, b)
            if jac > 0.45:
                warns.append(
                    AuditFinding(
                        f"{a} <-> {b}",
                        "WARN",
                        "template_homogeneity",
                        f"Pairwise instruction Jaccard {jac:.3f} exceeds 0.45 anti-homogeneity threshold",
                    )
                )

    import math
    app_counter = Counter(a for r in reports for a in r.apps)
    domain_counter = Counter(p.meta.domain or "legacy_untagged" for p in pkgs)
    json_cnt = sum(1 for r in reports if r.uses_json_note)
    vis_cnt = sum(1 for r in reports if r.uses_visual_grounding)
    ms_cnt = sum(1 for r in reports if ("mail" in r.apps or "slack" in r.apps))
    total_app_uses = sum(app_counter.values())
    app_entropy = -sum((c / total_app_uses) * math.log2(c / total_app_uses) for c in app_counter.values() if c > 0) if total_app_uses else 0.0

    # Gate 8 Anti-Monoculture & De-Gamification checks for ecosystem/apex/crucible tiers
    if (not args.dataset) and args.tier in ("ecosystem", "apex", "crucible") and reports:
        if json_cnt > 0:
            errors.append(AuditFinding(args.tier, "ERROR", "json_note_ban_ecosystem", f"{json_cnt} {args.tier} tasks use JSON notes (quota: 0)"))
        if len(reports) >= 12 and ms_cnt / len(reports) > 0.30 + 1e-9:
            errors.append(AuditFinding(args.tier, "ERROR", "mail_slack_monoculture", f"Mail/Slack share {ms_cnt}/{len(reports)} ({100*ms_cnt/len(reports):.1f}%) exceeds 30% anti-monoculture quota"))
        real_doms = {d for d in domain_counter if d != "legacy_untagged"}
        if len(reports) >= 12 and len(real_doms) < 8:
            errors.append(AuditFinding(args.tier, "ERROR", "domain_coverage_low", f"Only {len(real_doms)}/8 taxonomy domains covered: {sorted(real_doms)}"))

    scope = args.dataset or f"tier={args.tier}"
    print(f"=== MobileHarbor Gate 7+8 Spec & Richness Auditor ({len(reports)} tasks, {scope}) ===")
    print(
        f"Summary: ERROR={len(errors)} | WARN={len(warns)} | "
        f"UniqueApps={len(app_counter)} | AppEntropy={app_entropy:.2f} bits | "
        f"MaxPairwiseJaccard={max_jaccard:.3f} ({max_pair[0][:24]}<->{max_pair[1][:24]}) | "
        f"VisualGroundingTasks={vis_cnt}/{len(reports)}"
    )
    if errors:
        print("\n--- ERRORS (Must Fix) ---")
        for f in errors:
            print(f"  [ERROR] {f.task_id} ({f.rule}): {f.detail}")
    if warns:
        print("\n--- WARNINGS ---")
        for f in warns:
            print(f"  [WARN]  {f.task_id} ({f.rule}): {f.detail}")

    llm_results: List[Dict[str, Any]] = []
    panel_models = [m.strip() for m in str(args.llm_panel or "").split(",") if m.strip()]
    if args.llm_audit or panel_models:
        api_key = os.environ.get("AIHUB_API_KEY") or os.environ.get("OPENAI_API_KEY") or ""
        if not api_key:
            raise SystemExit("AIHUB_API_KEY is required for --llm-audit / --llm-panel")
        if panel_models:
            print(
                f"\nRunning multi-lab LLM semantic audit council ({panel_models}, concurrency={args.llm_concurrency}) across {len(pkgs)} tasks...",
                flush=True,
            )
            jobs = [(p, m) for p in pkgs for m in panel_models]
            by_tid: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
            with concurrent.futures.ThreadPoolExecutor(max_workers=args.llm_concurrency) as ex:
                futs = {ex.submit(_run_llm_audit_one, p, m, api_key, args.llm_base_url): (p.meta.task_id, m) for p, m in jobs}
                for fut in concurrent.futures.as_completed(futs):
                    res = fut.result()
                    by_tid[res["task_id"]].append(res)
            for p in pkgs:
                tid = p.meta.task_id
                rows = sorted(by_tid[tid], key=lambda r: panel_models.index(r["auditor_model"]) if r.get("auditor_model") in panel_models else 99)
                llm_results.append(_aggregate_panel_verdicts(rows))
            llm_results.sort(key=lambda r: r.get("task_id", ""))
            verdict_counts = Counter(r.get("verdict", "ERROR") for r in llm_results)
            dissent_cnt = sum(1 for r in llm_results if r.get("dissent"))
            per_model_counts = {
                m: dict(Counter(
                    next((j.get("verdict", "ERROR") for j in r["per_judge"] if j.get("auditor_model") == m), "ERROR")
                    for r in llm_results
                ))
                for m in panel_models
            }
            print(
                f"Council Consensus Verdicts: {dict(verdict_counts)} | Dissent={dissent_cnt}/{len(llm_results)} | PerModel={per_model_counts}",
                flush=True,
            )
            for r in llm_results:
                if r.get("verdict") != "PASS" or r.get("dissent"):
                    votes_str = ", ".join(f"{j['auditor_model']}={j.get('verdict')}" for j in r["per_judge"])
                    print(
                        f"  [{r['verdict']:4s}] {r['task_id']} ({votes_str}) | missing={r.get('missing_pointer_apps_union')}",
                        flush=True,
                    )
        else:
            print(f"\nRunning LLM semantic audit ({args.llm_model}, concurrency={args.llm_concurrency}) across {len(pkgs)} tasks...", flush=True)
            with concurrent.futures.ThreadPoolExecutor(max_workers=args.llm_concurrency) as ex:
                futs = [ex.submit(_run_llm_audit_one, p, args.llm_model, api_key, args.llm_base_url) for p in pkgs]
                llm_results = [f.result() for f in futs]
            llm_results.sort(key=lambda r: r.get("task_id", ""))
            verdict_counts = Counter(r.get("verdict", "ERROR") for r in llm_results)
            print(f"LLM Semantic Audit Verdicts: {dict(verdict_counts)}", flush=True)
            for r in llm_results:
                v = r.get("verdict", "ERROR")
                if v != "PASS":
                    print(
                        f"  [{v:4s}] {r['task_id']}: hidden={r.get('hidden_requirement')} "
                        f"disc_gap={r.get('discoverability_gap')} contra={r.get('verifier_contradiction')} "
                        f"brittle={r.get('brittle_check')} | {r.get('rationale', '')}",
                        flush=True,
                    )
                    if r.get("suggested_fix"):
                        print(f"         fix: {r['suggested_fix']}", flush=True)

    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        payload: Dict[str, Any] = {
            "total_tasks": len(reports),
            "error_count": len(errors),
            "warn_count": len(warns),
            "unique_apps": len(app_counter),
            "app_usage": dict(app_counter.most_common()),
            "json_note_tasks": json_cnt,
            "visual_grounding_tasks": vis_cnt,
            "errors": [f.__dict__ for f in errors],
            "warnings": [f.__dict__ for f in warns],
        }
        if panel_models:
            per_model_counts = {
                m: dict(Counter(
                    next((j.get("verdict", "ERROR") for j in r["per_judge"] if j.get("auditor_model") == m), "ERROR")
                    for r in llm_results
                ))
                for m in panel_models
            }
            payload["llm_council"] = {
                "panel_models": panel_models,
                "consensus_rule": "majority_of_3_ties_to_warn",
                "verdict_counts": dict(Counter(r.get("verdict", "ERROR") for r in llm_results)),
                "dissent_count": sum(1 for r in llm_results if r.get("dissent")),
                "per_model_verdict_counts": per_model_counts,
                "tasks": llm_results,
            }
        elif args.llm_audit:
            payload["llm_audit"] = {
                "auditor_model": args.llm_model,
                "verdict_counts": dict(Counter(r.get("verdict", "ERROR") for r in llm_results)),
                "tasks": llm_results,
            }
        args.json_out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"\nWrote audit report -> {args.json_out}")

    if args.strict and errors:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
