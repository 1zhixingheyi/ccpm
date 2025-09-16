/**
 * 基础图表组件
 * 为所有图表组件提供统一的基础功能和接口
 * 支持实时数据更新、主题切换、响应式布局
 */

import React, { useRef, useEffect, useState, useCallback } from 'react'
import * as echarts from 'echarts'
import { Spin } from 'antd'
import { ChartConfig } from '../../types'
import { DesignTokens } from '../../styles/design-tokens'

export interface BaseChartProps {
  data: any
  config: ChartConfig
  loading?: boolean
  error?: string
  height?: number
  width?: number
  className?: string
  style?: React.CSSProperties
  onChartReady?: (chart: echarts.ECharts) => void
  onDataUpdate?: (data: any) => void
  realtime?: boolean
  realtimeInterval?: number // 实时数据更新间隔(ms)
}

export const BaseChart: React.FC<BaseChartProps> = ({
  data,
  config,
  loading = false,
  error,
  height = 400,
  width,
  className = '',
  style,
  onChartReady,
  onDataUpdate,
  realtime = false,
  realtimeInterval = 1000
}) => {
  const chartRef = useRef<HTMLDivElement>(null)
  const chartInstance = useRef<echarts.ECharts | null>(null)
  const [isInitialized, setIsInitialized] = useState(false)

  // 初始化图表
  const initChart = useCallback(() => {
    if (!chartRef.current || chartInstance.current) return

    try {
      const chart = echarts.init(chartRef.current, getChartTheme())
      chartInstance.current = chart
      setIsInitialized(true)

      // 触发图表就绪回调
      onChartReady?.(chart)

      // 响应式处理
      const handleResize = () => {
        chart.resize()
      }
      
      window.addEventListener('resize', handleResize)
      
      return () => {
        window.removeEventListener('resize', handleResize)
      }
    } catch (err) {
      console.error('初始化图表失败:', err)
    }
  }, [onChartReady])

  // 获取图表主题
  const getChartTheme = () => {
    return {
      color: [
        DesignTokens.colors.primary,
        DesignTokens.colors.secondary,
        DesignTokens.colors.up,
        DesignTokens.colors.down,
        DesignTokens.colors.warning,
        DesignTokens.colors.success
      ],
      backgroundColor: DesignTokens.colors.background.primary,
      textStyle: {
        fontFamily: DesignTokens.typography.fontFamily.primary,
        color: DesignTokens.colors.text.primary
      },
      grid: {
        borderColor: DesignTokens.colors.border.light,
        backgroundColor: 'transparent'
      }
    }
  }

  // 构建ECharts选项
  const buildChartOption = useCallback(() => {
    const baseOption = {
      ...config,
      backgroundColor: DesignTokens.colors.background.primary,
      textStyle: {
        fontFamily: DesignTokens.typography.fontFamily.primary,
        color: DesignTokens.colors.text.primary
      },
      grid: {
        left: '10%',
        right: '10%',
        bottom: '15%',
        top: '15%',
        containLabel: true,
        ...config.grid
      },
      toolbox: {
        feature: {
          dataZoom: { show: true, title: { zoom: '区域缩放', back: '区域缩放还原' }},
          restore: { show: true, title: '还原' },
          saveAsImage: { show: true, title: '保存为图片' }
        },
        right: '20px',
        top: '20px',
        ...config.toolbox
      },
      tooltip: {
        trigger: 'axis',
        backgroundColor: 'rgba(0, 0, 0, 0.8)',
        borderColor: DesignTokens.colors.border.base,
        textStyle: {
          color: DesignTokens.colors.text.inverse
        }
      }
    }

    return baseOption
  }, [config])

  // 更新图表数据
  const updateChart = useCallback(() => {
    if (!chartInstance.current || !data) return

    try {
      const option = buildChartOption()
      chartInstance.current.setOption(option, true)
      
      // 触发数据更新回调
      onDataUpdate?.(data)
    } catch (err) {
      console.error('更新图表失败:', err)
    }
  }, [data, buildChartOption, onDataUpdate])

  // 初始化图表
  useEffect(() => {
    const cleanup = initChart()
    return cleanup
  }, [initChart])

  // 更新图表数据
  useEffect(() => {
    if (isInitialized && data) {
      updateChart()
    }
  }, [isInitialized, data, updateChart])

  // 实时数据更新
  useEffect(() => {
    if (!realtime || !isInitialized) return

    const interval = setInterval(() => {
      updateChart()
    }, realtimeInterval)

    return () => clearInterval(interval)
  }, [realtime, realtimeInterval, isInitialized, updateChart])

  // 清理图表实例
  useEffect(() => {
    return () => {
      if (chartInstance.current) {
        chartInstance.current.dispose()
        chartInstance.current = null
      }
    }
  }, [])

  // 错误处理
  if (error) {
    return (
      <div className={`chart-container chart-error ${className}`} style={style}>
        <div className="error-message">
          <span>图表加载失败: {error}</span>
        </div>
      </div>
    )
  }

  return (
    <div className={`chart-container ${className}`} style={style}>
      {loading && (
        <div className="chart-loading">
          <Spin size="large" tip="加载中..." />
        </div>
      )}
      <div
        ref={chartRef}
        style={{
          width: width || '100%',
          height: `${height}px`,
          visibility: loading ? 'hidden' : 'visible'
        }}
      />
    </div>
  )
}

// 图表工具函数
export const chartUtils = {
  // 格式化数字显示
  formatNumber: (value: number, decimals: number = 2): string => {
    if (value >= 1e8) {
      return `${(value / 1e8).toFixed(decimals)}亿`
    } else if (value >= 1e4) {
      return `${(value / 1e4).toFixed(decimals)}万`
    }
    return value.toFixed(decimals)
  },

  // 格式化百分比
  formatPercent: (value: number, decimals: number = 2): string => {
    return `${(value * 100).toFixed(decimals)}%`
  },

  // 获取涨跌颜色
  getChangeColor: (change: number): string => {
    if (change > 0) return DesignTokens.colors.up
    if (change < 0) return DesignTokens.colors.down
    return DesignTokens.colors.neutral
  },

  // 格式化时间
  formatTime: (timestamp: string, format: 'HH:mm' | 'MM-DD' | 'YYYY-MM-DD' = 'HH:mm'): string => {
    const date = new Date(timestamp)
    
    switch (format) {
      case 'HH:mm':
        return date.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
      case 'MM-DD':
        return date.toLocaleDateString('zh-CN', { month: '2-digit', day: '2-digit' })
      case 'YYYY-MM-DD':
        return date.toLocaleDateString('zh-CN')
      default:
        return date.toLocaleString('zh-CN')
    }
  },

  // 生成渐变色配置
  createGradient: (startColor: string, endColor: string) => ({
    type: 'linear',
    x: 0, y: 0, x2: 0, y2: 1,
    colorStops: [
      { offset: 0, color: startColor },
      { offset: 1, color: endColor }
    ]
  })
}