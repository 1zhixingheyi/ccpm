/**
 * 策略配置表单组件
 * 用于创建和编辑量化交易策略参数
 * 支持多种策略类型和动态参数配置
 */

import React, { useState, useEffect } from 'react'
import {
  Form,
  Input,
  InputNumber,
  Select,
  Button,
  Card,
  Row,
  Col,
  Space,
  Switch,
  Slider,
  Divider,
  Typography,
  Alert,
  Tag,
  Tooltip
} from 'antd'
import {
  TrophyOutlined,
  SettingOutlined,
  InfoCircleOutlined,
  PlayCircleOutlined,
  PauseCircleOutlined,
  DeleteOutlined
} from '@ant-design/icons'
import { Strategy } from '../../types'
import { DesignTokens } from '../../styles/design-tokens'

const { Option } = Select
const { TextArea } = Input
const { Text, Title } = Typography

export interface StrategyFormProps {
  strategy?: Strategy // 编辑模式时传入现有策略
  onSubmit?: (strategy: Partial<Strategy>) => void
  onCancel?: () => void
  disabled?: boolean
  className?: string
}

interface StrategyParameter {
  key: string
  name: string
  type: 'number' | 'string' | 'boolean' | 'select' | 'range'
  defaultValue: any
  min?: number
  max?: number
  step?: number
  options?: Array<{ value: any; label: string }>
  description?: string
  required?: boolean
}

// 预定义策略模板
const STRATEGY_TEMPLATES = {
  trend: {
    name: '趋势跟踪策略',
    description: '基于移动平均线和趋势指标的跟踪策略',
    parameters: [
      {
        key: 'ma_short',
        name: '短期均线',
        type: 'number' as const,
        defaultValue: 5,
        min: 3,
        max: 20,
        description: '短期移动平均线周期'
      },
      {
        key: 'ma_long', 
        name: '长期均线',
        type: 'number' as const,
        defaultValue: 20,
        min: 10,
        max: 60,
        description: '长期移动平均线周期'
      },
      {
        key: 'entry_threshold',
        name: '入场阈值',
        type: 'range' as const,
        defaultValue: [2, 5],
        min: 0,
        max: 10,
        description: '价格突破阈值百分比'
      },
      {
        key: 'stop_loss',
        name: '止损比例',
        type: 'number' as const,
        defaultValue: 5,
        min: 1,
        max: 20,
        step: 0.5,
        description: '止损百分比'
      }
    ]
  },
  
  mean_reversion: {
    name: '均值回归策略',
    description: '基于价格偏离均值的回归交易策略',
    parameters: [
      {
        key: 'lookback_period',
        name: '回望周期',
        type: 'number' as const,
        defaultValue: 20,
        min: 10,
        max: 100,
        description: '计算均值的历史周期'
      },
      {
        key: 'deviation_threshold',
        name: '偏离阈值',
        type: 'number' as const,
        defaultValue: 2,
        min: 0.5,
        max: 5,
        step: 0.1,
        description: '标准差倍数'
      },
      {
        key: 'reversion_confidence',
        name: '回归置信度',
        type: 'number' as const,
        defaultValue: 80,
        min: 50,
        max: 95,
        description: '回归概率要求'
      }
    ]
  },

  momentum: {
    name: '动量策略',
    description: '基于价格动量和成交量的交易策略',
    parameters: [
      {
        key: 'momentum_period',
        name: '动量周期',
        type: 'number' as const,
        defaultValue: 10,
        min: 5,
        max: 30,
        description: '动量计算周期'
      },
      {
        key: 'volume_filter',
        name: '成交量过滤',
        type: 'boolean' as const,
        defaultValue: true,
        description: '是否启用成交量过滤'
      },
      {
        key: 'momentum_strength',
        name: '动量强度',
        type: 'select' as const,
        defaultValue: 'medium',
        options: [
          { value: 'weak', label: '弱动量' },
          { value: 'medium', label: '中动量' },
          { value: 'strong', label: '强动量' }
        ],
        description: '动量强度要求'
      }
    ]
  }
}

