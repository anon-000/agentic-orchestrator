#!/bin/bash

# Comprehensive Real-World Agentic Workflow Test
# This script tests both the hybrid customer support workflow and sales discovery workflow
# with realistic scenarios to validate agentic decision making

set -euo pipefail

# Configuration
API_BASE="http://localhost:8080"
ORCHESTRATOR_BASE="http://localhost:8000"
WEBHOOK_BASE="http://localhost:8082"
POSTGRES_SERVICE="postgres"
POSTGRES_USER="orchestrator"
POSTGRES_DB="orchestrator"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Test results tracking
TESTS_PASSED=0
TESTS_FAILED=0
TOTAL_TESTS=0

# Helper functions
log_info() {
    echo -e "${BLUE}ℹ️  $1${NC}"
}

log_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

log_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

log_error() {
    echo -e "${RED}❌ $1${NC}"
}

test_result() {
    local test_name="$1"
    local result="$2"
    TOTAL_TESTS=$((TOTAL_TESTS + 1))
    
    if [[ "$result" == "PASS" ]]; then
        TESTS_PASSED=$((TESTS_PASSED + 1))
        log_success "$test_name"
    else
        TESTS_FAILED=$((TESTS_FAILED + 1))
        log_error "$test_name"
    fi
}

wait_for_service() {
    local service_url="$1"
    local service_name="$2"
    local max_attempts=30
    
    log_info "Checking if $service_name is available..."
    for attempt in $(seq 1 $max_attempts); do
        if curl -s --fail "$service_url" >/dev/null 2>&1; then
            log_success "$service_name is available"
            return 0
        fi
        sleep 2
    done
    
    log_error "$service_name is not available after $max_attempts attempts"
    return 1
}

check_workflow_status() {
    local workflow_id="$1"
    local external_ref="$2"
    local max_attempts=30
    
    log_info "Waiting for workflow $workflow_id to complete..."
    for attempt in $(seq 1 $max_attempts); do
        local status=$(docker-compose exec -T "$POSTGRES_SERVICE" psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -tAc \
            "SELECT status FROM workflow_runs WHERE external_ref='$external_ref' ORDER BY created_at DESC LIMIT 1;" 2>/dev/null || echo "")
        status=$(echo "$status" | tr -d '[:space:]')
        
        if [[ "$status" == "completed" ]]; then
            log_success "Workflow completed successfully"
            return 0
        elif [[ "$status" == "failed" ]]; then
            log_error "Workflow failed"
            return 1
        fi
        
        sleep 2
    done
    
    log_warning "Workflow did not complete within timeout (status=$status)"
    return 1
}

