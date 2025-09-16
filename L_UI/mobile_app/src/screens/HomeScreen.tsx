/**
 * 移动端首页 - 实时行情监控
 * 
 * 功能特性:
 * - 实时股价显示
 * - 自选股管理
 * - 涨跌幅排行
 * - 市场热点分析
 */

import React, { useState, useEffect, useCallback } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  RefreshControl,
  TouchableOpacity,
  Alert,
} from 'react-native';
import Icon from 'react-native-vector-icons/MaterialIcons';

// 组件
import StockListItem from '../components/StockListItem';
import MarketSummary from '../components/MarketSummary';
import LoadingSpinner from '../components/LoadingSpinner';

// 服务
import { MarketDataService } from '../services/MarketDataService';
import { WebSocketService } from '../services/WebSocketService';

// 类型
import { Stock, MarketSummaryData } from '../types';

/**
 * 首页组件
 */
const HomeScreen: React.FC = () => {
  const [stocks, setStocks] = useState<Stock[]>([]);
  const [marketSummary, setMarketSummary] = useState<MarketSummaryData | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [wsConnected, setWsConnected] = useState(false);

  // 初始化数据
  const initializeData = useCallback(async () => {
    try {
      setLoading(true);
      
      // 获取自选股列表
      const watchList = await MarketDataService.getWatchList();
      setStocks(watchList);
      
      // 获取市场概况
      const summary = await MarketDataService.getMarketSummary();
      setMarketSummary(summary);
      
    } catch (error) {
      console.error('获取数据失败:', error);
      Alert.alert('错误', '获取市场数据失败，请检查网络连接');
    } finally {
      setLoading(false);
    }
  }, []);

  // 下拉刷新
  const onRefresh = useCallback(async () => {
    setRefreshing(true);
    await initializeData();
    setRefreshing(false);
  }, [initializeData]);

  // WebSocket连接管理
  useEffect(() => {
    const wsService = WebSocketService.getInstance();
    
    // 连接WebSocket
    wsService.connect();
    
    // 监听连接状态
    const unsubscribeConnection = wsService.onConnectionChange((connected) => {
      setWsConnected(connected);
    });
    
    // 监听实时数据
    const unsubscribeData = wsService.onMarketData((data) => {
      setStocks(prevStocks => 
        prevStocks.map(stock => 
          stock.symbol === data.symbol 
            ? { ...stock, ...data }
            : stock
        )
      );
    });
    
    return () => {
      unsubscribeConnection();
      unsubscribeData();
      wsService.disconnect();
    };
  }, []);

  // 初始化
  useEffect(() => {
    initializeData();
  }, [initializeData]);

  // 添加自选股
  const addToWatchList = useCallback(async () => {
    try {
      // TODO: 实现添加自选股功能
      Alert.alert('功能开发中', '添加自选股功能正在开发中');
    } catch (error) {
      Alert.alert('错误', '添加失败，请重试');
    }
  }, []);

  if (loading) {
    return <LoadingSpinner />;
  }

  return (
    <View style={styles.container}>
      {/* 连接状态指示器 */}
      <View style={[styles.statusBar, { backgroundColor: wsConnected ? '#52c41a' : '#f5222d' }]}>
        <Icon 
          name={wsConnected ? 'wifi' : 'wifi-off'} 
          size={16} 
          color="white" 
        />
        <Text style={styles.statusText}>
          {wsConnected ? '实时连接' : '连接断开'}
        </Text>
      </View>

      <ScrollView
        style={styles.scrollView}
        refreshControl={
          <RefreshControl
            refreshing={refreshing}
            onRefresh={onRefresh}
            colors={['#1890ff']}
            tintColor="#1890ff"
            title="下拉刷新"
            titleColor="#666666"
          />
        }
      >
        {/* 市场概况 */}
        {marketSummary && (
          <MarketSummary data={marketSummary} />
        )}

        {/* 自选股列表 */}
        <View style={styles.section}>
          <View style={styles.sectionHeader}>
            <Text style={styles.sectionTitle}>我的自选</Text>
            <TouchableOpacity 
              style={styles.addButton}
              onPress={addToWatchList}
            >
              <Icon name="add" size={20} color="#1890ff" />
              <Text style={styles.addButtonText}>添加</Text>
            </TouchableOpacity>
          </View>
          
          {stocks.length > 0 ? (
            stocks.map(stock => (
              <StockListItem 
                key={stock.symbol} 
                stock={stock}
                onPress={() => {
                  // TODO: 导航到股票详情页
                  Alert.alert('功能开发中', '股票详情页正在开发中');
                }}
              />
            ))
          ) : (
            <View style={styles.emptyState}>
              <Icon name="trending-up" size={48} color="#cccccc" />
              <Text style={styles.emptyText}>暂无自选股</Text>
              <Text style={styles.emptySubText}>点击右上角添加按钮添加股票</Text>
            </View>
          )}
        </View>
      </ScrollView>
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#f5f5f5',
  },
  statusBar: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 4,
    paddingHorizontal: 8,
  },
  statusText: {
    color: 'white',
    fontSize: 12,
    marginLeft: 4,
    fontWeight: '500',
  },
  scrollView: {
    flex: 1,
  },
  section: {
    backgroundColor: 'white',
    marginTop: 8,
    paddingHorizontal: 16,
    paddingVertical: 12,
  },
  sectionHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 12,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#333333',
  },
  addButton: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 8,
    paddingVertical: 4,
    backgroundColor: '#f0f8ff',
    borderRadius: 4,
    borderWidth: 1,
    borderColor: '#1890ff',
  },
  addButtonText: {
    color: '#1890ff',
    fontSize: 14,
    marginLeft: 4,
  },
  emptyState: {
    alignItems: 'center',
    paddingVertical: 40,
  },
  emptyText: {
    fontSize: 16,
    color: '#999999',
    marginTop: 12,
  },
  emptySubText: {
    fontSize: 14,
    color: '#cccccc',
    marginTop: 4,
  },
});

export default HomeScreen;