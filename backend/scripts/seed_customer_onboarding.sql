-- Reset demo workflow if it exists
DELETE FROM node_connections WHERE workflow_id = '11111111-1111-1111-1111-111111111111';
DELETE FROM nodes WHERE workflow_id = '11111111-1111-1111-1111-111111111111';
DELETE FROM workflows WHERE id = '11111111-1111-1111-1111-111111111111';

-- Create workflow definition
INSERT INTO workflows (id, name, spec)
VALUES (
    '11111111-1111-1111-1111-111111111111',
    'customer-onboarding',
    '{"description": "Customer onboarding DAG", "steps": ["send_welcome_email", "create_crm_record"]}'::jsonb
);

-- Create nodes with configuration
INSERT INTO nodes (id, workflow_id, type, name, config)
VALUES
    (
        '22222222-2222-2222-2222-222222222222',
        '11111111-1111-1111-1111-111111111111',
        'task',
        'send_welcome_email',
        '{"task_type": "send_email", "payload": {"subject": "Welcome to Lyzr", "body": "Thanks for signing up!", "to_field": "email"}}'::jsonb
    ),
    (
        '33333333-3333-3333-3333-333333333333',
        '11111111-1111-1111-1111-111111111111',
        'task',
        'create_crm_record',
        '{"task_type": "create_crm_record", "payload": {}}'::jsonb
    );

-- Connect start -> end
INSERT INTO node_connections (id, workflow_id, from_node, to_node)
VALUES (
    '44444444-4444-4444-4444-444444444444',
    '11111111-1111-1111-1111-111111111111',
    '22222222-2222-2222-2222-222222222222',
    '33333333-3333-3333-3333-333333333333'
);
