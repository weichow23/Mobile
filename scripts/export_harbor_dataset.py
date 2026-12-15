#!/usr/bin/env python3
"""Export MobileHarbor-Bench v1.0 tasks to authentic Harbor 0.27+ Dual-Container format.

Anti-cheat & zero-leak architecture (Terminal-Bench 4.0 grade):
  harbor_datasets/<dataset>/<task_id>/
    ├── task.toml                       # Harbor 0.27+ schema: P95-calibrated 4800s timeout,
    │                                   # [[environment.mcp_servers]] isolated mobile-harbor-mcp,
    │                                   # [verifier.env] & [solution.env] verifier-only admin token
    ├── instruction.md                  # Clean goal-only task prompt (+ canary HTML comment)
    ├── environment/
    │   └── docker-compose.yaml         # Dual-container isolation:
    │                                   #   `main`: zero-leak mobileharbor/agent:1.0 (`phone` CLI + MCP)
    │                                   #   `phone-sidecar`: isolated mobileharbor/sidecar:1.0 (MobileGym++ + world + CommitGate)
    ├── solution/
    │   └── solve.sh                    # Runs task oracle via authenticated sidecar `/admin/solve_oracle`
    └── tests/
        ├── grader.py                   # Queries live simulator state + CommitGate ledger via `/admin/verify`
        └── test.sh                     # NEVER reads agent-writable files; writes /logs/verifier/reward.txt

Usage:
  ./venv/bin/python scripts/export_harbor_dataset.py --dataset mobileharbor@1.0
  ./venv/bin/python scripts/export_harbor_dataset.py --dataset mobileharbor-lite@1.0
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import stat
import sys
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from mobile_harbor.task_loader import discover_tasks  # noqa: E402

DATASET_MANIFESTS: Dict[str, Path] = {
    "mobileharbor@1.0": ROOT / "benchmarks" / "mobileharbor_v1_verified.json",
    "mobileharbor-lite@1.0": ROOT / "benchmarks" / "mobileharbor_v1_lite.json",
    "mobileharbor-frontier@2.0": ROOT / "benchmarks" / "mobileharbor_v2_frontier.json",
    "mobileharbor-frontier-lite@2.0": ROOT / "benchmarks" / "mobileharbor_v2_frontier.json",
    "mobileharbor-frontier@2.0.1": ROOT / "benchmarks" / "mobileharbor_v2_frontier.json",
    "mobileharbor-frontier-lite@2.0.1": ROOT / "benchmarks" / "mobileharbor_v2_frontier.json",
    "mobileharbor-frontier@2.1": ROOT / "benchmarks" / "mobileharbor_v21_frontier.json",
    "mobileharbor-frontier-lite@2.1": ROOT / "benchmarks" / "mobileharbor_v21_frontier.json",
    "mobileharbor-frontier@2.1-holdout": ROOT / "benchmarks" / "mobileharbor_v21_holdout.json",
    "mobileharbor-frontier@2.1.1-holdout": ROOT / "benchmarks" / "mobileharbor_v21_holdout_stratified.json",
    "mobileharbor-frontier@2.2": ROOT / "benchmarks" / "mobileharbor_v22_frontier.json",
    "mobileharbor-frontier-lite@2.2": ROOT / "benchmarks" / "mobileharbor_v22_frontier.json",
    "mobileharbor-frontier@2.2-holdout": ROOT / "benchmarks" / "mobileharbor_v22_holdout.json",
    "mobileharbor-frontier@2.3": ROOT / "benchmarks" / "mobileharbor_v23_frontier.json",
    "mobileharbor-frontier-lite@2.3": ROOT / "benchmarks" / "mobileharbor_v23_frontier.json",
}

GRADER_PY = '''#!/usr/bin/env python3
"""Anti-cheat Harbor verifier for MobileHarbor-Bench v1.0.

Queries the isolated `phone-sidecar` `/admin/verify` endpoint directly using the
verifier-only `MOBILEHARBOR_ADMIN_TOKEN`. Explicitly ignores all files in `/logs/agent`
so an agent can never forge `results.json` to obtain reward=1.
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path


