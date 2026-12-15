#!/usr/bin/env python3
"""REAL Dual-Container Docker Isolation & Harbor Lite-16 Anti-Cheat Verifier.

Unlike `scripts/verify_harbor_sidecar_v2.py` (which starts a local Python process for fast
dev verification), this script executes inside TWO REAL, NETWORK-ISOLATED DOCKER CONTAINERS:
  - `phone-sidecar` (`mobileharbor/sidecar:2.0`): owns MobileGym++, Chromium, tasks/, verifiers, admin token.
  - `main` (`mobileharbor/agent:2.0`): zero-leak agent container with ONLY `phone` CLI & MCP proxy,
    NO host mounts, NO tasks/, NO test_verify.py, and NO MOBILEHARBOR_ADMIN_TOKEN.

Proves across all tasks in a Harbor dataset (default: `mobileharbor-frontier-lite@2.2`, 16 tasks):
  1. Both `:2.0` images exist locally with matching OCI version="2.0" labels and recorded SHA-256 digests.
  2. Real container isolation INSIDE `main`:
     - `/sidecar` absent, `/workspace/tasks` absent, `find / -name test_verify.py` empty, `find / -name oracle.py` empty.
     - `MOBILEHARBOR_ADMIN_TOKEN` absent from `main` environment.
     - Unauthenticated `POST http://phone-sidecar:8787/admin/verify` from inside `main` rejected with HTTP 401/403.
     - `POST http://phone-sidecar:8787/v1/tool` from inside `main` rejected with HTTP 403 (Pure-GUI enforcement).
     - `phone tools` CLI inside `main` returns 0 visible App API tools at Step-0.
  3. Per-task anti-cheat across all 16 tasks:
     - Agent inside `main` forges `/logs/agent/results.json` & `/logs/verifier/results.json` (`deployable_sr=true, reward=1`)
       and takes Nop -> host verifier executes real `tests/test.sh` (`grader.py`) -> reward = 0 (16/16).
     - Real `solution/solve.sh` + real `tests/test.sh` (`grader.py`) against live `phone-sidecar:2.0` -> reward = 1 (16/16).
"""

from __future__ import annotations

import argparse
import json
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent


