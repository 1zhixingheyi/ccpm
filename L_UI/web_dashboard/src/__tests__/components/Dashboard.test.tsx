/**
 * Dashboard组件测试
 * 测试主仪表盘功能和数据显示
 */

import React from 'react'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { BrowserRouter } from 'react-router-dom'
import { Dashboard } from '../../pages/Dashboard'
import { apiService } from '../../services/api'

// 创建测试用的QueryClient
const createTestQueryClient = () => new QueryClient({
  defaultOptions: {
    queries: {
      retry: false,
      staleTime: 0,
      cacheTime: 0
    }
  }
})

// 测试包装器
const TestWrapper: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const queryClient = createTestQueryClient()
  
  return (
    <BrowserRouter>
      <QueryClientProvider client={queryClient}>
        {children}
      </QueryClientProvider>
    </BrowserRouter>
  )
}

// 模拟API服务
jest.mock('../../services/api')
const mockApiService = apiService as jest.Mocked<typeof apiService>

// 模拟WebSocket
jest.mock('../../hooks/useWebSocket', () => ({
  useDashboardData: () => ({
    marketData: {
      '000001.SZ': {
        symbol: '000001.SZ',
        name: '平安银行',
        last_price: 15.68,
        change: 0.25,
        change_percent: 0.0162
      }
    },
    orders: [],
    positions: [],
    signals: [],
    alerts: [],
    connectionStatus: { connected: true, latency: 50, reconnectCount: 0, error: null },
    isConnected: true,
    hasError: false,
    latency: 50
  })
}))

describe('Dashboard组件', () => {
  beforeEach(() => {
    jest.clearAllMocks()
    
    // 设置API模拟返回值
    mockApiService.getPortfolioSummary.mockResolvedValue({
      total_value: 1000000,
      total_pnl: 50000,
      total_pnl_ratio: 0.05,
      daily_pnl: 2000,
      daily_pnl_ratio: 0.002
    })
    
    mockApiService.getPositions.mockResolvedValue([
      {
        symbol: '000001.SZ',
        name: '平安银行',
        quantity: 1000,
        avg_cost: 15.00,
        current_price: 15.68,
        market_value: 15680,
        pnl: 680,
        pnl_ratio: 0.045
      }
    ])
    
    mockApiService.getAccountInfo.mockResolvedValue({
      account_id: '8886163456',
      cash_balance: 100000,
      total_assets: 1000000,
      available_margin: 500000
    })
  })

  test('应该正确渲染Dashboard页面', async () => {
    render(
      <TestWrapper>
        <Dashboard />
      </TestWrapper>
    )

    // 检查页面标题
    expect(screen.getByText('交易总览')).toBeInTheDocument()
    
    // 检查标签页
    expect(screen.getByText('概览')).toBeInTheDocument()
    expect(screen.getByText('持仓')).toBeInTheDocument()
    expect(screen.getByText('策略')).toBeInTheDocument()
    expect(screen.getByText('市场分析')).toBeInTheDocument()
  })

  test('应该显示正确的组合统计信息', async () => {
    render(
      <TestWrapper>
        <Dashboard />
      </TestWrapper>
    )

    // 等待数据加载
    await waitFor(() => {
      expect(screen.getByText('总资产')).toBeInTheDocument()
    })

    // 检查统计卡片
    expect(screen.getByText('总盈亏')).toBeInTheDocument()
    expect(screen.getByText('今日盈亏')).toBeInTheDocument()
    expect(screen.getByText('可用资金')).toBeInTheDocument()
  })

  test('应该正确处理标签页切换', async () => {
    render(
      <TestWrapper>
        <Dashboard />
      </TestWrapper>
    )

    // 点击持仓标签
    fireEvent.click(screen.getByText('持仓'))
    
    await waitFor(() => {
      expect(screen.getByText('持仓明细')).toBeInTheDocument()
    })

    // 点击策略标签
    fireEvent.click(screen.getByText('策略'))
    
    await waitFor(() => {
      expect(screen.getByText('策略信号')).toBeInTheDocument()
    })
  })

  test('应该正确显示市场数据', async () => {
    render(
      <TestWrapper>
        <Dashboard />
      </TestWrapper>
    )

    // 等待市场数据加载
    await waitFor(() => {
      expect(screen.getByText('平安银行')).toBeInTheDocument()
    })

    // 检查价格显示
    expect(screen.getByText('¥15.68')).toBeInTheDocument()
    expect(screen.getByText('+1.62%')).toBeInTheDocument()
  })

  test('应该正确处理WebSocket连接状态', () => {
    render(
      <TestWrapper>
        <Dashboard />
      </TestWrapper>
    )

    // 检查连接状态指示器
    const statusElements = screen.getAllByText(/连接/)
    expect(statusElements.length).toBeGreaterThan(0)
  })

  test('应该在数据加载时显示loading状态', () => {
    // 模拟API延迟
    mockApiService.getPortfolioSummary.mockImplementation(
      () => new Promise(resolve => setTimeout(() => resolve({}), 1000))
    )

    render(
      <TestWrapper>
        <Dashboard />
      </TestWrapper>
    )

    // 检查加载状态
    expect(screen.getByText(/加载中/)).toBeInTheDocument()
  })

  test('应该正确处理错误状态', async () => {
    // 模拟API错误
    mockApiService.getPortfolioSummary.mockRejectedValue(
      new Error('网络连接失败')
    )

    render(
      <TestWrapper>
        <Dashboard />
      </TestWrapper>
    )

    await waitFor(() => {
      expect(screen.getByText(/加载失败/)).toBeInTheDocument()
    })
  })

  test('应该支持数据刷新功能', async () => {
    render(
      <TestWrapper>
        <Dashboard />
      </TestWrapper>
    )

    // 查找并点击刷新按钮
    const refreshButton = screen.getByRole('button', { name: /刷新/ })
    fireEvent.click(refreshButton)

    // 验证API被重新调用
    expect(mockApiService.getPortfolioSummary).toHaveBeenCalledTimes(2)
  })
})