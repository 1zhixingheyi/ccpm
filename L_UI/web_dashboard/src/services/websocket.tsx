/**
 * WebSocket实时数据服务
 * 管理与后端Gateway API的WebSocket连接
 * 支持市场数据、交易状态、策略信号的实时推送
 */

import React from 'react'
import { Space } from 'antd'
import { MarketData, Order, Position, TradingSignal, WebSocketMessage } from '../types'
import { useTradingStore } from '../stores/trading'

export type WebSocketChannel = 
  | 'market_data'      // 市场行情数据
  | 'order_updates'    // 订单状态更新  
  | 'position_updates' // 持仓变化
  | 'strategy_signals' // 策略信号
  | 'system_alerts'    // 系统告警

export interface WebSocketConfig {
  url: string
  reconnectInterval: number
  maxReconnectAttempts: number
  heartbeatInterval: number
  channels: WebSocketChannel[]
}

export interface ConnectionState {
  status: 'connecting' | 'connected' | 'disconnected' | 'error'
  lastConnected?: Date
  reconnectAttempts: number
  latency?: number
}

export class WebSocketManager {
  private connections = new Map<WebSocketChannel, WebSocket>()
  private subscribers = new Map<WebSocketChannel, Set<Function>>()
  private connectionStates = new Map<WebSocketChannel, ConnectionState>()
  private config: WebSocketConfig
  private reconnectTimers = new Map<WebSocketChannel, NodeJS.Timeout>()
  private heartbeatTimers = new Map<WebSocketChannel, NodeJS.Timeout>()

  constructor(config: WebSocketConfig) {
    this.config = config
    
    // 初始化连接状态
    config.channels.forEach(channel => {
      this.connectionStates.set(channel, {
        status: 'disconnected',
        reconnectAttempts: 0
      })
    })
  }

  /**
   * 订阅指定频道的数据
   */
  subscribe<T = any>(
    channel: WebSocketChannel, 
    callback: (data: T) => void
  ): () => void {
    // 添加订阅者
    if (!this.subscribers.has(channel)) {
      this.subscribers.set(channel, new Set())
    }
    this.subscribers.get(channel)!.add(callback)

    // 如果连接不存在，创建连接
    if (!this.connections.has(channel)) {
      this.createConnection(channel)
    }

    // 返回取消订阅函数
    return () => {
      this.subscribers.get(channel)?.delete(callback)
      
      // 如果没有订阅者了，关闭连接
      if (this.subscribers.get(channel)?.size === 0) {
        this.closeConnection(channel)
      }
    }
  }

  /**
   * 创建WebSocket连接
   */
  private createConnection(channel: WebSocketChannel) {
    const channelUrl = `${this.config.url}/${channel}`
    
    try {
      const ws = new WebSocket(channelUrl)
      
      // 更新连接状态
      this.updateConnectionState(channel, { status: 'connecting' })

      ws.onopen = () => {
        console.log(`WebSocket连接成功: ${channel}`)
        this.updateConnectionState(channel, {
          status: 'connected',
          lastConnected: new Date(),
          reconnectAttempts: 0
        })

        // 清除重连定时器
        const timer = this.reconnectTimers.get(channel)
        if (timer) {
          clearTimeout(timer)
          this.reconnectTimers.delete(channel)
        }

        // 启动心跳检测
        this.startHeartbeat(channel, ws)

        // 发送订阅消息
        this.sendSubscribeMessage(ws, channel)
      }

      ws.onmessage = (event) => {
        try {
          const message: WebSocketMessage = JSON.parse(event.data)
          
          // 处理心跳响应
          if (message.type === 'pong') {
            this.updateLatency(channel, message.timestamp)
            return
          }

          // 分发消息给订阅者
          const subscribers = this.subscribers.get(channel)
          if (subscribers) {
            subscribers.forEach(callback => {
              try {
                callback(message.data)
              } catch (error) {
                console.error(`订阅者回调执行失败 [${channel}]:`, error)
              }
            })
          }

          // 更新到状态管理
          this.updateStoreData(channel, message.data)
          
        } catch (error) {
          console.error(`WebSocket消息解析失败 [${channel}]:`, error)
        }
      }

      ws.onerror = (error) => {
        console.error(`WebSocket连接错误 [${channel}]:`, error)
        this.updateConnectionState(channel, { status: 'error' })
      }

      ws.onclose = (event) => {
        console.log(`WebSocket连接关闭 [${channel}]:`, event.code, event.reason)
        this.updateConnectionState(channel, { status: 'disconnected' })
        
        // 清除心跳定时器
        const heartbeatTimer = this.heartbeatTimers.get(channel)
        if (heartbeatTimer) {
          clearInterval(heartbeatTimer)
          this.heartbeatTimers.delete(channel)
        }

        // 尝试重连
        this.attemptReconnect(channel)
      }

      this.connections.set(channel, ws)
      
    } catch (error) {
      console.error(`创建WebSocket连接失败 [${channel}]:`, error)
      this.updateConnectionState(channel, { status: 'error' })
      this.attemptReconnect(channel)
    }
  }

