/**
 * 饼图组件
 * 用于展示持仓分布、行业分布、资产配置等占比数据
 * 支持环形图、玫瑰图等多种样式
 */

import React, { useMemo, useCallback } from 'react'
import { BaseChart } from './BaseChart'
import { ChartConfig } from '../../types'
import { DesignTokens } from '../../styles/design-tokens'

export interface PieData {
  name: string
  value: number
  category?: string
  color?: string
}

export interface PieChartProps {
  data: PieData[]
  title?: string
  height?: number
  loading?: boolean
  className?: string
  chartType?: 'pie' | 'doughnut' | 'rose' // 饼图样式
  showPercentage?: boolean
  showLegend?: boolean
  onItemClick?: (item: PieData) => void
  colors?: string[]
  centerText?: { title: string; subtitle?: string }
}

export const PieChart: React.FC<PieChartProps> = ({
  data,
  title,
  height = 300,
  loading = false,
  className = '',
  chartType = 'pie',
  showPercentage = true,
  showLegend = true,
  onItemClick,
  colors,
  centerText
}) => {

  // 处理饼图数据
  const processedData = useMemo(() => {
    if (!data || data.length === 0) return []

    const total = data.reduce((sum, item) => sum + item.value, 0)
    
    const defaultColors = [
      DesignTokens.colors.primary,
      DesignTokens.colors.success,
      DesignTokens.colors.warning,
      DesignTokens.colors.error,
      DesignTokens.colors.secondary,
      '#87d068', '#ff7875', '#ffc53d', '#40a9ff', '#b37feb'
    ]

    return data.map((item, index) => ({
      name: item.name,
      value: item.value,
      percentage: ((item.value / total) * 100).toFixed(1),
      itemStyle: {
        color: item.color || (colors && colors[index]) || defaultColors[index % defaultColors.length]
      },
      label: {
        show: showPercentage,
        formatter: chartType === 'doughnut' && centerText ? '{b}' : '{b}: {d}%',
        color: DesignTokens.colors.text.primary,
        fontSize: 12
      },
      labelLine: {
        show: chartType !== 'doughnut',
        length: 15,
        length2: 10,
        lineStyle: {
          color: DesignTokens.colors.border.base
        }
      },
      emphasis: {
        itemStyle: {
          shadowBlur: 10,
          shadowOffsetX: 0,
          shadowColor: 'rgba(0, 0, 0, 0.3)'
        },
        label: {
          show: true,
          fontSize: 14,
          fontWeight: 'bold'
        }
      },
      originalData: item // 保存原始数据
    }))
  }, [data, showPercentage, chartType, colors, centerText])

  // 构建图表配置
  const chartConfig: ChartConfig = useMemo(() => {
    const radius = chartType === 'doughnut' ? ['35%', '70%'] : '70%'
    const roseType = chartType === 'rose' ? 'radius' : undefined

    return {
      title: title ? {
        text: title,
        left: '20px',
        top: '20px',
        textStyle: {
          fontSize: 16,
          fontWeight: 600,
          color: DesignTokens.colors.text.primary
        }
      } : undefined,

      legend: showLegend ? {
        type: 'scroll',
        orient: 'vertical',
        right: '10px',
        top: 'middle',
        data: data.map(item => item.name),
        textStyle: {
          color: DesignTokens.colors.text.secondary
        },
        itemGap: 12,
        icon: 'circle',
        formatter: (name: string) => {
          const item = data.find(d => d.name === name)
          if (item && showPercentage) {
            const total = data.reduce((sum, d) => sum + d.value, 0)
            const percent = ((item.value / total) * 100).toFixed(1)
            return `${name} ${percent}%`
          }
          return name
        }
      } : undefined,

      series: [
        {
          name: title || '数据分布',
          type: 'pie',
          data: processedData,
          radius,
          roseType,
          center: ['40%', '50%'],
          animationType: 'scale',
          animationEasing: 'elasticOut',
          animationDelay: (idx: number) => Math.random() * 200,
          
          // 环形图中心文本
          ...(chartType === 'doughnut' && centerText ? {
            label: {
              show: false
            },
            labelLine: {
              show: false
            }
          } : {})
        }
      ],

      // 环形图中心文本配置
      ...(chartType === 'doughnut' && centerText ? {
        graphic: [
          {
            type: 'text',
            left: '40%',
            top: '45%',
            style: {
              text: centerText.title,
              textAlign: 'center',
              font: `${DesignTokens.typography.fontSize.lg} ${DesignTokens.typography.fontFamily.primary}`,
              fill: DesignTokens.colors.text.primary
            }
          },
          ...(centerText.subtitle ? [{
            type: 'text',
            left: '40%',
            top: '55%',
            style: {
              text: centerText.subtitle,
              textAlign: 'center',
              font: `${DesignTokens.typography.fontSize.sm} ${DesignTokens.typography.fontFamily.primary}`,
              fill: DesignTokens.colors.text.secondary
            }
          }] : [])
        ]
      } : {}),

      tooltip: {
        trigger: 'item',
        backgroundColor: 'rgba(0, 0, 0, 0.9)',
        borderColor: DesignTokens.colors.border.base,
        textStyle: {
          color: DesignTokens.colors.text.inverse
        },
        formatter: (params: any) => {
          const item = params.data?.originalData
          if (!item) return ''

          return `
            <div>
              <div style="font-weight: bold; margin-bottom: 4px;">${item.name}</div>
              <div>数值: ${item.value.toLocaleString()}</div>
              <div>占比: ${params.percent}%</div>
              ${item.category ? `<div>分类: ${item.category}</div>` : ''}
            </div>
          `
        }
      }
    }
  }, [data, title, chartType, showLegend, showPercentage, processedData, centerText])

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
    <div className={`pie-chart ${className}`}>
      <BaseChart
        data={processedData}
        config={chartConfig}
        loading={loading}
        height={height}
        onChartReady={handleChartReady}
        className={`pie-chart-canvas ${chartType}`}
      />
    </div>
  )
}

