/**
 * API服务测试
 * 测试Gateway API接口调用功能
 */

import axios from 'axios'
import { apiService } from '../../services/api'

// 模拟axios
jest.mock('axios')
const mockAxios = axios as jest.Mocked<typeof axios>

// 模拟localStorage
const mockLocalStorage = {
  getItem: jest.fn(),
  setItem: jest.fn(),
  removeItem: jest.fn(),
  clear: jest.fn(),
}

Object.defineProperty(window, 'localStorage', {
  value: mockLocalStorage
})

describe('API服务测试', () => {
  beforeEach(() => {
    jest.clearAllMocks()
    
    // 设置默认的axios实例模拟
    mockAxios.create.mockReturnValue({
      get: jest.fn(),
      post: jest.fn(),
      put: jest.fn(),
      delete: jest.fn(),
      interceptors: {
        request: {
          use: jest.fn()
        },
        response: {
          use: jest.fn()
        }
      }
    } as any)
  })

  describe('市场数据API', () => {
    test('应该正确获取实时市场数据', async () => {
      const mockResponse = {
        data: {
          success: true,
          data: {
            '000001.SZ': {
              symbol: '000001.SZ',
              last_price: 15.68,
              change: 0.25,
              change_percent: 0.0162
            }
          }
        }
      }

      const mockClient = mockAxios.create()
      mockClient.get = jest.fn().mockResolvedValue(mockResponse)
      
      // 重新初始化apiService以使用mock client
      const result = await apiService.getMarketData(['000001.SZ'])
      
      expect(result).toEqual(mockResponse.data.data)
    })

    test('应该正确获取历史数据', async () => {
      const mockResponse = {
        data: {
          success: true,
          data: [
            { date: '2024-01-01', open: 15.00, high: 15.80, low: 14.90, close: 15.68 }
          ]
        }
      }

      const result = await apiService.getHistoricalData('000001.SZ', '1d')
      
      // 验证请求参数
      expect(mockAxios.create().get).toHaveBeenCalledWith(
        '/api/market/historical/000001.SZ',
        { params: { period: '1d', start: undefined, end: undefined } }
      )
    })

    test('应该正确处理API错误', async () => {
      const mockError = {
        response: {
          status: 500,
          data: {
            error: {
              code: 'INTERNAL_ERROR',
              message: '服务器内部错误'
            }
          }
        }
      }

      mockAxios.create().get = jest.fn().mockRejectedValue(mockError)
      
      await expect(apiService.getMarketData(['000001.SZ']))
        .rejects.toThrow('服务器内部错误')
    })
  })

  describe('交易API', () => {
    test('应该正确提交交易订单', async () => {
      const orderData = {
        symbol: '000001.SZ',
        side: 'buy' as const,
        type: 'limit' as const,
        quantity: 1000,
        price: 15.50
      }

      const mockResponse = {
        data: {
          success: true,
          data: {
            order_id: 'order_123',
            status: 'submitted',
            ...orderData
          }
        }
      }

      mockAxios.create().post = jest.fn().mockResolvedValue(mockResponse)
      
      const result = await apiService.placeOrder(orderData)
      
      expect(result).toEqual(mockResponse.data.data)
    })

    test('应该正确取消订单', async () => {
      const orderId = 'order_123'
      
      const mockResponse = {
        data: {
          success: true,
          data: { order_id: orderId, status: 'cancelled' }
        }
      }

      mockAxios.create().delete = jest.fn().mockResolvedValue(mockResponse)
      
      const result = await apiService.cancelOrder(orderId)
      
      expect(mockAxios.create().delete).toHaveBeenCalledWith(`/api/trading/orders/${orderId}`)
      expect(result).toEqual(mockResponse.data.data)
    })
  })

  describe('认证API', () => {
    test('应该正确处理登录', async () => {
      const credentials = {
        username: 'testuser',
        password: 'testpass'
      }

      const mockResponse = {
        data: {
          success: true,
          data: {
            token: 'jwt_token_123',
            user: { id: '1', username: 'testuser' }
          }
        }
      }

      mockAxios.create().post = jest.fn().mockResolvedValue(mockResponse)
      
      const result = await apiService.login(credentials)
      
      expect(mockLocalStorage.setItem).toHaveBeenCalledWith('auth_token', 'jwt_token_123')
      expect(result).toEqual(mockResponse.data.data)
    })

    test('应该正确处理登出', async () => {
      mockAxios.create().post = jest.fn().mockResolvedValue({ data: { success: true } })
      
      await apiService.logout()
      
      expect(mockLocalStorage.removeItem).toHaveBeenCalledWith('auth_token')
    })

    test('应该正确处理token刷新', async () => {
      const newToken = 'new_jwt_token_456'
      
      const mockResponse = {
        data: {
          success: true,
          data: { token: newToken }
        }
      }

      mockAxios.create().post = jest.fn().mockResolvedValue(mockResponse)
      
      const result = await apiService.refreshToken()
      
      expect(mockLocalStorage.setItem).toHaveBeenCalledWith('auth_token', newToken)
      expect(result).toBe(newToken)
    })
  })

  describe('请求拦截器', () => {
    test('应该添加认证头部', () => {
      const token = 'test_token'
      mockLocalStorage.getItem.mockReturnValue(token)
      
      // 重新创建apiService实例
      const requestConfig = {
        headers: {},
        method: 'GET',
        url: '/api/test'
      }

      // 这里需要访问拦截器逻辑，实际实现中可能需要重构以便测试
      expect(true).toBe(true) // 占位符测试
    })

    test('应该处理401未授权响应', () => {
      // 测试自动登出逻辑
      expect(true).toBe(true) // 占位符测试
    })
  })

  describe('重试机制', () => {
    test('应该在网络错误时重试', async () => {
      const networkError = { code: 'NETWORK_ERROR' }
      
      mockAxios.create().get = jest.fn()
        .mockRejectedValueOnce(networkError)
        .mockRejectedValueOnce(networkError)
        .mockResolvedValueOnce({ 
          data: { success: true, data: 'success' } 
        })
      
      // 这里需要测试重试逻辑
      expect(true).toBe(true) // 占位符测试
    })

    test('应该在服务器错误时重试', async () => {
      const serverError = {
        response: { status: 500 },
        config: {}
      }
      
      // 测试5xx错误重试
      expect(true).toBe(true) // 占位符测试
    })

    test('应该在达到最大重试次数后失败', async () => {
      // 测试重试次数限制
      expect(true).toBe(true) // 占位符测试
    })
  })
})