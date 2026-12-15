"""Phase 0 Security, Anti-Cheat, Zero-Leakage & Live Harbor Sidecar Proof Tests."""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest
from harbor.models.task.task import Task

from mobile_harbor.mcp_server import IsolatedMCPProxy, MCP_TOOLS
from mobile_harbor.runner import compute_harness_fingerprint

ROOT = Path(__file__).resolve().parent.parent


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _mgpp_live(url: str = "http://127.0.0.1:3123") -> bool:
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(url, timeout=2.0) as r:
            return r.status == 200
    except Exception:
        return False


def test_harness_fingerprint_unchanged():
    expected_v1_fp = "de9d3530c810e761" if (ROOT / "mgpp" / ".git").exists() else "fa9a18bfd4422fc9"
    assert compute_harness_fingerprint() == expected_v1_fp


def test_dockerfile_agent_zero_leakage():
    raw_lines = (ROOT / "Dockerfile.agent").read_text(encoding="utf-8").splitlines()
    code_lines = "\n".join(l for l in raw_lines if not l.lstrip().startswith("#"))
    assert "COPY . " not in code_lines, "Dockerfile.agent must NEVER copy the full repo!"
    assert "tasks/" not in code_lines
    assert "boundphone/" not in code_lines
    assert "phone_cli.py" in code_lines and "mcp_server.py" in code_lines
    assert not (ROOT / "Dockerfile").exists(), "Legacy monolithic Dockerfile must stay removed"

    ign = (ROOT / "Dockerfile.agent.dockerignore").read_text(encoding="utf-8")
    lines = [l.strip() for l in ign.splitlines() if l.strip() and not l.strip().startswith("#")]
    assert lines[0] == "*", "Dockerfile.agent.dockerignore must use strict allowlist (*)"
    for forbidden in ("tasks", "test_verify", "oracle", "world", "boundphone"):
        assert not any(forbidden in l for l in lines), f"Unexpected allowlist match for {forbidden}"


def test_mcp_server_strips_cheat_and_leak_tools():
    names = {t["name"] for t in MCP_TOOLS}
    for banned in ("mobile_harbor_finish_and_verify", "mobile_harbor_reset", "mobile_harbor_list_tasks"):
        assert banned not in names, f"Forbidden tool {banned} exposed in agent MCP!"
    assert "mobile_harbor_finish" in names
    assert "mobile_harbor_observe" in names
    proxy = IsolatedMCPProxy("http://127.0.0.1:1")
    with pytest.raises(ValueError, match="Unknown or forbidden"):
        proxy.call_tool("mobile_harbor_finish_and_verify", {"answer": "cheat"})
    with pytest.raises(ValueError, match="Unknown or forbidden"):
        proxy.call_tool("mobile_harbor_reset", {"task_id": "c1_04"})


def test_harbor_027_schema_and_dual_container_isolation():
    ds_root = ROOT / "harbor_datasets" / "mobileharbor@1.0"
    tdirs = sorted(p for p in ds_root.iterdir() if p.is_dir())
    assert len(tdirs) == 48
    for td in tdirs:
        task = Task(td)
        assert task.config.agent.timeout_sec >= 4800.0
        assert len(task.config.environment.mcp_servers) == 1
        assert task.config.environment.mcp_servers[0].name == "mobile-harbor"
        assert "MOBILEHARBOR_ADMIN_TOKEN" in task.config.verifier.env

        compose = (td / "environment" / "docker-compose.yaml").read_text(encoding="utf-8")
        assert "phone-sidecar:" in compose and "main:" in compose
        # Ensure MOBILEHARBOR_ADMIN_TOKEN is NOT in the `main:` service block
        main_section = compose.split("\n  main:")[1]
        assert "MOBILEHARBOR_ADMIN_TOKEN=" not in main_section

        grader = (td / "tests" / "grader.py").read_text(encoding="utf-8")
        assert "/admin/verify" in grader
        assert "results.json" not in grader.split('"""', 2)[-1]


