/**
 * WebSocket实时数据服务
 * 
 * 功能特性:
 * - 实时行情数据推送
 * - 连接状态管理
 * - 自动重连机制
 * - 事件订阅管理
 */

import { EventEmitter } from 'events';

interface MarketDataMessage {
  type: 'market_data';
  symbol: string;
  price: number;
  change: number;
  changePercent: number;
  volume: number;
  timestamp: string;
}

interface SystemMessage {
  type: 'system';
  event: 'connected' | 'disconnected' | 'error';
  message?: string;
  timestamp: string;
}

type WebSocketMessage = MarketDataMessage | SystemMessage;

interface WebSocketConfig {
  url: string;
  reconnectInterval: number;
  maxReconnectAttempts: number;
  heartbeatInterval: number;
  subscriptionTimeout: number;
}

/**
 * WebSocket服务类
 */
export class WebSocketService extends EventEmitter {
  private static instance: WebSocketService;
  
  private ws: WebSocket | null = null;
  private config: WebSocketConfig;
  private isConnected = false;
  private reconnectAttempts = 0;
  private reconnectTimer?: NodeJS.Timeout;
  private heartbeatTimer?: NodeJS.Timeout;
  private subscriptions = new Set<string>();
  private connectionCallbacks = new Set<(connected: boolean) => void>();
  private dataCallbacks = new Set<(data: MarketDataMessage) => void>();

  constructor(config?: Partial<WebSocketConfig>) {
    super();
    
    this.config = {
      url: 'ws://localhost:8000/ws/market-data',
      reconnectInterval: 5000,
      maxReconnectAttempts: 10,
      heartbeatInterval: 30000,
      subscriptionTimeout: 10000,
      ...config,
    };
    
    this.setupEventHandlers();
  }

  /**
   * 获取单例实例
   */
  static getInstance(config?: Partial<WebSocketConfig>): WebSocketService {
    if (!WebSocketService.instance) {
      WebSocketService.instance = new WebSocketService(config);
    }
    return WebSocketService.instance;
  }

  /**
   * 设置事件处理器
   */
  private setupEventHandlers(): void {
    // 处理应用状态变化
    if (typeof window !== 'undefined') {
      document.addEventListener('visibilitychange', () => {
        if (document.visibilityState === 'visible') {
          if (!this.isConnected) {
            this.connect();
          }
        } else {
          // 页面不可见时可以选择断开连接以节省资源
          // this.disconnect();
        }
      });
    }
  }

