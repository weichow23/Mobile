#!/usr/bin/env python3
"""Clean-Room CC BY-NC 4.0 Data Stripper for MobileHarbor Sidecar Builds.

Upstream MobileGym++ (`mgpp`) is dual-licensed:
  - Source code: Apache-2.0
  - Bundled demo data (`apps/*/data`, `apps/*/assets`, `public/`): CC BY-NC 4.0

Because 64/64 MobileHarbor-Frontier tasks inject their own Apache-2.0 synthetic worlds
at episode start (`localize_common_en` + `inject_*`), this script safely replaces all
CC BY-NC 4.0 third-party dataset items and demo media inside a staged `mgpp` checkout
with minimal Apache-2.0 structural skeletons while keeping TypeScript imports valid.

Usage:
  # Audit what would be stripped (zero mutations to local workspace):
  ./venv/bin/python scripts/strip_nc_data.py --mgpp-dir mgpp --dry-run

  # Strip inside an isolated container build (Dockerfile.sidecar):
  python scripts/strip_nc_data.py --mgpp-dir /sidecar/mgpp --apply
"""

from __future__ import annotations

import argparse
import base64
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Set

# Minimal Apache-2.0 clean-room 1x1 transparent image placeholders (zero upstream bytes)
_PLACEHOLDER_PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII="
)
_PLACEHOLDER_GIF = base64.b64decode("R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7")
_PLACEHOLDER_WEBP = base64.b64decode("UklGRh4AAABXRUJQVlA4TBEAAAAvAAAAAAfQ//73v/+BiOh/AAA=")
_PLACEHOLDER_JPG = base64.b64decode(
    "/9j/4AAQSkZJRgABAQEASABIAAD/2wBDAP//////////////////////////////////////////////////////////////////////////////////////wgALCAABAAEBAREA/8QAFBABAAAAAAAAAAAAAAAAAAAAAP/aAAgBAQABPxA="
)

_IMPORT_RE = re.compile(r"""(?:from\s+|import\s*\(?|require\s*\()\s*['"]([^'"]+\.(?:png|jpe?g|webp|gif|mp4|mp3|wav|avif))['"]""", re.I)


def _find_static_media_imports(mgpp_dir: Path) -> Set[Path]:
    """Return resolved absolute paths of all media files statically imported by TS/TSX/JS/CSS."""
    refs: Set[Path] = set()
    for ext in ("*.ts", "*.tsx", "*.js", "*.jsx", "*.css"):
        for src in mgpp_dir.rglob(ext):
            if "node_modules" in src.parts or "dist" in src.parts:
                continue
            try:
                txt = src.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue
            for m in _IMPORT_RE.finditer(txt):
                rel = m.group(1)
                if rel.startswith("."):
                    cand = (src.parent / rel).resolve()
                    refs.add(cand)
    return refs


def _placeholder_bytes(ext: str) -> bytes:
    e = ext.lower()
    if e == ".png":
        return _PLACEHOLDER_PNG
    if e == ".webp":
        return _PLACEHOLDER_WEBP
    if e == ".gif":
        return _PLACEHOLDER_GIF
    if e in (".jpg", ".jpeg"):
        return _PLACEHOLDER_JPG
    return b""

# 11 active mgpp/apps directories touched by MobileHarbor-Frontier @2.1/@2.3
# (plus OS built-ins Calendar, Clock, Gallery, Notes which live outside apps/).
ACTIVE_APPS = {
    "Alipay",
    "Cainiao",
    "Dida",
    "GoogleDrive",
    "Jingdong",
    "Kapi",
    "Mail",
    "Railway12306",
    "Slack",
    "TaobaoShangou",
    "Wechat",
}

# Structural keys whose non-empty shape UI reducers expect at boot (sanitized to minimal
# Apache-2.0 placeholders rather than emptied to []).
PRESERVE_STRUCT_KEYS = {
    "user",
    "userInfo",
    "account",
    "accounts",
    "auth",
    "balance",
    "settings",
    "storage",
    "workspace",
    "sections",
    "ledgers",
    "currentLedgerId",
    "categories",
    "budget",
    "lists",
    "stats",
    "status",
    "unread",
    "notify",
    "view",
    "sort",
    "searchSort",
    "searchFilters",
    "language",
    "baseTs",
    "city",
    "from",
    "to",
    "quickActionIds",
    "mainServiceIds",
    "commonServiceIds",
    "financeServiceIds",
    "myServicesListIds",
    "myServicesGridIds",
    "myCivicServiceIds",
    "amountVisible",
    "topCardView",
    "signedToday",
}

MEDIA_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".mp4", ".mp3", ".wav", ".avif"}


