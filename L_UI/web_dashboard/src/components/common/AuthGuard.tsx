import React, { useEffect, ReactNode } from 'react'
import { useNavigate } from 'react-router-dom'
import { Spin } from 'antd'
import { useAuthStore } from '../../stores/auth'

interface AuthGuardProps {
  children: ReactNode
  requireAuth?: boolean
}

export const AuthGuard: React.FC<AuthGuardProps> = ({ 
  children, 
  requireAuth = true 
}) => {
  const { isAuthenticated, isLoading, checkAuth } = useAuthStore()
  const navigate = useNavigate()

  useEffect(() => {
    if (!isLoading && requireAuth && !isAuthenticated) {
      checkAuth()
    }
  }, [isAuthenticated, isLoading, requireAuth, checkAuth])

  if (isLoading) {
    return (
      <div style={{ 
        display: 'flex', 
        justifyContent: 'center', 
        alignItems: 'center', 
        minHeight: '100vh' 
      }}>
        <Spin size="large" tip="正在验证身份..." />
      </div>
    )
  }

  if (requireAuth && !isAuthenticated) {
    return (
      <div style={{ 
        display: 'flex', 
        justifyContent: 'center', 
        alignItems: 'center', 
        minHeight: '100vh',
        flexDirection: 'column'
      }}>
        <h2>量化交易系统</h2>
        <p>请先登录以继续使用系统</p>
      </div>
    )
  }

  return <>{children}</>
}

export default AuthGuard