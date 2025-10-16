#!/usr/bin/env bash

set -euo pipefail

# Allows overrides via env vars:
#   KAFKA_BOOTSTRAP_SERVERS - broker bootstrap string (default localhost:9092)
#   KAFKA_CONTAINER         - container name/id to exec into (auto-detected otherwise)
BOOTSTRAP="${KAFKA_BOOTSTRAP_SERVERS:-localhost:9092}"
CONTAINER_NAME="${KAFKA_CONTAINER:-}"

if [[ -z "$CONTAINER_NAME" ]]; then
  CONTAINER_NAME="$(docker ps --format '{{.Names}}' | grep -m1 'kafka' || true)"
fi

if [[ -z "$CONTAINER_NAME" ]]; then
  echo "Kafka container not found. Set KAFKA_CONTAINER=container_name or ensure Docker compose is running." >&2
  exit 1
fi

TOPICS=(
  "workflow.triggered"
  "task.requested"
  "task.completed"
  "lead.submitted"
  "agent.reasoning.requested"
  "agent.reasoning.completed"
  "agentic.task.requested"
  "agentic.task.completed"
  "human.input.requested"
  "human.input.completed"
  "user.booked_meeting"
  "workflow.sales_discovery.completed"
  "system.audit"
)

for t in "${TOPICS[@]}"; do
  docker exec -i "$CONTAINER_NAME" \
    kafka-topics --bootstrap-server "$BOOTSTRAP" \
    --topic "$t" \
    --create \
    --if-not-exists \
    --partitions 6 \
    --replication-factor 1 || true
  echo "Ensured topic $t"
done
