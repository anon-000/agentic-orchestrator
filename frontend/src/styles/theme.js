// styles/theme.js - Enterprise-grade design system

export const enterpriseTheme = {
  // Professional color palette based on enterprise tools
  colors: {
    // Primary palette - sophisticated blues and grays
    primary: '#0066CC',        // Professional blue (similar to Azure)
    primaryHover: '#0052A3',
    primaryLight: '#E6F3FF',
    
    // Background system - dark gray based (not pure black)
    background: {
      primary: '#F5F7FA',      // Light gray canvas
      secondary: '#FFFFFF',     // White panels
      tertiary: '#F8FAFC',     // Subtle variations
      dark: '#1A1D23',         // Dark theme option
      darkSecondary: '#252A31', // Dark panels
    },
    
    // Professional grays - enterprise standard
    gray: {
      50: '#F8FAFC',
      100: '#F1F5F9',
      200: '#E2E8F0',
      300: '#CBD5E1',
      400: '#94A3B8',
      500: '#64748B',
      600: '#475569',
      700: '#334155',
      800: '#1E293B',
      900: '#0F172A',
    },
    
    // Semantic colors - muted and professional
    semantic: {
      success: '#059669',      // Muted green
      warning: '#D97706',      // Professional orange
      error: '#DC2626',        // Clean red
      info: '#0284C7',         // Professional blue
    },
    
    // Text hierarchy
    text: {
      primary: '#0F172A',      // Almost black
      secondary: '#475569',     // Medium gray
      tertiary: '#94A3B8',     // Light gray
      inverse: '#F8FAFC',      // For dark backgrounds
    },
    
    // Border system
    border: {
      light: '#E2E8F0',
      medium: '#CBD5E1',
      strong: '#94A3B8',
    },
    
    // Professional node colors - muted and semantic
    nodes: {
      input: '#DCFCE7',        // Soft green
      output: '#FEF3C7',       // Soft yellow
      llm: '#E0E7FF',          // Soft blue
      text: '#F3E8FF',         // Soft purple
      api: '#DBEAFE',          // Light blue
      math: '#E5E7EB',         // Light gray
      filter: '#D1FAE5',       // Mint green
      timer: '#FED7AA',        // Soft orange
      webhook: '#FCE7F3',      // Soft pink
      // Backend node types
      agentic: '#E0E7FF',      // Soft blue (AI)
      email: '#DBEAFE',        // Light blue
      scheduler: '#FED7AA',    // Soft orange
      human: '#D1FAE5',        // Mint green
    }
  },
  
  // Professional spacing system (8px base)
  spacing: {
    xs: '4px',
    sm: '8px',
    md: '16px',
    lg: '24px',
    xl: '32px',
    '2xl': '48px',
    '3xl': '64px',
  },
  
  // Typography system - enterprise fonts
  typography: {
    fontFamily: {
      sans: '-apple-system, BlinkMacSystemFont, "Segoe UI", "Inter", "Roboto", sans-serif',
      mono: '"SF Mono", "Monaco", "Inconsolata", "Roboto Mono", monospace',
    },
    fontSize: {
      xs: '12px',
      sm: '14px',
      base: '16px',
      lg: '18px',
      xl: '20px',
      '2xl': '24px',
    },
    fontWeight: {
      normal: '400',
      medium: '500',
      semibold: '600',
      bold: '700',
    },
    lineHeight: {
      tight: '1.25',
      normal: '1.5',
      relaxed: '1.75',
    }
  },
  
  // Professional shadows
  shadows: {
    sm: '0 1px 2px 0 rgba(0, 0, 0, 0.05)',
    md: '0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -2px rgba(0, 0, 0, 0.1)',
    lg: '0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -4px rgba(0, 0, 0, 0.1)',
    xl: '0 20px 25px -5px rgba(0, 0, 0, 0.1), 0 8px 10px -6px rgba(0, 0, 0, 0.1)',
  },
  
  // Border radius system
  borderRadius: {
    sm: '4px',
    md: '6px',
    lg: '8px',
    xl: '12px',
    full: '9999px',
  },
  
  // Z-index system
  zIndex: {
    dropdown: 1000,
    sticky: 1020,
    fixed: 1030,
    modal: 1040,
    popover: 1050,
    tooltip: 1060,
  }
};