// 饼图工具函数
export const pieUtils = {
  // 生成随机颜色
  generateColors: (count: number): string[] => {
    const baseColors = [
      DesignTokens.colors.primary,
      DesignTokens.colors.success,
      DesignTokens.colors.warning,
      DesignTokens.colors.error,
      DesignTokens.colors.secondary
    ]
    
    const colors = [...baseColors]
    
    while (colors.length < count) {
      // 生成渐变色
      const hue = (colors.length * 137.508) % 360 // 黄金角度分布
      colors.push(`hsl(${hue}, 70%, 60%)`)
    }
    
    return colors.slice(0, count)
  },

  // 数据排序
  sortData: (data: PieData[], sortBy: 'value' | 'name' = 'value', order: 'asc' | 'desc' = 'desc'): PieData[] => {
    return [...data].sort((a, b) => {
      const aVal = sortBy === 'value' ? a.value : a.name
      const bVal = sortBy === 'value' ? b.value : b.name
      
      if (order === 'asc') {
        return aVal > bVal ? 1 : -1
      } else {
        return aVal < bVal ? 1 : -1
      }
    })
  },

  // 合并小数值项
  mergeSmallItems: (data: PieData[], threshold: number = 0.05): PieData[] => {
    const total = data.reduce((sum, item) => sum + item.value, 0)
    const minValue = total * threshold
    
    const mainItems = data.filter(item => item.value >= minValue)
    const smallItems = data.filter(item => item.value < minValue)
    
    if (smallItems.length > 0) {
      const otherValue = smallItems.reduce((sum, item) => sum + item.value, 0)
      mainItems.push({
        name: '其他',
        value: otherValue,
        category: 'other'
      })
    }
    
    return mainItems
  }
}