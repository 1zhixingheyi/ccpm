/**
 * 技术指标图表组件
 * 专门展示各种技术指标的独立图表组件
 * 支持RSI、MACD、KDJ、布林线等常用指标
 */

import React, { useMemo } from 'react'
import { BaseChart } from './BaseChart'
import { CandleData, TechnicalIndicator, ChartConfig } from '../../types'
import { DesignTokens } from '../../styles/design-tokens'
import { klineUtils } from './KLineChart'

export interface TechnicalChartProps {
  symbol: string
  data: CandleData[]
  indicatorType: 'RSI' | 'MACD' | 'KDJ' | 'BOLL' | 'VOL'
  height?: number
  loading?: boolean
  className?: string
}

export const TechnicalChart: React.FC<TechnicalChartProps> = ({
  symbol,
  data,
  indicatorType,
  height = 200,
  loading = false,
  className = ''
}) => {
  
  // 根据指标类型构建图表配置
  const chartConfig: ChartConfig = useMemo(() => {
    if (!data || data.length === 0) return {}

    const timeData = data.map(item => item.timestamp)
    
    switch (indicatorType) {
      case 'RSI':
        return buildRSIChart(data, timeData)
      case 'MACD':
        return buildMACDChart(data, timeData)
      case 'KDJ':
        return buildKDJChart(data, timeData)
      case 'BOLL':
        return buildBOLLChart(data, timeData)
      case 'VOL':
        return buildVolumeChart(data, timeData)
      default:
        return {}
    }
  }, [data, indicatorType])

  return (
    <div className={`technical-chart ${className}`}>
      <div className="chart-header">
        <h4 className="indicator-title">{getIndicatorName(indicatorType)}</h4>
        <div className="chart-legend">
          {getIndicatorLegend(indicatorType)}
        </div>
      </div>
      
      <BaseChart
        data={data}
        config={chartConfig}
        loading={loading}
        height={height}
        className={`${indicatorType.toLowerCase()}-chart`}
        realtime={true}
        realtimeInterval={5000}
      />
    </div>
  )
}

// 构建RSI图表配置
function buildRSIChart(data: CandleData[], timeData: string[]): ChartConfig {
  const rsiData = klineUtils.calculateRSI(data, 14)
  
  return {
    grid: {
      left: '8%',
      right: '8%',
      top: '20%',
      bottom: '15%'
    },
    xAxis: {
      type: 'category',
      data: timeData,
      axisLabel: {
        color: DesignTokens.colors.text.secondary
      },
      axisLine: {
        lineStyle: { color: DesignTokens.colors.border.base }
      }
    },
    yAxis: {
      type: 'value',
      min: 0,
      max: 100,
      splitLine: {
        lineStyle: {
          color: DesignTokens.colors.border.light,
          type: 'dashed'
        }
      },
      axisLabel: {
        color: DesignTokens.colors.text.secondary
      }
    },
    series: [
      {
        name: 'RSI',
        type: 'line',
        data: rsiData,
        smooth: true,
        lineStyle: {
          color: DesignTokens.colors.primary,
          width: 2
        },
        areaStyle: {
          color: {
            type: 'linear',
            x: 0, y: 0, x2: 0, y2: 1,
            colorStops: [
              { offset: 0, color: DesignTokens.colors.primary + '40' },
              { offset: 1, color: DesignTokens.colors.primary + '10' }
            ]
          }
        }
      }
    ],
    // RSI超买超卖线
    markLine: {
      silent: true,
      symbol: 'none',
      data: [
        {
          yAxis: 70,
          lineStyle: {
            color: DesignTokens.colors.error,
            type: 'dashed'
          },
          label: {
            position: 'end',
            formatter: '超买线 70'
          }
        },
        {
          yAxis: 30,
          lineStyle: {
            color: DesignTokens.colors.success,
            type: 'dashed'
          },
          label: {
            position: 'end',
            formatter: '超卖线 30'
          }
        }
      ]
    }
  }
}

