# Test Data

This directory contains test data files used by various test scripts across the test suite.

## Data Files

### test_message.json
**Purpose**: Sample test message data for agentic worker testing
**Content**: Pre-formatted agentic task request with:
- Ticket data (ID, email, content, priority)
- Node configuration (model, instructions, parameters)
- Workflow metadata (runId, nodeId, workflowId)

**Usage**: Referenced by test scripts that need sample agentic task data

**Example Usage**:
```bash
# Load test data in Python scripts
import json
with open('tests/data/test_message.json', 'r') as f:
    test_data = json.load(f)
```

## Adding New Test Data

When adding new test data files:

1. **Naming Convention**: Use descriptive names with `test_` prefix
2. **Format**: Use appropriate file extensions (.json, .yaml, .csv, etc.)
3. **Documentation**: Update this README with file description
4. **Validation**: Ensure data is valid and properly formatted

## Data Categories

- **JSON**: API payloads, configuration data
- **YAML**: Configuration files, test scenarios
- **CSV**: Test datasets, expected outputs
- **TXT**: Sample text data, logs

## Privacy and Security

- Use synthetic/test data only
- No real customer information
- No sensitive credentials
- Use placeholder values for emails, names, etc.
