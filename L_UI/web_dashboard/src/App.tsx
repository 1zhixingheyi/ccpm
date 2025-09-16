import React, { Suspense } from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import { Layout } from 'antd'
import { MainLayout } from './components/layouts/MainLayout'
import { useAuthStore } from './stores/auth'
import { AuthGuard } from './components/common/AuthGuard'
import { createLazyPage, PageLoading, preloadCriticalResources } from './utils/lazyLoad'
import { initializePerformanceOptimization } from './utils/performance'
import './App.css'

// 懒加载页面组件
const Dashboard = createLazyPage(() => import('./pages/Dashboard'))
const Strategy = createLazyPage(() => import('./pages/Strategy'))
const Portfolio = createLazyPage(() => import('./pages/Portfolio'))
const Risk = createLazyPage(() => import('./pages/Risk'))
const Settings = createLazyPage(() => import('./pages/Settings'))

const { Content } = Layout

function App() {
  const { isAuthenticated } = useAuthStore()
  
  // 初始化性能优化
  React.useEffect(() => {
    initializePerformanceOptimization()
  }, [])

  if (!isAuthenticated) {
    return (
      <Layout className="min-h-screen">
        <Content className="flex items-center justify-center">
          <div className="text-center">
            <h2>量化交易系统</h2>
            <p>请先登录以继续使用系统</p>
            {/* 这里后续会添加登录组件 */}
          </div>
        </Content>
      </Layout>
    )
  }

  return (
    <AuthGuard>
      <MainLayout>
        <Routes>
          <Route path="/" element={<Navigate to="/dashboard" replace />} />
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/strategy" element={<Strategy />} />
          <Route path="/portfolio" element={<Portfolio />} />
          <Route path="/risk" element={<Risk />} />
          <Route path="/settings" element={<Settings />} />
          <Route path="*" element={<Navigate to="/dashboard" replace />} />
        </Routes>
      </MainLayout>
    </AuthGuard>
  )
}

export default App