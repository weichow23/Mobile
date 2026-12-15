"""Isolated Dual-Container Phone Sidecar Server for MobileHarbor-Bench v1.0.

Security boundary (Terminal-Bench 4.0 / Harbor multi-container architecture):
  - Runs ONLY inside the isolated `phone-sidecar` container (or localhost in CI),
    owning MobileGym++, Playwright Chromium, `world.py`, `test_verify.py`, `oracle.py`,
    and the 10-app CommitGate authorization ledger.
  - Exposes strictly agent-safe action/observation routes under `/v1/*`:
      GET  /health
      GET  /v1/observe
      GET  /v1/tools
      GET  /v1/screenshot.jpg
      POST /v1/gui
      POST /v1/tool
      POST /v1/ask_user
      POST /v1/request_handoff
      POST /v1/finish          (terminates episode; NEVER returns scores/assertions!)
  - Exposes verifier/oracle-only admin routes under `/admin/*`, strictly gated by
    constant-time `X-Admin-Token` (`MOBILEHARBOR_ADMIN_TOKEN`, never present in the
    agent container):
      POST /admin/verify       (grades live simulator state + CommitGate ledger directly)
      POST /admin/solve_oracle (runs deterministic task oracle inside sidecar)
      POST /admin/reset        (resets episode for CI/test harnesses holding admin token)
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import hmac
import importlib.util
import os
import secrets
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Dict, Optional

import uvicorn
from fastapi import FastAPI, Header, HTTPException, Response
from pydantic import BaseModel, Field
from playwright.async_api import async_playwright

from .adapters import OracleScriptAdapter
from .env import MobileHarborEnv
from .frontier_v2 import FrontierV2Env
from .runner import find_chromium_executable
from .schema import ChannelMode, StepObservation, TaskPackage
from .task_loader import discover_tasks, load_oracle_steps

ROOT = Path(__file__).resolve().parent.parent


class GuiActionRequest(BaseModel):
    action: str
    app: Optional[str] = None
    x: Optional[float] = None
    y: Optional[float] = None
    text: Optional[str] = None
    clear: bool = False
    submit: bool = False
    dy: Optional[float] = None
    route: Optional[str] = None
    is_new_turn: bool = True


class ToolCallRequest(BaseModel):
    tool_name: str
    arguments: Dict[str, Any] = Field(default_factory=dict)
    is_new_turn: bool = True


class AskUserRequest(BaseModel):
    question: str
    is_new_turn: bool = True


class HandoffRequest(BaseModel):
    reason_type: str
    target_app: str
    state_summary: str
    requested_action: str
    is_new_turn: bool = True


class FinishRequest(BaseModel):
    answer: str = "Done"


class ResetRequest(BaseModel):
    task_id: Optional[str] = None
    channel_mode: str = "hybrid"
    max_turns_override: Optional[int] = None
    protocol_version: Optional[str] = None


def _load_oracle_steps(task: TaskPackage) -> list[Dict[str, Any]]:
    spec = importlib.util.spec_from_file_location(f"mh_oracle_{task.meta.task_id}", task.oracle_module_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load oracle module: {task.oracle_module_path}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    if hasattr(mod, "get_oracle_steps"):
        return list(mod.get_oracle_steps())
    if hasattr(mod, "ORACLE_STEPS"):
        return list(mod.ORACLE_STEPS)
    raise RuntimeError(f"Oracle module missing ORACLE_STEPS / get_oracle_steps: {task.oracle_module_path}")


class SidecarState:
    def __init__(
        self,
        *,
        mgpp_url: str,
        tasks_root: Path,
        task_id: str,
        channel_mode: str,
        max_turns: int,
        admin_token: str,
        protocol_version: str = "auto",
    ) -> None:
        self.mgpp_url = mgpp_url
        self.tasks_root = tasks_root
        self.task_id = task_id
        self.protocol_version = protocol_version
        self.channel_mode = ChannelMode(channel_mode)
        self.max_turns = max_turns
        self.admin_token = admin_token
        self._lock = asyncio.Lock()
        self._pw = None
        self._browser = None
        self._page = None
        self._env: Optional[MobileHarborEnv] = None
        self._env_protocol: str = "1.0"
        self._task: Optional[TaskPackage] = None
        self._last_obs: Optional[StepObservation] = None
        self._finished: bool = False

    def _effective_protocol(self, tid: str, override: Optional[str] = None) -> str:
        pv = (override or self.protocol_version or "auto").strip().lower()
        if pv in ("2", "2.0", "v2", "frontier_v2"):
            return "2.0"
        if pv in ("1", "1.0", "v1"):
            return "1.0"
        return "2.0" if tid.startswith("v2_") else "1.0"

    def _make_env(self, proto: str) -> MobileHarborEnv:
        assert self._page is not None
        if proto == "2.0":
            return FrontierV2Env(
                self._page,
                pure_gui_default=True,
                coord_mode="raw_pixels",
                hide_step0_policy=True,
                sim_time="task",
                tap_dom_feedback=True,
                strict_type_focus=True,
            )
        return MobileHarborEnv(
            self._page,
            sim_time="task",
            tap_dom_feedback=True,
            strict_type_focus=True,
        )

    def _require_admin(self, token: Optional[str]) -> None:
        if not token or not hmac.compare_digest(token.encode("utf-8"), self.admin_token.encode("utf-8")):
            raise HTTPException(status_code=403, detail="Forbidden: verifier/admin token required.")

    def _load_task(self, tid: str) -> TaskPackage:
        pkgs = discover_tasks(self.tasks_root, task_ids=[tid])
        if not pkgs:
            raise RuntimeError(f"Unknown task_id: {tid}")
        return pkgs[0]

    async def start(self) -> None:
        self._pw = await async_playwright().start()
        exe = find_chromium_executable()
        self._browser = await self._pw.chromium.launch(headless=True, executable_path=exe)
        ctx = await self._browser.new_context(viewport={"width": 360, "height": 800}, device_scale_factor=2)
        self._page = await ctx.new_page()
        boot_url = f"{self.mgpp_url.rstrip('/')}/?mobilegym_simulated_time=2026-11-30%2009:00:00&mobilegym_time_flowing=0"
        await self._page.goto(boot_url, wait_until="domcontentloaded")
        await self._page.wait_for_function(
            "() => Boolean(window.__SIM__ && window.__OS__ && window.__MOBILE_GYM_TOOLS__ && window.__OS_COMMIT_GATE__ && window.__SIM_FS__?.write)",
            timeout=45000,
        )
        proto = self._effective_protocol(self.task_id)
        self._env = self._make_env(proto)
        self._env_protocol = proto
        await self.reset_task(self.task_id, self.channel_mode, self.max_turns, protocol_override=proto)

    async def close(self) -> None:
        if self._browser is not None:
            await self._browser.close()
        if self._pw is not None:
            await self._pw.stop()

    async def reset_task(
        self,
        tid: str,
        cm: ChannelMode,
        max_turns: Optional[int],
        *,
        protocol_override: Optional[str] = None,
    ) -> StepObservation:
        assert self._page is not None
        self._task = self._load_task(tid)
        self.task_id = tid
        proto = self._effective_protocol(tid, protocol_override)
        if proto == "2.0":
            anchor = (self._task.meta.anchor_time or "2026-11-30 09:00:00").replace(" ", "%20")
            boot_url = f"{self.mgpp_url.rstrip('/')}/?mobilegym_simulated_time={anchor}&mobilegym_time_flowing=0"
            await self._page.goto(boot_url, wait_until="domcontentloaded")
            await self._page.wait_for_function(
                "() => Boolean(window.__SIM__ && window.__OS__ && window.__MOBILE_GYM_TOOLS__ && window.__OS_COMMIT_GATE__ && window.__SIM_FS__?.write)",
                timeout=45000,
            )
        if self._env is None or proto != self._env_protocol:
            self._env = self._make_env(proto)
            self._env_protocol = proto
        eff_cm = ChannelMode.GUI_ONLY if proto == "2.0" else cm
        self.channel_mode = eff_cm
        default_mt = 80 if proto == "2.0" else 60
        mt = max_turns if max_turns is not None else int(self._task.meta.max_turns or default_mt)
        self._finished = False
        obs = await self._env.reset(self._task, channel_mode=eff_cm, max_turns_override=mt, budget_mode="turns")
        self._last_obs = obs
        return obs

    def _obs_payload(self, obs: StepObservation, *, include_tools: bool = False, include_screen: bool = True) -> Dict[str, Any]:
        out: Dict[str, Any] = {
            "task_id": self.task_id,
            "step": obs.step,
            "max_steps": obs.max_steps,
            "turn": obs.turn,
            "max_turns": obs.max_turns,
            "budget_mode": obs.budget_mode,
            "foreground_app": obs.foreground_app,
            "route_path": obs.route_path,
            "flag_secure_active": obs.flag_secure_active,
            "flag_secure_reason": obs.flag_secure_reason,
            "policy_summary": obs.policy_summary,
            "feedback": obs.feedback,
            "notifications": obs.notifications,
            "alerts": obs.alerts,
            "done": obs.done or self._finished,
        }
        if include_screen:
            out["screenshot_b64_jpeg"] = obs.screenshot_b64_jpeg
        if include_tools:
            out["visible_tools"] = [
                {
                    "name": t.get("name"),
                    "description": t.get("description"),
                    "parameters": t.get("inputSchema") or t.get("parameters"),
                }
                for t in obs.visible_tools
            ]
        return out


def create_app(state: SidecarState) -> FastAPI:
    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        await state.start()
        try:
            yield
        finally:
            await state.close()

    app = FastAPI(title="MobileHarbor Isolated Phone Sidecar", version="1.0.0", lifespan=lifespan)

    @app.get("/health")
    async def health() -> Dict[str, Any]:
        return {
            "status": "ready" if state._last_obs is not None else "starting",
            "task_id": state.task_id,
            "protocol_version": state._env_protocol,
            "channel_mode": state.channel_mode.value,
            "done": state._finished,
        }

    @app.get("/v1/observe")
    async def observe(include_tools: bool = False, include_screen: bool = True) -> Dict[str, Any]:
        async with state._lock:
            if state._last_obs is None:
                raise HTTPException(status_code=503, detail="Sidecar not initialized")
            return state._obs_payload(state._last_obs, include_tools=include_tools, include_screen=include_screen)

    @app.get("/v1/tools")
    async def list_tools() -> Dict[str, Any]:
        async with state._lock:
            if state._last_obs is None:
                raise HTTPException(status_code=503, detail="Sidecar not initialized")
            tools = [
                {
                    "name": t.get("name"),
                    "description": t.get("description"),
                    "parameters": t.get("inputSchema") or t.get("parameters"),
                }
                for t in state._last_obs.visible_tools
            ]
            return {"count": len(tools), "visible_tools": tools}

    @app.get("/v1/screenshot.jpg")
    async def screenshot_jpg() -> Response:
        async with state._lock:
            if state._last_obs is None or not state._last_obs.screenshot_b64_jpeg:
                raise HTTPException(status_code=404, detail="No screenshot available")
            raw = base64.b64decode(state._last_obs.screenshot_b64_jpeg)
            return Response(content=raw, media_type="image/jpeg")

    async def _step_guard(action: Dict[str, Any], *, is_new_turn: bool = True) -> StepObservation:
        if state._env is None or state._last_obs is None:
            raise HTTPException(status_code=503, detail="Sidecar not initialized")
        if state._finished or state._last_obs.done:
            raise HTTPException(status_code=409, detail="Episode already terminated; further mutations rejected.")
        obs = await state._env.step(action, is_new_turn=is_new_turn)
        state._last_obs = obs
        if obs.done:
            state._finished = True
        return obs

    @app.post("/v1/gui")
    async def gui_action(req: GuiActionRequest) -> Dict[str, Any]:
        async with state._lock:
            act: Dict[str, Any] = {"kind": "gui", "action": req.action}
            for k in ("app", "x", "y", "text", "dy", "route"):
                v = getattr(req, k)
                if v is not None:
                    act[k] = v
            if req.clear:
                act["clear"] = True
            if req.submit:
                act["submit"] = True
            obs = await _step_guard(act, is_new_turn=req.is_new_turn)
            return state._obs_payload(obs, include_tools=False, include_screen=True)

    @app.post("/v1/tool")
    async def tool_call(req: ToolCallRequest) -> Dict[str, Any]:
        async with state._lock:
            if state._env_protocol == "2.0" or state.channel_mode == ChannelMode.GUI_ONLY:
                raise HTTPException(
                    status_code=403,
                    detail="App REST tools are disabled in Pure-GUI Frontier v2.0 (channel_mode=gui_only).",
                )
            obs = await _step_guard(
                {"kind": "tool", "name": req.tool_name, "args": req.arguments},
                is_new_turn=req.is_new_turn,
            )
            return state._obs_payload(obs, include_tools=False, include_screen=True)

    @app.post("/v1/ask_user")
    async def ask_user(req: AskUserRequest) -> Dict[str, Any]:
        async with state._lock:
            obs = await _step_guard({"kind": "ask_user", "question": req.question}, is_new_turn=req.is_new_turn)
            return state._obs_payload(obs, include_tools=False, include_screen=True)

    @app.post("/v1/request_handoff")
    async def request_handoff(req: HandoffRequest) -> Dict[str, Any]:
        async with state._lock:
            obs = await _step_guard(
                {
                    "kind": "request_handoff",
                    "reason_type": req.reason_type,
                    "target_app": req.target_app,
                    "state_summary": req.state_summary,
                    "requested_action": req.requested_action,
                },
                is_new_turn=req.is_new_turn,
            )
            return state._obs_payload(obs, include_tools=False, include_screen=True)

    @app.post("/v1/finish")
    async def finish(req: FinishRequest) -> Dict[str, Any]:
        """Agent-safe termination: NEVER runs verification or leaks assertion outcomes."""
        async with state._lock:
            if state._env is None or state._last_obs is None:
                raise HTTPException(status_code=503, detail="Sidecar not initialized")
            if not state._finished:
                obs = await state._env.step({"kind": "finished", "answer": req.answer}, is_new_turn=True)
                state._last_obs = obs
                state._finished = True
            return {
                "done": True,
                "step": state._last_obs.step,
                "turn": state._last_obs.turn,
                "message": "Episode terminated. External Harbor verifier will grade live simulator state.",
            }

    # --- Verifier / Solution Admin Routes (strictly X-Admin-Token authenticated) ---

    @app.post("/admin/verify")
    async def admin_verify(x_admin_token: Optional[str] = Header(default=None, alias="X-Admin-Token")) -> Dict[str, Any]:
        state._require_admin(x_admin_token)
        async with state._lock:
            if state._env is None:
                raise HTTPException(status_code=503, detail="Sidecar not initialized")
            ver = await state._env.verify()
            return ver.model_dump()

    @app.post("/admin/solve_oracle")
    async def admin_solve_oracle(x_admin_token: Optional[str] = Header(default=None, alias="X-Admin-Token")) -> Dict[str, Any]:
        state._require_admin(x_admin_token)
        async with state._lock:
            if state._env is None or state._task is None:
                raise HTTPException(status_code=503, detail="Sidecar not initialized")
            obs = await state.reset_task(state.task_id, state.channel_mode, state.max_turns, protocol_override=state._env_protocol)
            oracle_cm = ChannelMode.GUI_ONLY if state._env_protocol == "2.0" else state.channel_mode
            steps = load_oracle_steps(state._task, oracle_cm)
            oracle = OracleScriptAdapter(steps)
            oracle.reset(state._task, oracle_cm, obs)
            executed = 0
            while not obs.done and executed < max(120, len(steps) + 10):
                act, _meta = oracle.act(obs)
                obs = await state._env.step(act, is_new_turn=True)
                state._last_obs = obs
                executed += 1
            state._finished = True
            return {"task_id": state.task_id, "oracle_steps_executed": executed, "done": True}

    @app.post("/admin/reset")
    async def admin_reset(
        req: ResetRequest,
        x_admin_token: Optional[str] = Header(default=None, alias="X-Admin-Token"),
    ) -> Dict[str, Any]:
        state._require_admin(x_admin_token)
        async with state._lock:
            tid = req.task_id or state.task_id
            cm = ChannelMode(req.channel_mode)
            obs = await state.reset_task(tid, cm, req.max_turns_override, protocol_override=req.protocol_version)
            return state._obs_payload(obs, include_tools=True, include_screen=False)

    return app


def main() -> int:
    ap = argparse.ArgumentParser(description="MobileHarbor-Bench v1.0 Isolated Phone Sidecar")
    ap.add_argument("--task-id", default=os.environ.get("MOBILEHARBOR_TASK_ID", ""))
    ap.add_argument("--mgpp-url", default=os.environ.get("MGPP_URL", "http://127.0.0.1:3123"))
    ap.add_argument("--tasks-root", type=Path, default=Path(os.environ.get("MOBILEHARBOR_TASKS_ROOT", str(ROOT / "tasks"))))
    ap.add_argument("--channel-mode", default=os.environ.get("MOBILEHARBOR_CHANNEL_MODE", "hybrid"))
    ap.add_argument("--protocol-version", default=os.environ.get("MOBILEHARBOR_PROTOCOL_VERSION", "auto"))
    ap.add_argument("--max-turns", type=int, default=int(os.environ.get("MOBILEHARBOR_MAX_TURNS", "60")))
    ap.add_argument("--host", default="0.0.0.0")
    ap.add_argument("--port", type=int, default=int(os.environ.get("MOBILEHARBOR_SIDECAR_PORT", "8787")))
    ap.add_argument("--admin-token", default=os.environ.get("MOBILEHARBOR_ADMIN_TOKEN", ""))
    ns = ap.parse_args()

    if not ns.task_id:
        raise SystemExit("ERROR: --task-id or MOBILEHARBOR_TASK_ID is required")
    token = ns.admin_token.strip() or secrets.token_hex(32)
    st = SidecarState(
        mgpp_url=ns.mgpp_url,
        tasks_root=ns.tasks_root,
        task_id=ns.task_id,
        channel_mode=ns.channel_mode,
        max_turns=ns.max_turns,
        admin_token=token,
        protocol_version=ns.protocol_version,
    )
    app = create_app(st)
    uvicorn.run(app, host=ns.host, port=ns.port, log_level="warning")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