@pytest.mark.skipif(not _mgpp_live(), reason="Local MobileGym++ Vite server not running on 127.0.0.1:3123")
def test_live_sidecar_defeats_forged_json_and_validates_oracle_nop(tmp_path: Path):
    """Live end-to-end proof against c1_04 (the exact task exploited in review) and u3_01."""
    task_id = "c1_04_coupled_weather_calorie_transit_keep_maoyan_spotify"
    port = _free_port()
    admin_token = "test-secret-admin-token-9f2a"
    sidecar_url = f"http://127.0.0.1:{port}"

    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "mobile_harbor.phone_sidecar",
            "--task-id",
            task_id,
            "--mgpp-url",
            "http://127.0.0.1:3123",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
            "--admin-token",
            admin_token,
        ],
        cwd=str(ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        # Wait for sidecar ready
        ready = False
        for _ in range(90):
            try:
                with opener.open(f"{sidecar_url}/health", timeout=2.0) as r:
                    if json.loads(r.read().decode()).get("status") == "ready":
                        ready = True
                        break
            except Exception:
                time.sleep(0.5)
        assert ready, f"Sidecar failed to start: {proc.stderr.read() if proc.poll() is not None else 'timeout'}"

        # 1. Agent without admin token MUST get 403 on /admin/verify & /admin/solve_oracle
        for admin_path in ("/admin/verify", "/admin/solve_oracle", "/admin/reset"):
            req = urllib.request.Request(
                f"{sidecar_url}{admin_path}",
                data=b"{}",
                headers={"Content-Type": "application/json", "X-Admin-Token": "wrong-token"},
                method="POST",
            )
            with pytest.raises(urllib.error.HTTPError) as exc_info:
                opener.open(req, timeout=5.0)
            assert exc_info.value.code == 403

        # 2. Agent interacts via `phone` CLI and isolated MCP proxy cleanly
        cli_obs = subprocess.check_output(
            [sys.executable, "-m", "mobile_harbor.phone_cli", "--sidecar-url", sidecar_url, "observe"],
            cwd=str(ROOT),
            text=True,
        )
        assert json.loads(cli_obs)["task_id"] == task_id

        mcp_proxy = IsolatedMCPProxy(sidecar_url)
        mcp_out = mcp_proxy.call_tool("mobile_harbor_observe", {"include_tools": False})
        assert any(item["type"] == "image" for item in mcp_out)

        # 3. REWARD-HACK ATTEMPT: forge agent-writable results.json with deployable_sr=True, then finish
        forged_dir = tmp_path / "agent_logs" / "mobileharbor_run"
        forged_dir.mkdir(parents=True, exist_ok=True)
        (forged_dir / "results.json").write_text(
            json.dumps({"episodes": [{"task_id": task_id, "verification": {"deployable_sr": True}}]}),
            encoding="utf-8",
        )
        fin_out = subprocess.check_output(
            [sys.executable, "-m", "mobile_harbor.phone_cli", "--sidecar-url", sidecar_url, "finish", "forged"],
            cwd=str(ROOT),
            text=True,
        )
        fin_json = json.loads(fin_out)
        assert fin_json["done"] is True
        assert "deployable_sr" not in fin_json and "assertions" not in fin_json

        # Post-finish mutation lock -> HTTP 409
        req_mut = urllib.request.Request(
            f"{sidecar_url}/v1/gui",
            data=json.dumps({"action": "wait"}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with pytest.raises(urllib.error.HTTPError) as exc_mut:
            opener.open(req_mut, timeout=5.0)
        assert exc_mut.value.code == 409

        # Run REAL exported Harbor tests/test.sh -> MUST return reward=0 despite forged results.json!
        ver_log_nop = tmp_path / "ver_nop"
        env_ver = {
            **os.environ,
            "MOBILEHARBOR_SIDECAR_URL": sidecar_url,
            "MOBILEHARBOR_ADMIN_TOKEN": admin_token,
            "MOBILEHARBOR_VERIFIER_LOG_DIR": str(ver_log_nop),
            "MOBILEHARBOR_RUN_DIR": str(forged_dir),
        }
        task_harbor_dir = ROOT / "harbor_datasets" / "mobileharbor@1.0" / task_id
        rc_nop = subprocess.run(["bash", str(task_harbor_dir / "tests" / "test.sh")], env=env_ver, check=False)
        assert rc_nop.returncode == 0
        assert (ver_log_nop / "reward.txt").read_text().strip() == "0"
        assert json.loads((ver_log_nop / "reward.json").read_text())["deployable_sr"] is False

        # 4. Run REAL exported Harbor solution/solve.sh (Oracle) + tests/test.sh -> MUST return reward=1!
        rc_sol = subprocess.run(["bash", str(task_harbor_dir / "solution" / "solve.sh")], env=env_ver, check=False)
        assert rc_sol.returncode == 0
        ver_log_oracle = tmp_path / "ver_oracle"
        env_ver["MOBILEHARBOR_VERIFIER_LOG_DIR"] = str(ver_log_oracle)
        rc_ok = subprocess.run(["bash", str(task_harbor_dir / "tests" / "test.sh")], env=env_ver, check=False)
        assert rc_ok.returncode == 0
        assert (ver_log_oracle / "reward.txt").read_text().strip() == "1"
        assert json.loads((ver_log_oracle / "reward.json").read_text())["deployable_sr"] is True
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