  /**
   * 发送订阅消息
   */
  private sendSubscribeMessage(ws: WebSocket, channel: WebSocketChannel) {
    const subscribeMessage = {
      type: 'subscribe',
      channel,
      timestamp: new Date().toISOString()
    }

    if (ws.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify(subscribeMessage))
    }
  }

  /**
   * 启动心跳检测
   */
  private startHeartbeat(channel: WebSocketChannel, ws: WebSocket) {
    const timer = setInterval(() => {
      if (ws.readyState === WebSocket.OPEN) {
        const pingMessage = {
          type: 'ping',
          channel,
          timestamp: Date.now()
        }
        ws.send(JSON.stringify(pingMessage))
      }
    }, this.config.heartbeatInterval)

    this.heartbeatTimers.set(channel, timer)
  }

  /**
   * 更新延迟统计
   */
  private updateLatency(channel: WebSocketChannel, timestamp: string) {
    const now = Date.now()
    const sentTime = parseInt(timestamp)
    const latency = now - sentTime

    this.updateConnectionState(channel, { latency })
  }

  /**
   * 更新状态管理中的数据
   */
  private updateStoreData(channel: WebSocketChannel, data: any) {
    const store = useTradingStore.getState()

    switch (channel) {
      case 'market_data':
        if (data.symbol && data.marketData) {
          store.updateMarketData(data.symbol, data.marketData)
        }
        break

      case 'order_updates':
        if (data.order) {
          store.updateOrder(data.order)
        }
        break

      case 'position_updates':
        if (data.position) {
          store.updatePosition(data.position)
        }
        break

      case 'strategy_signals':
        if (data.signal) {
          store.addSignal(data.signal)
        }
        break

      case 'system_alerts':
        // 处理系统告警
        console.log('系统告警:', data)
        break

      default:
        console.warn('未知的WebSocket频道:', channel)
    }
  }

  /**
   * 尝试重连
   */
  private attemptReconnect(channel: WebSocketChannel) {
    const state = this.connectionStates.get(channel)
    if (!state || state.reconnectAttempts >= this.config.maxReconnectAttempts) {
      console.error(`WebSocket重连次数超限 [${channel}]`)
      return
    }

    // 增加重连尝试次数
    this.updateConnectionState(channel, {
      reconnectAttempts: state.reconnectAttempts + 1
    })

    // 计算重连延迟 (指数退避)
    const delay = Math.min(1000 * Math.pow(2, state.reconnectAttempts), 30000)
    
    console.log(`WebSocket将在 ${delay}ms 后重连 [${channel}]`)
    
    const timer = setTimeout(() => {
      console.log(`WebSocket开始重连 [${channel}]`)
      this.createConnection(channel)
    }, delay)

    this.reconnectTimers.set(channel, timer)
  }

  /**
   * 更新连接状态
   */
  private updateConnectionState(channel: WebSocketChannel, newState: Partial<ConnectionState>) {
    const currentState = this.connectionStates.get(channel) || {
      status: 'disconnected',
      reconnectAttempts: 0
    }
    
    this.connectionStates.set(channel, { ...currentState, ...newState })
    
    // 触发状态更新事件
    this.notifyConnectionStateChange(channel, this.connectionStates.get(channel)!)
  }

  /**
   * 通知连接状态变化
   */
  private notifyConnectionStateChange(channel: WebSocketChannel, state: ConnectionState) {
    // 可以在这里发布全局事件，供组件订阅连接状态
    window.dispatchEvent(new CustomEvent('websocket-state-change', {
      detail: { channel, state }
    }))
  }

  /**
   * 关闭指定频道的连接
   */
  private closeConnection(channel: WebSocketChannel) {
    const ws = this.connections.get(channel)
    if (ws) {
      ws.close()
      this.connections.delete(channel)
    }

    // 清除定时器
    const reconnectTimer = this.reconnectTimers.get(channel)
    if (reconnectTimer) {
      clearTimeout(reconnectTimer)
      this.reconnectTimers.delete(channel)
    }

    const heartbeatTimer = this.heartbeatTimers.get(channel)
    if (heartbeatTimer) {
      clearInterval(heartbeatTimer)
      this.heartbeatTimers.delete(channel)
    }
  }

  /**
   * 获取连接状态
   */
  getConnectionState(channel: WebSocketChannel): ConnectionState | undefined {
    return this.connectionStates.get(channel)
  }

  /**
   * 获取所有连接状态
   */
  getAllConnectionStates(): Record<WebSocketChannel, ConnectionState> {
    const states: Record<string, ConnectionState> = {}
    this.connectionStates.forEach((state, channel) => {
      states[channel] = state
    })
    return states as Record<WebSocketChannel, ConnectionState>
  }

  /**
   * 手动重连指定频道
   */
  reconnect(channel: WebSocketChannel) {
    this.closeConnection(channel)
    
    // 重置重连次数
    this.updateConnectionState(channel, { reconnectAttempts: 0 })
    
    // 立即尝试连接
    setTimeout(() => this.createConnection(channel), 1000)
  }

  /**
   * 关闭所有连接
   */
  disconnect() {
    this.connections.forEach((_, channel) => {
      this.closeConnection(channel)
    })
  }

  /**
   * 发送消息到指定频道
   */
  send(channel: WebSocketChannel, message: any) {
    const ws = this.connections.get(channel)
    if (ws && ws.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify({
        type: 'message',
        channel,
        data: message,
        timestamp: new Date().toISOString()
      }))
    } else {
      console.warn(`WebSocket未连接，无法发送消息 [${channel}]`)
    }
  }
}

