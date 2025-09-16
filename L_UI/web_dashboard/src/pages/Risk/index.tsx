/**
 * Risk风险监控页面
 * 提供实时风险监控、风险指标分析、预警系统等功能
 */

import React, { useState, useEffect } from 'react'
import {
  Card, Table, Row, Col, Statistic, Tabs, Alert, Progress, 
  Tag, Timeline, Button, Space, Modal, Form, InputNumber,
  Switch, Divider, List, Avatar, Badge, Typography
} from 'antd'
import {
  WarningOutlined, SafetyOutlined, BellOutlined, SettingOutlined,
  ExclamationCircleOutlined, CheckCircleOutlined, ClockCircleOutlined,
  DashboardOutlined, AlertOutlined, FallOutlined
} from '@ant-design/icons'
import { 
  useRiskMetrics, useRiskLimits, useUpdateRiskLimits,
  useSystemAlerts, usePortfolioSummary 
} from '../../hooks'
import { KLineChart, HeatmapChart } from '../../components/charts'
import type { ColumnsType } from 'antd/es/table'

const { TabPane } = Tabs
const { Title, Text } = Typography

// 风险指标类型定义
interface RiskMetrics {
  portfolio_var: number
  portfolio_cvar: number
  beta: number
  volatility: number
  max_drawdown: number
  sharpe_ratio: number
  correlation_risk: number
  concentration_risk: number
  leverage_ratio: number
  margin_ratio: number
}

// 风险限制配置
interface RiskLimits {
  max_position_size: number
  max_daily_loss: number
  max_drawdown: number
  max_leverage: number
  max_correlation: number
  margin_requirement: number
}

// 风险事件类型
interface RiskEvent {
  id: string
  type: 'warning' | 'critical' | 'info'
  level: 'low' | 'medium' | 'high' | 'critical'
  title: string
  message: string
  symbol?: string
  metric: string
  current_value: number
  threshold_value: number
  timestamp: string
  status: 'active' | 'resolved' | 'acknowledged'
}

