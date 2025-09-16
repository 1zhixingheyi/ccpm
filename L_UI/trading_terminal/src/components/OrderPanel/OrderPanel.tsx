/**
 * 订单面板组件
 * 
 * 功能特性:
 * - 买入/卖出订单下单
 * - 多种订单类型支持
 * - 价格和数量验证
 * - 风险控制提示
 * - 快速下单功能
 * - 订单预览和确认
 */

import React, { useState, useEffect, useCallback, useMemo } from 'react';
import { useWebSocketService } from '../../hooks/useWebSocketService';
import './OrderPanel.css';

// 订单类型枚举
export enum OrderType {
  MARKET = 'market',        // 市价单
  LIMIT = 'limit',          // 限价单
  STOP = 'stop',            // 止损单
  STOP_LIMIT = 'stop_limit' // 止损限价单
}

// 订单方向枚举
export enum OrderSide {
  BUY = 'buy',
  SELL = 'sell'
}

// 订单数据接口
export interface OrderData {
  symbol: string;
  side: OrderSide;
  type: OrderType;
  quantity: number;
  price?: number;
  stopPrice?: number;
  timeInForce?: 'GTC' | 'IOC' | 'FOK';
  reduceOnly?: boolean;
}

// 账户信息接口
interface AccountInfo {
  availableBalance: number;
  frozenBalance: number;
  totalBalance: number;
  positions: Array<{
    symbol: string;
    quantity: number;
    avgPrice: number;
    unrealizedPnL: number;
  }>;
}

// 风险检查结果接口
interface RiskCheckResult {
  success: boolean;
  warnings: string[];
  errors: string[];
  maxQuantity?: number;
  estimatedCost?: number;
}

interface OrderPanelProps {
  symbol: string;
  initialSide?: OrderSide;
  initialPrice?: number;
  onOrderSubmit?: (order: OrderData) => void;
  theme?: 'light' | 'dark';
}

/**
 * 订单面板组件
 */
