// components/ProfessionalToolbar.js - Enterprise toolbar components

import React from 'react';
import { enterpriseTheme } from '../styles/theme';

export const ProfessionalDraggableNode = ({ 
  type, 
  label, 
  icon, 
  category = 'default',
  description = '' 
}) => {
  const onDragStart = (event, nodeType) => {
    const appData = { nodeType };
    event.target.style.cursor = 'grabbing';
    event.dataTransfer.setData('application/reactflow', JSON.stringify(appData));
    event.dataTransfer.effectAllowed = 'move';
  };

  const getCategoryColor = () => {
    const colors = enterpriseTheme.colors.nodes;
    return colors[category] || colors.input;
  };

  const baseStyle = {
    display: 'flex',
    alignItems: 'center',
    gap: enterpriseTheme.spacing.sm,
    padding: `${enterpriseTheme.spacing.sm} ${enterpriseTheme.spacing.md}`,
    backgroundColor: enterpriseTheme.colors.background.secondary,
    border: `1px solid ${enterpriseTheme.colors.border.light}`,
    borderRadius: enterpriseTheme.borderRadius.md,
    cursor: 'grab',
    fontSize: enterpriseTheme.typography.fontSize.sm,
    fontWeight: enterpriseTheme.typography.fontWeight.medium,
    fontFamily: enterpriseTheme.typography.fontFamily.sans,
    color: enterpriseTheme.colors.text.primary,
    minWidth: '120px',
    height: '36px',
    boxShadow: enterpriseTheme.shadows.sm,
    transition: 'all 0.2s ease',
    userSelect: 'none',
    position: 'relative',
    overflow: 'hidden',
  };

  const iconContainerStyle = {
    width: '20px',
    height: '20px',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: getCategoryColor(),
    borderRadius: enterpriseTheme.borderRadius.sm,
    fontSize: '12px',
  };

  const handleMouseEnter = (e) => {
    e.target.style.transform = 'translateY(-1px)';
    e.target.style.boxShadow = enterpriseTheme.shadows.md;
    e.target.style.borderColor = enterpriseTheme.colors.primary;
  };

  const handleMouseLeave = (e) => {
    e.target.style.transform = 'translateY(0)';
    e.target.style.boxShadow = enterpriseTheme.shadows.sm;
    e.target.style.borderColor = enterpriseTheme.colors.border.light;
  };

  const handleDragEnd = (e) => {
    e.target.style.cursor = 'grab';
    e.target.style.transform = 'translateY(0)';
  };

  return (
    <div
      className={type}
      onDragStart={(event) => onDragStart(event, type)}
      onDragEnd={handleDragEnd}
      onMouseEnter={handleMouseEnter}
      onMouseLeave={handleMouseLeave}
      style={baseStyle}
      draggable
      title={description}
    >
      <div style={iconContainerStyle}>
        {icon}
      </div>
      <span>{label}</span>
    </div>
  );
};

export const ToolbarDivider = () => {
  const dividerStyle = {
    width: '1px',
    height: '24px',
    backgroundColor: enterpriseTheme.colors.border.medium,
    margin: `0 ${enterpriseTheme.spacing.sm}`,
  };

  return <div style={dividerStyle} />;
};

export const ToolbarButton = ({ 
  children, 
  onClick, 
  active = false, 
  disabled = false,
  icon = null 
}) => {
  const buttonStyle = {
    display: 'flex',
    alignItems: 'center',
    gap: enterpriseTheme.spacing.xs,
    padding: `${enterpriseTheme.spacing.sm} ${enterpriseTheme.spacing.md}`,
    backgroundColor: active 
      ? enterpriseTheme.colors.primaryLight 
      : enterpriseTheme.colors.background.secondary,
    border: `1px solid ${active 
      ? enterpriseTheme.colors.primary 
      : enterpriseTheme.colors.border.light}`,
    borderRadius: enterpriseTheme.borderRadius.md,
    color: active 
      ? enterpriseTheme.colors.primary 
      : enterpriseTheme.colors.text.primary,
    fontSize: enterpriseTheme.typography.fontSize.sm,
    fontWeight: enterpriseTheme.typography.fontWeight.medium,
    fontFamily: enterpriseTheme.typography.fontFamily.sans,
    cursor: disabled ? 'not-allowed' : 'pointer',
    height: '36px',
    transition: 'all 0.2s ease',
    opacity: disabled ? 0.5 : 1,
  };

  const handleMouseEnter = (e) => {
    if (!disabled && !active) {
      e.target.style.backgroundColor = enterpriseTheme.colors.gray[50];
      e.target.style.borderColor = enterpriseTheme.colors.border.medium;
    }
  };

  const handleMouseLeave = (e) => {
    if (!disabled && !active) {
      e.target.style.backgroundColor = enterpriseTheme.colors.background.secondary;
      e.target.style.borderColor = enterpriseTheme.colors.border.light;
    }
  };

  return (
    <button
      style={buttonStyle}
      onClick={onClick}
      disabled={disabled}
      onMouseEnter={handleMouseEnter}
      onMouseLeave={handleMouseLeave}
    >
      {icon && <span style={{ fontSize: '14px' }}>{icon}</span>}
      {children}
    </button>
  );
};

export const SearchInput = ({ placeholder = "Search nodes...", onSearch }) => {
  const inputStyle = {
    width: '200px',
    height: '36px',
    padding: `0 ${enterpriseTheme.spacing.sm} 0 ${enterpriseTheme.spacing.xl}`,
    border: `1px solid ${enterpriseTheme.colors.border.medium}`,
    borderRadius: enterpriseTheme.borderRadius.md,
    fontSize: enterpriseTheme.typography.fontSize.sm,
    fontFamily: enterpriseTheme.typography.fontFamily.sans,
    backgroundColor: enterpriseTheme.colors.background.primary,
    color: enterpriseTheme.colors.text.primary,
    outline: 'none',
    transition: 'border-color 0.2s ease',
  };

  const containerStyle = {
    position: 'relative',
    display: 'flex',
    alignItems: 'center',
  };

  const iconStyle = {
    position: 'absolute',
    left: enterpriseTheme.spacing.sm,
    color: enterpriseTheme.colors.text.tertiary,
    fontSize: '14px',
    pointerEvents: 'none',
    zIndex: 1,
  };

  return (
    <div style={containerStyle}>
      <span style={iconStyle}>🔍</span>
      <input
        type="text"
        placeholder={placeholder}
        style={inputStyle}
        onChange={(e) => onSearch && onSearch(e.target.value)}
        onFocus={(e) => e.target.style.borderColor = enterpriseTheme.colors.primary}
        onBlur={(e) => e.target.style.borderColor = enterpriseTheme.colors.border.medium}
      />
    </div>
  );
};