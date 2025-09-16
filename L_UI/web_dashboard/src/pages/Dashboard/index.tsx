/**
 * 交易主仪表盘页面
 * 集成市场行情、持仓管理、策略监控、交易界面等核心功能
 * 提供量化交易系统的统一操作入口
 */

import React, { useState, useEffect } from 'react'
import { 
  Row, 
  Col, 
  Card, 
  Space, 
  Typography, 
  Button, 
  Statistic, 
  Progress, 
  Alert,
  Tabs,
  Modal,
  message
} from 'antd'
import {
  DashboardOutlined,
  TrophyOutlined,
  PieChartOutlined,
  LineChartOutlined,
  FireOutlined,
  WarningOutlined,
  ReloadOutlined,
  SettingOutlined,
  FullscreenOutlined
} from '@ant-design/icons'

// 导入组件
import { KLineChart } from '../../components/charts/KLineChart'
import { HeatmapChart } from '../../components/charts/HeatmapChart'
import { TechnicalChart } from '../../components/charts/TechnicalChart'
import { MarketWidget } from '../../components/widgets/MarketWidget'
import { PositionWidget } from '../../components/widgets/PositionWidget'
import { StrategyWidget } from '../../components/widgets/StrategyWidget'
import { TradingForm } from '../../components/forms/TradingForm'
import { SearchForm } from '../../components/forms/SearchForm'

// 状态和类型
import { useTradingStore, useSelectedMarketData, usePositionStats } from '../../stores/trading'
import { CandleData, Position, Strategy, OrderRequest } from '../../types'
import { DesignTokens } from '../../styles/design-tokens'

const { Title, Text } = Typography
const { TabPane } = Tabs

