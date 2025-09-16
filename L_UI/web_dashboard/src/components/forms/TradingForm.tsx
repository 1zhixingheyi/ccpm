/**
 * 交易下单表单组件
 * 专业的股票交易下单界面，支持市价单、限价单、止损单等
 * 集成实时价格、仓位检查、风控验证
 */

import React, { useState, useEffect, useCallback } from 'react'
import { 
  Form, 
  Input, 
  InputNumber, 
  Select, 
  Button, 
  Radio, 
  Switch, 
  Card, 
  Row, 
  Col, 
  Space,
  message,
  Divider,
  Typography,
  Tag
} from 'antd'
import { 
  ShoppingCartOutlined, 
  DollarOutlined, 
  PercentageOutlined,
  StockOutlined,
  CalculatorOutlined,
  ExclamationCircleOutlined
} from '@ant-design/icons'
import { OrderRequest, MarketData } from '../../types'
import { useTradingStore } from '../../stores/trading'
import { DesignTokens } from '../../styles/design-tokens'

const { Option } = Select
const { Text } = Typography

export interface TradingFormProps {
  symbol?: string
  onSubmit?: (order: OrderRequest) => void
  onCancel?: () => void
  disabled?: boolean
  className?: string
}

export const TradingForm: React.FC<TradingFormProps> = ({
  symbol,
  onSubmit,
  onCancel,
  disabled = false,
  className = ''
}) => {
  const [form] = Form.useForm()
  const [orderSide, setOrderSide] = useState<'buy' | 'sell'>('buy')
  const [orderType, setOrderType] = useState<'market' | 'limit'>('limit')
  const [quantity, setQuantity] = useState<number>(100)
  const [price, setPrice] = useState<number>(0)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [estimatedAmount, setEstimatedAmount] = useState<number>(0)

  const { 
    marketData, 
    selectedSymbol,
    availableCash,
    positions,
    placeOrder 
  } = useTradingStore()

  const currentSymbol = symbol || selectedSymbol
  const currentMarketData = marketData[currentSymbol]
  const currentPosition = positions.find(p => p.symbol === currentSymbol)

  // 计算预估成交金额
  useEffect(() => {
    if (quantity && price) {
      const amount = quantity * price
      setEstimatedAmount(amount)
    } else if (quantity && currentMarketData && orderType === 'market') {
      const marketPrice = orderSide === 'buy' 
        ? currentMarketData.price * 1.001  // 买入时加0.1%滑点
        : currentMarketData.price * 0.999  // 卖出时减0.1%滑点
      setEstimatedAmount(quantity * marketPrice)
    }
  }, [quantity, price, orderType, orderSide, currentMarketData])

  // 更新价格为当前市价
  const updateToMarketPrice = useCallback(() => {
    if (currentMarketData) {
      setPrice(currentMarketData.price)
      form.setFieldsValue({ price: currentMarketData.price })
    }
  }, [currentMarketData, form])

  // 快速设置数量
  const setQuickQuantity = useCallback((multiple: number) => {
    const baseQuantity = 100 * multiple
    setQuantity(baseQuantity)
    form.setFieldsValue({ quantity: baseQuantity })
  }, [form])

  // 全仓买入
  const setBuyAll = useCallback(() => {
    if (currentMarketData && availableCash > 0) {
      const estimatedPrice = orderType === 'limit' ? price : currentMarketData.price
      if (estimatedPrice > 0) {
        const maxQuantity = Math.floor(availableCash / estimatedPrice / 100) * 100 // 按手数计算
        setQuantity(maxQuantity)
        form.setFieldsValue({ quantity: maxQuantity })
      }
    }
  }, [currentMarketData, availableCash, orderType, price, form])

  // 全部卖出
  const setSellAll = useCallback(() => {
    if (currentPosition) {
      setQuantity(currentPosition.quantity)
      form.setFieldsValue({ quantity: currentPosition.quantity })
    }
  }, [currentPosition, form])

  // 提交订单
  const handleSubmit = async (values: any) => {
    setIsSubmitting(true)
    
    try {
      const orderRequest: OrderRequest = {
        symbol: currentSymbol,
        side: orderSide,
        type: orderType,
        quantity: values.quantity,
        price: orderType === 'limit' ? values.price : undefined,
        timeInForce: values.timeInForce || 'GTC',
        clientOrderId: `web_${Date.now()}`
      }

      // 风控检查
      const riskCheck = performRiskCheck(orderRequest)
      if (!riskCheck.passed) {
        message.warning(riskCheck.message)
        return
      }

      // 提交订单
      await placeOrder(orderRequest)
      onSubmit?.(orderRequest)
      
      message.success('订单提交成功')
      form.resetFields()
      setQuantity(100)
      setPrice(0)
      
    } catch (error) {
      message.error(error instanceof Error ? error.message : '下单失败')
    } finally {
      setIsSubmitting(false)
    }
  }

  // 风控检查
  const performRiskCheck = (order: OrderRequest): { passed: boolean; message?: string } => {
    // 资金检查
    if (order.side === 'buy') {
      const requiredCash = (order.price || currentMarketData?.price || 0) * order.quantity
      if (requiredCash > availableCash) {
        return { passed: false, message: '可用资金不足' }
      }
    }

    // 持仓检查
    if (order.side === 'sell') {
      const availableQuantity = currentPosition?.quantity || 0
      if (order.quantity > availableQuantity) {
        return { passed: false, message: '可卖数量不足' }
      }
    }

    // 价格检查
    if (order.type === 'limit' && order.price && currentMarketData) {
      const priceLimit = 0.1 // 10%涨跌停限制
      const upperLimit = currentMarketData.prevClose * (1 + priceLimit)
      const lowerLimit = currentMarketData.prevClose * (1 - priceLimit)
      
      if (order.price > upperLimit || order.price < lowerLimit) {
        return { passed: false, message: '价格超出涨跌停限制' }
      }
    }

    return { passed: true }
  }

  return (
    <Card 
      title="交易下单" 
      className={`trading-form ${className}`}
      extra={
        currentMarketData && (
          <Space>
            <Text strong>{currentSymbol}</Text>
            <Text 
              style={{ 
                color: currentMarketData.change >= 0 
                  ? DesignTokens.colors.up 
                  : DesignTokens.colors.down
              }}
            >
              ¥{currentMarketData.price.toFixed(2)}
            </Text>
            <Text 
              type="secondary"
              style={{ 
                color: currentMarketData.change >= 0 
                  ? DesignTokens.colors.up 
                  : DesignTokens.colors.down
              }}
            >
              {currentMarketData.change >= 0 ? '+' : ''}
              {currentMarketData.changePercent.toFixed(2)}%
            </Text>
          </Space>
        )
      }
    >
      <Form
        form={form}
        layout="vertical"
        onFinish={handleSubmit}
        initialValues={{
          side: 'buy',
          type: 'limit',
          quantity: 100,
          timeInForce: 'GTC'
        }}
        disabled={disabled}
      >
        {/* 买卖方向 */}
        <Form.Item name="side" label="交易方向">
          <Radio.Group 
            value={orderSide}
            onChange={(e) => setOrderSide(e.target.value)}
            size="large"
          >
            <Radio.Button 
              value="buy" 
              style={{ 
                backgroundColor: orderSide === 'buy' ? DesignTokens.colors.up : undefined,
                borderColor: DesignTokens.colors.up,
                color: orderSide === 'buy' ? '#fff' : DesignTokens.colors.up
              }}
            >
              <ShoppingCartOutlined /> 买入
            </Radio.Button>
            <Radio.Button 
              value="sell"
              style={{ 
                backgroundColor: orderSide === 'sell' ? DesignTokens.colors.down : undefined,
                borderColor: DesignTokens.colors.down,
                color: orderSide === 'sell' ? '#fff' : DesignTokens.colors.down
              }}
            >
              <DollarOutlined /> 卖出
            </Radio.Button>
          </Radio.Group>
        </Form.Item>

        {/* 订单类型 */}
        <Form.Item name="type" label="订单类型">
          <Radio.Group 
            value={orderType}
            onChange={(e) => setOrderType(e.target.value)}
          >
            <Radio value="market">市价单</Radio>
            <Radio value="limit">限价单</Radio>
          </Radio.Group>
        </Form.Item>

        {/* 交易数量 */}
        <Form.Item 
          name="quantity" 
          label="交易数量"
          rules={[
            { required: true, message: '请输入交易数量' },
            { 
              validator: (_, value) => {
                if (value <= 0) return Promise.reject('数量必须大于0')
                if (value % 100 !== 0) return Promise.reject('数量必须为100的整数倍')
                return Promise.resolve()
              }
            }
          ]}
        >
          <InputNumber
            style={{ width: '100%' }}
            min={100}
            step={100}
            addonAfter="股"
            placeholder="请输入交易数量"
            value={quantity}
            onChange={(value) => setQuantity(value || 100)}
            formatter={(value) => `${value}`.replace(/\B(?=(\d{3})+(?!\d))/g, ',')}
            parser={(value) => value!.replace(/\$\s?|(,*)/g, '')}
          />
        </Form.Item>

        {/* 快速数量设置 */}
        <Form.Item>
          <Space wrap>
            <Button size="small" onClick={() => setQuickQuantity(1)}>1手</Button>
            <Button size="small" onClick={() => setQuickQuantity(5)}>5手</Button>
            <Button size="small" onClick={() => setQuickQuantity(10)}>10手</Button>
            {orderSide === 'buy' ? (
              <Button 
                size="small" 
                type="link" 
                onClick={setBuyAll}
                disabled={!currentMarketData || availableCash <= 0}
              >
                全仓买入
              </Button>
            ) : (
              <Button 
                size="small" 
                type="link" 
                onClick={setSellAll}
                disabled={!currentPosition || currentPosition.quantity <= 0}
              >
                全部卖出
              </Button>
            )}
          </Space>
        </Form.Item>

        {/* 交易价格 (限价单时显示) */}
        {orderType === 'limit' && (
          <Form.Item 
            name="price" 
            label="交易价格"
            rules={[
              { required: true, message: '请输入交易价格' },
              { 
                validator: (_, value) => {
                  if (value <= 0) return Promise.reject('价格必须大于0')
                  return Promise.resolve()
                }
              }
            ]}
          >
            <Input
              type="number"
              step="0.01"
              addonAfter={
                <Button 
                  type="link" 
                  size="small" 
                  onClick={updateToMarketPrice}
                  disabled={!currentMarketData}
                >
                  市价
                </Button>
              }
              placeholder="请输入价格"
              value={price}
              onChange={(e) => setPrice(parseFloat(e.target.value) || 0)}
            />
          </Form.Item>
        )}

        {/* 有效期设置 */}
        <Form.Item name="timeInForce" label="订单有效期">
          <Select>
            <Option value="GTC">当日有效</Option>
            <Option value="IOC">立即成交或撤销</Option>
            <Option value="FOK">全部成交或撤销</Option>
          </Select>
        </Form.Item>

        <Divider />

        {/* 订单预览 */}
        <div className="order-preview">
          <Row gutter={[16, 8]}>
            <Col span={12}>
              <Text type="secondary">预估金额:</Text>
            </Col>
            <Col span={12} style={{ textAlign: 'right' }}>
              <Text strong>¥{estimatedAmount.toLocaleString()}</Text>
            </Col>
            
            <Col span={12}>
              <Text type="secondary">可用{orderSide === 'buy' ? '资金' : '股数'}:</Text>
            </Col>
            <Col span={12} style={{ textAlign: 'right' }}>
              <Text>
                {orderSide === 'buy' 
                  ? `¥${availableCash.toLocaleString()}`
                  : `${currentPosition?.quantity || 0}股`
                }
              </Text>
            </Col>

            {currentMarketData && (
              <>
                <Col span={12}>
                  <Text type="secondary">当前价格:</Text>
                </Col>
                <Col span={12} style={{ textAlign: 'right' }}>
                  <Text 
                    style={{ 
                      color: currentMarketData.change >= 0 
                        ? DesignTokens.colors.up 
                        : DesignTokens.colors.down
                    }}
                  >
                    ¥{currentMarketData.price.toFixed(2)}
                  </Text>
                </Col>
              </>
            )}
          </Row>
        </div>

        <Divider />

        {/* 风险提示 */}
        {getRiskWarnings().length > 0 && (
          <div className="risk-warnings">
            <Text type="warning">
              <ExclamationCircleOutlined /> 风险提示:
            </Text>
            {getRiskWarnings().map((warning, index) => (
              <div key={index} className="risk-warning-item">
                <Tag color="orange">{warning}</Tag>
              </div>
            ))}
          </div>
        )}

        {/* 操作按钮 */}
        <Form.Item>
          <Space style={{ width: '100%', justifyContent: 'space-between' }}>
            {onCancel && (
              <Button onClick={onCancel}>
                取消
              </Button>
            )}
            
            <Button
              type="primary"
              htmlType="submit"
              loading={isSubmitting}
              disabled={disabled || !currentSymbol}
              size="large"
              style={{
                backgroundColor: orderSide === 'buy' 
                  ? DesignTokens.colors.up 
                  : DesignTokens.colors.down,
                borderColor: orderSide === 'buy' 
                  ? DesignTokens.colors.up 
                  : DesignTokens.colors.down
              }}
            >
              <StockOutlined />
              {orderSide === 'buy' ? '买入' : '卖出'} {currentSymbol}
            </Button>
          </Space>
        </Form.Item>
      </Form>
    </Card>
  )

  // 获取风险警告
  function getRiskWarnings(): string[] {
    const warnings: string[] = []
    
    if (!currentMarketData) {
      warnings.push('无法获取实时价格')
      return warnings
    }

    // 资金风险
    if (orderSide === 'buy' && estimatedAmount > availableCash) {
      warnings.push('资金不足')
    }

    // 持仓风险  
    if (orderSide === 'sell' && quantity > (currentPosition?.quantity || 0)) {
      warnings.push('持仓数量不足')
    }

    // 价格风险
    if (orderType === 'limit' && price > 0) {
      const priceDeviation = Math.abs((price - currentMarketData.price) / currentMarketData.price)
      if (priceDeviation > 0.05) { // 超过5%价差
        warnings.push('价格偏离市价较大')
      }
    }

    // 大额交易风险
    if (estimatedAmount > availableCash * 0.5) {
      warnings.push('大额交易，注意仓位控制')
    }

    // 涨跌停风险
    const changePercent = Math.abs(currentMarketData.changePercent)
    if (changePercent > 8) {
      warnings.push('价格波动剧烈')
    }

    return warnings
  }
}

