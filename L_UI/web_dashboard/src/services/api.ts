/**
 * Gateway API服务接口
 * 提供与后端Gateway层的HTTP通信能力
 */

import axios, { AxiosInstance, AxiosResponse, AxiosError } from 'axios'

// API配置
const API_CONFIG = {
  baseURL: process.env.REACT_APP_API_BASE_URL || 'http://localhost:8000',
  timeout: 10000,
  retryAttempts: 3,
  retryDelay: 1000
}

// 错误类型定义
export interface APIError {
  code: string
  message: string
  details?: any
  timestamp: string
}

// 通用响应类型
export interface APIResponse<T = any> {
  success: boolean
  data?: T
  error?: APIError
  timestamp: string
}

// 请求/响应拦截器配置
class APIService {
  private client: AxiosInstance
  private requestQueue = new Map<string, AbortController>()

  constructor() {
    this.client = axios.create(API_CONFIG)
    this.setupInterceptors()
  }

  private setupInterceptors() {
    // 请求拦截器
    this.client.interceptors.request.use(
      (config) => {
        // 添加认证token
        const token = localStorage.getItem('auth_token')
        if (token) {
          config.headers.Authorization = `Bearer ${token}`
        }

        // 添加请求ID用于追踪
        config.headers['X-Request-ID'] = this.generateRequestId()
        
        // 添加时间戳
        config.headers['X-Client-Time'] = new Date().toISOString()

        console.log(`[API] ${config.method?.toUpperCase()} ${config.url}`, {
          params: config.params,
          data: config.data
        })

        return config
      },
      (error) => {
        console.error('[API] Request Error:', error)
        return Promise.reject(error)
      }
    )

    // 响应拦截器
    this.client.interceptors.response.use(
      (response: AxiosResponse<APIResponse>) => {
        const duration = Date.now() - (response.config as any).startTime
        console.log(`[API] Response received in ${duration}ms:`, {
          url: response.config.url,
          status: response.status,
          data: response.data
        })

        return response
      },
      async (error: AxiosError<APIError>) => {
        const { config, response } = error

        if (config && response?.status === 401) {
          // Token过期，清除本地存储
          localStorage.removeItem('auth_token')
          window.location.href = '/login'
          return Promise.reject(error)
        }

        // 重试逻辑
        if (config && this.shouldRetry(error)) {
          return this.retryRequest(config)
        }

        console.error('[API] Response Error:', {
          url: config?.url,
          status: response?.status,
          message: response?.data?.message || error.message
        })

        return Promise.reject(error)
      }
    )
  }

  private generateRequestId(): string {
    return `req_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`
  }

  private shouldRetry(error: AxiosError): boolean {
    if (!error.config) return false
    
    const retryCount = (error.config as any).__retryCount || 0
    const isRetryableError = 
      error.code === 'NETWORK_ERROR' ||
      error.code === 'TIMEOUT' ||
      (error.response?.status && error.response.status >= 500)
    
    return retryCount < API_CONFIG.retryAttempts && isRetryableError
  }

  private async retryRequest(config: any): Promise<AxiosResponse> {
    const retryCount = config.__retryCount || 0
    const delay = API_CONFIG.retryDelay * Math.pow(2, retryCount)
    
    config.__retryCount = retryCount + 1
    
    await new Promise(resolve => setTimeout(resolve, delay))
    return this.client(config)
  }

  // 请求去重控制
  private async makeRequest<T>(
    requestKey: string,
    requestFn: () => Promise<AxiosResponse<APIResponse<T>>>
  ): Promise<T> {
    // 如果同样的请求正在进行中，等待结果
    if (this.requestQueue.has(requestKey)) {
      const controller = this.requestQueue.get(requestKey)!
      try {
        await new Promise((resolve, reject) => {
          controller.signal.addEventListener('abort', resolve)
          controller.signal.addEventListener('error', reject)
        })
      } catch (e) {
        // 请求被取消或出错
      }
    }

    const controller = new AbortController()
    this.requestQueue.set(requestKey, controller)

    try {
      const startTime = Date.now()
      const response = await requestFn()
      
      const result = response.data
      if (!result.success) {
        throw new Error(result.error?.message || 'API请求失败')
      }

      return result.data!
    } finally {
      this.requestQueue.delete(requestKey)
    }
  }

  // 市场数据API
  async getMarketData(symbols: string[]): Promise<any> {
    return this.makeRequest(`market_data_${symbols.join(',')}`, () =>
      this.client.get('/api/market/realtime', { params: { symbols: symbols.join(',') } })
    )
  }

  async getHistoricalData(symbol: string, period: string, start?: string, end?: string): Promise<any> {
    return this.makeRequest(`historical_${symbol}_${period}`, () =>
      this.client.get(`/api/market/historical/${symbol}`, { 
        params: { period, start, end } 
      })
    )
  }

  async getOrderBook(symbol: string, depth: number = 10): Promise<any> {
    return this.makeRequest(`orderbook_${symbol}_${depth}`, () =>
      this.client.get(`/api/market/orderbook/${symbol}`, { params: { depth } })
    )
  }

