// components/EnterpriseLayout.js - Professional three-panel layout

import React from 'react';
import { enterpriseTheme } from '../styles/theme';

export const EnterpriseHeader = ({ children }) => {
  const headerStyle = {
    height: '40px',
    backgroundColor: enterpriseTheme.colors.background.secondary,
    borderBottom: `1px solid ${enterpriseTheme.colors.border.light}`,
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'space-between',
    padding: `0 ${enterpriseTheme.spacing.lg}`,
    fontFamily: enterpriseTheme.typography.fontFamily.sans,
    fontSize: enterpriseTheme.typography.fontSize.sm,
    fontWeight: enterpriseTheme.typography.fontWeight.medium,
    color: enterpriseTheme.colors.text.primary,
    zIndex: enterpriseTheme.zIndex.sticky,
    position: 'sticky',
    top: 0,
    boxShadow: enterpriseTheme.shadows.sm,
  };

  return (
    <header style={headerStyle}>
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
      </div>
      
      <div style={{ display: 'flex', alignItems: 'center', gap: enterpriseTheme.spacing.sm }}>
        {children}
      </div>
    </header>
  );
};

export const EnterpriseToolbar = ({ children }) => {
  const toolbarStyle = {
    height: '56px',
    backgroundColor: enterpriseTheme.colors.background.secondary,
    borderBottom: `1px solid ${enterpriseTheme.colors.border.light}`,
    display: 'flex',
    alignItems: 'center',
    padding: `0 ${enterpriseTheme.spacing.lg}`,
    gap: enterpriseTheme.spacing.lg,
    overflowX: 'auto',
    overflowY: 'hidden',
    fontFamily: enterpriseTheme.typography.fontFamily.sans,
    zIndex: enterpriseTheme.zIndex.sticky,
    position: 'sticky',
    top: '40px',
    boxShadow: enterpriseTheme.shadows.sm,
  };

  return (
    <div style={toolbarStyle}>
      {children}
    </div>
  );
};

export const ToolbarSection = ({ title, children }) => {
  const sectionStyle = {
    display: 'flex',
    alignItems: 'center',
    gap: enterpriseTheme.spacing.sm,
    paddingRight: enterpriseTheme.spacing.lg,
    borderRight: `1px solid ${enterpriseTheme.colors.border.light}`,
    minWidth: 'fit-content',
  };

  const titleStyle = {
    fontSize: enterpriseTheme.typography.fontSize.xs,
    fontWeight: enterpriseTheme.typography.fontWeight.medium,
    color: enterpriseTheme.colors.text.tertiary,
    textTransform: 'uppercase',
    letterSpacing: '0.05em',
    marginRight: enterpriseTheme.spacing.sm,
    minWidth: 'fit-content',
  };

  return (
    <div style={sectionStyle}>
      <span style={titleStyle}>{title}</span>
      <div style={{ display: 'flex', gap: enterpriseTheme.spacing.sm }}>
        {children}
      </div>
    </div>
  );
};

export const EnterpriseCanvas = ({ children }) => {
  const canvasStyle = {
    flex: 1,
    backgroundColor: enterpriseTheme.colors.background.primary,
    position: 'relative',
    overflow: 'hidden',
    height: 'calc(100vh - 96px)', // Account for header + toolbar
  };

  return (
    <div style={canvasStyle}>
      {children}
    </div>
  );
};

