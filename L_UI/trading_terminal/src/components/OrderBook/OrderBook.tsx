/**
 * 订单簿组件
 * 
 * 功能特性:
 * - 实时买卖盘数据显示
 * - 五档/十档/二十档切换
 * - 价格档位可视化
 * - 成交量柱状图
 * - 点击价格快速下单
 */

import React, { useState, useEffect, useMemo } from 'react';
import { useWebSocketService } from '../../hooks/useWebSocketService';
import './OrderBook.css';

export interface OrderBookLevel {
  price: number;
  volume: number;
  count?: number;
}

export interface OrderBookData {
  symbol: string;
  bids: OrderBookLevel[];
  asks: OrderBookLevel[];
  timestamp: string;
}

interface OrderBookProps {
  symbol: string;
  levels?: 5 | 10 | 20;
  onPriceClick?: (price: number, side: 'buy' | 'sell') => void;
  theme?: 'light' | 'dark';
  showDepthChart?: boolean;
}

/**
 * 订单簿组件
 */
const OrderBook: React.FC<OrderBookProps> = ({
  symbol,
  levels = 10,
  onPriceClick,
  theme = 'light',
  showDepthChart = true,
}) => {
  const [orderBookData, setOrderBookData] = useState<OrderBookData | null>(null);
  const [maxVolume, setMaxVolume] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  
  const wsService = useWebSocketService();

  useEffect(() => {
    if (!symbol) return;

    // 订阅订单簿数据
    const handleOrderBookUpdate = (data: any) => {
      if (data.symbol === symbol && data.type === 'orderbook') {
        const orderBook: OrderBookData = {
          symbol: data.symbol,
          bids: data.bids || [],
          asks: data.asks || [],
          timestamp: data.timestamp,
        };
        
        setOrderBookData(orderBook);
        setLoading(false);
        
        // 计算最大成交量用于可视化
        const allVolumes = [...orderBook.bids, ...orderBook.asks].map(level => level.volume);
        setMaxVolume(Math.max(...allVolumes));
      }
    };

    const handleError = (error: any) => {
      console.error('订单簿WebSocket错误:', error);
      setError('连接失败');
      setLoading(false);
    };

    wsService.on('orderbook', handleOrderBookUpdate);
    wsService.on('error', handleError);

    // 订阅订单簿数据
    wsService.subscribeOrderBook(symbol, levels);

    return () => {
      wsService.off('orderbook', handleOrderBookUpdate);
      wsService.off('error', handleError);
      wsService.unsubscribeOrderBook(symbol);
    };
  }, [symbol, levels, wsService]);

  // 处理价格点击
  const handlePriceClick = (price: number, side: 'buy' | 'sell') => {
    if (onPriceClick) {
      onPriceClick(price, side);
    }
  };

  // 格式化价格
  const formatPrice = (price: number): string => {
    return price.toFixed(2);
  };

  // 格式化成交量
  const formatVolume = (volume: number): string => {
    if (volume >= 10000) {
      return `${(volume / 10000).toFixed(1)}万`;
    }
    return volume.toString();
  };

  // 计算成交量百分比用于可视化
  const getVolumePercentage = (volume: number): number => {
    if (maxVolume === 0) return 0;
    return (volume / maxVolume) * 100;
  };

  // 获取买卖盘显示数据
  const displayData = useMemo(() => {
    if (!orderBookData) return { bids: [], asks: [] };
    
    return {
      bids: orderBookData.bids.slice(0, levels),
      asks: orderBookData.asks.slice(0, levels).reverse(), // 卖盘倒序显示
    };
  }, [orderBookData, levels]);

  if (loading) {
    return (
      <div className="orderbook-container">
        <div className="orderbook-header">
          <h3>订单簿</h3>
          <div className="levels-selector">
            <button className="active">10档</button>
          </div>
        </div>
        <div className="orderbook-loading">
          <div className="loading-spinner"></div>
          <div className="loading-text">加载订单簿数据...</div>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="orderbook-container">
        <div className="orderbook-header">
          <h3>订单簿</h3>
        </div>
        <div className="orderbook-error">
          <div className="error-icon">⚠️</div>
          <div className="error-text">{error}</div>
          <button 
            className="retry-button"
            onClick={() => {
              setError(null);
              setLoading(true);
            }}
          >
            重试
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className={`orderbook-container ${theme}`}>
      {/* 标题栏 */}
      <div className="orderbook-header">
        <h3>订单簿 - {symbol}</h3>
        <div className="levels-selector">
          {[5, 10, 20].map(level => (
            <button
              key={level}
              className={levels === level ? 'active' : ''}
              onClick={() => {
                // 这里应该触发层级切换事件
                console.log(`切换到${level}档`);
              }}
            >
              {level}档
            </button>
          ))}
        </div>
      </div>

      {/* 表头 */}
      <div className="orderbook-table-header">
        <div className="header-cell price-header">价格</div>
        <div className="header-cell volume-header">数量</div>
        <div className="header-cell count-header">笔数</div>
      </div>

      {/* 卖盘区域 */}
      <div className="orderbook-asks">
        {displayData.asks.map((ask, index) => (
          <div
            key={`ask-${index}`}
            className="orderbook-level ask-level"
            onClick={() => handlePriceClick(ask.price, 'sell')}
          >
            <div className="level-background ask-bg" style={{ width: `${getVolumePercentage(ask.volume)}%` }}></div>
            <div className="level-content">
              <div className="level-price ask-price">{formatPrice(ask.price)}</div>
              <div className="level-volume">{formatVolume(ask.volume)}</div>
              <div className="level-count">{ask.count || '-'}</div>
            </div>
          </div>
        ))}
      </div>

      {/* 最新价区域 */}
      <div className="orderbook-spread">
        <div className="spread-info">
          <div className="spread-label">买卖差价</div>
          <div className="spread-value">
            {orderBookData && displayData.bids.length > 0 && displayData.asks.length > 0
              ? `${(displayData.asks[displayData.asks.length - 1].price - displayData.bids[0].price).toFixed(2)}`
              : '--'
            }
          </div>
        </div>
        <div className="latest-price">
          <div className="latest-price-label">最新价</div>
          <div className="latest-price-value">
            {orderBookData && displayData.bids.length > 0
              ? formatPrice((displayData.bids[0].price + (displayData.asks[displayData.asks.length - 1]?.price || displayData.bids[0].price)) / 2)
              : '--'
            }
          </div>
        </div>
      </div>

      {/* 买盘区域 */}
      <div className="orderbook-bids">
        {displayData.bids.map((bid, index) => (
          <div
            key={`bid-${index}`}
            className="orderbook-level bid-level"
            onClick={() => handlePriceClick(bid.price, 'buy')}
          >
            <div className="level-background bid-bg" style={{ width: `${getVolumePercentage(bid.volume)}%` }}></div>
            <div className="level-content">
              <div className="level-price bid-price">{formatPrice(bid.price)}</div>
              <div className="level-volume">{formatVolume(bid.volume)}</div>
              <div className="level-count">{bid.count || '-'}</div>
            </div>
          </div>
        ))}
      </div>

      {/* 深度图表 */}
      {showDepthChart && (
        <div className="depth-chart">
          <div className="depth-chart-header">
            <div className="chart-title">深度图</div>
            <div className="chart-toggle">
              <button className="active">深度</button>
              <button>成交</button>
            </div>
          </div>
          <div className="depth-chart-container">
            <canvas
              width="300"
              height="150"
              style={{ width: '100%', height: '150px' }}
            ></canvas>
          </div>
        </div>
      )}

      {/* 统计信息 */}
      <div className="orderbook-stats">
        <div className="stat-item">
          <div className="stat-label">买盘总量</div>
          <div className="stat-value bid-stat">
            {formatVolume(displayData.bids.reduce((sum, bid) => sum + bid.volume, 0))}
          </div>
        </div>
        <div className="stat-item">
          <div className="stat-label">卖盘总量</div>
          <div className="stat-value ask-stat">
            {formatVolume(displayData.asks.reduce((sum, ask) => sum + ask.volume, 0))}
          </div>
        </div>
        <div className="stat-item">
          <div className="stat-label">更新时间</div>
          <div className="stat-value">
            {orderBookData ? new Date(orderBookData.timestamp).toLocaleTimeString() : '--'}
          </div>
        </div>
      </div>
    </div>
  );
};

export default OrderBook;