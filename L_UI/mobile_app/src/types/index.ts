/**
 * 移动端应用TypeScript类型定义
 * 
 * 包含所有移动端应用使用的数据类型和接口定义
 */

// 基础数据类型
export type OrderSide = 'buy' | 'sell';
export type OrderType = 'market' | 'limit' | 'stop' | 'stop_limit';
export type OrderStatus = 'pending' | 'filled' | 'partially_filled' | 'cancelled' | 'rejected';
export type TimePeriod = '1m' | '5m' | '15m' | '30m' | '1h' | '2h' | '4h' | '6h' | '12h' | '1d' | '3d' | '1w' | '1M';

// 股票数据接口
export interface Stock {
  symbol: string;           // 股票代码 (如: "000001.SZ")
  name: string;            // 股票名称
  lastPrice: number;       // 最新价
  change: number;          // 涨跌额
  changePercent: number;   // 涨跌幅(%)
  volume: number;          // 成交量
  amount: number;          // 成交额
  turnoverRate?: number;   // 换手率(%)
  openPrice?: number;      // 开盘价
  highPrice?: number;      // 最高价
  lowPrice?: number;       // 最低价
  closePrice?: number;     // 昨收价
  sector?: string;         // 所属板块
  marketCap?: number;      // 总市值
  pe?: number;            // 市盈率
  pb?: number;            // 市净率
  timestamp: number;       // 数据时间戳
}

// K线数据接口
export interface CandleData {
  timestamp: number;       // 时间戳
  open: number;           // 开盘价
  high: number;           // 最高价
  low: number;            // 最低价
  close: number;          // 收盘价
  volume: number;         // 成交量
  amount?: number;        // 成交额
}

// 市场概况数据
export interface MarketSummaryData {
  totalStocks: number;           // 总股票数
  advanceCount: number;          // 上涨家数
  declineCount: number;          // 下跌家数
  unchangedCount: number;        // 平盘家数
  totalVolume: number;           // 总成交量
  totalAmount: number;           // 总成交额
  avgChangePercent: number;      // 平均涨跌幅
  topGainers: Stock[];          // 涨幅榜前5
  topLosers: Stock[];           // 跌幅榜前5
  mostActive: Stock[];          // 成交活跃榜前5
}

// 订单请求接口
export interface OrderRequest {
  symbol: string;          // 股票代码
  side: OrderSide;         // 买卖方向
  type: OrderType;         // 订单类型
  quantity: number;        // 数量
  price?: number;          // 价格（市价单可选）
  timeInForce?: string;    // 有效期类型
  clientOrderId?: string;  // 客户端订单ID
}

// 订单数据接口
export interface Order {
  orderId: string;         // 订单ID
  clientOrderId?: string;  // 客户端订单ID
  symbol: string;          // 股票代码
  stockName: string;       // 股票名称
  side: OrderSide;         // 买卖方向
  type: OrderType;         // 订单类型
  quantity: number;        // 委托数量
  price?: number;          // 委托价格
  executedQty: number;     // 已成交数量
  executedAmount: number;  // 已成交金额
  avgExecutedPrice?: number; // 平均成交价格
  status: OrderStatus;     // 订单状态
  createTime: number;      // 创建时间
  updateTime: number;      // 更新时间
  commission?: number;     // 手续费
}

// 成交记录接口
export interface Trade {
  tradeId: string;         // 成交ID
  orderId: string;         // 订单ID
  symbol: string;          // 股票代码
  stockName: string;       // 股票名称
  side: OrderSide;         // 买卖方向
  quantity: number;        // 成交数量
  price: number;          // 成交价格
  amount: number;         // 成交金额
  commission: number;     // 手续费
  timestamp: number;      // 成交时间
}

// 持仓数据接口
export interface Position {
  symbol: string;          // 股票代码
  stockName: string;       // 股票名称
  quantity: number;        // 持仓数量
  availableQty: number;    // 可用数量
  avgCost: number;         // 平均成本
  marketValue: number;     // 市值
  unrealizedPnL: number;   // 浮动盈亏
  unrealizedPnLPercent: number; // 浮动盈亏率(%)
  lastPrice: number;       // 最新价
  updateTime: number;      // 更新时间
}

