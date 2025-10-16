#!/usr/bin/env bash
set -euo pipefail

if ! command -v docker-compose >/dev/null 2>&1; then
  echo "docker-compose is required on PATH" >&2
  exit 1
fi

LEAD_ID="lead-$(date +%s)"
LEAD_PAYLOAD=$(cat <<JSON
{
  "lead_id": "${LEAD_ID}",
  "name": "Alice",
  "email": "alice@example.com",
  "company": "TechCo",
  "message": "Looking to scale our platform deployment quickly",
  "submitted_at": "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
}
JSON
)

echo "==> Seeding sales discovery workflow definition"
docker-compose exec -T postgres psql -U orchestrator -d orchestrator < scripts/seed_sales_discovery.sql

echo "==> Submitting lead ${LEAD_ID}"
curl -s -X POST http://localhost:8000/leads \
  -H 'Content-Type: application/json' \
  -d "$LEAD_PAYLOAD" >/dev/null

sleep 3

echo "==> Waiting for human review task"
TASK_ID=""
for attempt in {1..20}; do
  TASK_ID=$(curl -s http://localhost:8080/human-tasks?limit=1 | \
    jq -r '.[0].id // ""')
  if [[ -n "$TASK_ID" ]]; then
    break
  fi
  sleep 2
done

if [[ -z "$TASK_ID" ]]; then
  echo "No human task surfaced" >&2
  exit 1
fi

echo "==> Completing human task $TASK_ID"
HUMAN_RESPONSE=$(cat <<JSON
{
  "response": {
    "action": "approved",
    "final_message": "Hi Alice, thanks for reaching out! Let's connect to explore how we can help you scale.",
    "notes": "Looks good"
  }
}
JSON
)
curl -s -X POST http://localhost:8080/human-tasks/${TASK_ID}/complete \
  -H 'Content-Type: application/json' \
  -d "$HUMAN_RESPONSE" >/dev/null

sleep 3

echo "==> Simulating customer booking a meeting"
preferred_slot=$(date -u -v+3d +%Y-%m-%dT15:00:00Z 2>/dev/null || date -u -d "+3 days" +%Y-%m-%dT15:00:00Z)
BOOKING_PAYLOAD=$(cat <<JSON
{
  "type": "user.booked_meeting",
  "payload": {
    "preferred_slots": ["${preferred_slot}"],
    "notes": "Looking forward"
  }
}
JSON
)
curl -s -X POST http://localhost:8000/leads/${LEAD_ID}/events \
  -H 'Content-Type: application/json' \
  -d "$BOOKING_PAYLOAD" >/dev/null

sleep 3

echo "==> Waiting for workflow completion"
STATUS=""
for attempt in {1..30}; do
  STATUS=$(docker-compose exec -T postgres psql -U orchestrator -d orchestrator -tAc \
    "SELECT status FROM workflow_runs WHERE external_ref='${LEAD_ID}' ORDER BY created_at DESC LIMIT 1;")
  STATUS=$(echo "$STATUS" | tr -d '[:space:]')
  if [[ "$STATUS" == "completed" ]]; then
    break
  fi
  sleep 2
done

if [[ "$STATUS" != "completed" ]]; then
  echo "Workflow did not complete (status=$STATUS)" >&2
  exit 1
fi

echo "Workflow completed for lead ${LEAD_ID}"

echo "==> Latest state snapshot"
docker-compose exec -T postgres psql -U orchestrator -d orchestrator -tAc \
  "SELECT current_state FROM workflow_runs WHERE external_ref='${LEAD_ID}' ORDER BY created_at DESC LIMIT 1;"
