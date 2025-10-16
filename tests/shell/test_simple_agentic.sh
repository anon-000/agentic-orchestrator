#!/bin/bash

# Simple Agentic Workflow Test
# This script tests a single ticket submission to verify the orchestrator fix

set -euo pipefail

API_BASE="http://localhost:8080"
WEBHOOK_BASE="http://localhost:8082"

echo "🚀 Testing Simple Agentic Workflow"
echo "================================="

# Wait for orchestrator to be ready
echo "⏳ Waiting for orchestrator to be ready..."
sleep 10

# Test: Simple billing question
echo "📧 Sending test ticket..."
ticket_id="TEST-SIMPLE-$(date +%s)"

response=$(curl -s -X POST "$WEBHOOK_BASE/webhook/support-ticket" \
    -H "Content-Type: application/json" \
    -d "{
        \"ticket_id\": \"$ticket_id\",
        \"customer_email\": \"test@example.com\",
        \"ticket_content\": \"Hi, I need to update my billing address. Can you help me?\",
        \"priority\": \"low\"
    }" \
    -w "%{http_code}")

http_code="${response: -3}"
echo "Response code: $http_code"

if [[ "$http_code" == "200" ]]; then
    echo "✅ Ticket submitted successfully"
    
    # Wait and check workflow status
    echo "⏳ Waiting for workflow processing..."
    sleep 15
    
    # Check if workflow completed
    status=$(docker-compose exec -T postgres psql -U orchestrator -d orchestrator -tAc \
        "SELECT status FROM workflow_runs WHERE external_ref='$ticket_id' ORDER BY created_at DESC LIMIT 1;" 2>/dev/null || echo "")
    status=$(echo "$status" | tr -d '[:space:]')
    
    echo "Workflow status: $status"
    
    if [[ "$status" == "completed" ]]; then
        echo "✅ Workflow completed successfully!"
    elif [[ "$status" == "running" ]]; then
        echo "⚠️  Workflow still running (may need more time)"
    else
        echo "❌ Workflow status: $status"
    fi
    
    # Check orchestrator logs for errors
    echo "📋 Recent orchestrator logs:"
    docker logs orchestrator --tail 10
    
else
    echo "❌ Ticket submission failed"
fi

echo ""
echo "🎯 Test completed!"
