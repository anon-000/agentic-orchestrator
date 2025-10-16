// CreateWorkflowDialog.js - Dialog for creating new workflows

import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { enterpriseTheme } from '../styles/theme';

const API_BASE_URL = 'http://localhost:8080';

export const CreateWorkflowDialog = ({ onClose }) => {
  const navigate = useNavigate();
  const [formData, setFormData] = useState({
    name: '',
    description: ''
  });
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);

  const handleInputChange = (field, value) => {
    setFormData(prev => ({
      ...prev,
      [field]: value
    }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    if (!formData.name.trim()) {
      setError('Workflow name is required');
      return;
    }

    setIsLoading(true);
    setError(null);

    try {
      const workflowData = {
        name: formData.name.trim(),
        description: formData.description.trim(),
        status: 'draft',
        nodes: [],
        connections: []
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
      
      // Navigate to the new workflow builder
      navigate(`/workflow/${result.workflow_id}`);
      onClose();

    } catch (err) {
      setError(err.message);
      console.error('Error creating workflow:', err);
    } finally {
      setIsLoading(false);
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

  const dialogStyle = {
    backgroundColor: enterpriseTheme.colors.background.secondary,
    borderRadius: enterpriseTheme.borderRadius.lg,
    padding: enterpriseTheme.spacing.xl,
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

  const formStyle = {
    display: 'flex',
    flexDirection: 'column',
    gap: enterpriseTheme.spacing.lg,
  };

  const fieldStyle = {
    display: 'flex',
    flexDirection: 'column',
    gap: enterpriseTheme.spacing.sm,
  };

  const labelStyle = {
    fontSize: enterpriseTheme.typography.fontSize.sm,
    fontWeight: enterpriseTheme.typography.fontWeight.medium,
    color: enterpriseTheme.colors.text.primary,
  };

  const inputStyle = {
    padding: enterpriseTheme.spacing.md,
    border: `1px solid ${enterpriseTheme.colors.border.medium}`,
    borderRadius: enterpriseTheme.borderRadius.md,
    fontSize: enterpriseTheme.typography.fontSize.sm,
    fontFamily: enterpriseTheme.typography.fontFamily.sans,
    backgroundColor: enterpriseTheme.colors.background.primary,
    color: enterpriseTheme.colors.text.primary,
    outline: 'none',
    transition: 'border-color 0.2s ease',
  };

  const textareaStyle = {
    ...inputStyle,
    minHeight: '80px',
    resize: 'vertical',
    lineHeight: enterpriseTheme.typography.lineHeight.normal,
  };

  const buttonContainerStyle = {
    display: 'flex',
    gap: enterpriseTheme.spacing.md,
    justifyContent: 'flex-end',
    marginTop: enterpriseTheme.spacing.lg,
    paddingTop: enterpriseTheme.spacing.md,
    borderTop: `1px solid ${enterpriseTheme.colors.border.light}`,
  };

  const buttonStyle = (variant = 'primary') => ({
    padding: `${enterpriseTheme.spacing.md} ${enterpriseTheme.spacing.lg}`,
    backgroundColor: variant === 'primary' 
      ? enterpriseTheme.colors.primary 
      : enterpriseTheme.colors.background.secondary,
    color: variant === 'primary' 
      ? enterpriseTheme.colors.text.inverse 
      : enterpriseTheme.colors.text.secondary,
    border: `1px solid ${variant === 'primary' 
      ? enterpriseTheme.colors.primary 
      : enterpriseTheme.colors.border.medium}`,
    borderRadius: enterpriseTheme.borderRadius.md,
    fontSize: enterpriseTheme.typography.fontSize.sm,
    fontWeight: enterpriseTheme.typography.fontWeight.medium,
    cursor: 'pointer',
    transition: 'all 0.2s ease',
    fontFamily: enterpriseTheme.typography.fontFamily.sans,
    opacity: isLoading ? 0.6 : 1,
    pointerEvents: isLoading ? 'none' : 'auto',
  });

  const errorStyle = {
    backgroundColor: enterpriseTheme.colors.semantic.error + '20',
    color: enterpriseTheme.colors.semantic.error,
    padding: enterpriseTheme.spacing.md,
    borderRadius: enterpriseTheme.borderRadius.md,
    fontSize: enterpriseTheme.typography.fontSize.sm,
    marginBottom: enterpriseTheme.spacing.md,
  };

  return (
    <div style={modalStyle} onClick={onClose}>
      <div style={dialogStyle} onClick={(e) => e.stopPropagation()}>
        <div style={headerStyle}>
          <h2 style={titleStyle}>Create New Workflow</h2>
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

        <form style={formStyle} onSubmit={handleSubmit}>
          <div style={fieldStyle}>
            <label style={labelStyle}>
              Workflow Name *
            </label>
            <input
              type="text"
              value={formData.name}
              onChange={(e) => handleInputChange('name', e.target.value)}
              placeholder="Enter workflow name"
              style={inputStyle}
              required
              disabled={isLoading}
            />
          </div>

          <div style={fieldStyle}>
            <label style={labelStyle}>
              Description
            </label>
            <textarea
              value={formData.description}
              onChange={(e) => handleInputChange('description', e.target.value)}
              placeholder="Describe what this workflow does"
              style={textareaStyle}
              disabled={isLoading}
            />
          </div>

          <div style={buttonContainerStyle}>
            <button
              type="button"
              style={buttonStyle('secondary')}
              onClick={onClose}
              disabled={isLoading}
            >
              Cancel
            </button>
            <button
              type="submit"
              style={buttonStyle('primary')}
              disabled={isLoading}
            >
              {isLoading ? '⏳ Creating...' : '🚀 Create Workflow'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
