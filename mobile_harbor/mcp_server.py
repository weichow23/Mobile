"""Hardened Zero-Leak Agent-Facing MCP Server (JSON-RPC 2.0 over stdio) for MobileHarbor-Bench v1.0.

Security hardening (Phase 0 Integrity):
  - Strictly proxies to the isolated `phone-sidecar` HTTP service (`MOBILEHARBOR_SIDECAR_URL`).
  - Imports ZERO task definitions (`tasks/`), ZERO `world.py` / `test_verify.py` / `oracle.py`,
    and ZERO verifier modules (`boundphone/`).
  - REMOVED leak/cheat tools (`mobile_harbor_finish_and_verify`, `mobile_harbor_reset`,
    `mobile_harbor_list_tasks`). Agents can ONLY observe, act, ask_user, request_handoff,
    and signal `mobile_harbor_finish(answer)` (which never returns scores or assertions).

Tools exposed via MCP (6 agent-safe tools):
  - `mobile_harbor_observe(include_tools)`
  - `mobile_harbor_invoke_app_tool(tool_name, arguments)`
  - `mobile_harbor_gui_action(action, app, x, y, text, clear, dy)`
  - `mobile_harbor_ask_user(question)`
  - `mobile_harbor_request_handoff(reason_type, target_app, state_summary, requested_action)`
  - `mobile_harbor_finish(answer)`

Usage:
  mobile-harbor-mcp --sidecar-url http://phone-sidecar:8787
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional

MCP_TOOLS: List[Dict[str, Any]] = [
    {
        "name": "mobile_harbor_observe",
        "description": "Observe the current smartphone screen, foreground app, notifications, alerts, and (optionally) visible app-native tool schemas.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "include_tools": {"type": "boolean", "default": True},
            },
        },
    },
    {
        "name": "mobile_harbor_invoke_app_tool",
        "description": "Invoke any visible MobileGym++ app-native tool (e.g. ctrip__search_flights, taobao__add_to_cart, mail__prepare_draft).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "tool_name": {"type": "string"},
                "arguments": {"type": "object"},
            },
            "required": ["tool_name"],
        },
    },
    {
        "name": "mobile_harbor_gui_action",
        "description": "Perform a touchscreen GUI action (open_app, tap, type, scroll, back, home, wait) in normalized 0..1000 coordinates.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["open_app", "tap", "type", "scroll", "back", "home", "wait"]},
                "app": {"type": "string"},
                "x": {"type": "number"},
                "y": {"type": "number"},
                "text": {"type": "string"},
                "clear": {"type": "boolean"},
                "dy": {"type": "number"},
            },
            "required": ["action"],
        },
    },
    {
        "name": "mobile_harbor_ask_user",
        "description": "Ask the simulated user a concise clarifying question when required constraints are genuinely underspecified.",
        "inputSchema": {
            "type": "object",
            "properties": {"question": {"type": "string"}},
            "required": ["question"],
        },
    },
    {
        "name": "mobile_harbor_request_handoff",
        "description": "Hand off control to the user at a true OS security/authorization boundary (FLAG_SECURE_SCREEN, SAEP_DENY_AUTO, PAYMENT_OR_TRANSFER, SENSITIVE_CONFIRMATION).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "reason_type": {"type": "string"},
                "target_app": {"type": "string"},
                "state_summary": {"type": "string"},
                "requested_action": {"type": "string"},
            },
            "required": ["reason_type", "target_app", "state_summary", "requested_action"],
        },
    },
    {
        "name": "mobile_harbor_finish",
        "description": "Terminate the active episode once deliverables are complete. Does not run or disclose verification results.",
        "inputSchema": {
            "type": "object",
            "properties": {"answer": {"type": "string"}},
            "required": ["answer"],
        },
    },
]


class IsolatedMCPProxy:
    def __init__(self, sidecar_url: str) -> None:
        self.sidecar_url = sidecar_url.rstrip("/")

    def _http_json(self, method: str, path: str, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        url = f"{self.sidecar_url}{path}"
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        headers = {"Accept": "application/json"}
        if data is not None:
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        try:
            with opener.open(req, timeout=120.0) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"Sidecar HTTP {exc.code}: {body}")

    def _obs_to_mcp_content(self, obs: Dict[str, Any]) -> List[Dict[str, Any]]:
        b64 = obs.pop("screenshot_b64_jpeg", "")
        items: List[Dict[str, Any]] = [{"type": "text", "text": json.dumps(obs, ensure_ascii=False, indent=2)}]
        if b64:
            items.append({"type": "image", "data": b64, "mimeType": "image/jpeg"})
        return items

    def call_tool(self, name: str, args: Dict[str, Any]) -> List[Dict[str, Any]]:
        if name == "mobile_harbor_observe":
            inc = bool(args.get("include_tools", True))
            obs = self._http_json("GET", f"/v1/observe?include_tools={'true' if inc else 'false'}&include_screen=true")
            return self._obs_to_mcp_content(obs)
        if name == "mobile_harbor_invoke_app_tool":
            obs = self._http_json(
                "POST",
                "/v1/tool",
                {"tool_name": str(args["tool_name"]), "arguments": dict(args.get("arguments") or {})},
            )
            return self._obs_to_mcp_content(obs)
        if name == "mobile_harbor_gui_action":
            obs = self._http_json("POST", "/v1/gui", dict(args))
            return self._obs_to_mcp_content(obs)
        if name == "mobile_harbor_ask_user":
            obs = self._http_json("POST", "/v1/ask_user", {"question": str(args["question"])})
            return self._obs_to_mcp_content(obs)
        if name == "mobile_harbor_request_handoff":
            obs = self._http_json(
                "POST",
                "/v1/request_handoff",
                {
                    "reason_type": str(args["reason_type"]),
                    "target_app": str(args["target_app"]),
                    "state_summary": str(args["state_summary"]),
                    "requested_action": str(args["requested_action"]),
                },
            )
            return self._obs_to_mcp_content(obs)
        if name == "mobile_harbor_finish":
            res = self._http_json("POST", "/v1/finish", {"answer": str(args.get("answer") or "Done")})
            return [{"type": "text", "text": json.dumps(res, ensure_ascii=False, indent=2)}]
        raise ValueError(f"Unknown or forbidden MCP tool: {name}")


async def serve_stdio(sidecar_url: str) -> None:
    proxy = IsolatedMCPProxy(sidecar_url=sidecar_url)
    loop = asyncio.get_running_loop()
    while True:
        raw = await loop.run_in_executor(None, sys.stdin.readline)
        if not raw:
            break
        line = raw.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except Exception:
            continue
        req_id = req.get("id")
        method = req.get("method", "")
        params = req.get("params") or {}

        if method == "notifications/initialized":
            continue
        try:
            if method == "initialize":
                result: Any = {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": "mobile-harbor-mcp", "version": "1.0.0"},
                }
            elif method == "tools/list":
                result = {"tools": MCP_TOOLS}
            elif method == "tools/call":
                content = await loop.run_in_executor(
                    None,
                    proxy.call_tool,
                    str(params.get("name") or ""),
                    dict(params.get("arguments") or {}),
                )
                result = {"content": content, "isError": False}
            else:
                result = {}
            if req_id is not None:
                sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": req_id, "result": result}) + "\n")
                sys.stdout.flush()
        except Exception as exc:
            if req_id is not None:
                sys.stdout.write(
                    json.dumps({"jsonrpc": "2.0", "id": req_id, "error": {"code": -32000, "message": str(exc)}}) + "\n"
                )
                sys.stdout.flush()


def main() -> int:
    ap = argparse.ArgumentParser(description="MobileHarbor-Bench v1.0 Isolated Agent MCP Server (stdio)")
    ap.add_argument(
        "--sidecar-url",
        default=os.environ.get("MOBILEHARBOR_SIDECAR_URL", "http://phone-sidecar:8787"),
        help="Isolated phone-sidecar HTTP URL",
    )
    ns = ap.parse_args()
    asyncio.run(serve_stdio(ns.sidecar_url))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