const OrderPanel: React.FC<OrderPanelProps> = ({
  symbol,
  initialSide = OrderSide.BUY,
  initialPrice,
  onOrderSubmit,
  theme = 'light',
}) => {
  // 状态管理
  const [side, setSide] = useState<OrderSide>(initialSide);
  const [orderType, setOrderType] = useState<OrderType>(OrderType.LIMIT);
  const [quantity, setQuantity] = useState<string>('');
  const [price, setPrice] = useState<string>(initialPrice?.toString() || '');
  const [stopPrice, setStopPrice] = useState<string>('');
  const [timeInForce, setTimeInForce] = useState<'GTC' | 'IOC' | 'FOK'>('GTC');
  const [reduceOnly, setReduceOnly] = useState(false);
  
  // UI状态
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [showConfirmation, setShowConfirmation] = useState(false);
  const [accountInfo, setAccountInfo] = useState<AccountInfo | null>(null);
  const [lastPrice, setLastPrice] = useState<number>(0);
  const [riskCheck, setRiskCheck] = useState<RiskCheckResult | null>(null);
  
  const wsService = useWebSocketService();

  // 监听实时价格更新
  useEffect(() => {
    if (!symbol) return;

    const handleTickerUpdate = (data: any) => {
      if (data.symbol === symbol) {
        setLastPrice(data.price);
        
        // 如果是市价单，自动更新价格参考
        if (orderType === OrderType.MARKET && !price) {
          setPrice(data.price.toString());
        }
      }
    };

    wsService.on('ticker', handleTickerUpdate);
    wsService.subscribeTicker(symbol);

    return () => {
      wsService.off('ticker', handleTickerUpdate);
      wsService.unsubscribeTicker(symbol);
    };
  }, [symbol, orderType, price, wsService]);

  // 监听价格变化，更新初始价格
  useEffect(() => {
    if (initialPrice !== undefined) {
      setPrice(initialPrice.toString());
    }
  }, [initialPrice]);

  // 获取账户信息
  useEffect(() => {
    // 模拟获取账户信息
    const mockAccountInfo: AccountInfo = {
      availableBalance: 100000,
      frozenBalance: 5000,
      totalBalance: 105000,
      positions: [
        {
          symbol: '000001.SZ',
          quantity: 1000,
          avgPrice: 12.50,
          unrealizedPnL: 150.00,
        },
      ],
    };
    setAccountInfo(mockAccountInfo);
  }, []);

  // 风险检查
  const performRiskCheck = useCallback((): RiskCheckResult => {
    const warnings: string[] = [];
    const errors: string[] = [];
    
    const qty = parseFloat(quantity);
    const prc = parseFloat(price);
    
    if (!accountInfo) {
      errors.push('账户信息加载中，请稍候');
      return { success: false, warnings, errors };
    }
    
    // 数量验证
    if (isNaN(qty) || qty <= 0) {
      errors.push('请输入有效的交易数量');
    } else if (qty % 100 !== 0) {
      warnings.push('建议按100股整数倍交易');
    }
    
    // 价格验证（限价单）
    if (orderType === OrderType.LIMIT) {
      if (isNaN(prc) || prc <= 0) {
        errors.push('请输入有效的限价');
      } else if (lastPrice > 0) {
        const priceDeviation = Math.abs(prc - lastPrice) / lastPrice;
        if (priceDeviation > 0.1) {
          warnings.push(`价格偏离市价${(priceDeviation * 100).toFixed(1)}%`);
        }
      }
    }
    
    // 资金检查（买入订单）
    if (side === OrderSide.BUY && orderType === OrderType.LIMIT) {
      const estimatedCost = qty * prc;
      if (estimatedCost > accountInfo.availableBalance) {
        errors.push('可用资金不足');
      } else if (estimatedCost > accountInfo.availableBalance * 0.9) {
        warnings.push('将使用超过90%的可用资金');
      }
    }
    
    // 持仓检查（卖出订单）
    if (side === OrderSide.SELL) {
      const position = accountInfo.positions.find(p => p.symbol === symbol);
      const availableQty = position?.quantity || 0;
      
      if (qty > availableQty) {
        errors.push('可用持仓不足');
      }
    }
    
    return {
      success: errors.length === 0,
      warnings,
      errors,
      maxQuantity: side === OrderSide.BUY 
        ? Math.floor(accountInfo.availableBalance / (prc || lastPrice || 1))
        : accountInfo.positions.find(p => p.symbol === symbol)?.quantity || 0,
      estimatedCost: side === OrderSide.BUY ? qty * (prc || lastPrice || 0) : 0,
    };
  }, [quantity, price, orderType, side, symbol, lastPrice, accountInfo]);

  // 实时风险检查
  useEffect(() => {
    if (quantity && (orderType !== OrderType.LIMIT || price)) {
      const result = performRiskCheck();
      setRiskCheck(result);
    } else {
      setRiskCheck(null);
    }
  }, [quantity, price, orderType, side, performRiskCheck]);

  // 快速数量设置
  const setQuickQuantity = (percent: number) => {
    if (!accountInfo) return;
    
    let maxQty: number;
    if (side === OrderSide.BUY) {
      const prc = parseFloat(price) || lastPrice || 1;
      maxQty = Math.floor((accountInfo.availableBalance * percent) / prc);
    } else {
      const position = accountInfo.positions.find(p => p.symbol === symbol);
      maxQty = Math.floor((position?.quantity || 0) * percent);
    }
    
    // 调整为100股整数倍
    maxQty = Math.floor(maxQty / 100) * 100;
    setQuantity(maxQty.toString());
  };

  // 提交订单
  const handleSubmitOrder = async () => {
    const riskResult = performRiskCheck();
    
    if (!riskResult.success) {
      alert('订单验证失败：' + riskResult.errors.join(', '));
      return;
    }

    if (riskResult.warnings.length > 0) {
      if (!confirm(`风险提示：${riskResult.warnings.join(', ')}\n\n是否继续提交订单？`)) {
        return;
      }
    }

    setIsSubmitting(true);
    
    try {
      const orderData: OrderData = {
        symbol,
        side,
        type: orderType,
        quantity: parseFloat(quantity),
        timeInForce,
        reduceOnly,
      };

      // 添加价格信息
      if (orderType === OrderType.LIMIT || orderType === OrderType.STOP_LIMIT) {
        orderData.price = parseFloat(price);
      }
      
      if (orderType === OrderType.STOP || orderType === OrderType.STOP_LIMIT) {
        orderData.stopPrice = parseFloat(stopPrice);
      }

      // 调用回调函数
      if (onOrderSubmit) {
        await onOrderSubmit(orderData);
      } else {
        // 模拟API调用
        await new Promise(resolve => setTimeout(resolve, 1000));
        console.log('提交订单:', orderData);
      }

      // 重置表单
      setQuantity('');
      if (orderType === OrderType.MARKET) {
        setPrice('');
      }
      setStopPrice('');
      
      alert('订单提交成功！');
      
    } catch (error) {
      console.error('订单提交失败:', error);
      alert('订单提交失败，请重试');
    } finally {
      setIsSubmitting(false);
    }
  };

  // 计算预估成本/收入
  const estimatedValue = useMemo(() => {
    const qty = parseFloat(quantity);
    const prc = orderType === OrderType.MARKET ? lastPrice : parseFloat(price);
    
    if (isNaN(qty) || isNaN(prc)) return 0;
    return qty * prc;
  }, [quantity, price, orderType, lastPrice]);

  return (
    <div className={`order-panel ${theme}`}>
      {/* 标题栏 */}
      <div className="order-panel-header">
        <h3>交易面板</h3>
        <div className="symbol-info">
          <span className="symbol">{symbol}</span>
          <span className="last-price">
            ¥{lastPrice > 0 ? lastPrice.toFixed(2) : '--'}
          </span>
        </div>
      </div>

      {/* 买卖方向选择 */}
      <div className="side-selector">
        <button
          className={`side-button buy-button ${side === OrderSide.BUY ? 'active' : ''}`}
          onClick={() => setSide(OrderSide.BUY)}
        >
          买入
        </button>
        <button
          className={`side-button sell-button ${side === OrderSide.SELL ? 'active' : ''}`}
          onClick={() => setSide(OrderSide.SELL)}
        >
          卖出
        </button>
      </div>

      {/* 订单类型选择 */}
      <div className="form-group">
        <label className="form-label">订单类型</label>
        <select 
          value={orderType} 
          onChange={(e) => setOrderType(e.target.value as OrderType)}
          className="form-select"
        >
          <option value={OrderType.LIMIT}>限价单</option>
          <option value={OrderType.MARKET}>市价单</option>
          <option value={OrderType.STOP}>止损单</option>
          <option value={OrderType.STOP_LIMIT}>止损限价单</option>
        </select>
      </div>

      {/* 价格输入 */}
      {(orderType === OrderType.LIMIT || orderType === OrderType.STOP_LIMIT) && (
        <div className="form-group">
          <label className="form-label">限价</label>
          <div className="price-input-group">
            <input
              type="number"
              value={price}
              onChange={(e) => setPrice(e.target.value)}
              placeholder="请输入价格"
              className="form-input price-input"
              step="0.01"
            />
            <div className="price-buttons">
              <button 
                type="button"
                onClick={() => setPrice((lastPrice * 0.99).toFixed(2))}
                className="price-adj-button"
              >
                -1%
              </button>
              <button 
                type="button"
                onClick={() => setPrice((lastPrice * 1.01).toFixed(2))}
                className="price-adj-button"
              >
                +1%
              </button>
            </div>
          </div>
        </div>
      )}

      {/* 止损价格输入 */}
      {(orderType === OrderType.STOP || orderType === OrderType.STOP_LIMIT) && (
        <div className="form-group">
          <label className="form-label">止损价格</label>
          <input
            type="number"
            value={stopPrice}
            onChange={(e) => setStopPrice(e.target.value)}
            placeholder="请输入止损价格"
            className="form-input"
            step="0.01"
          />
        </div>
      )}

      {/* 数量输入 */}
      <div className="form-group">
        <label className="form-label">数量</label>
        <div className="quantity-input-group">
          <input
            type="number"
            value={quantity}
            onChange={(e) => setQuantity(e.target.value)}
            placeholder="请输入数量"
            className="form-input quantity-input"
            step="100"
          />
          <div className="quantity-buttons">
            <button onClick={() => setQuickQuantity(0.25)} className="qty-button">25%</button>
            <button onClick={() => setQuickQuantity(0.5)} className="qty-button">50%</button>
            <button onClick={() => setQuickQuantity(0.75)} className="qty-button">75%</button>
            <button onClick={() => setQuickQuantity(1)} className="qty-button">全部</button>
          </div>
        </div>
      </div>

      {/* 高级选项 */}
      <div className="advanced-options">
        <div className="form-group">
          <label className="form-label">有效期</label>
          <select 
            value={timeInForce} 
            onChange={(e) => setTimeInForce(e.target.value as 'GTC' | 'IOC' | 'FOK')}
            className="form-select"
          >
            <option value="GTC">撤销前有效</option>
            <option value="IOC">立即执行或撤销</option>
            <option value="FOK">全部执行或撤销</option>
          </select>
        </div>
        
        <div className="checkbox-group">
          <label className="checkbox-label">
            <input
              type="checkbox"
              checked={reduceOnly}
              onChange={(e) => setReduceOnly(e.target.checked)}
            />
            只减仓
          </label>
        </div>
      </div>

      {/* 风险提示 */}
      {riskCheck && (
        <div className="risk-check">
          {riskCheck.errors.map((error, index) => (
            <div key={index} className="risk-error">⚠️ {error}</div>
          ))}
          {riskCheck.warnings.map((warning, index) => (
            <div key={index} className="risk-warning">⚡ {warning}</div>
          ))}
        </div>
      )}

      {/* 订单预览 */}
      {quantity && (orderType === OrderType.MARKET || price) && (
        <div className="order-preview">
          <div className="preview-row">
            <span>预估{side === OrderSide.BUY ? '成本' : '收入'}:</span>
            <span className="preview-value">¥{estimatedValue.toLocaleString()}</span>
          </div>
          {accountInfo && (
            <div className="preview-row">
              <span>可用余额:</span>
              <span className="preview-value">¥{accountInfo.availableBalance.toLocaleString()}</span>
            </div>
          )}
        </div>
      )}

      {/* 提交按钮 */}
      <button
        onClick={handleSubmitOrder}
        disabled={isSubmitting || !quantity || (orderType === OrderType.LIMIT && !price) || (riskCheck && !riskCheck.success)}
        className={`submit-button ${side === OrderSide.BUY ? 'buy-submit' : 'sell-submit'}`}
      >
        {isSubmitting 
          ? '提交中...' 
          : `${side === OrderSide.BUY ? '买入' : '卖出'} ${symbol}`
        }
      </button>

      {/* 账户信息 */}
      {accountInfo && (
        <div className="account-summary">
          <div className="summary-row">
            <span>总资产:</span>
            <span>¥{accountInfo.totalBalance.toLocaleString()}</span>
          </div>
          <div className="summary-row">
            <span>可用:</span>
            <span>¥{accountInfo.availableBalance.toLocaleString()}</span>
          </div>
          <div className="summary-row">
            <span>冻结:</span>
            <span>¥{accountInfo.frozenBalance.toLocaleString()}</span>
          </div>
        </div>
      )}
    </div>
  );
};

export default OrderPanel;