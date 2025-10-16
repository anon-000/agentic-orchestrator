# Frontend Tests

This directory contains frontend-specific test scripts, primarily JavaScript-based tests for UI components and frontend functionality.

## Test Scripts

### test_uuid_generation.js
**Purpose**: Testing UUID generation functionality for frontend components
**What it tests**:
- UUID v4 generation algorithm
- UUID format validation
- Mock workflow data with proper UUIDs
- API call simulation with UUIDs

**Usage**:
```bash
node tests/frontend/test_uuid_generation.js
```

**Prerequisites**:
- Node.js installed
- No additional dependencies required

## Running Frontend Tests

```bash
# Run all frontend tests
for test in tests/frontend/*.js; do
    echo "Running $test..."
    node "$test"
    echo "Completed $test"
    echo "---"
done
```

## Integration with Frontend

These tests validate functionality that's used in the React frontend:
- UUID generation for node IDs
- Workflow data structure validation
- Frontend-backend API compatibility

## Dependencies

- Node.js (for running JavaScript tests)
- No additional npm packages required for current tests

## Future Frontend Tests

This directory is ready for additional frontend tests such as:
- React component testing
- Frontend API integration tests
- UI/UX validation tests
- Browser compatibility tests
