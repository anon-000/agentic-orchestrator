-- Example Hybrid Workflow: Customer Support Ticket Processing
-- This workflow demonstrates mixing deterministic and agentic nodes
-- The agentic node can dynamically decide how to route tickets based on content analysis

-- Reset existing workflow if it exists
DELETE FROM node_connections WHERE workflow_id = 'a1b2c3d4-e5f6-7890-abcd-ef1234567890';
DELETE FROM nodes WHERE workflow_id = 'a1b2c3d4-e5f6-7890-abcd-ef1234567890';
DELETE FROM workflows WHERE id = 'a1b2c3d4-e5f6-7890-abcd-ef1234567890';

-- Create the hybrid workflow
INSERT INTO workflows (id, name, description, status, spec, variables)
VALUES (
    'a1b2c3d4-e5f6-7890-abcd-ef1234567890',
    'Customer Support Ticket Processing',
    'Hybrid workflow that uses agentic reasoning to classify and route support tickets',
    'published',
    '{
        "execution_mode": "hybrid",
        "description": "Processes customer support tickets using AI classification and human review",
        "version": "1.0",
        "tags": ["support", "hybrid", "agentic"]
    }'::jsonb,
    '{
        "inputs": {
            "ticket_id": "string",
            "customer_email": "string", 
            "ticket_content": "string",
            "priority": "string",
            "category": "string"
        },
        "outputs": {
            "resolution": "string",
            "assigned_to": "string",
            "resolution_time": "number"
        }
    }'::jsonb
);

