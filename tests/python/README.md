# Python Tests

This directory contains Python-based test scripts for API testing, integration testing, and backend functionality validation.

## Test Scripts

### test_agentic_direct.py
**Purpose**: Direct testing of agentic-worker without going through the full workflow
**What it tests**:
- Direct Kafka message sending to agentic-worker
- Agentic decision making with LLM
- Ticket classification and routing logic

**Usage**:
```bash
python tests/python/test_agentic_direct.py
```

**Prerequisites**:
- Kafka running (localhost:9092)
- Agentic-worker service running
- Ollama with qwen2:7b model available

### test_conditional_fix.py
**Purpose**: Testing conditional node functionality and workflow connections
**What it tests**:
- Node connection creation for conditional workflows
- Database operations for workflow connections
- Conditional logic validation

**Usage**:
```bash
python tests/python/test_conditional_fix.py
```

**Prerequisites**:
- PostgreSQL database running
- API Dashboard service running
- Valid workflow ID in database

### test_frontend_integration.py
**Purpose**: Comprehensive frontend API integration testing
**What it tests**:
- Complete frontend workflow: create → save → publish → trigger
- Save-only scenarios for existing workflows
- API endpoint compatibility

**Usage**:
```bash
python tests/python/test_frontend_integration.py
```

**Prerequisites**:
- API Dashboard service running on port 8080
- All backend services operational

### test_improved_save_api.py
**Purpose**: Testing improved save API with ID handling logic
**What it tests**:
- New nodes creation (null IDs)
- Existing nodes updates (UUID IDs)
- Mixed scenarios (new + existing)
- Invalid UUID handling
- Empty string ID handling

**Usage**:
```bash
python tests/python/test_improved_save_api.py
```

**Prerequisites**:
- API Dashboard service running
- Existing workflow for testing updates

### test_save_workflow_api.py
**Purpose**: Testing workflow save API endpoint functionality
**What it tests**:
- Workflow creation and saving
- Node and connection management
- Workflow updates and retrieval

**Usage**:
```bash
python tests/python/test_save_workflow_api.py
```

**Prerequisites**:
- API Dashboard service running
- Database connectivity

## Running All Python Tests

```bash
# Run all Python tests sequentially
for test in tests/python/*.py; do
    echo "Running $test..."
    python "$test"
    echo "Completed $test"
    echo "---"
done
```

## Dependencies

Required Python packages:
- requests
- asyncio
- aiokafka
- sqlalchemy
- psycopg2

Install with:
```bash
pip install requests aiokafka sqlalchemy psycopg2-binary
```
