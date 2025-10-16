// components/ProfessionalNodes.js - Enterprise-grade node designs

import { useState, useEffect, useRef } from 'react';
import { Handle, Position } from 'reactflow';
import { useStore } from '../store';
import { enterpriseTheme } from '../styles/theme';

export const ProfessionalBaseNode = ({ 
  id, 
  data, 
  title, 
  icon,
  fields = [], 
  handles = [], 
  style = {},
  children,
  selected,
  category = 'default'
}) => {
  const updateNodeField = useStore(state => state.updateNodeField);
  
  const [fieldValues, setFieldValues] = useState(() => {
    const initialValues = {};
    fields.forEach(field => {
      initialValues[field.name] = data?.[field.name] || field.defaultValue || '';
    });
    return initialValues;
  });

  const handleFieldChange = (fieldName, value) => {
    setFieldValues(prev => ({
      ...prev,
      [fieldName]: value
    }));
    
    if (updateNodeField) {
      updateNodeField(id, fieldName, value);
    }
  };

  const getCategoryColor = () => {
    const colors = enterpriseTheme.colors.nodes;
    return colors[category] || colors.input;
  };

  const nodeStyle = {
    minWidth: '200px',
    backgroundColor: enterpriseTheme.colors.background.secondary,
    border: `2px solid ${selected ? enterpriseTheme.colors.primary : enterpriseTheme.colors.border.light}`,
    borderRadius: enterpriseTheme.borderRadius.lg,
    boxShadow: selected 
      ? `0 0 0 2px ${enterpriseTheme.colors.primary}20, ${enterpriseTheme.shadows.lg}` 
      : enterpriseTheme.shadows.md,
    fontFamily: enterpriseTheme.typography.fontFamily.sans,
    transition: 'all 0.2s ease',
    position: 'relative',
    overflow: 'hidden',
    ...style,
  };

  const headerStyle = {
    display: 'flex',
    alignItems: 'center',
    gap: enterpriseTheme.spacing.sm,
    padding: enterpriseTheme.spacing.md,
    backgroundColor: getCategoryColor(),
    borderBottom: `1px solid ${enterpriseTheme.colors.border.light}`,
    fontSize: enterpriseTheme.typography.fontSize.sm,
    fontWeight: enterpriseTheme.typography.fontWeight.semibold,
    color: enterpriseTheme.colors.text.primary,
  };

  const contentStyle = {
    padding: enterpriseTheme.spacing.md,
    fontSize: enterpriseTheme.typography.fontSize.sm,
  };

  const renderField = (field) => {
    const { type, name, label, options, placeholder } = field;
    const value = fieldValues[name];

    const fieldStyle = {
      marginBottom: enterpriseTheme.spacing.md,
    };

    const labelStyle = {
      display: 'block',
      fontSize: enterpriseTheme.typography.fontSize.xs,
      fontWeight: enterpriseTheme.typography.fontWeight.medium,
      color: enterpriseTheme.colors.text.secondary,
      marginBottom: enterpriseTheme.spacing.xs,
    };

    const inputStyle = {
      width: '100%',
      padding: enterpriseTheme.spacing.sm,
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
      minHeight: '60px',
      resize: 'vertical',
      lineHeight: enterpriseTheme.typography.lineHeight.normal,
    };

    switch (type) {
      case 'text':
        return (
          <div key={name} style={fieldStyle}>
            <label style={labelStyle}>{label}</label>
            <input
              type="text"
              value={value}
              onChange={(e) => handleFieldChange(name, e.target.value)}
              placeholder={placeholder}
              style={inputStyle}
              onFocus={(e) => e.target.style.borderColor = enterpriseTheme.colors.primary}
              onBlur={(e) => e.target.style.borderColor = enterpriseTheme.colors.border.medium}
            />
          </div>
        );
      case 'textarea':
        return (
          <div key={name} style={fieldStyle}>
            <label style={labelStyle}>{label}</label>
            <textarea
              value={value}
              onChange={(e) => handleFieldChange(name, e.target.value)}
              placeholder={placeholder}
              style={textareaStyle}
              onFocus={(e) => e.target.style.borderColor = enterpriseTheme.colors.primary}
              onBlur={(e) => e.target.style.borderColor = enterpriseTheme.colors.border.medium}
            />
          </div>
        );
      case 'select':
        return (
          <div key={name} style={fieldStyle}>
            <label style={labelStyle}>{label}</label>
            <select
              value={value}
              onChange={(e) => handleFieldChange(name, e.target.value)}
              style={{...inputStyle, cursor: 'pointer'}}
              onFocus={(e) => e.target.style.borderColor = enterpriseTheme.colors.primary}
              onBlur={(e) => e.target.style.borderColor = enterpriseTheme.colors.border.medium}
            >
              {options.map(option => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </div>
        );
      default:
        return null;
    }
  };

  const renderHandle = (handle) => {
    const handleStyle = {
      width: '12px',
      height: '12px',
      border: `2px solid ${enterpriseTheme.colors.primary}`,
      background: enterpriseTheme.colors.background.secondary,
      borderRadius: enterpriseTheme.borderRadius.full,
      ...handle.style
    };

    return (
      <Handle
        key={handle.id}
        type={handle.type}
        position={handle.position}
        id={`${id}-${handle.id}`}
        style={handleStyle}
      />
    );
  };

  return (
    <div style={nodeStyle}>
      {handles.map(renderHandle)}
      
      <div style={headerStyle}>
        {icon && <span style={{ fontSize: '16px' }}>{icon}</span>}
        <span>{title}</span>
      </div>
      
      <div style={contentStyle}>
        {fields.map(renderField)}
        {children}
      </div>
    </div>
  );
};

// Enhanced Text Node with professional styling
export const ProfessionalTextNode = ({ id, data, selected }) => {
  const [text, setText] = useState(data?.text || '{{input}}');
  const [variables, setVariables] = useState([]);
  const [dimensions, setDimensions] = useState({ width: 240, height: 140 });
  const textareaRef = useRef(null);
  const updateNodeField = useStore(state => state.updateNodeField);

  const extractVariables = (inputText) => {
    const variableRegex = /\{\{([^}]+)\}\}/g;
    const foundVariables = [];
    let match;
    
    while ((match = variableRegex.exec(inputText)) !== null) {
      const variableName = match[1].trim();
      if (variableName && !foundVariables.includes(variableName)) {
        foundVariables.push(variableName);
      }
    }
    
    return foundVariables;
  };

  const calculateDimensions = (content) => {
    const lines = content.split('\n');
    const maxLineLength = Math.max(...lines.map(line => line.length));
    
    const charWidth = 8;
    const minWidth = 240;
    const maxWidth = 400;
    const calculatedWidth = Math.min(Math.max(minWidth, maxLineLength * charWidth + 80), maxWidth);
    
    const lineHeight = 20;
    const baseHeight = 140;
    const variableHeight = variables.length * 16;
    const calculatedHeight = Math.max(baseHeight, lines.length * lineHeight + 120 + variableHeight);
    
    return {
      width: calculatedWidth,
      height: calculatedHeight
    };
  };

  const handleTextChange = (e) => {
    const newText = e.target.value;
    setText(newText);
    
    const newVariables = extractVariables(newText);
    setVariables(newVariables);
    
    const newDimensions = calculateDimensions(newText);
    setDimensions(newDimensions);
    
    if (updateNodeField) {
      updateNodeField(id, 'text', newText);
      updateNodeField(id, 'variables', newVariables);
    }
  };

  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = textareaRef.current.scrollHeight + 'px';
    }
  }, [text]);

  useEffect(() => {
    const initialVariables = extractVariables(text);
    setVariables(initialVariables);
    const initialDimensions = calculateDimensions(text);
    setDimensions(initialDimensions);
    
    if (updateNodeField) {
      updateNodeField(id, 'variables', initialVariables);
    }
  }, []);

  const nodeStyle = {
    width: `${dimensions.width}px`,
    minHeight: `${dimensions.height}px`,
    backgroundColor: enterpriseTheme.colors.background.secondary,
    border: `2px solid ${selected ? enterpriseTheme.colors.primary : enterpriseTheme.colors.border.light}`,
    borderRadius: enterpriseTheme.borderRadius.lg,
    boxShadow: selected 
      ? `0 0 0 2px ${enterpriseTheme.colors.primary}20, ${enterpriseTheme.shadows.lg}` 
      : enterpriseTheme.shadows.md,
    fontFamily: enterpriseTheme.typography.fontFamily.sans,
    transition: 'all 0.2s ease',
    position: 'relative',
    overflow: 'hidden',
  };

  const headerStyle = {
    display: 'flex',
    alignItems: 'center',
    gap: enterpriseTheme.spacing.sm,
    padding: enterpriseTheme.spacing.md,
    backgroundColor: enterpriseTheme.colors.nodes.text,
    borderBottom: `1px solid ${enterpriseTheme.colors.border.light}`,
    fontSize: enterpriseTheme.typography.fontSize.sm,
    fontWeight: enterpriseTheme.typography.fontWeight.semibold,
    color: enterpriseTheme.colors.text.primary,
  };

  const contentStyle = {
    padding: enterpriseTheme.spacing.md,
  };

  const textareaStyle = {
    width: '100%',
    minHeight: '60px',
    padding: enterpriseTheme.spacing.sm,
    border: `1px solid ${enterpriseTheme.colors.border.medium}`,
    borderRadius: enterpriseTheme.borderRadius.md,
    fontSize: enterpriseTheme.typography.fontSize.sm,
    fontFamily: enterpriseTheme.typography.fontFamily.sans,
    backgroundColor: enterpriseTheme.colors.background.primary,
    color: enterpriseTheme.colors.text.primary,
    resize: 'none',
    outline: 'none',
    transition: 'border-color 0.2s ease',
    lineHeight: enterpriseTheme.typography.lineHeight.normal,
  };

  const variableTagStyle = {
    display: 'inline-block',
    backgroundColor: enterpriseTheme.colors.primaryLight,
    color: enterpriseTheme.colors.primary,
    padding: `2px ${enterpriseTheme.spacing.xs}`,
    borderRadius: enterpriseTheme.borderRadius.sm,
    fontSize: enterpriseTheme.typography.fontSize.xs,
    fontWeight: enterpriseTheme.typography.fontWeight.medium,
    margin: '2px',
    border: `1px solid ${enterpriseTheme.colors.primary}30`,
  };

  return (
    <div style={nodeStyle}>
      {/* Input variable handles */}
      {variables.map((variable, index) => (
        <Handle
          key={`${variable}-${index}`}
          type="target"
          position={Position.Left}
          id={variable}
          style={{
            top: `${60 + (index * 20)}px`,
            width: '12px',
            height: '12px',
            border: `2px solid ${enterpriseTheme.colors.primary}`,
            background: enterpriseTheme.colors.background.secondary,
            borderRadius: enterpriseTheme.borderRadius.full,
          }}
        />
      ))}

      {/* Output handle */}
      <Handle
        type="source"
        position={Position.Right}
        id="output"
        style={{
          width: '12px',
          height: '12px',
          border: `2px solid ${enterpriseTheme.colors.primary}`,
          background: enterpriseTheme.colors.background.secondary,
          borderRadius: enterpriseTheme.borderRadius.full,
        }}
      />

      <div style={headerStyle}>
        <span>📝</span>
        <span>Text</span>
        {variables.length > 0 && (
          <span style={{ 
            fontSize: enterpriseTheme.typography.fontSize.xs, 
            color: enterpriseTheme.colors.text.tertiary,
            marginLeft: 'auto'
          }}>
            {variables.length} vars
          </span>
        )}
      </div>

      <div style={contentStyle}>
        <div style={{ marginBottom: enterpriseTheme.spacing.sm }}>
          <label style={{ 
            fontSize: enterpriseTheme.typography.fontSize.xs, 
            fontWeight: enterpriseTheme.typography.fontWeight.medium, 
            color: enterpriseTheme.colors.text.secondary,
            display: 'block',
            marginBottom: enterpriseTheme.spacing.xs
          }}>
            Content
          </label>
          <textarea
            ref={textareaRef}
            value={text}
            onChange={handleTextChange}
            placeholder="Enter text with {{variables}}"
            style={textareaStyle}
            onFocus={(e) => e.target.style.borderColor = enterpriseTheme.colors.primary}
            onBlur={(e) => e.target.style.borderColor = enterpriseTheme.colors.border.medium}
          />
        </div>

        {variables.length > 0 && (
          <div>
            <div style={{ 
              fontSize: enterpriseTheme.typography.fontSize.xs, 
              fontWeight: enterpriseTheme.typography.fontWeight.medium, 
              color: enterpriseTheme.colors.text.secondary,
              marginBottom: enterpriseTheme.spacing.xs
            }}>
              Variables
            </div>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: enterpriseTheme.spacing.xs }}>
              {variables.map((variable, index) => (
                <span key={index} style={variableTagStyle}>
                  {variable}
                </span>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};