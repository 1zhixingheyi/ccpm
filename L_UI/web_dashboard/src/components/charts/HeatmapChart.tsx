/**
 * 热力图组件
 * 用于展示市场板块涨跌分布、个股热力图、风险热力图等
 * 支持自定义色彩映射和交互功能
 */

import React, { useMemo, useCallback } from 'react'
import { BaseChart } from './BaseChart'
import { ChartConfig } from '../../types'
import { DesignTokens } from '../../styles/design-tokens'

export interface HeatmapData {
  name: string          // 显示名称
  value: number        // 数值
  change?: number      // 涨跌幅
  category?: string    // 分类
  symbol?: string      // 股票代码
  size?: number       // 相对大小 (市值等)
}

export interface HeatmapChartProps {
  data: HeatmapData[]
  title?: string
  height?: number
  loading?: boolean
  className?: string
  colorMapping?: 'change' | 'value' | 'custom'
  onItemClick?: (item: HeatmapData) => void
  showLabels?: boolean
  minSize?: number
  maxSize?: number
}

export const HeatmapChart: React.FC<HeatmapChartProps> = ({
  data,
  title = '市场热力图',
  height = 400,
  loading = false,
  className = '',
  colorMapping = 'change',
  onItemClick,
  showLabels = true,
  minSize = 10,
  maxSize = 100
}) => {

  // 处理热力图数据
  const processedData = useMemo(() => {
    if (!data || data.length === 0) return []

    // 计算每个项目的大小和颜色
    const maxValue = Math.max(...data.map(item => Math.abs(item.value)))
    const maxChange = Math.max(...data.map(item => Math.abs(item.change || 0)))
    
    return data.map((item, index) => {
      // 计算相对大小
      const size = item.size 
        ? Math.max(minSize, (item.size / Math.max(...data.map(d => d.size || 1))) * maxSize)
        : minSize + ((Math.abs(item.value) / maxValue) * (maxSize - minSize))

      // 计算颜色
      let color: string
      switch (colorMapping) {
        case 'change':
          const changeIntensity = Math.abs(item.change || 0) / maxChange
          if ((item.change || 0) > 0) {
            color = `rgba(245, 34, 45, ${0.3 + changeIntensity * 0.7})` // 红色渐变
          } else if ((item.change || 0) < 0) {
            color = `rgba(82, 196, 26, ${0.3 + changeIntensity * 0.7})` // 绿色渐变
          } else {
            color = DesignTokens.colors.neutral
          }
          break
        case 'value':
          const valueIntensity = Math.abs(item.value) / maxValue
          color = `rgba(24, 144, 255, ${0.3 + valueIntensity * 0.7})` // 蓝色渐变
          break
        default:
          color = DesignTokens.colors.primary
      }

      return {
        name: item.name,
        value: [index % 10, Math.floor(index / 10), item.value], // x, y, value
        symbolSize: size,
        itemStyle: { color },
        label: {
          show: showLabels && size > 30, // 只在足够大的块上显示标签
          formatter: `{b}\n${item.value.toFixed(2)}`,
          color: size > 50 ? '#fff' : DesignTokens.colors.text.primary
        },
        originalData: item // 保存原始数据用于点击事件
      }
    })
  }, [data, colorMapping, minSize, maxSize, showLabels])

  // 构建图表配置
  const chartConfig: ChartConfig = useMemo(() => ({
    title: {
      text: title,
      left: '20px',
      top: '20px',
      textStyle: {
        fontSize: 16,
        fontWeight: 600,
        color: DesignTokens.colors.text.primary
      }
    },
    
    grid: {
      left: '5%',
      right: '5%',
      top: '15%',
      bottom: '10%'
    },

    xAxis: {
      type: 'value',
      splitLine: { show: false },
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: { show: false }
    },

    yAxis: {
      type: 'value',
      splitLine: { show: false },
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: { show: false }
    },

    visualMap: colorMapping === 'change' ? {
      min: -10,
      max: 10,
      calculable: true,
      orient: 'horizontal',
      left: 'center',
      bottom: '5%',
      inRange: {
        color: [
          DesignTokens.colors.down,   // 绿色 (跌)
          DesignTokens.colors.neutral, // 中性
          DesignTokens.colors.up      // 红色 (涨)
        ]
      },
      text: ['涨', '跌'],
      textStyle: {
        color: DesignTokens.colors.text.secondary
      }
    } : undefined,

    series: [
      {
        name: title,
        type: 'scatter',
        data: processedData,
        emphasis: {
          focus: 'self',
          itemStyle: {
            borderColor: DesignTokens.colors.primary,
            borderWidth: 2
          }
        }
      }
    ],

    tooltip: {
      backgroundColor: 'rgba(0, 0, 0, 0.9)',
      borderColor: DesignTokens.colors.border.base,
      textStyle: {
        color: DesignTokens.colors.text.inverse
      },
      formatter: (params: any) => {
        const item = params.data?.originalData
        if (!item) return ''

        const changeText = item.change !== undefined 
          ? `<div style="color: ${item.change >= 0 ? DesignTokens.colors.up : DesignTokens.colors.down}">
               涨跌幅: ${item.change >= 0 ? '+' : ''}${item.change.toFixed(2)}%
             </div>`
          : ''

        return `
          <div>
            <div style="font-weight: bold; margin-bottom: 4px;">${item.name}</div>
            ${item.symbol ? `<div>代码: ${item.symbol}</div>` : ''}
            <div>数值: ${item.value.toFixed(2)}</div>
            ${changeText}
            ${item.category ? `<div>板块: ${item.category}</div>` : ''}
          </div>
        `
      }
    }
  }), [processedData, title, colorMapping])

  // 处理图表点击事件
  const handleChartReady = useCallback((chart: echarts.ECharts) => {
    chart.on('click', (params: any) => {
      const item = params.data?.originalData
      if (item && onItemClick) {
        onItemClick(item)
      }
    })
  }, [onItemClick])

  return (
    <div className={`heatmap-chart ${className}`}>
      <BaseChart
        data={processedData}
        config={chartConfig}
        loading={loading}
        height={height}
        onChartReady={handleChartReady}
        className="heatmap-canvas"
      />
      
      {/* 图例说明 */}
      <div className="heatmap-legend">
        <div className="legend-item">
          <span className="legend-color" style={{ backgroundColor: DesignTokens.colors.up }}></span>
          <span>上涨</span>
        </div>
        <div className="legend-item">
          <span className="legend-color" style={{ backgroundColor: DesignTokens.colors.neutral }}></span>
          <span>平盘</span>
        </div>
        <div className="legend-item">
          <span className="legend-color" style={{ backgroundColor: DesignTokens.colors.down }}></span>
          <span>下跌</span>
        </div>
        <div className="legend-note">
          气泡大小代表{colorMapping === 'change' ? '市值' : '交易活跃度'}
        </div>
      </div>
    </div>
  )
}

