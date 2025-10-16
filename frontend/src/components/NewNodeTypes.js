// NewNodeTypes.js - Additional node types using BaseNode

import { BaseNode } from './Nodes';
import { Position } from 'reactflow';

// API Node
export const APINode = ({ id, data, selected }) => {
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
      label: 'Method',
      defaultValue: 'GET',
      options: [
        { value: 'GET', label: 'GET' },
        { value: 'POST', label: 'POST' },
        { value: 'PUT', label: 'PUT' },
        { value: 'DELETE', label: 'DELETE' }
      ]
    },
    {
      type: 'textarea',
      name: 'headers',
      label: 'Headers (JSON)',
      defaultValue: '{"Content-Type": "application/json"}',
      placeholder: 'Enter headers as JSON'
    }
  ];

  const handles = [
    {
      type: 'target',
      position: Position.Left,
      id: 'data',
      style: { top: '35%' }
    },
    {
      type: 'target',
      position: Position.Left,
      id: 'trigger',
      style: { top: '65%' }
    },
    {
      type: 'source',
      position: Position.Right,
      id: 'response',
      style: { top: '35%' }
    },
    {
      type: 'source',
      position: Position.Right,
      id: 'error',
      style: { top: '65%' }
    }
  ];

  return (
    <BaseNode
      id={id}
      data={data}
      selected={selected}
      title="API Call"
      icon="🌐"
      fields={fields}
      handles={handles}
      category="api"
      style={{ minWidth: '260px' }}
    />
  );
};

// Timer Node
export const TimerNode = ({ id, data, selected }) => {
  const fields = [
    {
      type: 'text',
      name: 'duration',
      label: 'Duration (seconds)',
      defaultValue: '5',
      placeholder: 'Enter duration in seconds'
    },
    {
      type: 'select',
      name: 'type',
      label: 'Timer Type',
      defaultValue: 'delay',
      options: [
        { value: 'delay', label: 'Delay' },
        { value: 'interval', label: 'Interval' },
        { value: 'timeout', label: 'Timeout' }
      ]
    }
  ];

  const handles = [
    {
      type: 'target',
      position: Position.Left,
      id: 'start'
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
      title="Timer"
      icon="⏱️"
      fields={fields}
      handles={handles}
      category="timer"
    />
  );
};

// Math Node
export const MathNode = ({ id, data, selected }) => {
  const fields = [
    {
      type: 'select',
      name: 'operation',
      label: 'Operation',
      defaultValue: 'add',
      options: [
        { value: 'add', label: 'Add (+)' },
        { value: 'subtract', label: 'Subtract (-)' },
        { value: 'multiply', label: 'Multiply (×)' },
        { value: 'divide', label: 'Divide (÷)' },
        { value: 'power', label: 'Power (^)' },
        { value: 'sqrt', label: 'Square Root' },
        { value: 'abs', label: 'Absolute Value' }
      ]
    },
    {
      type: 'text',
      name: 'precision',
      label: 'Decimal Places',
      defaultValue: '2',
      placeholder: 'Number of decimal places'
    }
  ];

  const handles = [
    {
      type: 'target',
      position: Position.Left,
      id: 'a',
      style: { top: '40%' }
    },
    {
      type: 'target',
      position: Position.Left,
      id: 'b',
      style: { top: '60%' }
    },
    {
      type: 'source',
      position: Position.Right,
      id: 'result'
    }
  ];

  return (
    <BaseNode
      id={id}
      data={data}
      selected={selected}
      title="Math"
      icon="🔢"
      fields={fields}
      handles={handles}
      category="math"
    />
  );
};

// Filter Node
export const FilterNode = ({ id, data, selected }) => {
  const fields = [
    {
      type: 'select',
      name: 'condition',
      label: 'Filter Condition',
      defaultValue: 'equals',
      options: [
        { value: 'equals', label: 'Equals' },
        { value: 'contains', label: 'Contains' },
        { value: 'startsWith', label: 'Starts With' },
        { value: 'endsWith', label: 'Ends With' },
        { value: 'greaterThan', label: 'Greater Than' },
        { value: 'lessThan', label: 'Less Than' }
      ]
    },
    {
      type: 'text',
      name: 'filterValue',
      label: 'Filter Value',
      defaultValue: '',
      placeholder: 'Enter value to filter by'
    },
    {
      type: 'select',
      name: 'caseSensitive',
      label: 'Case Sensitive',
      defaultValue: 'false',
      options: [
        { value: 'true', label: 'Yes' },
        { value: 'false', label: 'No' }
      ]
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
      id: 'passed',
      style: { top: '40%' }
    },
    {
      type: 'source',
      position: Position.Right,
      id: 'filtered',
      style: { top: '60%' }
    }
  ];

  return (
    <BaseNode
      id={id}
      data={data}
      selected={selected}
      title="Filter"
      icon="🔍"
      fields={fields}
      handles={handles}
      category="filter"
      style={{ minWidth: '220px' }}
    />
  );
};

// Webhook Node
export const WebhookNode = ({ id, data, selected }) => {
  const fields = [
    {
      type: 'text',
      name: 'endpoint',
      label: 'Webhook Endpoint',
      defaultValue: '/webhook',
      placeholder: 'Enter webhook path'
    },
    {
      type: 'select',
      name: 'method',
      label: 'HTTP Method',
      defaultValue: 'POST',
      options: [
        { value: 'POST', label: 'POST' },
        { value: 'GET', label: 'GET' },
        { value: 'PUT', label: 'PUT' }
      ]
    },
    {
      type: 'select',
      name: 'authentication',
      label: 'Authentication',
      defaultValue: 'none',
      options: [
        { value: 'none', label: 'None' },
        { value: 'apikey', label: 'API Key' },
        { value: 'bearer', label: 'Bearer Token' },
        { value: 'basic', label: 'Basic Auth' }
      ]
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
      title="Webhook"
      icon="🪝"
      fields={fields}
      handles={handles}
      category="webhook"
      style={{ minWidth: '240px' }}
    />
  );
};