// 全局WebSocket管理器实例
export const wsManager = new WebSocketManager({
  url: process.env.REACT_APP_WS_URL || 'ws://localhost:8000/ws',
  reconnectInterval: 5000,
  maxReconnectAttempts: 10,
  heartbeatInterval: 30000,
  channels: ['market_data', 'order_updates', 'position_updates', 'strategy_signals', 'system_alerts']
})

// React Hook: 使用WebSocket数据
export function useWebSocket<T = any>(
  channel: WebSocketChannel,
  callback?: (data: T) => void
): {
  connectionState: ConnectionState | undefined
  send: (message: any) => void
  reconnect: () => void
} {
  const [connectionState, setConnectionState] = React.useState<ConnectionState | undefined>(
    wsManager.getConnectionState(channel)
  )

  React.useEffect(() => {
    // 监听连接状态变化
    const handleStateChange = (event: CustomEvent) => {
      if (event.detail.channel === channel) {
        setConnectionState(event.detail.state)
      }
    }

    window.addEventListener('websocket-state-change', handleStateChange as EventListener)

    // 订阅数据
    const unsubscribe = callback ? wsManager.subscribe(channel, callback) : undefined

    return () => {
      window.removeEventListener('websocket-state-change', handleStateChange as EventListener)
      unsubscribe?.()
    }
  }, [channel, callback])

  const send = React.useCallback((message: any) => {
    wsManager.send(channel, message)
  }, [channel])

  const reconnect = React.useCallback(() => {
    wsManager.reconnect(channel)
  }, [channel])

  return { connectionState, send, reconnect }
}

// React Hook: 市场数据实时订阅
export function useMarketDataStream(symbols: string[]) {
  const { updateMarketData } = useTradingStore()

  const { connectionState } = useWebSocket<MarketData>('market_data', (data) => {
    if (data.symbol && symbols.includes(data.symbol)) {
      updateMarketData(data.symbol, data)
    }
  })

  // 订阅指定股票
  React.useEffect(() => {
    if (connectionState?.status === 'connected' && symbols.length > 0) {
      wsManager.send('market_data', {
        action: 'subscribe_symbols',
        symbols
      })
    }
  }, [connectionState?.status, symbols])

  return { connectionState }
}

