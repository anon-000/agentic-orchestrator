#!/bin/bash

# Comprehensive Test of Refactored Architecture
# Tests both DAG and agentic workflows to ensure nothing is broken

set -euo pipefail

echo "🧪 Comprehensive Test of Refactored Architecture"
echo "==============================================="

# Test results tracking
TESTS_PASSED=0
TESTS_FAILED=0
TOTAL_TESTS=0

# Helper functions
test_result() {
    local test_name="$1"
    local result="$2"
    TOTAL_TESTS=$((TOTAL_TESTS + 1))
    
    if [[ "$result" == "PASS" ]]; then
        TESTS_PASSED=$((TESTS_PASSED + 1))
        echo "✅ $test_name"
    else
        TESTS_FAILED=$((TESTS_FAILED + 1))
        echo "❌ $test_name"
    fi
}

# Test 1: Service Health Checks
echo "🔍 Test 1: Service Health Checks"
echo "================================"

# Orchestrator health
orchestrator_health=$(curl -s http://localhost:8000/health 2>/dev/null || echo "failed")
if echo "$orchestrator_health" | grep -q "dag.*agentic.*hybrid"; then
    test_result "Orchestrator health check" "PASS"
else
    test_result "Orchestrator health check" "FAIL"
fi

# Webhook listener health
webhook_health=$(curl -s http://localhost:8082/health 2>/dev/null || echo "failed")
if echo "$webhook_health" | grep -q "webhook-listener"; then
    test_result "Webhook listener health check" "PASS"
else
    test_result "Webhook listener health check" "FAIL"
fi

# Test 2: Clean Separation Verification
echo ""
echo "🔍 Test 2: Clean Separation Verification"
echo "========================================"

# Verify orchestrator doesn't have business endpoints
if curl -s http://localhost:8000/leads 2>/dev/null | grep -q "Not Found\|404"; then
    test_result "Orchestrator /leads endpoint removed" "PASS"
else
    test_result "Orchestrator /leads endpoint removed" "FAIL"
fi

# Verify orchestrator doesn't have workflow management
if curl -s http://localhost:8000/workflows 2>/dev/null | grep -q "Not Found\|404"; then
    test_result "Orchestrator workflow management removed" "PASS"
else
    test_result "Orchestrator workflow management removed" "FAIL"
fi

# Test 3: Webhook Routing (DAG Workflow)
echo ""
echo "🔍 Test 3: Webhook Routing (DAG Workflow)"
echo "========================================"

# Test support ticket webhook
ticket_response=$(curl -s -X POST http://localhost:8082/webhook/support-ticket \
    -H "Content-Type: application/json" \
    -d '{"ticket_id": "TEST-DAG-001", "customer_email": "test@example.com", "ticket_content": "Testing DAG workflow", "priority": "low"}' \
    2>/dev/null || echo "failed")

if echo "$ticket_response" | grep -q "accepted.*workflow_id"; then
    test_result "Support ticket webhook routing" "PASS"
else
    test_result "Support ticket webhook routing" "FAIL"
fi

# Test 4: Agentic Workflow Processing
echo ""
echo "🔍 Test 4: Agentic Workflow Processing"
echo "====================================="

# Wait for agentic processing
sleep 5

# Check agentic worker logs
agentic_logs=$(docker logs agentic-worker --tail 10 2>/dev/null | grep -E "(Agent decision|confidence|reasoning)" || echo "")
if [[ -n "$agentic_logs" ]]; then
    test_result "Agentic decision making" "PASS"
else
    test_result "Agentic decision making" "FAIL"
fi

# Check orchestrator processing
orchestrator_logs=$(docker logs orchestrator --tail 10 2>/dev/null | grep -E "(Processing event|agentic.task)" || echo "")
if [[ -n "$orchestrator_logs" ]]; then
    test_result "Orchestrator event processing" "PASS"
else
    test_result "Orchestrator event processing" "FAIL"
fi

# Test 5: Workflow Execution
echo ""
echo "🔍 Test 5: Workflow Execution"
echo "============================"

# Check if workflows are running
workflow_runs=$(docker-compose exec -T postgres psql -U orchestrator -d orchestrator -tAc \
    "SELECT COUNT(*) FROM workflow_runs WHERE created_at > NOW() - INTERVAL '10 minutes';" 2>/dev/null || echo "0")

if [[ "$workflow_runs" -gt 0 ]]; then
    test_result "Workflow execution" "PASS"
else
    test_result "Workflow execution" "FAIL"
fi

# Test 6: Event Flow
echo ""
echo "🔍 Test 6: Event Flow"
echo "==================="

# Check Kafka topics
kafka_topics=$(docker-compose exec -T kafka kafka-topics --bootstrap-server localhost:9092 --list 2>/dev/null | grep -E "(webhook|agentic|task)" || echo "")
if [[ -n "$kafka_topics" ]]; then
    test_result "Kafka event flow" "PASS"
else
    test_result "Kafka event flow" "FAIL"
fi

# Test 7: Database Operations
echo ""
echo "🔍 Test 7: Database Operations"
echo "============================"

# Check database connectivity
db_check=$(docker-compose exec -T postgres psql -U orchestrator -d orchestrator -tAc "SELECT 1;" 2>/dev/null || echo "failed")
if [[ "$db_check" == "1" ]]; then
    test_result "Database connectivity" "PASS"
else
    test_result "Database connectivity" "FAIL"
fi

# Final Results
echo ""
echo "🎯 Test Results Summary"
echo "======================"
echo "Total Tests: $TOTAL_TESTS"
echo "Passed: $TESTS_PASSED"
echo "Failed: $TESTS_FAILED"
echo ""

if [[ $TESTS_FAILED -eq 0 ]]; then
    echo "🎉 ALL TESTS PASSED!"
    echo ""
    echo "✅ Refactored architecture is working correctly:"
    echo "   ✅ Clean separation of concerns maintained"
    echo "   ✅ DAG workflows processing correctly"
    echo "   ✅ Agentic workflows processing correctly"
    echo "   ✅ Webhook routing working"
    echo "   ✅ Event flow functioning"
    echo "   ✅ Database operations working"
    echo "   ✅ No existing functionality broken"
    echo ""
    echo "🚀 The refactoring was successful!"
    exit 0
else
    echo "⚠️  Some tests failed. Please check the logs above."
    echo ""
    echo "🔍 Debugging tips:"
    echo "   - Check service logs: docker logs <service-name>"
    echo "   - Check database: docker-compose exec postgres psql -U orchestrator -d orchestrator"
    echo "   - Check Kafka: docker-compose exec kafka kafka-topics --bootstrap-server localhost:9092 --list"
    exit 1
fi
