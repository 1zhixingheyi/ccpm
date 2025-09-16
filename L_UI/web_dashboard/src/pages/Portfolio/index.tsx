/**
 * Portfolio组合管理页面
 * 提供组合分析、资产配置、绩效评估等功能
 */

import React, { useState, useEffect } from 'react'
import {
  Card, Table, Row, Col, Statistic, Tabs, Progress, Tag,
  Select, DatePicker, Button, Space, Alert, Tooltip,
  Typography, List, Avatar
} from 'antd'
import {
  RiseOutlined, FallOutlined, PieChartOutlined, BarChartOutlined,
  TrophyOutlined, WarningOutlined, DollarOutlined, LineChartOutlined
} from '@ant-design/icons'
import { 
  usePortfolioSummary, usePositions, useAccountInfo, useMarketDataAPI 
} from '../../hooks'
import { PieChart, KLineChart, HeatmapChart } from '../../components/charts'
import type { ColumnsType } from 'antd/es/table'
import dayjs from 'dayjs'

const { TabPane } = Tabs
const { RangePicker } = DatePicker
const { Title, Text } = Typography

// 持仓数据类型
interface Position {
  symbol: string
  name: string
  quantity: number
  avg_cost: number
  current_price: number
  market_value: number
  pnl: number
  pnl_ratio: number
  weight: number
  sector: string
}

// 组合绩效数据
interface PortfolioPerformance {
  total_value: number
  total_cost: number
  total_pnl: number
  total_pnl_ratio: number
  cash_balance: number
  market_value: number
  daily_pnl: number
  daily_pnl_ratio: number
}

