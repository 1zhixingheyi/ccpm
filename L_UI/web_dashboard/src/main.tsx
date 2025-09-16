import React from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { ConfigProvider, theme } from 'antd'
import zhCN from 'antd/locale/zh_CN'
import App from './App'
import { DesignTokens } from './styles/design-tokens'
import './index.css'

// 创建React Query客户端
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 3,
      staleTime: 1000 * 60 * 5, // 5分钟
    },
  },
})

// Ant Design主题配置
const antdTheme = {
  token: {
    colorPrimary: DesignTokens.colors.primary,
    colorSuccess: DesignTokens.colors.success,
    colorWarning: DesignTokens.colors.warning,
    colorError: DesignTokens.colors.error,
    fontFamily: DesignTokens.typography.fontFamily.primary,
    borderRadius: 6,
  },
  algorithm: theme.defaultAlgorithm,
}

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <BrowserRouter>
      <QueryClientProvider client={queryClient}>
        <ConfigProvider locale={zhCN} theme={antdTheme}>
          <App />
        </ConfigProvider>
      </QueryClientProvider>
    </BrowserRouter>
  </React.StrictMode>
)