// React Hook: 订单状态实时更新
export function useOrderUpdatesStream() {
  const { updateOrder } = useTradingStore()

  const { connectionState } = useWebSocket<Order>('order_updates', (order) => {
    updateOrder(order)
  })

  return { connectionState }
}

// React Hook: 持仓实时更新
export function usePositionUpdatesStream() {
  const { updatePosition } = useTradingStore()

  const { connectionState } = useWebSocket<Position>('position_updates', (position) => {
    updatePosition(position)
  })

  return { connectionState }
}

// React Hook: 策略信号实时订阅
export function useStrategySignalsStream() {
  const { addSignal } = useTradingStore()

  const { connectionState } = useWebSocket<TradingSignal>('strategy_signals', (signal) => {
    addSignal(signal)
    
    // 显示信号通知
    console.log('新交易信号:', signal)
    
    // 可以在这里添加浏览器通知
    if (Notification.permission === 'granted') {
      new Notification(`交易信号: ${signal.symbol}`, {
        body: `${signal.signal.toUpperCase()} - ${signal.reason}`,
        icon: '/favicon.ico',
        tag: 'trading-signal'
      })
    }
  })

  return { connectionState }
}

// 连接状态显示组件
export const WebSocketStatus: React.FC<{ 
  channel: WebSocketChannel 
  showDetails?: boolean 
}> = ({ channel, showDetails = false }) => {
  const { connectionState } = useWebSocket(channel)

  if (!connectionState) return null

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'connected': return '#52c41a'
      case 'connecting': return '#1890ff'
      case 'disconnected': return '#d9d9d9'
      case 'error': return '#f5222d'
      default: return '#d9d9d9'
    }
  }

  const getStatusText = (status: string) => {
    switch (status) {
      case 'connected': return '已连接'
      case 'connecting': return '连接中'
      case 'disconnected': return '未连接'
      case 'error': return '连接错误'
      default: return '未知'
    }
  }

  return (
    <div className="websocket-status">
      <Space size="small">
        <span 
          className="status-dot"
          style={{ 
            width: 8, 
            height: 8, 
            borderRadius: '50%', 
            backgroundColor: getStatusColor(connectionState.status),
            display: 'inline-block'
          }}
        />
        <span style={{ fontSize: 12 }}>
          {channel}: {getStatusText(connectionState.status)}
        </span>
        
        {showDetails && connectionState.latency && (
          <span style={{ fontSize: 12, color: '#999' }}>
            ({connectionState.latency}ms)
          </span>
        )}
      </Space>
    </div>
  )
}

// WebSocket工具函数
export const websocketUtils = {
  // 请求浏览器通知权限
  async requestNotificationPermission(): Promise<boolean> {
    if (!('Notification' in window)) {
      console.warn('此浏览器不支持通知功能')
      return false
    }

    if (Notification.permission === 'granted') {
      return true
    }

    if (Notification.permission !== 'denied') {
      const permission = await Notification.requestPermission()
      return permission === 'granted'
    }

    return false
  },

  // 显示交易信号通知
  showTradingNotification(signal: TradingSignal) {
    if (Notification.permission === 'granted') {
      const title = `交易信号: ${signal.symbol}`
      const body = `${signal.signal.toUpperCase()} 信号 - 强度: ${signal.strength}%\n价格: ¥${signal.price}\n原因: ${signal.reason}`
      
      const notification = new Notification(title, {
        body,
        icon: '/favicon.ico',
        tag: 'trading-signal',
        requireInteraction: false,
        silent: false
      })

      // 5秒后自动关闭
      setTimeout(() => notification.close(), 5000)
      
      // 点击通知时的行为
      notification.onclick = () => {
        window.focus()
        notification.close()
      }
    }
  },

  // 检测网络状态
  isOnline(): boolean {
    return navigator.onLine
  },

  // 监听网络状态变化
  onNetworkChange(callback: (online: boolean) => void) {
    const handleOnline = () => callback(true)
    const handleOffline = () => callback(false)

    window.addEventListener('online', handleOnline)
    window.addEventListener('offline', handleOffline)

    return () => {
      window.removeEventListener('online', handleOnline)
      window.removeEventListener('offline', handleOffline)
    }
  }
}

// 页面卸载时自动断开连接
window.addEventListener('beforeunload', () => {
  wsManager.disconnect()
})