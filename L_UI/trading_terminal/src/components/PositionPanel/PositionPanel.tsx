/**
 * 持仓面板组件
 * 
 * 功能特性:
 * - 持仓列表展示
 * - 实时盈亏计算
 * - 持仓统计信息
 * - 快速平仓操作
 * - 持仓风险监控
 * - 持仓分组和过滤
 */

import React, { useState, useEffect, useMemo } from 'react';
import { useWebSocketService } from '../../hooks/useWebSocketService';
import './PositionPanel.css';

// 持仓信息接口
export interface Position {
  symbol: string;
  name: string;
  quantity: number;
  availableQuantity: number;
  avgPrice: number;
  currentPrice: number;
  unrealizedPnL: number;
  unrealizedPnLPercent: number;
  marketValue: number;
  costBasis: number;
  side: 'long' | 'short';
  timestamp: string;
}

// 持仓统计信息接口
interface PositionSummary {
  totalPositions: number;
  totalMarketValue: number;
  totalCostBasis: number;
  totalUnrealizedPnL: number;
  totalUnrealizedPnLPercent: number;
  profitablePositions: number;
  lossingPositions: number;
  largestGain: Position | null;
  largestLoss: Position | null;
}

// 过滤和排序选项
type SortField = 'symbol' | 'quantity' | 'unrealizedPnL' | 'unrealizedPnLPercent' | 'marketValue';
type SortOrder = 'asc' | 'desc';
type FilterType = 'all' | 'profitable' | 'losing' | 'long' | 'short';

interface PositionPanelProps {
  onClosePosition?: (position: Position) => void;
  onAddToOrder?: (symbol: string, price: number) => void;
  theme?: 'light' | 'dark';
}

/**
 * 持仓面板组件
 */