def _sanitize_json_value(key: str, val: Any, depth: int = 0, app_name: str = "") -> Any:
    if app_name == "Mail" and key == "accounts" and isinstance(val, list) and val:
        # Minimal Apache-2.0 synthetic mail account skeleton matching `inject_mail_draft(account_id="school")`
        return [
            {
                "id": "school",
                "label": "stu.example.edu.cn",
                "address": "alex@stu.example.edu.cn",
                "displayName": "Alex Chen",
            }
        ]
    if app_name == "TaobaoShangou" and key == "shops" and isinstance(val, list) and val:
        # Minimal Apache-2.0 synthetic store stub matching injected event-supply carts (`s_lusen`)
        return [
            {
                "id": "s_lusen",
                "name": "Lusen Event Supply",
                "fullName": "Lusen Event Supply",
                "type": "market",
                "rating": 4.8,
                "deliveryFee": 0,
                "deliveryFeeOrig": 0,
                "minOrder": 0,
                "deliveryMinutes": 30,
                "distanceKm": 1.0,
                "logo": "",
                "promos": [],
            }
        ]
    if key in PRESERVE_STRUCT_KEYS:
        return val
    if isinstance(val, list):
        return []
    if isinstance(val, dict):
        # Preserve small nested schema objects (so `data.foo.items.map(...)` resolves to `[].map(...)`)
        # while stripping large entity dictionaries (>40 keys, e.g. ID-keyed catalog maps).
        if depth < 4 and 0 < len(val) <= 40:
            return {k: _sanitize_json_value(k, v, depth + 1, app_name=app_name) for k, v in val.items()}
        return {}
    if isinstance(val, str) and len(val) > 120:
        return ""
    return val


def strip_mgpp_tree(mgpp_dir: Path, apply: bool = False) -> Dict[str, Any]:
    apps_dir = mgpp_dir / "apps"
    if not apps_dir.is_dir():
        raise SystemExit(f"Not a valid mgpp directory (missing apps/): {mgpp_dir}")

    static_imports = _find_static_media_imports(mgpp_dir)

    stats: Dict[str, Any] = {
        "mgpp_dir": str(mgpp_dir),
        "mode": "apply" if apply else "dry_run",
        "active_apps_count": len(ACTIVE_APPS),
        "media_files_removed": 0,
        "media_files_stubbed": 0,
        "media_bytes_removed": 0,
        "json_files_sanitized": 0,
        "json_bytes_before": 0,
        "json_bytes_after": 0,
        "unused_apps_stripped": [],
    }

    for app_path in sorted(apps_dir.iterdir()):
        if not app_path.is_dir():
            continue
        is_active = app_path.name in ACTIVE_APPS
        if not is_active:
            stats["unused_apps_stripped"].append(app_path.name)

        # 1. Remove/stub third-party NC media files inside apps/*/assets and apps/*/data
        for sub in ("assets", "data"):
            sp = app_path / sub
            if not sp.is_dir():
                continue
            for f in sorted(sp.rglob("*")):
                if not f.is_file():
                    continue
                if f.suffix.lower() in MEDIA_EXTS:
                    sz = f.stat().st_size
                    if f.resolve() in static_imports:
                        stub = _placeholder_bytes(f.suffix)
                        stats["media_files_stubbed"] += 1
                        stats["media_bytes_removed"] += max(0, sz - len(stub))
                        if apply:
                            f.write_bytes(stub)
                    else:
                        stats["media_files_removed"] += 1
                        stats["media_bytes_removed"] += sz
                        if apply:
                            f.unlink()
                elif f.suffix.lower() in (".jsonl", ".txt") and not is_active:
                    sz = f.stat().st_size
                    if sz > 1024:
                        stats["json_bytes_before"] += sz
                        stats["json_files_sanitized"] += 1
                        if apply:
                            f.write_bytes(b"")
                elif f.suffix.lower() == ".json":
                    raw = f.read_bytes()
                    stats["json_bytes_before"] += len(raw)
                    try:
                        data = json.loads(raw.decode("utf-8"))
                    except Exception:
                        continue
                    if isinstance(data, dict):
                        cleaned = {k: _sanitize_json_value(k, v, app_name=app_path.name) for k, v in data.items()}
                    elif isinstance(data, list):
                        cleaned = []
                    else:
                        cleaned = data
                    out_bytes = (json.dumps(cleaned, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
                    stats["json_bytes_after"] += len(out_bytes)
                    stats["json_files_sanitized"] += 1
                    if apply:
                        f.write_bytes(out_bytes)

    # 2. Strip third-party media inside mgpp/public/ (excluding favicon/manifest)
    pub_dir = mgpp_dir / "public"
    if pub_dir.is_dir():
        for f in sorted(pub_dir.rglob("*")):
            if f.is_file() and f.suffix.lower() in MEDIA_EXTS and "favicon" not in f.name.lower():
                sz = f.stat().st_size
                stats["media_files_removed"] += 1
                stats["media_bytes_removed"] += sz
                if apply:
                    f.unlink()

    stats["total_bytes_reclaimed"] = (
        stats["media_bytes_removed"] + max(0, stats["json_bytes_before"] - stats["json_bytes_after"])
    )
    stats["total_mb_reclaimed"] = round(stats["total_bytes_reclaimed"] / (1024 * 1024), 2)

    if apply:
        (mgpp_dir / "APACHE_CLEAN_MANIFEST.json").write_text(
            json.dumps(stats, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
    return stats


def main() -> int:
    ap = argparse.ArgumentParser(description="Strip CC BY-NC 4.0 demo data from a staged mgpp checkout")
    ap.add_argument("--mgpp-dir", type=Path, required=True)
    ap.add_argument("--apply", action="store_true", help="Actually mutate files (default is dry-run)")
    ap.add_argument("--dry-run", action="store_true", help="Report exact bytes/files that would be stripped")
    args = ap.parse_args()

    res = strip_mgpp_tree(args.mgpp_dir, apply=bool(args.apply and not args.dry_run))
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