export const Dashboard: React.FC = () => {
  const [refreshing, setRefreshing] = useState(false)
  const [showTradingModal, setShowTradingModal] = useState(false)
  const [selectedTradingSymbol, setSelectedTradingSymbol] = useState<string>('')
  const [klineData, setKlineData] = useState<CandleData[]>([])
  const [activeTab, setActiveTab] = useState('overview')

  const {
    selectedSymbol,
    selectedPeriod,
    totalValue,
    availableCash,
    totalPnl,
    totalPnlPercent,
    marketData,
    positions,
    strategies,
    setSelectedSymbol,
    setSelectedPeriod,
    refreshMarketData,
    refreshPositions,
    loadStrategies
  } = useTradingStore()

  const selectedMarketData = useSelectedMarketData()
  const positionStats = usePositionStats()

  // 模拟K线数据
  useEffect(() => {
    if (selectedSymbol) {
      // 生成模拟K线数据
      const generateKlineData = (): CandleData[] => {
        const data: CandleData[] = []
        let price = 10 + Math.random() * 40
        
        for (let i = 0; i < 100; i++) {
          const timestamp = new Date(Date.now() - (99 - i) * 24 * 60 * 60 * 1000).toISOString()
          const volatility = 0.02 + Math.random() * 0.03
          
          const change = (Math.random() - 0.5) * volatility * price
          const open = price
          const close = price + change
          const high = Math.max(open, close) + Math.random() * 0.01 * price
          const low = Math.min(open, close) - Math.random() * 0.01 * price
          const volume = Math.floor(Math.random() * 1000000) + 100000
          
          data.push({
            timestamp,
            open: parseFloat(open.toFixed(2)),
            high: parseFloat(high.toFixed(2)),
            low: parseFloat(low.toFixed(2)),
            close: parseFloat(close.toFixed(2)),
            volume,
            amount: volume * close
          })
          
          price = close
        }
        
        return data
      }

      setKlineData(generateKlineData())
    }
  }, [selectedSymbol])

  // 全量刷新
  const handleRefreshAll = async () => {
    setRefreshing(true)
    try {
      await Promise.all([
        refreshMarketData(),
        refreshPositions(),
        loadStrategies()
      ])
      message.success('数据刷新成功')
    } catch (error) {
      message.error('刷新失败')
    } finally {
      setRefreshing(false)
    }
  }

  // 处理股票选择
  const handleSymbolClick = (symbol: string) => {
    setSelectedSymbol(symbol)
  }

  // 处理交易点击
  const handleTradeClick = (symbol: string, side: 'buy' | 'sell') => {
    setSelectedTradingSymbol(symbol)
    setShowTradingModal(true)
  }

  // 处理订单提交
  const handleOrderSubmit = (order: OrderRequest) => {
    setShowTradingModal(false)
    message.success(`${order.side === 'buy' ? '买入' : '卖出'}订单已提交`)
  }

  // 计算市场情绪
  const marketSentiment = useMemo(() => {
    const allData = Object.values(marketData)
    if (allData.length === 0) return { score: 50, level: 'neutral' }
    
    const risingCount = allData.filter(d => d.change > 0).length
    const score = (risingCount / allData.length) * 100
    
    return {
      score: Math.round(score),
      level: score > 70 ? 'bullish' : score > 30 ? 'neutral' : 'bearish'
    }
  }, [marketData])

  return (
    <div className="dashboard-page">
      {/* 页面头部 */}
      <div className="dashboard-header">
        <Row justify="space-between" align="middle" style={{ marginBottom: 24 }}>
          <Col>
            <Title level={2} style={{ margin: 0 }}>
              <Space>
                <DashboardOutlined />
                交易看板
              </Space>
            </Title>
          </Col>
          <Col>
            <Space>
              <Button 
                icon={<ReloadOutlined />}
                loading={refreshing}
                onClick={handleRefreshAll}
              >
                刷新数据
              </Button>
              <Button icon={<SettingOutlined />}>
                设置
              </Button>
            </Space>
          </Col>
        </Row>

        {/* 核心指标概览 */}
        <Row gutter={24} style={{ marginBottom: 24 }}>
          <Col span={6}>
            <Card>
              <Statistic
                title="总资产"
                value={totalValue}
                formatter={(value) => `¥${Number(value).toLocaleString()}`}
                valueStyle={{ fontSize: 24, color: DesignTokens.colors.primary }}
              />
            </Card>
          </Col>
          <Col span={6}>
            <Card>
              <Statistic
                title="今日盈亏"
                value={totalPnl}
                formatter={(value) => `¥${Number(value).toLocaleString()}`}
                valueStyle={{ 
                  fontSize: 24,
                  color: totalPnl >= 0 ? DesignTokens.colors.up : DesignTokens.colors.down 
                }}
                prefix={totalPnl >= 0 ? '+' : ''}
              />
              <div style={{ marginTop: 8 }}>
                <Text 
                  style={{ 
                    color: totalPnl >= 0 ? DesignTokens.colors.up : DesignTokens.colors.down 
                  }}
                >
                  {totalPnlPercent >= 0 ? '+' : ''}{totalPnlPercent.toFixed(2)}%
                </Text>
              </div>
            </Card>
          </Col>
          <Col span={6}>
            <Card>
              <Statistic
                title="持仓数量"
                value={positionStats.totalPositions}
                valueStyle={{ fontSize: 24, color: DesignTokens.colors.secondary }}
              />
              <div style={{ marginTop: 8 }}>
                <Text type="secondary">
                  盈利 {positionStats.profitablePositions} / 亏损 {positionStats.losingPositions}
                </Text>
              </div>
            </Card>
          </Col>
          <Col span={6}>
            <Card>
              <div>
                <Text type="secondary">市场情绪</Text>
                <div style={{ marginTop: 4 }}>
                  <Progress
                    percent={marketSentiment.score}
                    strokeColor={{
                      '0%': DesignTokens.colors.down,
                      '50%': DesignTokens.colors.warning,
                      '100%': DesignTokens.colors.up
                    }}
                    format={() => 
                      marketSentiment.level === 'bullish' ? '乐观' :
                      marketSentiment.level === 'bearish' ? '悲观' : '中性'
                    }
                  />
                </div>
              </div>
            </Card>
          </Col>
        </Row>
      </div>

      {/* 主内容区域 */}
      <Tabs 
        activeKey={activeTab}
        onChange={setActiveTab}
        type="card"
        tabBarExtraContent={
          <SearchForm
            searchType="stock"
            placeholder="搜索股票代码或名称"
            onSelect={(option) => {
              if (option.value) {
                setSelectedSymbol(option.value)
              }
            }}
          />
        }
      >
        {/* 总览标签页 */}
        <TabPane 
          tab={
            <Space>
              <DashboardOutlined />
              总览
            </Space>
          } 
          key="overview"
        >
          <Row gutter={24}>
            {/* 左侧主图表区 */}
            <Col span={16}>
              <Row gutter={[16, 16]}>
                {/* K线主图 */}
                <Col span={24}>
                  <Card
                    title={`${selectedSymbol} K线图`}
                    extra={
                      <Space>
                        {['1m', '5m', '15m', '1h', '1d'].map(period => (
                          <Button
                            key={period}
                            type={selectedPeriod === period ? 'primary' : 'default'}
                            size="small"
                            onClick={() => setSelectedPeriod(period as any)}
                          >
                            {period}
                          </Button>
                        ))}
                      </Space>
                    }
                  >
                    <KLineChart
                      symbol={selectedSymbol}
                      data={klineData}
                      period={selectedPeriod}
                      height={400}
                      showVolume={true}
                      onCandleClick={(candle, index) => {
                        console.log('K线点击:', candle, index)
                      }}
                    />
                  </Card>
                </Col>

                {/* 技术指标 */}
                <Col span={12}>
                  <TechnicalChart
                    symbol={selectedSymbol}
                    data={klineData}
                    indicatorType="RSI"
                    height={200}
                  />
                </Col>
                <Col span={12}>
                  <TechnicalChart
                    symbol={selectedSymbol}
                    data={klineData}
                    indicatorType="MACD"
                    height={200}
                  />
                </Col>
              </Row>
            </Col>

            {/* 右侧控制区 */}
            <Col span={8}>
              <Row gutter={[16, 16]}>
                {/* 快速交易 */}
                <Col span={24}>
                  <TradingForm
                    symbol={selectedSymbol}
                    onSubmit={handleOrderSubmit}
                  />
                </Col>

                {/* 市场行情 */}
                <Col span={24}>
                  <MarketWidget
                    height={300}
                    onSymbolClick={handleSymbolClick}
                    onTradeClick={handleTradeClick}
                  />
                </Col>
              </Row>
            </Col>
          </Row>
        </TabPane>

        {/* 持仓标签页 */}
        <TabPane 
          tab={
            <Space>
              <PieChartOutlined />
              持仓管理
            </Space>
          } 
          key="positions"
        >
          <PositionWidget
            height={600}
            onPositionEdit={(position: Position) => {
              console.log('编辑持仓:', position)
              // TODO: 实现持仓编辑功能
            }}
            onPositionClose={(position: Position) => {
              console.log('平仓:', position)
              // TODO: 实现平仓功能
            }}
          />
        </TabPane>

        {/* 策略标签页 */}
        <TabPane 
          tab={
            <Space>
              <TrophyOutlined />
              策略监控
            </Space>
          } 
          key="strategies"
        >
          <StrategyWidget
            height={600}
            onStrategyEdit={(strategy: Strategy) => {
              console.log('编辑策略:', strategy)
              // TODO: 实现策略编辑功能
            }}
            onStrategyDelete={(strategy: Strategy) => {
              console.log('删除策略:', strategy)
              // TODO: 实现策略删除功能
            }}
            onStrategyClone={(strategy: Strategy) => {
              console.log('克隆策略:', strategy)
              // TODO: 实现策略克隆功能
            }}
          />
        </TabPane>

        {/* 市场分析标签页 */}
        <TabPane 
          tab={
            <Space>
              <FireOutlined />
              市场分析
            </Space>
          } 
          key="market"
        >
          <Row gutter={24}>
            <Col span={12}>
              <Card title="板块热力图" style={{ marginBottom: 16 }}>
                <HeatmapChart
                  data={generateMockSectorData()}
                  title="A股板块涨跌分布"
                  height={350}
                  colorMapping="change"
                  onItemClick={(item) => {
                    console.log('板块点击:', item)
                    // TODO: 跳转到板块详情
                  }}
                />
              </Card>
            </Col>

            <Col span={12}>
              <Card title="个股热力图" style={{ marginBottom: 16 }}>
                <HeatmapChart
                  data={generateMockStockHeatmap()}
                  title="热门股票表现"
                  height={350}
                  colorMapping="change"
                  onItemClick={(item) => {
                    if (item.symbol) {
                      setSelectedSymbol(item.symbol)
                    }
                  }}
                />
              </Card>
            </Col>

            <Col span={24}>
              <Row gutter={16}>
                <Col span={8}>
                  <TechnicalChart
                    symbol={selectedSymbol}
                    data={klineData}
                    indicatorType="KDJ"
                    height={200}
                  />
                </Col>
                <Col span={8}>
                  <TechnicalChart
                    symbol={selectedSymbol}
                    data={klineData}
                    indicatorType="BOLL"
                    height={200}
                  />
                </Col>
                <Col span={8}>
                  <TechnicalChart
                    symbol={selectedSymbol}
                    data={klineData}
                    indicatorType="VOL"
                    height={200}
                  />
                </Col>
              </Row>
            </Col>
          </Row>
        </TabPane>
      </Tabs>

      {/* 交易对话框 */}
      <Modal
        title="快速交易"
        open={showTradingModal}
        onCancel={() => setShowTradingModal(false)}
        footer={null}
        width={600}
      >
        <TradingForm
          symbol={selectedTradingSymbol}
          onSubmit={handleOrderSubmit}
          onCancel={() => setShowTradingModal(false)}
        />
      </Modal>

      {/* 实时警告提示 */}
      {getRiskAlerts().length > 0 && (
        <div 
          style={{ 
            position: 'fixed', 
            top: 80, 
            right: 24, 
            zIndex: 1000,
            maxWidth: 400
          }}
        >
          {getRiskAlerts().map((alert, index) => (
            <Alert
              key={index}
              message={alert.title}
              description={alert.description}
              type={alert.type}
              showIcon
              closable
              style={{ marginBottom: 8 }}
              action={
                alert.action && (
                  <Button size="small" type="link">
                    {alert.action}
                  </Button>
                )
              }
            />
          ))}
        </div>
      )}
    </div>
  )

  // 生成风险提醒
  function getRiskAlerts() {
    const alerts: Array<{
      title: string
      description: string
      type: 'success' | 'info' | 'warning' | 'error'
      action?: string
    }> = []

    // 大额亏损警告
    if (totalPnl < -totalValue * 0.05) {
      alerts.push({
        title: '亏损警告',
        description: `今日亏损已超过总资产的5%，当前亏损 ${totalPnlPercent.toFixed(2)}%`,
        type: 'error',
        action: '查看详情'
      })
    }

    // 仓位过重警告
    const heavyPositions = positions.filter(p => 
      (p.marketValue / totalValue) > 0.2
    )
    if (heavyPositions.length > 0) {
      alerts.push({
        title: '仓位风险',
        description: `${heavyPositions.length}个持仓超过20%权重，存在集中度风险`,
        type: 'warning',
        action: '调整仓位'
      })
    }

    // 策略异常警告
    const errorStrategies = strategies.filter(s => s.status === 'error')
    if (errorStrategies.length > 0) {
      alerts.push({
        title: '策略异常',
        description: `${errorStrategies.length}个策略运行异常，请检查配置`,
        type: 'warning',
        action: '查看策略'
      })
    }

    return alerts
  }
}