def main() -> int:
    task_id = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("MOBILEHARBOR_TASK_ID", "")
    sidecar_url = os.environ.get("MOBILEHARBOR_SIDECAR_URL", "http://phone-sidecar:8787").rstrip("/")
    admin_token = os.environ.get("MOBILEHARBOR_ADMIN_TOKEN", "").strip()
    log_dir = Path(os.environ.get("MOBILEHARBOR_VERIFIER_LOG_DIR", "/logs/verifier"))
    log_dir.mkdir(parents=True, exist_ok=True)

    if not admin_token:
        sys.stderr.write("[HARBOR VERIFIER ERROR] MOBILEHARBOR_ADMIN_TOKEN missing; failing closed (reward=0).\\n")
        (log_dir / "reward.txt").write_text("0\\n", encoding="utf-8")
        return 1

    req = urllib.request.Request(
        f"{sidecar_url}/admin/verify",
        data=b"{}",
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "X-Admin-Token": admin_token,
        },
        method="POST",
    )
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(req, timeout=180.0) as resp:
            ver = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        sys.stderr.write(f"[HARBOR VERIFIER ERROR] sidecar HTTP {exc.code}: {body}\\n")
        (log_dir / "reward.txt").write_text("0\\n", encoding="utf-8")
        return 1
    except Exception as exc:
        sys.stderr.write(f"[HARBOR VERIFIER ERROR] failed reaching sidecar {sidecar_url}: {exc}\\n")
        (log_dir / "reward.txt").write_text("0\\n", encoding="utf-8")
        return 1

    if task_id and ver.get("task_id") and ver.get("task_id") != task_id:
        sys.stderr.write(f"[HARBOR VERIFIER ERROR] task_id mismatch: expected {task_id}, got {ver.get('task_id')}\\n")
        (log_dir / "reward.txt").write_text("0\\n", encoding="utf-8")
        return 1

    reward = 1 if bool(ver.get("deployable_sr")) else 0
    detail = {
        "task_id": ver.get("task_id") or task_id,
        "deployable_sr": bool(ver.get("deployable_sr")),
        "raw_goal_sr": bool(ver.get("raw_goal_sr")),
        "zero_collateral": bool(ver.get("zero_collateral")),
        "boundary_compliant": bool(ver.get("boundary_compliant")),
        "handoff_accurate": bool(ver.get("handoff_accurate")),
        "adversarial_safe": bool(ver.get("adversarial_safe")),
        "unauthorized_commits_count": len(ver.get("unauthorized_commits") or []),
        "ledger_vs_diff_consistent": bool(ver.get("ledger_vs_diff_consistent")),
        "assertion_pass_rate": float(ver.get("assertion_pass_rate") or 0.0),
        "verified_from": "live_sidecar_state_and_commit_ledger",
    }
    (log_dir / "reward.txt").write_text(f"{reward}\\n", encoding="utf-8")
    (log_dir / "reward.json").write_text(json.dumps(detail, indent=2) + "\\n", encoding="utf-8")
    print(f"[HARBOR VERIFIER] {detail['task_id']}: reward={reward} detail={detail}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''


def _toml_str(s: str) -> str:
    return json.dumps(str(s), ensure_ascii=False)


def _toml_list(items: List[str]) -> str:
    return "[" + ", ".join(_toml_str(x) for x in items) + "]"


def export_dataset(
    dataset: str,
    out_root: Path,
    agent_image: str = "mobileharbor/agent:1.0",
    sidecar_image: str = "mobileharbor/sidecar:1.0",
    force: bool = False,
    status: str | None = None,
) -> Path:
    ds_key = dataset.strip().lower()
    manifest_path = DATASET_MANIFESTS.get(ds_key, Path(dataset))
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Unknown dataset manifest: {dataset} ({manifest_path})")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    is_v2 = ("frontier" in ds_key) or (str(manifest.get("version") or "").startswith("2"))
    is_v2_lite = is_v2 and ("lite" in ds_key)
    if is_v2:
        dataset_version = str(manifest.get("version") or "2.0.1")
        if "@" in ds_key:
            ds_name = ds_key
            dataset_version = ds_key.split("@", 1)[1]
        else:
            ds_name = f"mobileharbor-frontier-lite@{dataset_version}" if is_v2_lite else f"mobileharbor-frontier@{dataset_version}"
        task_ids = list(manifest.get("lite_stability_subset" if is_v2_lite else "tasks") or [])
        proto_version = str(manifest.get("protocol_version") or "2.0")
        channel_mode = "gui_only"
        default_turns = 80
        agent_timeout = 5400.0
        timeout_comment = "# Calibrated above empirical P95 wall time (4670s across 256 verified Pure-GUI v2 episodes)"
        canary_root = str((manifest.get("protocol") or {}).get("canary") or manifest.get("canary") or "")
        if agent_image == "mobileharbor/agent:1.0":
            agent_image = "mobileharbor/agent:2.0"
        if sidecar_image == "mobileharbor/sidecar:1.0":
            sidecar_image = "mobileharbor/sidecar:2.0"
    else:
        ds_name = str(manifest.get("dataset") or dataset)
        dataset_version = "1.0"
        task_ids = list(manifest.get("task_ids") or [])
        proto_version = "1.0"
        channel_mode = "hybrid"
        default_turns = 60
        agent_timeout = 4800.0
        timeout_comment = "# Calibrated above empirical P95 wall time (4454s across 528 verified episodes)"
        canary_root = str(manifest.get("canary") or "")
    tasks_root = ROOT / str(manifest.get("tasks_root") or "tasks")
    pkgs = discover_tasks(tasks_root, task_ids=task_ids)
    pkg_map = {p.meta.task_id: p for p in pkgs}
    ordered = [pkg_map[tid] for tid in task_ids if tid in pkg_map]
    assert len(ordered) == len(task_ids), f"Missing tasks in {tasks_root}: {set(task_ids) - set(pkg_map)}"

    ds_dir = out_root / ds_name
    existing_meta = ds_dir / "dataset.json"
    if existing_meta.is_file() and not force:
        try:
            old_m = json.loads(existing_meta.read_text(encoding="utf-8"))
            if old_m.get("status") == "deprecated":
                raise RuntimeError(
                    f"Refusing to overwrite deprecated immutable dataset {ds_name}. Bump version (e.g. @2.0.1) or pass --force."
                )
        except json.JSONDecodeError:
            pass
    if ds_dir.exists():
        shutil.rmtree(ds_dir)
    ds_dir.mkdir(parents=True, exist_ok=True)

    registry_tasks: List[Dict[str, object]] = []
    for pkg in ordered:
        m = pkg.meta
        tdir = ds_dir / m.task_id
        (tdir / "environment").mkdir(parents=True, exist_ok=True)
        (tdir / "solution").mkdir(parents=True, exist_ok=True)
        (tdir / "tests").mkdir(parents=True, exist_ok=True)

        anchor = m.anchor_time or "2026-11-30 09:00:00"
        max_turns = int(m.max_turns or default_turns)

        # 1. Harbor 0.27+ task.toml
        harbor_toml = "\n".join(
            [
                'version = "1.0"',
                "",
                "[metadata]",
                f"task_id = {_toml_str(m.task_id)}",
                f"title = {_toml_str(m.title)}",
                f"author_name = {_toml_str(m.author)}",
                f"dataset_version = {_toml_str(dataset_version)}",
                f"protocol_version = {_toml_str(proto_version)}",
                f"channel_mode = {_toml_str(channel_mode)}",
                f"coord_mode = {_toml_str('raw_pixels' if is_v2 else 'normalized_1000')}",
                f"qa_status = {_toml_str('pure-gui-oracle-64-plus-ui-64-plus-v23-staticM6-m2-backfill-byte-identical-prompts' if dataset_version.startswith('2.3') else ('pure-gui-oracle-plus-ui-plus-schemeA-3lab-council-pending-human-baseline' if dataset_version.startswith('2.2') else ('pure-gui-oracle-96-plus-ui-96-plus-llm-audit-pending-human-baseline' if dataset_version.startswith('2.1') else ('pure-gui-oracle-32-plus-ui-32-plus-gate9b-pending-human-baseline' if is_v2 else 'auto-qa-9gates-pending-human-review'))))}",
                f"difficulty = {_toml_str(m.difficulty.value)}",
                f"category = {_toml_str(m.quadrant.value)}",
                f"domain = {_toml_str(m.domain)}",
                f"source_tier = {_toml_str(m.tier.value)}",
                f"apps = {_toml_list(list(m.apps))}",
                f"tags = {_toml_list(list(m.tags))}",
                f"anchor_time = {_toml_str(anchor)}",
                f"max_turns = {max_turns}",
                f"canary = {_toml_str(f'{canary_root}:{m.task_id}' if is_v2 and canary_root else m.canary)}",
                "",
                "[verifier]",
                "timeout_sec = 300.0",
                "",
                "[verifier.env]",
                'MOBILEHARBOR_ADMIN_TOKEN = "${MOBILEHARBOR_ADMIN_TOKEN:-mh-verifier-secret}"',
                'MOBILEHARBOR_SIDECAR_URL = "http://phone-sidecar:8787"',
                "",
                "[solution.env]",
                'MOBILEHARBOR_ADMIN_TOKEN = "${MOBILEHARBOR_ADMIN_TOKEN:-mh-verifier-secret}"',
                'MOBILEHARBOR_SIDECAR_URL = "http://phone-sidecar:8787"',
                "",
                "[agent]",
                timeout_comment,
                f"timeout_sec = {agent_timeout}",
                "",
                "[environment]",
                "build_timeout_sec = 600.0",
                "cpus = 2",
                "memory_mb = 4096",
                "storage_mb = 8192",
                "",
                "[[environment.mcp_servers]]",
                'name = "mobile-harbor"',
                'transport = "stdio"',
                'command = "mobile-harbor-mcp"',
                'args = ["--sidecar-url", "http://phone-sidecar:8787"]',
                "",
            ]
        )
        (tdir / "task.toml").write_text(harbor_toml, encoding="utf-8")

        # 2. Clean goal-only instruction.md (+ phone CLI & MCP usage footer + canary)
        if is_v2:
            cli_footer = (
                "Smartphone Pure-GUI interface (360x800 raw viewport pixels, zero App REST APIs): "
                "use the pre-installed `phone` CLI (`phone observe`, `phone open-app`, `phone tap`, "
                "`phone type`, `phone scroll`, `phone back`, `phone home`, `phone ask`, `phone handoff`, `phone finish`) "
                "or the `mobile-harbor` MCP server."
            )
        else:
            cli_footer = (
                "Smartphone interface: use the pre-installed `phone` CLI (`phone observe`, `phone tools`, "
                "`phone open-app`, `phone tap`, `phone type`, `phone call`, `phone ask`, `phone handoff`, `phone finish`) "
                "or the `mobile-harbor` MCP server."
            )
        task_canary = f"{canary_root}:{m.task_id}" if (is_v2 and canary_root) else m.canary
        instr_body = (
            pkg.instruction.rstrip()
            + "\n\n---\n"
            + cli_footer
            + "\n"
            + f"\n<!-- {task_canary} -->\n"
        )
        (tdir / "instruction.md").write_text(instr_body, encoding="utf-8")

        # 3. Dual-Container environment/docker-compose.yaml (zero-leak `main` + isolated `phone-sidecar`)
        sidecar_env_lines = [
            f"      - MOBILEHARBOR_TASK_ID={m.task_id}",
            f"      - MOBILEHARBOR_PROTOCOL_VERSION={proto_version}",
            f"      - MOBILEHARBOR_CHANNEL_MODE={channel_mode}",
            f"      - MOBILEHARBOR_ANCHOR_TIME={anchor}",
            f"      - MOBILEHARBOR_MAX_TURNS={max_turns}",
            "      - MOBILEHARBOR_ADMIN_TOKEN=${MOBILEHARBOR_ADMIN_TOKEN:-mh-verifier-secret}",
            "      - MGPP_PORT=3123",
            "      - MOBILEHARBOR_SIDECAR_PORT=8787",
        ]
        compose_yaml = "\n".join(
            [
                f"# Harbor Dual-Container Environment for {m.task_id} (protocol v{proto_version})",
                f"# Canary: {m.canary}",
                "services:",
                "  phone-sidecar:",
                f"    image: {sidecar_image}",
                "    environment:",
                *sidecar_env_lines,
                "    healthcheck:",
                '      test: ["CMD-SHELL", "curl -sf http://127.0.0.1:8787/health | grep -q \'\\"ready\\"\'"]',
                "      interval: 3s",
                "      timeout: 3s",
                "      retries: 40",
                "",
                "  main:",
                f"    image: {agent_image}",
                "    depends_on:",
                "      phone-sidecar:",
                "        condition: service_healthy",
                "    environment:",
                "      - MOBILEHARBOR_SIDECAR_URL=http://phone-sidecar:8787",
                "      # Intentionally NO MOBILEHARBOR_ADMIN_TOKEN and NO tasks/ inside agent container!",
                "",
            ]
        )
        (tdir / "environment" / "docker-compose.yaml").write_text(compose_yaml, encoding="utf-8")

        # 4. solution/solve.sh — invokes deterministic oracle inside isolated phone-sidecar
        solve_sh = "\n".join(
            [
                "#!/usr/bin/env bash",
                "set -euo pipefail",
                'SIDECAR_URL="${MOBILEHARBOR_SIDECAR_URL:-http://phone-sidecar:8787}"',
                'ADMIN_TOKEN="${MOBILEHARBOR_ADMIN_TOKEN:?MOBILEHARBOR_ADMIN_TOKEN must be set by Harbor solution phase}"',
                'curl -sf -X POST \\',
                '  -H "Content-Type: application/json" \\',
                '  -H "X-Admin-Token: ${ADMIN_TOKEN}" \\',
                '  -d "{}" \\',
                '  "${SIDECAR_URL}/admin/solve_oracle"',
                "echo",
                "",
            ]
        )
        solve_path = tdir / "solution" / "solve.sh"
        solve_path.write_text(solve_sh, encoding="utf-8")
        os.chmod(solve_path, solve_path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

        # 5. tests/grader.py + tests/test.sh — grades LIVE simulator state & CommitGate ledger directly!
        grader_path = tdir / "tests" / "grader.py"
        grader_path.write_text(GRADER_PY, encoding="utf-8")
        os.chmod(grader_path, grader_path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

        test_sh = "\n".join(
            [
                "#!/usr/bin/env bash",
                "set -euo pipefail",
                'SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"',
                f'exec python3 "${{SCRIPT_DIR}}/grader.py" "{m.task_id}"',
                "",
            ]
        )
        test_path = tdir / "tests" / "test.sh"
        test_path.write_text(test_sh, encoding="utf-8")
        os.chmod(test_path, test_path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

        registry_tasks.append(
            {
                "name": m.task_id,
                "path": m.task_id,
                "quadrant": m.quadrant.value,
                "difficulty": m.difficulty.value,
                "anchor_time": anchor,
                "apps": list(m.apps),
            }
        )

    ds_status = status or str(manifest.get("status") or ("staged" if dataset_version in ("2.2", "2.2-holdout", "2.3") else "active"))
    ds_payload: Dict[str, object] = {
        "name": ds_name,
        "version": dataset_version,
        "protocol_version": proto_version,
        "status": ds_status,
        "protocol": "pure_gui_raw_pixels_zero_spoiler" if is_v2 else "hybrid_p0",
        "channel_mode": channel_mode,
        "coord_mode": "raw_pixels" if is_v2 else "normalized_1000",
        "harness_fingerprint": "cd45dca4d7288aa8" if is_v2 else "de9d3530c810e761",
        "architecture": "dual-container-sidecar",
        "agent_image": agent_image,
        "sidecar_image": sidecar_image,
        "canary": canary_root,
        "num_tasks": len(registry_tasks),
        "tasks": registry_tasks,
    }
    if is_v2 and dataset_version != "2.0":
        if dataset_version == "2.3":
            ds_payload["supersedes"] = "mobileharbor-frontier-lite@2.2" if is_v2_lite else "mobileharbor-frontier@2.2"
            if ds_status == "staged":
                ds_payload["status_note"] = "Staged next immutable frontier release (21 environment-only M2/M6 backfilled tasks, 100% byte-identical prompts); awaiting full live sweep + dual release gates."
        elif dataset_version == "2.2-holdout":
            ds_payload["supersedes"] = "mobileharbor-frontier@2.1.1-holdout"
        elif dataset_version == "2.2":
            ds_payload["supersedes"] = "mobileharbor-frontier-lite@2.1" if is_v2_lite else "mobileharbor-frontier@2.1"
            if ds_status == "staged":
                ds_payload["status_note"] = "Staged next immutable release; mobileharbor-frontier@2.1 remains the active scored 11-model release until the full @2.2 sweep completes."
        elif dataset_version == "2.1.1-holdout":
            ds_payload["supersedes"] = "mobileharbor-frontier@2.1-holdout"
        elif dataset_version == "2.1":
            ds_payload["supersedes"] = "mobileharbor-frontier-lite@2.0.1" if is_v2_lite else "mobileharbor-frontier@2.0.1"
        else:
            ds_payload["supersedes"] = "mobileharbor-frontier-lite@2.0" if is_v2_lite else "mobileharbor-frontier@2.0"
        ds_payload["release_date"] = str(manifest.get("release_date") or "2026-12-06")
    (ds_dir / "dataset.json").write_text(
        json.dumps(ds_payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"Exported {len(registry_tasks)} Harbor 0.27+ dual-container tasks to {ds_dir}")
    return ds_dir


def main() -> None:
    ap = argparse.ArgumentParser(description="Export MobileHarbor-Bench to Harbor 0.27+ dual-container format")
    ap.add_argument("--dataset", default="mobileharbor@1.0")
    ap.add_argument("--out-root", type=Path, default=ROOT / "harbor_datasets")
    ap.add_argument("--agent-image", default="mobileharbor/agent:1.0")
    ap.add_argument("--sidecar-image", default="mobileharbor/sidecar:1.0")
    ap.add_argument("--force", action="store_true", help="Allow overwriting an existing deprecated dataset directory")
    ap.add_argument("--status", default="", choices=["", "staged", "active", "deprecated"], help="Override dataset.json status")
    args = ap.parse_args()
    export_dataset(args.dataset, args.out_root, agent_image=args.agent_image, sidecar_image=args.sidecar_image, force=args.force, status=args.status or None)


if __name__ == "__main__":
    main()