export const StrategyForm: React.FC<StrategyFormProps> = ({
  strategy,
  onSubmit,
  onCancel,
  disabled = false,
  className = ''
}) => {
  const [form] = Form.useForm()
  const [strategyType, setStrategyType] = useState<string>(strategy?.type || 'trend')
  const [parameters, setParameters] = useState<Record<string, any>>(strategy?.parameters || {})
  const [isSubmitting, setIsSubmitting] = useState(false)

  const isEditMode = !!strategy
  const currentTemplate = STRATEGY_TEMPLATES[strategyType as keyof typeof STRATEGY_TEMPLATES]

  // 初始化表单
  useEffect(() => {
    if (strategy) {
      form.setFieldsValue({
        name: strategy.name,
        description: strategy.description,
        type: strategy.type,
        symbols: strategy.symbols,
        ...strategy.parameters
      })
      setParameters(strategy.parameters)
    } else if (currentTemplate) {
      // 使用模板默认值
      const defaultParams: Record<string, any> = {}
      currentTemplate.parameters.forEach(param => {
        defaultParams[param.key] = param.defaultValue
      })
      setParameters(defaultParams)
      form.setFieldsValue(defaultParams)
    }
  }, [strategy, currentTemplate, form])

  // 策略类型改变
  const handleStrategyTypeChange = (type: string) => {
    setStrategyType(type)
    const template = STRATEGY_TEMPLATES[type as keyof typeof STRATEGY_TEMPLATES]
    
    if (template) {
      const defaultParams: Record<string, any> = {}
      template.parameters.forEach(param => {
        defaultParams[param.key] = param.defaultValue
      })
      setParameters(defaultParams)
      form.setFieldsValue({
        name: template.name,
        description: template.description,
        ...defaultParams
      })
    }
  }

  // 参数值改变
  const handleParameterChange = (key: string, value: any) => {
    setParameters(prev => ({ ...prev, [key]: value }))
  }

  // 提交策略配置
  const handleSubmit = async (values: any) => {
    setIsSubmitting(true)
    
    try {
      const strategyConfig: Partial<Strategy> = {
        name: values.name,
        description: values.description,
        type: strategyType as any,
        symbols: Array.isArray(values.symbols) ? values.symbols : [values.symbols],
        parameters: parameters,
        status: 'inactive' // 新策略默认为未激活状态
      }

      onSubmit?.(strategyConfig)
      
      if (!isEditMode) {
        form.resetFields()
        setParameters({})
      }
      
    } catch (error) {
      console.error('提交策略失败:', error)
    } finally {
      setIsSubmitting(false)
    }
  }

  // 渲染参数配置项
  const renderParameterField = (param: StrategyParameter) => {
    switch (param.type) {
      case 'number':
        return (
          <Form.Item
            key={param.key}
            name={param.key}
            label={
              <Space>
                {param.name}
                {param.description && (
                  <Tooltip title={param.description}>
                    <InfoCircleOutlined style={{ color: DesignTokens.colors.text.secondary }} />
                  </Tooltip>
                )}
              </Space>
            }
            rules={param.required ? [{ required: true, message: `请输入${param.name}` }] : []}
          >
            <InputNumber
              style={{ width: '100%' }}
              min={param.min}
              max={param.max}
              step={param.step || 1}
              placeholder={`请输入${param.name}`}
              onChange={(value) => handleParameterChange(param.key, value)}
            />
          </Form.Item>
        )

      case 'range':
        return (
          <Form.Item
            key={param.key}
            name={param.key}
            label={
              <Space>
                {param.name}
                {param.description && (
                  <Tooltip title={param.description}>
                    <InfoCircleOutlined style={{ color: DesignTokens.colors.text.secondary }} />
                  </Tooltip>
                )}
              </Space>
            }
          >
            <Slider
              range
              min={param.min || 0}
              max={param.max || 100}
              step={param.step || 1}
              onChange={(value) => handleParameterChange(param.key, value)}
            />
          </Form.Item>
        )

      case 'boolean':
        return (
          <Form.Item
            key={param.key}
            name={param.key}
            label={
              <Space>
                {param.name}
                {param.description && (
                  <Tooltip title={param.description}>
                    <InfoCircleOutlined style={{ color: DesignTokens.colors.text.secondary }} />
                  </Tooltip>
                )}
              </Space>
            }
            valuePropName="checked"
          >
            <Switch 
              checkedChildren="启用"
              unCheckedChildren="禁用"
              onChange={(checked) => handleParameterChange(param.key, checked)}
            />
          </Form.Item>
        )

      case 'select':
        return (
          <Form.Item
            key={param.key}
            name={param.key}
            label={
              <Space>
                {param.name}
                {param.description && (
                  <Tooltip title={param.description}>
                    <InfoCircleOutlined style={{ color: DesignTokens.colors.text.secondary }} />
                  </Tooltip>
                )}
              </Space>
            }
            rules={param.required ? [{ required: true, message: `请选择${param.name}` }] : []}
          >
            <Select 
              placeholder={`请选择${param.name}`}
              onChange={(value) => handleParameterChange(param.key, value)}
            >
              {param.options?.map(option => (
                <Option key={option.value} value={option.value}>
                  {option.label}
                </Option>
              ))}
            </Select>
          </Form.Item>
        )

      default:
        return (
          <Form.Item
            key={param.key}
            name={param.key}
            label={param.name}
            rules={param.required ? [{ required: true, message: `请输入${param.name}` }] : []}
          >
            <Input 
              placeholder={`请输入${param.name}`}
              onChange={(e) => handleParameterChange(param.key, e.target.value)}
            />
          </Form.Item>
        )
    }
  }

  return (
    <Card 
      title={
        <Space>
          <TrophyOutlined />
          {isEditMode ? '编辑策略' : '创建策略'}
        </Space>
      }
      className={`strategy-form ${className}`}
    >
      <Form
        form={form}
        layout="vertical"
        onFinish={handleSubmit}
        disabled={disabled}
      >
        <Row gutter={24}>
          <Col span={12}>
            {/* 基础信息 */}
            <Title level={5}>基础信息</Title>
            
            <Form.Item
              name="name"
              label="策略名称"
              rules={[{ required: true, message: '请输入策略名称' }]}
            >
              <Input placeholder="请输入策略名称" />
            </Form.Item>

            <Form.Item
              name="description"
              label="策略描述"
            >
              <TextArea 
                rows={3}
                placeholder="请描述策略的核心逻辑和适用场景"
              />
            </Form.Item>

            <Form.Item
              name="type"
              label="策略类型"
              rules={[{ required: true, message: '请选择策略类型' }]}
            >
              <Select 
                placeholder="请选择策略类型"
                onChange={handleStrategyTypeChange}
              >
                <Option value="trend">趋势跟踪</Option>
                <Option value="mean_reversion">均值回归</Option>
                <Option value="momentum">动量策略</Option>
                <Option value="arbitrage">套利策略</Option>
              </Select>
            </Form.Item>

            <Form.Item
              name="symbols"
              label="适用股票"
              rules={[{ required: true, message: '请选择适用股票' }]}
            >
              <Select
                mode="tags"
                placeholder="输入股票代码，如 000001.SZ"
                tokenSeparators={[',', ' ', '\n']}
                filterOption={false}
              >
                <Option value="000001.SZ">000001.SZ 平安银行</Option>
                <Option value="600036.SH">600036.SH 招商银行</Option>
                <Option value="000002.SZ">000002.SZ 万科A</Option>
                <Option value="600519.SH">600519.SH 贵州茅台</Option>
              </Select>
            </Form.Item>
          </Col>

          <Col span={12}>
            {/* 策略参数 */}
            <Title level={5}>
              <Space>
                <SettingOutlined />
                策略参数
              </Space>
            </Title>

            {currentTemplate && (
              <>
                <Alert
                  message={currentTemplate.name}
                  description={currentTemplate.description}
                  type="info"
                  showIcon
                  style={{ marginBottom: 16 }}
                />

                {currentTemplate.parameters.map(param => renderParameterField(param))}
              </>
            )}
          </Col>
        </Row>

        <Divider />

        {/* 风险控制参数 */}
        <Row gutter={24}>
          <Col span={24}>
            <Title level={5}>风险控制</Title>
          </Col>

          <Col span={8}>
            <Form.Item
              name="max_position"
              label="最大仓位"
              initialValue={30}
            >
              <InputNumber
                style={{ width: '100%' }}
                min={1}
                max={100}
                addonAfter="%"
                placeholder="最大仓位百分比"
              />
            </Form.Item>
          </Col>

          <Col span={8}>
            <Form.Item
              name="stop_loss_percent"
              label="止损比例"
              initialValue={5}
            >
              <InputNumber
                style={{ width: '100%' }}
                min={0.5}
                max={20}
                step={0.5}
                addonAfter="%"
                placeholder="止损百分比"
              />
            </Form.Item>
          </Col>

          <Col span={8}>
            <Form.Item
              name="take_profit_percent"
              label="止盈比例"
              initialValue={10}
            >
              <InputNumber
                style={{ width: '100%' }}
                min={1}
                max={50}
                step={0.5}
                addonAfter="%"
                placeholder="止盈百分比"
              />
            </Form.Item>
          </Col>
        </Row>

        <Divider />

        {/* 执行设置 */}
        <Row gutter={24}>
          <Col span={24}>
            <Title level={5}>执行设置</Title>
          </Col>

          <Col span={8}>
            <Form.Item
              name="check_interval"
              label="检查间隔"
              initialValue={60}
            >
              <Select>
                <Option value={30}>30秒</Option>
                <Option value={60}>1分钟</Option>
                <Option value={300}>5分钟</Option>
                <Option value={900}>15分钟</Option>
                <Option value={3600}>1小时</Option>
              </Select>
            </Form.Item>
          </Col>

          <Col span={8}>
            <Form.Item
              name="auto_start"
              label="自动启动"
              valuePropName="checked"
              initialValue={false}
            >
              <Switch checkedChildren="启用" unCheckedChildren="禁用" />
            </Form.Item>
          </Col>

          <Col span={8}>
            <Form.Item
              name="paper_trading"
              label="模拟交易"
              valuePropName="checked"
              initialValue={true}
            >
              <Switch checkedChildren="模拟" unCheckedChildren="实盘" />
            </Form.Item>
          </Col>
        </Row>

        {/* 参数预览 */}
        <Card size="small" style={{ marginBottom: 16 }}>
          <Title level={5}>参数预览</Title>
          <div className="parameter-preview">
            {Object.entries(parameters).map(([key, value]) => (
              <Tag key={key} color="blue" style={{ margin: '2px' }}>
                {key}: {Array.isArray(value) ? value.join('-') : String(value)}
              </Tag>
            ))}
          </div>
        </Card>

        {/* 提交按钮 */}
        <Form.Item>
          <Space>
            <Button
              type="primary"
              htmlType="submit"
              loading={isSubmitting}
              disabled={disabled}
              icon={isEditMode ? <SettingOutlined /> : <PlayCircleOutlined />}
            >
              {isEditMode ? '更新策略' : '创建策略'}
            </Button>
            
            {onCancel && (
              <Button onClick={onCancel}>
                取消
              </Button>
            )}

            {isEditMode && strategy && (
              <Button
                danger
                icon={<DeleteOutlined />}
                onClick={() => {
                  // TODO: 实现删除策略功能
                  console.log('删除策略:', strategy.id)
                }}
              >
                删除策略
              </Button>
            )}
          </Space>
        </Form.Item>
      </Form>
    </Card>
  )
}

