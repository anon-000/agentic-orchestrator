// Updated outputNode.js with clean imports

import { BaseNode } from '../components/Nodes';
import { Position } from 'reactflow';

export const OutputNode = ({ id, data, selected }) => {
  const fields = [
    {
      type: 'text',
      name: 'outputName',
      label: 'Name',
      defaultValue: id.replace('customOutput-', 'output_'),
      placeholder: 'Enter output name'
    },
    {
      type: 'select',
      name: 'outputType',
      label: 'Type',
      defaultValue: 'Text',
      options: [
        { value: 'Text', label: 'Text' },
        { value: 'Image', label: 'Image' },
        { value: 'File', label: 'File' },
        { value: 'JSON', label: 'JSON' }
      ]
    }
  ];

  const handles = [
    {
      type: 'target',
      position: Position.Left,
      id: 'value'
    }
  ];

  return (
    <BaseNode
      id={id}
      data={data}
      selected={selected}
      title="Output"
      icon="📤"
      fields={fields}
      handles={handles}
      category="output"
    />
  );
};