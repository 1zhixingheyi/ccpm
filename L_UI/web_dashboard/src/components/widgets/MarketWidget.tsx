/**
 * 市场行情组件
 * 实时展示股票行情数据、涨跌排行、热门板块等
 * 支持自选股管理和快速交易入口
 */

import React, { useState, useEffect } from 'react'
import {
  Card,
  Table,
  Space,
  Typography,
  Tag,
  Button,
  Row,
  Col,
  Statistic,
  Tabs,
  Progress,
  Avatar,
  Tooltip,
  Badge
} from 'antd'
import {
  RiseOutlined,
  FallOutlined,
  StarOutlined,
  StarFilled,
  TrophyOutlined,
  FireOutlined,
  ThunderboltOutlined,
  EyeOutlined,
  ShoppingCartOutlined
} from '@ant-design/icons'
import { MarketData } from '../../types'
import { useTradingStore } from '../../stores/trading'
import { DesignTokens } from '../../styles/design-tokens'

const { Text, Title } = Typography
const { TabPane } = Tabs

export interface MarketWidgetProps {
  height?: number
  showControls?: boolean
  onSymbolClick?: (symbol: string) => void
  onTradeClick?: (symbol: string, side: 'buy' | 'sell') => void
  className?: string
}

export const MarketWidget: React.FC<MarketWidgetProps> = ({
  height = 400,
  showControls = true,
  onSymbolClick,
  onTradeClick,
  className = ''
}) => {
  const [activeTab, setActiveTab] = useState('watchlist')
  const [refreshing, setRefreshing] = useState(false)
  
  const { 
    marketData, 
    watchlist, 
    addToWatchlist, 
    removeFromWatchlist,
    refreshMarketData 
  } = useTradingStore()

  // 模拟市场统计数据
  const [marketStats, setMarketStats] = useState({
    totalStocks: 4892,
    risingStocks: 2156,
    fallingStocks: 2234,
    flatStocks: 502,
    avgChange: 1.23,
    totalVolume: 892345678900,
    totalAmount: 1245678900000
  })

  // 刷新行情数据
  const handleRefresh = async () => {
    setRefreshing(true)
    try {
      await refreshMarketData()
      // 模拟更新市场统计
      setMarketStats(prev => ({
        ...prev,
        avgChange: (Math.random() - 0.5) * 4, // -2% to 2%
        totalVolume: prev.totalVolume * (0.9 + Math.random() * 0.2)
      }))
    } catch (error) {
      console.error('刷新失败:', error)
    } finally {
      setRefreshing(false)
    }
  }

  // 自选股表格列定义
  const watchlistColumns = [
    {
      title: '代码',
      dataIndex: 'symbol',
      width: 100,
      render: (symbol: string) => (
        <Button 
          type="link" 
          size="small"
          onClick={() => onSymbolClick?.(symbol)}
        >
          {symbol}
        </Button>
      )
    },
    {
      title: '名称',
      dataIndex: 'name',
      width: 120,
      ellipsis: true
    },
    {
      title: '现价',
      dataIndex: 'price',
      width: 80,
      align: 'right' as const,
      render: (price: number) => (
        <Text style={{ fontFamily: DesignTokens.typography.fontFamily.number }}>
          {price.toFixed(2)}
        </Text>
      )
    },
    {
      title: '涨跌',
      dataIndex: 'change',
      width: 80,
      align: 'right' as const,
      render: (change: number, record: MarketData) => (
        <Space direction="vertical" size={0}>
          <Text
            style={{ 
              color: change >= 0 ? DesignTokens.colors.up : DesignTokens.colors.down,
              fontFamily: DesignTokens.typography.fontFamily.number
            }}
          >
            {change >= 0 ? '+' : ''}{change.toFixed(2)}
          </Text>
          <Text
            style={{ 
              color: change >= 0 ? DesignTokens.colors.up : DesignTokens.colors.down,
              fontSize: 12
            }}
          >
            {record.changePercent >= 0 ? '+' : ''}{record.changePercent.toFixed(2)}%
          </Text>
        </Space>
      )
    },
    {
      title: '成交量',
      dataIndex: 'volume',
      width: 100,
      align: 'right' as const,
      render: (volume: number) => (
        <Text style={{ fontSize: 12 }}>
          {volume >= 1e8 
            ? `${(volume / 1e8).toFixed(1)}亿`
            : volume >= 1e4 
              ? `${(volume / 1e4).toFixed(1)}万`
              : volume.toString()
          }
        </Text>
      )
    },
    {
      title: '操作',
      width: 120,
      render: (_, record: MarketData) => (
        <Space size="small">
          <Button
            type="text"
            size="small"
            icon={
              watchlist.includes(record.symbol) 
                ? <StarFilled style={{ color: DesignTokens.colors.warning }} />
                : <StarOutlined />
            }
            onClick={() => {
              if (watchlist.includes(record.symbol)) {
                removeFromWatchlist(record.symbol)
              } else {
                addToWatchlist(record.symbol)
              }
            }}
          />
          {showControls && (
            <Button
              type="primary"
              size="small"
              icon={<ShoppingCartOutlined />}
              onClick={() => onTradeClick?.(record.symbol, 'buy')}
            >
              买入
            </Button>
          )}
        </Space>
      )
    }
  ]

  // 获取自选股数据
  const watchlistData = watchlist
    .map(symbol => marketData[symbol])
    .filter(Boolean)
    .sort((a, b) => b.changePercent - a.changePercent)

  // 生成涨跌排行榜数据 (模拟)
  const topGainersData = Array.from({ length: 10 }, (_, i) => ({
    symbol: `00000${i + 1}.SZ`,
    name: `股票${i + 1}`,
    price: 10 + Math.random() * 50,
    change: 1 + Math.random() * 9,
    changePercent: 1 + Math.random() * 9,
    volume: Math.floor(Math.random() * 1000000),
    amount: 0,
    high: 0,
    low: 0,
    open: 0,
    prevClose: 0,
    timestamp: new Date().toISOString(),
    id: `${i}`,
    createdAt: new Date().toISOString(),
    updatedAt: new Date().toISOString()
  })).sort((a, b) => b.changePercent - a.changePercent)

  const topLosersData = Array.from({ length: 10 }, (_, i) => ({
    symbol: `60000${i + 1}.SH`,
    name: `股票${i + 11}`,
    price: 10 + Math.random() * 50,
    change: -(1 + Math.random() * 9),
    changePercent: -(1 + Math.random() * 9),
    volume: Math.floor(Math.random() * 1000000),
    amount: 0,
    high: 0,
    low: 0,
    open: 0,
    prevClose: 0,
    timestamp: new Date().toISOString(),
    id: `${i + 10}`,
    createdAt: new Date().toISOString(),
    updatedAt: new Date().toISOString()
  })).sort((a, b) => a.changePercent - b.changePercent)

  return (
    <Card
      title={
        <Space>
          <FireOutlined />
          市场行情
          <Badge 
            count={watchlist.length} 
            style={{ backgroundColor: DesignTokens.colors.primary }}
          />
        </Space>
      }
      extra={
        <Button 
          type="primary" 
          size="small"
          loading={refreshing}
          onClick={handleRefresh}
        >
          刷新
        </Button>
      }
      className={`market-widget ${className}`}
      bodyStyle={{ height: height - 60, overflow: 'auto' }}
    >
      {/* 市场概况 */}
      <Row gutter={16} style={{ marginBottom: 16 }}>
        <Col span={6}>
          <Statistic
            title="涨停数量"
            value={marketStats.risingStocks}
            valueStyle={{ color: DesignTokens.colors.up, fontSize: 16 }}
            prefix={<RiseOutlined />}
          />
        </Col>
        <Col span={6}>
          <Statistic
            title="跌停数量"
            value={marketStats.fallingStocks}
            valueStyle={{ color: DesignTokens.colors.down, fontSize: 16 }}
            prefix={<FallOutlined />}
          />
        </Col>
        <Col span={6}>
          <Statistic
            title="平均涨跌"
            value={marketStats.avgChange}
            valueStyle={{ 
              color: marketStats.avgChange >= 0 ? DesignTokens.colors.up : DesignTokens.colors.down,
              fontSize: 16
            }}
            suffix="%"
            precision={2}
          />
        </Col>
        <Col span={6}>
          <Statistic
            title="总成交额"
            value={marketStats.totalAmount / 1e8}
            valueStyle={{ fontSize: 16 }}
            suffix="亿"
            precision={0}
          />
        </Col>
      </Row>

      {/* 行情数据标签页 */}
      <Tabs 
        activeKey={activeTab}
        onChange={setActiveTab}
        size="small"
        type="card"
      >
        <TabPane 
          tab={
            <Space>
              <StarOutlined />
              自选股 ({watchlist.length})
            </Space>
          } 
          key="watchlist"
        >
          <Table
            dataSource={watchlistData}
            columns={watchlistColumns}
            rowKey="symbol"
            size="small"
            pagination={false}
            scroll={{ y: height - 200 }}
            locale={{
              emptyText: (
                <div style={{ padding: '20px', textAlign: 'center' }}>
                  <EyeOutlined style={{ fontSize: 24, color: DesignTokens.colors.text.secondary }} />
                  <div style={{ marginTop: 8 }}>
                    <Text type="secondary">暂无自选股</Text>
                  </div>
                  <div style={{ marginTop: 8 }}>
                    <Text type="secondary" style={{ fontSize: 12 }}>
                      点击股票代码旁的星号添加到自选股
                    </Text>
                  </div>
                </div>
              )
            }}
          />
        </TabPane>

        <TabPane 
          tab={
            <Space>
              <TrophyOutlined />
              涨幅榜
            </Space>
          } 
          key="gainers"
        >
          <Table
            dataSource={topGainersData}
            columns={watchlistColumns.slice(0, -1)} // 移除操作列
            rowKey="symbol"
            size="small"
            pagination={false}
            scroll={{ y: height - 200 }}
          />
        </TabPane>

        <TabPane 
          tab={
            <Space>
              <FallOutlined />
              跌幅榜
            </Space>
          } 
          key="losers"
        >
          <Table
            dataSource={topLosersData}
            columns={watchlistColumns.slice(0, -1)} // 移除操作列
            rowKey="symbol"
            size="small"
            pagination={false}
            scroll={{ y: height - 200 }}
          />
        </TabPane>

        <TabPane 
          tab={
            <Space>
              <ThunderboltOutlined />
              活跃股
            </Space>
          } 
          key="active"
        >
          <div className="active-stocks">
            {/* 成交额排行 */}
            <Title level={5} style={{ margin: '8px 0' }}>成交活跃</Title>
            {topGainersData.slice(0, 5).map((stock, index) => (
              <div key={stock.symbol} className="active-stock-item">
                <Row align="middle" gutter={8}>
                  <Col flex="auto">
                    <Space>
                      <Avatar 
                        size="small" 
                        style={{ 
                          backgroundColor: index < 3 ? DesignTokens.colors.warning : DesignTokens.colors.primary 
                        }}
                      >
                        {index + 1}
                      </Avatar>
                      <div>
                        <div>
                          <Text strong>{stock.symbol}</Text>
                          <Text style={{ marginLeft: 8 }}>{stock.name}</Text>
                        </div>
                        <div>
                          <Text type="secondary" style={{ fontSize: 12 }}>
                            成交 {(stock.volume / 1e4).toFixed(1)}万手
                          </Text>
                        </div>
                      </div>
                    </Space>
                  </Col>
                  <Col>
                    <Text
                      style={{ 
                        color: stock.change >= 0 ? DesignTokens.colors.up : DesignTokens.colors.down,
                        fontFamily: DesignTokens.typography.fontFamily.number
                      }}
                    >
                      {stock.changePercent >= 0 ? '+' : ''}{stock.changePercent.toFixed(2)}%
                    </Text>
                  </Col>
                </Row>
              </div>
            ))}
          </div>
        </TabPane>
      </Tabs>
    </Card>
  )
}

