#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec python3 "${SCRIPT_DIR}/grader.py" "c2_04_silent_meituan_cainiao_keep_tbsg_gui_rollback"
