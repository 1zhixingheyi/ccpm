/**
 * 持仓管理组件
 * 显示当前持仓情况、盈亏统计、仓位分析
 * 支持持仓调整、风险监控、快速平仓等功能
 */

import React, { useState, useMemo } from 'react'
import {
  Card,
  Table,
  Space,
  Typography,
  Progress,
  Button,
  Row,
  Col,
  Statistic,
  Tag,
  Tooltip,
  Modal,
  message,
  Divider
} from 'antd'
import {
  PieChartOutlined,
  RiseOutlined,
  FallOutlined,
  ExclamationCircleOutlined,
  DollarOutlined,
  PercentageOutlined,
  CloseOutlined,
  EditOutlined,
  WarningOutlined
} from '@ant-design/icons'
import { Position } from '../../types'
import { useTradingStore, usePositionStats } from '../../stores/trading'
import { DesignTokens } from '../../styles/design-tokens'
import { PieChart } from '../charts/PieChart'

const { Text, Title } = Typography

export interface PositionWidgetProps {
  height?: number
  showControls?: boolean
  onPositionEdit?: (position: Position) => void
  onPositionClose?: (position: Position) => void
  className?: string
}

export const PositionWidget: React.FC<PositionWidgetProps> = ({
  height = 500,
  showControls = true,
  onPositionEdit,
  onPositionClose,
  className = ''
}) => {
  const [selectedRows, setSelectedRows] = useState<Position[]>([])
  const [showCloseModal, setShowCloseModal] = useState(false)
  const [closingPosition, setClosingPosition] = useState<Position | null>(null)

  const { positions, totalValue, availableCash, totalPnl, totalPnlPercent } = useTradingStore()
  const positionStats = usePositionStats()

  // 持仓数据处理
  const processedPositions = useMemo(() => {
    return positions.map(position => ({
      ...position,
      weight: (position.marketValue / totalValue) * 100, // 仓位权重
      riskLevel: calculateRiskLevel(position), // 风险等级
      suggestion: generatePositionSuggestion(position) // 操作建议
    }))
  }, [positions, totalValue])

  // 持仓分布数据（用于饼图）
  const positionDistribution = useMemo(() => {
    return positions.map(position => ({
      name: position.name,
      value: position.marketValue,
      change: position.pnlPercent
    }))
  }, [positions])

  // 表格列定义
  const columns = [
    {
      title: '股票',
      dataIndex: 'symbol',
      width: 120,
      render: (symbol: string, record: Position) => (
        <div>
          <div>
            <Text strong>{symbol}</Text>
          </div>
          <div>
            <Text type="secondary" style={{ fontSize: 12 }}>
              {record.name}
            </Text>
          </div>
        </div>
      )
    },
    {
      title: '数量',
      dataIndex: 'quantity',
      width: 100,
      align: 'right' as const,
      render: (quantity: number) => (
        <Text style={{ fontFamily: DesignTokens.typography.fontFamily.number }}>
          {quantity.toLocaleString()}
        </Text>
      )
    },
    {
      title: '成本价',
      dataIndex: 'avgPrice',
      width: 100,
      align: 'right' as const,
      render: (price: number) => (
        <Text style={{ fontFamily: DesignTokens.typography.fontFamily.number }}>
          ¥{price.toFixed(2)}
        </Text>
      )
    },
    {
      title: '现价',
      dataIndex: 'currentPrice',
      width: 100,
      align: 'right' as const,
      render: (price: number, record: Position) => (
        <Text 
          style={{ 
            color: price >= record.avgPrice ? DesignTokens.colors.up : DesignTokens.colors.down,
            fontFamily: DesignTokens.typography.fontFamily.number
          }}
        >
          ¥{price.toFixed(2)}
        </Text>
      )
    },
    {
      title: '市值',
      dataIndex: 'marketValue',
      width: 120,
      align: 'right' as const,
      render: (value: number, record: any) => (
        <div>
          <Text style={{ fontFamily: DesignTokens.typography.fontFamily.number }}>
            ¥{value.toLocaleString()}
          </Text>
          <div>
            <Text type="secondary" style={{ fontSize: 12 }}>
              {record.weight.toFixed(1)}%
            </Text>
          </div>
        </div>
      )
    },
    {
      title: '盈亏',
      width: 120,
      align: 'right' as const,
      render: (_, record: Position) => (
        <Space direction="vertical" size={0}>
          <Text
            style={{ 
              color: record.pnl >= 0 ? DesignTokens.colors.up : DesignTokens.colors.down,
              fontFamily: DesignTokens.typography.fontFamily.number
            }}
          >
            {record.pnl >= 0 ? '+' : ''}¥{record.pnl.toFixed(2)}
          </Text>
          <Text
            style={{ 
              color: record.pnl >= 0 ? DesignTokens.colors.up : DesignTokens.colors.down,
              fontSize: 12
            }}
          >
            {record.pnlPercent >= 0 ? '+' : ''}{record.pnlPercent.toFixed(2)}%
          </Text>
        </Space>
      )
    },
    {
      title: '风险',
      width: 100,
      align: 'center' as const,
      render: (_, record: any) => {
        const { level, color } = record.riskLevel
        return (
          <Tooltip title={record.suggestion}>
            <Tag color={color}>{level}</Tag>
          </Tooltip>
        )
      }
    },
    ...(showControls ? [{
      title: '操作',
      width: 120,
      render: (_, record: Position) => (
        <Space size="small">
          <Tooltip title="编辑持仓">
            <Button
              type="text"
              size="small"
              icon={<EditOutlined />}
              onClick={() => onPositionEdit?.(record)}
            />
          </Tooltip>
          <Tooltip title="平仓">
            <Button
              type="text"
              size="small"
              danger
              icon={<CloseOutlined />}
              onClick={() => {
                setClosingPosition(record)
                setShowCloseModal(true)
              }}
            />
          </Tooltip>
        </Space>
      )
    }] : [])
  ]

  // 批量平仓确认
  const handleBatchClose = () => {
    if (selectedRows.length === 0) {
      message.warning('请选择要平仓的持仓')
      return
    }

    Modal.confirm({
      title: '批量平仓确认',
      icon: <ExclamationCircleOutlined />,
      content: `确定要平仓选中的 ${selectedRows.length} 个持仓吗？`,
      okText: '确认平仓',
      okType: 'danger',
      cancelText: '取消',
      onOk: () => {
        selectedRows.forEach(position => {
          onPositionClose?.(position)
        })
        setSelectedRows([])
        message.success('批量平仓指令已发送')
      }
    })
  }

  // 单个平仓确认
  const handleSingleClose = () => {
    if (!closingPosition) return

    Modal.confirm({
      title: '平仓确认',
      icon: <ExclamationCircleOutlined />,
      content: (
        <div>
          <div>确定要平仓 <Text strong>{closingPosition.symbol} {closingPosition.name}</Text> 吗？</div>
          <Divider />
          <Row gutter={16}>
            <Col span={12}>
              <Text type="secondary">持仓数量:</Text>
            </Col>
            <Col span={12}>
              <Text>{closingPosition.quantity}股</Text>
            </Col>
            <Col span={12}>
              <Text type="secondary">当前市值:</Text>
            </Col>
            <Col span={12}>
              <Text>¥{closingPosition.marketValue.toLocaleString()}</Text>
            </Col>
            <Col span={12}>
              <Text type="secondary">预计盈亏:</Text>
            </Col>
            <Col span={12}>
              <Text style={{ 
                color: closingPosition.pnl >= 0 ? DesignTokens.colors.up : DesignTokens.colors.down 
              }}>
                {closingPosition.pnl >= 0 ? '+' : ''}¥{closingPosition.pnl.toFixed(2)}
              </Text>
            </Col>
          </Row>
        </div>
      ),
      okText: '确认平仓',
      okType: 'danger',
      cancelText: '取消',
      onOk: () => {
        onPositionClose?.(closingPosition)
        setClosingPosition(null)
        setShowCloseModal(false)
        message.success('平仓指令已发送')
      },
      onCancel: () => {
        setClosingPosition(null)
        setShowCloseModal(false)
      }
    })
  }

  return (
    <Card
      title={
        <Space>
          <PieChartOutlined />
          持仓管理
          <Tag color={totalPnl >= 0 ? 'red' : 'green'}>
            {positions.length}个持仓
          </Tag>
        </Space>
      }
      extra={
        showControls && selectedRows.length > 0 && (
          <Button
            danger
            size="small"
            icon={<CloseOutlined />}
            onClick={handleBatchClose}
          >
            批量平仓 ({selectedRows.length})
          </Button>
        )
      }
      className={`position-widget ${className}`}
    >
      {/* 持仓统计概览 */}
      <Row gutter={16} style={{ marginBottom: 16 }}>
        <Col span={6}>
          <Statistic
            title="总市值"
            value={totalValue}
            formatter={(value) => `¥${Number(value).toLocaleString()}`}
            valueStyle={{ fontSize: 16 }}
          />
        </Col>
        <Col span={6}>
          <Statistic
            title="可用资金"
            value={availableCash}
            formatter={(value) => `¥${Number(value).toLocaleString()}`}
            valueStyle={{ fontSize: 16 }}
          />
        </Col>
        <Col span={6}>
          <Statistic
            title="总盈亏"
            value={totalPnl}
            formatter={(value) => `¥${Number(value).toLocaleString()}`}
            valueStyle={{ 
              color: totalPnl >= 0 ? DesignTokens.colors.up : DesignTokens.colors.down,
              fontSize: 16 
            }}
            prefix={totalPnl >= 0 ? <RiseOutlined /> : <FallOutlined />}
          />
        </Col>
        <Col span={6}>
          <Statistic
            title="盈亏比例"
            value={totalPnlPercent}
            formatter={(value) => `${Number(value).toFixed(2)}%`}
            valueStyle={{ 
              color: totalPnlPercent >= 0 ? DesignTokens.colors.up : DesignTokens.colors.down,
              fontSize: 16 
            }}
            suffix="%"
          />
        </Col>
      </Row>

      {/* 快速统计 */}
      <Row gutter={16} style={{ marginBottom: 16 }}>
        <Col span={8}>
          <div className="quick-stat">
            <Text type="secondary">盈利持仓</Text>
            <div>
              <Text style={{ color: DesignTokens.colors.up, fontSize: 18, fontWeight: 600 }}>
                {positionStats.profitablePositions}
              </Text>
              <Text type="secondary"> / {positionStats.totalPositions}</Text>
            </div>
          </div>
        </Col>
        <Col span={8}>
          <div className="quick-stat">
            <Text type="secondary">亏损持仓</Text>
            <div>
              <Text style={{ color: DesignTokens.colors.down, fontSize: 18, fontWeight: 600 }}>
                {positionStats.losingPositions}
              </Text>
              <Text type="secondary"> / {positionStats.totalPositions}</Text>
            </div>
          </div>
        </Col>
        <Col span={8}>
          <div className="quick-stat">
            <Text type="secondary">仓位使用率</Text>
            <div>
              <Progress 
                percent={((totalValue - availableCash) / totalValue) * 100}
                strokeColor={{
                  '0%': DesignTokens.colors.success,
                  '70%': DesignTokens.colors.warning,
                  '90%': DesignTokens.colors.error
                }}
                size="small"
              />
            </div>
          </div>
        </Col>
      </Row>

      <Row gutter={16}>
        {/* 持仓列表 */}
        <Col span={16}>
          <Title level={5}>持仓明细</Title>
          <Table
            dataSource={processedPositions}
            columns={columns}
            rowKey="symbol"
            size="small"
            pagination={false}
            scroll={{ y: height - 300 }}
            rowSelection={showControls ? {
              selectedRowKeys: selectedRows.map(row => row.symbol),
              onChange: (_, rows) => setSelectedRows(rows),
              getCheckboxProps: (record) => ({
                disabled: record.quantity <= 0
              })
            } : undefined}
            locale={{
              emptyText: (
                <div style={{ padding: '40px', textAlign: 'center' }}>
                  <PieChartOutlined 
                    style={{ fontSize: 48, color: DesignTokens.colors.text.secondary }} 
                  />
                  <div style={{ marginTop: 16 }}>
                    <Text type="secondary">暂无持仓</Text>
                  </div>
                  <div style={{ marginTop: 8 }}>
                    <Text type="secondary" style={{ fontSize: 12 }}>
                      开始交易建立您的第一个持仓
                    </Text>
                  </div>
                </div>
              )
            }}
          />
        </Col>

        {/* 持仓分布饼图 */}
        <Col span={8}>
          <Title level={5}>持仓分布</Title>
          {positions.length > 0 ? (
            <PieChart
              data={positionDistribution}
              height={height - 300}
              chartType="doughnut"
              centerText={{
                title: `${positions.length}`,
                subtitle: '个持仓'
              }}
              onItemClick={(item) => {
                const position = positions.find(p => p.name === item.name)
                if (position) {
                  onPositionEdit?.(position)
                }
              }}
            />
          ) : (
            <div style={{ 
              height: height - 300, 
              display: 'flex', 
              alignItems: 'center', 
              justifyContent: 'center' 
            }}>
              <Text type="secondary">暂无持仓数据</Text>
            </div>
          )}
        </Col>
      </Row>

      {/* 平仓确认对话框 */}
      <Modal
        title="平仓确认"
        open={showCloseModal}
        onCancel={() => setShowCloseModal(false)}
        footer={null}
      >
        {closingPosition && (
          <div>
            <div>即将平仓 {closingPosition.symbol} {closingPosition.name}</div>
            {/* 平仓详情内容 */}
            <Button 
              type="primary" 
              danger 
              onClick={handleSingleClose}
              style={{ marginTop: 16 }}
            >
              确认平仓
            </Button>
          </div>
        )}
      </Modal>
    </Card>
  )
}

