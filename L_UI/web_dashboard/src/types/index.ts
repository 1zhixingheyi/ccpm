/**
 * 量化交易系统TypeScript类型定义
 * 统一管理所有接口类型，确保类型安全
 */

// ============= 基础数据类型 =============

export interface BaseEntity {
  id: string
  createdAt: string
  updatedAt: string
}

export interface ApiResponse<T = any> {
  code: number
  message: string
  data: T
  timestamp: string
}

export interface PaginationParams {
  page: number
  pageSize: number
  sortBy?: string
  sortOrder?: 'asc' | 'desc'
}

export interface PaginatedResponse<T> {
  items: T[]
  total: number
  page: number
  pageSize: number
  totalPages: number
}

// ============= 市场数据类型 =============

export interface MarketData extends BaseEntity {
  symbol: string           // 股票代码 (如: 000001.SZ)
  name: string            // 股票名称 (如: 平安银行)
  price: number           // 当前价格
  change: number          // 涨跌额
  changePercent: number   // 涨跌幅
  volume: number          // 成交量
  amount: number          // 成交额
  high: number            // 最高价
  low: number             // 最低价
  open: number            // 开盘价
  prevClose: number       // 昨收价
  timestamp: string       // 数据时间戳
}

export interface CandleData {
  timestamp: string
  open: number
  high: number
  low: number
  close: number
  volume: number
  amount?: number
}

export type TimePeriod = '1m' | '5m' | '15m' | '30m' | '1h' | '1d' | '1w' | '1M'

export interface TechnicalIndicator {
  name: string
  params: Record<string, any>
  data: number[]
}

// ============= 交易相关类型 =============

export interface Position extends BaseEntity {
  symbol: string          // 股票代码
  name: string           // 股票名称
  quantity: number       // 持仓数量
  avgPrice: number       // 平均成本
  currentPrice: number   // 当前价格
  marketValue: number    // 市值
  pnl: number           // 盈亏金额
  pnlPercent: number    // 盈亏比例
  side: 'long' | 'short' // 多空方向
}

export interface Order extends BaseEntity {
  symbol: string          // 股票代码
  name: string           // 股票名称
  side: 'buy' | 'sell'   // 买卖方向
  type: 'market' | 'limit' | 'stop' // 订单类型
  quantity: number       // 委托数量
  price?: number         // 委托价格 (限价单)
  filledQuantity: number // 成交数量
  avgFillPrice?: number  // 平均成交价
  status: 'pending' | 'partially_filled' | 'filled' | 'cancelled' | 'rejected'
  orderTime: string      // 下单时间
  updateTime?: string    // 更新时间
}

export interface Trade extends BaseEntity {
  orderId: string        // 原始订单ID
  symbol: string         // 股票代码
  side: 'buy' | 'sell'  // 买卖方向
  quantity: number       // 成交数量
  price: number          // 成交价格
  amount: number         // 成交金额
  commission: number     // 手续费
  tradeTime: string      // 成交时间
}

export interface OrderRequest {
  symbol: string
  side: 'buy' | 'sell'
  type: 'market' | 'limit'
  quantity: number
  price?: number
  timeInForce?: 'GTC' | 'IOC' | 'FOK'
  clientOrderId?: string
}

// ============= 策略相关类型 =============

export interface Strategy extends BaseEntity {
  name: string           // 策略名称
  description: string    // 策略描述
  type: 'trend' | 'mean_reversion' | 'arbitrage' | 'momentum' // 策略类型
  status: 'active' | 'inactive' | 'paused' | 'error'
  parameters: Record<string, any> // 策略参数
  performance: StrategyPerformance
  lastSignal?: TradingSignal
  symbols: string[]      // 适用股票列表
}

export interface StrategyPerformance {
  totalReturn: number    // 总收益率
  annualizedReturn: number // 年化收益率
  sharpeRatio: number    // 夏普比率
  maxDrawdown: number    // 最大回撤
  winRate: number        // 胜率
  totalTrades: number    // 总交易次数
  profitFactor: number   // 盈亏比
}

