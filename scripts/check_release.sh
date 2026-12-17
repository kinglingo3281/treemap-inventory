#!/usr/bin/env bash
# Read-only endpoint smoke check, not a claim of completed geospatial analysis.
set -u
BACKEND="${TREEMAP_BACKEND:-http://localhost:8001}"
FRONTEND="${TREEMAP_FRONTEND:-http://127.0.0.1:8001}"
failed=0
printf '\nTreeMap AI endpoint smoke checks\n'
for url in "$BACKEND/api/health" "$FRONTEND/"; do
  printf 'GET %s -> ' "$url"
  code=$(curl -L -sS -o /dev/null --max-time 8 -w '%{http_code}' "$url" 2>/dev/null) || code=000
  printf 'HTTP %s\n' "$code"
  if [[ "$code" != 200 ]]; then failed=1; fi
done
printf '\nA successful health probe does NOT prove tree predictions are real; inspect outputs and provenance.\n'
exit "$failed"
