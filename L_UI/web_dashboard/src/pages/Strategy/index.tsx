/**
 * Strategy策略管理页面
 * 提供策略创建、编辑、回测、监控等完整功能
 */

import React, { useState, useEffect } from 'react'
import {
  Card, Table, Button, Space, Modal, Form, Input, Select, 
  Tabs, Statistic, Row, Col, Tag, Popconfirm, message,
  Drawer, Progress, Alert, Timeline, Switch, InputNumber
} from 'antd'
import {
  PlusOutlined, EditOutlined, DeleteOutlined, PlayCircleOutlined,
  PauseCircleOutlined, BarChartOutlined, SettingOutlined,
  TrophyOutlined, WarningOutlined, BulbOutlined
} from '@ant-design/icons'
import { 
  useStrategies, useCreateStrategy, useUpdateStrategy, useDeleteStrategy,
  useStrategyBacktest, useStrategySignals 
} from '../../hooks'
import { KLineChart } from '../../components/charts'
import type { ColumnsType } from 'antd/es/table'

const { TabPane } = Tabs
const { Option } = Select
const { TextArea } = Input

// 策略数据类型定义
interface Strategy {
  id: string
  name: string
  type: string
  status: 'active' | 'inactive' | 'testing'
  symbols: string[]
  parameters: Record<string, any>
  performance: {
    total_return: number
    sharpe_ratio: number
    max_drawdown: number
    win_rate: number
  }
  created_at: string
  last_signal: string
}

interface BacktestResult {
  id: string
  strategy_id: string
  period: { start: string; end: string }
  performance: {
    total_return: number
    annual_return: number
    sharpe_ratio: number
    max_drawdown: number
    win_rate: number
    trades_count: number
  }
  equity_curve: Array<{ date: string; value: number }>
  trades: Array<{
    date: string
    symbol: string
    side: 'buy' | 'sell'
    quantity: number
    price: number
    pnl: number
  }>
  created_at: string
}