# Test 1: Hybrid Customer Support Workflow Tests
test_customer_support_workflow() {
    log_info "🚀 Testing Hybrid Customer Support Workflow"
    echo "=============================================="
    
    # Test 1.1: Simple billing question (should auto-resolve)
    log_info "Test 1.1: Simple billing question (expected: auto-resolve)"
    local ticket_id="TEST-BILLING-$(date +%s)"
    
    local response=$(curl -s -X POST "$WEBHOOK_BASE/webhook/support-ticket" \
        -H "Content-Type: application/json" \
        -d "{
            \"ticket_id\": \"$ticket_id\",
            \"customer_email\": \"customer1@example.com\",
            \"ticket_content\": \"Hi, I need to update my billing address. Can you help me change it from 123 Main St to 456 Oak Ave?\",
            \"priority\": \"low\"
        }" \
        -w "%{http_code}")
    
    local http_code="${response: -3}"
    if [[ "$http_code" == "200" ]]; then
        test_result "Billing ticket submission" "PASS"
        
        # Wait for completion
        if check_workflow_status "a1b2c3d4-e5f6-7890-abcd-ef1234567890" "$ticket_id"; then
            test_result "Billing ticket workflow completion" "PASS"
        else
            test_result "Billing ticket workflow completion" "FAIL"
        fi
    else
        test_result "Billing ticket submission" "FAIL"
    fi
    
    sleep 3
    
    # Test 1.2: Technical issue requiring specialist
    log_info "Test 1.2: Technical integration issue (expected: assign to specialist)"
    ticket_id="TEST-TECH-$(date +%s)"
    
    response=$(curl -s -X POST "$WEBHOOK_BASE/webhook/support-ticket" \
        -H "Content-Type: application/json" \
        -d "{
            \"ticket_id\": \"$ticket_id\",
            \"customer_email\": \"developer@company.com\",
            \"ticket_content\": \"Our API integration is failing with 500 errors. The webhook endpoint is returning 'Internal Server Error' when we send POST requests. This is blocking our production deployment. We're using the v2 API with OAuth2 authentication.\",
            \"priority\": \"high\"
        }" \
        -w "%{http_code}")
    
    http_code="${response: -3}"
    if [[ "$http_code" == "200" ]]; then
        test_result "Technical ticket submission" "PASS"
        
        if check_workflow_status "a1b2c3d4-e5f6-7890-abcd-ef1234567890" "$ticket_id"; then
            test_result "Technical ticket workflow completion" "PASS"
        else
            test_result "Technical ticket workflow completion" "FAIL"
        fi
    else
        test_result "Technical ticket submission" "FAIL"
    fi
    
    sleep 3
    
    # Test 1.3: Critical security issue (should escalate)
    log_info "Test 1.3: Critical security concern (expected: escalate)"
    ticket_id="TEST-SECURITY-$(date +%s)"
    
    response=$(curl -s -X POST "$WEBHOOK_BASE/webhook/support-ticket" \
        -H "Content-Type: application/json" \
        -d "{
            \"ticket_id\": \"$ticket_id\",
            \"customer_email\": \"security@enterprise.com\",
            \"ticket_content\": \"URGENT: We've detected suspicious activity on our account. Multiple failed login attempts from unknown IP addresses. Our entire system may be compromised. Need immediate assistance to secure our account and investigate the breach.\",
            \"priority\": \"critical\"
        }" \
        -w "%{http_code}")
    
    http_code="${response: -3}"
    if [[ "$http_code" == "200" ]]; then
        test_result "Security ticket submission" "PASS"
        
        if check_workflow_status "a1b2c3d4-e5f6-7890-abcd-ef1234567890" "$ticket_id"; then
            test_result "Security ticket workflow completion" "PASS"
        else
            test_result "Security ticket workflow completion" "FAIL"
        fi
    else
        test_result "Security ticket submission" "FAIL"
    fi
    
    sleep 3
    
    # Test 1.4: Ambiguous ticket requiring human review
    log_info "Test 1.4: Ambiguous request (expected: human review)"
    ticket_id="TEST-AMBIGUOUS-$(date +%s)"
    
    response=$(curl -s -X POST "$WEBHOOK_BASE/webhook/support-ticket" \
        -H "Content-Type: application/json" \
        -d "{
            \"ticket_id\": \"$ticket_id\",
            \"customer_email\": \"confused@example.com\",
            \"ticket_content\": \"I'm not sure what's wrong but something doesn't seem right. Maybe it's the thingamajig or the whatchamacallit. Can someone help me figure out what to do? Thanks!\",
            \"priority\": \"medium\"
        }" \
        -w "%{http_code}")
    
    http_code="${response: -3}"
    if [[ "$http_code" == "200" ]]; then
        test_result "Ambiguous ticket submission" "PASS"
        
        # Check if human task was created
        sleep 5
        local human_tasks=$(curl -s "$API_BASE/human-tasks" | jq -r '.tasks[0].id // ""')
        if [[ -n "$human_tasks" ]]; then
            test_result "Human review task created" "PASS"
            
            # Complete the human task
            curl -s -X POST "$API_BASE/human-tasks/$human_tasks/complete" \
                -H 'Content-Type: application/json' \
                -d '{
                    "response": {
                        "action": "approved",
                        "final_message": "Hi there, thanks for reaching out! Let me help you figure out what you need.",
                        "notes": "Customer needs general assistance"
                    }
                }' >/dev/null
            
            if check_workflow_status "a1b2c3d4-e5f6-7890-abcd-ef1234567890" "$ticket_id"; then
                test_result "Ambiguous ticket workflow completion" "PASS"
            else
                test_result "Ambiguous ticket workflow completion" "FAIL"
            fi
        else
            test_result "Human review task created" "FAIL"
        fi
    else
        test_result "Ambiguous ticket submission" "FAIL"
    fi
}