// 策略表单工具函数
export const strategyFormUtils = {
  // 验证策略参数
  validateParameters: (type: string, parameters: Record<string, any>): { valid: boolean; errors: string[] } => {
    const errors: string[] = []
    const template = STRATEGY_TEMPLATES[type as keyof typeof STRATEGY_TEMPLATES]
    
    if (!template) {
      errors.push('未知的策略类型')
      return { valid: false, errors }
    }

    template.parameters.forEach(param => {
      const value = parameters[param.key]
      
      if (param.required && (value === undefined || value === null)) {
        errors.push(`${param.name}为必填参数`)
        return
      }

      if (param.type === 'number' && typeof value === 'number') {
        if (param.min !== undefined && value < param.min) {
          errors.push(`${param.name}不能小于${param.min}`)
        }
        if (param.max !== undefined && value > param.max) {
          errors.push(`${param.name}不能大于${param.max}`)
        }
      }
    })

    return { valid: errors.length === 0, errors }
  },

  // 生成策略配置摘要
  generateSummary: (strategy: Partial<Strategy>): string => {
    const { type, parameters } = strategy
    
    switch (type) {
      case 'trend':
        return `趋势策略: 短期MA${parameters?.ma_short || 5}, 长期MA${parameters?.ma_long || 20}`
      case 'mean_reversion':
        return `均值回归: 周期${parameters?.lookback_period || 20}, 阈值${parameters?.deviation_threshold || 2}σ`
      case 'momentum':
        return `动量策略: 周期${parameters?.momentum_period || 10}, 强度${parameters?.momentum_strength || 'medium'}`
      default:
        return '自定义策略'
    }
  },

  // 估算策略性能
  estimatePerformance: (type: string, parameters: Record<string, any>) => {
    // 基于历史回测数据的简单估算
    const basePerformance = {
      trend: { expectedReturn: 0.12, volatility: 0.18, sharpeRatio: 0.67 },
      mean_reversion: { expectedReturn: 0.08, volatility: 0.12, sharpeRatio: 0.67 },
      momentum: { expectedReturn: 0.15, volatility: 0.22, sharpeRatio: 0.68 }
    }

    return basePerformance[type as keyof typeof basePerformance] || 
           { expectedReturn: 0.1, volatility: 0.15, sharpeRatio: 0.67 }
  }
}