const PositionPanel: React.FC<PositionPanelProps> = ({
  onClosePosition,
  onAddToOrder,
  theme = 'light',
}) => {
  // 状态管理
  const [positions, setPositions] = useState<Position[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [sortField, setSortField] = useState<SortField>('unrealizedPnL');
  const [sortOrder, setSortOrder] = useState<SortOrder>('desc');
  const [filterType, setFilterType] = useState<FilterType>('all');
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedPositions, setSelectedPositions] = useState<Set<string>>(new Set());
  
  const wsService = useWebSocketService();

  // 获取持仓数据
  useEffect(() => {
    const fetchPositions = async () => {
      try {
        // 模拟API调用获取持仓数据
        const mockPositions: Position[] = [
          {
            symbol: '000001.SZ',
            name: '平安银行',
            quantity: 2000,
            availableQuantity: 2000,
            avgPrice: 12.50,
            currentPrice: 13.15,
            unrealizedPnL: 1300,
            unrealizedPnLPercent: 5.2,
            marketValue: 26300,
            costBasis: 25000,
            side: 'long',
            timestamp: new Date().toISOString(),
          },
          {
            symbol: '600036.SH',
            name: '招商银行',
            quantity: 1000,
            availableQuantity: 800,
            avgPrice: 45.80,
            currentPrice: 44.20,
            unrealizedPnL: -1600,
            unrealizedPnLPercent: -3.49,
            marketValue: 44200,
            costBasis: 45800,
            side: 'long',
            timestamp: new Date().toISOString(),
          },
          {
            symbol: '000858.SZ',
            name: '五粮液',
            quantity: 500,
            availableQuantity: 500,
            avgPrice: 128.50,
            currentPrice: 135.20,
            unrealizedPnL: 3350,
            unrealizedPnLPercent: 5.21,
            marketValue: 67600,
            costBasis: 64250,
            side: 'long',
            timestamp: new Date().toISOString(),
          },
          {
            symbol: '600519.SH',
            name: '贵州茅台',
            quantity: 100,
            availableQuantity: 100,
            avgPrice: 1850.00,
            currentPrice: 1832.50,
            unrealizedPnL: -1750,
            unrealizedPnLPercent: -0.95,
            marketValue: 183250,
            costBasis: 185000,
            side: 'long',
            timestamp: new Date().toISOString(),
          },
        ];
        
        setPositions(mockPositions);
        setLoading(false);
      } catch (err) {
        console.error('获取持仓数据失败:', err);
        setError('获取持仓数据失败');
        setLoading(false);
      }
    };

    fetchPositions();
  }, []);

  // 订阅实时价格更新
  useEffect(() => {
    const handleTickerUpdate = (data: any) => {
      setPositions(prevPositions => 
        prevPositions.map(position => {
          if (position.symbol === data.symbol) {
            const currentPrice = data.price;
            const unrealizedPnL = (currentPrice - position.avgPrice) * position.quantity;
            const unrealizedPnLPercent = (unrealizedPnL / position.costBasis) * 100;
            const marketValue = currentPrice * position.quantity;
            
            return {
              ...position,
              currentPrice,
              unrealizedPnL,
              unrealizedPnLPercent,
              marketValue,
              timestamp: data.timestamp,
            };
          }
          return position;
        })
      );
    };

    positions.forEach(position => {
      wsService.subscribeTicker(position.symbol);
    });
    
    wsService.on('ticker', handleTickerUpdate);

    return () => {
      wsService.off('ticker', handleTickerUpdate);
      positions.forEach(position => {
        wsService.unsubscribeTicker(position.symbol);
      });
    };
  }, [positions.map(p => p.symbol).join(','), wsService]);

  // 计算持仓统计
  const positionSummary = useMemo((): PositionSummary => {
    const summary: PositionSummary = {
      totalPositions: positions.length,
      totalMarketValue: 0,
      totalCostBasis: 0,
      totalUnrealizedPnL: 0,
      totalUnrealizedPnLPercent: 0,
      profitablePositions: 0,
      lossingPositions: 0,
      largestGain: null,
      largestLoss: null,
    };

    if (positions.length === 0) return summary;

    positions.forEach(position => {
      summary.totalMarketValue += position.marketValue;
      summary.totalCostBasis += position.costBasis;
      summary.totalUnrealizedPnL += position.unrealizedPnL;
      
      if (position.unrealizedPnL > 0) {
        summary.profitablePositions++;
      } else if (position.unrealizedPnL < 0) {
        summary.lossingPositions++;
      }
      
      if (!summary.largestGain || position.unrealizedPnL > summary.largestGain.unrealizedPnL) {
        summary.largestGain = position;
      }
      
      if (!summary.largestLoss || position.unrealizedPnL < summary.largestLoss.unrealizedPnL) {
        summary.largestLoss = position;
      }
    });

    summary.totalUnrealizedPnLPercent = summary.totalCostBasis > 0 
      ? (summary.totalUnrealizedPnL / summary.totalCostBasis) * 100 
      : 0;

    return summary;
  }, [positions]);

  // 过滤和排序持仓
  const filteredAndSortedPositions = useMemo(() => {
    let filtered = positions;

    // 应用搜索过滤
    if (searchTerm) {
      filtered = filtered.filter(position =>
        position.symbol.toLowerCase().includes(searchTerm.toLowerCase()) ||
        position.name.toLowerCase().includes(searchTerm.toLowerCase())
      );
    }

    // 应用类型过滤
    switch (filterType) {
      case 'profitable':
        filtered = filtered.filter(p => p.unrealizedPnL > 0);
        break;
      case 'losing':
        filtered = filtered.filter(p => p.unrealizedPnL < 0);
        break;
      case 'long':
        filtered = filtered.filter(p => p.side === 'long');
        break;
      case 'short':
        filtered = filtered.filter(p => p.side === 'short');
        break;
    }

    // 应用排序
    filtered.sort((a, b) => {
      let aValue, bValue;
      
      switch (sortField) {
        case 'symbol':
          aValue = a.symbol;
          bValue = b.symbol;
          break;
        case 'quantity':
          aValue = a.quantity;
          bValue = b.quantity;
          break;
        case 'unrealizedPnL':
          aValue = a.unrealizedPnL;
          bValue = b.unrealizedPnL;
          break;
        case 'unrealizedPnLPercent':
          aValue = a.unrealizedPnLPercent;
          bValue = b.unrealizedPnLPercent;
          break;
        case 'marketValue':
          aValue = a.marketValue;
          bValue = b.marketValue;
          break;
        default:
          return 0;
      }

      if (typeof aValue === 'string') {
        return sortOrder === 'asc' 
          ? aValue.localeCompare(bValue as string)
          : (bValue as string).localeCompare(aValue);
      } else {
        return sortOrder === 'asc' 
          ? (aValue as number) - (bValue as number)
          : (bValue as number) - (aValue as number);
      }
    });

    return filtered;
  }, [positions, searchTerm, filterType, sortField, sortOrder]);

  // 处理排序
  const handleSort = (field: SortField) => {
    if (sortField === field) {
      setSortOrder(sortOrder === 'asc' ? 'desc' : 'asc');
    } else {
      setSortField(field);
      setSortOrder('desc');
    }
  };

  // 处理持仓选择
  const handlePositionSelect = (symbol: string, checked: boolean) => {
    const newSelection = new Set(selectedPositions);
    if (checked) {
      newSelection.add(symbol);
    } else {
      newSelection.delete(symbol);
    }
    setSelectedPositions(newSelection);
  };

  // 全选/取消全选
  const handleSelectAll = (checked: boolean) => {
    if (checked) {
      setSelectedPositions(new Set(filteredAndSortedPositions.map(p => p.symbol)));
    } else {
      setSelectedPositions(new Set());
    }
  };

  // 批量平仓
  const handleBatchClose = () => {
    if (selectedPositions.size === 0) return;
    
    if (confirm(`确定要平仓选中的 ${selectedPositions.size} 个持仓吗？`)) {
      selectedPositions.forEach(symbol => {
        const position = positions.find(p => p.symbol === symbol);
        if (position && onClosePosition) {
          onClosePosition(position);
        }
      });
      setSelectedPositions(new Set());
    }
  };

  // 格式化数值
  const formatNumber = (num: number): string => {
    if (Math.abs(num) >= 10000) {
      return `${(num / 10000).toFixed(2)}万`;
    }
    return num.toLocaleString();
  };

  const formatPercent = (percent: number): string => {
    const sign = percent > 0 ? '+' : '';
    return `${sign}${percent.toFixed(2)}%`;
  };

  const getPnLColor = (value: number): string => {
    if (value > 0) return 'profit';
    if (value < 0) return 'loss';
    return 'neutral';
  };

  if (loading) {
    return (
      <div className={`position-panel ${theme}`}>
        <div className="position-panel-header">
          <h3>持仓管理</h3>
        </div>
        <div className="position-loading">
          <div className="loading-spinner"></div>
          <div className="loading-text">加载持仓数据...</div>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className={`position-panel ${theme}`}>
        <div className="position-panel-header">
          <h3>持仓管理</h3>
        </div>
        <div className="position-error">
          <div className="error-icon">⚠️</div>
          <div className="error-text">{error}</div>
          <button onClick={() => setError(null)} className="retry-button">
            重试
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className={`position-panel ${theme}`}>
      {/* 标题栏 */}
      <div className="position-panel-header">
        <h3>持仓管理</h3>
        <div className="header-actions">
          {selectedPositions.size > 0 && (
            <button onClick={handleBatchClose} className="batch-action-button">
              批量平仓 ({selectedPositions.size})
            </button>
          )}
        </div>
      </div>

      {/* 持仓统计 */}
      <div className="position-summary">
        <div className="summary-row">
          <div className="summary-item">
            <span className="summary-label">持仓数量</span>
            <span className="summary-value">{positionSummary.totalPositions}</span>
          </div>
          <div className="summary-item">
            <span className="summary-label">市值</span>
            <span className="summary-value">¥{formatNumber(positionSummary.totalMarketValue)}</span>
          </div>
          <div className="summary-item">
            <span className="summary-label">浮动盈亏</span>
            <span className={`summary-value ${getPnLColor(positionSummary.totalUnrealizedPnL)}`}>
              ¥{formatNumber(positionSummary.totalUnrealizedPnL)}
            </span>
          </div>
          <div className="summary-item">
            <span className="summary-label">盈亏比例</span>
            <span className={`summary-value ${getPnLColor(positionSummary.totalUnrealizedPnL)}`}>
              {formatPercent(positionSummary.totalUnrealizedPnLPercent)}
            </span>
          </div>
        </div>
      </div>

      {/* 搜索和过滤 */}
      <div className="position-controls">
        <div className="search-box">
          <input
            type="text"
            placeholder="搜索股票代码或名称..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="search-input"
          />
        </div>
        <div className="filter-controls">
          <select 
            value={filterType} 
            onChange={(e) => setFilterType(e.target.value as FilterType)}
            className="filter-select"
          >
            <option value="all">全部持仓</option>
            <option value="profitable">盈利持仓</option>
            <option value="losing">亏损持仓</option>
            <option value="long">多头持仓</option>
            <option value="short">空头持仓</option>
          </select>
        </div>
      </div>

      {/* 持仓表格 */}
      <div className="position-table-container">
        <table className="position-table">
          <thead>
            <tr>
              <th>
                <input
                  type="checkbox"
                  checked={selectedPositions.size === filteredAndSortedPositions.length && filteredAndSortedPositions.length > 0}
                  onChange={(e) => handleSelectAll(e.target.checked)}
                />
              </th>
              <th 
                className={`sortable ${sortField === 'symbol' ? `sorted-${sortOrder}` : ''}`}
                onClick={() => handleSort('symbol')}
              >
                股票
              </th>
              <th 
                className={`sortable ${sortField === 'quantity' ? `sorted-${sortOrder}` : ''}`}
                onClick={() => handleSort('quantity')}
              >
                数量
              </th>
              <th>成本价</th>
              <th>现价</th>
              <th 
                className={`sortable ${sortField === 'unrealizedPnL' ? `sorted-${sortOrder}` : ''}`}
                onClick={() => handleSort('unrealizedPnL')}
              >
                浮动盈亏
              </th>
              <th 
                className={`sortable ${sortField === 'unrealizedPnLPercent' ? `sorted-${sortOrder}` : ''}`}
                onClick={() => handleSort('unrealizedPnLPercent')}
              >
                盈亏比例
              </th>
              <th 
                className={`sortable ${sortField === 'marketValue' ? `sorted-${sortOrder}` : ''}`}
                onClick={() => handleSort('marketValue')}
              >
                市值
              </th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            {filteredAndSortedPositions.map((position) => (
              <tr key={position.symbol} className="position-row">
                <td>
                  <input
                    type="checkbox"
                    checked={selectedPositions.has(position.symbol)}
                    onChange={(e) => handlePositionSelect(position.symbol, e.target.checked)}
                  />
                </td>
                <td className="symbol-cell">
                  <div className="symbol-info">
                    <span className="symbol">{position.symbol}</span>
                    <span className="name">{position.name}</span>
                  </div>
                </td>
                <td className="quantity-cell">
                  <div className="quantity-info">
                    <span className="total-qty">{position.quantity.toLocaleString()}</span>
                    <span className="available-qty">可用: {position.availableQuantity.toLocaleString()}</span>
                  </div>
                </td>
                <td className="price-cell">¥{position.avgPrice.toFixed(2)}</td>
                <td className="price-cell">¥{position.currentPrice.toFixed(2)}</td>
                <td className={`pnl-cell ${getPnLColor(position.unrealizedPnL)}`}>
                  ¥{formatNumber(position.unrealizedPnL)}
                </td>
                <td className={`pnl-percent-cell ${getPnLColor(position.unrealizedPnL)}`}>
                  {formatPercent(position.unrealizedPnLPercent)}
                </td>
                <td className="market-value-cell">¥{formatNumber(position.marketValue)}</td>
                <td className="action-cell">
                  <div className="action-buttons">
                    <button
                      onClick={() => onAddToOrder?.(position.symbol, position.currentPrice)}
                      className="action-button trade-button"
                      title="交易"
                    >
                      交易
                    </button>
                    <button
                      onClick={() => onClosePosition?.(position)}
                      className="action-button close-button"
                      title="平仓"
                    >
                      平仓
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {filteredAndSortedPositions.length === 0 && (
        <div className="empty-state">
          <div className="empty-icon">📊</div>
          <div className="empty-text">
            {positions.length === 0 ? '暂无持仓' : '无匹配的持仓'}
          </div>
        </div>
      )}
    </div>
  );
};

export default PositionPanel;