  // 交易订单API
  async placeOrder(order: {
    symbol: string
    side: 'buy' | 'sell'
    type: 'market' | 'limit'
    quantity: number
    price?: number
  }): Promise<any> {
    const requestKey = `order_${Date.now()}`
    return this.makeRequest(requestKey, () =>
      this.client.post('/api/trading/orders', order)
    )
  }

  async cancelOrder(orderId: string): Promise<any> {
    return this.makeRequest(`cancel_${orderId}`, () =>
      this.client.delete(`/api/trading/orders/${orderId}`)
    )
  }

  async getOrderHistory(params: {
    symbol?: string
    status?: string
    start_date?: string
    end_date?: string
    limit?: number
  } = {}): Promise<any> {
    return this.makeRequest(`order_history_${JSON.stringify(params)}`, () =>
      this.client.get('/api/trading/orders', { params })
    )
  }

  // 持仓管理API
  async getPositions(): Promise<any> {
    return this.makeRequest('positions', () =>
      this.client.get('/api/trading/positions')
    )
  }

  async getAccountInfo(): Promise<any> {
    return this.makeRequest('account', () =>
      this.client.get('/api/trading/account')
    )
  }

  async getPortfolioSummary(): Promise<any> {
    return this.makeRequest('portfolio', () =>
      this.client.get('/api/portfolio/summary')
    )
  }

  // 策略管理API
  async getStrategies(): Promise<any> {
    return this.makeRequest('strategies', () =>
      this.client.get('/api/strategies')
    )
  }

  async createStrategy(strategy: {
    name: string
    type: string
    parameters: Record<string, any>
    symbols: string[]
  }): Promise<any> {
    const requestKey = `create_strategy_${Date.now()}`
    return this.makeRequest(requestKey, () =>
      this.client.post('/api/strategies', strategy)
    )
  }

  async updateStrategy(id: string, updates: any): Promise<any> {
    return this.makeRequest(`update_strategy_${id}`, () =>
      this.client.put(`/api/strategies/${id}`, updates)
    )
  }

  async deleteStrategy(id: string): Promise<any> {
    return this.makeRequest(`delete_strategy_${id}`, () =>
      this.client.delete(`/api/strategies/${id}`)
    )
  }

  async getStrategyBacktest(id: string, params: {
    start_date: string
    end_date: string
    initial_capital: number
  }): Promise<any> {
    return this.makeRequest(`backtest_${id}`, () =>
      this.client.post(`/api/strategies/${id}/backtest`, params)
    )
  }

  // 风险管理API
  async getRiskMetrics(): Promise<any> {
    return this.makeRequest('risk_metrics', () =>
      this.client.get('/api/risk/metrics')
    )
  }

  async getRiskLimits(): Promise<any> {
    return this.makeRequest('risk_limits', () =>
      this.client.get('/api/risk/limits')
    )
  }

  async updateRiskLimits(limits: {
    max_position_size?: number
    max_daily_loss?: number
    max_drawdown?: number
  }): Promise<any> {
    return this.makeRequest('update_risk_limits', () =>
      this.client.put('/api/risk/limits', limits)
    )
  }

  // 数据查询API
  async getWatchlist(): Promise<any> {
    return this.makeRequest('watchlist', () =>
      this.client.get('/api/user/watchlist')
    )
  }

  async updateWatchlist(symbols: string[]): Promise<any> {
    return this.makeRequest('update_watchlist', () =>
      this.client.put('/api/user/watchlist', { symbols })
    )
  }

  async getMarketSentiment(): Promise<any> {
    return this.makeRequest('market_sentiment', () =>
      this.client.get('/api/analysis/sentiment')
    )
  }

  async getTechnicalAnalysis(symbol: string, indicators: string[]): Promise<any> {
    return this.makeRequest(`technical_${symbol}`, () =>
      this.client.get(`/api/analysis/technical/${symbol}`, { 
        params: { indicators: indicators.join(',') } 
      })
    )
  }

  // 系统状态API
  async getSystemStatus(): Promise<any> {
    return this.makeRequest('system_status', () =>
      this.client.get('/api/system/status')
    )
  }

  async getSystemHealth(): Promise<any> {
    return this.makeRequest('system_health', () =>
      this.client.get('/api/system/health')
    )
  }

  // 用户认证API
  async login(credentials: {
    username: string
    password: string
  }): Promise<{ token: string; user: any }> {
    const response = await this.client.post('/api/auth/login', credentials)
    const result = response.data
    
    if (result.success && result.data.token) {
      localStorage.setItem('auth_token', result.data.token)
    }
    
    return result.data
  }

  async logout(): Promise<void> {
    try {
      await this.client.post('/api/auth/logout')
    } finally {
      localStorage.removeItem('auth_token')
    }
  }

  async refreshToken(): Promise<string> {
    const response = await this.client.post('/api/auth/refresh')
    const result = response.data
    
    if (result.success && result.data.token) {
      localStorage.setItem('auth_token', result.data.token)
      return result.data.token
    }
    
    throw new Error('Token刷新失败')
  }
}

// 创建单例实例
export const apiService = new APIService()

// 导出类型
export type { APIError, APIResponse }