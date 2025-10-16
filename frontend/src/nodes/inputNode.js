// Updated inputNode.js with clean imports

import { BaseNode } from '../components/Nodes';
import { Position } from 'reactflow';

export const InputNode = ({ id, data, selected }) => {
  const fields = [
    {
      type: 'text',
      name: 'inputName',
      label: 'Name',
      defaultValue: id.replace('customInput-', 'input_'),
      placeholder: 'Enter input name'
    },
    {
      type: 'select',
      name: 'inputType',
      label: 'Type',
      defaultValue: 'Text',
      options: [
        { value: 'Text', label: 'Text' },
        { value: 'File', label: 'File' },
        { value: 'Number', label: 'Number' },
        { value: 'Boolean', label: 'Boolean' }
      ]
    }
  ];

  const handles = [
    {
      type: 'source',
      position: Position.Right,
      id: 'value'
    }
  ];

  return (
    <BaseNode
      id={id}
      data={data}
      selected={selected}
      title="Input"
      icon="📥"
      fields={fields}
      handles={handles}
      category="input"
    />
  );
};