// 计算持仓风险等级
function calculateRiskLevel(position: Position): { level: string; color: string; score: number } {
  let score = 0
  
  // 盈亏风险
  if (position.pnlPercent < -10) score += 3
  else if (position.pnlPercent < -5) score += 2
  else if (position.pnlPercent < 0) score += 1

  // 仓位集中度风险
  const weight = (position.marketValue / 1000000) // 假设总资产100万
  if (weight > 30) score += 3
  else if (weight > 20) score += 2
  else if (weight > 10) score += 1

  // 波动性风险 (简化处理)
  const volatility = Math.abs(position.pnlPercent) / 10
  if (volatility > 2) score += 2
  else if (volatility > 1) score += 1

  if (score >= 5) {
    return { level: '高风险', color: 'red', score }
  } else if (score >= 3) {
    return { level: '中风险', color: 'orange', score }
  } else if (score >= 1) {
    return { level: '低风险', color: 'yellow', score }
  } else {
    return { level: '安全', color: 'green', score }
  }
}

// 生成持仓建议
function generatePositionSuggestion(position: Position): string {
  const { pnlPercent } = position
  const weight = (position.marketValue / 1000000) * 100 // 假设总资产100万

  if (pnlPercent < -15) {
    return '考虑止损'
  } else if (pnlPercent > 20) {
    return '考虑止盈'
  } else if (weight > 30) {
    return '仓位过重，建议减仓'
  } else if (weight < 5 && pnlPercent > 5) {
    return '表现良好，可适当加仓'
  } else {
    return '持有观察'
  }
}

