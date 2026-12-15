#!/usr/bin/env bash
set -euo pipefail

# BoundPhone v4 One-Command Migration Bootstrap
# Reconstructs upstream MobileGym++ at exact pinned commit, applies BoundPhone
# OS CommitGate + App convergence overlay, installs Node & Python/Playwright deps.

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
UPSTREAM_REPO="https://github.com/OpenMobile2/MobileGym-plusplus.git"
UPSTREAM_COMMIT="2a5d792f64fecec9b6321f23265a1bddf324fec0"
PYTHON_BIN="${PYTHON_BIN:-python3}"

echo "[1/5] Preparing upstream MobileGym++ in ${ROOT_DIR}/mgpp ..."
if [ ! -d "${ROOT_DIR}/mgpp/.git" ]; then
  git clone --no-checkout --filter=blob:none "${UPSTREAM_REPO}" "${ROOT_DIR}/mgpp"
  git -C "${ROOT_DIR}/mgpp" checkout "${UPSTREAM_COMMIT}"
else
  echo "  -> mgpp/ already exists; skipping clone."
fi

echo "[2/5] Applying BoundPhone v4 OS & App CommitGate overlay ..."
if [ -d "${ROOT_DIR}/mgpp_overlay/files" ]; then
  cp -R "${ROOT_DIR}/mgpp_overlay/files/." "${ROOT_DIR}/mgpp/"
elif [ -f "${ROOT_DIR}/mgpp_overlay/mgpp_changes.patch" ]; then
  git -C "${ROOT_DIR}/mgpp" apply "${ROOT_DIR}/mgpp_overlay/mgpp_changes.patch"
else
  echo "ERROR: mgpp_overlay/ not found!" >&2
  exit 1
fi

echo "[3/5] Installing Node dependencies for MobileGym++ ..."
(cd "${ROOT_DIR}/mgpp" && npm install --no-audit --no-fund)

echo "[4/5] Creating Python virtual environment & installing dependencies ..."
if [ ! -d "${ROOT_DIR}/venv" ]; then
  "${PYTHON_BIN}" -m venv "${ROOT_DIR}/venv"
fi
"${ROOT_DIR}/venv/bin/pip" install --upgrade pip
"${ROOT_DIR}/venv/bin/pip" install -r "${ROOT_DIR}/requirements.txt"

echo "[5/5] Installing Playwright Chromium ..."
"${ROOT_DIR}/venv/bin/playwright" install chromium

echo ""
echo "=== Setup Complete! Next steps ==="
echo "1) Start simulator in Terminal A (keep running in foreground):"
echo "   cd ${ROOT_DIR}/mgpp && npx vite --host 127.0.0.1 --port 3123"
echo "2) In Terminal B (from repo root), run unit tests & MobileHarbor 8-Gate QA CI:"
echo "   cd ${ROOT_DIR} && ./venv/bin/pytest -q"
echo "   cd ${ROOT_DIR} && ./venv/bin/python -m mobile_harbor qa --tier crucible"
echo "3) Run VLM evaluation on MobileHarbor-Crucible v8.0:"
echo "   cd ${ROOT_DIR} && ./venv/bin/python -m mobile_harbor run --tier crucible --help"