-- Create nodes for the workflow
INSERT INTO nodes (id, workflow_id, type, name, description, config, position, inputs, outputs, is_start_node, is_end_node)
VALUES
    -- Start node: Receive ticket
    (
        'a1b2c3d4-e5f6-7890-abcd-ef1234567891',
        'a1b2c3d4-e5f6-7890-abcd-ef1234567890',
        'webhook-listener',
        'Receive Ticket',
        'Webhook endpoint to receive new support tickets',
        '{
            "endpoint_path": "/webhook/support-ticket",
            "method": "POST",
            "auth_required": false
        }'::jsonb,
        '{"x": 100, "y": 100}'::jsonb,
        '{
            "ticket_id": "string",
            "customer_email": "string",
            "ticket_content": "string",
            "priority": "string"
        }'::jsonb,
        '{
            "ticket_data": "object"
        }'::jsonb,
        true,
        false
    ),

    -- Agentic node: Classify and route ticket
    (
        'a1b2c3d4-e5f6-7890-abcd-ef1234567892',
        'a1b2c3d4-e5f6-7890-abcd-ef1234567890',
        'agentic-worker',
        'AI Ticket Classifier',
        'Uses LLM to analyze ticket content and determine routing',
        '{
            "instructions": "Analyze the support ticket content and determine: 1) Urgency level (low/medium/high/critical), 2) Category (technical/billing/general), 3) Suggested routing (auto-resolve/escalate-to-human/assign-to-specialist), 4) Confidence in classification. Consider customer sentiment, technical complexity, and business impact.",
            "model": "qwen2:7b",
            "temperature": 0.3,
            "max_tokens": 1000
        }'::jsonb,
        '{"x": 300, "y": 100}'::jsonb,
        '{
            "ticket_data": "object"
        }'::jsonb,
        '{
            "urgency": "string",
            "category": "string", 
            "routing_decision": "string",
            "confidence": "number",
            "reasoning": "string",
            "suggested_resolution": "string"
        }'::jsonb,
        false,
        false
    ),

    -- Conditional node: Route based on AI decision
    (
        'a1b2c3d4-e5f6-7890-abcd-ef1234567893',
        'a1b2c3d4-e5f6-7890-abcd-ef1234567890',
        'conditional-node',
        'Route Decision',
        'Routes ticket based on AI classification',
        '{
            "rules": [
                {
                    "id": "auto_resolve",
                    "condition": "routing_decision == \"auto-resolve\" AND confidence > 0.8",
                    "description": "High confidence auto-resolution"
                },
                {
                    "id": "escalate_critical",
                    "condition": "urgency == \"critical\" OR confidence < 0.6",
                    "description": "Critical tickets or low confidence"
                },
                {
                    "id": "assign_specialist",
                    "condition": "category == \"technical\" AND urgency == \"high\"",
                    "description": "Technical high-priority tickets"
                },
                {
                    "id": "human_review",
                    "condition": "confidence < 0.7",
                    "description": "Low confidence requires human review"
                }
            ],
            "default_rule_id": "human_review"
        }'::jsonb,
        '{"x": 500, "y": 100}'::jsonb,
        '{
            "urgency": "string",
            "category": "string",
            "routing_decision": "string", 
            "confidence": "number"
        }'::jsonb,
        '{
            "matched_rule_ids": "array",
            "routing_path": "string"
        }'::jsonb,
        false,
        false
    ),

    -- Human task: Review low confidence tickets
    (
        'a1b2c3d4-e5f6-7890-abcd-ef1234567894',
        'a1b2c3d4-e5f6-7890-abcd-ef1234567890',
        'human-task',
        'Human Review',
        'Human agent reviews AI classification and makes final decision',
        '{
            "task_type": "review",
            "title": "Review AI Ticket Classification",
            "description": "Please review the AI classification and provide your assessment",
            "fields": [
                {
                    "name": "final_urgency",
                    "label": "Final Urgency Level",
                    "type": "select",
                    "options": ["low", "medium", "high", "critical"]
                },
                {
                    "name": "final_category", 
                    "label": "Final Category",
                    "type": "select",
                    "options": ["technical", "billing", "general", "other"]
                },
                {
                    "name": "final_routing",
                    "label": "Final Routing Decision",
                    "type": "select", 
                    "options": ["auto-resolve", "escalate-to-human", "assign-to-specialist"]
                },
                {
                    "name": "notes",
                    "label": "Additional Notes",
                    "type": "textarea"
                }
            ],
            "timeout_hours": 4
        }'::jsonb,
        '{"x": 700, "y": 200}'::jsonb,
        '{
            "urgency": "string",
            "category": "string",
            "routing_decision": "string",
            "confidence": "number",
            "reasoning": "string"
        }'::jsonb,
        '{
            "final_urgency": "string",
            "final_category": "string",
            "final_routing": "string",
            "notes": "string"
        }'::jsonb,
        false,
        false
    ),

    -- Email worker: Send auto-resolution
    (
        'a1b2c3d4-e5f6-7890-abcd-ef1234567895',
        'a1b2c3d4-e5f6-7890-abcd-ef1234567890',
        'email-worker',
        'Send Auto-Resolution',
        'Sends automated resolution email to customer',
        '{
            "template": "auto_resolution",
            "subject": "Your support ticket has been resolved",
            "from_email": "support@company.com"
        }'::jsonb,
        '{"x": 700, "y": 50}'::jsonb,
        '{
            "customer_email": "string",
            "ticket_id": "string",
            "resolution": "string"
        }'::jsonb,
        '{
            "email_sent": "boolean",
            "message_id": "string"
        }'::jsonb,
        false,
        false
    ),

    -- API call worker: Assign to specialist
    (
        'a1b2c3d4-e5f6-7890-abcd-ef1234567896',
        'a1b2c3d4-e5f6-7890-abcd-ef1234567890',
        'api-call-worker',
        'Assign to Specialist',
        'Assigns ticket to appropriate specialist team',
        '{
            "url": "https://api.company.com/tickets/assign",
            "method": "POST",
            "headers": {
                "Authorization": "Bearer {api_token}",
                "Content-Type": "application/json"
            },
            "timeout": 30
        }'::jsonb,
        '{"x": 700, "y": 150}'::jsonb,
        '{
            "ticket_id": "string",
            "category": "string",
            "urgency": "string"
        }'::jsonb,
        '{
            "assigned_to": "string",
            "assignment_id": "string"
        }'::jsonb,
        false,
        false
    ),

    -- Email worker: Send escalation notification
    (
        'a1b2c3d4-e5f6-7890-abcd-ef1234567897',
        'a1b2c3d4-e5f6-7890-abcd-ef1234567890',
        'email-worker',
        'Send Escalation',
        'Sends escalation notification to support team',
        '{
            "template": "escalation_notification",
            "subject": "High Priority Ticket Escalated",
            "from_email": "system@company.com"
        }'::jsonb,
        '{"x": 700, "y": 250}'::jsonb,
        '{
            "ticket_id": "string",
            "urgency": "string",
            "customer_email": "string"
        }'::jsonb,
        '{
            "notification_sent": "boolean",
            "escalation_id": "string"
        }'::jsonb,
        false,
        false
    ),

    -- End node: Complete workflow
    (
        'a1b2c3d4-e5f6-7890-abcd-ef1234567898',
        'a1b2c3d4-e5f6-7890-abcd-ef1234567890',
        'api-call-worker',
        'Complete Processing',
        'Final step to mark ticket processing as complete',
        '{
            "url": "https://api.company.com/tickets/{ticket_id}/complete",
            "method": "PUT",
            "headers": {
                "Authorization": "Bearer {api_token}",
                "Content-Type": "application/json"
            }
        }'::jsonb,
        '{"x": 900, "y": 150}'::jsonb,
        '{
            "ticket_id": "string",
            "resolution": "string",
            "assigned_to": "string"
        }'::jsonb,
        '{
            "completed": "boolean",
            "completion_time": "string"
        }'::jsonb,
        false,
        true
    );