# Test 2: Sales Discovery Workflow Tests
test_sales_discovery_workflow() {
    log_info "🚀 Testing Sales Discovery Workflow"
    echo "====================================="
    
    # Test 2.1: High-intent lead (should get personalized response)
    log_info "Test 2.1: High-intent lead (expected: personalized response)"
    local lead_id="lead-high-intent-$(date +%s)"
    
    local lead_payload=$(cat <<JSON
{
  "lead_id": "${lead_id}",
  "name": "Alice Johnson",
  "email": "alice.johnson@techcorp.com",
  "company": "TechCorp Inc",
  "message": "We're looking to scale our platform deployment quickly and need a robust solution. Our current system can't handle the load and we're losing customers. We need something that can integrate with our existing AWS infrastructure and support 10x growth.",
  "submitted_at": "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
}
JSON
)
    
    local response=$(curl -s -X POST "$ORCHESTRATOR_BASE/leads" \
        -H 'Content-Type: application/json' \
        -d "$lead_payload" \
        -w "%{http_code}")
    
    local http_code="${response: -3}"
    if [[ "$http_code" == "200" ]]; then
        test_result "High-intent lead submission" "PASS"
        
        # Wait for human review task
        sleep 5
        local human_tasks=$(curl -s "$API_BASE/human-tasks" | jq -r '.tasks[0].id // ""')
        if [[ -n "$human_tasks" ]]; then
            test_result "Sales human review task created" "PASS"
            
            # Complete the human task
            curl -s -X POST "$API_BASE/human-tasks/$human_tasks/complete" \
                -H 'Content-Type: application/json' \
                -d '{
                    "response": {
                        "action": "approved",
                        "final_message": "Hi Alice, thanks for reaching out! Your scaling challenges sound exactly like what we help companies solve. Let me connect you with our solutions architect to discuss your AWS integration needs.",
                        "notes": "High-value prospect, immediate response needed"
                    }
                }' >/dev/null
            
            # Simulate customer booking a meeting
            local preferred_slot=$(date -u -v+2d +%Y-%m-%dT14:00:00Z 2>/dev/null || date -u -d "+2 days" +%Y-%m-%dT14:00:00Z)
            local booking_payload=$(cat <<JSON
{
  "type": "user.booked_meeting",
  "payload": {
    "preferred_slots": ["${preferred_slot}"],
    "notes": "Looking forward to discussing our scaling needs"
  }
}
JSON
)
            
            curl -s -X POST "$ORCHESTRATOR_BASE/leads/${lead_id}/events" \
                -H 'Content-Type: application/json' \
                -d "$booking_payload" >/dev/null
            
            if check_workflow_status "9f7f5b1c-63a1-44d6-a9d4-70906cbab768" "$lead_id"; then
                test_result "High-intent lead workflow completion" "PASS"
            else
                test_result "High-intent lead workflow completion" "FAIL"
            fi
        else
            test_result "Sales human review task created" "FAIL"
        fi
    else
        test_result "High-intent lead submission" "FAIL"
    fi
    
    sleep 3
    
    # Test 2.2: Low-intent lead (should get generic response)
    log_info "Test 2.2: Low-intent lead (expected: generic response)"
    lead_id="lead-low-intent-$(date +%s)"
    
    lead_payload=$(cat <<JSON
{
  "lead_id": "${lead_id}",
  "name": "Bob Smith",
  "email": "bob@smallbiz.com",
  "company": "SmallBiz LLC",
  "message": "Hi, just browsing around and wanted to see what you offer. Not really sure what we need yet.",
  "submitted_at": "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
}
JSON
)
    
    response=$(curl -s -X POST "$ORCHESTRATOR_BASE/leads" \
        -H 'Content-Type: application/json' \
        -d "$lead_payload" \
        -w "%{http_code}")
    
    http_code="${response: -3}"
    if [[ "$http_code" == "200" ]]; then
        test_result "Low-intent lead submission" "PASS"
        
        # Wait for human review task
        sleep 5
        human_tasks=$(curl -s "$API_BASE/human-tasks" | jq -r '.tasks[0].id // ""')
        if [[ -n "$human_tasks" ]]; then
            test_result "Low-intent human review task created" "PASS"
            
            # Complete the human task
            curl -s -X POST "$API_BASE/human-tasks/$human_tasks/complete" \
                -H 'Content-Type: application/json' \
                -d '{
                    "response": {
                        "action": "approved",
                        "final_message": "Hi Bob, thanks for your interest! I would be happy to send you some information about our services. Feel free to reach out if you have any questions.",
                        "notes": "Low-intent lead, nurture approach"
                    }
                }' >/dev/null
            
            if check_workflow_status "9f7f5b1c-63a1-44d6-a9d4-70906cbab768" "$lead_id"; then
                test_result "Low-intent lead workflow completion" "PASS"
            else
                test_result "Low-intent lead workflow completion" "FAIL"
            fi
        else
            test_result "Low-intent human review task created" "FAIL"
        fi
    else
        test_result "Low-intent lead submission" "FAIL"
    fi
}

