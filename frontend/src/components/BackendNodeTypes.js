// BackendNodeTypes.js - Node components for backend-supported types

import { BaseNode } from './Nodes';
import { Position } from 'reactflow';

// Agentic Worker Node
export const AgenticWorkerNode = ({ id, data, selected }) => {
  const fields = [
    {
      type: 'textarea',
      name: 'prompt',
      label: 'AI Prompt',
      defaultValue: 'Analyze the input data and provide insights.',
      placeholder: 'Enter the AI prompt for this task'
    },
    {
      type: 'select',
      name: 'model',
      label: 'AI Model',
      defaultValue: 'qwen2:7b',
      options: [
        { value: 'qwen2:7b', label: 'Qwen2 7B' },
        { value: 'llama2:7b', label: 'Llama2 7B' },
        { value: 'gpt-4', label: 'GPT-4' },
        { value: 'claude-3', label: 'Claude 3' }
      ]
    },
    {
      type: 'text',
      name: 'temperature',
      label: 'Temperature',
      defaultValue: '0.7',
      placeholder: '0.0 - 2.0'
    }
  ];

  const handles = [
    {
      type: 'target',
      position: Position.Left,
      id: 'input'
    },
    {
      type: 'source',
      position: Position.Right,
      id: 'output'
    }
  ];

  return (
    <BaseNode
      id={id}
      data={data}
      selected={selected}
      title="Agentic Worker"
      icon="🤖"
      fields={fields}
      handles={handles}
      category="agentic"
      style={{ minWidth: '280px' }}
    />
  );
};

// Email Worker Node
export const EmailWorkerNode = ({ id, data, selected }) => {
  const fields = [
    {
      type: 'text',
      name: 'to_email',
      label: 'To Email',
      defaultValue: '',
      placeholder: 'recipient@example.com'
    },
    {
      type: 'text',
      name: 'subject',
      label: 'Subject',
      defaultValue: '',
      placeholder: 'Email subject line'
    },
    {
      type: 'textarea',
      name: 'body',
      label: 'Email Body',
      defaultValue: '',
      placeholder: 'Email content (supports {{variables}})'
    },
    {
      type: 'select',
      name: 'email_type',
      label: 'Email Type',
      defaultValue: 'text',
      options: [
        { value: 'text', label: 'Plain Text' },
        { value: 'html', label: 'HTML' },
        { value: 'template', label: 'Template' }
      ]
    }
  ];

  const handles = [
    {
      type: 'target',
      position: Position.Left,
      id: 'trigger'
    },
    {
      type: 'source',
      position: Position.Right,
      id: 'success',
      style: { top: '40%' }
    },
    {
      type: 'source',
      position: Position.Right,
      id: 'error',
      style: { top: '60%' }
    }
  ];

  return (
    <BaseNode
      id={id}
      data={data}
      selected={selected}
      title="Email Worker"
      icon="📧"
      fields={fields}
      handles={handles}
      category="email"
      style={{ minWidth: '260px' }}
    />
  );
};

// API Call Worker Node
export const APICallWorkerNode = ({ id, data, selected }) => {
  const fields = [
    {
      type: 'text',
      name: 'url',
      label: 'API URL',
      defaultValue: 'https://api.example.com',
      placeholder: 'Enter API endpoint'
    },
    {
      type: 'select',
      name: 'method',
      label: 'HTTP Method',
      defaultValue: 'GET',
      options: [
        { value: 'GET', label: 'GET' },
        { value: 'POST', label: 'POST' },
        { value: 'PUT', label: 'PUT' },
        { value: 'DELETE', label: 'DELETE' },
        { value: 'PATCH', label: 'PATCH' }
      ]
    },
    {
      type: 'textarea',
      name: 'headers',
      label: 'Headers (JSON)',
      defaultValue: '{"Content-Type": "application/json"}',
      placeholder: 'Enter headers as JSON'
    },
    {
      type: 'textarea',
      name: 'body',
      label: 'Request Body (JSON)',
      defaultValue: '',
      placeholder: 'Enter request body as JSON'
    },
    {
      type: 'text',
      name: 'timeout',
      label: 'Timeout (seconds)',
      defaultValue: '30',
      placeholder: 'Request timeout in seconds'
    }
  ];

  const handles = [
    {
      type: 'target',
      position: Position.Left,
      id: 'trigger'
    },
    {
      type: 'source',
      position: Position.Right,
      id: 'response',
      style: { top: '40%' }
    },
    {
      type: 'source',
      position: Position.Right,
      id: 'error',
      style: { top: '60%' }
    }
  ];

  return (
    <BaseNode
      id={id}
      data={data}
      selected={selected}
      title="API Call Worker"
      icon="🌐"
      fields={fields}
      handles={handles}
      category="api"
      style={{ minWidth: '300px' }}
    />
  );
};