export const Strategy: React.FC = () => {
  // 状态管理
  const [activeTab, setActiveTab] = useState('strategies')
  const [selectedStrategy, setSelectedStrategy] = useState<Strategy | null>(null)
  const [isModalVisible, setIsModalVisible] = useState(false)
  const [isDrawerVisible, setIsDrawerVisible] = useState(false)
  const [backtestResults, setBacktestResults] = useState<BacktestResult[]>([])
  const [form] = Form.useForm()

  // API Hooks
  const { data: strategies, isLoading, error, refetch } = useStrategies()
  const createStrategy = useCreateStrategy()
  const updateStrategy = useUpdateStrategy()
  const deleteStrategy = useDeleteStrategy()
  const strategyBacktest = useStrategyBacktest(selectedStrategy?.id || '')
  
  // 实时策略信号
  const { signals } = useStrategySignals(strategies?.map((s: Strategy) => s.id))

  // 策略表格列定义
  const strategyColumns: ColumnsType<Strategy> = [
    {
      title: '策略名称',
      dataIndex: 'name',
      key: 'name',
      render: (name: string, record: Strategy) => (
        <Space>
          <strong>{name}</strong>
          <Tag color={record.status === 'active' ? 'green' : record.status === 'testing' ? 'orange' : 'default'}>
            {record.status === 'active' ? '运行中' : 
             record.status === 'testing' ? '测试中' : '已停止'}
          </Tag>
        </Space>
      )
    },
    {
      title: '策略类型',
      dataIndex: 'type',
      key: 'type',
      render: (type: string) => {
        const typeMap: Record<string, { text: string; color: string }> = {
          'momentum': { text: '动量策略', color: 'blue' },
          'mean_reversion': { text: '均值回归', color: 'green' },
          'arbitrage': { text: '套利策略', color: 'purple' },
          'ml_based': { text: '机器学习', color: 'orange' },
          'czsc': { text: 'CZSC策略', color: 'red' }
        }
        const config = typeMap[type] || { text: type, color: 'default' }
        return <Tag color={config.color}>{config.text}</Tag>
      }
    },
    {
      title: '交易标的',
      dataIndex: 'symbols',
      key: 'symbols',
      render: (symbols: string[]) => (
        <Space wrap>
          {symbols.slice(0, 3).map(symbol => (
            <Tag key={symbol}>{symbol}</Tag>
          ))}
          {symbols.length > 3 && <Tag>+{symbols.length - 3}</Tag>}
        </Space>
      )
    },
    {
      title: '总收益率',
      dataIndex: ['performance', 'total_return'],
      key: 'total_return',
      render: (value: number) => (
        <span style={{ color: value >= 0 ? '#f5222d' : '#52c41a' }}>
          {(value * 100).toFixed(2)}%
        </span>
      ),
      sorter: (a, b) => a.performance.total_return - b.performance.total_return
    },
    {
      title: '夏普比率',
      dataIndex: ['performance', 'sharpe_ratio'],
      key: 'sharpe_ratio',
      render: (value: number) => value.toFixed(3),
      sorter: (a, b) => a.performance.sharpe_ratio - b.performance.sharpe_ratio
    },
    {
      title: '最大回撤',
      dataIndex: ['performance', 'max_drawdown'],
      key: 'max_drawdown',
      render: (value: number) => (
        <span style={{ color: '#ff4d4f' }}>
          {(value * 100).toFixed(2)}%
        </span>
      )
    },
    {
      title: '胜率',
      dataIndex: ['performance', 'win_rate'],
      key: 'win_rate',
      render: (value: number) => `${(value * 100).toFixed(1)}%`
    },
    {
      title: '操作',
      key: 'actions',
      render: (_, record: Strategy) => (
        <Space>
          <Button 
            type="text" 
            icon={<EditOutlined />} 
            onClick={() => handleEditStrategy(record)}
          />
          <Button 
            type="text" 
            icon={record.status === 'active' ? <PauseCircleOutlined /> : <PlayCircleOutlined />}
            onClick={() => handleToggleStrategy(record)}
          />
          <Button 
            type="text" 
            icon={<BarChartOutlined />}
            onClick={() => handleViewBacktest(record)}
          />
          <Popconfirm
            title="确定要删除这个策略吗？"
            onConfirm={() => handleDeleteStrategy(record.id)}
            okText="确定"
            cancelText="取消"
          >
            <Button type="text" icon={<DeleteOutlined />} danger />
          </Popconfirm>
        </Space>
      )
    }
  ]

  // 事件处理函数
  const handleCreateStrategy = () => {
    form.resetFields()
    setSelectedStrategy(null)
    setIsModalVisible(true)
  }

  const handleEditStrategy = (strategy: Strategy) => {
    setSelectedStrategy(strategy)
    form.setFieldsValue({
      name: strategy.name,
      type: strategy.type,
      symbols: strategy.symbols,
      parameters: JSON.stringify(strategy.parameters, null, 2)
    })
    setIsModalVisible(true)
  }

  const handleToggleStrategy = async (strategy: Strategy) => {
    try {
      const newStatus = strategy.status === 'active' ? 'inactive' : 'active'
      await updateStrategy.mutateAsync({
        id: strategy.id,
        updates: { status: newStatus }
      })
      refetch()
    } catch (error) {
      console.error('策略状态切换失败:', error)
    }
  }

  const handleDeleteStrategy = async (id: string) => {
    try {
      await deleteStrategy.mutateAsync(id)
      refetch()
    } catch (error) {
      console.error('策略删除失败:', error)
    }
  }

  const handleViewBacktest = (strategy: Strategy) => {
    setSelectedStrategy(strategy)
    setIsDrawerVisible(true)
  }

  const handleSubmitStrategy = async (values: any) => {
    try {
      let parameters: Record<string, any>
      try {
        parameters = JSON.parse(values.parameters || '{}')
      } catch (e) {
        message.error('参数格式错误，请输入有效的JSON格式')
        return
      }

      const strategyData = {
        name: values.name,
        type: values.type,
        symbols: values.symbols,
        parameters
      }

      if (selectedStrategy) {
        await updateStrategy.mutateAsync({
          id: selectedStrategy.id,
          updates: strategyData
        })
      } else {
        await createStrategy.mutateAsync(strategyData)
      }

      setIsModalVisible(false)
      refetch()
    } catch (error) {
      console.error('策略保存失败:', error)
    }
  }

  const handleRunBacktest = async () => {
    if (!selectedStrategy) return

    try {
      const params = {
        start_date: '2024-01-01',
        end_date: '2024-12-31',
        initial_capital: 1000000
      }
      
      const result = await strategyBacktest.mutateAsync(params)
      setBacktestResults([result, ...backtestResults])
      message.success('回测完成')
    } catch (error) {
      console.error('回测失败:', error)
    }
  }

  // 策略表单
  const StrategyForm = () => (
    <Form
      form={form}
      layout="vertical"
      onFinish={handleSubmitStrategy}
    >
      <Form.Item
        name="name"
        label="策略名称"
        rules={[{ required: true, message: '请输入策略名称' }]}
      >
        <Input placeholder="请输入策略名称" />
      </Form.Item>

      <Form.Item
        name="type"
        label="策略类型"
        rules={[{ required: true, message: '请选择策略类型' }]}
      >
        <Select placeholder="请选择策略类型">
          <Option value="momentum">动量策略</Option>
          <Option value="mean_reversion">均值回归</Option>
          <Option value="arbitrage">套利策略</Option>
          <Option value="ml_based">机器学习</Option>
          <Option value="czsc">CZSC策略</Option>
        </Select>
      </Form.Item>

      <Form.Item
        name="symbols"
        label="交易标的"
        rules={[{ required: true, message: '请选择交易标的' }]}
      >
        <Select
          mode="tags"
          placeholder="请输入股票代码，如000001.SZ"
          tokenSeparators={[',']}
        >
          <Option value="000001.SZ">平安银行</Option>
          <Option value="000002.SZ">万科A</Option>
          <Option value="600000.SH">浦发银行</Option>
          <Option value="600036.SH">招商银行</Option>
        </Select>
      </Form.Item>

      <Form.Item
        name="parameters"
        label="策略参数"
        help="请输入JSON格式的策略参数"
      >
        <TextArea
          rows={6}
          placeholder={`{
  "lookback_period": 20,
  "entry_threshold": 0.02,
  "exit_threshold": 0.01,
  "max_position_size": 0.1
}`}
        />
      </Form.Item>
    </Form>
  )

  // 回测详情抽屉
  const BacktestDrawer = () => (
    <Drawer
      title={`${selectedStrategy?.name} - 回测详情`}
      placement="right"
      size="large"
      onClose={() => setIsDrawerVisible(false)}
      open={isDrawerVisible}
      extra={
        <Button 
          type="primary" 
          icon={<BarChartOutlined />}
          loading={strategyBacktest.isPending}
          onClick={handleRunBacktest}
        >
          运行回测
        </Button>
      }
    >
      {backtestResults.length > 0 ? (
        <Tabs defaultActiveKey="performance">
          <TabPane tab="回测表现" key="performance">
            <Row gutter={[16, 16]}>
              <Col span={6}>
                <Statistic
                  title="总收益率"
                  value={(backtestResults[0].performance.total_return * 100).toFixed(2)}
                  suffix="%"
                  valueStyle={{ color: backtestResults[0].performance.total_return >= 0 ? '#f5222d' : '#52c41a' }}
                />
              </Col>
              <Col span={6}>
                <Statistic
                  title="年化收益率"
                  value={(backtestResults[0].performance.annual_return * 100).toFixed(2)}
                  suffix="%"
                  valueStyle={{ color: backtestResults[0].performance.annual_return >= 0 ? '#f5222d' : '#52c41a' }}
                />
              </Col>
              <Col span={6}>
                <Statistic
                  title="夏普比率"
                  value={backtestResults[0].performance.sharpe_ratio.toFixed(3)}
                  valueStyle={{ color: backtestResults[0].performance.sharpe_ratio >= 1 ? '#f5222d' : '#52c41a' }}
                />
              </Col>
              <Col span={6}>
                <Statistic
                  title="最大回撤"
                  value={(backtestResults[0].performance.max_drawdown * 100).toFixed(2)}
                  suffix="%"
                  valueStyle={{ color: '#ff4d4f' }}
                />
              </Col>
            </Row>
            
            <div style={{ marginTop: 24 }}>
              <KLineChart
                data={backtestResults[0].equity_curve}
                config={{
                  title: '策略净值曲线',
                  xAxis: { type: 'time' },
                  yAxis: { name: '净值' }
                }}
                height={400}
              />
            </div>
          </TabPane>
          
          <TabPane tab="交易记录" key="trades">
            <Table
              dataSource={backtestResults[0].trades}
              size="small"
              pagination={{ pageSize: 10 }}
              columns={[
                {
                  title: '时间',
                  dataIndex: 'date',
                  key: 'date',
                  render: (date: string) => new Date(date).toLocaleString()
                },
                {
                  title: '标的',
                  dataIndex: 'symbol',
                  key: 'symbol'
                },
                {
                  title: '方向',
                  dataIndex: 'side',
                  key: 'side',
                  render: (side: string) => (
                    <Tag color={side === 'buy' ? 'red' : 'green'}>
                      {side === 'buy' ? '买入' : '卖出'}
                    </Tag>
                  )
                },
                {
                  title: '数量',
                  dataIndex: 'quantity',
                  key: 'quantity'
                },
                {
                  title: '价格',
                  dataIndex: 'price',
                  key: 'price',
                  render: (price: number) => `¥${price.toFixed(2)}`
                },
                {
                  title: '盈亏',
                  dataIndex: 'pnl',
                  key: 'pnl',
                  render: (pnl: number) => (
                    <span style={{ color: pnl >= 0 ? '#f5222d' : '#52c41a' }}>
                      ¥{pnl.toFixed(2)}
                    </span>
                  )
                }
              ]}
            />
          </TabPane>
        </Tabs>
      ) : (
        <Alert
          message="暂无回测数据"
          description="点击「运行回测」按钮开始策略回测"
          type="info"
          showIcon
        />
      )}
    </Drawer>
  )

  // 策略监控面板
  const StrategyMonitor = () => {
    const activeStrategies = strategies?.filter((s: Strategy) => s.status === 'active') || []
    
    return (
      <div>
        <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
          <Col span={6}>
            <Card>
              <Statistic
                title="活跃策略"
                value={activeStrategies.length}
                suffix="个"
                prefix={<TrophyOutlined style={{ color: '#1890ff' }} />}
              />
            </Card>
          </Col>
          <Col span={6}>
            <Card>
              <Statistic
                title="平均收益率"
                value={activeStrategies.length > 0 ? 
                  (activeStrategies.reduce((sum, s) => sum + s.performance.total_return, 0) / activeStrategies.length * 100).toFixed(2) : 0}
                suffix="%"
                valueStyle={{ color: '#f5222d' }}
                prefix={<BarChartOutlined style={{ color: '#f5222d' }} />}
              />
            </Card>
          </Col>
          <Col span={6}>
            <Card>
              <Statistic
                title="平均夏普比率"
                value={activeStrategies.length > 0 ? 
                  (activeStrategies.reduce((sum, s) => sum + s.performance.sharpe_ratio, 0) / activeStrategies.length).toFixed(3) : 0}
                prefix={<BulbOutlined style={{ color: '#52c41a' }} />}
              />
            </Card>
          </Col>
          <Col span={6}>
            <Card>
              <Statistic
                title="今日信号"
                value={signals.filter(s => new Date(s.timestamp).toDateString() === new Date().toDateString()).length}
                suffix="条"
                prefix={<WarningOutlined style={{ color: '#fa8c16' }} />}
              />
            </Card>
          </Col>
        </Row>

        {/* 策略信号时间线 */}
        {signals.length > 0 && (
          <Card title="实时策略信号" style={{ marginBottom: 24 }}>
            <Timeline mode="left">
              {signals.slice(0, 10).map((signal, index) => (
                <Timeline.Item
                  key={index}
                  color={signal.action === 'buy' ? 'red' : signal.action === 'sell' ? 'green' : 'blue'}
                  label={new Date(signal.timestamp).toLocaleTimeString()}
                >
                  <p>
                    <strong>{signal.symbol}</strong> - {signal.action === 'buy' ? '买入' : signal.action === 'sell' ? '卖出' : '持有'}信号
                  </p>
                  <p>策略: {strategies?.find((s: Strategy) => s.id === signal.strategy_id)?.name}</p>
                  <p>强度: <Progress percent={signal.strength * 100} size="small" /></p>
                  {signal.message && <p style={{ color: '#666' }}>{signal.message}</p>}
                </Timeline.Item>
              ))}
            </Timeline>
          </Card>
        )}
      </div>
    )
  }

  if (error) {
    return (
      <Alert
        message="策略数据加载失败"
        description={error.message}
        type="error"
        showIcon
      />
    )
  }

  return (
    <div style={{ padding: '24px' }}>
      <div style={{ marginBottom: 24 }}>
        <h2>策略管理</h2>
      </div>

      <Tabs activeKey={activeTab} onChange={setActiveTab}>
        <TabPane tab="策略列表" key="strategies">
          <Card
            title="我的策略"
            extra={
              <Button 
                type="primary" 
                icon={<PlusOutlined />} 
                onClick={handleCreateStrategy}
              >
                创建策略
              </Button>
            }
          >
            <Table
              dataSource={strategies}
              columns={strategyColumns}
              loading={isLoading}
              rowKey="id"
              pagination={{
                pageSize: 10,
                showSizeChanger: true,
                showQuickJumper: true,
                showTotal: (total, range) => 
                  `第 ${range[0]}-${range[1]} 条，共 ${total} 条`
              }}
            />
          </Card>
        </TabPane>

        <TabPane tab="策略监控" key="monitor">
          <StrategyMonitor />
        </TabPane>
      </Tabs>

      {/* 创建/编辑策略Modal */}
      <Modal
        title={selectedStrategy ? '编辑策略' : '创建策略'}
        open={isModalVisible}
        onCancel={() => setIsModalVisible(false)}
        footer={[
          <Button key="cancel" onClick={() => setIsModalVisible(false)}>
            取消
          </Button>,
          <Button 
            key="submit" 
            type="primary" 
            loading={createStrategy.isPending || updateStrategy.isPending}
            onClick={() => form.submit()}
          >
            {selectedStrategy ? '保存' : '创建'}
          </Button>
        ]}
        width={720}
      >
        <StrategyForm />
      </Modal>

      {/* 回测详情Drawer */}
      <BacktestDrawer />
    </div>
  )
}