export const FloatingActionButton = ({ children, onClick, disabled = false }) => {
  const fabStyle = {
    position: 'fixed',
    bottom: enterpriseTheme.spacing.lg,
    right: enterpriseTheme.spacing.lg,
    width: '56px',
    height: '56px',
    backgroundColor: disabled ? enterpriseTheme.colors.gray[400] : enterpriseTheme.colors.primary,
    color: enterpriseTheme.colors.text.inverse,
    border: 'none',
    borderRadius: enterpriseTheme.borderRadius.full,
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    cursor: disabled ? 'not-allowed' : 'pointer',
    boxShadow: enterpriseTheme.shadows.lg,
    fontSize: '20px',
    fontWeight: enterpriseTheme.typography.fontWeight.medium,
    transition: 'all 0.2s ease',
    zIndex: enterpriseTheme.zIndex.fixed,
    fontFamily: enterpriseTheme.typography.fontFamily.sans,
  };

  const handleMouseEnter = (e) => {
    if (!disabled) {
      e.target.style.backgroundColor = enterpriseTheme.colors.primaryHover;
      e.target.style.transform = 'scale(1.05)';
      e.target.style.boxShadow = enterpriseTheme.shadows.xl;
    }
  };

  const handleMouseLeave = (e) => {
    if (!disabled) {
      e.target.style.backgroundColor = enterpriseTheme.colors.primary;
      e.target.style.transform = 'scale(1)';
      e.target.style.boxShadow = enterpriseTheme.shadows.lg;
    }
  };

  return (
    <button
      style={fabStyle}
      onClick={onClick}
      disabled={disabled}
      onMouseEnter={handleMouseEnter}
      onMouseLeave={handleMouseLeave}
    >
      {children}
    </button>
  );
};

export const ProfessionalButton = ({ 
  children, 
  variant = 'primary', 
  size = 'md', 
  onClick, 
  disabled = false,
  icon = null 
}) => {
  const getVariantStyles = () => {
    switch (variant) {
      case 'primary':
        return {
          backgroundColor: disabled ? enterpriseTheme.colors.gray[300] : enterpriseTheme.colors.primary,
          color: enterpriseTheme.colors.text.inverse,
          border: `1px solid ${disabled ? enterpriseTheme.colors.gray[300] : enterpriseTheme.colors.primary}`,
          '&:hover': {
            backgroundColor: disabled ? enterpriseTheme.colors.gray[300] : enterpriseTheme.colors.primaryHover,
          }
        };
      case 'secondary':
        return {
          backgroundColor: enterpriseTheme.colors.background.secondary,
          color: enterpriseTheme.colors.text.primary,
          border: `1px solid ${enterpriseTheme.colors.border.medium}`,
          '&:hover': {
            backgroundColor: enterpriseTheme.colors.gray[50],
          }
        };
      case 'ghost':
        return {
          backgroundColor: 'transparent',
          color: enterpriseTheme.colors.text.secondary,
          border: '1px solid transparent',
          '&:hover': {
            backgroundColor: enterpriseTheme.colors.gray[100],
          }
        };
      default:
        return {};
    }
  };

  const getSizeStyles = () => {
    switch (size) {
      case 'sm':
        return {
          padding: `${enterpriseTheme.spacing.xs} ${enterpriseTheme.spacing.sm}`,
          fontSize: enterpriseTheme.typography.fontSize.xs,
          height: '28px',
        };
      case 'md':
        return {
          padding: `${enterpriseTheme.spacing.sm} ${enterpriseTheme.spacing.md}`,
          fontSize: enterpriseTheme.typography.fontSize.sm,
          height: '36px',
        };
      case 'lg':
        return {
          padding: `${enterpriseTheme.spacing.md} ${enterpriseTheme.spacing.lg}`,
          fontSize: enterpriseTheme.typography.fontSize.base,
          height: '44px',
        };
      default:
        return {};
    }
  };

  const baseStyle = {
    display: 'flex',
    alignItems: 'center',
    gap: enterpriseTheme.spacing.xs,
    fontFamily: enterpriseTheme.typography.fontFamily.sans,
    fontWeight: enterpriseTheme.typography.fontWeight.medium,
    borderRadius: enterpriseTheme.borderRadius.md,
    cursor: disabled ? 'not-allowed' : 'pointer',
    transition: 'all 0.2s ease',
    outline: 'none',
    ...getVariantStyles(),
    ...getSizeStyles(),
  };

  return (
    <button
      style={baseStyle}
      onClick={onClick}
      disabled={disabled}
    >
      {icon && <span style={{ fontSize: '16px' }}>{icon}</span>}
      {children}
    </button>
  );
};