// Webhook Listener Node
export const WebhookListenerNode = ({ id, data, selected }) => {
  const fields = [
    {
      type: 'text',
      name: 'endpoint_path',
      label: 'Webhook Path',
      defaultValue: '/webhook',
      placeholder: 'Enter webhook endpoint path'
    },
    {
      type: 'select',
      name: 'method',
      label: 'HTTP Method',
      defaultValue: 'POST',
      options: [
        { value: 'POST', label: 'POST' },
        { value: 'GET', label: 'GET' },
        { value: 'PUT', label: 'PUT' },
        { value: 'DELETE', label: 'DELETE' }
      ]
    },
    {
      type: 'select',
      name: 'auth_type',
      label: 'Authentication',
      defaultValue: 'none',
      options: [
        { value: 'none', label: 'None' },
        { value: 'apikey', label: 'API Key' },
        { value: 'bearer', label: 'Bearer Token' },
        { value: 'basic', label: 'Basic Auth' }
      ]
    },
    {
      type: 'textarea',
      name: 'validation_rules',
      label: 'Validation Rules (JSON)',
      defaultValue: '{}',
      placeholder: 'Define validation rules for incoming data'
    }
  ];

  const handles = [
    {
      type: 'source',
      position: Position.Right,
      id: 'data',
      style: { top: '30%' }
    },
    {
      type: 'source',
      position: Position.Right,
      id: 'headers',
      style: { top: '50%' }
    },
    {
      type: 'source',
      position: Position.Right,
      id: 'timestamp',
      style: { top: '70%' }
    }
  ];

  return (
    <BaseNode
      id={id}
      data={data}
      selected={selected}
      title="Webhook Listener"
      icon="🪝"
      fields={fields}
      handles={handles}
      category="webhook"
      style={{ minWidth: '280px' }}
    />
  );
};

// Scheduler Worker Node
export const SchedulerWorkerNode = ({ id, data, selected }) => {
  const fields = [
    {
      type: 'select',
      name: 'schedule_type',
      label: 'Schedule Type',
      defaultValue: 'delay',
      options: [
        { value: 'delay', label: 'Delay' },
        { value: 'interval', label: 'Interval' },
        { value: 'cron', label: 'Cron Expression' },
        { value: 'once', label: 'Once at specific time' }
      ]
    },
    {
      type: 'text',
      name: 'delay_seconds',
      label: 'Delay (seconds)',
      defaultValue: '60',
      placeholder: 'Delay in seconds'
    },
    {
      type: 'text',
      name: 'cron_expression',
      label: 'Cron Expression',
      defaultValue: '',
      placeholder: '0 0 * * * (daily at midnight)'
    },
    {
      type: 'text',
      name: 'timezone',
      label: 'Timezone',
      defaultValue: 'UTC',
      placeholder: 'UTC, America/New_York, etc.'
    }
  ];

  const handles = [
    {
      type: 'target',
      position: Position.Left,
      id: 'trigger'
    },
    {
      type: 'source',
      position: Position.Right,
      id: 'tick',
      style: { top: '40%' }
    },
    {
      type: 'source',
      position: Position.Right,
      id: 'complete',
      style: { top: '60%' }
    }
  ];

  return (
    <BaseNode
      id={id}
      data={data}
      selected={selected}
      title="Scheduler Worker"
      icon="⏰"
      fields={fields}
      handles={handles}
      category="scheduler"
      style={{ minWidth: '260px' }}
    />
  );
};

// Human Task Node
export const HumanTaskNode = ({ id, data, selected }) => {
  const fields = [
    {
      type: 'text',
      name: 'task_title',
      label: 'Task Title',
      defaultValue: '',
      placeholder: 'Human task title'
    },
    {
      type: 'textarea',
      name: 'task_description',
      label: 'Task Description',
      defaultValue: '',
      placeholder: 'Describe what the human needs to do'
    },
    {
      type: 'select',
      name: 'task_type',
      label: 'Task Type',
      defaultValue: 'approval',
      options: [
        { value: 'approval', label: 'Approval' },
        { value: 'input', label: 'Input Required' },
        { value: 'review', label: 'Review' },
        { value: 'decision', label: 'Decision' }
      ]
    },
    {
      type: 'textarea',
      name: 'instructions',
      label: 'Instructions',
      defaultValue: '',
      placeholder: 'Detailed instructions for the human'
    },
    {
      type: 'text',
      name: 'timeout_hours',
      label: 'Timeout (hours)',
      defaultValue: '24',
      placeholder: 'Hours before task expires'
    }
  ];

  const handles = [
    {
      type: 'target',
      position: Position.Left,
      id: 'trigger'
    },
    {
      type: 'source',
      position: Position.Right,
      id: 'approved',
      style: { top: '30%' }
    },
    {
      type: 'source',
      position: Position.Right,
      id: 'rejected',
      style: { top: '50%' }
    },
    {
      type: 'source',
      position: Position.Right,
      id: 'timeout',
      style: { top: '70%' }
    }
  ];

  return (
    <BaseNode
      id={id}
      data={data}
      selected={selected}
      title="Human Task"
      icon="👤"
      fields={fields}
      handles={handles}
      category="human"
      style={{ minWidth: '280px' }}
    />
  );
};
