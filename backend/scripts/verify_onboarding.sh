#!/usr/bin/env bash
set -euo pipefail

if ! command -v docker-compose >/dev/null 2>&1; then
  echo "docker-compose is required on PATH" >&2
  exit 1
fi

REQ_BODY='{"workflow_id":"11111111-1111-1111-1111-111111111111","input":{"user_id":"user-123","email":"onboardee@example.com"}}'

response=$(curl -s -o /dev/null -w "%{http_code}" -X POST http://localhost:8000/runs \
  -H 'Content-Type: application/json' \
  -d "$REQ_BODY")

if [[ "$response" != "200" ]]; then
  echo "Run trigger failed with status $response" >&2
  exit 1
fi

echo "Run triggered; waiting for workflow to finish..."

if ! docker-compose exec -T postgres psql -U orchestrator -d orchestrator -c "" &>/dev/null; then
  echo "Could not connect to Postgres via docker-compose exec" >&2
  exit 1
fi

retries=30
sleep_interval=2

while (( retries > 0 )); do
  status=$(docker-compose exec -T postgres psql -U orchestrator -d orchestrator -tAc "SELECT status FROM workflow_runs ORDER BY created_at DESC LIMIT 1;")
  status=$(echo "$status" | tr -d '[:space:]')
  if [[ "$status" == "completed" ]]; then
    echo "Workflow completed"
    break
  fi
  sleep "$sleep_interval"
  ((retries--))
  echo "Waiting... (status=$status)"
done

if [[ "$status" != "completed" ]]; then
  echo "Workflow did not reach completed status" >&2
  exit 1
fi

run_row=$(docker-compose exec -T postgres psql -U orchestrator -d orchestrator -tAc "SELECT id, workflow_id, status FROM workflow_runs ORDER BY created_at DESC LIMIT 1;")

echo "Latest workflow run: $run_row"

echo "Node run history:"
docker-compose exec -T postgres psql -U orchestrator -d orchestrator -c "SELECT node_id, status, input, output FROM node_runs ORDER BY created_at DESC LIMIT 10;"

