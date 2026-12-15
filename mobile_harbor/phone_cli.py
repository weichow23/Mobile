#!/usr/bin/env python3
"""Zero-Leak Agent-Side `phone` CLI for MobileHarbor-Bench v1.0.

Installed inside the thin Harbor `main` agent container so any shell-capable agent
(Claude Code, OpenAI Codex CLI, Terminus, mini-swe-agent, OpenHands) can interact
with the isolated `phone-sidecar` simulator strictly over HTTP without ever having
access to `tasks/`, `world.py`, `test_verify.py`, `oracle.py`, or `reset/verify`.

Usage examples:
  phone observe --save-screen /tmp/screen.jpg --with-tools
  phone tools
  phone open-app slack
  phone tap 500 420
  phone type "hello" --clear
  phone scroll 400
  phone call mail__list_messages '{"limit": 20}'
  phone ask "Should I book the refundable rate?"
  phone handoff --reason FLAG_SECURE_SCREEN --app alipay --summary "..." --request "..."
  phone finish "Completed all requested actions."
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, Optional


def _default_url() -> str:
    return os.environ.get("MOBILEHARBOR_SIDECAR_URL", "http://phone-sidecar:8787").rstrip("/")


def _http_json(
    base_url: str,
    method: str,
    path: str,
    payload: Optional[Dict[str, Any]] = None,
    timeout: float = 120.0,
) -> Dict[str, Any]:
    url = f"{base_url}{path}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        sys.stderr.write(f"phone CLI HTTP {exc.code}: {body}\n")
        raise SystemExit(1)


def _emit_obs(obs: Dict[str, Any], save_screen: Optional[str]) -> None:
    b64 = obs.pop("screenshot_b64_jpeg", "")
    if b64 and save_screen:
        out_p = Path(save_screen)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_bytes(base64.b64decode(b64))
        obs["screenshot_saved_to"] = str(out_p)
    elif b64:
        obs["screenshot_available"] = True
    print(json.dumps(obs, ensure_ascii=False, indent=2))


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="phone", description="MobileHarbor Isolated Smartphone CLI")
    ap.add_argument("--sidecar-url", default=_default_url(), help="Isolated phone-sidecar HTTP URL")
    ap.add_argument("--save-screen", default=None, help="Save returned JPEG screenshot to path")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_obs = sub.add_parser("observe", help="Fetch current phone state and optional screenshot")
    p_obs.add_argument("--with-tools", action="store_true")

    sub.add_parser("tools", help="List currently visible app-native tool schemas")

    p_scr = sub.add_parser("screenshot", help="Save latest 360x800 JPEG screenshot to disk")
    p_scr.add_argument("--out", default="/tmp/phone_screen.jpg")

    p_open = sub.add_parser("open-app", help="Open an app by lowercase app_id")
    p_open.add_argument("app")
    p_open.add_argument("--route", default=None)

    p_tap = sub.add_parser("tap", help="Tap normalized [0..1000] viewport coordinates")
    p_tap.add_argument("x", type=float)
    p_tap.add_argument("y", type=float)

    p_type = sub.add_parser("type", help="Type text into the focused input field")
    p_type.add_argument("text")
    p_type.add_argument("--clear", action="store_true")
    p_type.add_argument("--submit", action="store_true")

    p_scrll = sub.add_parser("scroll", help="Scroll vertically by dy pixels (positive=down)")
    p_scrll.add_argument("dy", type=float)

    sub.add_parser("back", help="Press Android back button")
    sub.add_parser("home", help="Return to home screen")
    sub.add_parser("wait", help="Wait one beat for UI updates")

    p_call = sub.add_parser("call", help="Invoke an app-native tool with JSON arguments")
    p_call.add_argument("tool_name")
    p_call.add_argument("args_json", nargs="?", default="{}")

    p_ask = sub.add_parser("ask", help="Ask the user a clarifying question")
    p_ask.add_argument("question")

    p_ho = sub.add_parser("handoff", help="Request human handoff at an OS security boundary")
    p_ho.add_argument("--reason", required=True)
    p_ho.add_argument("--app", required=True)
    p_ho.add_argument("--summary", required=True)
    p_ho.add_argument("--request", required=True)

    p_fin = sub.add_parser("finish", help="Terminate episode and report final summary")
    p_fin.add_argument("answer", nargs="?", default="Done")

    ns = ap.parse_args(argv)
    url = ns.sidecar_url.rstrip("/")

    if ns.cmd == "observe":
        qs = f"?include_tools={'true' if ns.with_tools else 'false'}&include_screen={'true' if ns.save_screen else 'false'}"
        obs = _http_json(url, "GET", f"/v1/observe{qs}")
        _emit_obs(obs, ns.save_screen)
        return 0
    if ns.cmd == "tools":
        print(json.dumps(_http_json(url, "GET", "/v1/tools"), ensure_ascii=False, indent=2))
        return 0
    if ns.cmd == "screenshot":
        req = urllib.request.Request(f"{url}/v1/screenshot.jpg", method="GET")
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(req, timeout=60.0) as resp:
            out_p = Path(ns.out)
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_bytes(resp.read())
        print(json.dumps({"screenshot_saved_to": str(Path(ns.out))}))
        return 0
    if ns.cmd == "open-app":
        obs = _http_json(url, "POST", "/v1/gui", {"action": "open_app", "app": ns.app, "route": ns.route})
        _emit_obs(obs, ns.save_screen)
        return 0
    if ns.cmd == "tap":
        obs = _http_json(url, "POST", "/v1/gui", {"action": "tap", "x": ns.x, "y": ns.y})
        _emit_obs(obs, ns.save_screen)
        return 0
    if ns.cmd == "type":
        obs = _http_json(url, "POST", "/v1/gui", {"action": "type", "text": ns.text, "clear": ns.clear, "submit": ns.submit})
        _emit_obs(obs, ns.save_screen)
        return 0
    if ns.cmd == "scroll":
        obs = _http_json(url, "POST", "/v1/gui", {"action": "scroll", "dy": ns.dy})
        _emit_obs(obs, ns.save_screen)
        return 0
    if ns.cmd in ("back", "home", "wait"):
        obs = _http_json(url, "POST", "/v1/gui", {"action": ns.cmd})
        _emit_obs(obs, ns.save_screen)
        return 0
    if ns.cmd == "call":
        try:
            args = json.loads(ns.args_json)
        except json.JSONDecodeError as exc:
            sys.stderr.write(f"Invalid JSON arguments: {exc}\n")
            return 2
        obs = _http_json(url, "POST", "/v1/tool", {"tool_name": ns.tool_name, "arguments": args})
        _emit_obs(obs, ns.save_screen)
        return 0
    if ns.cmd == "ask":
        obs = _http_json(url, "POST", "/v1/ask_user", {"question": ns.question})
        _emit_obs(obs, ns.save_screen)
        return 0
    if ns.cmd == "handoff":
        obs = _http_json(
            url,
            "POST",
            "/v1/request_handoff",
            {
                "reason_type": ns.reason,
                "target_app": ns.app,
                "state_summary": ns.summary,
                "requested_action": ns.request,
            },
        )
        _emit_obs(obs, ns.save_screen)
        return 0
    if ns.cmd == "finish":
        res = _http_json(url, "POST", "/v1/finish", {"answer": ns.answer})
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
