/**
 * K线图表组件
 * 专业的股票K线图表，支持技术指标、画线工具、实时更新
 * 基于ECharts实现，符合中国A股市场习惯
 */

import React, { useMemo, useCallback } from 'react'
import { BaseChart } from './BaseChart'
import { CandleData, TechnicalIndicator, ChartConfig } from '../../types'
import { DesignTokens } from '../../styles/design-tokens'
import { useTradingStore } from '../../stores/trading'

export interface KLineChartProps {
  symbol: string
  data: CandleData[]
  period: '1m' | '5m' | '15m' | '30m' | '1h' | '1d' | '1w'
  indicators?: TechnicalIndicator[]
  height?: number
  loading?: boolean
  onCandleClick?: (candleData: CandleData, index: number) => void
  onPeriodChange?: (period: string) => void
  showVolume?: boolean
  showGrid?: boolean
  className?: string
}

export const KLineChart: React.FC<KLineChartProps> = ({
  symbol,
  data,
  period,
  indicators = [],
  height = 500,
  loading = false,
  onCandleClick,
  onPeriodChange,
  showVolume = true,
  showGrid = true,
  className = ''
}) => {
  const { marketData } = useTradingStore()
  
  // 准备K线数据
  const { klineData, volumeData, timeData } = useMemo(() => {
    if (!data || data.length === 0) {
      return { klineData: [], volumeData: [], timeData: [] }
    }

    const klineData = data.map(item => [
      item.open,
      item.close, 
      item.low,
      item.high
    ])

    const volumeData = data.map(item => ({
      value: item.volume,
      itemStyle: {
        color: item.close >= item.open 
          ? DesignTokens.colors.up 
          : DesignTokens.colors.down
      }
    }))

    const timeData = data.map(item => item.timestamp)

    return { klineData, volumeData, timeData }
  }, [data])

  // 构建技术指标数据
  const indicatorSeries = useMemo(() => {
    return indicators.map((indicator, index) => {
      const colors = [
        DesignTokens.colors.primary,
        DesignTokens.colors.secondary,
        DesignTokens.colors.warning,
        DesignTokens.colors.info
      ]

      return {
        name: indicator.name,
        type: 'line',
        data: indicator.data,
        smooth: true,
        lineStyle: {
          color: colors[index % colors.length],
          width: 1
        },
        itemStyle: {
          color: colors[index % colors.length]
        }
      }
    })
  }, [indicators])

  // 构建图表配置
  const chartConfig: ChartConfig = useMemo(() => ({
    title: {
      text: `${symbol} - ${period}`,
      textStyle: {
        fontSize: 16,
        fontWeight: 600,
        color: DesignTokens.colors.text.primary
      },
      left: '20px',
      top: '20px'
    },
    
    legend: {
      show: indicators.length > 0,
      data: indicators.map(ind => ind.name),
      top: '50px',
      left: '20px',
      textStyle: {
        color: DesignTokens.colors.text.secondary
      }
    },

    grid: [
      // K线图区域
      {
        id: 'kline',
        left: '8%',
        right: '8%',
        top: indicators.length > 0 ? '20%' : '15%',
        height: showVolume ? '50%' : '70%',
        backgroundColor: 'transparent'
      },
      // 成交量区域
      ...(showVolume ? [{
        id: 'volume',
        left: '8%',
        right: '8%',
        top: '75%',
        height: '20%',
        backgroundColor: 'transparent'
      }] : [])
    ],

    xAxis: [
      // K线X轴
      {
        type: 'category',
        data: timeData,
        gridIndex: 0,
        axisLine: { 
          lineStyle: { color: DesignTokens.colors.border.base }
        },
        axisLabel: {
          formatter: (value: string) => chartUtils.formatTime(value, 'HH:mm'),
          color: DesignTokens.colors.text.secondary
        },
        splitLine: {
          show: showGrid,
          lineStyle: {
            color: DesignTokens.colors.border.light,
            type: 'dashed'
          }
        }
      },
      // 成交量X轴
      ...(showVolume ? [{
        type: 'category',
        data: timeData,
        gridIndex: 1,
        axisLabel: {
          show: false
        },
        axisLine: { show: false },
        axisTick: { show: false },
        splitLine: { show: false }
      }] : [])
    ],

    yAxis: [
      // K线Y轴 (价格)
      {
        type: 'value',
        gridIndex: 0,
        scale: true,
        position: 'right',
        axisLine: {
          lineStyle: { color: DesignTokens.colors.border.base }
        },
        axisLabel: {
          formatter: (value: number) => value.toFixed(2),
          color: DesignTokens.colors.text.secondary
        },
        splitLine: {
          show: showGrid,
          lineStyle: {
            color: DesignTokens.colors.border.light,
            type: 'dashed'
          }
        }
      },
      // 成交量Y轴
      ...(showVolume ? [{
        type: 'value',
        gridIndex: 1,
        position: 'right',
        axisLabel: {
          formatter: (value: number) => chartUtils.formatNumber(value),
          color: DesignTokens.colors.text.secondary
        },
        axisLine: { show: false },
        axisTick: { show: false },
        splitLine: { show: false }
      }] : [])
    ],

    series: [
      // K线图
      {
        name: 'K线',
        type: 'candlestick',
        data: klineData,
        xAxisIndex: 0,
        yAxisIndex: 0,
        itemStyle: {
          color: DesignTokens.colors.up,      // 阳线颜色
          color0: DesignTokens.colors.down,   // 阴线颜色
          borderColor: DesignTokens.colors.up,
          borderColor0: DesignTokens.colors.down,
          borderWidth: 1
        },
        emphasis: {
          itemStyle: {
            borderWidth: 2
          }
        }
      },
      
      // 技术指标线
      ...indicatorSeries.map(indicator => ({
        ...indicator,
        xAxisIndex: 0,
        yAxisIndex: 0
      })),

      // 成交量柱状图
      ...(showVolume ? [{
        name: '成交量',
        type: 'bar',
        data: volumeData,
        xAxisIndex: 1,
        yAxisIndex: 1,
        barMaxWidth: '60%',
        emphasis: {
          focus: 'series'
        }
      }] : [])
    ],

    dataZoom: [
      {
        type: 'slider',
        xAxisIndex: showVolume ? [0, 1] : [0],
        bottom: '5%',
        start: 70,
        end: 100,
        height: '20px',
        borderColor: DesignTokens.colors.border.base,
        fillerColor: DesignTokens.colors.primary + '20',
        handleStyle: {
          color: DesignTokens.colors.primary
        },
        textStyle: {
          color: DesignTokens.colors.text.secondary
        }
      },
      {
        type: 'inside',
        xAxisIndex: showVolume ? [0, 1] : [0]
      }
    ],

    tooltip: {
      trigger: 'axis',
      backgroundColor: 'rgba(0, 0, 0, 0.9)',
      borderColor: DesignTokens.colors.border.base,
      textStyle: {
        color: DesignTokens.colors.text.inverse,
        fontSize: 12
      },
      axisPointer: {
        type: 'cross',
        lineStyle: {
          color: DesignTokens.colors.primary,
          type: 'dashed'
        }
      },
      formatter: (params: any) => {
        if (!Array.isArray(params) || params.length === 0) return ''
        
        const klineParam = params.find(p => p.seriesName === 'K线')
        const volumeParam = params.find(p => p.seriesName === '成交量')
        
        if (!klineParam) return ''

        const [open, close, low, high] = klineParam.data
        const change = close - open
        const changePercent = ((change / open) * 100)
        const changeColor = change >= 0 ? DesignTokens.colors.up : DesignTokens.colors.down

        let tooltip = `
          <div style="font-family: ${DesignTokens.typography.fontFamily.mono}">
            <div style="margin-bottom: 8px; font-weight: bold;">${symbol} ${chartUtils.formatTime(klineParam.name)}</div>
            <div>开盘: ${open.toFixed(2)}</div>
            <div>收盘: <span style="color: ${changeColor}">${close.toFixed(2)}</span></div>
            <div>最高: ${high.toFixed(2)}</div>
            <div>最低: ${low.toFixed(2)}</div>
            <div style="color: ${changeColor}">
              涨跌: ${change >= 0 ? '+' : ''}${change.toFixed(2)} 
              (${changePercent >= 0 ? '+' : ''}${changePercent.toFixed(2)}%)
            </div>
        `

        if (volumeParam) {
          tooltip += `<div>成交量: ${chartUtils.formatNumber(volumeParam.data.value)}</div>`
        }

        // 添加技术指标数据
        indicators.forEach(indicator => {
          const indicatorParam = params.find(p => p.seriesName === indicator.name)
          if (indicatorParam) {
            tooltip += `<div>${indicator.name}: ${indicatorParam.data.toFixed(2)}</div>`
          }
        })

        tooltip += '</div>'
        
        return tooltip
      }
    }
  }), [klineData, volumeData, timeData, indicatorSeries, symbol, period, indicators, showVolume, showGrid])

  // 处理图表点击事件
  const handleChartReady = useCallback((chart: echarts.ECharts) => {
    chart.on('click', (params: any) => {
      if (params.componentType === 'series' && params.seriesName === 'K线') {
        const candleData = data[params.dataIndex]
        if (candleData && onCandleClick) {
          onCandleClick(candleData, params.dataIndex)
        }
      }
    })
  }, [data, onCandleClick])

  return (
    <div className={`kline-chart ${className}`}>
      {/* 工具栏 */}
      <div className="chart-toolbar">
        <div className="period-selector">
          {['1m', '5m', '15m', '30m', '1h', '1d', '1w'].map(p => (
            <button
              key={p}
              className={`period-btn ${p === period ? 'active' : ''}`}
              onClick={() => onPeriodChange?.(p)}
            >
              {p}
            </button>
          ))}
        </div>
        
        <div className="chart-info">
          {marketData[symbol] && (
            <div className="market-info">
              <span className="symbol">{symbol}</span>
              <span 
                className="price"
                style={{ 
                  color: chartUtils.getChangeColor(marketData[symbol].change)
                }}
              >
                ¥{marketData[symbol].price.toFixed(2)}
              </span>
              <span 
                className="change"
                style={{ 
                  color: chartUtils.getChangeColor(marketData[symbol].change)
                }}
              >
                {marketData[symbol].change >= 0 ? '+' : ''}
                {marketData[symbol].change.toFixed(2)} 
                ({chartUtils.formatPercent(marketData[symbol].changePercent / 100)})
              </span>
            </div>
          )}
        </div>
      </div>
      
      {/* 图表主体 */}
      <BaseChart
        data={data}
        config={chartConfig}
        loading={loading}
        height={height}
        className="kline-chart-canvas"
        onChartReady={handleChartReady}
        realtime={true}
        realtimeInterval={3000} // 3秒更新一次
      />
    </div>
  )
}

