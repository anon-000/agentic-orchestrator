// submit.js - Enhanced submit component with backend integration

import { useState } from 'react';
import { useStore } from './store';
import { FloatingActionButton } from './components/Layout';
import { WorkflowStatus } from './components/WorkflowStatus';
import { enterpriseTheme } from './styles/theme';

const API_BASE_URL = 'http://localhost:8080'; // API Dashboard service

export const SubmitButton = () => {
  const [isLoading, setIsLoading] = useState(false);
  const [workflowId, setWorkflowId] = useState(null);
  const [isPublished, setIsPublished] = useState(false);
  const [currentRunId, setCurrentRunId] = useState(null);
  const [showStatus, setShowStatus] = useState(false);
  const nodes = useStore(state => state.nodes);
  const edges = useStore(state => state.edges);

  const validateWorkflow = () => {
    if (nodes.length === 0) {
      throw new Error('Workflow must have at least one node');
    }
    
    // Check for at least one worker node (backend requirement)
    const workerNodes = nodes.filter(node => 
      ['agentic-worker', 'email-worker', 'api-call-worker', 'webhook-listener', 'scheduler-worker', 'human-task'].includes(node.type)
    );
    
    if (workerNodes.length === 0) {
      throw new Error('Workflow must have at least one worker node (Agentic Worker, Email Worker, API Call Worker, Webhook Listener, Scheduler Worker, or Human Task)');
    }
    
    return true;
  };

  const createWorkflow = async () => {
    const workflowData = {
      name: `Workflow ${new Date().toISOString()}`,
      description: 'Created from VectorShift Pipeline Builder',
      status: 'draft'
    };

    const response = await fetch(`${API_BASE_URL}/workflows`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(workflowData)
    });

    if (!response.ok) {
      const errorData = await response.json();
      throw new Error(errorData.detail || `HTTP error! status: ${response.status}`);
    }

    const result = await response.json();
    return result.workflow_id;
  };

  const saveWorkflowNodesAndConnections = async (workflowId) => {
    const workflowData = {
      name: `Workflow ${new Date().toISOString()}`,
      description: 'Created from VectorShift Pipeline Builder',
      status: 'draft',
      nodes: nodes.map(node => ({
        id: node.id || null, // Send null for new nodes (no ID)
        type: node.type,
        name: node.data?.inputName || node.data?.outputName || node.type,
        config: node.data,
        position: node.position
      })),
      connections: edges.map(edge => ({
        from_node: edge.source,
        to_node: edge.target,
        from_handle: edge.sourceHandle,
        to_handle: edge.targetHandle
      }))
    };

    const response = await fetch(`${API_BASE_URL}/workflows/${workflowId}/save`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(workflowData)
    });

    if (!response.ok) {
      const errorData = await response.json();
      throw new Error(errorData.detail || `HTTP error! status: ${response.status}`);
    }

    return await response.json();
  };

  const publishWorkflow = async (workflowId) => {
    const response = await fetch(`${API_BASE_URL}/workflows/${workflowId}/publish`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      }
    });

    if (!response.ok) {
      const errorData = await response.json();
      throw new Error(errorData.detail || `HTTP error! status: ${response.status}`);
    }

    return await response.json();
  };

  const triggerWorkflow = async (workflowId) => {
    const triggerData = {
      input: {},
      trigger_type: 'manual',
      external_ref: `frontend-${Date.now()}`
    };

    const response = await fetch(`${API_BASE_URL}/workflows/${workflowId}/trigger`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(triggerData)
    });

    if (!response.ok) {
      const errorData = await response.json();
      throw new Error(errorData.detail || `HTTP error! status: ${response.status}`);
    }

    return await response.json();
  };

  const handleSubmit = async () => {
    setIsLoading(true);
    
    try {
      // Validate workflow
      validateWorkflow();

      let currentWorkflowId = workflowId;

      // Step 1: Create workflow if not exists
      if (!currentWorkflowId) {
        console.log('Creating new workflow...');
        currentWorkflowId = await createWorkflow();
        setWorkflowId(currentWorkflowId);
        console.log('Workflow created:', currentWorkflowId);
      }

      // Step 2: Save nodes and connections to workflow
      console.log('Saving nodes and connections...');
      const saveResult = await saveWorkflowNodesAndConnections(currentWorkflowId);
      console.log('Nodes and connections saved:', saveResult);

      // Step 3: Publish workflow if not published
      if (!isPublished) {
        console.log('Publishing workflow...');
        await publishWorkflow(currentWorkflowId);
        setIsPublished(true);
        console.log('Workflow published');
      }

      // Step 4: Trigger workflow execution
      console.log('Triggering workflow execution...');
      const triggerResult = await triggerWorkflow(currentWorkflowId);
      console.log('Workflow triggered:', triggerResult);

      // Store run ID for status tracking
      if (triggerResult.run_id) {
        setCurrentRunId(triggerResult.run_id);
        setShowStatus(true);
      }

      // Success message
      const successMessage = `Workflow Successfully Executed! 🎉

📋 Workflow ID: ${currentWorkflowId}
🚀 Status: ${triggerResult.status}
📊 Nodes: ${nodes.length}
🔗 Connections: ${edges.length}

Your workflow has been:
✅ Created and saved
✅ Published and validated  
✅ Triggered for execution

${triggerResult.run_id ? `Run ID: ${triggerResult.run_id}` : ''}

${triggerResult.run_id ? 'Click the status button to monitor execution.' : 'Check the backend logs for execution details.'}`;

      alert(successMessage);

    } catch (error) {
      console.error('Workflow submission error:', error);
      
      const errorMessage = `Workflow Submission Error ❌

${error.message}

Troubleshooting:
• Ensure API Dashboard service is running (port 8080)
• Check that all nodes are properly configured
• Verify workflow has at least one worker node
• Check network connectivity`;

      alert(errorMessage);
    } finally {
      setIsLoading(false);
    }
  };

  const getButtonText = () => {
    if (isLoading) return '⏳';
    if (!workflowId) return '🚀 Create & Run';
    if (!isPublished) return '📤 Publish & Run';
    return '▶️ Run';
  };

  const getButtonTitle = () => {
    if (!workflowId) return 'Create new workflow and execute';
    if (!isPublished) return 'Publish workflow and execute';
    return 'Execute published workflow';
  };

  return (
    <>
      <FloatingActionButton
        onClick={handleSubmit}
        disabled={isLoading}
        title={getButtonTitle()}
      >
        {getButtonText()}
      </FloatingActionButton>

      {/* Status Button - only show if we have a run ID */}
      {currentRunId && (
        <button
          onClick={() => setShowStatus(true)}
          title="View execution status"
          style={{
            position: 'fixed',
            bottom: '80px',
            right: '24px',
            width: '48px',
            height: '48px',
            backgroundColor: enterpriseTheme.colors.semantic.info,
            color: enterpriseTheme.colors.text.inverse,
            border: 'none',
            borderRadius: enterpriseTheme.borderRadius.full,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            cursor: 'pointer',
            boxShadow: enterpriseTheme.shadows.lg,
            fontSize: '16px',
            fontWeight: enterpriseTheme.typography.fontWeight.medium,
            transition: 'all 0.2s ease',
            zIndex: enterpriseTheme.zIndex.fixed,
            fontFamily: enterpriseTheme.typography.fontFamily.sans,
          }}
        >
          📊
        </button>
      )}

      {/* Workflow Status Modal */}
      {showStatus && currentRunId && (
        <WorkflowStatus
          workflowId={workflowId}
          runId={currentRunId}
          onClose={() => setShowStatus(false)}
        />
      )}
    </>
  );
};