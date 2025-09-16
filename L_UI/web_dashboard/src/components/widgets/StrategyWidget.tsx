/**
 * 策略监控组件
 * 实时监控策略运行状态、性能表现、信号生成
 * 支持策略启停、参数调整、性能分析
 */

import React, { useState, useMemo } from 'react'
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
  Progress,
  Tooltip,
  Switch,
  Modal,
  Alert,
  Dropdown,
  Menu
} from 'antd'
import {
  TrophyOutlined,
  PlayCircleOutlined,
  PauseCircleOutlined,
  SettingOutlined,
  LineChartOutlined,
  ExclamationCircleOutlined,
  MoreOutlined,
  EditOutlined,
  DeleteOutlined,
  CopyOutlined,
  BarChartOutlined
} from '@ant-design/icons'
import { Strategy, TradingSignal } from '../../types'
import { useTradingStore, useStrategyStats } from '../../stores/trading'
import { DesignTokens } from '../../styles/design-tokens'

const { Text, Title } = Typography

export interface StrategyWidgetProps {
  height?: number
  showControls?: boolean
  onStrategyEdit?: (strategy: Strategy) => void
  onStrategyDelete?: (strategy: Strategy) => void
  onStrategyClone?: (strategy: Strategy) => void
  className?: string
}

export const StrategyWidget: React.FC<StrategyWidgetProps> = ({
  height = 600,
  showControls = true,
  onStrategyEdit,
  onStrategyDelete,
  onStrategyClone,
  className = ''
}) => {
  const [selectedStrategy, setSelectedStrategy] = useState<Strategy | null>(null)
  const [showPerformanceModal, setShowPerformanceModal] = useState(false)
  const [actionLoading, setActionLoading] = useState<Record<string, boolean>>({})

  const {
    strategies,
    activeStrategies,
    signals,
    activateStrategy,
    deactivateStrategy
  } = useTradingStore()

  const strategyStats = useStrategyStats()

  // 处理策略启停
  const handleStrategyToggle = async (strategy: Strategy) => {
    const isActive = activeStrategies.includes(strategy.id)
    setActionLoading({ [strategy.id]: true })

    try {
      if (isActive) {
        await deactivateStrategy(strategy.id)
      } else {
        await activateStrategy(strategy.id)
      }
    } catch (error) {
      console.error('策略操作失败:', error)
    } finally {
      setActionLoading({ [strategy.id]: false })
    }
  }

  // 策略表格列定义
  const columns = [
    {
      title: '策略名称',
      dataIndex: 'name',
      width: 200,
      render: (name: string, record: Strategy) => (
        <div>
          <div>
            <Text strong>{name}</Text>
            <Tag 
              color={getStrategyTypeColor(record.type)}
              style={{ marginLeft: 8 }}
            >
              {getStrategyTypeName(record.type)}
            </Tag>
          </div>
          <div>
            <Text type="secondary" style={{ fontSize: 12 }}>
              {record.symbols.slice(0, 3).join(', ')}
              {record.symbols.length > 3 && ` +${record.symbols.length - 3}`}
            </Text>
          </div>
        </div>
      )
    },
    {
      title: '状态',
      dataIndex: 'status',
      width: 100,
      render: (status: string, record: Strategy) => {
        const isActive = activeStrategies.includes(record.id)
        return (
          <Space direction="vertical" size={4}>
            <Tag color={getStatusColor(status)}>
              {getStatusText(status)}
            </Tag>
            {showControls && (
              <Switch
                size="small"
                checked={isActive}
                loading={actionLoading[record.id]}
                onChange={() => handleStrategyToggle(record)}
                checkedChildren="ON"
                unCheckedChildren="OFF"
              />
            )}
          </Space>
        )
      }
    },
    {
      title: '收益率',
      width: 120,
      render: (_, record: Strategy) => (
        <Space direction="vertical" size={0}>
          <Text
            style={{ 
              color: record.performance.totalReturn >= 0 
                ? DesignTokens.colors.up 
                : DesignTokens.colors.down,
              fontFamily: DesignTokens.typography.fontFamily.number
            }}
          >
            {record.performance.totalReturn >= 0 ? '+' : ''}
            {record.performance.totalReturn.toFixed(2)}%
          </Text>
          <Text type="secondary" style={{ fontSize: 12 }}>
            年化: {record.performance.annualizedReturn.toFixed(1)}%
          </Text>
        </Space>
      )
    },
    {
      title: '夏普比率',
      dataIndex: ['performance', 'sharpeRatio'],
      width: 100,
      align: 'right' as const,
      render: (ratio: number) => (
        <Text
          style={{
            color: ratio > 1 ? DesignTokens.colors.up : 
                  ratio > 0.5 ? DesignTokens.colors.warning : 
                  DesignTokens.colors.down,
            fontFamily: DesignTokens.typography.fontFamily.number
          }}
        >
          {ratio.toFixed(2)}
        </Text>
      )
    },
    {
      title: '最大回撤',
      dataIndex: ['performance', 'maxDrawdown'],
      width: 100,
      align: 'right' as const,
      render: (drawdown: number) => (
        <Text
          style={{
            color: Math.abs(drawdown) > 10 ? DesignTokens.colors.error : 
                  Math.abs(drawdown) > 5 ? DesignTokens.colors.warning : 
                  DesignTokens.colors.success
          }}
        >
          {drawdown.toFixed(2)}%
        </Text>
      )
    },
    {
      title: '胜率',
      dataIndex: ['performance', 'winRate'],
      width: 100,
      align: 'right' as const,
      render: (winRate: number) => (
        <div>
          <Text>{winRate.toFixed(1)}%</Text>
          <div>
            <Progress
              percent={winRate}
              size="small"
              strokeColor={
                winRate > 60 ? DesignTokens.colors.success :
                winRate > 40 ? DesignTokens.colors.warning :
                DesignTokens.colors.error
              }
              showInfo={false}
            />
          </div>
        </div>
      )
    },
    ...(showControls ? [{
      title: '操作',
      width: 100,
      render: (_, record: Strategy) => {
        const menuItems = [
          {
            key: 'edit',
            icon: <EditOutlined />,
            label: '编辑策略',
            onClick: () => onStrategyEdit?.(record)
          },
          {
            key: 'clone',
            icon: <CopyOutlined />,
            label: '克隆策略',
            onClick: () => onStrategyClone?.(record)
          },
          {
            key: 'performance',
            icon: <BarChartOutlined />,
            label: '查看详情',
            onClick: () => {
              setSelectedStrategy(record)
              setShowPerformanceModal(true)
            }
          },
          { type: 'divider' },
          {
            key: 'delete',
            icon: <DeleteOutlined />,
            label: '删除策略',
            danger: true,
            onClick: () => {
              Modal.confirm({
                title: '删除策略确认',
                icon: <ExclamationCircleOutlined />,
                content: `确定要删除策略 "${record.name}" 吗？此操作不可恢复。`,
                okText: '确认删除',
                okType: 'danger',
                cancelText: '取消',
                onOk: () => onStrategyDelete?.(record)
              })
            }
          }
        ]

        return (
          <Dropdown
            menu={{ items: menuItems }}
            trigger={['click']}
            placement="bottomRight"
          >
            <Button type="text" icon={<MoreOutlined />} />
          </Dropdown>
        )
      }
    }] : [])
  ]

  // 最新交易信号
  const recentSignals = useMemo(() => {
    return signals
      .sort((a, b) => new Date(b.timestamp).getTime() - new Date(a.timestamp).getTime())
      .slice(0, 5)
  }, [signals])

  return (
    <div className={`strategy-widget ${className}`}>
      {/* 策略概览统计 */}
      <Row gutter={16} style={{ marginBottom: 16 }}>
        <Col span={6}>
          <Card size="small">
            <Statistic
              title="总策略数"
              value={strategyStats.totalStrategies}
              prefix={<TrophyOutlined />}
              valueStyle={{ fontSize: 20 }}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card size="small">
            <Statistic
              title="运行中"
              value={strategyStats.activeCount}
              prefix={<PlayCircleOutlined />}
              valueStyle={{ color: DesignTokens.colors.success, fontSize: 20 }}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card size="small">
            <Statistic
              title="平均收益"
              value={strategyStats.avgPerformance}
              suffix="%"
              precision={1}
              valueStyle={{ 
                color: strategyStats.avgPerformance >= 0 
                  ? DesignTokens.colors.up 
                  : DesignTokens.colors.down,
                fontSize: 20
              }}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card size="small">
            <Statistic
              title="异常策略"
              value={strategyStats.errorCount}
              prefix={<ExclamationCircleOutlined />}
              valueStyle={{ 
                color: strategyStats.errorCount > 0 
                  ? DesignTokens.colors.error 
                  : DesignTokens.colors.success,
                fontSize: 20
              }}
            />
          </Card>
        </Col>
      </Row>

      <Row gutter={16}>
        {/* 策略列表 */}
        <Col span={16}>
          <Card
            title={
              <Space>
                <TrophyOutlined />
                策略列表
              </Space>
            }
            size="small"
          >
            <Table
              dataSource={strategies}
              columns={columns}
              rowKey="id"
              size="small"
              pagination={false}
              scroll={{ y: height - 200 }}
            />
          </Card>
        </Col>

        {/* 最新信号 */}
        <Col span={8}>
          <Card
            title={
              <Space>
                <LineChartOutlined />
                最新信号
              </Space>
            }
            size="small"
          >
            <div style={{ height: height - 200, overflow: 'auto' }}>
              {recentSignals.map((signal, index) => (
                <div key={index} className="signal-item" style={{ marginBottom: 12 }}>
                  <Row align="middle">
                    <Col flex="auto">
                      <div>
                        <Text strong>{signal.symbol}</Text>
                        <Tag 
                          color={getSignalColor(signal.signal)}
                          style={{ marginLeft: 8 }}
                        >
                          {getSignalText(signal.signal)}
                        </Tag>
                      </div>
                      <div>
                        <Text type="secondary" style={{ fontSize: 12 }}>
                          {new Date(signal.timestamp).toLocaleTimeString()}
                        </Text>
                        <Text type="secondary" style={{ fontSize: 12, marginLeft: 8 }}>
                          强度: {signal.strength}%
                        </Text>
                      </div>
                    </Col>
                    <Col>
                      <Text 
                        style={{ 
                          fontFamily: DesignTokens.typography.fontFamily.number,
                          fontSize: 14
                        }}
                      >
                        ¥{signal.price.toFixed(2)}
                      </Text>
                    </Col>
                  </Row>
                  
                  {signal.reason && (
                    <div style={{ marginTop: 4 }}>
                      <Text type="secondary" style={{ fontSize: 12 }}>
                        {signal.reason}
                      </Text>
                    </div>
                  )}
                </div>
              ))}
              
              {recentSignals.length === 0 && (
                <div style={{ textAlign: 'center', padding: '40px 0' }}>
                  <LineChartOutlined 
                    style={{ fontSize: 32, color: DesignTokens.colors.text.secondary }} 
                  />
                  <div style={{ marginTop: 8 }}>
                    <Text type="secondary">暂无交易信号</Text>
                  </div>
                </div>
              )}
            </div>
          </Card>
        </Col>
      </Row>

      {/* 策略性能详情对话框 */}
      <Modal
        title={`策略详情 - ${selectedStrategy?.name}`}
        open={showPerformanceModal}
        onCancel={() => setShowPerformanceModal(false)}
        width={800}
        footer={[
          <Button key="close" onClick={() => setShowPerformanceModal(false)}>
            关闭
          </Button>
        ]}
      >
        {selectedStrategy && (
          <div>
            {/* 基础信息 */}
            <Row gutter={16} style={{ marginBottom: 16 }}>
              <Col span={12}>
                <div>
                  <Text strong>策略类型:</Text>
                  <Text style={{ marginLeft: 8 }}>{getStrategyTypeName(selectedStrategy.type)}</Text>
                </div>
                <div style={{ marginTop: 8 }}>
                  <Text strong>创建时间:</Text>
                  <Text style={{ marginLeft: 8 }}>
                    {new Date(selectedStrategy.createdAt).toLocaleDateString()}
                  </Text>
                </div>
                <div style={{ marginTop: 8 }}>
                  <Text strong>适用股票:</Text>
                  <div style={{ marginTop: 4 }}>
                    {selectedStrategy.symbols.map(symbol => (
                      <Tag key={symbol} style={{ margin: '2px' }}>{symbol}</Tag>
                    ))}
                  </div>
                </div>
              </Col>
              <Col span={12}>
                <div>
                  <Text strong>策略描述:</Text>
                </div>
                <div style={{ marginTop: 4 }}>
                  <Text type="secondary">{selectedStrategy.description}</Text>
                </div>
              </Col>
            </Row>

            <Divider />

            {/* 性能指标 */}
            <Title level={5}>性能表现</Title>
            <Row gutter={16}>
              <Col span={8}>
                <Statistic
                  title="总收益率"
                  value={selectedStrategy.performance.totalReturn}
                  suffix="%"
                  precision={2}
                  valueStyle={{
                    color: selectedStrategy.performance.totalReturn >= 0 
                      ? DesignTokens.colors.up 
                      : DesignTokens.colors.down
                  }}
                />
              </Col>
              <Col span={8}>
                <Statistic
                  title="年化收益率"
                  value={selectedStrategy.performance.annualizedReturn}
                  suffix="%"
                  precision={2}
                  valueStyle={{
                    color: selectedStrategy.performance.annualizedReturn >= 0 
                      ? DesignTokens.colors.up 
                      : DesignTokens.colors.down
                  }}
                />
              </Col>
              <Col span={8}>
                <Statistic
                  title="夏普比率"
                  value={selectedStrategy.performance.sharpeRatio}
                  precision={2}
                  valueStyle={{
                    color: selectedStrategy.performance.sharpeRatio > 1 
                      ? DesignTokens.colors.up 
                      : DesignTokens.colors.warning
                  }}
                />
              </Col>
            </Row>

            <Row gutter={16} style={{ marginTop: 16 }}>
              <Col span={8}>
                <Statistic
                  title="最大回撤"
                  value={Math.abs(selectedStrategy.performance.maxDrawdown)}
                  suffix="%"
                  precision={2}
                  valueStyle={{
                    color: Math.abs(selectedStrategy.performance.maxDrawdown) > 10 
                      ? DesignTokens.colors.error 
                      : DesignTokens.colors.warning
                  }}
                />
              </Col>
              <Col span={8}>
                <Statistic
                  title="胜率"
                  value={selectedStrategy.performance.winRate}
                  suffix="%"
                  precision={1}
                  valueStyle={{
                    color: selectedStrategy.performance.winRate > 50 
                      ? DesignTokens.colors.success 
                      : DesignTokens.colors.error
                  }}
                />
              </Col>
              <Col span={8}>
                <Statistic
                  title="盈亏比"
                  value={selectedStrategy.performance.profitFactor}
                  precision={2}
                  valueStyle={{
                    color: selectedStrategy.performance.profitFactor > 1 
                      ? DesignTokens.colors.success 
                      : DesignTokens.colors.error
                  }}
                />
              </Col>
            </Row>

            {/* 参数配置 */}
            <Divider />
            <Title level={5}>参数配置</Title>
            <div className="strategy-parameters">
              {Object.entries(selectedStrategy.parameters).map(([key, value]) => (
                <Tag key={key} color="blue" style={{ margin: '2px' }}>
                  {key}: {Array.isArray(value) ? value.join('-') : String(value)}
                </Tag>
              ))}
            </div>
          </div>
        )}
      </Modal>
    </div>
  )
}

