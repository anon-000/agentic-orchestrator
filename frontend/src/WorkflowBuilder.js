// WorkflowBuilder.js - Workflow builder page component

import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { 
  Header,
  Canvas 
} from './components/Layout';
import { SidebarToolbar } from './sidebar';
import { PipelineUI } from './ui';
import { SubmitButton } from './submit';
import { WorkflowManager } from './components/WorkflowManager';
import { enterpriseTheme } from './styles/theme';
import { useStore } from './store';

const API_BASE_URL = 'http://localhost:8080';

export const WorkflowBuilder = () => {
  const { workflowId } = useParams();
  const navigate = useNavigate();
  const [isPublished, setIsPublished] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [isPublishing, setIsPublishing] = useState(false);
  const [showWorkflowManager, setShowWorkflowManager] = useState(false);
  const [workflowName, setWorkflowName] = useState('');
  const nodes = useStore(state => state.nodes);
  const edges = useStore(state => state.edges);
  const { clearWorkflow, loadWorkflow } = useStore();

  const mainContentStyle = {
    display: 'flex',
    flex: 1,
    height: 'calc(100vh - 40px)', // Account for header
  };

  const createWorkflow = async () => {
    const workflowData = {
      name: workflowName || `Workflow ${new Date().toISOString()}`,
      description: 'Created from VectorShift Pipeline Builder',
      status: 'draft',
      nodes: nodes.map(node => ({
        id: node.id,
        type: node.type,
        name: node.data?.task_title || node.data?.prompt || node.data?.url || node.type,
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
      name: workflowName || `Workflow ${new Date().toISOString()}`,
      description: 'Updated from VectorShift Pipeline Builder',
      status: 'draft',
      nodes: nodes.map(node => ({
        id: node.id || null, // Send null for new nodes (no ID)
        type: node.type,
        name: node.data?.task_title || node.data?.prompt || node.data?.url || node.type,
        config: node.data,
        position: node.position
      })),
      connections: edges.map(edge => ({
        id: edge.id || null, // Send null for new connections (no ID)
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

  const getWorkflow = async (workflowId) => {
    const response = await fetch(`${API_BASE_URL}/workflows/${workflowId}`, {
      method: 'GET',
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

  const handleSave = async () => {
    setIsSaving(true);
    try {
      let currentWorkflowId = workflowId;
      
      if (!currentWorkflowId) {
        // Step 1: Create new workflow first
        currentWorkflowId = await createWorkflow();
        // Navigate to the new workflow URL
        navigate(`/workflow/${currentWorkflowId}`);
        alert(`Workflow created successfully! 🎉\n\nWorkflow ID: ${currentWorkflowId}\n\nYou can now save nodes and connections.`);
      } else {
        // Step 2: Save nodes and connections to existing workflow
        const result = await saveWorkflowNodesAndConnections(currentWorkflowId);
        
        // If new nodes were created, we need to reload the workflow to get the new IDs
        if (result.nodes_created > 0) {
          console.log('New nodes created, reloading workflow to get updated IDs...');
          const updatedWorkflow = await getWorkflow(currentWorkflowId);
          if (updatedWorkflow) {
            // Update the local state with the workflow data from backend
            loadWorkflow(updatedWorkflow.nodes, updatedWorkflow.connections);
          }
        }
        
        alert(`Workflow saved successfully! ✅\n\nWorkflow ID: ${currentWorkflowId}\n\nNodes created: ${result.nodes_created}\nNodes updated: ${result.nodes_updated}\nConnections created: ${result.connections_created}\nConnections updated: ${result.connections_updated}\n\n${result.message}`);
      }
    } catch (error) {
      console.error('Save error:', error);
      alert(`Save Error ❌\n\n${error.message}\n\nEnsure API Dashboard service is running (port 8080)`);
    } finally {
      setIsSaving(false);
    }
  };

  const handleDeploy = async () => {
    setIsPublishing(true);
    try {
      let currentWorkflowId = workflowId;
      
      // Step 1: Create workflow if not exists
      if (!currentWorkflowId) {
        currentWorkflowId = await createWorkflow();
        navigate(`/workflow/${currentWorkflowId}`);
      } else {
        // Step 2: Save nodes and connections to existing workflow
        await saveWorkflowNodesAndConnections(currentWorkflowId);
      }

      // Step 3: Publish workflow
      await publishWorkflow(currentWorkflowId);
      setIsPublished(true);
      
      alert(`Workflow deployed successfully! 🚀\n\nWorkflow ID: ${currentWorkflowId}\nStatus: Published and ready for execution\n\nLocal changes have been synced to backend.`);
    } catch (error) {
      console.error('Deploy error:', error);
      alert(`Deploy Error ❌\n\n${error.message}\n\nEnsure API Dashboard service is running (port 8080)`);
    } finally {
      setIsPublishing(false);
    }
  };

  const handleLoadWorkflow = (frontendNodes, frontendEdges, loadedWorkflowId) => {
    // Clear current workflow and load new one
    clearWorkflow();
    loadWorkflow(frontendNodes, frontendEdges);
    
    setIsPublished(false); // Reset published status when loading
    navigate(`/workflow/${loadedWorkflowId}`);
  };

  // Load workflow when component mounts or workflowId changes
  useEffect(() => {
    const loadWorkflowData = async () => {
      if (!workflowId) return;

      try {
        const response = await fetch(`${API_BASE_URL}/workflows/${workflowId}`);
        if (!response.ok) {
          throw new Error(`HTTP error! status: ${response.status}`);
        }
        const workflow = await response.json();
        
        // Convert backend workflow format to frontend format
        const frontendNodes = workflow.nodes?.map(node => ({
          id: node.id,
          type: node.type,
          position: node.position || { x: 100, y: 100 },
          data: node.config || {}
        })) || [];

        const frontendEdges = workflow.connections?.map(conn => ({
          id: conn.id || `${conn.from_node}-${conn.to_node}`,
          source: conn.from_node,
          target: conn.to_node,
          sourceHandle: `${conn.from_node}-output`,
          targetHandle: `${conn.to_node}-input`,
          type: 'smoothstep',
          animated: true,
          markerEnd: {type: 'arrowclosed', height: '20px', width: '20px'},
          label: conn.label || ''
        })) || [];

        console.log('Frontend edges being loaded:', frontendEdges);
        console.log('Original connections from API:', workflow.connections);

        // Clear current workflow and load new one
        clearWorkflow();
        loadWorkflow(frontendNodes, frontendEdges);
        
        setIsPublished(workflow.status === 'published');
        setWorkflowName(workflow.name || '');
      } catch (err) {
        console.error('Error loading workflow:', err);
        alert(`Failed to load workflow: ${err.message}`);
        navigate('/');
      }
    };

    loadWorkflowData();
  }, [workflowId, clearWorkflow, loadWorkflow, navigate]);

  const buttonStyle = {
    background: 'none',
    border: `1px solid ${enterpriseTheme.colors.border.medium}`,
    borderRadius: enterpriseTheme.borderRadius.sm,
    padding: `${enterpriseTheme.spacing.xs} ${enterpriseTheme.spacing.sm}`,
    fontSize: enterpriseTheme.typography.fontSize.xs,
    color: enterpriseTheme.colors.text.secondary,
    cursor: 'pointer',
    fontFamily: 'inherit',
    transition: 'all 0.2s ease',
    opacity: (isSaving || isPublishing) ? 0.6 : 1,
    pointerEvents: (isSaving || isPublishing) ? 'none' : 'auto'
  };

  return (
    <>
      {/* Header */}
      <Header>
        <div style={{ display: 'flex', alignItems: 'center', gap: enterpriseTheme.spacing.md }}>
          <span style={{ 
            color: enterpriseTheme.colors.primary,
            fontWeight: enterpriseTheme.typography.fontWeight.semibold 
          }}>
            VectorShift
          </span>
          <span style={{ 
            color: enterpriseTheme.colors.text.tertiary,
            fontSize: enterpriseTheme.typography.fontSize.xs 
          }}>
            Pipeline Builder
          </span>
          {workflowId && (
            <span style={{ 
              color: enterpriseTheme.colors.text.tertiary,
              fontSize: enterpriseTheme.typography.fontSize.xs,
              fontFamily: enterpriseTheme.typography.fontFamily.mono,
              backgroundColor: enterpriseTheme.colors.background.primary,
              padding: `${enterpriseTheme.spacing.xs} ${enterpriseTheme.spacing.sm}`,
              borderRadius: enterpriseTheme.borderRadius.sm,
              border: `1px solid ${enterpriseTheme.colors.border.light}`
            }}>
              ID: {workflowId.slice(0, 8)}...
            </span>
          )}
          {isPublished && (
            <span style={{ 
              color: enterpriseTheme.colors.semantic.success,
              fontSize: enterpriseTheme.typography.fontSize.xs,
              fontWeight: enterpriseTheme.typography.fontWeight.medium
            }}>
              ✅ Published
            </span>
          )}
        </div>
        
        <div style={{ display: 'flex', alignItems: 'center', gap: enterpriseTheme.spacing.sm }}>
          <button 
            style={buttonStyle}
            onClick={() => navigate('/')}
            title="Back to dashboard"
          >
            🏠 Dashboard
          </button>
          <button 
            style={buttonStyle}
            onClick={() => setShowWorkflowManager(true)}
            title="Load existing workflow"
          >
            📂 Load
          </button>
          <button 
            style={buttonStyle}
            onClick={handleSave}
            disabled={isSaving || isPublishing}
            title="Save workflow as draft"
          >
            {isSaving ? '⏳ Saving...' : '💾 Save'}
          </button>
          <button 
            style={buttonStyle}
            onClick={handleDeploy}
            disabled={isSaving || isPublishing}
            title="Publish workflow for execution"
          >
            {isPublishing ? '⏳ Deploying...' : '🚀 Deploy'}
          </button>
        </div>
      </Header>

      {/* Main Content Area with Sidebar */}
      <div style={mainContentStyle}>
        {/* Left Sidebar with Nodes */}
        <SidebarToolbar />
        
        {/* Canvas-centric workspace */}
        <Canvas>
          <PipelineUI />
        </Canvas>
      </div>

      {/* Floating Action Button for Submit */}
      <SubmitButton />

      {/* Workflow Manager Modal */}
      {showWorkflowManager && (
        <WorkflowManager
          onLoadWorkflow={handleLoadWorkflow}
          onClose={() => setShowWorkflowManager(false)}
        />
      )}
    </>
  );
};
