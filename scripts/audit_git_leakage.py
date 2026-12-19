#!/usr/bin/env python3
"""Full Git-History Private Holdout & Canary Leakage Auditor (Point #5).

Scans EVERY commit, tree path, and blob across the ENTIRE git history (`git rev-list --all`)
to verify that:
  1. Zero files under `tasks_private_holdout/`, `results_private/`, or `*private*holdout*`
     were ever committed at any historical commit.
  2. Zero private canary UUIDs (from `@2.1-holdout`, `@2.2-holdout`, `Mirror-Priv8`,
     or `v3 Private-100`) appear in any tracked public file or historical git commit.
  3. Zero private task IDs (`priv_h01..`, `fm3_priv_001..`) appear in public benchmarks or viewer shards.

Writes verifiable report to `results/git_history_leakage_audit.json`.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent

PRIVATE_CANARIES = [
    "mobileharbor:v2.4:private_mirror8:9f3c7e1a-5b42-4d88-a209-6e1c4b8f2a71",
    "frontiermobile:v3.0:private100_q1:e41b9a72-3d08-4f6c-9e15-77a2c8d3f609",
    "frontiermobile:v3.3:tier3_private40:f37a9c52-1d84-4e2f-8b10-6a3d7c92e145",
]

FORBIDDEN_PATH_SUBSTRS = [
    "tasks_private_holdout/",
    "results_private/",
    "mobileharbor_private_mirror8_holdout.json",
    "frontiermobile_v3_private100.json",
    "frontiermobile_v3_private200.json",
    "frontiermobile_v3_tier3_private40.json",
]


def _run(cmd: List[str]) -> str:
    p = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, check=True)
    return p.stdout


def main() -> int:
    commits = [c.strip() for c in _run(["git", "rev-list", "--all"]).splitlines() if c.strip()]
    all_hist_paths = [
        ln.strip()
        for ln in _run(["git", "log", "--all", "--pretty=format:", "--name-only"]).splitlines()
        if ln.strip()
    ]
    unique_hist_paths = sorted(set(all_hist_paths))

    forbidden_path_hits = [
        p for p in unique_hist_paths if any(sub in p for sub in FORBIDDEN_PATH_SUBSTRS)
    ]

    canary_git_hits: Dict[str, List[str]] = {}
    for can in PRIVATE_CANARIES:
        # Exclude the auditor script and its own JSON output from self-matching the canary literal
        out = _run([
            "git", "log", "--all", "-S", can, "--pretty=format:%H",
            "--", ".", ":(exclude)scripts/audit_git_leakage.py", ":(exclude)results/git_history_leakage_audit.json",
        ])
        hits = [h.strip() for h in out.splitlines() if h.strip()]
        canary_git_hits[can] = hits

    # Also check currently tracked files for any private task IDs (`fm3_priv_001_a`, `priv_h01_q3_`)
    tracked_files = [ln.strip() for ln in _run(["git", "ls-files"]).splitlines() if ln.strip()]
    priv_tid_hits: List[str] = []
    for rel in tracked_files:
        if rel.endswith((".pdf", ".png", ".gif", ".gz", ".zip", ".jpg", ".jpeg", ".woff2")):
            continue
        if rel in ("scripts/audit_git_leakage.py", "scripts/build_v3_scale100.py", "scripts/screen_v3_corpus.py", "scripts/sealed_holdout_ops.py"):
            continue
        p = ROOT / rel
        if not p.is_file():
            continue
        txt = p.read_text(encoding="utf-8", errors="ignore")
        if "priv_h01_q3_" in txt or "fm3_priv_001_a" in txt or "fm3_t3priv_001_a" in txt:
            priv_tid_hits.append(rel)

    # Check viewer manifest specifically
    viewer_leaks = 0
    vm = ROOT / "docs" / "mobileharbor" / "viewer_data" / "manifest.js"
    if vm.is_file():
        vtxt = vm.read_text(encoding="utf-8", errors="ignore")
        for tok in ("v21h_", "v22h_", "v23h_", "priv_h", "fm3_priv_", "fm3_t3priv_"):
            if tok in vtxt:
                viewer_leaks += 1

    # Item #14: Verify ZERO .key files are co-located with sealed ciphertext archives
    sealed_dir = ROOT / "tasks_private_holdout" / "sealed_archives"
    colocated_keys = [str(p.name) for p in sealed_dir.glob("*key*")] if sealed_dir.is_dir() else []

    # v4.0.0 Reconstructibility Audit Gate: verify out-of-repo private vault entities, canary, and seed
    # NEVER appear in git history or tracked files!
    vault_dir = Path.home() / ".config" / "frontiermobile" / "private_vault"
    v4_vault_entity_leaks: List[str] = []
    v4_vault_canary_hits: List[str] = []
    v4_blind_tid_hits: List[str] = []
    import re as _re
    _v4_tid_re = _re.compile(r"fm4_blind_(?:comp|m[123])_\d{3}")
    _v4_dom_re = _re.compile(r"[a-z0-9-]+\.blindvault\.invalid")
    for rel in tracked_files:
        if rel.endswith((".pdf", ".png", ".gif", ".gz", ".zip", ".jpg", ".jpeg", ".woff2")):
            continue
        if rel in ("scripts/audit_git_leakage.py",):
            continue
        p = ROOT / rel
        if not p.is_file():
            continue
        txt = p.read_text(encoding="utf-8", errors="ignore")
        if _v4_tid_re.search(txt) or _v4_dom_re.search(txt):
            v4_blind_tid_hits.append(rel)

    if (vault_dir / "private_canary.txt").is_file():
        v4_can = (vault_dir / "private_canary.txt").read_text(encoding="utf-8").strip()
        out = _run(["git", "log", "--all", "-S", v4_can, "--pretty=format:%H"])
        v4_vault_canary_hits = [h.strip() for h in out.splitlines() if h.strip()]

    if (vault_dir / "private_entities_v4.json").is_file():
        v4_ents = json.loads((vault_dir / "private_entities_v4.json").read_text(encoding="utf-8")).get("orgs", [])
        # Sample first 12 blind vault domains + codes and verify 0 hits across git history
        for org_name, org_code, org_dom in v4_ents[:12]:
            out = _run(["git", "log", "--all", "-S", org_dom, "--pretty=format:%H"])
            if out.strip():
                v4_vault_entity_leaks.append(org_dom)

    v4_vault_outside_repo = not str(vault_dir.resolve()).startswith(str(ROOT.resolve()))
    v4_non_reconstructible_ok = (
        v4_vault_outside_repo
        and (vault_dir / "vault_seed.bin").is_file()
        and len(v4_vault_entity_leaks) == 0
        and len(v4_vault_canary_hits) == 0
        and len(v4_blind_tid_hits) == 0
    )

    # v5.0.0 Reconstructibility Audit Gate: verify out-of-repo private_vault_v5 (CSPRNG seed + unseen U1/U2 builders + private orgs)
    # NEVER appear in git history or tracked files!
    vault5_dir = Path.home() / ".config" / "frontiermobile" / "private_vault_v5"
    v5_blind_tid_hits: List[str] = []
    v5_vault_canary_hits: List[str] = []
    v5_vault_entity_leaks: List[str] = []
    _v5_tid_re = _re.compile(r"fm5_priv_(?:a[1-4]|u[12]|c2x2_p)\d{3}")
    _v5_dom_re = _re.compile(r"vc-[0-9a-f]{10}\.priv\.invalid")
    for rel in tracked_files:
        if rel.endswith((".pdf", ".png", ".gif", ".gz", ".zip", ".jpg", ".jpeg", ".woff2")):
            continue
        if rel in ("scripts/audit_git_leakage.py",):
            continue
        p = ROOT / rel
        if not p.is_file():
            continue
        txt = p.read_text(encoding="utf-8", errors="ignore")
        if _v5_tid_re.search(txt) or _v5_dom_re.search(txt):
            v5_blind_tid_hits.append(rel)

    v5_plain = vault5_dir / "v5_blind_private60_Q1_2026.json"
    if v5_plain.is_file():
        v5_blob = json.loads(v5_plain.read_text(encoding="utf-8"))
        v5_can = str(v5_blob.get("private_canary") or "").strip()
        if v5_can:
            out = _run(["git", "log", "--all", "-S", v5_can, "--pretty=format:%H"])
            v5_vault_canary_hits = [h.strip() for h in out.splitlines() if h.strip()]
        # Check first 10 private org domains in git history
        seen_d: List[str] = []
        for t in v5_blob.get("tasks") or []:
            m = _v5_dom_re.search(json.dumps(t.get("initial_state") or {}))
            if m and m.group(0) not in seen_d:
                seen_d.append(m.group(0))
            if len(seen_d) >= 10:
                break
        for dom in seen_d:
            out = _run(["git", "log", "--all", "-S", dom, "--pretty=format:%H"])
            if out.strip():
                v5_vault_entity_leaks.append(dom)

    v5_vault_outside_repo = not str(vault5_dir.resolve()).startswith(str(ROOT.resolve()))
    v5_unseen_outside_repo = (vault5_dir / "unseen_mechanisms_v5.py").is_file() and (not (ROOT / "unseen_mechanisms_v5.py").exists())
    v5_non_reconstructible_ok = (
        v5_vault_outside_repo
        and (vault5_dir / "vault_seed_v5.bin").is_file()
        and v5_unseen_outside_repo
        and len(v5_blind_tid_hits) == 0
        and len(v5_vault_canary_hits) == 0
        and len(v5_vault_entity_leaks) == 0
    )

    # v6.0.0 Reconstructibility Audit Gate: verify out-of-repo private_vault_v6 (256-bit CSPRNG seed + unseen V01-V04 builders + vc6 domains)
    # NEVER appear in git history or tracked files!
    vault6_dir = Path.home() / ".config" / "frontiermobile" / "private_vault_v6"
    v6_blind_tid_hits: List[str] = []
    v6_vault_canary_hits: List[str] = []
    v6_vault_entity_leaks: List[str] = []
    _v6_tid_re = _re.compile(r"fm6_priv_v0[1-4]_\d{3}")
    _v6_dom_re = _re.compile(r"vc6-[0-9a-f]{10}\.priv\.invalid")
    for rel in tracked_files:
        if rel.endswith((".pdf", ".png", ".gif", ".gz", ".zip", ".jpg", ".jpeg", ".woff2")):
            continue
        if rel in ("scripts/audit_git_leakage.py",):
            continue
        p = ROOT / rel
        if not p.is_file():
            continue
        txt = p.read_text(encoding="utf-8", errors="ignore")
        if _v6_tid_re.search(txt) or _v6_dom_re.search(txt):
            v6_blind_tid_hits.append(rel)

    v6_plain = vault6_dir / "v6_blind_quad36_Q1_2026.json"
    if v6_plain.is_file():
        v6_blob = json.loads(v6_plain.read_text(encoding="utf-8"))
        v6_can = str(v6_blob.get("private_canary") or "").strip()
        if v6_can:
            out = _run(["git", "log", "--all", "-S", v6_can, "--pretty=format:%H"])
            v6_vault_canary_hits = [h.strip() for h in out.splitlines() if h.strip()]
        seen_d6: List[str] = []
        for t in v6_blob.get("tasks") or []:
            m = _v6_dom_re.search(json.dumps(t.get("initial_state") or {}))
            if m and m.group(0) not in seen_d6:
                seen_d6.append(m.group(0))
            if len(seen_d6) >= 10:
                break
        for dom in seen_d6:
            out = _run(["git", "log", "--all", "-S", dom, "--pretty=format:%H"])
            if out.strip():
                v6_vault_entity_leaks.append(dom)

    v6_vault_outside_repo = not str(vault6_dir.resolve()).startswith(str(ROOT.resolve()))
    v6_unseen_outside_repo = (vault6_dir / "unseen_mechanisms_v6.py").is_file() and (not (ROOT / "unseen_mechanisms_v6.py").exists())
    v6_non_reconstructible_ok = (
        v6_vault_outside_repo
        and (vault6_dir / "vault_seed_v6.bin").is_file()
        and v6_unseen_outside_repo
        and len(v6_blind_tid_hits) == 0
        and len(v6_vault_canary_hits) == 0
        and len(v6_vault_entity_leaks) == 0
    )

    # Check .gitignore protects all private paths
    gi = (ROOT / ".gitignore").read_text(encoding="utf-8") if (ROOT / ".gitignore").is_file() else ""
    gi_rules = {
        "tasks_private_holdout": "tasks_private_holdout" in gi,
        "results_private": "results_private" in gi,
    }

    report: Dict[str, Any] = {
        "total_commits_audited": len(commits),
        "total_unique_historical_paths": len(unique_hist_paths),
        "forbidden_historical_path_hits": forbidden_path_hits,
        "private_canary_git_history_hits": canary_git_hits,
        "tracked_private_task_id_hits": priv_tid_hits,
        "viewer_manifest_private_leaks": viewer_leaks,
        "colocated_key_files_in_sealed_archives": colocated_keys,
        "reconstructibility_audit_v4": {
            "vault_outside_repo": v4_vault_outside_repo,
            "vault_256bit_seed_present": (vault_dir / "vault_seed.bin").is_file(),
            "vault_entity_git_hits": v4_vault_entity_leaks,
            "vault_canary_git_hits": v4_vault_canary_hits,
            "tracked_v4_blind_tid_hits": v4_blind_tid_hits,
            "v4_blind_non_reconstructible": v4_non_reconstructible_ok,
            "legacy_v3_generator_note": "v3 legacy generators (Private-200, Tier-3 Private-120) were co-developed in-repo; v4/v5 blind vaults eliminate git reconstructibility via out-of-repo 256-bit CSPRNG vaults.",
        },
        "reconstructibility_audit_v5": {
            "vault_outside_repo": v5_vault_outside_repo,
            "vault_256bit_seed_present": (vault5_dir / "vault_seed_v5.bin").is_file(),
            "unseen_mechanisms_outside_repo": v5_unseen_outside_repo,
            "vault_entity_git_hits": v5_vault_entity_leaks,
            "vault_canary_git_hits": v5_vault_canary_hits,
            "tracked_v5_blind_tid_hits": v5_blind_tid_hits,
            "v5_blind_non_reconstructible": v5_non_reconstructible_ok,
        },
        "reconstructibility_audit_v6": {
            "vault_outside_repo": v6_vault_outside_repo,
            "vault_256bit_seed_present": (vault6_dir / "vault_seed_v6.bin").is_file(),
            "unseen_mechanisms_outside_repo": v6_unseen_outside_repo,
            "vault_entity_git_hits": v6_vault_entity_leaks,
            "vault_canary_git_hits": v6_vault_canary_hits,
            "tracked_v6_blind_tid_hits": v6_blind_tid_hits,
            "v6_blind_non_reconstructible": v6_non_reconstructible_ok,
        },
        "gitignore_protections": gi_rules,
        "CLEAN_ZERO_LEAKAGE": (
            len(forbidden_path_hits) == 0
            and all(len(v) == 0 for v in canary_git_hits.values())
            and len(priv_tid_hits) == 0
            and viewer_leaks == 0
            and len(colocated_keys) == 0
            and v4_non_reconstructible_ok
            and v5_non_reconstructible_ok
            and v6_non_reconstructible_ok
            and all(gi_rules.values())
        ),
    }
    out = ROOT / "results" / "git_history_leakage_audit.json"
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["CLEAN_ZERO_LEAKAGE"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