// 市场组件工具函数
export const marketWidgetUtils = {
  // 计算市场情绪指标
  calculateMarketSentiment: (data: MarketData[]): {
    score: number
    level: 'extremely_bearish' | 'bearish' | 'neutral' | 'bullish' | 'extremely_bullish'
    description: string
  } => {
    if (data.length === 0) {
      return { score: 50, level: 'neutral', description: '无数据' }
    }

    const risingCount = data.filter(d => d.change > 0).length
    const fallingCount = data.filter(d => d.change < 0).length
    const totalCount = data.length
    
    const risingRatio = risingCount / totalCount
    const avgChange = data.reduce((sum, d) => sum + d.changePercent, 0) / totalCount
    
    // 综合计算情绪分数 (0-100)
    const score = Math.max(0, Math.min(100, 
      (risingRatio * 60) + (Math.max(-10, Math.min(10, avgChange)) * 4) + 50
    ))

    let level: any = 'neutral'
    let description = '市场中性'

    if (score >= 80) {
      level = 'extremely_bullish'
      description = '极度乐观'
    } else if (score >= 65) {
      level = 'bullish'
      description = '市场乐观'
    } else if (score >= 35) {
      level = 'neutral'
      description = '市场中性'
    } else if (score >= 20) {
      level = 'bearish'
      description = '市场悲观'
    } else {
      level = 'extremely_bearish'
      description = '极度悲观'
    }

    return { score: Math.round(score), level, description }
  },

  // 识别异常股票
  identifyAnomalies: (data: MarketData[]): {
    highVolatility: MarketData[]
    unusualVolume: MarketData[]
    priceGaps: MarketData[]
  } => {
    // 高波动股票 (涨跌幅>5%)
    const highVolatility = data.filter(d => Math.abs(d.changePercent) > 5)
    
    // 异常成交量 (假设正常成交量的3倍以上)
    const avgVolume = data.reduce((sum, d) => sum + d.volume, 0) / data.length
    const unusualVolume = data.filter(d => d.volume > avgVolume * 3)
    
    // 价格跳空 (简化处理，实际需要更复杂的算法)
    const priceGaps = data.filter(d => {
      const gapPercent = Math.abs((d.open - d.prevClose) / d.prevClose) * 100
      return gapPercent > 2 // 2%以上的跳空
    })

    return { highVolatility, unusualVolume, priceGaps }
  },

  // 生成交易建议
  generateTradingAdvice: (marketData: MarketData): {
    action: 'buy' | 'sell' | 'hold'
    confidence: number
    reasons: string[]
  } => {
    const reasons: string[] = []
    let bullishPoints = 0
    let bearishPoints = 0

    // 价格走势分析
    if (marketData.changePercent > 3) {
      bullishPoints += 2
      reasons.push('强劲上涨')
    } else if (marketData.changePercent > 1) {
      bullishPoints += 1
      reasons.push('温和上涨')
    } else if (marketData.changePercent < -3) {
      bearishPoints += 2
      reasons.push('大幅下跌')
    } else if (marketData.changePercent < -1) {
      bearishPoints += 1
      reasons.push('温和下跌')
    }

    // 成交量分析
    if (marketData.volume > 1000000) { // 成交量大于100万
      if (marketData.changePercent > 0) {
        bullishPoints += 1
        reasons.push('放量上涨')
      } else if (marketData.changePercent < 0) {
        bearishPoints += 1
        reasons.push('放量下跌')
      }
    }

    // 价格位置分析
    const pricePosition = (marketData.price - marketData.low) / (marketData.high - marketData.low)
    if (pricePosition > 0.8) {
      bearishPoints += 1
      reasons.push('接近日内高点')
    } else if (pricePosition < 0.2) {
      bullishPoints += 1
      reasons.push('接近日内低点')
    }

    // 生成建议
    const netPoints = bullishPoints - bearishPoints
    let action: 'buy' | 'sell' | 'hold' = 'hold'
    let confidence = 50

    if (netPoints >= 2) {
      action = 'buy'
      confidence = Math.min(90, 50 + netPoints * 10)
    } else if (netPoints <= -2) {
      action = 'sell'
      confidence = Math.min(90, 50 + Math.abs(netPoints) * 10)
    }

    return { action, confidence, reasons }
  }
}