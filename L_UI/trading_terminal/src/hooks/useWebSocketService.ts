/**
 * WebSocket服务Hook
 * 
 * 功能特性:
 * - 订单簿实时数据订阅
 * - 交易数据流管理
 * - 连接状态管理
 * - 自动重连机制
 * - 订阅管理优化
 */

import { useState, useEffect, useRef, useCallback } from 'react';
import { EventEmitter } from 'events';

// WebSocket消息类型定义
interface BaseMessage {
  type: string;
  symbol?: string;
  timestamp: string;
}

interface OrderBookMessage extends BaseMessage {
  type: 'orderbook';
  symbol: string;
  bids: Array<{ price: number; volume: number; count?: number }>;
  asks: Array<{ price: number; volume: number; count?: number }>;
}

interface TradeMessage extends BaseMessage {
  type: 'trade';
  symbol: string;
  price: number;
  volume: number;
  direction: 'buy' | 'sell';
}

interface TickerMessage extends BaseMessage {
  type: 'ticker';
  symbol: string;
  price: number;
  change: number;
  changePercent: number;
  volume: number;
  high: number;
  low: number;
  open: number;
}

type WebSocketMessage = OrderBookMessage | TradeMessage | TickerMessage | BaseMessage;

// WebSocket配置接口
interface WebSocketConfig {
  url: string;
  reconnectInterval: number;
  maxReconnectAttempts: number;
  heartbeatInterval: number;
  subscriptionTimeout: number;
}

// 连接状态枚举
enum ConnectionState {
  DISCONNECTED = 'disconnected',
  CONNECTING = 'connecting',
  CONNECTED = 'connected',
  RECONNECTING = 'reconnecting',
  ERROR = 'error'
}

// WebSocket服务类
class TradingWebSocketService extends EventEmitter {
  private ws: WebSocket | null = null;
  private config: WebSocketConfig;
  private connectionState: ConnectionState = ConnectionState.DISCONNECTED;
  private reconnectAttempts = 0;
  private reconnectTimer?: NodeJS.Timeout;
  private heartbeatTimer?: NodeJS.Timeout;
  private subscriptions = new Set<string>();
  private orderBookSubscriptions = new Map<string, number>(); // symbol -> levels
  private lastPingTime = 0;
  private latency = 0;

  constructor(config: Partial<WebSocketConfig> = {}) {
    super();
    
    this.config = {
      url: 'ws://localhost:8000/ws/trading',
      reconnectInterval: 5000,
      maxReconnectAttempts: 10,
      heartbeatInterval: 30000,
      subscriptionTimeout: 10000,
      ...config,
    };
  }

  /**
   * 建立WebSocket连接
   */
  connect(): void {
    if (this.ws && (this.ws.readyState === WebSocket.CONNECTING || this.ws.readyState === WebSocket.OPEN)) {
      return;
    }

    this.connectionState = ConnectionState.CONNECTING;
    this.emit('stateChange', this.connectionState);

    try {
      this.ws = new WebSocket(this.config.url);
      
      this.ws.onopen = this.handleOpen.bind(this);
      this.ws.onclose = this.handleClose.bind(this);
      this.ws.onerror = this.handleError.bind(this);
      this.ws.onmessage = this.handleMessage.bind(this);
      
    } catch (error) {
      console.error('WebSocket连接失败:', error);
      this.connectionState = ConnectionState.ERROR;
      this.emit('stateChange', this.connectionState);
      this.scheduleReconnect();
    }
  }

  /**
   * 断开WebSocket连接
   */
  disconnect(): void {
    this.clearTimers();
    
    if (this.ws) {
      this.ws.close(1000, '主动断开');
      this.ws = null;
    }
    
    this.connectionState = ConnectionState.DISCONNECTED;
    this.reconnectAttempts = 0;
    this.emit('stateChange', this.connectionState);
  }

  /**
   * 处理连接打开
   */
  private handleOpen(): void {
    console.log('交易终端WebSocket连接已建立');
    
    this.connectionState = ConnectionState.CONNECTED;
    this.reconnectAttempts = 0;
    
    // 重新订阅之前的频道
    this.resubscribeAll();
    
    // 开始心跳
    this.startHeartbeat();
    
    this.emit('stateChange', this.connectionState);
    this.emit('connected');
  }

  /**
   * 处理连接关闭
   */
  private handleClose(event: CloseEvent): void {
    console.log('交易终端WebSocket连接已关闭:', event.code, event.reason);
    
    this.connectionState = ConnectionState.DISCONNECTED;
    this.clearTimers();
    
    this.emit('stateChange', this.connectionState);
    this.emit('disconnected', {
      code: event.code,
      reason: event.reason,
      wasClean: event.wasClean,
    });
    
    // 如果不是主动关闭，则尝试重连
    if (event.code !== 1000) {
      this.scheduleReconnect();
    }
  }

  /**
   * 处理连接错误
   */
  private handleError(event: Event): void {
    console.error('交易终端WebSocket连接错误:', event);
    
    this.connectionState = ConnectionState.ERROR;
    this.emit('stateChange', this.connectionState);
    this.emit('error', {
      message: 'WebSocket连接错误',
      event,
    });
  }

