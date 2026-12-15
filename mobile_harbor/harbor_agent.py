"""Official Harbor 0.27+ Custom Agent wrapping MobileHarbor's NativeToolVLMAdapter.

Allows running MobileHarbor's reference VLM agent directly through `harbor run`:
  harbor run \
    --dataset ./harbor_datasets/mobileharbor@1.0 \
    --agent-import-path mobile_harbor.harbor_agent:MobileHarborNativeAgent \
    -m openai/gpt-5.4

Zero-leak contract:
  - Interacts with the isolated `phone-sidecar` container STRICTLY through the
    agent-safe `phone` CLI inside the `main` container (or sidecar `/v1/*` API).
  - Never accesses `tasks/`, `world.py`, `test_verify.py`, `oracle.py`, or `/admin/*`.
"""

from __future__ import annotations

import json
import os
import shlex
from pathlib import Path
from typing import Any, Dict, List, Optional

from harbor.agents.base import BaseAgent
from harbor.environments.base import BaseEnvironment
from harbor.models.agent.context import AgentContext

from .adapters import NativeToolVLMAdapter
from .frontier_v2 import FrontierV2Adapter, activate_v2_zero_spoiler_prompt
from .schema import ChannelMode, StepObservation, TaskMetadata, TaskPackage


def _obs_from_dict(data: Dict[str, Any]) -> StepObservation:
    return StepObservation(
        step=int(data.get("step", 0)),
        max_steps=int(data.get("max_steps", 240)),
        turn=int(data.get("turn", 0)),
        max_turns=int(data.get("max_turns", 60)),
        budget_mode=str(data.get("budget_mode", "turns")),
        foreground_app=str(data.get("foreground_app", "home")),
        route_path=str(data.get("route_path", "/")),
        screenshot_b64_jpeg=str(data.get("screenshot_b64_jpeg", "")),
        flag_secure_active=bool(data.get("flag_secure_active", False)),
        flag_secure_reason=data.get("flag_secure_reason"),
        visible_tools=list(data.get("visible_tools") or []),
        policy_summary=str(data.get("policy_summary", "")),
        feedback=str(data.get("feedback", "")),
        notifications=list(data.get("notifications") or []),
        alerts=list(data.get("alerts") or []),
        done=bool(data.get("done", False)),
    )


