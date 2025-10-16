// ui.js - Clean canvas with professional styling

import { useState, useRef, useCallback } from 'react';
import ReactFlow, { Controls, Background, MiniMap } from 'reactflow';
import { useStore } from './store';
import { shallow } from 'zustand/shallow';
import { 
  AgenticWorkerNode,
  EmailWorkerNode,
  APICallWorkerNode,
  WebhookListenerNode,
  SchedulerWorkerNode,
  HumanTaskNode
} from './components/BackendNodeTypes';
import { enterpriseTheme } from './styles/theme';

import 'reactflow/dist/style.css';

const gridSize = 20;
const proOptions = { hideAttribution: true };
const nodeTypes = {
  'agentic-worker': AgenticWorkerNode,
  'email-worker': EmailWorkerNode,
  'api-call-worker': APICallWorkerNode,
  'webhook-listener': WebhookListenerNode,
  'scheduler-worker': SchedulerWorkerNode,
  'human-task': HumanTaskNode,
};

const selector = (state) => ({
  nodes: state.nodes,
  edges: state.edges,
  getNodeID: state.getNodeID,
  addNode: state.addNode,
  onNodesChange: state.onNodesChange,
  onEdgesChange: state.onEdgesChange,
  onConnect: state.onConnect,
});

export const PipelineUI = () => {
    const reactFlowWrapper = useRef(null);
    const [reactFlowInstance, setReactFlowInstance] = useState(null);
    const {
      nodes,
      edges,
      getNodeID,
      addNode,
      onNodesChange,
      onEdgesChange,
      onConnect
    } = useStore(selector, shallow);

    console.log('PipelineUI rendering with:', { nodes, edges });

    const getInitNodeData = (nodeID, type) => {
      // Initialize with default data based on node type
      const defaultData = {
        id: nodeID,
        nodeType: type,
        // Add default configuration based on node type
        ...(type === 'agentic-worker' && {
          prompt: 'Analyze the input data and provide insights.',
          model: 'qwen2:7b',
          temperature: '0.7'
        }),
        ...(type === 'email-worker' && {
          to_email: '',
          subject: '',
          body: '',
          email_type: 'text'
        }),
        ...(type === 'api-call-worker' && {
          url: 'https://api.example.com',
          method: 'GET',
          headers: '{"Content-Type": "application/json"}',
          body: '',
          timeout: '30'
        }),
        ...(type === 'webhook-listener' && {
          endpoint_path: '/webhook',
          method: 'POST',
          auth_type: 'none',
          validation_rules: '{}'
        }),
        ...(type === 'scheduler-worker' && {
          schedule_type: 'delay',
          delay_seconds: '60',
          cron_expression: '',
          timezone: 'UTC'
        }),
        ...(type === 'human-task' && {
          task_title: '',
          task_description: '',
          task_type: 'approval',
          instructions: '',
          timeout_hours: '24'
        })
      };
      return defaultData;
    }

    const onDrop = useCallback(
        (event) => {
          event.preventDefault();
    
          const reactFlowBounds = reactFlowWrapper.current.getBoundingClientRect();
          if (event?.dataTransfer?.getData('application/reactflow')) {
            const appData = JSON.parse(event.dataTransfer.getData('application/reactflow'));
            const type = appData?.nodeType;
      
            if (typeof type === 'undefined' || !type) {
              return;
            }
      
            const position = reactFlowInstance.project({
              x: event.clientX - reactFlowBounds.left,
              y: event.clientY - reactFlowBounds.top,
            });

            const nodeID = getNodeID(type);
            const newNode = {
              id: nodeID,
              type,
              position,
              data: getInitNodeData(nodeID, type),
            };
      
            addNode(newNode);
          }
        },
        [reactFlowInstance, getNodeID, addNode]
    );

    const onDragOver = useCallback((event) => {
        event.preventDefault();
        event.dataTransfer.dropEffect = 'move';
    }, []);

    const flowStyles = {
      width: '100%',
      height: '100%',
      backgroundColor: enterpriseTheme.colors.background.primary,
    };

    return (
        <div ref={reactFlowWrapper} style={flowStyles}>
            <ReactFlow
                nodes={nodes}
                edges={edges}
                onNodesChange={onNodesChange}
                onEdgesChange={onEdgesChange}
                onConnect={onConnect}
                onDrop={onDrop}
                onDragOver={onDragOver}
                onInit={setReactFlowInstance}
                nodeTypes={nodeTypes}
                proOptions={proOptions}
                snapGrid={[gridSize, gridSize]}
                connectionLineType='smoothstep'
                fitView
                attributionPosition="bottom-left"
            >
                <Background 
                  color={enterpriseTheme.colors.gray[300]}
                  gap={gridSize} 
                  size={1}
                  style={{ backgroundColor: enterpriseTheme.colors.background.primary }}
                />
                <Controls 
                  style={{
                    background: enterpriseTheme.colors.background.secondary,
                    border: `1px solid ${enterpriseTheme.colors.border.light}`,
                    borderRadius: enterpriseTheme.borderRadius.lg,
                    boxShadow: enterpriseTheme.shadows.lg,
                  }}
                />
                <MiniMap 
                  nodeStrokeColor={(n) => {
                    const nodeColors = {
                      'agentic-worker': enterpriseTheme.colors.primary,
                      'email-worker': enterpriseTheme.colors.semantic.info,
                      'api-call-worker': '#0284c7',
                      'webhook-listener': '#be185d',
                      'scheduler-worker': '#ea580c',
                      'human-task': '#059669'
                    };
                    return nodeColors[n.type] || enterpriseTheme.colors.gray[400];
                  }}
                  nodeColor={(n) => {
                    const nodeMap = {
                      'agentic-worker': enterpriseTheme.colors.nodes.llm,
                      'email-worker': enterpriseTheme.colors.nodes.api,
                      'api-call-worker': enterpriseTheme.colors.nodes.api,
                      'webhook-listener': enterpriseTheme.colors.nodes.webhook,
                      'scheduler-worker': enterpriseTheme.colors.nodes.timer,
                      'human-task': enterpriseTheme.colors.nodes.filter
                    };
                    return nodeMap[n.type] || enterpriseTheme.colors.nodes.input;
                  }}
                  nodeBorderRadius={parseInt(enterpriseTheme.borderRadius.lg)}
                  style={{
                    background: enterpriseTheme.colors.background.secondary,
                    border: `1px solid ${enterpriseTheme.colors.border.light}`,
                    borderRadius: enterpriseTheme.borderRadius.lg,
                    boxShadow: enterpriseTheme.shadows.lg,
                  }}
                />
            </ReactFlow>
        </div>
    )
}