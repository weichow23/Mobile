#!/usr/bin/env bash
set -euo pipefail
SIDECAR_URL="${MOBILEHARBOR_SIDECAR_URL:-http://phone-sidecar:8787}"
ADMIN_TOKEN="${MOBILEHARBOR_ADMIN_TOKEN:?MOBILEHARBOR_ADMIN_TOKEN must be set by Harbor solution phase}"
curl -sf -X POST \
  -H "Content-Type: application/json" \
  -H "X-Admin-Token: ${ADMIN_TOKEN}" \
  -d "{}" \
  "${SIDECAR_URL}/admin/solve_oracle"
echo
