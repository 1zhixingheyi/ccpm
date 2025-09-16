/**
 * 市场概况组件
 * 
 * 功能特性:
 * - 市场指数展示
 * - 涨跌统计信息
 * - 成交量和成交额
 * - 市场热点板块
 */

import React from 'react';
import { View, Text, StyleSheet, ScrollView } from 'react-native';

export interface MarketIndex {
  code: string;
  name: string;
  value: number;
  change: number;
  changePercent: number;
}

export interface MarketStats {
  totalStocks: number;
  upCount: number;
  downCount: number;
  flatCount: number;
  limitUpCount: number;
  limitDownCount: number;
}

export interface MarketSummaryData {
  indices: MarketIndex[];
  stats: MarketStats;
  totalVolume: number;
  totalAmount: number;
  hotSectors: Array<{
    name: string;
    changePercent: number;
  }>;
  timestamp: string;
}

interface MarketSummaryProps {
  data: MarketSummaryData;
}

/**
 * 市场概况组件
 */
const MarketSummary: React.FC<MarketSummaryProps> = ({ data }) => {
  // 格式化数值
  const formatNumber = (num: number): string => {
    if (num >= 100000000) {
      return `${(num / 100000000).toFixed(2)}亿`;
    } else if (num >= 10000) {
      return `${(num / 10000).toFixed(1)}万`;
    }
    return num.toString();
  };

  // 格式化百分比
  const formatPercent = (percent: number): string => {
    const sign = percent > 0 ? '+' : '';
    return `${sign}${percent.toFixed(2)}%`;
  };

  // 获取涨跌颜色
  const getChangeColor = (change: number): string => {
    if (change > 0) return '#f5222d';
    if (change < 0) return '#52c41a';
    return '#333333';
  };

  return (
    <View style={styles.container}>
      {/* 主要指数 */}
      <View style={styles.section}>
        <Text style={styles.sectionTitle}>主要指数</Text>
        <ScrollView 
          horizontal 
          showsHorizontalScrollIndicator={false}
          style={styles.indicesScroll}
        >
          {data.indices.map((index) => (
            <View key={index.code} style={styles.indexCard}>
              <Text style={styles.indexName}>{index.name}</Text>
              <Text style={styles.indexValue}>{index.value.toFixed(2)}</Text>
              <View style={styles.indexChange}>
                <Text style={[
                  styles.changeText,
                  { color: getChangeColor(index.change) }
                ]}>
                  {index.change > 0 ? '+' : ''}{index.change.toFixed(2)}
                </Text>
                <Text style={[
                  styles.changePercentText,
                  { color: getChangeColor(index.change) }
                ]}>
                  {formatPercent(index.changePercent)}
                </Text>
              </View>
            </View>
          ))}
        </ScrollView>
      </View>

      {/* 涨跌统计 */}
      <View style={styles.section}>
        <Text style={styles.sectionTitle}>涨跌统计</Text>
        <View style={styles.statsContainer}>
          <View style={styles.statsRow}>
            <View style={styles.statItem}>
              <Text style={styles.statValue}>{data.stats.upCount}</Text>
              <Text style={[styles.statLabel, { color: '#f5222d' }]}>上涨</Text>
            </View>
            <View style={styles.statItem}>
              <Text style={styles.statValue}>{data.stats.downCount}</Text>
              <Text style={[styles.statLabel, { color: '#52c41a' }]}>下跌</Text>
            </View>
            <View style={styles.statItem}>
              <Text style={styles.statValue}>{data.stats.flatCount}</Text>
              <Text style={styles.statLabel}>平盘</Text>
            </View>
          </View>
          <View style={styles.statsRow}>
            <View style={styles.statItem}>
              <Text style={styles.statValue}>{data.stats.limitUpCount}</Text>
              <Text style={[styles.statLabel, { color: '#f5222d' }]}>涨停</Text>
            </View>
            <View style={styles.statItem}>
              <Text style={styles.statValue}>{data.stats.limitDownCount}</Text>
              <Text style={[styles.statLabel, { color: '#52c41a' }]}>跌停</Text>
            </View>
            <View style={styles.statItem}>
              <Text style={styles.statValue}>{data.stats.totalStocks}</Text>
              <Text style={styles.statLabel}>总计</Text>
            </View>
          </View>
        </View>
      </View>

      {/* 成交统计 */}
      <View style={styles.section}>
        <Text style={styles.sectionTitle}>成交统计</Text>
        <View style={styles.tradingStats}>
          <View style={styles.tradingStatItem}>
            <Text style={styles.tradingLabel}>总成交量</Text>
            <Text style={styles.tradingValue}>
              {formatNumber(data.totalVolume)}股
            </Text>
          </View>
          <View style={styles.tradingStatItem}>
            <Text style={styles.tradingLabel}>总成交额</Text>
            <Text style={styles.tradingValue}>
              ¥{formatNumber(data.totalAmount)}
            </Text>
          </View>
        </View>
      </View>

      {/* 热点板块 */}
      <View style={styles.section}>
        <Text style={styles.sectionTitle}>热点板块</Text>
        <ScrollView 
          horizontal 
          showsHorizontalScrollIndicator={false}
          style={styles.sectorsScroll}
        >
          {data.hotSectors.map((sector, index) => (
            <View key={index} style={styles.sectorCard}>
              <Text style={styles.sectorName} numberOfLines={1}>
                {sector.name}
              </Text>
              <Text style={[
                styles.sectorChange,
                { color: getChangeColor(sector.changePercent) }
              ]}>
                {formatPercent(sector.changePercent)}
              </Text>
            </View>
          ))}
        </ScrollView>
      </View>

      {/* 更新时间 */}
      <View style={styles.timestamp}>
        <Text style={styles.timestampText}>
          更新时间: {new Date(data.timestamp).toLocaleTimeString()}
        </Text>
      </View>
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    backgroundColor: 'white',
    marginTop: 8,
    paddingVertical: 16,
  },
  section: {
    marginBottom: 16,
  },
  sectionTitle: {
    fontSize: 16,
    fontWeight: '600',
    color: '#333333',
    marginBottom: 12,
    paddingHorizontal: 16,
  },
  
  // 指数样式
  indicesScroll: {
    paddingLeft: 16,
  },
  indexCard: {
    backgroundColor: '#f8f9fa',
    borderRadius: 8,
    padding: 12,
    marginRight: 12,
    minWidth: 100,
    alignItems: 'center',
  },
  indexName: {
    fontSize: 12,
    color: '#666666',
    marginBottom: 4,
    textAlign: 'center',
  },
  indexValue: {
    fontSize: 18,
    fontWeight: '600',
    color: '#333333',
    marginBottom: 4,
  },
  indexChange: {
    alignItems: 'center',
  },
  changeText: {
    fontSize: 12,
    fontWeight: '500',
  },
  changePercentText: {
    fontSize: 11,
    fontWeight: '500',
    marginTop: 2,
  },
  
  // 统计样式
  statsContainer: {
    paddingHorizontal: 16,
  },
  statsRow: {
    flexDirection: 'row',
    justifyContent: 'space-around',
    marginBottom: 12,
  },
  statItem: {
    alignItems: 'center',
    flex: 1,
  },
  statValue: {
    fontSize: 20,
    fontWeight: '600',
    color: '#333333',
    marginBottom: 4,
  },
  statLabel: {
    fontSize: 12,
    color: '#666666',
  },
  
  // 成交统计样式
  tradingStats: {
    flexDirection: 'row',
    paddingHorizontal: 16,
  },
  tradingStatItem: {
    flex: 1,
    backgroundColor: '#f8f9fa',
    borderRadius: 8,
    padding: 16,
    marginRight: 12,
    alignItems: 'center',
  },
  tradingLabel: {
    fontSize: 12,
    color: '#666666',
    marginBottom: 4,
  },
  tradingValue: {
    fontSize: 16,
    fontWeight: '600',
    color: '#333333',
  },
  
  // 板块样式
  sectorsScroll: {
    paddingLeft: 16,
  },
  sectorCard: {
    backgroundColor: '#f8f9fa',
    borderRadius: 6,
    paddingHorizontal: 12,
    paddingVertical: 8,
    marginRight: 8,
    minWidth: 80,
    alignItems: 'center',
  },
  sectorName: {
    fontSize: 12,
    color: '#333333',
    marginBottom: 4,
    textAlign: 'center',
  },
  sectorChange: {
    fontSize: 13,
    fontWeight: '600',
  },
  
  // 时间戳样式
  timestamp: {
    alignItems: 'center',
    paddingTop: 8,
    borderTopWidth: StyleSheet.hairlineWidth,
    borderTopColor: '#f0f0f0',
    marginHorizontal: 16,
  },
  timestampText: {
    fontSize: 11,
    color: '#999999',
  },
});

export default MarketSummary;