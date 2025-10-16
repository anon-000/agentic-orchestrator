-- Reset sales discovery workflow definition
DELETE FROM nodes WHERE workflow_id = '9f7f5b1c-63a1-44d6-a9d4-70906cbab768';
DELETE FROM workflows WHERE id = '9f7f5b1c-63a1-44d6-a9d4-70906cbab768';

INSERT INTO workflows (id, name, status, spec)
VALUES (
    '9f7f5b1c-63a1-44d6-a9d4-70906cbab768',
    'sales_discovery',
    'active',
    '{"description": "Adaptive sales discovery flow driven by agent reasoning"}'::jsonb
);

INSERT INTO nodes (id, workflow_id, type, name, config)
VALUES
    (
        '9f7f5b1c-63a1-44d6-a9d4-70906cbab769',
        '9f7f5b1c-63a1-44d6-a9d4-70906cbab768',
        'agent',
        'classify_intent',
        '{"kind": "agent", "instructions": "Classify the lead intent and draft a personalised opener."}'::jsonb
    ),
    (
        '9f7f5b1c-63a1-44d6-a9d4-70906cbab76a',
        '9f7f5b1c-63a1-44d6-a9d4-70906cbab768',
        'human',
        'human_review',
        '{"kind": "human", "title": "Review agent drafted message", "options": ["approve", "rewrite", "mark_not_fit"]}'::jsonb
    ),
    (
        '9f7f5b1c-63a1-44d6-a9d4-70906cbab76b',
        '9f7f5b1c-63a1-44d6-a9d4-70906cbab768',
        'task',
        'send_email',
        '{"kind": "task", "task_type": "send_email", "payload": {"subject": "Thanks for reaching out!", "to_field": "email"}}'::jsonb
    ),
    (
        '9f7f5b1c-63a1-44d6-a9d4-70906cbab76c',
        '9f7f5b1c-63a1-44d6-a9d4-70906cbab768',
        'task',
        'schedule_meeting',
        '{"kind": "task", "task_type": "schedule_meeting", "payload": {}}'::jsonb
    ),
    (
        '9f7f5b1c-63a1-44d6-a9d4-70906cbab76d',
        '9f7f5b1c-63a1-44d6-a9d4-70906cbab768',
        'task',
        'crm_update',
        '{"kind": "task", "task_type": "crm_update", "payload": {}}'::jsonb
    );
