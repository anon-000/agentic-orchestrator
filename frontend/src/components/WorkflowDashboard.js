// WorkflowDashboard.js - Main dashboard with workflow cards and tabs

import React, { useState, useEffect } from 'react';
import { enterpriseTheme } from '../styles/theme';
import { CreateWorkflowDialog } from './CreateWorkflowDialog';

const API_BASE_URL = 'http://localhost:8080';

export const WorkflowDashboard = ({ onOpenWorkflow }) => {
  const [workflows, setWorkflows] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);
  const [activeTab, setActiveTab] = useState('draft');
  const [showCreateDialog, setShowCreateDialog] = useState(false);

  const loadWorkflows = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const response = await fetch(`${API_BASE_URL}/workflows?limit=100`);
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

  const filteredWorkflows = workflows.filter(workflow => {
    if (activeTab === 'draft') return workflow.status === 'draft';
    if (activeTab === 'published') return workflow.status === 'published';
    return true;
  });

  const getStatusColor = (status) => {
    switch (status) {
      case 'running':
        return enterpriseTheme.colors.semantic.info;
      case 'completed':
        return enterpriseTheme.colors.semantic.success;
      case 'failed':
        return enterpriseTheme.colors.semantic.error;
      case 'paused':
        return enterpriseTheme.colors.semantic.warning;
      case 'draft':
        return enterpriseTheme.colors.gray[500];
      case 'published':
        return enterpriseTheme.colors.semantic.success;
      default:
        return enterpriseTheme.colors.gray[400];
    }
  };

  const getStatusIcon = (status) => {
    switch (status) {
      case 'running':
        return '⏳';
      case 'completed':
        return '✅';
      case 'failed':
        return '❌';
      case 'paused':
        return '⏸️';
      case 'draft':
        return '📝';
      case 'published':
        return '🚀';
      default:
        return '❓';
    }
  };

  const dashboardStyle = {
    minHeight: '100vh',
    backgroundColor: enterpriseTheme.colors.background.primary,
    fontFamily: enterpriseTheme.typography.fontFamily.sans,
  };

  const headerStyle = {
    backgroundColor: enterpriseTheme.colors.background.secondary,
    borderBottom: `1px solid ${enterpriseTheme.colors.border.light}`,
    padding: `${enterpriseTheme.spacing.lg} ${enterpriseTheme.spacing.xl}`,
    boxShadow: enterpriseTheme.shadows.sm,
  };

  const titleStyle = {
    fontSize: enterpriseTheme.typography.fontSize['2xl'],
    fontWeight: enterpriseTheme.typography.fontWeight.bold,
    color: enterpriseTheme.colors.text.primary,
    marginBottom: enterpriseTheme.spacing.sm,
  };

  const subtitleStyle = {
    fontSize: enterpriseTheme.typography.fontSize.base,
    color: enterpriseTheme.colors.text.secondary,
    marginBottom: enterpriseTheme.spacing.lg,
  };

  const tabContainerStyle = {
    display: 'flex',
    gap: enterpriseTheme.spacing.sm,
    marginBottom: enterpriseTheme.spacing.lg,
  };

  const tabStyle = (isActive) => ({
    padding: `${enterpriseTheme.spacing.sm} ${enterpriseTheme.spacing.lg}`,
    backgroundColor: isActive ? enterpriseTheme.colors.primary : 'transparent',
    color: isActive ? enterpriseTheme.colors.text.inverse : enterpriseTheme.colors.text.secondary,
    border: `1px solid ${isActive ? enterpriseTheme.colors.primary : enterpriseTheme.colors.border.medium}`,
    borderRadius: enterpriseTheme.borderRadius.md,
    fontSize: enterpriseTheme.typography.fontSize.sm,
    fontWeight: enterpriseTheme.typography.fontWeight.medium,
    cursor: 'pointer',
    transition: 'all 0.2s ease',
    display: 'flex',
    alignItems: 'center',
    gap: enterpriseTheme.spacing.xs,
  });

  const createButtonStyle = {
    padding: `${enterpriseTheme.spacing.md} ${enterpriseTheme.spacing.lg}`,
    backgroundColor: enterpriseTheme.colors.primary,
    color: enterpriseTheme.colors.text.inverse,
    border: 'none',
    borderRadius: enterpriseTheme.borderRadius.md,
    fontSize: enterpriseTheme.typography.fontSize.sm,
    fontWeight: enterpriseTheme.typography.fontWeight.medium,
    cursor: 'pointer',
    transition: 'all 0.2s ease',
    display: 'flex',
    alignItems: 'center',
    gap: enterpriseTheme.spacing.sm,
    boxShadow: enterpriseTheme.shadows.sm,
  };

  const contentStyle = {
    padding: enterpriseTheme.spacing.xl,
    maxWidth: '1200px',
    margin: '0 auto',
  };

  const gridStyle = {
    display: 'grid',
    gridTemplateColumns: 'repeat(auto-fill, minmax(320px, 1fr))',
    gap: enterpriseTheme.spacing.lg,
  };

  const cardStyle = {
    backgroundColor: enterpriseTheme.colors.background.secondary,
    border: `1px solid ${enterpriseTheme.colors.border.light}`,
    borderRadius: enterpriseTheme.borderRadius.lg,
    padding: enterpriseTheme.spacing.lg,
    boxShadow: enterpriseTheme.shadows.sm,
    transition: 'all 0.2s ease',
    cursor: 'pointer',
  };

  const cardHoverStyle = {
    transform: 'translateY(-2px)',
    boxShadow: enterpriseTheme.shadows.lg,
    borderColor: enterpriseTheme.colors.primary,
  };

  const cardHeaderStyle = {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
    marginBottom: enterpriseTheme.spacing.md,
  };

  const cardTitleStyle = {
    fontSize: enterpriseTheme.typography.fontSize.lg,
    fontWeight: enterpriseTheme.typography.fontWeight.semibold,
    color: enterpriseTheme.colors.text.primary,
    marginBottom: enterpriseTheme.spacing.xs,
  };

  const cardDescriptionStyle = {
    fontSize: enterpriseTheme.typography.fontSize.sm,
    color: enterpriseTheme.colors.text.secondary,
    lineHeight: enterpriseTheme.typography.lineHeight.normal,
    marginBottom: enterpriseTheme.spacing.md,
  };

  const cardMetaStyle = {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    fontSize: enterpriseTheme.typography.fontSize.xs,
    color: enterpriseTheme.colors.text.tertiary,
  };

  const statusBadgeStyle = (status) => ({
    display: 'inline-flex',
    alignItems: 'center',
    gap: enterpriseTheme.spacing.xs,
    padding: `${enterpriseTheme.spacing.xs} ${enterpriseTheme.spacing.sm}`,
    backgroundColor: getStatusColor(status) + '20',
    color: getStatusColor(status),
    borderRadius: enterpriseTheme.borderRadius.sm,
    fontSize: enterpriseTheme.typography.fontSize.xs,
    fontWeight: enterpriseTheme.typography.fontWeight.medium,
  });

  const emptyStateStyle = {
    textAlign: 'center',
    padding: enterpriseTheme.spacing['3xl'],
    color: enterpriseTheme.colors.text.tertiary,
  };

  const emptyTitleStyle = {
    fontSize: enterpriseTheme.typography.fontSize.lg,
    fontWeight: enterpriseTheme.typography.fontWeight.medium,
    marginBottom: enterpriseTheme.spacing.sm,
  };

  const emptyDescriptionStyle = {
    fontSize: enterpriseTheme.typography.fontSize.sm,
    marginBottom: enterpriseTheme.spacing.lg,
  };

  return (
    <div style={dashboardStyle}>
      {/* Header */}
      <div style={headerStyle}>
        <h1 style={titleStyle}>Workflow Dashboard</h1>
        <p style={subtitleStyle}>Manage and monitor your workflow automation</p>
        
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div style={tabContainerStyle}>
            <button
              style={tabStyle(activeTab === 'draft')}
              onClick={() => setActiveTab('draft')}
            >
              📝 Draft ({workflows.filter(w => w.status === 'draft').length})
            </button>
            <button
              style={tabStyle(activeTab === 'published')}
              onClick={() => setActiveTab('published')}
            >
              🚀 Published ({workflows.filter(w => w.status === 'published').length})
            </button>
          </div>
          
          <button
            style={createButtonStyle}
            onClick={() => setShowCreateDialog(true)}
            onMouseEnter={(e) => {
              e.target.style.backgroundColor = enterpriseTheme.colors.primaryHover;
              e.target.style.transform = 'translateY(-1px)';
            }}
            onMouseLeave={(e) => {
              e.target.style.backgroundColor = enterpriseTheme.colors.primary;
              e.target.style.transform = 'translateY(0)';
            }}
          >
            ➕ Create Workflow
          </button>
        </div>
      </div>

      {/* Content */}
      <div style={contentStyle}>
        {isLoading ? (
          <div style={emptyStateStyle}>
            <div>⏳ Loading workflows...</div>
          </div>
        ) : error ? (
          <div style={emptyStateStyle}>
            <div style={{ color: enterpriseTheme.colors.semantic.error }}>
              ❌ Error loading workflows: {error}
            </div>
          </div>
        ) : filteredWorkflows.length === 0 ? (
          <div style={emptyStateStyle}>
            <div style={emptyTitleStyle}>
              {activeTab === 'draft' ? 'No Draft Workflows' : 'No Published Workflows'}
            </div>
            <div style={emptyDescriptionStyle}>
              {activeTab === 'draft' 
                ? 'Create your first workflow to get started'
                : 'Publish a workflow to see it here'
              }
            </div>
            <button
              style={createButtonStyle}
              onClick={() => setShowCreateDialog(true)}
            >
              ➕ Create Your First Workflow
            </button>
          </div>
        ) : (
          <div style={gridStyle}>
            {filteredWorkflows.map((workflow) => (
              <div
                key={workflow.id}
                style={cardStyle}
                onClick={() => onOpenWorkflow(workflow.id)}
                onMouseEnter={(e) => Object.assign(e.target.style, cardHoverStyle)}
                onMouseLeave={(e) => Object.assign(e.target.style, cardStyle)}
              >
                <div style={cardHeaderStyle}>
                  <div>
                    <h3 style={cardTitleStyle}>
                      {workflow.name || 'Unnamed Workflow'}
                    </h3>
                    <div style={statusBadgeStyle(workflow.status)}>
                      <span>{getStatusIcon(workflow.status)}</span>
                      <span>{workflow.status}</span>
                    </div>
                  </div>
                </div>
                
                {workflow.description && (
                  <p style={cardDescriptionStyle}>
                    {workflow.description}
                  </p>
                )}
                
                <div style={cardMetaStyle}>
                  <span>
                    {workflow.nodes?.length || 0} nodes • 
                    {workflow.connections?.length || 0} connections
                  </span>
                  <span>
                    {workflow.created_at && new Date(workflow.created_at).toLocaleDateString()}
                  </span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Create Workflow Dialog */}
      {showCreateDialog && (
        <CreateWorkflowDialog
          onClose={() => setShowCreateDialog(false)}
        />
      )}
    </div>
  );
};
