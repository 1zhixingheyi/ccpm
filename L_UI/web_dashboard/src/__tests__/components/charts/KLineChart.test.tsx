/**
 * K线图表组件测试
 * 测试专业金融图表功能
 */

import React from 'react'
import { render, screen, waitFor } from '@testing-library/react'
import { KLineChart } from '../../../components/charts/KLineChart'

// 模拟ECharts
const mockChart = {
  setOption: jest.fn(),
  resize: jest.fn(),
  dispose: jest.fn(),
  on: jest.fn(),
  off: jest.fn()
}

jest.mock('echarts', () => ({
  init: jest.fn(() => mockChart),
  dispose: jest.fn()
}))

describe('K线图表组件', () => {
  const mockData = [
    {
      timestamp: '2024-01-01T09:30:00Z',
      open: 15.00,
      high: 15.80,
      low: 14.90,
      close: 15.68,
      volume: 1000000
    },
    {
      timestamp: '2024-01-01T09:31:00Z', 
      open: 15.68,
      high: 15.90,
      low: 15.50,
      close: 15.75,
      volume: 1200000
    }
  ]

  const defaultConfig = {
    title: '测试K线图',
    indicators: ['MA5', 'MA20'],
    theme: 'light' as const
  }

  beforeEach(() => {
    jest.clearAllMocks()
  })

  test('应该正确渲染K线图表', () => {
    render(
      <KLineChart 
        data={mockData} 
        config={defaultConfig}
        height={400}
      />
    )

    // 检查图表容器
    const chartContainer = screen.getByTestId('kline-chart-container')
    expect(chartContainer).toBeInTheDocument()
    expect(chartContainer).toHaveStyle('height: 400px')
  })

  test('应该在数据为空时显示空状态', () => {
    render(
      <KLineChart 
        data={[]} 
        config={defaultConfig}
      />
    )

    expect(screen.getByText('暂无数据')).toBeInTheDocument()
  })

  test('应该在加载时显示loading状态', () => {
    render(
      <KLineChart 
        data={mockData} 
        config={defaultConfig}
        loading={true}
      />
    )

    expect(screen.getByText('图表加载中...')).toBeInTheDocument()
  })

  test('应该正确处理错误状态', () => {
    const errorMessage = '数据加载失败'
    
    render(
      <KLineChart 
        data={mockData} 
        config={defaultConfig}
        error={errorMessage}
      />
    )

    expect(screen.getByText(errorMessage)).toBeInTheDocument()
  })

  test('应该支持实时数据更新', async () => {
    const { rerender } = render(
      <KLineChart 
        data={mockData} 
        config={defaultConfig}
        realtime={true}
        realtimeInterval={1000}
      />
    )

    // 更新数据
    const newData = [
      ...mockData,
      {
        timestamp: '2024-01-01T09:32:00Z',
        open: 15.75,
        high: 15.85,
        low: 15.70,
        close: 15.80,
        volume: 800000
      }
    ]

    rerender(
      <KLineChart 
        data={newData} 
        config={defaultConfig}
        realtime={true}
        realtimeInterval={1000}
      />
    )

    // 验证图表更新
    await waitFor(() => {
      expect(mockChart.setOption).toHaveBeenCalledTimes(2)
    })
  })

  test('应该正确配置技术指标', () => {
    const configWithIndicators = {
      ...defaultConfig,
      indicators: ['MA5', 'MA20', 'BOLL', 'RSI', 'MACD']
    }

    render(
      <KLineChart 
        data={mockData} 
        config={configWithIndicators}
      />
    )

    // 验证图表选项包含技术指标配置
    expect(mockChart.setOption).toHaveBeenCalledWith(
      expect.objectContaining({
        series: expect.arrayContaining([
          expect.objectContaining({ name: 'K线' }),
          expect.objectContaining({ name: 'MA5' }),
          expect.objectContaining({ name: 'MA20' })
        ])
      })
    )
  })

  test('应该支持中国股市颜色约定', () => {
    render(
      <KLineChart 
        data={mockData} 
        config={defaultConfig}
      />
    )

    // 验证使用了中国股市颜色(红涨绿跌)
    expect(mockChart.setOption).toHaveBeenCalledWith(
      expect.objectContaining({
        series: expect.arrayContaining([
          expect.objectContaining({
            itemStyle: expect.objectContaining({
              color: '#f5222d',      // 阳线红色
              color0: '#52c41a',     // 阴线绿色
              borderColor: '#f5222d', // 阳线边框红色
              borderColor0: '#52c41a' // 阴线边框绿色
            })
          })
        ])
      })
    )
  })

  test('应该在组件卸载时清理资源', () => {
    const { unmount } = render(
      <KLineChart 
        data={mockData} 
        config={defaultConfig}
      />
    )

    unmount()

    expect(mockChart.dispose).toHaveBeenCalled()
  })

  test('应该支持主题切换', () => {
    const darkConfig = { ...defaultConfig, theme: 'dark' as const }
    
    render(
      <KLineChart 
        data={mockData} 
        config={darkConfig}
      />
    )

    // 验证深色主题配置
    expect(mockChart.setOption).toHaveBeenCalledWith(
      expect.objectContaining({
        backgroundColor: '#1f1f1f'
      })
    )
  })

  test('应该正确处理窗口大小变化', async () => {
    render(
      <KLineChart 
        data={mockData} 
        config={defaultConfig}
      />
    )

    // 模拟窗口大小变化
    window.dispatchEvent(new Event('resize'))

    await waitFor(() => {
      expect(mockChart.resize).toHaveBeenCalled()
    })
  })

  test('应该支持自定义高度', () => {
    const customHeight = 600

    render(
      <KLineChart 
        data={mockData} 
        config={defaultConfig}
        height={customHeight}
      />
    )

    const chartContainer = screen.getByTestId('kline-chart-container')
    expect(chartContainer).toHaveStyle(`height: ${customHeight}px`)
  })
})