# Test 3: Agentic Decision Making Validation
test_agentic_decisions() {
    log_info "🚀 Testing Agentic Decision Making"
    echo "===================================="
    
    # Check if agentic worker is processing decisions
    log_info "Checking agentic worker logs for decision making..."
    
    # Get recent logs from agentic worker
    local logs=$(docker logs agentic-worker --tail 50 2>&1 | grep -i "decision\|confidence\|reasoning" || echo "")
    
    if [[ -n "$logs" ]]; then
        test_result "Agentic decision making detected" "PASS"
        log_info "Recent agentic decisions found in logs"
    else
        test_result "Agentic decision making detected" "FAIL"
        log_warning "No agentic decisions found in logs"
    fi
    
    # Check workflow runs for agentic context
    log_info "Checking workflow runs for agentic context..."
    local runs=$(curl -s "$API_BASE/runs" | jq -r '.[] | select(.workflow_id == "a1b2c3d4-e5f6-7890-abcd-ef1234567890") | .id' | head -1)
    
    if [[ -n "$runs" ]]; then
        local context=$(curl -s "$API_BASE/runs/$runs/context" 2>/dev/null || echo "")
        if [[ -n "$context" ]]; then
            test_result "Agentic context available" "PASS"
        else
            test_result "Agentic context available" "FAIL"
        fi
    else
        test_result "Agentic context available" "FAIL"
    fi
}

# Test 4: System Health and Monitoring
test_system_health() {
    log_info "🚀 Testing System Health"
    echo "========================="
    
    # Check orchestrator health
    local health=$(curl -s "$ORCHESTRATOR_BASE/system/health" 2>/dev/null || echo "")
    if [[ -n "$health" ]]; then
        test_result "Orchestrator health check" "PASS"
    else
        test_result "Orchestrator health check" "FAIL"
    fi
    
    # Check API dashboard health
    local dashboard_health=$(curl -s "$API_BASE/health" 2>/dev/null || echo "")
    if [[ -n "$dashboard_health" ]]; then
        test_result "API dashboard health check" "PASS"
    else
        test_result "API dashboard health check" "FAIL"
    fi
    
    # Check Kafka connectivity
    local kafka_topics=$(docker-compose exec -T kafka kafka-topics --bootstrap-server localhost:9092 --list 2>/dev/null | grep -E "(agentic|task)" || echo "")
    if [[ -n "$kafka_topics" ]]; then
        test_result "Kafka topics available" "PASS"
    else
        test_result "Kafka topics available" "FAIL"
    fi
}

# Main execution
main() {
    echo "🚀 Starting Comprehensive Agentic Workflow Test"
    echo "=============================================="
    echo ""
    
    # Check service availability
    wait_for_service "$ORCHESTRATOR_BASE/system/health" "Orchestrator"
    wait_for_service "$API_BASE/health" "API Dashboard"
    wait_for_service "$WEBHOOK_BASE/health" "Webhook Listener"
    
    echo ""
    
    # Run tests
    test_customer_support_workflow
    echo ""
    
    test_sales_discovery_workflow
    echo ""
    
    test_agentic_decisions
    echo ""
    
    test_system_health
    echo ""
    
    # Final results
    echo "🎯 Test Results Summary"
    echo "======================="
    echo "Total Tests: $TOTAL_TESTS"
    echo "Passed: $TESTS_PASSED"
    echo "Failed: $TESTS_FAILED"
    echo ""
    
    if [[ $TESTS_FAILED -eq 0 ]]; then
        log_success "All tests passed! 🎉"
        echo ""
        echo "📊 The agentic workflow system is working correctly with:"
        echo "   ✅ Hybrid customer support workflow processing"
        echo "   ✅ Sales discovery workflow processing"
        echo "   ✅ Agentic decision making"
        echo "   ✅ Human-in-the-loop functionality"
        echo "   ✅ System health monitoring"
        exit 0
    else
        log_error "Some tests failed. Please check the logs above."
        echo ""
        echo "🔍 Debugging tips:"
        echo "   - Check agentic worker logs: docker logs agentic-worker"
        echo "   - Check orchestrator logs: docker logs orchestrator"
        echo "   - Check workflow runs: curl $API_BASE/runs"
        echo "   - Check human tasks: curl $API_BASE/human-tasks"
        exit 1
    fi
}

# Run the main function
main "$@"
