/**
 * 股票列表项组件
 * 
 * 功能特性:
 * - 股票基本信息展示
 * - 实时价格和涨跌显示  
 * - 涨跌颜色自适应
 * - 点击交互处理
 */

import React from 'react';
import { View, Text, StyleSheet, TouchableOpacity } from 'react-native';

export interface Stock {
  symbol: string;
  name: string;
  price: number;
  change: number;
  changePercent: number;
  volume: number;
  amount: number;
  high: number;
  low: number;
  open: number;
  previousClose: number;
  timestamp: string;
}

interface StockListItemProps {
  stock: Stock;
  onPress?: () => void;
}

/**
 * 股票列表项组件
 */
const StockListItem: React.FC<StockListItemProps> = ({ stock, onPress }) => {
  // 判断涨跌状态
  const isUp = stock.change > 0;
  const isFlat = stock.change === 0;
  
  // 格式化价格
  const formatPrice = (price: number): string => {
    return price.toFixed(2);
  };
  
  // 格式化涨跌幅
  const formatPercent = (percent: number): string => {
    const sign = percent > 0 ? '+' : '';
    return `${sign}${percent.toFixed(2)}%`;
  };
  
  // 格式化成交量
  const formatVolume = (volume: number): string => {
    if (volume >= 100000000) {
      return `${(volume / 100000000).toFixed(1)}亿`;
    } else if (volume >= 10000) {
      return `${(volume / 10000).toFixed(1)}万`;
    }
    return volume.toString();
  };
  
  // 格式化成交额
  const formatAmount = (amount: number): string => {
    if (amount >= 100000000) {
      return `${(amount / 100000000).toFixed(2)}亿`;
    } else if (amount >= 10000) {
      return `${(amount / 10000).toFixed(1)}万`;
    }
    return amount.toFixed(0);
  };

  return (
    <TouchableOpacity 
      style={styles.container} 
      onPress={onPress}
      activeOpacity={0.7}
    >
      <View style={styles.content}>
        {/* 左侧：股票信息 */}
        <View style={styles.leftSection}>
          <Text style={styles.symbol}>{stock.symbol}</Text>
          <Text style={styles.name} numberOfLines={1}>{stock.name}</Text>
          <View style={styles.volumeInfo}>
            <Text style={styles.volumeText}>
              量: {formatVolume(stock.volume)}
            </Text>
            <Text style={styles.amountText}>
              额: {formatAmount(stock.amount)}
            </Text>
          </View>
        </View>
        
        {/* 右侧：价格信息 */}
        <View style={styles.rightSection}>
          <Text style={[
            styles.price,
            isUp ? styles.upPrice : isFlat ? styles.flatPrice : styles.downPrice
          ]}>
            ¥{formatPrice(stock.price)}
          </Text>
          
          <Text style={[
            styles.change,
            isUp ? styles.upText : isFlat ? styles.flatText : styles.downText
          ]}>
            {stock.change > 0 ? '+' : ''}{formatPrice(stock.change)}
          </Text>
          
          <Text style={[
            styles.changePercent,
            isUp ? styles.upText : isFlat ? styles.flatText : styles.downText
          ]}>
            {formatPercent(stock.changePercent)}
          </Text>
        </View>
      </View>
      
      {/* 底部：高低价信息 */}
      <View style={styles.priceRange}>
        <View style={styles.priceRangeItem}>
          <Text style={styles.priceLabel}>今开</Text>
          <Text style={styles.priceValue}>¥{formatPrice(stock.open)}</Text>
        </View>
        
        <View style={styles.priceRangeItem}>
          <Text style={styles.priceLabel}>最高</Text>
          <Text style={[styles.priceValue, styles.upText]}>
            ¥{formatPrice(stock.high)}
          </Text>
        </View>
        
        <View style={styles.priceRangeItem}>
          <Text style={styles.priceLabel}>最低</Text>
          <Text style={[styles.priceValue, styles.downText]}>
            ¥{formatPrice(stock.low)}
          </Text>
        </View>
        
        <View style={styles.priceRangeItem}>
          <Text style={styles.priceLabel}>昨收</Text>
          <Text style={styles.priceValue}>¥{formatPrice(stock.previousClose)}</Text>
        </View>
      </View>
    </TouchableOpacity>
  );
};

const styles = StyleSheet.create({
  container: {
    backgroundColor: 'white',
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderBottomColor: '#f0f0f0',
  },
  content: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 8,
  },
  leftSection: {
    flex: 1,
    paddingRight: 12,
  },
  symbol: {
    fontSize: 16,
    fontWeight: '600',
    color: '#333333',
    marginBottom: 2,
  },
  name: {
    fontSize: 13,
    color: '#666666',
    marginBottom: 4,
  },
  volumeInfo: {
    flexDirection: 'row',
    gap: 12,
  },
  volumeText: {
    fontSize: 11,
    color: '#999999',
  },
  amountText: {
    fontSize: 11,
    color: '#999999',
  },
  rightSection: {
    alignItems: 'flex-end',
    minWidth: 80,
  },
  price: {
    fontSize: 18,
    fontWeight: '600',
    marginBottom: 2,
  },
  change: {
    fontSize: 14,
    fontWeight: '500',
    marginBottom: 1,
  },
  changePercent: {
    fontSize: 12,
    fontWeight: '500',
  },
  upPrice: {
    color: '#f5222d',
  },
  upText: {
    color: '#f5222d',
  },
  downPrice: {
    color: '#52c41a',
  },
  downText: {
    color: '#52c41a',
  },
  flatPrice: {
    color: '#333333',
  },
  flatText: {
    color: '#333333',
  },
  priceRange: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingTop: 8,
    borderTopWidth: StyleSheet.hairlineWidth,
    borderTopColor: '#f5f5f5',
  },
  priceRangeItem: {
    alignItems: 'center',
    flex: 1,
  },
  priceLabel: {
    fontSize: 10,
    color: '#999999',
    marginBottom: 2,
  },
  priceValue: {
    fontSize: 12,
    fontWeight: '500',
    color: '#666666',
  },
});

export default StockListItem;