// 构建MACD图表配置
function buildMACDChart(data: CandleData[], timeData: string[]): ChartConfig {
  const { diff, dea, histogram } = klineUtils.calculateMACD(data)
  
  return {
    grid: {
      left: '8%',
      right: '8%',
      top: '20%',
      bottom: '15%'
    },
    xAxis: {
      type: 'category',
      data: timeData,
      axisLabel: {
        color: DesignTokens.colors.text.secondary
      }
    },
    yAxis: {
      type: 'value',
      splitLine: {
        lineStyle: {
          color: DesignTokens.colors.border.light,
          type: 'dashed'
        }
      },
      axisLabel: {
        color: DesignTokens.colors.text.secondary
      }
    },
    series: [
      {
        name: 'DIFF',
        type: 'line',
        data: diff,
        smooth: true,
        lineStyle: {
          color: DesignTokens.colors.primary,
          width: 1
        }
      },
      {
        name: 'DEA',
        type: 'line',
        data: dea,
        smooth: true,
        lineStyle: {
          color: DesignTokens.colors.warning,
          width: 1
        }
      },
      {
        name: 'HISTOGRAM',
        type: 'bar',
        data: histogram.map((value, index) => ({
          value,
          itemStyle: {
            color: value > 0 ? DesignTokens.colors.up : DesignTokens.colors.down
          }
        })),
        barMaxWidth: '60%'
      }
    ]
  }
}

// 构建KDJ图表配置
function buildKDJChart(data: CandleData[], timeData: string[]): ChartConfig {
  // 简化的KDJ计算
  const period = 9
  const k = []
  const d = []
  const j = []
  
  for (let i = 0; i < data.length; i++) {
    if (i < period - 1) {
      k.push(null)
      d.push(null)
      j.push(null)
    } else {
      // 简化计算，实际项目中需要更精确的算法
      const recentData = data.slice(i - period + 1, i + 1)
      const high = Math.max(...recentData.map(d => d.high))
      const low = Math.min(...recentData.map(d => d.low))
      const close = data[i].close
      
      const rsv = ((close - low) / (high - low)) * 100
      const kValue = i === period - 1 ? rsv : (k[i - 1] || 50) * 2/3 + rsv * 1/3
      const dValue = i === period - 1 ? kValue : (d[i - 1] || 50) * 2/3 + kValue * 1/3
      const jValue = 3 * kValue - 2 * dValue
      
      k.push(kValue)
      d.push(dValue)
      j.push(jValue)
    }
  }
  
  return {
    grid: {
      left: '8%',
      right: '8%',
      top: '20%',
      bottom: '15%'
    },
    xAxis: {
      type: 'category',
      data: timeData,
      axisLabel: {
        color: DesignTokens.colors.text.secondary
      }
    },
    yAxis: {
      type: 'value',
      min: 0,
      max: 100,
      splitLine: {
        lineStyle: {
          color: DesignTokens.colors.border.light,
          type: 'dashed'
        }
      }
    },
    series: [
      {
        name: 'K',
        type: 'line',
        data: k,
        smooth: true,
        lineStyle: { color: DesignTokens.colors.primary }
      },
      {
        name: 'D',
        type: 'line',
        data: d,
        smooth: true,
        lineStyle: { color: DesignTokens.colors.warning }
      },
      {
        name: 'J',
        type: 'line',
        data: j,
        smooth: true,
        lineStyle: { color: DesignTokens.colors.secondary }
      }
    ]
  }
}