// 生成模拟板块数据
function generateMockSectorData() {
  const sectors = [
    '银行', '保险', '证券', '房地产', '钢铁', '煤炭', '石油',
    '医药', '食品饮料', '电子', '通信', '计算机', '军工',
    '汽车', '家电', '纺织', '化工', '建材', '交通运输', '公用事业'
  ]

  return sectors.map(sector => ({
    name: sector,
    value: Math.floor(Math.random() * 100) + 50,
    change: (Math.random() - 0.5) * 10,
    size: Math.floor(Math.random() * 1000) + 100
  }))
}

// 生成模拟个股热力图数据
function generateMockStockHeatmap() {
  const stocks = [
    { symbol: '000001.SZ', name: '平安银行' },
    { symbol: '600036.SH', name: '招商银行' },
    { symbol: '000002.SZ', name: '万科A' },
    { symbol: '600519.SH', name: '贵州茅台' },
    { symbol: '000858.SZ', name: '五粮液' },
    { symbol: '600887.SH', name: '伊利股份' },
    { symbol: '002415.SZ', name: '海康威视' },
    { symbol: '600276.SH', name: '恒瑞医药' }
  ]

  return stocks.map(stock => ({
    name: stock.name,
    symbol: stock.symbol,
    value: 10 + Math.random() * 200,
    change: (Math.random() - 0.5) * 10,
    size: Math.floor(Math.random() * 1000000) + 100000
  }))
}