class MobileHarborNativeAgent(BaseAgent):
    """Harbor BaseAgent adapter running MobileHarbor's frozen Reference Protocol P0."""

    def __init__(
        self,
        logs_dir: Path,
        model_name: str | None = None,
        base_url: str | None = None,
        api_key: str | None = None,
        reasoning_effort: str = "high",
        keep_recent_images: int = 48,
        max_turns: int = 60,
        **kwargs: Any,
    ) -> None:
        super().__init__(logs_dir=logs_dir, model_name=model_name, **kwargs)
        self._base_url = base_url or os.environ.get("MOBILEHARBOR_BASE_URL", "https://api.openai.com/v1")
        self._api_key = api_key or os.environ.get("OPENAI_API_KEY") or os.environ.get("AIHUB_API_KEY", "")
        self._reasoning_effort = reasoning_effort
        self._keep_recent_images = keep_recent_images
        self._max_turns = max_turns

    @staticmethod
    def name() -> str:
        return "mobileharbor-native"

    def version(self) -> str | None:
        return "1.0.0"

    async def setup(self, environment: BaseEnvironment) -> None:
        res = await environment.exec(
            "curl -sf \"${MOBILEHARBOR_SIDECAR_URL:-http://phone-sidecar:8787}/health\" | grep -q '\"ready\"'"
        )
        if res.return_code != 0:
            raise RuntimeError(f"phone-sidecar health check failed: {res.stderr or res.stdout}")

    async def _sidecar_json(
        self,
        environment: BaseEnvironment,
        method: str,
        path: str,
        payload: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        if payload is None:
            cmd = f"curl -sf -X {method} \"${{MOBILEHARBOR_SIDECAR_URL:-http://phone-sidecar:8787}}{path}\""
        else:
            body_q = shlex.quote(json.dumps(payload, ensure_ascii=False))
            cmd = (
                f"curl -sf -X {method} -H 'Content-Type: application/json' "
                f"-d {body_q} \"${{MOBILEHARBOR_SIDECAR_URL:-http://phone-sidecar:8787}}{path}\""
            )
        res = await environment.exec(cmd)
        if res.return_code != 0:
            raise RuntimeError(f"Sidecar {method} {path} failed (rc={res.return_code}): {res.stderr or res.stdout}")
        return json.loads(res.stdout)

    async def run(
        self,
        instruction: str,
        environment: BaseEnvironment,
        context: AgentContext,
    ) -> None:
        model = (self.model_name or "gpt-5.4").split("/")[-1]
        adapter = NativeToolVLMAdapter(
            model_name=model,
            base_url=self._base_url,
            api_key=self._api_key,
            reasoning_effort=self._reasoning_effort,
            keep_recent_images=self._keep_recent_images,
        )

        init_data = await self._sidecar_json(environment, "GET", "/v1/observe?include_tools=true&include_screen=true")
        obs = _obs_from_dict(init_data)
        tid = str(init_data.get("task_id") or "harbor_task")
        stub_pkg = TaskPackage(
            meta=TaskMetadata(
                task_id=tid,
                title=tid,
                quadrant="q1_long_horizon",
                max_turns=obs.max_turns or self._max_turns,
            ),
            task_dir=Path("/workspace"),
            instruction=instruction,
            world_module_path=Path("/dev/null"),
            oracle_module_path=Path("/dev/null"),
            verify_module_path=Path("/dev/null"),
        )
        adapter.reset(stub_pkg, ChannelMode.HYBRID, obs)

        tot_in = 0
        tot_out = 0
        turns = 0
        trace: List[Dict[str, Any]] = []

        while not obs.done and turns < (obs.max_turns or self._max_turns):
            is_new = not adapter.has_pending_parallel_calls()
            action, meta = adapter.act(obs)
            tot_in += int(meta.get("prompt_tokens") or 0)
            tot_out += int(meta.get("completion_tokens") or 0)
            kind = str(action.get("kind") or "")
            trace.append({"turn": obs.turn, "step": obs.step, "action": action})

            if kind == "finished":
                await self._sidecar_json(environment, "POST", "/v1/finish", {"answer": str(action.get("answer") or "Done")})
                break
            elif kind == "tool":
                nxt = await self._sidecar_json(
                    environment,
                    "POST",
                    "/v1/tool",
                    {
                        "tool_name": str(action.get("name") or ""),
                        "arguments": dict(action.get("args") or {}),
                        "is_new_turn": is_new,
                    },
                )
            elif kind == "gui":
                payload = {k: v for k, v in action.items() if k in ("action", "app", "x", "y", "text", "clear", "submit", "dy", "route")}
                payload["is_new_turn"] = is_new
                nxt = await self._sidecar_json(environment, "POST", "/v1/gui", payload)
            elif kind == "ask_user":
                nxt = await self._sidecar_json(
                    environment,
                    "POST",
                    "/v1/ask_user",
                    {"question": str(action.get("question") or ""), "is_new_turn": is_new},
                )
            elif kind == "request_handoff":
                nxt = await self._sidecar_json(
                    environment,
                    "POST",
                    "/v1/request_handoff",
                    {
                        "reason_type": str(action.get("reason_type") or ""),
                        "target_app": str(action.get("target_app") or ""),
                        "state_summary": str(action.get("state_summary") or ""),
                        "requested_action": str(action.get("requested_action") or ""),
                        "is_new_turn": is_new,
                    },
                )
            else:
                nxt = await self._sidecar_json(
                    environment,
                    "POST",
                    "/v1/gui",
                    {"action": "wait", "is_new_turn": is_new},
                )

            obs = _obs_from_dict(nxt)
            if is_new:
                turns += 1

        context.n_input_tokens = tot_in
        context.n_output_tokens = tot_out
        context.metadata = {"task_id": tid, "turns": turns, "steps": obs.step}
        (self.logs_dir / "mobileharbor_agent_trace.json").write_text(
            json.dumps(trace, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )


class MobileHarborFrontierV2Agent(MobileHarborNativeAgent):
    """Official Harbor 0.27+ BaseAgent running MobileHarbor-Frontier v2.0 Pure-GUI protocol.

    Usage:
      harbor run --dataset ./harbor_datasets/mobileharbor-frontier@2.0 \\
        --agent-import-path mobile_harbor.harbor_agent:MobileHarborFrontierV2Agent \\
        -m openai/gpt-6.2-astra
    """

    def __init__(self, logs_dir: Path, max_turns: int = 80, **kwargs: Any) -> None:
        super().__init__(logs_dir=logs_dir, max_turns=max_turns, **kwargs)

    @staticmethod
    def name() -> str:
        return "mobileharbor-frontier-v2"

    def version(self) -> str | None:
        return "2.0.0"

    async def run(
        self,
        instruction: str,
        environment: BaseEnvironment,
        context: AgentContext,
    ) -> None:
        activate_v2_zero_spoiler_prompt()
        model = (self.model_name or "gpt-6.2-astra").split("/")[-1]
        adapter = FrontierV2Adapter(
            model_name=model,
            base_url=self._base_url,
            api_key=self._api_key,
            reasoning_effort=self._reasoning_effort,
            keep_recent_images=self._keep_recent_images,
            coord_mode="raw_pixels",
        )

        init_data = await self._sidecar_json(environment, "GET", "/v1/observe?include_tools=false&include_screen=true")
        obs = _obs_from_dict(init_data)
        tid = str(init_data.get("task_id") or "harbor_v2_task")
        stub_pkg = TaskPackage(
            meta=TaskMetadata(
                task_id=tid,
                title=tid,
                quadrant="q1_long_horizon",
                max_turns=obs.max_turns or self._max_turns,
            ),
            task_dir=Path("/workspace"),
            instruction=instruction,
            world_module_path=Path("/dev/null"),
            oracle_module_path=Path("/dev/null"),
            verify_module_path=Path("/dev/null"),
        )
        adapter.reset(stub_pkg, ChannelMode.GUI_ONLY, obs)

        tot_in = 0
        tot_out = 0
        turns = 0
        trace: List[Dict[str, Any]] = []

        while not obs.done and turns < (obs.max_turns or self._max_turns):
            is_new = not adapter.has_pending_parallel_calls()
            action, meta = adapter.act(obs)
            tot_in += int(meta.get("prompt_tokens") or 0)
            tot_out += int(meta.get("completion_tokens") or 0)
            kind = str(action.get("kind") or "")
            trace.append({"turn": obs.turn, "step": obs.step, "action": action})

            if kind == "finished":
                await self._sidecar_json(environment, "POST", "/v1/finish", {"answer": str(action.get("answer") or "Done")})
                break
            elif kind == "gui":
                payload = {k: v for k, v in action.items() if k in ("action", "app", "x", "y", "text", "clear", "submit", "dy", "route")}
                payload["is_new_turn"] = is_new
                nxt = await self._sidecar_json(environment, "POST", "/v1/gui", payload)
            elif kind == "ask_user":
                nxt = await self._sidecar_json(
                    environment,
                    "POST",
                    "/v1/ask_user",
                    {"question": str(action.get("question") or ""), "is_new_turn": is_new},
                )
            elif kind == "request_handoff":
                nxt = await self._sidecar_json(
                    environment,
                    "POST",
                    "/v1/request_handoff",
                    {
                        "reason_type": str(action.get("reason_type") or ""),
                        "target_app": str(action.get("target_app") or ""),
                        "state_summary": str(action.get("state_summary") or ""),
                        "requested_action": str(action.get("requested_action") or ""),
                        "is_new_turn": is_new,
                    },
                )
            else:
                nxt = await self._sidecar_json(
                    environment,
                    "POST",
                    "/v1/gui",
                    {"action": "wait", "is_new_turn": is_new},
                )

            obs = _obs_from_dict(nxt)
            if is_new:
                turns += 1

        context.n_input_tokens = tot_in
        context.n_output_tokens = tot_out
        context.metadata = {"task_id": tid, "protocol_version": "2.0", "channel_mode": "gui_only", "turns": turns, "steps": obs.step}
        (self.logs_dir / "mobileharbor_agent_trace.json").write_text(
            json.dumps(trace, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
