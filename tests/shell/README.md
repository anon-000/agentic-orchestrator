# Shell Tests

This directory contains shell/bash-based test scripts for end-to-end testing, system integration testing, and comprehensive workflow validation.

## Test Scripts

### test_comprehensive_refactored.sh
**Purpose**: Comprehensive testing of refactored architecture
**What it tests**:
- Service health checks (orchestrator, webhook listener)
- Clean separation verification
- Webhook routing (DAG workflows)
- Agentic workflow processing
- Workflow execution
- Event flow through Kafka
- Database operations

**Usage**:
```bash
bash tests/shell/test_comprehensive_refactored.sh
```

**Prerequisites**:
- All services running (docker-compose up -d)
- Orchestrator on port 8000
- Webhook listener on port 8082
- Kafka and PostgreSQL operational

### test_realworld_agentic_workflows.sh
**Purpose**: Real-world agentic workflow testing with realistic scenarios
**What it tests**:
- Hybrid customer support workflow
- Sales discovery workflow
- Agentic decision making validation
- Human-in-the-loop functionality
- System health monitoring

**Usage**:
```bash
bash tests/shell/test_realworld_agentic_workflows.sh
```

**Prerequisites**:
- All services running
- Ollama with qwen2:7b model
- Database with seeded workflows

### test_refactored_architecture.sh
**Purpose**: Testing clean separation of concerns in refactored architecture
**What it tests**:
- Orchestrator health (pure workflow engine)
- API Dashboard health (single API gateway)
- Webhook Listener health (domain-agnostic router)
- Clean separation verification

**Usage**:
```bash
bash tests/shell/test_refactored_architecture.sh
```

**Prerequisites**:
- Refactored services running
- Clean architecture implementation

### test_simple_agentic.sh
**Purpose**: Simple agentic workflow testing
**What it tests**:
- Single ticket submission
- Workflow processing
- Orchestrator functionality
- Basic agentic decision making

**Usage**:
```bash
bash tests/shell/test_simple_agentic.sh
```

**Prerequisites**:
- Basic services running
- Webhook listener operational

### test_workflow.sh
**Purpose**: Deterministic workflow end-to-end testing
**What it tests**:
- Workflow creation
- Node addition (start, process, end)
- Connection creation
- Workflow publishing
- Workflow triggering
- Execution results

**Usage**:
```bash
bash tests/shell/test_workflow.sh
```

**Prerequisites**:
- API Dashboard service running
- Orchestrator service running
- Database connectivity

## Running All Shell Tests

```bash
# Run all shell tests sequentially
for test in tests/shell/*.sh; do
    echo "Running $test..."
    bash "$test"
    echo "Completed $test"
    echo "---"
done
```

## Environment Variables

Some tests may use these environment variables:
- `KAFKA_BOOTSTRAP_SERVERS` (default: localhost:9092)
- `API_BASE` (default: http://localhost:8080)
- `ORCHESTRATOR_BASE` (default: http://localhost:8000)
- `WEBHOOK_BASE` (default: http://localhost:8082)

## Prerequisites

1. **Docker Compose Services**:
   ```bash
   docker-compose up -d
   ```

2. **Required Tools**:
   - curl
   - jq (for JSON processing)
   - docker-compose
   - psql (for database queries)

3. **Service Health**:
   - Orchestrator: http://localhost:8000/health
   - API Dashboard: http://localhost:8080/health
   - Webhook Listener: http://localhost:8082/health

## Test Data

Tests generate unique identifiers using timestamps to avoid conflicts:
- Ticket IDs: `TEST-{TYPE}-{timestamp}`
- Lead IDs: `lead-{intent}-{timestamp}`
- External refs: `test-run-{timestamp}`
