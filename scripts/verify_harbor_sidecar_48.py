#!/usr/bin/env python3
"""End-to-End 48/48 Harbor Dual-Container Sidecar Oracle=1 & Nop/Forged-JSON=0 Sweep.

Boots one live `mobile_harbor.phone_sidecar` against the local MobileGym++ Vite server
and cycles through all 48 exported Harbor tasks (`harbor_datasets/mobileharbor@1.0/`):
  1. `/admin/reset` -> active task
  2. Writes forged `results.json` claiming `deployable_sr: true`, runs REAL `tests/test.sh` -> asserts reward=0
  3. Runs REAL `solution/solve.sh` (Oracle) + REAL `tests/test.sh` -> asserts reward=1
Writes verification proof to `results/harbor_sidecar_48_proof.json`.
"""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def main() -> int:
    v_ids = json.loads((ROOT / "benchmarks" / "mobileharbor_v1_verified.json").read_text())["task_ids"]
    port = _free_port()
    token = "harbor-sweep-secret-48"
    sidecar_url = f"http://127.0.0.1:{port}"
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "mobile_harbor.phone_sidecar",
            "--task-id",
            v_ids[0],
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
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    results = []
    try:
        ready = False
        for _ in range(90):
            try:
                with opener.open(f"{sidecar_url}/health", timeout=2.0) as r:
                    if json.loads(r.read().decode()).get("status") == "ready":
                        ready = True
                        break
            except Exception:
                time.sleep(0.5)
        if not ready:
            raise RuntimeError("Sidecar failed to become ready")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            for idx, tid in enumerate(v_ids, 1):
                req = urllib.request.Request(
                    f"{sidecar_url}/admin/reset",
                    data=json.dumps({"task_id": tid, "channel_mode": "hybrid"}).encode(),
                    headers={"Content-Type": "application/json", "X-Admin-Token": token},
                    method="POST",
                )
                with opener.open(req, timeout=60.0) as r:
                    assert r.status == 200

                # Forged results.json + real tests/test.sh -> must be 0
                forged = tmp_p / f"forged_{idx}"
                forged.mkdir(parents=True, exist_ok=True)
                (forged / "results.json").write_text(
                    json.dumps({"episodes": [{"task_id": tid, "verification": {"deployable_sr": True}}]})
                )
                vlog_nop = tmp_p / f"nop_{idx}"
                env = {
                    **os.environ,
                    "MOBILEHARBOR_SIDECAR_URL": sidecar_url,
                    "MOBILEHARBOR_ADMIN_TOKEN": token,
                    "MOBILEHARBOR_VERIFIER_LOG_DIR": str(vlog_nop),
                    "MOBILEHARBOR_RUN_DIR": str(forged),
                }
                tdir = ROOT / "harbor_datasets" / "mobileharbor@1.0" / tid
                subprocess.run(["bash", str(tdir / "tests" / "test.sh")], env=env, check=True, stdout=subprocess.DEVNULL)
                r_nop = int((vlog_nop / "reward.txt").read_text().strip())

                # Real solution/solve.sh + real tests/test.sh -> must be 1
                subprocess.run(["bash", str(tdir / "solution" / "solve.sh")], env=env, check=True, stdout=subprocess.DEVNULL)
                vlog_ok = tmp_p / f"ok_{idx}"
                env["MOBILEHARBOR_VERIFIER_LOG_DIR"] = str(vlog_ok)
                subprocess.run(["bash", str(tdir / "tests" / "test.sh")], env=env, check=True, stdout=subprocess.DEVNULL)
                r_ok = int((vlog_ok / "reward.txt").read_text().strip())

                results.append({"task_id": tid, "forged_nop_reward": r_nop, "oracle_reward": r_ok})
                if r_nop != 0 or r_ok != 1:
                    print(f"  [FAIL] {tid}: forged_nop={r_nop} oracle={r_ok}", flush=True)
                elif idx % 12 == 0 or idx == len(v_ids):
                    print(f"  [OK] {idx}/{len(v_ids)} verified (forged_nop=0, oracle=1)", flush=True)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()

    n_nop_ok = sum(1 for r in results if r["forged_nop_reward"] == 0)
    n_ora_ok = sum(1 for r in results if r["oracle_reward"] == 1)
    out = {
        "dataset": "mobileharbor@1.0",
        "architecture": "dual-container-sidecar",
        "n_tasks": len(results),
        "forged_json_nop_rejected": f"{n_nop_ok}/{len(results)}",
        "oracle_passed": f"{n_ora_ok}/{len(results)}",
        "all_passed": (n_nop_ok == len(v_ids) and n_ora_ok == len(v_ids)),
        "tasks": results,
    }
    out_p = ROOT / "results" / "harbor_sidecar_48_proof.json"
    out_p.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(f"=== HARBOR SIDECAR 48/48 PROOF: forged_nop=0 ({n_nop_ok}/{len(results)}), oracle=1 ({n_ora_ok}/{len(results)}) ===")
    return 0 if out["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