  /**
   * 建立WebSocket连接
   */
  connect(): void {
    if (this.ws && (this.ws.readyState === WebSocket.CONNECTING || this.ws.readyState === WebSocket.OPEN)) {
      console.log('WebSocket已连接或正在连接中');
      return;
    }

    try {
      console.log('正在连接WebSocket...', this.config.url);
      
      this.ws = new WebSocket(this.config.url);
      
      this.ws.onopen = this.handleOpen.bind(this);
      this.ws.onclose = this.handleClose.bind(this);
      this.ws.onerror = this.handleError.bind(this);
      this.ws.onmessage = this.handleMessage.bind(this);
      
    } catch (error) {
      console.error('WebSocket连接失败:', error);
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
    
    this.isConnected = false;
    this.reconnectAttempts = 0;
    this.notifyConnectionChange(false);
  }

  /**
   * 处理连接打开
   */
  private handleOpen(): void {
    console.log('WebSocket连接已建立');
    
    this.isConnected = true;
    this.reconnectAttempts = 0;
    
    // 重新订阅之前的频道
    this.resubscribeAll();
    
    // 开始心跳
    this.startHeartbeat();
    
    this.notifyConnectionChange(true);
    
    this.emit('connected');
  }

  /**
   * 处理连接关闭
   */
  private handleClose(event: CloseEvent): void {
    console.log('WebSocket连接已关闭:', event.code, event.reason);
    
    this.isConnected = false;
    this.clearTimers();
    
    this.notifyConnectionChange(false);
    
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
    console.error('WebSocket连接错误:', event);
    
    this.emit('error', {
      message: 'WebSocket连接错误',
      event,
    });
    
    // 连接错误时也尝试重连
    this.scheduleReconnect();
  }

  /**
   * 处理接收到的消息
   */
  private handleMessage(event: MessageEvent): void {
    try {
      const message: WebSocketMessage = JSON.parse(event.data);
      
      switch (message.type) {
        case 'market_data':
          this.handleMarketData(message);
          break;
          
        case 'system':
          this.handleSystemMessage(message);
          break;
          
        default:
          console.warn('未知消息类型:', message);
      }
      
    } catch (error) {
      console.error('解析WebSocket消息失败:', error, event.data);
    }
  }

  /**
   * 处理市场数据消息
   */
  private handleMarketData(message: MarketDataMessage): void {
    // 通知所有数据回调
    this.dataCallbacks.forEach(callback => {
      try {
        callback(message);
      } catch (error) {
        console.error('市场数据回调执行失败:', error);
      }
    });
    
    this.emit('marketData', message);
  }

  /**
   * 处理系统消息
   */
  private handleSystemMessage(message: SystemMessage): void {
    console.log('系统消息:', message);
    
    switch (message.event) {
      case 'connected':
        // 服务端确认连接
        break;
        
      case 'disconnected':
        // 服务端通知断开
        this.disconnect();
        break;
        
      case 'error':
        console.error('服务端错误:', message.message);
        break;
    }
    
    this.emit('systemMessage', message);
  }

  /**
   * 安排重连
   */
  private scheduleReconnect(): void {
    if (this.reconnectAttempts >= this.config.maxReconnectAttempts) {
      console.error('达到最大重连次数，停止重连');
      this.emit('maxReconnectAttemptsReached');
      return;
    }
    
    const delay = this.config.reconnectInterval * Math.pow(2, this.reconnectAttempts);
    this.reconnectAttempts++;
    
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
      if (this.isConnected && this.ws?.readyState === WebSocket.OPEN) {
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
    if (!this.isConnected || !this.ws || this.ws.readyState !== WebSocket.OPEN) {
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
   * 订阅股票数据
   */
  subscribe(symbol: string): boolean {
    this.subscriptions.add(symbol);
    
    return this.send({
      type: 'subscribe',
      symbol,
      timestamp: new Date().toISOString(),
    });
  }

  /**
   * 取消订阅股票数据
   */
  unsubscribe(symbol: string): boolean {
    this.subscriptions.delete(symbol);
    
    return this.send({
      type: 'unsubscribe',
      symbol,
      timestamp: new Date().toISOString(),
    });
  }

  /**
   * 重新订阅所有频道
   */
  private resubscribeAll(): void {
    this.subscriptions.forEach(symbol => {
      this.send({
        type: 'subscribe',
        symbol,
        timestamp: new Date().toISOString(),
      });
    });
  }

  /**
   * 监听连接状态变化
   */
  onConnectionChange(callback: (connected: boolean) => void): () => void {
    this.connectionCallbacks.add(callback);
    
    // 立即通知当前状态
    callback(this.isConnected);
    
    return () => {
      this.connectionCallbacks.delete(callback);
    };
  }

  /**
   * 监听市场数据
   */
  onMarketData(callback: (data: MarketDataMessage) => void): () => void {
    this.dataCallbacks.add(callback);
    
    return () => {
      this.dataCallbacks.delete(callback);
    };
  }

  /**
   * 通知连接状态变化
   */
  private notifyConnectionChange(connected: boolean): void {
    this.connectionCallbacks.forEach(callback => {
      try {
        callback(connected);
      } catch (error) {
        console.error('连接状态回调执行失败:', error);
      }
    });
  }

  /**
   * 获取连接状态
   */
  getConnectionStatus(): {
    connected: boolean;
    readyState: number;
    reconnectAttempts: number;
    subscriptionsCount: number;
  } {
    return {
      connected: this.isConnected,
      readyState: this.ws?.readyState ?? WebSocket.CLOSED,
      reconnectAttempts: this.reconnectAttempts,
      subscriptionsCount: this.subscriptions.size,
    };
  }

  /**
   * 获取当前订阅列表
   */
  getSubscriptions(): string[] {
    return Array.from(this.subscriptions);
  }

  /**
   * 清理资源
   */
  destroy(): void {
    this.disconnect();
    this.removeAllListeners();
    this.connectionCallbacks.clear();
    this.dataCallbacks.clear();
    this.subscriptions.clear();
    
    if (WebSocketService.instance === this) {
      WebSocketService.instance = null as any;
    }
  }
}

export default WebSocketService;