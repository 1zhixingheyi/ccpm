/**
 * WebSocket React Hooks
 * 提供便捷的WebSocket数据订阅能力
 */

import { useEffect, useRef, useState } from 'react'
import { wsManager as webSocketManager, WebSocketChannel } from '../services/websocket'
import type { 
  MarketData, 
  OrderUpdate, 
  PositionUpdate, 
  StrategySignal, 
  SystemAlert 
} from '../types/websocket'

/**
 * 通用WebSocket订阅Hook
 */
export function useWebSocketSubscription<T = any>(
  channel: WebSocketChannel,
  enabled: boolean = true
) {
  const [data, setData] = useState<T | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [isConnected, setIsConnected] = useState(false)
  const unsubscribeRef = useRef<(() => void) | null>(null)

  useEffect(() => {
    if (!enabled) return

    // 订阅数据
    unsubscribeRef.current = webSocketManager.subscribe<T>(channel, (newData) => {
      setData(newData)
      setError(null)
    })

    // 监听连接状态
    const statusUnsubscribe = webSocketManager.onConnectionStatusChange((status) => {
      setIsConnected(status.connected)
      if (!status.connected && status.error) {
        setError(status.error)
      }
    })

    return () => {
      unsubscribeRef.current?.()
      statusUnsubscribe()
    }
  }, [channel, enabled])

  return { data, error, isConnected }
}

/**
 * 市场数据订阅Hook
 */
export function useMarketData(symbols?: string[]) {
  const { data, error, isConnected } = useWebSocketSubscription<MarketData>(
    'market_data', 
    true
  )

  const [filteredData, setFilteredData] = useState<MarketData | null>(null)

  useEffect(() => {
    if (!data) {
      setFilteredData(null)
      return
    }

    if (!symbols || symbols.length === 0) {
      setFilteredData(data)
      return
    }

    // 按股票代码过滤数据
    const filtered: MarketData = {}
    symbols.forEach(symbol => {
      if (data[symbol]) {
        filtered[symbol] = data[symbol]
      }
    })
    setFilteredData(filtered)
  }, [data, symbols])

  return { 
    marketData: filteredData, 
    error, 
    isConnected,
    allData: data
  }
}

/**
 * 订单更新订阅Hook
 */
export function useOrderUpdates() {
  return useWebSocketSubscription<OrderUpdate>('order_updates')
}

/**
 * 持仓更新订阅Hook
 */
export function usePositionUpdates() {
  const { data, error, isConnected } = useWebSocketSubscription<PositionUpdate>('position_updates')
  
  return { 
    positions: data, 
    error, 
    isConnected 
  }
}

/**
 * 策略信号订阅Hook
 */
export function useStrategySignals(strategyIds?: string[]) {
  const { data, error, isConnected } = useWebSocketSubscription<StrategySignal>('strategy_signals')
  
  const [filteredSignals, setFilteredSignals] = useState<StrategySignal[]>([])

  useEffect(() => {
    if (!data) {
      setFilteredSignals([])
      return
    }

    if (!strategyIds || strategyIds.length === 0) {
      setFilteredSignals([data])
      return
    }

    // 按策略ID过滤信号
    if (strategyIds.includes(data.strategy_id)) {
      setFilteredSignals(prev => [data, ...prev.slice(0, 99)]) // 保持最近100条
    }
  }, [data, strategyIds])

  return { 
    signals: filteredSignals, 
    latestSignal: data,
    error, 
    isConnected 
  }
}

/**
 * 系统告警订阅Hook
 */
export function useSystemAlerts() {
  const { data, error, isConnected } = useWebSocketSubscription<SystemAlert>('system_alerts')
  
  const [alerts, setAlerts] = useState<SystemAlert[]>([])

  useEffect(() => {
    if (data) {
      setAlerts(prev => [data, ...prev.slice(0, 49)]) // 保持最近50条告警
    }
  }, [data])

  return { 
    alerts, 
    latestAlert: data,
    error, 
    isConnected 
  }
}

/**
 * WebSocket连接状态Hook
 */
export function useWebSocketStatus() {
  const [status, setStatus] = useState({
    connected: false,
    latency: 0,
    reconnectCount: 0,
    error: null as string | null
  })

  useEffect(() => {
    const unsubscribe = webSocketManager.onConnectionStatusChange(setStatus)
    
    // 获取初始状态
    const initialStatus = webSocketManager.getConnectionStatus()
    setStatus(initialStatus)
    
    return unsubscribe
  }, [])

  return status
}

/**
 * 批量WebSocket订阅Hook - 适用于Dashboard等需要多数据源的页面
 */
export function useDashboardData(config: {
  watchlist?: string[]
  strategyIds?: string[]
  enableNotifications?: boolean
}) {
  const marketData = useMarketData(config.watchlist)
  const orderUpdates = useOrderUpdates()
  const positionUpdates = usePositionUpdates()
  const strategySignals = useStrategySignals(config.strategyIds)
  const systemAlerts = useSystemAlerts()
  const connectionStatus = useWebSocketStatus()

  // 统一错误状态
  const hasError = !!(
    marketData.error || 
    orderUpdates.error || 
    positionUpdates.error || 
    strategySignals.error || 
    systemAlerts.error
  )

  const isFullyConnected = 
    marketData.isConnected && 
    orderUpdates.isConnected && 
    positionUpdates.isConnected && 
    strategySignals.isConnected && 
    systemAlerts.isConnected

  return {
    marketData: marketData.marketData,
    orders: orderUpdates.data,
    positions: positionUpdates.positions,
    signals: strategySignals.signals,
    alerts: systemAlerts.alerts,
    connectionStatus,
    isConnected: isFullyConnected,
    hasError,
    latency: connectionStatus.latency
  }
}