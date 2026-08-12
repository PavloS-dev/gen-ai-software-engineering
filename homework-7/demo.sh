#!/usr/bin/env bash
# End-to-end demo: starts the 3 stage microservices + gateway, waits for them
# to come up, submits the full sample-transactions.json batch through the
# gateway's REST API, prints the results, and tears everything down.
#
# One command, zero manual steps:
#   ./demo.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

PYTHON="${PYTHON:-.venv/bin/python}"
if [ ! -x "$PYTHON" ]; then
  echo "No virtualenv found at .venv/ — set up first: see HOWTORUN.md §1" >&2
  exit 1
fi

mkdir -p logs
PIDS=()

cleanup() {
  echo
  echo "Shutting down services..."
  for pid in "${PIDS[@]:-}"; do
    kill "$pid" >/dev/null 2>&1 || true
  done
  wait 2>/dev/null || true
}
trap cleanup EXIT INT TERM

start_service() {
  local module="$1" port="$2" name="$3"
  "$PYTHON" -m uvicorn "$module" --port "$port" --log-level warning >"logs/${name}.log" 2>&1 &
  PIDS+=("$!")
}

wait_for_health() {
  local url="$1" name="$2" tries=0
  until curl -s -o /dev/null "$url"; do
    tries=$((tries + 1))
    if [ "$tries" -gt 40 ]; then
      echo "$name never became healthy — check logs/${name}.log" >&2
      exit 1
    fi
    sleep 0.25
  done
  echo "  ✓ $name is up ($url)"
}

echo "== Droids Final Project demo: dynamic microservices pipeline =="
echo
echo "Resetting shared/ ..."
find shared/input shared/processing shared/output shared/results -type f ! -name '.gitkeep' -delete 2>/dev/null || true
rm -f shared/audit.log

echo "Starting services..."
start_service "services.validator_service:app" 8001 "validator"
start_service "services.fraud_service:app" 8002 "fraud_detector"
start_service "services.compliance_service:app" 8003 "compliance"
start_service "services.rule_engine_service:app" 8004 "rule_engine"
start_service "gateway.app:app" 8080 "gateway"

echo "Waiting for health checks..."
wait_for_health "http://127.0.0.1:8001/health" "validator"
wait_for_health "http://127.0.0.1:8002/health" "fraud_detector"
wait_for_health "http://127.0.0.1:8003/health" "compliance"
wait_for_health "http://127.0.0.1:8004/health" "rule_engine"
wait_for_health "http://127.0.0.1:8080/health" "gateway"
echo

"$PYTHON" scripts/demo_client.py --gateway-url "http://127.0.0.1:8080"

echo "Full results: shared/results/  |  Gateway API: http://127.0.0.1:8080  |  Spec: config/pipeline-spec.json"