-- Create connections between nodes
INSERT INTO node_connections (id, workflow_id, from_node, to_node, condition, label)
VALUES
    -- From Receive Ticket to AI Classifier
    (
        'a1b2c3d4-e5f6-7890-abcd-ef123456789a',
        'a1b2c3d4-e5f6-7890-abcd-ef1234567890',
        'a1b2c3d4-e5f6-7890-abcd-ef1234567891',
        'a1b2c3d4-e5f6-7890-abcd-ef1234567892',
        '{}'::jsonb,
        'Process Ticket'
    ),

    -- From AI Classifier to Route Decision
    (
        'a1b2c3d4-e5f6-7890-abcd-ef123456789b',
        'a1b2c3d4-e5f6-7890-abcd-ef1234567890',
        'a1b2c3d4-e5f6-7890-abcd-ef1234567892',
        'a1b2c3d4-e5f6-7890-abcd-ef1234567893',
        '{}'::jsonb,
        'Route Decision'
    ),

    -- From Route Decision to Auto-Resolution (high confidence)
    (
        'a1b2c3d4-e5f6-7890-abcd-ef123456789c',
        'a1b2c3d4-e5f6-7890-abcd-ef1234567890',
        'a1b2c3d4-e5f6-7890-abcd-ef1234567893',
        'a1b2c3d4-e5f6-7890-abcd-ef1234567895',
        '{"type": "field_match", "field": "matched_rule_ids", "value": ["auto_resolve"]}'::jsonb,
        'Auto-Resolve'
    ),

    -- From Route Decision to Specialist Assignment
    (
        'a1b2c3d4-e5f6-7890-abcd-ef123456789d',
        'a1b2c3d4-e5f6-7890-abcd-ef1234567890',
        'a1b2c3d4-e5f6-7890-abcd-ef1234567893',
        'a1b2c3d4-e5f6-7890-abcd-ef1234567896',
        '{"type": "field_match", "field": "matched_rule_ids", "value": ["assign_specialist"]}'::jsonb,
        'Assign Specialist'
    ),

    -- From Route Decision to Human Review (low confidence)
    (
        'a1b2c3d4-e5f6-7890-abcd-ef123456789e',
        'a1b2c3d4-e5f6-7890-abcd-ef1234567890',
        'a1b2c3d4-e5f6-7890-abcd-ef1234567893',
        'a1b2c3d4-e5f6-7890-abcd-ef1234567894',
        '{"type": "field_match", "field": "matched_rule_ids", "value": ["human_review"]}'::jsonb,
        'Human Review'
    ),

    -- From Route Decision to Escalation (critical)
    (
        'a1b2c3d4-e5f6-7890-abcd-ef123456789f',
        'a1b2c3d4-e5f6-7890-abcd-ef1234567890',
        'a1b2c3d4-e5f6-7890-abcd-ef1234567893',
        'a1b2c3d4-e5f6-7890-abcd-ef1234567897',
        '{"type": "field_match", "field": "matched_rule_ids", "value": ["escalate_critical"]}'::jsonb,
        'Escalate Critical'
    ),

    -- From Human Review to Complete (after human decision)
    (
        'a1b2c3d4-e5f6-7890-abcd-ef1234567890',
        'a1b2c3d4-e5f6-7890-abcd-ef1234567890',
        'a1b2c3d4-e5f6-7890-abcd-ef1234567894',
        'a1b2c3d4-e5f6-7890-abcd-ef1234567898',
        '{}'::jsonb,
        'Complete'
    ),

    -- From Auto-Resolution to Complete
    (
        'a1b2c3d4-e5f6-7890-abcd-ef1234567891',
        'a1b2c3d4-e5f6-7890-abcd-ef1234567890',
        'a1b2c3d4-e5f6-7890-abcd-ef1234567895',
        'a1b2c3d4-e5f6-7890-abcd-ef1234567898',
        '{}'::jsonb,
        'Complete'
    ),

    -- From Specialist Assignment to Complete
    (
        'a1b2c3d4-e5f6-7890-abcd-ef1234567892',
        'a1b2c3d4-e5f6-7890-abcd-ef1234567890',
        'a1b2c3d4-e5f6-7890-abcd-ef1234567896',
        'a1b2c3d4-e5f6-7890-abcd-ef1234567898',
        '{}'::jsonb,
        'Complete'
    ),

    -- From Escalation to Complete
    (
        'a1b2c3d4-e5f6-7890-abcd-ef1234567893',
        'a1b2c3d4-e5f6-7890-abcd-ef1234567890',
        'a1b2c3d4-e5f6-7890-abcd-ef1234567897',
        'a1b2c3d4-e5f6-7890-abcd-ef1234567898',
        '{}'::jsonb,
        'Complete'
    );

COMMIT;