export interface TradingSignal {
  symbol: string
  signal: 'buy' | 'sell' | 'hold'
  strength: number       // 信号强度 (0-100)
  price: number         // 信号价格
  reason: string        // 信号原因
  timestamp: string     // 信号时间
  indicators: Record<string, number> // 相关指标
}

// ============= 组合相关类型 =============

export interface Portfolio extends BaseEntity {
  name: string           // 组合名称
  totalValue: number     // 总资产
  availableCash: number  // 可用资金
  totalCost: number      // 总成本
  totalPnl: number       // 总盈亏
  totalPnlPercent: number // 总盈亏比例
  positions: Position[]  // 持仓列表
  riskMetrics: RiskMetrics
}

export interface RiskMetrics {
  var: number           // 风险价值 (VaR)
  cvar: number          // 条件风险价值 (CVaR)
  beta: number          // 贝塔系数
  volatility: number    // 波动率
  correlation: number   // 与市场相关性
  concentration: number // 集中度风险
}

// ============= 用户和权限类型 =============

export interface User extends BaseEntity {
  username: string
  email: string
  fullName: string
  avatar?: string
  role: UserRole
  permissions: Permission[]
  lastLoginTime?: string
  isActive: boolean
}

export interface UserRole {
  id: string
  name: string
  description: string
  level: number // 权限等级 1-10
}

export interface Permission {
  id: string
  name: string
  resource: string
  action: string
  description: string
}

// ============= WebSocket消息类型 =============

export interface WebSocketMessage<T = any> {
  type: string
  channel: string
  data: T
  timestamp: string
}

export interface MarketDataMessage {
  symbol: string
  data: MarketData
}

export interface OrderUpdateMessage {
  orderId: string
  status: Order['status']
  filledQuantity?: number
  avgFillPrice?: number
}

export interface PositionUpdateMessage {
  symbol: string
  position: Position
}

// ============= 图表配置类型 =============

export interface ChartConfig {
  title?: string
  subtitle?: string
  height?: number
  theme?: 'light' | 'dark'
  grid?: GridConfig
  xAxis?: AxisConfig
  yAxis?: AxisConfig
  legend?: LegendConfig
  toolbox?: ToolboxConfig
  dataZoom?: DataZoomConfig[]
}

export interface GridConfig {
  left: string | number
  top: string | number
  right: string | number
  bottom: string | number
}

export interface AxisConfig {
  type: 'category' | 'value' | 'time' | 'log'
  name?: string
  min?: number | string
  max?: number | string
  scale?: boolean
  splitLine?: {
    show: boolean
    lineStyle: { color: string; type: 'solid' | 'dashed' }
  }
}

export interface LegendConfig {
  show: boolean
  orient: 'horizontal' | 'vertical'
  left?: string | number
  top?: string | number
}

export interface ToolboxConfig {
  feature: {
    dataZoom?: { show: boolean }
    restore?: { show: boolean }
    saveAsImage?: { show: boolean }
  }
}

export interface DataZoomConfig {
  type: 'slider' | 'inside'
  start: number
  end: number
  xAxisIndex?: number[]
  yAxisIndex?: number[]
}

// ============= 组件属性类型 =============

export interface BaseComponentProps {
  className?: string
  style?: React.CSSProperties
  children?: React.ReactNode
}

export interface LoadingState {
  isLoading: boolean
  error?: string | null
}

// ============= 路由类型 =============

export interface RouteConfig {
  path: string
  element: React.ComponentType
  title: string
  icon?: string
  children?: RouteConfig[]
  meta?: {
    requireAuth?: boolean
    roles?: string[]
    hidden?: boolean
  }
}

// ============= 表单类型 =============

export interface FormField<T = any> {
  name: keyof T
  label: string
  type: 'input' | 'number' | 'select' | 'date' | 'checkbox' | 'radio'
  required?: boolean
  placeholder?: string
  options?: { value: any; label: string }[]
  rules?: any[]
}

// ============= 通用工具类型 =============

export type DeepPartial<T> = {
  [P in keyof T]?: T[P] extends object ? DeepPartial<T[P]> : T[P]
}

export type Optional<T, K extends keyof T> = Omit<T, K> & Partial<Pick<T, K>>

export type RequiredFields<T, K extends keyof T> = T & Required<Pick<T, K>>