// K线图专用工具函数
export const klineUtils = {
  // 计算MA均线
  calculateMA: (data: CandleData[], period: number): number[] => {
    const ma = []
    for (let i = 0; i < data.length; i++) {
      if (i < period - 1) {
        ma.push(null)
      } else {
        let sum = 0
        for (let j = i - period + 1; j <= i; j++) {
          sum += data[j].close
        }
        ma.push(sum / period)
      }
    }
    return ma
  },

  // 计算BOLL布林线
  calculateBOLL: (data: CandleData[], period: number = 20, multiplier: number = 2) => {
    const ma = klineUtils.calculateMA(data, period)
    const upper = []
    const lower = []

    for (let i = 0; i < data.length; i++) {
      if (i < period - 1) {
        upper.push(null)
        lower.push(null)
      } else {
        let sum = 0
        const maValue = ma[i]
        
        // 计算标准差
        for (let j = i - period + 1; j <= i; j++) {
          sum += Math.pow(data[j].close - maValue, 2)
        }
        
        const std = Math.sqrt(sum / period)
        upper.push(maValue + multiplier * std)
        lower.push(maValue - multiplier * std)
      }
    }

    return { ma, upper, lower }
  },

  // 计算RSI相对强弱指标
  calculateRSI: (data: CandleData[], period: number = 14): number[] => {
    const rsi = []
    const gains = []
    const losses = []

    for (let i = 1; i < data.length; i++) {
      const change = data[i].close - data[i - 1].close
      gains.push(change > 0 ? change : 0)
      losses.push(change < 0 ? Math.abs(change) : 0)
    }

    for (let i = 0; i < gains.length; i++) {
      if (i < period - 1) {
        rsi.push(null)
      } else {
        const avgGain = gains.slice(i - period + 1, i + 1)
          .reduce((sum, gain) => sum + gain, 0) / period
        const avgLoss = losses.slice(i - period + 1, i + 1)
          .reduce((sum, loss) => sum + loss, 0) / period

        if (avgLoss === 0) {
          rsi.push(100)
        } else {
          const rs = avgGain / avgLoss
          rsi.push(100 - (100 / (1 + rs)))
        }
      }
    }

    return [null, ...rsi] // 补充第一个数据点
  },

  // 计算MACD指标
  calculateMACD: (data: CandleData[], fastPeriod: number = 12, slowPeriod: number = 26, signalPeriod: number = 9) => {
    const ema12 = klineUtils.calculateEMA(data, fastPeriod)
    const ema26 = klineUtils.calculateEMA(data, slowPeriod)
    
    const diff = []
    for (let i = 0; i < data.length; i++) {
      if (ema12[i] !== null && ema26[i] !== null) {
        diff.push(ema12[i] - ema26[i])
      } else {
        diff.push(null)
      }
    }

    const dea = klineUtils.calculateEMAFromArray(diff, signalPeriod)
    const histogram = []
    
    for (let i = 0; i < diff.length; i++) {
      if (diff[i] !== null && dea[i] !== null) {
        histogram.push((diff[i] - dea[i]) * 2)
      } else {
        histogram.push(null)
      }
    }

    return { diff, dea, histogram }
  },

  // 计算EMA指数移动平均
  calculateEMA: (data: CandleData[], period: number): number[] => {
    const ema = []
    const multiplier = 2 / (period + 1)

    for (let i = 0; i < data.length; i++) {
      if (i === 0) {
        ema.push(data[i].close)
      } else if (i < period - 1) {
        ema.push(null)
      } else {
        const prevEma = ema[i - 1] || data[i - 1].close
        ema.push((data[i].close - prevEma) * multiplier + prevEma)
      }
    }

    return ema
  },

  // 从数组计算EMA
  calculateEMAFromArray: (data: (number | null)[], period: number): (number | null)[] => {
    const ema = []
    const multiplier = 2 / (period + 1)

    for (let i = 0; i < data.length; i++) {
      if (data[i] === null) {
        ema.push(null)
      } else if (i === 0 || ema.filter(v => v !== null).length === 0) {
        ema.push(data[i])
      } else {
        const prevEma = ema[i - 1]
        if (prevEma !== null && data[i] !== null) {
          ema.push((data[i] - prevEma) * multiplier + prevEma)
        } else {
          ema.push(data[i])
        }
      }
    }

    return ema
  }
}