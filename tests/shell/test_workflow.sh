#!/bin/bash

# Test Script for Deterministic Workflow
# Make sure all services are running before executing this script

API_BASE="http://localhost:8080"
ORCHESTRATOR_BASE="http://localhost:8000"

echo "🚀 Testing Deterministic Workflow End-to-End"
echo "=============================================="

# Step 1: Create Workflow
echo "📝 Step 1: Creating workflow..."
WORKFLOW_RESPONSE=$(curl -s -X POST $API_BASE/workflows \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Test Data Processing Workflow",
    "description": "Simple deterministic workflow for testing",
    "tags": ["test", "deterministic"],
    "variables": {
      "input_data": {"type": "object", "description": "Input data to process"},
      "output_data": {"type": "object", "description": "Processed output data"}
    },
    "is_template": false
  }')

WORKFLOW_ID=$(echo $WORKFLOW_RESPONSE | jq -r '.workflow_id')
echo "✅ Workflow created with ID: $WORKFLOW_ID"

# Step 2: Add Start Node
echo "📝 Step 2: Adding start node..."
START_NODE_RESPONSE=$(curl -s -X POST $API_BASE/workflows/$WORKFLOW_ID/nodes \
  -H "Content-Type: application/json" \
  -d '{
    "type": "start",
    "name": "Start Node",
    "description": "Entry point for the workflow",
    "config": {
      "input_schema": {
        "type": "object",
        "properties": {
          "message": {"type": "string"},
          "value": {"type": "number"}
        }
      }
    },
    "position": {"x": 100, "y": 100},
    "is_start_node": true,
    "is_end_node": false
  }')

START_NODE_ID=$(echo $START_NODE_RESPONSE | jq -r '.node_id')
echo "✅ Start node created with ID: $START_NODE_ID"

# Step 3: Add Process Node
echo "📝 Step 3: Adding process node..."
PROCESS_NODE_RESPONSE=$(curl -s -X POST $API_BASE/workflows/$WORKFLOW_ID/nodes \
  -H "Content-Type: application/json" \
  -d '{
    "type": "api-call",
    "name": "Data Processor",
    "description": "Processes the input data",
    "config": {
      "url": "https://httpbin.org/post",
      "method": "POST",
      "headers": {"Content-Type": "application/json"},
      "body_template": "{\"processed_message\": \"{{message | upper}}\", \"doubled_value\": {{value * 2}}}"
    },
    "position": {"x": 300, "y": 100},
    "is_start_node": false,
    "is_end_node": false,
    "timeout_seconds": 30
  }')

PROCESS_NODE_ID=$(echo $PROCESS_NODE_RESPONSE | jq -r '.node_id')
echo "✅ Process node created with ID: $PROCESS_NODE_ID"

# Step 4: Add End Node
echo "📝 Step 4: Adding end node..."
END_NODE_RESPONSE=$(curl -s -X POST $API_BASE/workflows/$WORKFLOW_ID/nodes \
  -H "Content-Type: application/json" \
  -d '{
    "type": "end",
    "name": "End Node",
    "description": "Workflow completion point",
    "config": {
      "output_schema": {
        "type": "object",
        "properties": {
          "result": {"type": "string"},
          "status": {"type": "string"}
        }
      }
    },
    "position": {"x": 500, "y": 100},
    "is_start_node": false,
    "is_end_node": true
  }')

END_NODE_ID=$(echo $END_NODE_RESPONSE | jq -r '.node_id')
echo "✅ End node created with ID: $END_NODE_ID"

# Step 5: Create Connections
echo "📝 Step 5: Creating connections..."
curl -s -X POST $API_BASE/workflows/$WORKFLOW_ID/connections \
  -H "Content-Type: application/json" \
  -d "{
    \"from_node\": \"$START_NODE_ID\",
    \"to_node\": \"$PROCESS_NODE_ID\",
    \"condition\": {},
    \"label\": \"Process Data\"
  }" > /dev/null

curl -s -X POST $API_BASE/workflows/$WORKFLOW_ID/connections \
  -H "Content-Type: application/json" \
  -d "{
    \"from_node\": \"$PROCESS_NODE_ID\",
    \"to_node\": \"$END_NODE_ID\",
    \"condition\": {},
    \"label\": \"Complete\"
  }" > /dev/null

echo "✅ Connections created"

# Step 6: Publish Workflow
echo "📝 Step 6: Publishing workflow..."
curl -s -X POST $API_BASE/workflows/$WORKFLOW_ID/publish > /dev/null
echo "✅ Workflow published"

# Step 7: Trigger Workflow
echo "📝 Step 7: Triggering workflow..."
TRIGGER_RESPONSE=$(curl -s -X POST $API_BASE/workflows/$WORKFLOW_ID/trigger \
  -H "Content-Type: application/json" \
  -d '{
    "input_data": {
      "message": "hello world",
      "value": 42
    },
    "trigger_type": "manual",
    "external_ref": "test-run-001"
  }')

echo "✅ Workflow triggered"

# Step 8: Wait and Check Results
echo "📝 Step 8: Checking execution results..."
sleep 5

echo "🔍 Checking workflow runs..."
RUNS_RESPONSE=$(curl -s -X GET $API_BASE/runs)
echo "Runs: $RUNS_RESPONSE"

echo "🔍 Checking system health..."
HEALTH_RESPONSE=$(curl -s -X GET $ORCHESTRATOR_BASE/system/health)
echo "System Health: $HEALTH_RESPONSE"

echo ""
echo "🎉 Test completed! Check the responses above for results."
echo "📊 You can also check:"
echo "   - Workflow details: curl -X GET $API_BASE/workflows/$WORKFLOW_ID"
echo "   - Run details: curl -X GET $API_BASE/runs/{run_id}"
echo "   - Execution history: curl -X GET $API_BASE/runs/{run_id}/history"