// 预设的热力图数据转换工具
export const heatmapUtils = {
  // 将股票列表转换为热力图数据
  stocksToHeatmap: (stocks: Array<{
    symbol: string
    name: string
    price: number
    change: number
    changePercent: number
    volume: number
    marketValue?: number
  }>): HeatmapData[] => {
    return stocks.map(stock => ({
      name: stock.name,
      symbol: stock.symbol,
      value: stock.price,
      change: stock.changePercent,
      size: stock.marketValue || stock.volume,
      category: stock.symbol.endsWith('.SZ') ? '深交所' : '上交所'
    }))
  },

  // 将板块数据转换为热力图数据
  sectorsToHeatmap: (sectors: Array<{
    name: string
    change: number
    volume: number
    stockCount: number
  }>): HeatmapData[] => {
    return sectors.map(sector => ({
      name: sector.name,
      value: sector.stockCount,
      change: sector.change,
      size: sector.volume,
      category: '板块'
    }))
  },

  // 将风险数据转换为热力图数据
  riskToHeatmap: (riskData: Array<{
    asset: string
    riskLevel: number
    correlation: number
    volatility: number
  }>): HeatmapData[] => {
    return riskData.map(risk => ({
      name: risk.asset,
      value: risk.riskLevel,
      change: risk.correlation * 100, // 相关性转换为百分比
      size: risk.volatility * 1000,   // 波动率放大显示
      category: '风险'
    }))
  }
}