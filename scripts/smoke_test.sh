#!/usr/bin/env bash
# Smoke tests against a running TaskFlow API (Kind in CI, or local).
# Usage: scripts/smoke_test.sh [base_url]     (default http://localhost:8000)
# Exits non-zero on the first unexpected HTTP status.
# It also leaves tasks #1..#12 in the store so the DAST scan sees real 200 responses.
set -euo pipefail

BASE_URL="${1:-http://localhost:8000}"
JSON="Content-Type: application/json"

check() {  # check <expected_status> <method> <path> [json_body]
  local expected="$1" method="$2" path="$3" body="${4:-}"
  local status
  if [[ -n "$body" ]]; then
    status=$(curl -s -o /dev/null -w '%{http_code}' -X "$method" -H "$JSON" -d "$body" "$BASE_URL$path")
  else
    status=$(curl -s -o /dev/null -w '%{http_code}' -X "$method" "$BASE_URL$path")
  fi
  if [[ "$status" != "$expected" ]]; then
    echo "FAIL  $method $path -> $status (expected $expected)"
    exit 1
  fi
  echo "ok    $method $path -> $status"
}

check 200 GET    /health
check 200 GET    /
check 201 POST   /tasks          '{"title":"Smoke test task","description":"created by CI"}'
check 200 GET    /tasks
check 200 GET    /tasks/1
check 200 PUT    /tasks/1        '{"title":"Smoke test task","completed":true}'
check 404 GET    /tasks/999999
check 422 POST   /tasks          '{"title":"   "}'
check 422 POST   /tasks          '{"description":"missing title"}'
check 204 DELETE /tasks/1
check 404 GET    /tasks/1
for i in $(seq 1 12); do
  check 201 POST /tasks "{\"title\":\"Seed task $i\"}" > /dev/null
done
check 200 GET    /tasks/10
check 200 GET    /docs
check 200 GET    /openapi.json

curl -s "$BASE_URL/metrics" | grep -q '^http_requests_total{' \
  && echo "ok    GET /metrics exposes http_requests_total" \
  || { echo "FAIL  /metrics does not expose http_requests_total"; exit 1; }

echo "All smoke tests passed against $BASE_URL"
