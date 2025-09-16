/**
 * 用户认证状态管理
 * 基于Zustand的轻量级状态管理，支持持久化存储
 */

import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import { User } from '../types'

interface AuthState {
  // 认证状态
  isAuthenticated: boolean
  isLoading: boolean
  user: User | null
  token: string | null
  
  // 权限状态
  permissions: Set<string>
  roles: string[]
  
  // 认证操作
  login: (credentials: LoginCredentials) => Promise<void>
  logout: () => void
  refreshToken: () => Promise<void>
  updateUser: (user: Partial<User>) => void
  checkAuth: () => Promise<void>
  
  // 权限检查
  hasPermission: (permission: string) => boolean
  hasRole: (role: string) => boolean
  hasAnyRole: (roles: string[]) => boolean
}

interface LoginCredentials {
  username: string
  password: string
  remember?: boolean
}

interface AuthResponse {
  user: User
  token: string
  refreshToken: string
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set, get) => ({
      // 初始状态
      isAuthenticated: false,
      isLoading: false,
      user: null,
      token: null,
      permissions: new Set(),
      roles: [],
      
      // 登录操作
      login: async (credentials: LoginCredentials) => {
        try {
          // TODO: 调用实际的登录API
          const response = await loginAPI(credentials)
          const { user, token } = response
          
          // 提取用户权限
          const permissions = new Set(user.permissions.map(p => `${p.resource}:${p.action}`))
          const roles = [user.role.name]
          
          set({
            isAuthenticated: true,
            user,
            token,
            permissions,
            roles
          })
          
          // 设置API请求头
          setAuthHeader(token)
          
        } catch (error) {
          console.error('登录失败:', error)
          throw error
        }
      },
      
      // 登出操作
      logout: () => {
        set({
          isAuthenticated: false,
          user: null,
          token: null,
          permissions: new Set(),
          roles: []
        })
        
        // 清除API请求头
        clearAuthHeader()
        
        // 清除本地存储
        localStorage.removeItem('auth-token')
      },
      
      // 刷新令牌
      refreshToken: async () => {
        try {
          const { token } = get()
          if (!token) return
          
          // TODO: 调用刷新令牌API
          const newToken = await refreshTokenAPI(token)
          
          set({ token: newToken })
          setAuthHeader(newToken)
          
        } catch (error) {
          console.error('刷新令牌失败:', error)
          get().logout()
          throw error
        }
      },
      
      // 更新用户信息
      updateUser: (userData: Partial<User>) => {
        const { user } = get()
        if (user) {
          set({ user: { ...user, ...userData } })
        }
      },
      
      // 权限检查
      hasPermission: (permission: string) => {
        const { permissions } = get()
        return permissions.has(permission)
      },
      
      hasRole: (role: string) => {
        const { roles } = get()
        return roles.includes(role)
      },
      
      hasAnyRole: (targetRoles: string[]) => {
        const { roles } = get()
        return targetRoles.some(role => roles.includes(role))
      },
      
      // 检查认证状态
      checkAuth: async () => {
        const { token } = get()
        if (!token) {
          set({ isAuthenticated: false, isLoading: false })
          return
        }
        
        try {
          set({ isLoading: true })
          // TODO: 调用实际的用户信息验证API
          // const userInfo = await verifyTokenAPI(token)
          
          // 模拟验证成功
          set({ 
            isAuthenticated: true, 
            isLoading: false 
          })
        } catch (error) {
          console.error('验证身份失败:', error)
          set({ 
            isAuthenticated: false, 
            isLoading: false,
            user: null,
            token: null,
            permissions: new Set(),
            roles: []
          })
          clearAuthHeader()
        }
      }
    }),
    {
      name: 'auth-storage', // localStorage key
      partialize: (state) => ({
        // 只持久化必要的状态
        isAuthenticated: state.isAuthenticated,
        user: state.user,
        token: state.token,
        permissions: Array.from(state.permissions), // Set转Array
        roles: state.roles
      }),
      onRehydrateStorage: () => (state) => {
        if (state) {
          // 恢复Set类型
          state.permissions = new Set(state.permissions as string[])
          
          // 如果有token，设置请求头
          if (state.token) {
            setAuthHeader(state.token)
          }
        }
      }
    }
  )
)

// ============= API辅助函数 =============

// 模拟登录API (后续替换为实际API)
async function loginAPI(credentials: LoginCredentials): Promise<AuthResponse> {
  // 模拟API请求
  return new Promise((resolve, reject) => {
    setTimeout(() => {
      if (credentials.username === 'admin' && credentials.password === 'admin') {
        resolve({
          user: {
            id: '1',
            username: 'admin',
            email: 'admin@example.com',
            fullName: '系统管理员',
            role: { id: '1', name: 'admin', description: '系统管理员', level: 10 },
            permissions: [
              { id: '1', name: 'read_market_data', resource: 'market', action: 'read', description: '读取市场数据' },
              { id: '2', name: 'create_order', resource: 'trading', action: 'create', description: '创建订单' },
              { id: '3', name: 'manage_strategy', resource: 'strategy', action: 'manage', description: '管理策略' }
            ],
            isActive: true,
            createdAt: '2025-08-28T00:00:00Z',
            updatedAt: '2025-08-28T00:00:00Z'
          },
          token: 'mock-jwt-token',
          refreshToken: 'mock-refresh-token'
        })
      } else {
        reject(new Error('用户名或密码错误'))
      }
    }, 1000)
  })
}

// 模拟刷新令牌API
async function refreshTokenAPI(token: string): Promise<string> {
  return new Promise((resolve) => {
    setTimeout(() => {
      resolve('new-mock-jwt-token')
    }, 500)
  })
}

// 设置API请求头
function setAuthHeader(token: string) {
  // TODO: 配置axios或其他HTTP客户端的默认请求头
  localStorage.setItem('auth-token', token)
}

// 清除API请求头
function clearAuthHeader() {
  // TODO: 清除axios或其他HTTP客户端的默认请求头
  localStorage.removeItem('auth-token')
}