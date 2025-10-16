### FILE: scripts/run_migrations.sh
#!/usr/bin/env bash
set -e
# run alembic in orchestrator service container
docker-compose up -d postgres kafka zookeeper
# wait a few seconds for postgres
sleep 5
# run alembic using local python if installed or exec into container
if [ -d "services/orchestrator/alembic" ]; then
(cd services/orchestrator && alembic upgrade head) || true
fi
# fallback: exec inside container (if built)
docker-compose exec -T orchestrator alembic upgrade head || true