  /**
   * 处理接收到的消息
   */
  private handleMessage(event: MessageEvent): void {
    try {
      const message: WebSocketMessage = JSON.parse(event.data);
      
      // 处理心跳响应
      if (message.type === 'pong') {
        this.latency = Date.now() - this.lastPingTime;
        this.emit('latencyUpdate', this.latency);
        return;
      }
      
      // 分发消息到具体处理器
      switch (message.type) {
        case 'orderbook':
          this.handleOrderBookMessage(message as OrderBookMessage);
          break;
          
        case 'trade':
          this.handleTradeMessage(message as TradeMessage);
          break;
          
        case 'ticker':
          this.handleTickerMessage(message as TickerMessage);
          break;
          
        default:
          console.warn('未知消息类型:', message);
      }
      
    } catch (error) {
      console.error('解析WebSocket消息失败:', error, event.data);
    }
  }

  /**
   * 处理订单簿消息
   */
  private handleOrderBookMessage(message: OrderBookMessage): void {
    this.emit('orderbook', message);
  }

  /**
   * 处理交易消息
   */
  private handleTradeMessage(message: TradeMessage): void {
    this.emit('trade', message);
  }

  /**
   * 处理行情消息
   */
  private handleTickerMessage(message: TickerMessage): void {
    this.emit('ticker', message);
  }

  /**
   * 安排重连
   */
  private scheduleReconnect(): void {
    if (this.reconnectAttempts >= this.config.maxReconnectAttempts) {
      console.error('达到最大重连次数，停止重连');
      this.connectionState = ConnectionState.ERROR;
      this.emit('stateChange', this.connectionState);
      this.emit('maxReconnectAttemptsReached');
      return;
    }
    
    const delay = Math.min(
      this.config.reconnectInterval * Math.pow(2, this.reconnectAttempts),
      30000
    );
    this.reconnectAttempts++;
    
    this.connectionState = ConnectionState.RECONNECTING;
    this.emit('stateChange', this.connectionState);
    
    console.log(`${delay}ms后尝试第${this.reconnectAttempts}次重连`);
    
    this.reconnectTimer = setTimeout(() => {
      this.connect();
    }, delay);
  }

  /**
   * 开始心跳
   */
  private startHeartbeat(): void {
    this.heartbeatTimer = setInterval(() => {
      if (this.connectionState === ConnectionState.CONNECTED && this.ws?.readyState === WebSocket.OPEN) {
        this.lastPingTime = Date.now();
        this.send({
          type: 'ping',
          timestamp: new Date().toISOString(),
        });
      }
    }, this.config.heartbeatInterval);
  }

  /**
   * 清除定时器
   */
  private clearTimers(): void {
    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer);
      this.reconnectTimer = undefined;
    }
    
    if (this.heartbeatTimer) {
      clearInterval(this.heartbeatTimer);
      this.heartbeatTimer = undefined;
    }
  }

  /**
   * 发送消息
   */
  private send(data: any): boolean {
    if (this.connectionState !== ConnectionState.CONNECTED || !this.ws || this.ws.readyState !== WebSocket.OPEN) {
      console.warn('WebSocket未连接，无法发送消息');
      return false;
    }
    
    try {
      this.ws.send(JSON.stringify(data));
      return true;
    } catch (error) {
      console.error('发送WebSocket消息失败:', error);
      return false;
    }
  }

  /**
   * 订阅订单簿数据
   */
  subscribeOrderBook(symbol: string, levels: number = 10): boolean {
    this.orderBookSubscriptions.set(symbol, levels);
    
    return this.send({
      type: 'subscribe',
      channel: 'orderbook',
      symbol,
      levels,
      timestamp: new Date().toISOString(),
    });
  }

  /**
   * 取消订阅订单簿数据
   */
  unsubscribeOrderBook(symbol: string): boolean {
    this.orderBookSubscriptions.delete(symbol);
    
    return this.send({
      type: 'unsubscribe',
      channel: 'orderbook',
      symbol,
      timestamp: new Date().toISOString(),
    });
  }

  /**
   * 订阅交易数据
   */
  subscribeTrade(symbol: string): boolean {
    this.subscriptions.add(`trade:${symbol}`);
    
    return this.send({
      type: 'subscribe',
      channel: 'trade',
      symbol,
      timestamp: new Date().toISOString(),
    });
  }

  /**
   * 取消订阅交易数据
   */
  unsubscribeTrade(symbol: string): boolean {
    this.subscriptions.delete(`trade:${symbol}`);
    
    return this.send({
      type: 'unsubscribe',
      channel: 'trade',
      symbol,
      timestamp: new Date().toISOString(),
    });
  }

  /**
   * 订阅行情数据
   */
  subscribeTicker(symbol: string): boolean {
    this.subscriptions.add(`ticker:${symbol}`);
    
    return this.send({
      type: 'subscribe',
      channel: 'ticker',
      symbol,
      timestamp: new Date().toISOString(),
    });
  }

  /**
   * 取消订阅行情数据
   */
  unsubscribeTicker(symbol: string): boolean {
    this.subscriptions.delete(`ticker:${symbol}`);
    
    return this.send({
      type: 'unsubscribe',
      channel: 'ticker',
      symbol,
      timestamp: new Date().toISOString(),
    });
  }

  /**
   * 重新订阅所有频道
   */
  private resubscribeAll(): void {
    // 重新订阅订单簿
    this.orderBookSubscriptions.forEach((levels, symbol) => {
      this.send({
        type: 'subscribe',
        channel: 'orderbook',
        symbol,
        levels,
        timestamp: new Date().toISOString(),
      });
    });
    
    // 重新订阅其他频道
    this.subscriptions.forEach(subscription => {
      const [channel, symbol] = subscription.split(':');
      this.send({
        type: 'subscribe',
        channel,
        symbol,
        timestamp: new Date().toISOString(),
      });
    });
  }

  /**
   * 获取连接状态
   */
  getConnectionState(): ConnectionState {
    return this.connectionState;
  }

  /**
   * 获取延迟
   */
  getLatency(): number {
    return this.latency;
  }

  /**
   * 获取连接统计
   */
  getStats() {
    return {
      connectionState: this.connectionState,
      reconnectAttempts: this.reconnectAttempts,
      subscriptionsCount: this.subscriptions.size + this.orderBookSubscriptions.size,
      latency: this.latency,
      orderBookSubscriptions: Array.from(this.orderBookSubscriptions.keys()),
      otherSubscriptions: Array.from(this.subscriptions),
    };
  }
}

