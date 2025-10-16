#!/bin/bash

# Test script for the hybrid customer support workflow
# This script demonstrates how to trigger the workflow with different types of tickets

set -e

API_BASE="http://localhost:8080"
WEBHOOK_BASE="http://localhost:8082"

echo "🚀 Testing Hybrid Customer Support Workflow"
echo "=========================================="

# Function to send a test ticket
send_ticket() {
    local ticket_id="$1"
    local customer_email="$2"
    local ticket_content="$3"
    local priority="$4"
    
    echo "📧 Sending ticket: $ticket_id"
    echo "   Customer: $customer_email"
    echo "   Priority: $priority"
    echo "   Content: $ticket_content"
    echo ""
    
    curl -X POST "$WEBHOOK_BASE/webhook/support-ticket" \
        -H "Content-Type: application/json" \
        -d "{
            \"ticket_id\": \"$ticket_id\",
            \"customer_email\": \"$customer_email\",
            \"ticket_content\": \"$ticket_content\",
            \"priority\": \"$priority\"
        }" \
        -w "\nHTTP Status: %{http_code}\n" \
        -s
    
    echo ""
    echo "---"
    echo ""
}

# Test 1: High confidence auto-resolution ticket
echo "Test 1: Simple billing question (should auto-resolve)"
send_ticket \
    "TICKET-001" \
    "customer1@example.com" \
    "Hi, I need to update my billing address. Can you help me change it from 123 Main St to 456 Oak Ave?" \
    "low"

sleep 2

# Test 2: Technical issue requiring specialist
echo "Test 2: Technical integration issue (should assign to specialist)"
send_ticket \
    "TICKET-002" \
    "developer@company.com" \
    "Our API integration is failing with 500 errors. The webhook endpoint is returning 'Internal Server Error' when we send POST requests. This is blocking our production deployment. We're using the v2 API with OAuth2 authentication." \
    "high"

sleep 2

# Test 3: Critical issue requiring escalation
echo "Test 3: Critical security concern (should escalate)"
send_ticket \
    "TICKET-003" \
    "security@enterprise.com" \
    "URGENT: We've detected suspicious activity on our account. Multiple failed login attempts from unknown IP addresses. Our entire system may be compromised. Need immediate assistance to secure our account and investigate the breach." \
    "critical"

sleep 2

# Test 4: Ambiguous ticket requiring human review
echo "Test 4: Ambiguous request (should require human review)"
send_ticket \
    "TICKET-004" \
    "confused@example.com" \
    "I'm not sure what's wrong but something doesn't seem right. Maybe it's the thingamajig or the whatchamacallit. Can someone help me figure out what to do? Thanks!" \
    "medium"

sleep 2

# Test 5: Complex multi-part issue
echo "Test 5: Complex multi-part issue (should require human review)"
send_ticket \
    "TICKET-005" \
    "manager@business.com" \
    "We're experiencing multiple issues: 1) Our dashboard is showing incorrect metrics, 2) Some users can't access their accounts, 3) Our monthly report generation is failing, and 4) We need to understand why our subscription was charged twice. This is affecting our business operations and we need a comprehensive solution." \
    "high"

echo "✅ All test tickets sent!"
echo ""
echo "🔍 Check the workflow runs in the API dashboard:"
echo "   $API_BASE/workflows/a1b2c3d4-e5f6-7890-abcd-ef1234567890/runs"
echo ""
echo "📊 Monitor the agentic decisions in the logs:"
echo "   docker logs agentic-worker"
echo ""
echo "🎯 Expected behaviors:"
echo "   - TICKET-001: Should auto-resolve (high confidence)"
echo "   - TICKET-002: Should assign to technical specialist"
echo "   - TICKET-003: Should escalate due to critical urgency"
echo "   - TICKET-004: Should require human review (low confidence)"
echo "   - TICKET-005: Should require human review (complex multi-part)"