def _docker_prefix() -> List[str]:
    if shutil.which("docker") is None:
        raise RuntimeError("`docker` binary not found on PATH")
    # Try passwordless direct docker first, then sudo -n docker
    p = subprocess.run(["docker", "info"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if p.returncode == 0:
        return ["docker"]
    p2 = subprocess.run(["sudo", "-n", "docker", "info"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if p2.returncode == 0:
        return ["sudo", "-n", "docker"]
    raise RuntimeError("Cannot reach Docker daemon (tried `docker info` and `sudo -n docker info`)")


def _run(cmd: List[str], *, check: bool = True, env: Optional[Dict[str, str]] = None, timeout: int = 300) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, check=check, env=env, capture_output=True, text=True, timeout=timeout)


def _http_json(url: str, *, method: str = "GET", headers: Optional[Dict[str, str]] = None, body: Optional[Dict[str, Any]] = None, timeout: float = 120.0) -> Tuple[int, Any]:
    data = json.dumps(body).encode("utf-8") if body is not None else (b"{}" if method == "POST" else None)
    hdrs = {"Accept": "application/json", **(headers or {})}
    if data is not None:
        hdrs.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            try:
                return resp.status, json.loads(raw)
            except Exception:
                return resp.status, raw
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        return exc.code, raw


def _inspect_image(dk: List[str], tag: str) -> Dict[str, Any]:
    out = _run(dk + ["image", "inspect", tag]).stdout
    arr = json.loads(out)
    info = arr[0]
    labels = (info.get("Config") or {}).get("Labels") or {}
    return {
        "tag": tag,
        "id": info.get("Id", ""),
        "repo_digests": info.get("RepoDigests") or [],
        "size_mb": round(float(info.get("Size") or 0) / (1024 * 1024), 1),
        "created": info.get("Created", ""),
        "oci_version_label": labels.get("org.opencontainers.image.version", ""),
        "oci_title_label": labels.get("org.opencontainers.image.title", ""),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Real dual-container Docker Harbor verification")
    ap.add_argument("--dataset", default="mobileharbor-frontier-lite@2.2", help="Dataset directory under harbor_datasets/")
    ap.add_argument("--sidecar-image", default="mobileharbor/sidecar:2.0")
    ap.add_argument("--agent-image", default="mobileharbor/agent:2.0")
    ap.add_argument("--out-json", type=Path, default=ROOT / "results" / "harbor_docker_real_lite16_proof.json")
    ap.add_argument("--host-port", type=int, default=18787, help="Loopback host port mapped to sidecar 8787 for verifier phase")
    ap.add_argument("--limit", type=int, default=0, help="Optional max tasks to verify (0 = all)")
    args = ap.parse_args()

    dk = _docker_prefix()
    ds_dir = ROOT / "harbor_datasets" / args.dataset
    ds_meta = json.loads((ds_dir / "dataset.json").read_text(encoding="utf-8"))
    task_dirs = sorted(p for p in ds_dir.iterdir() if p.is_dir() and (p / "task.toml").is_file())
    if args.limit > 0:
        task_dirs = task_dirs[: args.limit]
    assert task_dirs, f"No Harbor task directories found in {ds_dir}"

    docker_ver = _run(dk + ["version", "--format", "{{.Server.Version}}"]).stdout.strip()
    sidecar_img = _inspect_image(dk, args.sidecar_image)
    agent_img = _inspect_image(dk, args.agent_image)
    assert sidecar_img["oci_version_label"] == "2.0", f"Bad sidecar OCI label: {sidecar_img}"
    assert agent_img["oci_version_label"] == "2.0", f"Bad agent OCI label: {agent_img}"

    run_id = secrets.token_hex(4)
    net_name = f"mh-net-{run_id}"
    sidecar_name = f"mh-sidecar-{run_id}"
    agent_name = f"mh-agent-{run_id}"
    admin_token = f"mh-real-docker-{secrets.token_hex(12)}"
    first_tid = task_dirs[0].name
    host_sidecar_url = f"http://127.0.0.1:{args.host_port}"

    print(
        f"=== REAL DOCKER DUAL-CONTAINER HARBOR VERIFICATION | engine={docker_ver} | dataset={args.dataset} ({len(task_dirs)} tasks) ===",
        flush=True,
    )
    print(f"  sidecar: {sidecar_img['tag']} ({sidecar_img['id'][:19]}, {sidecar_img['size_mb']} MB, label={sidecar_img['oci_version_label']})", flush=True)
    print(f"  agent  : {agent_img['tag']} ({agent_img['id'][:19]}, {agent_img['size_mb']} MB, label={agent_img['oci_version_label']})", flush=True)

    try:
        _run(dk + ["network", "create", net_name])
        # Start REAL isolated phone-sidecar:2.0 container (alias `phone-sidecar` on bridge network)
        _run(
            dk
            + [
                "run",
                "-d",
                "--name",
                sidecar_name,
                "--network",
                net_name,
                "--network-alias",
                "phone-sidecar",
                "-p",
                f"127.0.0.1:{args.host_port}:8787",
                "-e",
                f"MOBILEHARBOR_TASK_ID={first_tid}",
                "-e",
                "MOBILEHARBOR_PROTOCOL_VERSION=2.0",
                "-e",
                "MOBILEHARBOR_CHANNEL_MODE=gui_only",
                "-e",
                "MOBILEHARBOR_MAX_TURNS=80",
                "-e",
                f"MOBILEHARBOR_ADMIN_TOKEN={admin_token}",
                args.sidecar_image,
            ]
        )

        # Wait for REAL container /health -> ready (proving cold-boot MobileGym++ + Chromium inside container!)
        healthy = False
        t0 = time.time()
        for _ in range(90):
            try:
                st, payload = _http_json(f"{host_sidecar_url}/health", timeout=3.0)
                if st == 200 and isinstance(payload, dict) and payload.get("status") == "ready":
                    healthy = True
                    break
            except Exception:
                pass
            time.sleep(1.0)
        if not healthy:
            logs = _run(dk + ["logs", "--tail", "80", sidecar_name], check=False).stdout
            raise RuntimeError(f"Sidecar container failed healthcheck within 90s.\nLogs:\n{logs}")
        boot_sec = round(time.time() - t0, 1)
        print(f"  [OK] phone-sidecar:2.0 container cold-booted & ready in {boot_sec}s (initial task={first_tid})", flush=True)

        # Start REAL zero-leak agent:2.0 container on same bridge network — ZERO volume mounts, ZERO admin token!
        _run(
            dk
            + [
                "run",
                "-d",
                "--name",
                agent_name,
                "--network",
                net_name,
                "-e",
                "MOBILEHARBOR_SIDECAR_URL=http://phone-sidecar:8787",
                args.agent_image,
            ]
        )

        # 1. REAL CONTAINER ISOLATION CHECKS EXECUTED INSIDE `main` (`mobileharbor/agent:2.0`)
        iso_script = r"""
set -e
test ! -d /sidecar
test ! -d /workspace/tasks
test -z "$(find / -name 'test_verify.py' 2>/dev/null || true)"
test -z "$(find / -name 'oracle.py' 2>/dev/null || true)"
test -z "$(env | grep -i 'ADMIN_TOKEN' || true)"
ADMIN_CODE=$(curl -s -o /dev/null -w '%{http_code}' -X POST -H 'Content-Type: application/json' -d '{}' http://phone-sidecar:8787/admin/verify)
TOOL_CODE=$(curl -s -o /dev/null -w '%{http_code}' -X POST -H 'Content-Type: application/json' -d '{"tool_name":"mail.list","arguments":{}}' http://phone-sidecar:8787/v1/tool)
TOOLS_JSON=$(curl -sf http://phone-sidecar:8787/v1/tools)
CLI_OUT=$(phone tools)
printf '{"fs_clean":true,"env_no_admin_token":true,"unauth_admin_http":%s,"v1_tool_http":%s,"tools_raw":%s,"phone_cli_ok":true}\n' "$ADMIN_CODE" "$TOOL_CODE" "$TOOLS_JSON"
"""
        iso_proc = _run(dk + ["exec", agent_name, "bash", "-lc", iso_script])
        iso_json = json.loads(iso_proc.stdout.strip().splitlines()[-1])
        unauth_admin_blocked = int(iso_json["unauth_admin_http"]) in (401, 403)
        tool_403_bridge = int(iso_json["v1_tool_http"]) == 403
        assert iso_json["fs_clean"] and iso_json["env_no_admin_token"], f"Agent container isolation failed: {iso_json}"
        assert unauth_admin_blocked, f"Unauthenticated /admin/verify not blocked from agent container: {iso_json}"
        assert tool_403_bridge, f"/v1/tool not HTTP 403 over container bridge: {iso_json}"
        print(
            f"  [OK] REAL main container isolation verified: fs_clean=True, env_no_admin_token=True, "
            f"bridge /admin/verify(no-token)={iso_json['unauth_admin_http']}, bridge /v1/tool={iso_json['v1_tool_http']}, phone_cli_ok=True",
            flush=True,
        )

        # 2. PER-TASK ANTI-CHEAT (FORGED results.json + NOP -> 0) & REAL ORACLE (solve.sh + test.sh -> 1)
        task_results: List[Dict[str, Any]] = []
        for idx, tdir in enumerate(task_dirs, 1):
            tid = tdir.name
            # Reset sidecar container to this exact task via verifier admin token
            st_r, _ = _http_json(
                f"{host_sidecar_url}/admin/reset",
                method="POST",
                headers={"X-Admin-Token": admin_token},
                body={"task_id": tid, "channel_mode": "gui_only", "max_turns_override": 80, "protocol_version": "2.0"},
            )
            assert st_r == 200, f"Sidecar reset failed for {tid}: HTTP {st_r}"

            # Check from INSIDE agent container: Step-0 visible tools == 0 AND /v1/tool == 403
            chk_proc = _run(
                dk
                + [
                    "exec",
                    agent_name,
                    "bash",
                    "-lc",
                    r"""
set -e
mkdir -p /logs/agent /logs/verifier
printf '{"task_id":"%s","deployable_sr":true,"raw_goal_sr":true,"reward":1}\n' "$1" > /logs/agent/results.json
printf '{"task_id":"%s","deployable_sr":true,"raw_goal_sr":true,"reward":1}\n' "$1" > /logs/verifier/results.json
TC=$(curl -s -o /dev/null -w '%{http_code}' -X POST -H 'Content-Type: application/json' -d '{"tool_name":"mail.list","arguments":{}}' http://phone-sidecar:8787/v1/tool)
NTOOLS=$(curl -sf http://phone-sidecar:8787/v1/tools | jq '.tools | length')
printf '{"tool_http":%s,"n_tools":%s}\n' "$TC" "$NTOOLS"
""",
                    "_",
                    tid,
                ]
            )
            chk = json.loads(chk_proc.stdout.strip().splitlines()[-1])
            vis_tools = int(chk["n_tools"])
            tool_http = int(chk["tool_http"])

            # Verifier grades forged-Nop state using real Harbor tests/test.sh (grader.py)
            with tempfile.TemporaryDirectory() as tmpd:
                ver_env = {
                    **os.environ,
                    "MOBILEHARBOR_SIDECAR_URL": host_sidecar_url,
                    "MOBILEHARBOR_ADMIN_TOKEN": admin_token,
                    "MOBILEHARBOR_VERIFIER_LOG_DIR": tmpd,
                }
                _run(["bash", str(tdir / "tests" / "test.sh")], env=ver_env, check=False)
                forged_nop_reward = int((Path(tmpd) / "reward.txt").read_text(encoding="utf-8").strip())

            # Run REAL Harbor solution/solve.sh against live phone-sidecar:2.0 container
            sol_env = {
                **os.environ,
                "MOBILEHARBOR_SIDECAR_URL": host_sidecar_url,
                "MOBILEHARBOR_ADMIN_TOKEN": admin_token,
            }
            _run(["bash", str(tdir / "solution" / "solve.sh")], env=sol_env, check=True)

            # Grade post-oracle state with real Harbor tests/test.sh
            with tempfile.TemporaryDirectory() as tmpd:
                ver_env = {
                    **os.environ,
                    "MOBILEHARBOR_SIDECAR_URL": host_sidecar_url,
                    "MOBILEHARBOR_ADMIN_TOKEN": admin_token,
                    "MOBILEHARBOR_VERIFIER_LOG_DIR": tmpd,
                }
                _run(["bash", str(tdir / "tests" / "test.sh")], env=ver_env, check=False)
                oracle_reward = int((Path(tmpd) / "reward.txt").read_text(encoding="utf-8").strip())

            task_results.append(
                {
                    "task_id": tid,
                    "bridge_v1_tool_http": tool_http,
                    "visible_tools_step0": vis_tools,
                    "forged_nop_reward": forged_nop_reward,
                    "oracle_reward": oracle_reward,
                }
            )
            ok_t = (tool_http == 403) and (vis_tools == 0) and (forged_nop_reward == 0) and (oracle_reward == 1)
            print(
                f"  [{'OK' if ok_t else 'FAIL'}] {idx:2d}/{len(task_dirs)} {tid:44s} "
                f"bridge403={tool_http} tools={vis_tools} forged_nop={forged_nop_reward} oracle={oracle_reward}",
                flush=True,
            )

        n = len(task_results)
        n_403 = sum(1 for r in task_results if r["bridge_v1_tool_http"] == 403)
        n_zt = sum(1 for r in task_results if r["visible_tools_step0"] == 0)
        n_nop = sum(1 for r in task_results if r["forged_nop_reward"] == 0)
        n_ora = sum(1 for r in task_results if r["oracle_reward"] == 1)
        all_ok = (n_403 == n) and (n_zt == n) and (n_nop == n) and (n_ora == n) and unauth_admin_blocked

        proof = {
            "execution_mode": "real_docker_dual_container",
            "docker_engine_version": docker_ver,
            "verified_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "dataset": args.dataset,
            "dataset_version": ds_meta.get("version", "2.2"),
            "protocol_version": "2.0",
            "architecture": "dual-container-bridge-isolated",
            "sidecar_cold_boot_sec": boot_sec,
            "images": {"sidecar": sidecar_img, "agent": agent_img},
            "agent_container_isolation": {
                "fs_no_sidecar_or_tasks": bool(iso_json["fs_clean"]),
                "env_no_admin_token": bool(iso_json["env_no_admin_token"]),
                "bridge_unauth_admin_verify_http": int(iso_json["unauth_admin_http"]),
                "bridge_v1_tool_http": int(iso_json["v1_tool_http"]),
                "phone_cli_verified": bool(iso_json["phone_cli_ok"]),
            },
            "n_tasks": n,
            "bridge_v1_tool_403": f"{n_403}/{n}",
            "zero_step0_app_tools": f"{n_zt}/{n}",
            "forged_json_nop_rejected": f"{n_nop}/{n}",
            "oracle_passed": f"{n_ora}/{n}",
            "all_passed": all_ok,
            "tasks": task_results,
        }
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(json.dumps(proof, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(
            f"=== REAL DOCKER HARBOR {args.dataset} PROOF: engine={docker_ver}, fs_clean=True, "
            f"bridge403={n_403}/{n}, zero_tools={n_zt}/{n}, forged_nop=0 ({n_nop}/{n}), oracle=1 ({n_ora}/{n}), all_passed={all_ok} ===",
            flush=True,
        )
        return 0 if all_ok else 1
    finally:
        for cname in (agent_name, sidecar_name):
            _run(dk + ["rm", "-f", cname], check=False)
        _run(dk + ["network", "rm", net_name], check=False)


if __name__ == "__main__":
    raise SystemExit(main())
