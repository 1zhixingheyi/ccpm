/**
 * WebSocket服务测试
 * 测试实时数据连接和消息处理
 */

import { WebSocketManager } from '../../services/websocket'

describe('WebSocket服务测试', () => {
  let wsManager: WebSocketManager
  let mockWebSocket: any

  beforeEach(() => {
    // 重置WebSocket模拟
    mockWebSocket = {
      close: jest.fn(),
      send: jest.fn(),
      addEventListener: jest.fn(),
      removeEventListener: jest.fn(),
      readyState: WebSocket.CONNECTING
    }

    // 模拟WebSocket构造函数
    global.WebSocket = jest.fn().mockImplementation(() => mockWebSocket)

    wsManager = new WebSocketManager()
  })

  afterEach(() => {
    wsManager.disconnectAll()
    jest.clearAllMocks()
  })

  describe('连接管理', () => {
    test('应该正确建立WebSocket连接', async () => {
      const connectPromise = wsManager.connect('market_data')
      
      // 模拟连接成功
      mockWebSocket.readyState = WebSocket.OPEN
      if (mockWebSocket.onopen) {
        mockWebSocket.onopen(new Event('open'))
      }
      
      await expect(connectPromise).resolves.toBeUndefined()
      expect(global.WebSocket).toHaveBeenCalledWith('ws://localhost:8000/ws/market_data')
    })

    test('应该在连接失败时抛出错误', async () => {
      const connectPromise = wsManager.connect('market_data')
      
      // 模拟连接失败
      const errorEvent = new Event('error')
      if (mockWebSocket.onerror) {
        mockWebSocket.onerror(errorEvent)
      }
      
      await expect(connectPromise).rejects.toThrow('WebSocket连接失败')
    })

    test('应该支持自动重连', async () => {
      // 建立初始连接
      await wsManager.connect('market_data')
      mockWebSocket.readyState = WebSocket.OPEN
      
      // 模拟连接断开
      const closeEvent = new CloseEvent('close', { wasClean: false })
      if (mockWebSocket.onclose) {
        mockWebSocket.onclose(closeEvent)
      }
      
      // 等待重连尝试
      await new Promise(resolve => setTimeout(resolve, 100))
      
      // 验证重连尝试
      expect(global.WebSocket).toHaveBeenCalledTimes(2)
    })
  })

  describe('消息订阅', () => {
    test('应该正确订阅和接收消息', async () => {
      const callback = jest.fn()
      const testData = { symbol: '000001.SZ', price: 15.68 }
      
      // 订阅消息
      const unsubscribe = wsManager.subscribe('market_data', callback)
      
      // 模拟接收消息
      const messageEvent = new MessageEvent('message', {
        data: JSON.stringify(testData)
      })
      
      if (mockWebSocket.onmessage) {
        mockWebSocket.onmessage(messageEvent)
      }
      
      expect(callback).toHaveBeenCalledWith(testData)
      
      // 测试取消订阅
      unsubscribe()
      
      // 再次发送消息，应该不会触发回调
      if (mockWebSocket.onmessage) {
        mockWebSocket.onmessage(messageEvent)
      }
      
      expect(callback).toHaveBeenCalledTimes(1)
    })

    test('应该支持多个订阅者', async () => {
      const callback1 = jest.fn()
      const callback2 = jest.fn()
      const testData = { symbol: '000001.SZ', price: 15.68 }
      
      // 添加多个订阅者
      wsManager.subscribe('market_data', callback1)
      wsManager.subscribe('market_data', callback2)
      
      // 发送消息
      const messageEvent = new MessageEvent('message', {
        data: JSON.stringify(testData)
      })
      
      if (mockWebSocket.onmessage) {
        mockWebSocket.onmessage(messageEvent)
      }
      
      expect(callback1).toHaveBeenCalledWith(testData)
      expect(callback2).toHaveBeenCalledWith(testData)
    })

    test('应该正确处理无效JSON消息', async () => {
      const callback = jest.fn()
      const consoleWarn = jest.spyOn(console, 'warn').mockImplementation()
      
      wsManager.subscribe('market_data', callback)
      
      // 发送无效JSON
      const messageEvent = new MessageEvent('message', {
        data: 'invalid json'
      })
      
      if (mockWebSocket.onmessage) {
        mockWebSocket.onmessage(messageEvent)
      }
      
      expect(consoleWarn).toHaveBeenCalled()
      expect(callback).not.toHaveBeenCalled()
      
      consoleWarn.mockRestore()
    })
  })

  describe('连接状态管理', () => {
    test('应该正确报告连接状态', () => {
      const status = wsManager.getConnectionStatus()
      
      expect(status).toHaveProperty('connected')
      expect(status).toHaveProperty('latency')
      expect(status).toHaveProperty('reconnectCount')
      expect(status).toHaveProperty('error')
    })

    test('应该支持连接状态变化监听', () => {
      const statusCallback = jest.fn()
      
      const unsubscribe = wsManager.onConnectionStatusChange(statusCallback)
      
      // 模拟状态变化
      mockWebSocket.readyState = WebSocket.OPEN
      if (mockWebSocket.onopen) {
        mockWebSocket.onopen(new Event('open'))
      }
      
      expect(statusCallback).toHaveBeenCalled()
      
      unsubscribe()
    })
  })

  describe('心跳机制', () => {
    test('应该定期发送心跳包', async () => {
      await wsManager.connect('market_data')
      mockWebSocket.readyState = WebSocket.OPEN
      
      // 等待心跳发送
      await new Promise(resolve => setTimeout(resolve, 100))
      
      expect(mockWebSocket.send).toHaveBeenCalledWith(
        JSON.stringify({ type: 'ping', timestamp: expect.any(Number) })
      )
    })

    test('应该正确处理心跳响应', async () => {
      await wsManager.connect('market_data')
      
      const pongMessage = new MessageEvent('message', {
        data: JSON.stringify({ type: 'pong', timestamp: Date.now() })
      })
      
      if (mockWebSocket.onmessage) {
        mockWebSocket.onmessage(pongMessage)
      }
      
      const status = wsManager.getConnectionStatus()
      expect(status.latency).toBeGreaterThanOrEqual(0)
    })
  })

  describe('错误处理', () => {
    test('应该正确处理连接错误', () => {
      const statusCallback = jest.fn()
      wsManager.onConnectionStatusChange(statusCallback)
      
      const errorEvent = new Event('error')
      if (mockWebSocket.onerror) {
        mockWebSocket.onerror(errorEvent)
      }
      
      expect(statusCallback).toHaveBeenCalledWith(
        expect.objectContaining({
          connected: false,
          error: expect.any(String)
        })
      )
    })

    test('应该支持手动断开连接', () => {
      wsManager.disconnect('market_data')
      
      expect(mockWebSocket.close).toHaveBeenCalled()
    })

    test('应该支持断开所有连接', () => {
      wsManager.disconnectAll()
      
      expect(mockWebSocket.close).toHaveBeenCalled()
    })
  })
})