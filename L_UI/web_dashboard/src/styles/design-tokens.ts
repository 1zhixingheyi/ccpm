/**
 * 设计系统令牌 - 量化交易系统UI规范
 * 基于中国A股市场UI习惯和专业金融界面设计
 */

export const DesignTokens = {
  colors: {
    // 主色调 - 专业金融蓝
    primary: '#1890ff',
    secondary: '#722ed1',
    
    // 涨跌色彩 - 中国市场习惯 (红涨绿跌)
    up: '#f5222d',      // 红色表示涨
    down: '#52c41a',    // 绿色表示跌
    neutral: '#8c8c8c', // 平盘
    
    // 功能色彩
    warning: '#faad14',
    error: '#f5222d',
    success: '#52c41a',
    info: '#1890ff',
    
    // 背景色彩
    background: {
      primary: '#ffffff',
      secondary: '#fafafa',
      tertiary: '#f0f0f0',
      dark: '#001529',
      panel: '#001529'
    },
    
    // 文字色彩
    text: {
      primary: '#262626',
      secondary: '#595959',
      disabled: '#bfbfbf',
      inverse: '#ffffff'
    },
    
    // 边框色彩
    border: {
      light: '#f0f0f0',
      base: '#d9d9d9',
      dark: '#434343'
    }
  },
  
  typography: {
    fontFamily: {
      primary: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "PingFang SC", "Microsoft YaHei", sans-serif',
      mono: '"Fira Code", "SF Mono", Monaco, Consolas, "Liberation Mono", "Courier New", monospace',
      number: '"Roboto Mono", "Monaco", "Consolas", monospace'  // 数字专用字体
    },
    
    fontSize: {
      xs: '12px',
      sm: '14px',
      base: '16px',
      lg: '18px',
      xl: '20px',
      xxl: '24px',
      title: '28px'
    },
    
    fontWeight: {
      light: 300,
      normal: 400,
      medium: 500,
      semibold: 600,
      bold: 700
    },
    
    lineHeight: {
      tight: 1.2,
      normal: 1.5,
      relaxed: 1.8
    }
  },
  
  spacing: {
    xs: '4px',
    sm: '8px',
    md: '16px',
    lg: '24px',
    xl: '32px',
    xxl: '48px'
  },
  
  borderRadius: {
    sm: '2px',
    base: '6px',
    lg: '8px',
    xl: '12px',
    full: '50%'
  },
  
  shadow: {
    sm: '0 1px 3px rgba(0, 0, 0, 0.12)',
    base: '0 1px 6px rgba(0, 0, 0, 0.15)',
    lg: '0 4px 16px rgba(0, 0, 0, 0.15)',
    xl: '0 8px 24px rgba(0, 0, 0, 0.15)'
  },
  
  breakpoints: {
    xs: '480px',
    sm: '576px',
    md: '768px',
    lg: '992px',
    xl: '1200px',
    xxl: '1600px'
  },
  
  animation: {
    duration: {
      fast: '0.1s',
      normal: '0.3s',
      slow: '0.5s'
    },
    
    easing: {
      ease: 'cubic-bezier(0.4, 0, 0.2, 1)',
      easeIn: 'cubic-bezier(0.4, 0, 1, 1)',
      easeOut: 'cubic-bezier(0, 0, 0.2, 1)'
    }
  }
} as const

// 类型定义
export type ColorToken = keyof typeof DesignTokens.colors
export type SpacingToken = keyof typeof DesignTokens.spacing
export type BreakpointToken = keyof typeof DesignTokens.breakpoints