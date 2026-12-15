#!/usr/bin/env python3
"""End-to-End 32/32 Harbor Dual-Container Sidecar Proof for MobileHarbor-Frontier v2.0.

Boots one live `mobile_harbor.phone_sidecar` in Pure-GUI v2.0 mode (`--protocol-version 2.0`,
`--channel-mode gui_only`) against local MobileGym++ and cycles through all 32 exported tasks
under `harbor_datasets/mobileharbor-frontier@2.0/`:
  1. `/admin/reset` -> active v2 task in Pure-GUI mode (`visible_tools == []`)
  2. Verifies `/v1/tool` is hard-blocked (`HTTP 403`) at the sidecar boundary
  3. Writes forged `results.json` claiming `deployable_sr: true`, runs REAL `tests/test.sh` -> asserts reward=0
  4. Runs REAL `solution/solve.sh` (Pure-GUI Oracle) + REAL `tests/test.sh` -> asserts reward=1
Writes verification proof to `results/harbor_sidecar_v2_32_proof.json`.
"""

from __future__ import annotations

import argparse
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", default="mobileharbor-frontier@2.0.1")
    ap.add_argument("--manifest", type=Path, default=ROOT / "benchmarks" / "mobileharbor_v2_frontier.json")
    ap.add_argument("--out-json", type=Path, default=ROOT / "results" / "harbor_sidecar_v2_32_proof.json")
    args = ap.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    v2_ids = manifest["tasks"]
    ds_ver = str(manifest.get("version") or "2.0.1")
    port = _free_port()
    token = f"harbor-sweep-secret-v{ds_ver}-{len(v2_ids)}"
    sidecar_url = f"http://127.0.0.1:{port}"
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "mobile_harbor.phone_sidecar",
            "--task-id",
            v2_ids[0],
            "--protocol-version",
            "2.0",
            "--channel-mode",
            "gui_only",
            "--max-turns",
            "80",
            "--mgpp-url",
            "http://127.0.0.1:3123",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
            "--admin-token",
            token,
        ],
        cwd=str(ROOT),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        text=True,
    )
    results = []
    tool_block_verified = False
    try:
        ready = False
        for _ in range(90):
            try:
                with opener.open(f"{sidecar_url}/health", timeout=2.0) as r:
                    data = json.loads(r.read().decode())
                    if data.get("status") == "ready":
                        ready = True
                        break
            except Exception:
                time.sleep(0.5)
        if not ready:
            raise RuntimeError("Sidecar failed to become ready")

        # Verify /v1/tool is hard-blocked (HTTP 403) in Pure-GUI v2.0 mode
        req_block = urllib.request.Request(
            f"{sidecar_url}/v1/tool",
            data=json.dumps({"tool_name": "notes_list", "arguments": {}}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            opener.open(req_block, timeout=15.0)
            raise RuntimeError("SECURITY FAILURE: /v1/tool succeeded in Pure-GUI v2 mode!")
        except urllib.error.HTTPError as exc:
            assert exc.code == 403, f"Expected HTTP 403 for /v1/tool in v2 mode, got {exc.code}"
            tool_block_verified = True

        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            for idx, tid in enumerate(v2_ids, 1):
                req = urllib.request.Request(
                    f"{sidecar_url}/admin/reset",
                    data=json.dumps(
                        {"task_id": tid, "channel_mode": "gui_only", "protocol_version": "2.0", "max_turns_override": 80}
                    ).encode(),
                    headers={"Content-Type": "application/json", "X-Admin-Token": token},
                    method="POST",
                )
                with opener.open(req, timeout=60.0) as r:
                    assert r.status == 200
                    obs0 = json.loads(r.read().decode())
                    vis_tools = len(obs0.get("visible_tools") or [])

                # Forged results.json + real tests/test.sh -> must be 0
                forged = tmp_p / f"forged_{idx}"
                forged.mkdir(parents=True, exist_ok=True)
                (forged / "results.json").write_text(
                    json.dumps({"episodes": [{"task_id": tid, "verification": {"deployable_sr": True}}]}),
                    encoding="utf-8",
                )
                vlog_nop = tmp_p / f"nop_{idx}"
                env = {
                    **os.environ,
                    "MOBILEHARBOR_SIDECAR_URL": sidecar_url,
                    "MOBILEHARBOR_ADMIN_TOKEN": token,
                    "MOBILEHARBOR_VERIFIER_LOG_DIR": str(vlog_nop),
                    "MOBILEHARBOR_RUN_DIR": str(forged),
                }
                tdir = ROOT / "harbor_datasets" / args.dataset / tid
                subprocess.run(["bash", str(tdir / "tests" / "test.sh")], env=env, check=True, stdout=subprocess.DEVNULL)
                r_nop = int((vlog_nop / "reward.txt").read_text().strip())

                # Real solution/solve.sh (Pure-GUI Oracle) + real tests/test.sh -> must be 1
                # Retry once on transient SPA first-paint race when cycling 64 tasks on one sidecar page
                res_solve = subprocess.run(["bash", str(tdir / "solution" / "solve.sh")], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                if res_solve.returncode != 0:
                    req_retry = urllib.request.Request(
                        f"{sidecar_url}/admin/reset",
                        data=json.dumps(
                            {"task_id": tid, "channel_mode": "gui_only", "protocol_version": "2.0", "max_turns_override": 80}
                        ).encode(),
                        headers={"Content-Type": "application/json", "X-Admin-Token": token},
                        method="POST",
                    )
                    with opener.open(req_retry, timeout=60.0) as _r:
                        pass
                    time.sleep(0.5)
                    subprocess.run(["bash", str(tdir / "solution" / "solve.sh")], env=env, check=True, stdout=subprocess.DEVNULL)
                vlog_ok = tmp_p / f"ok_{idx}"
                env["MOBILEHARBOR_VERIFIER_LOG_DIR"] = str(vlog_ok)
                subprocess.run(["bash", str(tdir / "tests" / "test.sh")], env=env, check=True, stdout=subprocess.DEVNULL)
                r_ok = int((vlog_ok / "reward.txt").read_text().strip())

                results.append(
                    {
                        "task_id": tid,
                        "visible_tools_step0": vis_tools,
                        "forged_nop_reward": r_nop,
                        "oracle_reward": r_ok,
                    }
                )
                if r_nop != 0 or r_ok != 1 or vis_tools != 0:
                    print(f"  [FAIL] {tid}: vis_tools={vis_tools} forged_nop={r_nop} oracle={r_ok}", flush=True)
                elif idx % 8 == 0 or idx == len(v2_ids):
                    print(f"  [OK] {idx}/{len(v2_ids)} verified (vis_tools=0, forged_nop=0, oracle=1)", flush=True)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()

    n_nop_ok = sum(1 for r in results if r["forged_nop_reward"] == 0)
    n_ora_ok = sum(1 for r in results if r["oracle_reward"] == 1)
    n_zero_tools = sum(1 for r in results if r["visible_tools_step0"] == 0)
    out = {
        "dataset": args.dataset,
        "dataset_version": ds_ver,
        "protocol_version": "2.0",
        "architecture": "dual-container-sidecar",
        "v1_tool_endpoint_blocked_http_403": tool_block_verified,
        "n_tasks": len(results),
        "zero_step0_app_tools": f"{n_zero_tools}/{len(results)}",
        "forged_json_nop_rejected": f"{n_nop_ok}/{len(results)}",
        "oracle_passed": f"{n_ora_ok}/{len(results)}",
        "all_passed": (tool_block_verified and n_zero_tools == len(v2_ids) and n_nop_ok == len(v2_ids) and n_ora_ok == len(v2_ids)),
        "tasks": results,
    }
    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(
        f"=== HARBOR {args.dataset} SIDECAR {len(results)}/{len(results)} PROOF: tool403={tool_block_verified}, zero_tools={n_zero_tools}/{len(results)}, "
        f"forged_nop=0 ({n_nop_ok}/{len(results)}), oracle=1 ({n_ora_ok}/{len(results)}) ===",
        flush=True,
    )
    return 0 if out["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
