/**
 * 服务统一导出
 * 提供完整的Gateway API和WebSocket服务
 */

import { message } from 'antd'

// Gateway API服务
export { apiService } from './api'
export type { APIError, APIResponse } from './api'

// WebSocket实时服务
export { 
  wsManager as webSocketManager,
  WebSocketManager,
  websocketUtils as createNotificationHandler 
} from './websocket.tsx'
export type { 
  WebSocketChannel,
  WebSocketMessage,
  ConnectionStatus,
  MarketData,
  OrderUpdate,
  PositionUpdate,
  StrategySignal,
  SystemAlert,
  WebSocketConfig
} from './websocket.tsx'

// 服务状态管理
export interface ServiceHealth {
  api: {
    connected: boolean
    latency: number
    lastCheck: string
  }
  websocket: {
    connected: boolean
    latency: number
    reconnectCount: number
  }
  overall: 'healthy' | 'degraded' | 'down'
}

class ServiceManager {
  async getHealthStatus(): Promise<ServiceHealth> {
    try {
      // 检查API连接
      const apiStart = Date.now()
      await apiService.getSystemHealth()
      const apiLatency = Date.now() - apiStart

      // 获取WebSocket状态
      const wsStatus = webSocketManager.getConnectionStatus()

      const overall: ServiceHealth['overall'] = 
        wsStatus.connected && apiLatency < 2000 ? 'healthy' :
        wsStatus.connected || apiLatency < 5000 ? 'degraded' : 'down'

      return {
        api: {
          connected: true,
          latency: apiLatency,
          lastCheck: new Date().toISOString()
        },
        websocket: {
          connected: wsStatus.connected,
          latency: wsStatus.latency,
          reconnectCount: wsStatus.reconnectCount
        },
        overall
      }
    } catch (error) {
      return {
        api: {
          connected: false,
          latency: -1,
          lastCheck: new Date().toISOString()
        },
        websocket: webSocketManager.getConnectionStatus(),
        overall: 'down'
      }
    }
  }

  async initializeServices(): Promise<void> {
    // 初始化WebSocket连接
    try {
      await webSocketManager.connect('market_data')
      await webSocketManager.connect('order_updates')
      await webSocketManager.connect('position_updates')
      console.log('[Services] WebSocket服务初始化完成')
    } catch (error) {
      console.error('[Services] WebSocket初始化失败:', error)
    }

    // 测试API连接
    try {
      await apiService.getSystemHealth()
      console.log('[Services] Gateway API连接测试成功')
    } catch (error) {
      console.error('[Services] Gateway API连接测试失败:', error)
    }
  }

  async cleanup(): Promise<void> {
    // 清理WebSocket连接
    webSocketManager.disconnectAll()
    console.log('[Services] 服务清理完成')
  }
}

export const serviceManager = new ServiceManager()

// 全局错误处理器
export function handleAPIError(error: any, context?: string) {
  const errorMessage = error.response?.data?.error?.message || error.message || '未知错误'
  const errorCode = error.response?.data?.error?.code || 'UNKNOWN'
  
  console.error(`[API Error] ${context || 'API调用'}失败:`, {
    code: errorCode,
    message: errorMessage,
    details: error.response?.data?.error?.details
  })

  // 根据错误类型采取不同处理策略
  switch (errorCode) {
    case 'AUTH_EXPIRED':
      // Token过期，重新登录
      localStorage.removeItem('auth_token')
      window.location.href = '/login'
      break
    case 'RATE_LIMIT':
      // 请求频率过高
      message.warning('请求过于频繁，请稍后再试')
      break
    case 'MARKET_CLOSED':
      // 市场已关闭
      message.info('当前市场已关闭，部分功能受限')
      break
    case 'INSUFFICIENT_FUNDS':
      // 资金不足
      message.error('账户资金不足，无法执行交易')
      break
    case 'INVALID_SYMBOL':
      // 无效股票代码
      message.error('股票代码无效，请检查后重新输入')
      break
    default:
      // 其他错误
      if (context) {
        message.error(`${context}失败: ${errorMessage}`)
      }
  }

  return errorMessage
}