// 策略数据接口
export interface Strategy {
  strategyId: string;      // 策略ID
  strategyName: string;    // 策略名称
  description: string;     // 策略描述
  status: 'running' | 'stopped' | 'paused'; // 运行状态
  totalReturn: number;     // 总收益率(%)
  dailyReturn: number;     // 日收益率(%)
  maxDrawdown: number;     // 最大回撤(%)
  sharpeRatio: number;     // 夏普比率
  winRate: number;         // 胜率(%)
  totalTrades: number;     // 总交易次数
  startTime: number;       // 开始时间
  updateTime: number;      // 更新时间
}

// 账户信息接口
export interface AccountInfo {
  accountId: string;       // 账户ID
  accountName: string;     // 账户名称
  totalAsset: number;      // 总资产
  availableCash: number;   // 可用资金
  frozenCash: number;      // 冻结资金
  marketValue: number;     // 持仓市值
  totalPnL: number;        // 总盈亏
  totalPnLPercent: number; // 总盈亏率(%)
  dayPnL: number;         // 当日盈亏
  dayPnLPercent: number;  // 当日盈亏率(%)
  updateTime: number;     // 更新时间
}

// 通知数据接口
export interface Notification {
  id: string;             // 通知ID
  type: 'price_alert' | 'order_filled' | 'strategy_alert' | 'system' | 'news'; // 通知类型
  title: string;          // 标题
  message: string;        // 消息内容
  symbol?: string;        // 相关股票代码
  isRead: boolean;       // 是否已读
  timestamp: number;     // 时间戳
  actionUrl?: string;    // 操作链接
}

// WebSocket消息接口
export interface WebSocketMessage {
  type: 'market_data' | 'order_update' | 'trade_update' | 'account_update' | 'system_message';
  data: any;
  timestamp: number;
}

// API响应基础接口
export interface ApiResponse<T = any> {
  success: boolean;
  data?: T;
  message?: string;
  code?: number;
  timestamp: number;
}

// 分页数据接口
export interface PaginatedResponse<T = any> {
  items: T[];
  total: number;
  page: number;
  pageSize: number;
  totalPages: number;
}

// 错误信息接口
export interface ErrorInfo {
  code: string;
  message: string;
  details?: string;
  timestamp: number;
}

// 用户偏好设置接口
export interface UserPreferences {
  theme: 'light' | 'dark' | 'auto';           // 主题设置
  language: 'zh-CN' | 'en-US';                // 语言设置
  enableNotifications: boolean;               // 启用通知
  enableSounds: boolean;                      // 启用声音
  priceAlertEnabled: boolean;                 // 价格提醒
  newsAlertEnabled: boolean;                  // 新闻提醒
  defaultWatchlist: string[];                 // 默认自选股
  quickTradeSymbols: string[];               // 快速交易股票
  displayCurrency: 'CNY' | 'USD';           // 显示货币
  refreshInterval: number;                   // 数据刷新间隔(秒)
}

// 图表配置接口
export interface ChartConfig {
  period: TimePeriod;                        // 时间周期
  candleType: 'candle' | 'line' | 'area';   // 图表类型
  showVolume: boolean;                       // 显示成交量
  showMA: boolean;                          // 显示移动平均线
  maLines: number[];                        // MA线周期
  showBB: boolean;                          // 显示布林带
  showRSI: boolean;                         // 显示RSI
  showMACD: boolean;                        // 显示MACD
  showKDJ: boolean;                         // 显示KDJ
}

// 导出所有类型
export type {
  OrderSide,
  OrderType,
  OrderStatus,
  TimePeriod,
  Stock,
  CandleData,
  MarketSummaryData,
  OrderRequest,
  Order,
  Trade,
  Position,
  Strategy,
  AccountInfo,
  Notification,
  WebSocketMessage,
  ApiResponse,
  PaginatedResponse,
  ErrorInfo,
  UserPreferences,
  ChartConfig,
};