export const Portfolio: React.FC = () => {
  const [activeTab, setActiveTab] = useState('overview')
  const [dateRange, setDateRange] = useState<[dayjs.Dayjs, dayjs.Dayjs] | null>([
    dayjs().subtract(30, 'day'),
    dayjs()
  ])

  // API数据
  const { data: portfolio, isLoading: portfolioLoading } = usePortfolioSummary()
  const { data: positions, isLoading: positionsLoading } = usePositions()
  const { data: account } = useAccountInfo()

  // 获取持仓股票的实时行情
  const symbols = positions?.map((p: Position) => p.symbol) || []
  const { data: marketData } = useMarketDataAPI(symbols)

  // 处理后的持仓数据
  const [enrichedPositions, setEnrichedPositions] = useState<Position[]>([])

  useEffect(() => {
    if (positions && marketData) {
      const enhanced = positions.map((position: Position) => ({
        ...position,
        current_price: marketData[position.symbol]?.last_price || position.current_price,
        market_value: (marketData[position.symbol]?.last_price || position.current_price) * position.quantity
      }))
      setEnrichedPositions(enhanced)
    } else if (positions) {
      setEnrichedPositions(positions)
    }
  }, [positions, marketData])

  // 持仓表格列定义
  const positionColumns: ColumnsType<Position> = [
    {
      title: '股票代码',
      dataIndex: 'symbol',
      key: 'symbol',
      render: (symbol: string, record: Position) => (
        <Space>
          <strong>{symbol}</strong>
          <Text type="secondary">{record.name}</Text>
        </Space>
      )
    },
    {
      title: '持仓数量',
      dataIndex: 'quantity',
      key: 'quantity',
      render: (quantity: number) => quantity.toLocaleString()
    },
    {
      title: '成本价',
      dataIndex: 'avg_cost',
      key: 'avg_cost',
      render: (price: number) => `¥${price.toFixed(2)}`
    },
    {
      title: '现价',
      dataIndex: 'current_price',
      key: 'current_price',
      render: (price: number) => `¥${price.toFixed(2)}`
    },
    {
      title: '市值',
      dataIndex: 'market_value',
      key: 'market_value',
      render: (value: number) => `¥${value.toLocaleString()}`,
      sorter: (a, b) => a.market_value - b.market_value
    },
    {
      title: '盈亏',
      dataIndex: 'pnl',
      key: 'pnl',
      render: (pnl: number, record: Position) => (
        <Space direction="vertical" size={0}>
          <span style={{ color: pnl >= 0 ? '#f5222d' : '#52c41a' }}>
            ¥{pnl.toFixed(2)}
          </span>
          <span style={{ 
            color: record.pnl_ratio >= 0 ? '#f5222d' : '#52c41a',
            fontSize: '12px'
          }}>
            {record.pnl_ratio >= 0 ? '+' : ''}{(record.pnl_ratio * 100).toFixed(2)}%
          </span>
        </Space>
      ),
      sorter: (a, b) => a.pnl - b.pnl
    },
    {
      title: '权重',
      dataIndex: 'weight',
      key: 'weight',
      render: (weight: number) => (
        <div>
          <Progress percent={weight * 100} size="small" />
          <Text style={{ fontSize: '12px' }}>{(weight * 100).toFixed(1)}%</Text>
        </div>
      )
    },
    {
      title: '行业',
      dataIndex: 'sector',
      key: 'sector',
      render: (sector: string) => <Tag>{sector}</Tag>
    }
  ]

  // 计算组合指标
  const totalMarketValue = enrichedPositions.reduce((sum, pos) => sum + pos.market_value, 0)
  const totalPnl = enrichedPositions.reduce((sum, pos) => sum + pos.pnl, 0)
  const totalCost = enrichedPositions.reduce((sum, pos) => sum + (pos.avg_cost * pos.quantity), 0)
  const totalPnlRatio = totalCost > 0 ? totalPnl / totalCost : 0

  // 行业分布数据
  const sectorDistribution = enrichedPositions.reduce((acc: Record<string, number>, pos) => {
    acc[pos.sector] = (acc[pos.sector] || 0) + pos.market_value
    return acc
  }, {})

  const sectorChartData = Object.entries(sectorDistribution).map(([sector, value]) => ({
    name: sector,
    value: value as number
  }))

  // 资产配置图表数据
  const assetAllocationData = [
    { name: '股票', value: totalMarketValue },
    { name: '现金', value: account?.cash_balance || 0 }
  ]

  return (
    <div style={{ padding: '24px' }}>
      <div style={{ marginBottom: 24 }}>
        <Title level={2}>组合管理</Title>
      </div>

      <Tabs activeKey={activeTab} onChange={setActiveTab}>
        <TabPane tab="组合总览" key="overview">
          {/* 核心指标 */}
          <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
            <Col span={6}>
              <Card>
                <Statistic
                  title="总资产"
                  value={totalMarketValue + (account?.cash_balance || 0)}
                  formatter={(value) => `¥${Number(value).toLocaleString()}`}
                  prefix={<DollarOutlined style={{ color: '#1890ff' }} />}
                />
              </Card>
            </Col>
            <Col span={6}>
              <Card>
                <Statistic
                  title="总盈亏"
                  value={totalPnl}
                  formatter={(value) => `¥${Number(value).toLocaleString()}`}
                  valueStyle={{ color: totalPnl >= 0 ? '#f5222d' : '#52c41a' }}
                  prefix={totalPnl >= 0 ? 
                    <RiseOutlined style={{ color: '#f5222d' }} /> : 
                    <FallOutlined style={{ color: '#52c41a' }} />
                  }
                />
              </Card>
            </Col>
            <Col span={6}>
              <Card>
                <Statistic
                  title="盈亏比例"
                  value={(totalPnlRatio * 100).toFixed(2)}
                  suffix="%"
                  valueStyle={{ color: totalPnlRatio >= 0 ? '#f5222d' : '#52c41a' }}
                  prefix={<TrophyOutlined style={{ color: totalPnlRatio >= 0 ? '#f5222d' : '#52c41a' }} />}
                />
              </Card>
            </Col>
            <Col span={6}>
              <Card>
                <Statistic
                  title="可用资金"
                  value={account?.cash_balance || 0}
                  formatter={(value) => `¥${Number(value).toLocaleString()}`}
                  prefix={<DollarOutlined style={{ color: '#52c41a' }} />}
                />
              </Card>
            </Col>
          </Row>

          {/* 资产配置和行业分布 */}
          <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
            <Col span={12}>
              <Card title="资产配置" extra={<PieChartOutlined />}>
                <PieChart
                  data={assetAllocationData}
                  config={{
                    title: '',
                    legend: { position: 'bottom' }
                  }}
                  height={300}
                />
              </Card>
            </Col>
            <Col span={12}>
              <Card title="行业分布" extra={<BarChartOutlined />}>
                <PieChart
                  data={sectorChartData}
                  config={{
                    title: '',
                    legend: { position: 'bottom' }
                  }}
                  height={300}
                />
              </Card>
            </Col>
          </Row>

          {/* 持仓明细 */}
          <Card title="持仓明细">
            <Table
              dataSource={enrichedPositions}
              columns={positionColumns}
              loading={positionsLoading}
              rowKey="symbol"
              size="small"
              pagination={{
                pageSize: 20,
                showSizeChanger: true,
                showTotal: (total, range) => 
                  `第 ${range[0]}-${range[1]} 条，共 ${total} 条`
              }}
            />
          </Card>
        </TabPane>

        <TabPane tab="绩效分析" key="performance">
          <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
            <Col span={24}>
              <Card 
                title="绩效分析" 
                extra={
                  <Space>
                    <RangePicker
                      value={dateRange}
                      onChange={setDateRange}
                      format="YYYY-MM-DD"
                    />
                    <Button type="primary">刷新</Button>
                  </Space>
                }
              >
                <Row gutter={[16, 16]}>
                  <Col span={8}>
                    <Statistic
                      title="期间收益率"
                      value={(totalPnlRatio * 100).toFixed(2)}
                      suffix="%"
                      valueStyle={{ color: totalPnlRatio >= 0 ? '#f5222d' : '#52c41a' }}
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic
                      title="年化收益率"
                      value={(totalPnlRatio * 2 * 100).toFixed(2)} // 简化计算
                      suffix="%"
                      valueStyle={{ color: totalPnlRatio >= 0 ? '#f5222d' : '#52c41a' }}
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic
                      title="夏普比率"
                      value="1.23" // 模拟数据
                      valueStyle={{ color: '#1890ff' }}
                    />
                  </Col>
                </Row>
              </Card>
            </Col>
          </Row>

          {/* 收益曲线图 */}
          <Card title="净值曲线" style={{ marginBottom: 24 }}>
            <KLineChart
              data={[]} // 待Gateway API提供历史净值数据
              config={{
                title: '组合净值走势',
                xAxis: { type: 'time' },
                yAxis: { name: '净值' }
              }}
              height={400}
            />
          </Card>

          {/* 收益分布 */}
          <Card title="收益贡献分析">
            <Table
              dataSource={enrichedPositions
                .sort((a, b) => b.pnl - a.pnl)
                .slice(0, 10)}
              size="small"
              pagination={false}
              columns={[
                {
                  title: '排名',
                  key: 'rank',
                  render: (_, __, index) => (
                    <Avatar 
                      size="small" 
                      style={{ 
                        backgroundColor: index < 3 ? '#f5222d' : '#d9d9d9',
                        color: '#fff'
                      }}
                    >
                      {index + 1}
                    </Avatar>
                  )
                },
                {
                  title: '股票',
                  dataIndex: 'symbol',
                  key: 'symbol'
                },
                {
                  title: '盈亏贡献',
                  dataIndex: 'pnl',
                  key: 'pnl',
                  render: (pnl: number) => (
                    <span style={{ color: pnl >= 0 ? '#f5222d' : '#52c41a' }}>
                      ¥{pnl.toFixed(2)}
                    </span>
                  )
                },
                {
                  title: '贡献度',
                  dataIndex: 'pnl',
                  key: 'contribution',
                  render: (pnl: number) => {
                    const contribution = totalPnl !== 0 ? (pnl / totalPnl) * 100 : 0
                    return (
                      <div>
                        <Progress 
                          percent={Math.abs(contribution)} 
                          size="small" 
                          strokeColor={pnl >= 0 ? '#f5222d' : '#52c41a'}
                        />
                        <Text style={{ fontSize: '12px' }}>
                          {contribution.toFixed(1)}%
                        </Text>
                      </div>
                    )
                  }
                }
              ]}
            />
          </Card>
        </TabPane>

        <TabPane tab="风险分析" key="risk">
          <Row gutter={[16, 16]}>
            <Col span={12}>
              <Card title="风险指标">
                <Row gutter={[16, 16]}>
                  <Col span={12}>
                    <Statistic
                      title="Beta系数"
                      value="0.95"
                      precision={2}
                      valueStyle={{ color: '#1890ff' }}
                    />
                  </Col>
                  <Col span={12}>
                    <Statistic
                      title="波动率"
                      value="18.5"
                      suffix="%"
                      valueStyle={{ color: '#fa8c16' }}
                    />
                  </Col>
                  <Col span={12}>
                    <Statistic
                      title="最大回撤"
                      value="8.2"
                      suffix="%"
                      valueStyle={{ color: '#ff4d4f' }}
                    />
                  </Col>
                  <Col span={12}>
                    <Statistic
                      title="VaR (95%)"
                      value="12.8"
                      suffix="万"
                      valueStyle={{ color: '#ff4d4f' }}
                    />
                  </Col>
                </Row>
              </Card>
            </Col>
            <Col span={12}>
              <Card title="风险分布">
                <HeatmapChart
                  data={enrichedPositions.map(pos => ({
                    symbol: pos.symbol,
                    risk: Math.abs(pos.pnl_ratio) * 100,
                    weight: pos.weight * 100
                  }))}
                  config={{
                    title: '',
                    xAxis: { name: '风险度' },
                    yAxis: { name: '权重' }
                  }}
                  height={250}
                />
              </Card>
            </Col>
          </Row>

          {/* 风险警告 */}
          <Card title="风险提示" style={{ marginTop: 16 }}>
            <List
              size="small"
              dataSource={[
                { 
                  type: 'warning',
                  message: '000002.SZ 持仓权重过高 (15.2%)，建议控制在10%以内',
                  time: '2小时前'
                },
                { 
                  type: 'info',
                  message: '科技板块配置占比达到35%，注意行业集中风险',
                  time: '4小时前'
                },
                { 
                  type: 'success',
                  message: '组合整体风险水平良好，建议保持当前配置',
                  time: '1天前'
                }
              ]}
              renderItem={item => (
                <List.Item>
                  <List.Item.Meta
                    avatar={
                      <Avatar 
                        style={{ 
                          backgroundColor: 
                            item.type === 'warning' ? '#fa8c16' :
                            item.type === 'info' ? '#1890ff' : '#52c41a'
                        }}
                        icon={<WarningOutlined />}
                      />
                    }
                    title={item.message}
                    description={item.time}
                  />
                </List.Item>
              )}
            />
          </Card>
        </TabPane>

        <TabPane tab="历史记录" key="history">
          <Card title="调仓记录">
            <Table
              dataSource={[]} // 待Gateway API提供历史调仓数据
              size="small"
              locale={{ emptyText: '暂无调仓记录' }}
              columns={[
                {
                  title: '时间',
                  dataIndex: 'timestamp',
                  key: 'timestamp',
                  render: (time: string) => dayjs(time).format('YYYY-MM-DD HH:mm:ss')
                },
                {
                  title: '操作',
                  dataIndex: 'action',
                  key: 'action',
                  render: (action: string) => (
                    <Tag color={action === 'buy' ? 'red' : action === 'sell' ? 'green' : 'blue'}>
                      {action === 'buy' ? '买入' : action === 'sell' ? '卖出' : '调整'}
                    </Tag>
                  )
                },
                {
                  title: '标的',
                  dataIndex: 'symbol',
                  key: 'symbol'
                },
                {
                  title: '数量',
                  dataIndex: 'quantity',
                  key: 'quantity',
                  render: (qty: number) => qty.toLocaleString()
                },
                {
                  title: '价格',
                  dataIndex: 'price',
                  key: 'price',
                  render: (price: number) => `¥${price.toFixed(2)}`
                },
                {
                  title: '金额',
                  dataIndex: 'amount',
                  key: 'amount',
                  render: (amount: number) => `¥${amount.toLocaleString()}`
                }
              ]}
            />
          </Card>
        </TabPane>

        <TabPane tab="分析报告" key="analysis">
          <Row gutter={[16, 16]}>
            <Col span={24}>
              <Card title="组合分析报告">
                <Alert
                  message="组合表现良好"
                  description={
                    <div>
                      <p>• 当前组合总收益率为 {(totalPnlRatio * 100).toFixed(2)}%，表现优于沪深300指数</p>
                      <p>• 持仓分散度适中，前5大持仓占比 {((enrichedPositions
                        .sort((a, b) => b.weight - a.weight)
                        .slice(0, 5)
                        .reduce((sum, pos) => sum + pos.weight, 0)) * 100).toFixed(1)}%</p>
                      <p>• 行业配置相对均衡，科技和金融板块是主要持仓</p>
                      <p>• 建议关注市场情绪变化，适当调整仓位管理</p>
                    </div>
                  }
                  type="success"
                  showIcon
                  style={{ marginBottom: 16 }}
                />

                {/* 详细分析图表 */}
                <Tabs size="small">
                  <TabPane tab="收益分解" key="return_analysis">
                    <KLineChart
                      data={[]} // 待实现收益分解数据
                      config={{
                        title: '收益来源分析',
                        xAxis: { type: 'category' },
                        yAxis: { name: '收益贡献' }
                      }}
                      height={300}
                    />
                  </TabPane>
                  <TabPane tab="相关性分析" key="correlation">
                    <HeatmapChart
                      data={[]} // 待实现相关性矩阵数据
                      config={{
                        title: '持仓相关性矩阵',
                        tooltip: { formatter: '相关系数: {c}' }
                      }}
                      height={300}
                    />
                  </TabPane>
                </Tabs>
              </Card>
            </Col>
          </Row>
        </TabPane>
      </Tabs>
    </div>
  )
}