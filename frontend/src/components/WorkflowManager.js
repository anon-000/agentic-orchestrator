// WorkflowManager.js - Workflow management and loading component

import React, { useState, useEffect } from 'react';
import { enterpriseTheme } from '../styles/theme';

const API_BASE_URL = 'http://localhost:8080';

export const WorkflowManager = ({ onLoadWorkflow, onClose }) => {
  const [workflows, setWorkflows] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);

  const loadWorkflows = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const response = await fetch(`${API_BASE_URL}/workflows?limit=50`);
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      const data = await response.json();
      setWorkflows(data.workflows || []);
    } catch (err) {
      setError(err.message);
      console.error('Error loading workflows:', err);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadWorkflows();
  }, []);

  const handleLoadWorkflow = async (workflowId) => {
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

      onLoadWorkflow(frontendNodes, frontendEdges, workflowId);
      onClose();
    } catch (err) {
      setError(`Failed to load workflow: ${err.message}`);
    }
  };

  const modalStyle = {
    position: 'fixed',
    top: 0,
    left: 0,
    right: 0,
    bottom: 0,
    backgroundColor: 'rgba(0, 0, 0, 0.5)',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    zIndex: enterpriseTheme.zIndex.modal,
  };

  const contentStyle = {
    backgroundColor: enterpriseTheme.colors.background.secondary,
    borderRadius: enterpriseTheme.borderRadius.lg,
    padding: enterpriseTheme.spacing.lg,
    maxWidth: '600px',
    width: '90%',
    maxHeight: '80vh',
    overflow: 'hidden',
    display: 'flex',
    flexDirection: 'column',
    boxShadow: enterpriseTheme.shadows.xl,
  };

  const headerStyle = {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: enterpriseTheme.spacing.lg,
    paddingBottom: enterpriseTheme.spacing.md,
    borderBottom: `1px solid ${enterpriseTheme.colors.border.light}`,
  };

  const titleStyle = {
    fontSize: enterpriseTheme.typography.fontSize.lg,
    fontWeight: enterpriseTheme.typography.fontWeight.semibold,
    color: enterpriseTheme.colors.text.primary,
  };

  const closeButtonStyle = {
    background: 'none',
    border: 'none',
    fontSize: '20px',
    cursor: 'pointer',
    color: enterpriseTheme.colors.text.secondary,
    padding: enterpriseTheme.spacing.sm,
    borderRadius: enterpriseTheme.borderRadius.sm,
    transition: 'all 0.2s ease',
  };

  const listStyle = {
    flex: 1,
    overflowY: 'auto',
    paddingRight: enterpriseTheme.spacing.sm,
  };

  const workflowItemStyle = {
    padding: enterpriseTheme.spacing.md,
    border: `1px solid ${enterpriseTheme.colors.border.light}`,
    borderRadius: enterpriseTheme.borderRadius.md,
    marginBottom: enterpriseTheme.spacing.sm,
    cursor: 'pointer',
    transition: 'all 0.2s ease',
    backgroundColor: enterpriseTheme.colors.background.primary,
  };

  const workflowItemHoverStyle = {
    ...workflowItemStyle,
    borderColor: enterpriseTheme.colors.primary,
    backgroundColor: enterpriseTheme.colors.primaryLight,
  };

  const workflowNameStyle = {
    fontSize: enterpriseTheme.typography.fontSize.base,
    fontWeight: enterpriseTheme.typography.fontWeight.medium,
    color: enterpriseTheme.colors.text.primary,
    marginBottom: enterpriseTheme.spacing.xs,
  };

  const workflowMetaStyle = {
    fontSize: enterpriseTheme.typography.fontSize.sm,
    color: enterpriseTheme.colors.text.secondary,
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
  };

  const statusStyle = (status) => ({
    padding: `${enterpriseTheme.spacing.xs} ${enterpriseTheme.spacing.sm}`,
    borderRadius: enterpriseTheme.borderRadius.sm,
    fontSize: enterpriseTheme.typography.fontSize.xs,
    fontWeight: enterpriseTheme.typography.fontWeight.medium,
    backgroundColor: status === 'published' 
      ? enterpriseTheme.colors.semantic.success + '20'
      : enterpriseTheme.colors.gray[200],
    color: status === 'published'
      ? enterpriseTheme.colors.semantic.success
      : enterpriseTheme.colors.text.secondary,
  });

  const emptyStateStyle = {
    textAlign: 'center',
    padding: enterpriseTheme.spacing.xl,
    color: enterpriseTheme.colors.text.tertiary,
  };

  const errorStyle = {
    backgroundColor: enterpriseTheme.colors.semantic.error + '20',
    color: enterpriseTheme.colors.semantic.error,
    padding: enterpriseTheme.spacing.md,
    borderRadius: enterpriseTheme.borderRadius.md,
    marginBottom: enterpriseTheme.spacing.md,
    fontSize: enterpriseTheme.typography.fontSize.sm,
  };

  return (
    <div style={modalStyle} onClick={onClose}>
      <div style={contentStyle} onClick={(e) => e.stopPropagation()}>
        <div style={headerStyle}>
          <h2 style={titleStyle}>Load Workflow</h2>
          <button
            style={closeButtonStyle}
            onClick={onClose}
            onMouseEnter={(e) => e.target.style.backgroundColor = enterpriseTheme.colors.gray[100]}
            onMouseLeave={(e) => e.target.style.backgroundColor = 'transparent'}
          >
            ✕
          </button>
        </div>

        {error && (
          <div style={errorStyle}>
            {error}
          </div>
        )}

        <div style={listStyle}>
          {isLoading ? (
            <div style={emptyStateStyle}>
              <div>⏳ Loading workflows...</div>
            </div>
          ) : workflows.length === 0 ? (
            <div style={emptyStateStyle}>
              <div>📝 No workflows found</div>
              <div style={{ fontSize: enterpriseTheme.typography.fontSize.sm, marginTop: enterpriseTheme.spacing.sm }}>
                Create your first workflow by dragging nodes onto the canvas
              </div>
            </div>
          ) : (
            workflows.map((workflow) => (
              <div
                key={workflow.id}
                style={workflowItemStyle}
                onClick={() => handleLoadWorkflow(workflow.id)}
                onMouseEnter={(e) => Object.assign(e.target.style, workflowItemHoverStyle)}
                onMouseLeave={(e) => Object.assign(e.target.style, workflowItemStyle)}
              >
                <div style={workflowNameStyle}>
                  {workflow.name || 'Unnamed Workflow'}
                </div>
                <div style={workflowMetaStyle}>
                  <span>
                    {workflow.nodes?.length || 0} nodes • 
                    {workflow.connections?.length || 0} connections
                  </span>
                  <span style={statusStyle(workflow.status)}>
                    {workflow.status}
                  </span>
                </div>
                {workflow.description && (
                  <div style={{ 
                    fontSize: enterpriseTheme.typography.fontSize.sm,
                    color: enterpriseTheme.colors.text.tertiary,
                    marginTop: enterpriseTheme.spacing.xs,
                    fontStyle: 'italic'
                  }}>
                    {workflow.description}
                  </div>
                )}
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
};
