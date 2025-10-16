// WorkflowStatus.js - Workflow execution status component

import React, { useState, useEffect } from 'react';
import { enterpriseTheme } from '../styles/theme';

const API_BASE_URL = 'http://localhost:8080';

export const WorkflowStatus = ({ workflowId, runId, onClose }) => {
  const [runStatus, setRunStatus] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState(null);

  const fetchRunStatus = async () => {
    if (!runId) return;
    
    try {
      const response = await fetch(`${API_BASE_URL}/runs/${runId}`);
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      const data = await response.json();
      setRunStatus(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchRunStatus();
    const interval = setInterval(fetchRunStatus, 2000); // Poll every 2 seconds
    return () => clearInterval(interval);
  }, [runId]);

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
      default:
        return enterpriseTheme.colors.text.secondary;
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
      default:
        return '❓';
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
    maxWidth: '500px',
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

  const statusItemStyle = {
    display: 'flex',
    alignItems: 'center',
    gap: enterpriseTheme.spacing.sm,
    padding: enterpriseTheme.spacing.md,
    backgroundColor: enterpriseTheme.colors.background.primary,
    borderRadius: enterpriseTheme.borderRadius.md,
    marginBottom: enterpriseTheme.spacing.sm,
  };

  const statusIconStyle = {
    fontSize: '20px',
  };

  const statusTextStyle = {
    fontSize: enterpriseTheme.typography.fontSize.sm,
    fontWeight: enterpriseTheme.typography.fontWeight.medium,
    color: enterpriseTheme.colors.text.primary,
  };

  const metaStyle = {
    fontSize: enterpriseTheme.typography.fontSize.xs,
    color: enterpriseTheme.colors.text.secondary,
    marginTop: enterpriseTheme.spacing.xs,
  };

  const errorStyle = {
    backgroundColor: enterpriseTheme.colors.semantic.error + '20',
    color: enterpriseTheme.colors.semantic.error,
    padding: enterpriseTheme.spacing.md,
    borderRadius: enterpriseTheme.borderRadius.md,
    marginBottom: enterpriseTheme.spacing.md,
    fontSize: enterpriseTheme.typography.fontSize.sm,
  };

  const emptyStateStyle = {
    textAlign: 'center',
    padding: enterpriseTheme.spacing.xl,
    color: enterpriseTheme.colors.text.tertiary,
  };

  return (
    <div style={modalStyle} onClick={onClose}>
      <div style={contentStyle} onClick={(e) => e.stopPropagation()}>
        <div style={headerStyle}>
          <h2 style={titleStyle}>Workflow Execution Status</h2>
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

        {isLoading ? (
          <div style={emptyStateStyle}>
            <div>⏳ Loading execution status...</div>
          </div>
        ) : runStatus ? (
          <div>
            <div style={statusItemStyle}>
              <span style={statusIconStyle}>
                {getStatusIcon(runStatus.status)}
              </span>
              <div>
                <div style={statusTextStyle}>
                  Status: {runStatus.status}
                </div>
                <div style={metaStyle}>
                  Run ID: {runStatus.id}
                </div>
                <div style={metaStyle}>
                  Workflow ID: {runStatus.workflow_id}
                </div>
                {runStatus.external_ref && (
                  <div style={metaStyle}>
                    External Ref: {runStatus.external_ref}
                  </div>
                )}
                {runStatus.created_at && (
                  <div style={metaStyle}>
                    Started: {new Date(runStatus.created_at).toLocaleString()}
                  </div>
                )}
                {runStatus.updated_at && (
                  <div style={metaStyle}>
                    Last Updated: {new Date(runStatus.updated_at).toLocaleString()}
                  </div>
                )}
              </div>
            </div>

            {runStatus.current_state && (
              <div style={statusItemStyle}>
                <span style={statusIconStyle}>📊</span>
                <div>
                  <div style={statusTextStyle}>
                    Current State
                  </div>
                  <div style={metaStyle}>
                    <pre style={{ 
                      fontSize: enterpriseTheme.typography.fontSize.xs,
                      fontFamily: enterpriseTheme.typography.fontFamily.mono,
                      backgroundColor: enterpriseTheme.colors.background.secondary,
                      padding: enterpriseTheme.spacing.sm,
                      borderRadius: enterpriseTheme.borderRadius.sm,
                      overflow: 'auto',
                      maxHeight: '200px'
                    }}>
                      {JSON.stringify(runStatus.current_state, null, 2)}
                    </pre>
                  </div>
                </div>
              </div>
            )}

            {runStatus.status === 'failed' && runStatus.error_message && (
              <div style={errorStyle}>
                <strong>Error:</strong> {runStatus.error_message}
              </div>
            )}
          </div>
        ) : (
          <div style={emptyStateStyle}>
            <div>❓ No execution status found</div>
          </div>
        )}
      </div>
    </div>
  );
};