// 获取策略类型颜色
function getStrategyTypeColor(type: string): string {
  const colors = {
    'trend': 'blue',
    'mean_reversion': 'green', 
    'momentum': 'orange',
    'arbitrage': 'purple'
  }
  return colors[type as keyof typeof colors] || 'default'
}

// 获取策略类型名称
function getStrategyTypeName(type: string): string {
  const names = {
    'trend': '趋势',
    'mean_reversion': '均值回归',
    'momentum': '动量',
    'arbitrage': '套利'
  }
  return names[type as keyof typeof names] || type
}

// 获取状态颜色
function getStatusColor(status: string): string {
  const colors = {
    'active': 'success',
    'inactive': 'default',
    'paused': 'warning',
    'error': 'error'
  }
  return colors[status as keyof typeof colors] || 'default'
}

// 获取状态文本
function getStatusText(status: string): string {
  const texts = {
    'active': '运行中',
    'inactive': '已停止',
    'paused': '已暂停',
    'error': '异常'
  }
  return texts[status as keyof typeof texts] || status
}

// 获取信号颜色
function getSignalColor(signal: string): string {
  const colors = {
    'buy': 'red',
    'sell': 'green',
    'hold': 'orange'
  }
  return colors[signal as keyof typeof colors] || 'default'
}

// 获取信号文本
function getSignalText(signal: string): string {
  const texts = {
    'buy': '买入',
    'sell': '卖出',
    'hold': '持有'
  }
  return texts[signal as keyof typeof texts] || signal
}