// 构建布林线图表配置
function buildBOLLChart(data: CandleData[], timeData: string[]): ChartConfig {
  const { ma, upper, lower } = klineUtils.calculateBOLL(data, 20, 2)
  const closeData = data.map(item => item.close)
  
  return {
    grid: {
      left: '8%',
      right: '8%',
      top: '20%',
      bottom: '15%'
    },
    xAxis: {
      type: 'category',
      data: timeData,
      axisLabel: {
        color: DesignTokens.colors.text.secondary
      }
    },
    yAxis: {
      type: 'value',
      scale: true,
      splitLine: {
        lineStyle: {
          color: DesignTokens.colors.border.light,
          type: 'dashed'
        }
      }
    },
    series: [
      {
        name: '收盘价',
        type: 'line',
        data: closeData,
        smooth: true,
        lineStyle: { color: DesignTokens.colors.text.primary, width: 1 }
      },
      {
        name: 'BOLL上轨',
        type: 'line',
        data: upper,
        smooth: true,
        lineStyle: { color: DesignTokens.colors.up, width: 1, type: 'dashed' }
      },
      {
        name: 'BOLL中轨',
        type: 'line',
        data: ma,
        smooth: true,
        lineStyle: { color: DesignTokens.colors.primary, width: 2 }
      },
      {
        name: 'BOLL下轨',
        type: 'line',
        data: lower,
        smooth: true,
        lineStyle: { color: DesignTokens.colors.down, width: 1, type: 'dashed' }
      }
    ]
  }
}

// 构建成交量图表配置
function buildVolumeChart(data: CandleData[], timeData: string[]): ChartConfig {
  const volumeData = data.map((item, index) => {
    const prevClose = index > 0 ? data[index - 1].close : item.open
    return {
      value: item.volume,
      itemStyle: {
        color: item.close >= prevClose 
          ? DesignTokens.colors.up 
          : DesignTokens.colors.down
      }
    }
  })

  return {
    grid: {
      left: '8%',
      right: '8%',
      top: '20%',
      bottom: '15%'
    },
    xAxis: {
      type: 'category',
      data: timeData,
      axisLabel: {
        color: DesignTokens.colors.text.secondary
      }
    },
    yAxis: {
      type: 'value',
      axisLabel: {
        formatter: (value: number) => {
          if (value >= 1e8) return `${(value / 1e8).toFixed(1)}亿`
          if (value >= 1e4) return `${(value / 1e4).toFixed(1)}万`
          return value.toString()
        },
        color: DesignTokens.colors.text.secondary
      },
      splitLine: {
        lineStyle: {
          color: DesignTokens.colors.border.light,
          type: 'dashed'
        }
      }
    },
    series: [
      {
        name: '成交量',
        type: 'bar',
        data: volumeData,
        barMaxWidth: '80%'
      }
    ]
  }
}

// 获取指标中文名称
function getIndicatorName(type: string): string {
  const names = {
    'RSI': '相对强弱指标',
    'MACD': '指数平滑移动平均线',
    'KDJ': '随机指标',
    'BOLL': '布林线',
    'VOL': '成交量'
  }
  return names[type] || type
}

// 获取指标图例
function getIndicatorLegend(type: string): React.ReactNode {
  switch (type) {
    case 'RSI':
      return (
        <div className="indicator-legend">
          <span style={{ color: DesignTokens.colors.primary }}>RSI(14)</span>
          <span className="legend-note">超买{'>'}70, 超卖{'<'}30</span>
        </div>
      )
    case 'MACD':
      return (
        <div className="indicator-legend">
          <span style={{ color: DesignTokens.colors.primary }}>DIFF</span>
          <span style={{ color: DesignTokens.colors.warning }}>DEA</span>
          <span style={{ color: DesignTokens.colors.secondary }}>HISTOGRAM</span>
        </div>
      )
    case 'KDJ':
      return (
        <div className="indicator-legend">
          <span style={{ color: DesignTokens.colors.primary }}>K</span>
          <span style={{ color: DesignTokens.colors.warning }}>D</span>
          <span style={{ color: DesignTokens.colors.secondary }}>J</span>
        </div>
      )
    case 'BOLL':
      return (
        <div className="indicator-legend">
          <span style={{ color: DesignTokens.colors.up }}>上轨</span>
          <span style={{ color: DesignTokens.colors.primary }}>中轨</span>
          <span style={{ color: DesignTokens.colors.down }}>下轨</span>
        </div>
      )
    case 'VOL':
      return (
        <div className="indicator-legend">
          <span style={{ color: DesignTokens.colors.up }}>放量</span>
          <span style={{ color: DesignTokens.colors.down }}>缩量</span>
        </div>
      )
    default:
      return null
  }
}