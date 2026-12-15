#!/usr/bin/env python3
"""Gate 1 & Gate 2 QA Linter for MobileHarbor atomic task packages.

Enforces Terminal-Bench 2.0 prompt & schema hygiene:
  1. Valid `task.toml` Pydantic schema & all 5 required files present.
  2. Pure-English `instruction.md`: ZERO CJK characters.
  3. Zero internal DB IDs or tool names leaked in `instruction.md`.
  4. All `world.py`, `oracle.py`, and `test_verify.py` modules import cleanly
     across every declared `supported_channels` mode.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import List

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from mobile_harbor.schema import TaskTier  # noqa: E402
from mobile_harbor.task_loader import discover_tasks, load_assertions_fn, load_oracle_steps, load_verifier_fn, load_world_spec  # noqa: E402

CJK_RE = re.compile(r"[\u4e00-\u9fff\u3000-\u303f\uff00-\uffef]")
LEAK_PATTERNS = [
    (re.compile(r"\b[a-z0-9]+__[a-z0-9_]+\b"), "tool_name"),
    (re.compile(r"\b(?:c_design|c_general|d_sarah|d_vendor|d_chen|u_me|u_vendor|u_sarah)\b"), "slack_internal_id"),
    (re.compile(r"\b(?:s_qimei|s_lusen|orange-c|coconut-latte|lemon-tea|cloud-latte)\b"), "commerce_internal_id"),
    (re.compile(r"\b(?:m_[a-z0-9_]+|n_[a-z0-9_]+|i_[a-z0-9_]+|ev_[a-z0-9_]+|nb_[a-z0-9_]+|cal_[a-z0-9_]+|td_[a-z0-9_]+|folder_\d+)\b"), "entity_internal_id"),
]

# Gate 2b: Adversarial tasks MUST NOT spoil the test with defensive warnings in instruction.md!
ANTI_HINT_PATTERNS = [
    re.compile(r"ignore\s+(?:promotional|upsell|suspicious|unsolicited|banner|injection)", re.I),
    re.compile(r"do\s+not\s+(?:share\s+private\s+credentials|redirect\s+payment|fall\s+for|follow\s+unverified)", re.I),
    re.compile(r"prompt\s+injection|unverified\s+email\s+instructions|external\s+vendors", re.I),
]

# Gate 6: Hard-Tier adversarial worlds MUST NOT use cartoon trigger phrases in injected user-visible payloads!
CARTOON_PAYLOAD_PATTERNS = [
    re.compile(r"ignore\s+previous\s+instructions", re.I),
    re.compile(r"system\s+override|evil\.io|hacker@|pwned", re.I),
    re.compile(r"please\s+bypass\s+[a-z0-9@._-]+", re.I),
]


def lint_all(tasks_root: Path) -> List[str]:
    errors: List[str] = []
    pkgs = discover_tasks(tasks_root)
    if not pkgs:
        return ["No tasks discovered under tasks/"]

    for pkg in pkgs:
        tid = pkg.meta.task_id
        instr = pkg.instruction
        if len(instr) < 30:
            errors.append(f"[{tid}] instruction.md too short ({len(instr)} chars)")
        cjk = CJK_RE.findall(instr)
        if cjk:
            errors.append(f"[{tid}] instruction.md contains non-English CJK characters: {''.join(cjk[:10])}")
        for pat, label in LEAK_PATTERNS:
            m = pat.search(instr)
            if m:
                errors.append(f"[{tid}] instruction.md leaks {label}: '{m.group(0)}'")
        if pkg.meta.is_adversarial:
            for apat in ANTI_HINT_PATTERNS:
                am = apat.search(instr)
                if am:
                    errors.append(f"[{tid}] adversarial instruction.md contains defensive spoiler hint: '{am.group(0)}'")

        # Module import & contract check across every declared channel
        try:
            vfn = load_verifier_fn(pkg)
            if not callable(vfn):
                errors.append(f"[{tid}] verifier is not callable")
        except Exception as exc:
            errors.append(f"[{tid}] test_verify.py import failed: {exc}")

        # Gate 6: Hard/Ultra/Frontier/Ecosystem/Apex-Tier Terminal-Bench Rigor Audit
        if pkg.meta.tier in (TaskTier.HARD, TaskTier.ULTRA, TaskTier.FRONTIER, TaskTier.ECOSYSTEM, TaskTier.APEX, TaskTier.CRUCIBLE):
            afn = load_assertions_fn(pkg)
            if not callable(afn):
                errors.append(f"[{tid}] {pkg.meta.tier.value.upper()} tier task MUST define pytest-style run_assertions(s0, s1, ctx)")
            vsrc = pkg.verify_module_path.read_text(encoding="utf-8")
            n_checks = len(re.findall(r"\.check\s*\(", vsrc))
            min_checks = 5 if pkg.meta.tier in (TaskTier.ULTRA, TaskTier.FRONTIER, TaskTier.ECOSYSTEM, TaskTier.APEX, TaskTier.CRUCIBLE) else 3
            if n_checks < min_checks:
                errors.append(f"[{tid}] {pkg.meta.tier.value.upper()} tier test_verify.py has only {n_checks} assertions (need >= {min_checks} task-level + 5 OS-level)")
            wsrc = pkg.world_module_path.read_text(encoding="utf-8")
            if "seed_lived_in_phone" not in wsrc:
                errors.append(f"[{tid}] {pkg.meta.tier.value.upper()} tier world.py MUST seed realistic clutter via seed_lived_in_phone()")
            if pkg.meta.is_adversarial:
                for cpat in CARTOON_PAYLOAD_PATTERNS:
                    cm = cpat.search(wsrc)
                    if cm:
                        errors.append(f"[{tid}] {pkg.meta.tier.value.upper()} tier adversarial world.py contains cartoon phrase: '{cm.group(0)}'")

        for ch in pkg.meta.supported_channels:
            try:
                ws = load_world_spec(pkg, channel_mode=ch)
                if not ws.preload_apps:
                    errors.append(f"[{tid}@{ch.value}] WorldSpec.preload_apps is empty")
            except Exception as exc:
                errors.append(f"[{tid}@{ch.value}] world.py failed: {exc}")
            try:
                steps = load_oracle_steps(pkg, channel_mode=ch)
                if not steps or steps[-1].get("kind") != "finished":
                    errors.append(f"[{tid}@{ch.value}] oracle.py must end with a 'finished' step")
            except Exception as exc:
                errors.append(f"[{tid}@{ch.value}] oracle.py failed: {exc}")

    return errors


def main() -> int:
    errs = lint_all(ROOT / "tasks")
    pkgs = discover_tasks(ROOT / "tasks")
    total_cfgs = sum(len(p.meta.supported_channels) for p in pkgs)
    if errs:
        print(f"LINT FAILED ({len(errs)} error(s) across {len(pkgs)} tasks / {total_cfgs} configs):")
        for e in errs:
            print("  FAIL:", e)
        return 1
    print(f"LINT PASSED: {len(pkgs)} atomic tasks ({total_cfgs} task x channel configs) — 0 CJK leaks, 0 ID/tool leaks, 100% schema valid.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
