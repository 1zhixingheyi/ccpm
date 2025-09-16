/**
 * 移动端交易下单页面
 * 
 * 功能特性:
 * - 快速买卖下单
 * - 价格和数量输入
 * - 订单确认和提交
 * - 委托订单管理
 * - 成交记录查看
 */

import React, { useState, useCallback, useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  TextInput,
  Alert,
  Switch,
  Modal,
} from 'react-native';
import Icon from 'react-native-vector-icons/MaterialIcons';

// 组件
import LoadingSpinner from '../components/LoadingSpinner';
import OrderHistoryList from '../components/OrderHistoryList';

// 服务
import { TradingService } from '../services/TradingService';
import { MarketDataService } from '../services/MarketDataService';

// 类型
import { Stock, OrderRequest, Order, OrderType, OrderSide } from '../types';

/**
 * 交易页面组件
 */
const TradingScreen: React.FC = () => {
  // 交易状态
  const [selectedStock, setSelectedStock] = useState<Stock | null>(null);
  const [orderSide, setOrderSide] = useState<OrderSide>('buy');
  const [orderType, setOrderType] = useState<OrderType>('limit');
  const [price, setPrice] = useState('');
  const [quantity, setQuantity] = useState('');
  const [isMarketOrder, setIsMarketOrder] = useState(false);
  
  // 界面状态
  const [loading, setLoading] = useState(false);
  const [showOrderHistory, setShowOrderHistory] = useState(false);
  const [orders, setOrders] = useState<Order[]>([]);
  const [stockSearchVisible, setStockSearchVisible] = useState(false);

  // 获取订单历史
  const fetchOrders = useCallback(async () => {
    try {
      const orderHistory = await TradingService.getOrderHistory();
      setOrders(orderHistory);
    } catch (error) {
      console.error('获取订单历史失败:', error);
    }
  }, []);

  // 初始化数据
  useEffect(() => {
    fetchOrders();
    
    // 获取默认股票（如果有）
    const getDefaultStock = async () => {
      try {
        const defaultStock = await MarketDataService.getDefaultStock();
        if (defaultStock) {
          setSelectedStock(defaultStock);
          setPrice(defaultStock.lastPrice.toString());
        }
      } catch (error) {
        console.error('获取默认股票失败:', error);
      }
    };
    
    getDefaultStock();
  }, [fetchOrders]);

  // 切换交易方向
  const handleSideChange = useCallback((side: OrderSide) => {
    setOrderSide(side);
  }, []);

  // 处理价格输入
  const handlePriceChange = useCallback((text: string) => {
    // 只允许数字和小数点
    const cleanText = text.replace(/[^0-9.]/g, '');
    setPrice(cleanText);
  }, []);

  // 处理数量输入
  const handleQuantityChange = useCallback((text: string) => {
    // 只允许整数
    const cleanText = text.replace(/[^0-9]/g, '');
    setQuantity(cleanText);
  }, []);

  // 切换订单类型
  const handleOrderTypeToggle = useCallback((value: boolean) => {
    setIsMarketOrder(value);
    setOrderType(value ? 'market' : 'limit');
    if (value) {
      setPrice(''); // 市价单不需要价格
    }
  }, []);

  // 计算交易金额
  const calculateAmount = useCallback(() => {
    const priceNum = parseFloat(price) || 0;
    const quantityNum = parseInt(quantity) || 0;
    return priceNum * quantityNum;
  }, [price, quantity]);

  // 提交订单
  const handleSubmitOrder = useCallback(async () => {
    if (!selectedStock) {
      Alert.alert('错误', '请先选择股票');
      return;
    }

    if (!quantity || parseInt(quantity) <= 0) {
      Alert.alert('错误', '请输入有效的交易数量');
      return;
    }

    if (!isMarketOrder && (!price || parseFloat(price) <= 0)) {
      Alert.alert('错误', '请输入有效的交易价格');
      return;
    }

    const orderRequest: OrderRequest = {
      symbol: selectedStock.symbol,
      side: orderSide,
      type: orderType,
      quantity: parseInt(quantity),
      price: isMarketOrder ? undefined : parseFloat(price),
    };

    Alert.alert(
      '确认下单',
      `${orderSide === 'buy' ? '买入' : '卖出'} ${selectedStock.name}
      数量: ${quantity}股
      ${isMarketOrder ? '市价单' : `价格: ¥${price}`}
      金额: ¥${calculateAmount().toFixed(2)}`,
      [
        { text: '取消', style: 'cancel' },
        { 
          text: '确认下单', 
          onPress: async () => {
            try {
              setLoading(true);
              await TradingService.placeOrder(orderRequest);
              Alert.alert('成功', '订单提交成功');
              
              // 重置表单
              setQuantity('');
              if (!isMarketOrder) {
                setPrice(selectedStock.lastPrice.toString());
              }
              
              // 刷新订单历史
              fetchOrders();
            } catch (error) {
              Alert.alert('失败', '订单提交失败，请重试');
            } finally {
              setLoading(false);
            }
          }
        }
      ]
    );
  }, [selectedStock, orderSide, orderType, quantity, price, isMarketOrder, calculateAmount, fetchOrders]);

  if (loading) {
    return <LoadingSpinner />;
  }

  return (
    <View style={styles.container}>
      <ScrollView style={styles.scrollView}>
        {/* 股票选择区域 */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>选择股票</Text>
          <TouchableOpacity 
            style={styles.stockSelector}
            onPress={() => setStockSearchVisible(true)}
          >
            {selectedStock ? (
              <View style={styles.stockInfo}>
                <Text style={styles.stockName}>{selectedStock.name}</Text>
                <Text style={styles.stockSymbol}>{selectedStock.symbol}</Text>
                <Text style={styles.stockPrice}>¥{selectedStock.lastPrice}</Text>
                <Text style={[
                  styles.stockChange,
                  { color: selectedStock.change >= 0 ? '#f5222d' : '#52c41a' }
                ]}>
                  {selectedStock.change >= 0 ? '+' : ''}{selectedStock.change}
                  ({selectedStock.changePercent}%)
                </Text>
              </View>
            ) : (
              <Text style={styles.placeholderText}>点击选择股票</Text>
            )}
            <Icon name="keyboard-arrow-right" size={24} color="#999999" />
          </TouchableOpacity>
        </View>

        {/* 交易方向 */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>交易方向</Text>
          <View style={styles.sideButtons}>
            <TouchableOpacity
              style={[
                styles.sideButton,
                orderSide === 'buy' && styles.buyButton,
                orderSide === 'buy' && styles.activeSideButton
              ]}
              onPress={() => handleSideChange('buy')}
            >
              <Text style={[
                styles.sideButtonText,
                orderSide === 'buy' && styles.activeSideButtonText
              ]}>
                买入
              </Text>
            </TouchableOpacity>
            <TouchableOpacity
              style={[
                styles.sideButton,
                orderSide === 'sell' && styles.sellButton,
                orderSide === 'sell' && styles.activeSideButton
              ]}
              onPress={() => handleSideChange('sell')}
            >
              <Text style={[
                styles.sideButtonText,
                orderSide === 'sell' && styles.activeSideButtonText
              ]}>
                卖出
              </Text>
            </TouchableOpacity>
          </View>
        </View>

        {/* 订单类型 */}
        <View style={styles.section}>
          <View style={styles.orderTypeHeader}>
            <Text style={styles.sectionTitle}>订单类型</Text>
            <View style={styles.switchContainer}>
              <Text style={styles.switchLabel}>限价单</Text>
              <Switch
                value={isMarketOrder}
                onValueChange={handleOrderTypeToggle}
                trackColor={{ false: '#767577', true: '#1890ff' }}
                thumbColor={isMarketOrder ? '#ffffff' : '#f4f3f4'}
              />
              <Text style={styles.switchLabel}>市价单</Text>
            </View>
          </View>
        </View>

        {/* 交易参数 */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>交易参数</Text>
          
          {/* 价格输入 */}
          {!isMarketOrder && (
            <View style={styles.inputContainer}>
              <Text style={styles.inputLabel}>价格 (¥)</Text>
              <TextInput
                style={styles.textInput}
                value={price}
                onChangeText={handlePriceChange}
                placeholder="请输入价格"
                keyboardType="numeric"
                maxLength={10}
              />
            </View>
          )}
          
          {/* 数量输入 */}
          <View style={styles.inputContainer}>
            <Text style={styles.inputLabel}>数量 (股)</Text>
            <TextInput
              style={styles.textInput}
              value={quantity}
              onChangeText={handleQuantityChange}
              placeholder="请输入数量"
              keyboardType="numeric"
              maxLength={8}
            />
          </View>

          {/* 金额显示 */}
          {!isMarketOrder && quantity && price && (
            <View style={styles.amountContainer}>
              <Text style={styles.amountLabel}>预计金额:</Text>
              <Text style={styles.amountValue}>¥{calculateAmount().toFixed(2)}</Text>
            </View>
          )}
        </View>

        {/* 下单按钮 */}
        <View style={styles.section}>
          <TouchableOpacity
            style={[
              styles.submitButton,
              orderSide === 'buy' ? styles.buySubmitButton : styles.sellSubmitButton,
              (!selectedStock || !quantity) && styles.disabledButton
            ]}
            onPress={handleSubmitOrder}
            disabled={!selectedStock || !quantity}
          >
            <Text style={styles.submitButtonText}>
              {orderSide === 'buy' ? '买入' : '卖出'} {selectedStock?.name || ''}
            </Text>
          </TouchableOpacity>
        </View>
      </ScrollView>

      {/* 底部订单历史按钮 */}
      <TouchableOpacity 
        style={styles.historyButton}
        onPress={() => setShowOrderHistory(true)}
      >
        <Icon name="history" size={20} color="#1890ff" />
        <Text style={styles.historyButtonText}>订单历史</Text>
      </TouchableOpacity>

      {/* 订单历史模态框 */}
      <Modal
        visible={showOrderHistory}
        animationType="slide"
        presentationStyle="pageSheet"
      >
        <View style={styles.modalContainer}>
          <View style={styles.modalHeader}>
            <Text style={styles.modalTitle}>订单历史</Text>
            <TouchableOpacity onPress={() => setShowOrderHistory(false)}>
              <Icon name="close" size={24} color="#333333" />
            </TouchableOpacity>
          </View>
          <OrderHistoryList orders={orders} />
        </View>
      </Modal>
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#f5f5f5',
  },
  scrollView: {
    flex: 1,
  },
  section: {
    backgroundColor: 'white',
    marginTop: 8,
    paddingHorizontal: 16,
    paddingVertical: 16,
  },
  sectionTitle: {
    fontSize: 16,
    fontWeight: 'bold',
    color: '#333333',
    marginBottom: 12,
  },
  stockSelector: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingVertical: 8,
    borderBottomWidth: 1,
    borderBottomColor: '#f0f0f0',
  },
  stockInfo: {
    flex: 1,
  },
  stockName: {
    fontSize: 16,
    fontWeight: '600',
    color: '#333333',
  },
  stockSymbol: {
    fontSize: 14,
    color: '#666666',
    marginTop: 2,
  },
  stockPrice: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#333333',
    marginTop: 4,
  },
  stockChange: {
    fontSize: 14,
    marginTop: 2,
  },
  placeholderText: {
    fontSize: 16,
    color: '#999999',
  },
  sideButtons: {
    flexDirection: 'row',
    gap: 12,
  },
  sideButton: {
    flex: 1,
    paddingVertical: 12,
    backgroundColor: '#f8f9fa',
    borderRadius: 6,
    alignItems: 'center',
    borderWidth: 2,
    borderColor: '#e9ecef',
  },
  buyButton: {
    borderColor: '#f5222d',
  },
  sellButton: {
    borderColor: '#52c41a',
  },
  activeSideButton: {
    borderWidth: 2,
  },
  sideButtonText: {
    fontSize: 16,
    fontWeight: '500',
    color: '#666666',
  },
  activeSideButtonText: {
    color: 'white',
  },
  orderTypeHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  switchContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  switchLabel: {
    fontSize: 14,
    color: '#666666',
  },
  inputContainer: {
    marginBottom: 16,
  },
  inputLabel: {
    fontSize: 14,
    fontWeight: '500',
    color: '#333333',
    marginBottom: 8,
  },
  textInput: {
    borderWidth: 1,
    borderColor: '#d9d9d9',
    borderRadius: 6,
    paddingHorizontal: 12,
    paddingVertical: 10,
    fontSize: 16,
    backgroundColor: 'white',
  },
  amountContainer: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingTop: 12,
    borderTopWidth: 1,
    borderTopColor: '#f0f0f0',
  },
  amountLabel: {
    fontSize: 16,
    color: '#666666',
  },
  amountValue: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#1890ff',
  },
  submitButton: {
    paddingVertical: 16,
    borderRadius: 8,
    alignItems: 'center',
  },
  buySubmitButton: {
    backgroundColor: '#f5222d',
  },
  sellSubmitButton: {
    backgroundColor: '#52c41a',
  },
  disabledButton: {
    backgroundColor: '#d9d9d9',
  },
  submitButtonText: {
    fontSize: 18,
    fontWeight: 'bold',
    color: 'white',
  },
  historyButton: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: 'white',
    paddingVertical: 12,
    borderTopWidth: 1,
    borderTopColor: '#f0f0f0',
  },
  historyButtonText: {
    fontSize: 16,
    color: '#1890ff',
    marginLeft: 8,
  },
  modalContainer: {
    flex: 1,
    backgroundColor: '#f5f5f5',
  },
  modalHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    backgroundColor: 'white',
    paddingHorizontal: 16,
    paddingVertical: 16,
    borderBottomWidth: 1,
    borderBottomColor: '#f0f0f0',
  },
  modalTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#333333',
  },
});

export default TradingScreen;