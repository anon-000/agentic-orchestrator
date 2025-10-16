# Test Suite Organization

This directory contains all test scripts organized by type and functionality to maintain a clean project structure while preserving existing functionality.

## Directory Structure

```
tests/
├── python/          # Python-based API and integration tests
├── shell/           # Shell/bash-based end-to-end and system tests
├── frontend/        # Frontend-specific tests (JavaScript)
├── data/            # Test data files (JSON, etc.)
└── README.md        # This file
```

## Test Categories

### Python Tests (`tests/python/`)
- **test_agentic_direct.py** - Direct testing of agentic-worker without full workflow
- **test_conditional_fix.py** - Testing conditional node functionality
- **test_frontend_integration.py** - Frontend API integration testing
- **test_improved_save_api.py** - Comprehensive save API testing with ID handling
- **test_save_workflow_api.py** - Workflow save API endpoint testing

### Shell Tests (`tests/shell/`)
- **test_comprehensive_refactored.sh** - Comprehensive architecture testing
- **test_realworld_agentic_workflows.sh** - Real-world workflow scenarios
- **test_refactored_architecture.sh** - Architecture refactoring validation
- **test_simple_agentic.sh** - Simple agentic workflow testing
- **test_workflow.sh** - Deterministic workflow end-to-end testing

### Frontend Tests (`tests/frontend/`)
- **test_uuid_generation.js** - UUID generation validation for frontend

### Test Data (`tests/data/`)
- **test_message.json** - Sample test message data

## Running Tests

### Python Tests
```bash
# Run individual Python tests
python tests/python/test_agentic_direct.py
python tests/python/test_frontend_integration.py

# Run all Python tests
for test in tests/python/*.py; do python "$test"; done
```

### Shell Tests
```bash
# Run individual shell tests
bash tests/shell/test_simple_agentic.sh
bash tests/shell/test_comprehensive_refactored.sh

# Run all shell tests
for test in tests/shell/*.sh; do bash "$test"; done
```

### Frontend Tests
```bash
# Run JavaScript tests
node tests/frontend/test_uuid_generation.js
```

## Prerequisites

Before running tests, ensure:

1. **Services are running**: All microservices should be up and running
   ```bash
   docker-compose up -d
   ```

2. **Dependencies installed**: Python packages and Node.js dependencies
   ```bash
   # Python dependencies
   pip install -r services/orchestrator/requirements.txt
   pip install -r services/api-dashboard/requirements.txt
   
   # Node.js dependencies (for frontend tests)
   cd frontend && npm install
   ```

3. **Database setup**: PostgreSQL should be running and migrations applied
   ```bash
   docker-compose exec postgres psql -U orchestrator -d orchestrator
   ```

## Test Environment

- **API Dashboard**: http://localhost:8080
- **Orchestrator**: http://localhost:8000
- **Webhook Listener**: http://localhost:8082
- **Kafka**: localhost:9092
- **PostgreSQL**: localhost:5432

## Notes

- All test scripts maintain their original functionality
- Paths and configurations are preserved
- Tests can be run from their new locations without modification
- The organization improves maintainability without breaking existing workflows