// 持仓组件工具函数
export const positionWidgetUtils = {
  // 计算仓位权重
  calculateWeight: (positions: Position[], totalValue: number) => {
    return positions.map(position => ({
      ...position,
      weight: (position.marketValue / totalValue) * 100
    }))
  },

  // 识别风险持仓
  identifyRiskPositions: (positions: Position[]): {
    highRisk: Position[]
    overWeight: Position[]
    lossyCut: Position[]
  } => {
    const totalValue = positions.reduce((sum, p) => sum + p.marketValue, 0)
    
    return {
      highRisk: positions.filter(p => calculateRiskLevel(p).score >= 5),
      overWeight: positions.filter(p => (p.marketValue / totalValue) > 0.2),
      lossyCut: positions.filter(p => p.pnlPercent < -10)
    }
  },

  // 优化持仓建议
  generateOptimizationSuggestions: (positions: Position[]): Array<{
    type: 'reduce' | 'increase' | 'close' | 'hold'
    symbol: string
    reason: string
    priority: 'high' | 'medium' | 'low'
  }> => {
    const suggestions = []
    const totalValue = positions.reduce((sum, p) => sum + p.marketValue, 0)

    for (const position of positions) {
      const weight = (position.marketValue / totalValue) * 100
      const { pnlPercent } = position

      if (pnlPercent < -15) {
        suggestions.push({
          type: 'close' as const,
          symbol: position.symbol,
          reason: '亏损过大，建议止损',
          priority: 'high' as const
        })
      } else if (weight > 25) {
        suggestions.push({
          type: 'reduce' as const,
          symbol: position.symbol,
          reason: '仓位过重，建议减仓',
          priority: 'high' as const
        })
      } else if (pnlPercent > 25) {
        suggestions.push({
          type: 'reduce' as const,
          symbol: position.symbol,
          reason: '收益较高，建议止盈',
          priority: 'medium' as const
        })
      } else if (weight < 5 && pnlPercent > 10) {
        suggestions.push({
          type: 'increase' as const,
          symbol: position.symbol,
          reason: '表现优秀，可考虑加仓',
          priority: 'low' as const
        })
      }
    }

    return suggestions.sort((a, b) => {
      const priorityOrder = { 'high': 3, 'medium': 2, 'low': 1 }
      return priorityOrder[b.priority] - priorityOrder[a.priority]
    })
  }
}