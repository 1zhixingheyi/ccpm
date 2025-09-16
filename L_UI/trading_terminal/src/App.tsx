/**
 * 专业量化交易终端主应用
 * 
 * 功能特性:
 * - TradingView专业图表
 * - 实时订单簿和深度图  
 * - 多屏幕自定义布局
 * - 快速下单和批量操作
 * - 专业技术指标分析
 */

import React, { useState, useEffect } from 'react';
import { ConfigProvider, theme } from 'antd';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';

// 布局组件
import TerminalLayout from './layouts/TerminalLayout';
import MultiScreenLayout from './layouts/MultiScreenLayout';

// 页面组件
import LoginPage from './pages/LoginPage';
import TerminalPage from './pages/TerminalPage';

// 服务
import { initializeTerminal } from './services/TerminalService';
import { AuthService } from './services/AuthService';

// 样式
import './App.css';

// React Query客户端
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 5 * 60 * 1000, // 5分钟
      retry: 3,
    },
  },
});

/**
 * 主应用组件
 */
const App: React.FC = () => {
  const [isDarkMode, setIsDarkMode] = useState(false);
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [loading, setLoading] = useState(true);

  // 初始化应用
  useEffect(() => {
    const initialize = async () => {
      try {
        // 检查认证状态
        const authStatus = await AuthService.checkAuthStatus();
        setIsAuthenticated(authStatus);
        
        if (authStatus) {
          // 初始化交易终端
          await initializeTerminal();
        }
        
        // 检查主题设置
        const savedTheme = localStorage.getItem('trading-terminal-theme');
        setIsDarkMode(savedTheme === 'dark');
        
      } catch (error) {
        console.error('应用初始化失败:', error);
      } finally {
        setLoading(false);
      }
    };
    
    initialize();
  }, []);

  // 主题切换
  const toggleTheme = () => {
    const newTheme = !isDarkMode;
    setIsDarkMode(newTheme);
    localStorage.setItem('trading-terminal-theme', newTheme ? 'dark' : 'light');
  };

  // 登录成功处理
  const handleLoginSuccess = async () => {
    setIsAuthenticated(true);
    await initializeTerminal();
  };

  // 登出处理
  const handleLogout = () => {
    AuthService.logout();
    setIsAuthenticated(false);
  };

  if (loading) {
    return (
      <div className="app-loading">
        <div className="loading-spinner">
          <div className="spinner"></div>
          <div className="loading-text">正在初始化交易终端...</div>
        </div>
      </div>
    );
  }

  return (
    <ConfigProvider
      theme={{
        algorithm: isDarkMode ? theme.darkAlgorithm : theme.defaultAlgorithm,
        token: {
          colorPrimary: '#1890ff',
          colorSuccess: '#52c41a',
          colorWarning: '#faad14',
          colorError: '#f5222d',
          colorInfo: '#1890ff',
          fontSize: 14,
          borderRadius: 4,
        },
      }}
    >
      <QueryClientProvider client={queryClient}>
        <Router>
          <div className={`app ${isDarkMode ? 'dark-theme' : 'light-theme'}`}>
            {!isAuthenticated ? (
              <LoginPage onLoginSuccess={handleLoginSuccess} />
            ) : (
              <Routes>
                <Route 
                  path="/" 
                  element={
                    <TerminalLayout
                      isDarkMode={isDarkMode}
                      onToggleTheme={toggleTheme}
                      onLogout={handleLogout}
                    />
                  } 
                />
                <Route 
                  path="/multi-screen" 
                  element={
                    <MultiScreenLayout
                      isDarkMode={isDarkMode}
                      onToggleTheme={toggleTheme}
                      onLogout={handleLogout}
                    />
                  } 
                />
                <Route 
                  path="/terminal" 
                  element={<TerminalPage />} 
                />
              </Routes>
            )}
          </div>
        </Router>
      </QueryClientProvider>
    </ConfigProvider>
  );
};

export default App;