// 全局服务实例
let globalWebSocketService: TradingWebSocketService | null = null;

/**
 * WebSocket服务Hook
 */
export const useWebSocketService = () => {
  const [connectionState, setConnectionState] = useState<ConnectionState>(ConnectionState.DISCONNECTED);
  const [latency, setLatency] = useState<number>(0);
  const serviceRef = useRef<TradingWebSocketService | null>(null);

  // 初始化服务
  useEffect(() => {
    if (!globalWebSocketService) {
      globalWebSocketService = new TradingWebSocketService();
    }
    
    serviceRef.current = globalWebSocketService;
    
    // 监听状态变化
    const handleStateChange = (state: ConnectionState) => {
      setConnectionState(state);
    };
    
    const handleLatencyUpdate = (latency: number) => {
      setLatency(latency);
    };
    
    serviceRef.current.on('stateChange', handleStateChange);
    serviceRef.current.on('latencyUpdate', handleLatencyUpdate);
    
    // 设置初始状态
    setConnectionState(serviceRef.current.getConnectionState());
    setLatency(serviceRef.current.getLatency());
    
    // 自动连接
    if (serviceRef.current.getConnectionState() === ConnectionState.DISCONNECTED) {
      serviceRef.current.connect();
    }
    
    return () => {
      if (serviceRef.current) {
        serviceRef.current.off('stateChange', handleStateChange);
        serviceRef.current.off('latencyUpdate', handleLatencyUpdate);
      }
    };
  }, []);

  // 提供便捷的方法
  const connect = useCallback(() => {
    serviceRef.current?.connect();
  }, []);

  const disconnect = useCallback(() => {
    serviceRef.current?.disconnect();
  }, []);

  const subscribeOrderBook = useCallback((symbol: string, levels: number = 10) => {
    return serviceRef.current?.subscribeOrderBook(symbol, levels) || false;
  }, []);

  const unsubscribeOrderBook = useCallback((symbol: string) => {
    return serviceRef.current?.unsubscribeOrderBook(symbol) || false;
  }, []);

  const subscribeTrade = useCallback((symbol: string) => {
    return serviceRef.current?.subscribeTrade(symbol) || false;
  }, []);

  const unsubscribeTrade = useCallback((symbol: string) => {
    return serviceRef.current?.unsubscribeTrade(symbol) || false;
  }, []);

  const subscribeTicker = useCallback((symbol: string) => {
    return serviceRef.current?.subscribeTicker(symbol) || false;
  }, []);

  const unsubscribeTicker = useCallback((symbol: string) => {
    return serviceRef.current?.unsubscribeTicker(symbol) || false;
  }, []);

  // 事件监听方法
  const on = useCallback((event: string, listener: (...args: any[]) => void) => {
    serviceRef.current?.on(event, listener);
  }, []);

  const off = useCallback((event: string, listener: (...args: any[]) => void) => {
    serviceRef.current?.off(event, listener);
  }, []);

  const getStats = useCallback(() => {
    return serviceRef.current?.getStats();
  }, []);

  return {
    connectionState,
    latency,
    connect,
    disconnect,
    subscribeOrderBook,
    unsubscribeOrderBook,
    subscribeTrade,
    unsubscribeTrade,
    subscribeTicker,
    unsubscribeTicker,
    on,
    off,
    getStats,
  };
};

export default useWebSocketService;
export { ConnectionState, type WebSocketMessage, type OrderBookMessage, type TradeMessage, type TickerMessage };