// 交易表单工具函数
export const tradingFormUtils = {
  // 计算手续费
  calculateFee: (amount: number, side: 'buy' | 'sell'): number => {
    const rate = side === 'buy' ? 0.0003 : 0.0013 // 买入0.03%, 卖出0.13%
    return Math.max(amount * rate, side === 'buy' ? 5 : 5) // 最低5元
  },

  // 计算印花税 (仅卖出)
  calculateStampTax: (amount: number): number => {
    return amount * 0.001 // 0.1%
  },

  // 计算净收金额
  calculateNetAmount: (grossAmount: number, side: 'buy' | 'sell'): number => {
    const fee = tradingFormUtils.calculateFee(grossAmount, side)
    const tax = side === 'sell' ? tradingFormUtils.calculateStampTax(grossAmount) : 0
    
    return side === 'buy' 
      ? grossAmount + fee
      : grossAmount - fee - tax
  },

  // 验证股票代码格式
  validateSymbol: (symbol: string): boolean => {
    const pattern = /^[0-9]{6}\.(SH|SZ)$/
    return pattern.test(symbol)
  },

  // 获取交易建议
  getTradingAdvice: (marketData: MarketData): {
    action: 'strong_buy' | 'buy' | 'hold' | 'sell' | 'strong_sell'
    reason: string
  } => {
    const { changePercent, volume } = marketData
    
    if (changePercent > 5 && volume > 100000) {
      return { action: 'strong_buy', reason: '强势上涨且放量' }
    } else if (changePercent > 2) {
      return { action: 'buy', reason: '温和上涨' }
    } else if (changePercent < -5 && volume > 100000) {
      return { action: 'strong_sell', reason: '重挫且放量' }
    } else if (changePercent < -2) {
      return { action: 'sell', reason: '温和下跌' }
    } else {
      return { action: 'hold', reason: '震荡整理' }
    }
  }
}