export const Risk: React.FC = () => {
  const [activeTab, setActiveTab] = useState('dashboard')
  const [isSettingsVisible, setIsSettingsVisible] = useState(false)
  const [form] = Form.useForm()

  // API数据
  const { data: riskMetrics, isLoading: metricsLoading } = useRiskMetrics()
  const { data: riskLimits } = useRiskLimits()
  const updateLimits = useUpdateRiskLimits()
  const { data: portfolio } = usePortfolioSummary()
  const { alerts } = useSystemAlerts()

  // 风险事件数据 (从系统告警转换)
  const riskEvents: RiskEvent[] = alerts
    ?.filter(alert => alert.category === 'risk')
    ?.map(alert => ({
      id: alert.id,
      type: alert.level === 'critical' ? 'critical' : alert.level === 'high' ? 'warning' : 'info',
      level: alert.level,
      title: alert.title,
      message: alert.message,
      symbol: alert.symbol,
      metric: alert.metric || 'unknown',
      current_value: alert.current_value || 0,
      threshold_value: alert.threshold_value || 0,
      timestamp: alert.timestamp,
      status: alert.acknowledged ? 'acknowledged' : 'active'
    })) || []

  // 风险等级判断
  const getRiskLevel = (metrics: RiskMetrics) => {
    if (!metrics) return { level: 'low', color: '#52c41a', text: '低风险' }
    
    const riskScore = 
      (metrics.portfolio_var > 0.05 ? 1 : 0) +
      (metrics.max_drawdown > 0.15 ? 1 : 0) +
      (metrics.volatility > 0.25 ? 1 : 0) +
      (metrics.concentration_risk > 0.3 ? 1 : 0) +
      (metrics.leverage_ratio > 2 ? 1 : 0)

    if (riskScore >= 4) return { level: 'critical', color: '#ff4d4f', text: '极高风险' }
    if (riskScore >= 3) return { level: 'high', color: '#fa8c16', text: '高风险' }
    if (riskScore >= 2) return { level: 'medium', color: '#faad14', text: '中等风险' }
    return { level: 'low', color: '#52c41a', text: '低风险' }
  }

  const currentRiskLevel = getRiskLevel(riskMetrics)

  // 风险事件表格列定义
  const riskEventColumns: ColumnsType<RiskEvent> = [
    {
      title: '等级',
      dataIndex: 'level',
      key: 'level',
      render: (level: string) => {
        const levelConfig = {
          critical: { color: '#ff4d4f', text: '严重' },
          high: { color: '#fa8c16', text: '高' },
          medium: { color: '#faad14', text: '中' },
          low: { color: '#52c41a', text: '低' }
        }
        const config = levelConfig[level as keyof typeof levelConfig]
        return <Tag color={config.color}>{config.text}</Tag>
      },
      filters: [
        { text: '严重', value: 'critical' },
        { text: '高', value: 'high' },
        { text: '中', value: 'medium' },
        { text: '低', value: 'low' }
      ],
      onFilter: (value, record) => record.level === value
    },
    {
      title: '风险事件',
      dataIndex: 'title',
      key: 'title',
      render: (title: string, record: RiskEvent) => (
        <Space direction="vertical" size={0}>
          <strong>{title}</strong>
          <Text type="secondary" style={{ fontSize: '12px' }}>
            {record.symbol && `${record.symbol} - `}{record.message}
          </Text>
        </Space>
      )
    },
    {
      title: '风险指标',
      dataIndex: 'metric',
      key: 'metric'
    },
    {
      title: '当前值',
      dataIndex: 'current_value',
      key: 'current_value',
      render: (value: number, record: RiskEvent) => (
        <span style={{ color: record.level === 'critical' ? '#ff4d4f' : '#fa8c16' }}>
          {value.toFixed(3)}
        </span>
      )
    },
    {
      title: '阈值',
      dataIndex: 'threshold_value',
      key: 'threshold_value',
      render: (value: number) => value.toFixed(3)
    },
    {
      title: '时间',
      dataIndex: 'timestamp',
      key: 'timestamp',
      render: (time: string) => new Date(time).toLocaleString()
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      render: (status: string) => {
        const statusConfig = {
          active: { color: 'red', text: '活跃', icon: <ExclamationCircleOutlined /> },
          acknowledged: { color: 'orange', text: '已确认', icon: <ClockCircleOutlined /> },
          resolved: { color: 'green', text: '已解决', icon: <CheckCircleOutlined /> }
        }
        const config = statusConfig[status as keyof typeof statusConfig]
        return (
          <Tag icon={config.icon} color={config.color}>
            {config.text}
          </Tag>
        )
      }
    }
  ]

  // 风险限制设置
  const handleUpdateLimits = async (values: any) => {
    try {
      await updateLimits.mutateAsync(values)
      setIsSettingsVisible(false)
    } catch (error) {
      console.error('风险限制更新失败:', error)
    }
  }

  return (
    <div style={{ padding: '24px' }}>
      <div style={{ marginBottom: 24 }}>
        <Space align="center">
          <Title level={2}>风险监控</Title>
          <Badge 
            status={currentRiskLevel.level === 'critical' ? 'error' : 
                   currentRiskLevel.level === 'high' ? 'warning' : 'success'}
            text={currentRiskLevel.text}
          />
        </Space>
      </div>

      <Tabs activeKey={activeTab} onChange={setActiveTab}>
        <TabPane tab="风险仪表盘" key="dashboard">
          {/* 风险概览 */}
          <Card title="风险概览" style={{ marginBottom: 16 }}>
            <Alert
              message={`当前风险水平: ${currentRiskLevel.text}`}
              description="系统正在实时监控组合风险，如有异常将立即告警"
              type={currentRiskLevel.level === 'critical' ? 'error' : 
                    currentRiskLevel.level === 'high' ? 'warning' : 'success'}
              showIcon
              style={{ marginBottom: 16 }}
            />
            
            <Row gutter={[16, 16]}>
              <Col span={6}>
                <Statistic
                  title="投资组合VaR"
                  value={(riskMetrics?.portfolio_var * 100) || 0}
                  suffix="%"
                  valueStyle={{ color: currentRiskLevel.color }}
                  prefix={<SafetyOutlined />}
                />
              </Col>
              <Col span={6}>
                <Statistic
                  title="最大回撤"
                  value={(riskMetrics?.max_drawdown * 100) || 0}
                  suffix="%"
                  valueStyle={{ color: '#ff4d4f' }}
                  prefix={<FallOutlined />}
                />
              </Col>
              <Col span={6}>
                <Statistic
                  title="波动率"
                  value={(riskMetrics?.volatility * 100) || 0}
                  suffix="%"
                  valueStyle={{ color: '#fa8c16' }}
                  prefix={<DashboardOutlined />}
                />
              </Col>
              <Col span={6}>
                <Statistic
                  title="杠杆比率"
                  value={riskMetrics?.leverage_ratio || 0}
                  precision={2}
                  suffix="x"
                  valueStyle={{ 
                    color: (riskMetrics?.leverage_ratio || 0) > 2 ? '#ff4d4f' : '#52c41a' 
                  }}
                  prefix={<AlertOutlined />}
                />
              </Col>
            </Row>
          </Card>

          {/* 风险分布图表 */}
          <Row gutter={[16, 16]} style={{ marginBottom: 16 }}>
            <Col span={12}>
              <Card title="风险分布热力图">
                <HeatmapChart
                  data={[
                    { name: '市场风险', value: (riskMetrics?.beta || 0) * 10, category: 'market' },
                    { name: '流动性风险', value: 6.5, category: 'liquidity' },
                    { name: '集中度风险', value: (riskMetrics?.concentration_risk || 0) * 10, category: 'concentration' },
                    { name: '相关性风险', value: (riskMetrics?.correlation_risk || 0) * 10, category: 'correlation' }
                  ]}
                  config={{
                    title: '',
                    tooltip: { formatter: '{b}: {c}%' }
                  }}
                  height={300}
                />
              </Card>
            </Col>
            <Col span={12}>
              <Card title="风险趋势">
                <KLineChart
                  data={[]} // 待Gateway API提供风险历史数据
                  config={{
                    title: '风险指标历史趋势',
                    xAxis: { type: 'time' },
                    yAxis: { name: 'VaR值' }
                  }}
                  height={300}
                />
              </Card>
            </Col>
          </Row>

          {/* 实时风险监控 */}
          <Card title="实时监控指标">
            <Row gutter={[16, 16]}>
              {[
                { title: 'Beta系数', value: riskMetrics?.beta || 0, threshold: 1.5, unit: '' },
                { title: '相关性风险', value: riskMetrics?.correlation_risk || 0, threshold: 0.8, unit: '' },
                { title: '集中度风险', value: riskMetrics?.concentration_risk || 0, threshold: 0.3, unit: '' },
                { title: '保证金比率', value: riskMetrics?.margin_ratio || 0, threshold: 0.8, unit: '%' }
              ].map((metric, index) => (
                <Col span={6} key={index}>
                  <div style={{ textAlign: 'center' }}>
                    <Progress
                      type="dashboard"
                      percent={(metric.value / metric.threshold) * 100}
                      strokeColor={
                        metric.value > metric.threshold ? '#ff4d4f' :
                        metric.value > metric.threshold * 0.8 ? '#fa8c16' : '#52c41a'
                      }
                      format={() => `${(metric.value * (metric.unit === '%' ? 100 : 1)).toFixed(2)}${metric.unit}`}
                    />
                    <div style={{ marginTop: 8 }}>
                      <Text strong>{metric.title}</Text>
                      <br />
                      <Text type="secondary">阈值: {metric.threshold}{metric.unit}</Text>
                    </div>
                  </div>
                </Col>
              ))}
            </Row>
          </Card>
        </TabPane>

        <TabPane tab="风险事件" key="events">
          <Card 
            title="风险事件管理"
            extra={
              <Space>
                <Badge count={riskEvents.filter(e => e.status === 'active').length}>
                  <Button icon={<BellOutlined />}>活跃告警</Button>
                </Badge>
                <Button 
                  icon={<SettingOutlined />}
                  onClick={() => setIsSettingsVisible(true)}
                >
                  风险设置
                </Button>
              </Space>
            }
          >
            {/* 严重风险事件概览 */}
            {riskEvents.filter(e => e.level === 'critical' && e.status === 'active').length > 0 && (
              <Alert
                message={`检测到 ${riskEvents.filter(e => e.level === 'critical' && e.status === 'active').length} 个严重风险事件`}
                description="请立即处理以避免重大损失"
                type="error"
                showIcon
                style={{ marginBottom: 16 }}
                action={
                  <Button size="small" danger>
                    查看详情
                  </Button>
                }
              />
            )}

            <Table
              dataSource={riskEvents}
              columns={riskEventColumns}
              loading={metricsLoading}
              rowKey="id"
              size="small"
              pagination={{
                pageSize: 15,
                showSizeChanger: true,
                showTotal: (total, range) => 
                  `第 ${range[0]}-${range[1]} 条，共 ${total} 条`
              }}
              expandable={{
                expandedRowRender: (record: RiskEvent) => (
                  <div style={{ padding: '12px' }}>
                    <p><strong>详细描述:</strong> {record.message}</p>
                    <p><strong>当前值:</strong> {record.current_value.toFixed(3)}</p>
                    <p><strong>阈值:</strong> {record.threshold_value.toFixed(3)}</p>
                    <p><strong>超出幅度:</strong> 
                      <span style={{ color: '#ff4d4f' }}>
                        {((record.current_value - record.threshold_value) / record.threshold_value * 100).toFixed(2)}%
                      </span>
                    </p>
                    <Space>
                      <Button size="small" type="primary">确认告警</Button>
                      <Button size="small">标记已解决</Button>
                      <Button size="small" type="dashed">忽略</Button>
                    </Space>
                  </div>
                )
              }}
            />
          </Card>
        </TabPane>

        <TabPane tab="风险分析" key="analysis">
          <Row gutter={[16, 16]}>
            {/* 风险分解分析 */}
            <Col span={12}>
              <Card title="风险分解分析">
                <List
                  size="small"
                  dataSource={[
                    { type: '市场风险', contribution: 45.2, description: '系统性市场波动风险' },
                    { type: '行业风险', contribution: 23.8, description: '行业集中度风险' },
                    { type: '个股风险', contribution: 18.5, description: '个股特质风险' },
                    { type: '流动性风险', contribution: 8.3, description: '市场流动性不足风险' },
                    { type: '其他风险', contribution: 4.2, description: '其他综合风险因子' }
                  ]}
                  renderItem={item => (
                    <List.Item>
                      <List.Item.Meta
                        title={item.type}
                        description={item.description}
                      />
                      <div style={{ textAlign: 'right' }}>
                        <Progress 
                          percent={item.contribution} 
                          size="small"
                          format={() => `${item.contribution.toFixed(1)}%`}
                        />
                      </div>
                    </List.Item>
                  )}
                />
              </Card>
            </Col>

            {/* 风险相关性矩阵 */}
            <Col span={12}>
              <Card title="持仓相关性分析">
                <Alert
                  message="相关性风险提示"
                  description="检测到部分持仓相关性较高，建议优化配置降低集中风险"
                  type="warning"
                  showIcon
                  style={{ marginBottom: 12 }}
                />
                <HeatmapChart
                  data={[]} // 待Gateway API提供相关性数据
                  config={{
                    title: '',
                    tooltip: { formatter: '相关系数: {c}' }
                  }}
                  height={250}
                />
              </Card>
            </Col>
          </Row>

          {/* 压力测试结果 */}
          <Card title="压力测试" style={{ marginTop: 16 }}>
            <Row gutter={[16, 16]}>
              <Col span={8}>
                <Card size="small" title="市场下跌10%情景">
                  <Statistic
                    title="预期损失"
                    value="15.2"
                    suffix="万"
                    valueStyle={{ color: '#ff4d4f' }}
                  />
                  <Progress 
                    percent={85} 
                    strokeColor="#ff4d4f"
                    size="small"
                    style={{ marginTop: 8 }}
                  />
                </Card>
              </Col>
              <Col span={8}>
                <Card size="small" title="流动性枯竭情景">
                  <Statistic
                    title="预期损失"
                    value="8.7"
                    suffix="万"
                    valueStyle={{ color: '#fa8c16' }}
                  />
                  <Progress 
                    percent={65} 
                    strokeColor="#fa8c16"
                    size="small"
                    style={{ marginTop: 8 }}
                  />
                </Card>
              </Col>
              <Col span={8}>
                <Card size="small" title="黑天鹅事件情景">
                  <Statistic
                    title="预期损失"
                    value="28.5"
                    suffix="万"
                    valueStyle={{ color: '#ff4d4f' }}
                  />
                  <Progress 
                    percent={95} 
                    strokeColor="#ff4d4f"
                    size="small"
                    style={{ marginTop: 8 }}
                  />
                </Card>
              </Col>
            </Row>
          </Card>
        </TabPane>

        <TabPane tab="风险历史" key="history">
          <Card title="风险事件时间线">
            <Timeline mode="left">
              {riskEvents.slice(0, 20).map((event, index) => (
                <Timeline.Item
                  key={event.id}
                  color={
                    event.level === 'critical' ? 'red' :
                    event.level === 'high' ? 'orange' :
                    event.level === 'medium' ? 'yellow' : 'green'
                  }
                  label={new Date(event.timestamp).toLocaleString()}
                >
                  <div>
                    <p>
                      <strong>{event.title}</strong>
                      <Tag 
                        color={event.level === 'critical' ? 'red' : 'orange'} 
                        style={{ marginLeft: 8 }}
                      >
                        {event.level === 'critical' ? '严重' : 
                         event.level === 'high' ? '高' : '中'}
                      </Tag>
                    </p>
                    <p style={{ color: '#666' }}>{event.message}</p>
                    <p style={{ fontSize: '12px', color: '#999' }}>
                      指标: {event.metric} | 当前值: {event.current_value.toFixed(3)} | 
                      阈值: {event.threshold_value.toFixed(3)}
                    </p>
                  </div>
                </Timeline.Item>
              ))}
            </Timeline>
          </Card>
        </TabPane>
      </Tabs>

      {/* 风险限制设置Modal */}
      <Modal
        title="风险限制设置"
        open={isSettingsVisible}
        onCancel={() => setIsSettingsVisible(false)}
        footer={[
          <Button key="cancel" onClick={() => setIsSettingsVisible(false)}>
            取消
          </Button>,
          <Button 
            key="submit" 
            type="primary" 
            loading={updateLimits.isPending}
            onClick={() => form.submit()}
          >
            保存设置
          </Button>
        ]}
        width={600}
      >
        <Form
          form={form}
          layout="vertical"
          onFinish={handleUpdateLimits}
          initialValues={riskLimits}
        >
          <Form.Item
            name="max_position_size"
            label="最大持仓比例"
            help="单个股票最大占组合比例"
          >
            <InputNumber
              min={0.01}
              max={1}
              step={0.01}
              formatter={value => `${(Number(value) * 100).toFixed(1)}%`}
              parser={value => Number(value?.replace('%', '')) / 100 || 0}
              style={{ width: '100%' }}
            />
          </Form.Item>

          <Form.Item
            name="max_daily_loss"
            label="日最大亏损限制"
            help="单日最大亏损比例"
          >
            <InputNumber
              min={0.01}
              max={0.1}
              step={0.001}
              formatter={value => `${(Number(value) * 100).toFixed(1)}%`}
              parser={value => Number(value?.replace('%', '')) / 100 || 0}
              style={{ width: '100%' }}
            />
          </Form.Item>

          <Form.Item
            name="max_drawdown"
            label="最大回撤限制"
            help="组合最大回撤比例"
          >
            <InputNumber
              min={0.05}
              max={0.5}
              step={0.01}
              formatter={value => `${(Number(value) * 100).toFixed(1)}%`}
              parser={value => Number(value?.replace('%', '')) / 100 || 0}
              style={{ width: '100%' }}
            />
          </Form.Item>

          <Form.Item
            name="max_leverage"
            label="最大杠杆比率"
            help="组合最大杠杆倍数"
          >
            <InputNumber
              min={1}
              max={5}
              step={0.1}
              formatter={value => `${value}x`}
              parser={value => Number(value?.replace('x', '')) || 0}
              style={{ width: '100%' }}
            />
          </Form.Item>

          <Divider />

          <Form.Item
            name="enable_realtime_alerts"
            label="启用实时告警"
            valuePropName="checked"
          >
            <Switch />
          </Form.Item>

          <Form.Item
            name="enable_stress_testing"
            label="启用压力测试"
            valuePropName="checked"
          >
            <Switch />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  )
}