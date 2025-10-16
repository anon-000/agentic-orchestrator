// Updated llmNode.js with clean imports

import { BaseNode } from '../components/Nodes';
import { Position } from 'reactflow';
import { enterpriseTheme } from '../styles/theme';

export const LLMNode = ({ id, data, selected }) => {
  const fields = [
    {
      type: 'select',
      name: 'model',
      label: 'Model',
      defaultValue: 'gpt-4',
      options: [
        { value: 'gpt-4', label: 'GPT-4' },
        { value: 'gpt-3.5-turbo', label: 'GPT-3.5 Turbo' },
        { value: 'claude-3', label: 'Claude 3' },
        { value: 'llama-2', label: 'Llama 2' }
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
      id: 'system',
      style: { top: '40%' }
    },
    {
      type: 'target',
      position: Position.Left,
      id: 'prompt',
      style: { top: '60%' }
    },
    {
      type: 'source',
      position: Position.Right,
      id: 'response'
    }
  ];

  return (
    <BaseNode
      id={id}
      data={data}
      selected={selected}
      title="LLM"
      icon="🤖"
      fields={fields}
      handles={handles}
      category="llm"
    >
      <div style={{ 
        fontSize: enterpriseTheme.typography.fontSize.xs,
        color: enterpriseTheme.colors.text.tertiary,
        fontStyle: 'italic',
        textAlign: 'center',
        marginTop: enterpriseTheme.spacing.sm,
        padding: enterpriseTheme.spacing.sm,
        backgroundColor: enterpriseTheme.colors.background.primary,
        borderRadius: enterpriseTheme.borderRadius.sm,
        border: `1px solid ${enterpriseTheme.colors.border.light}`
      }}>
        Large Language Model processor
      </div>
    </BaseNode>
  );
};