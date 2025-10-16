#!/usr/bin/env bash
# scripts/run_local_demo.sh
# Creates a demo onboarding workflow + one email node and triggers a run.
# Assumptions:
#  - docker-compose is up and running
#  - Postgres service name is 'postgres' (as in docker-compose.yml)
#  - Orchestrator is accessible at http://localhost:8000
#  - API dashboard is accessible at http://localhost:8080 (optional)
set -euo pipefail

# Configurable values
WORKFLOW_ID="11111111-1111-1111-1111-111111111111"
START_NODE_ID="22222222-2222-2222-2222-222222222222"
WORKFLOW_NAME="onboarding-demo-workflow"
START_NODE_NAME="send-welcome-email"

POSTGRES_SERVICE="${POSTGRES_SERVICE:-postgres}"
POSTGRES_USER="${POSTGRES_USER:-orchestrator}"
POSTGRES_DB="${POSTGRES_DB:-orchestrator}"

ORCHESTRATOR_URL="${ORCHESTRATOR_URL:-http://localhost:8000}"
API_DASHBOARD_URL="${API_DASHBOARD_URL:-http://localhost:8080}"

echo "=== Demo script: create workflow & node in Postgres and trigger a run ==="
echo "Using orchestrator: ${ORCHESTRATOR_URL}"
echo "Using postgres service: ${POSTGRES_SERVICE}"

# Wait helper - wait until Postgres accepts connections
echo "Waiting for Postgres to be ready..."
until docker-compose exec -T "${POSTGRES_SERVICE}" pg_isready -U "${POSTGRES_USER}" >/dev/null 2>&1; do
  sleep 1
done
echo "Postgres is ready."

# Insert workflow and node via psql
echo "Inserting demo workflow and node into database..."
docker-compose exec -T "${POSTGRES_SERVICE}" psql -U "${POSTGRES_USER}" -d "${POSTGRES_DB}" -v ON_ERROR_STOP=1 <<SQL
-- create workflow if not exists (id, name, spec)
INSERT INTO workflows (id, name, spec)
VALUES ('${WORKFLOW_ID}', '${WORKFLOW_NAME}', '{"description":"Onboarding demo"}')
ON CONFLICT (id) DO NOTHING;

-- create start node (task node expected to be handled by email-worker)
INSERT INTO nodes (id, workflow_id, type, name, config)
VALUES ('${START_NODE_ID}', '${WORKFLOW_ID}', 'task', '${START_NODE_NAME}', '{"note":"email task node"}')
ON CONFLICT (id) DO NOTHING;

-- ensure there's no existing connections for simplicity; this demo has a single node
SQL

echo "Workflow and node inserted."

# Trigger run with email payload as "input" so orchestrator will forward it to the start node
EMAIL_TO="${EMAIL_TO:-newuser@example.com}"
EMAIL_SUBJECT="${EMAIL_SUBJECT:-Welcome to our service}"
EMAIL_BODY="${EMAIL_BODY:-Hi there,\\n\\nWelcome to our platform! We are excited to have you.\\n\\nBest,\\nTeam}"

echo "Triggering run for workflow ${WORKFLOW_ID} (email -> ${EMAIL_TO})..."
TRIGGER_RESPONSE=$(curl -s -X POST "${ORCHESTRATOR_URL}/runs" \
  -H "Content-Type: application/json" \
  -d @- <<JSON
{
  "workflow_id": "${WORKFLOW_ID}",
  "input": {
    "task_type": "send_email",
    "to": "${EMAIL_TO}",
    "subject": "${EMAIL_SUBJECT}",
    "body": "${EMAIL_BODY}"
  }
}
JSON
)

echo "Trigger response:"
echo "${TRIGGER_RESPONSE}"

# Give orchestrator + worker a short time to process
echo "Waiting 3s for orchestrator to process and emit task.requested..."
sleep 3

# Optionally read run list from API dashboard (if available)
if curl --output /dev/null --silent --head --fail "${API_DASHBOARD_URL}/runs"; then
  echo "Fetching runs from API dashboard..."
  RUNS_JSON=$(curl -s "${API_DASHBOARD_URL}/runs")
  echo "Runs (dashboard):"
  echo "${RUNS_JSON}" | jq -C . || echo "${RUNS_JSON}"
else
  echo "API dashboard not reachable at ${API_DASHBOARD_URL}, skipping runs listing."
fi

echo "Demo triggered. Tail logs to observe processing:"
echo "  docker-compose logs -f orchestrator email-worker api-dashboard"
echo
echo "If email-worker has SMTP disabled, it will log a mailto: link in its logs for you to click/open."
echo "Done."
