/**
 * 市场数据服务
 * 
 * 功能特性:
 * - 股票实时数据获取
 * - 自选股管理
 * - 市场概况数据
 * - 数据缓存机制
 */

import AsyncStorage from '@react-native-async-storage/async-storage';
import { Stock } from '../components/StockListItem';
import { MarketSummaryData } from '../components/MarketSummary';

interface ApiResponse<T> {
  success: boolean;
  data: T;
  message?: string;
  error?: string;
}

/**
 * 市场数据服务类
 */
export class MarketDataService {
  private static readonly BASE_URL = 'http://localhost:8000/api/v1';
  private static readonly WATCHLIST_KEY = 'user_watchlist';
  private static readonly CACHE_DURATION = 30 * 1000; // 30秒缓存
  
  private static cache = new Map<string, { data: any; timestamp: number }>();

  /**
   * 通用HTTP请求方法
   */
  private static async request<T>(
    endpoint: string,
    options: RequestInit = {}
  ): Promise<ApiResponse<T>> {
    try {
      const url = `${this.BASE_URL}${endpoint}`;
      const response = await fetch(url, {
        headers: {
          'Content-Type': 'application/json',
          'User-Agent': 'lianghuakaifa_v2-mobile',
          ...options.headers,
        },
        ...options,
      });

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      const data = await response.json();
      
      return {
        success: true,
        data,
      };
    } catch (error) {
      console.error('API请求失败:', error);
      
      return {
        success: false,
        data: null as any,
        error: error instanceof Error ? error.message : '未知错误',
      };
    }
  }

  /**
   * 缓存管理
   */
  private static setCache(key: string, data: any): void {
    this.cache.set(key, {
      data,
      timestamp: Date.now(),
    });
  }

  private static getCache<T>(key: string): T | null {
    const cached = this.cache.get(key);
    if (!cached) return null;
    
    const isExpired = Date.now() - cached.timestamp > this.CACHE_DURATION;
    if (isExpired) {
      this.cache.delete(key);
      return null;
    }
    
    return cached.data as T;
  }

  /**
   * 获取股票实时数据
   */
  static async getStockData(symbol: string): Promise<Stock | null> {
    const cacheKey = `stock_${symbol}`;
    const cached = this.getCache<Stock>(cacheKey);
    if (cached) {
      return cached;
    }

    const response = await this.request<any>(`/market-data/stocks/${symbol}`);
    
    if (response.success) {
      const stockData: Stock = {
        symbol: response.data.symbol,
        name: response.data.name || symbol,
        price: response.data.price || 0,
        change: response.data.change || 0,
        changePercent: response.data.change_pct || 0,
        volume: response.data.volume || 0,
        amount: response.data.amount || 0,
        high: response.data.high || response.data.price || 0,
        low: response.data.low || response.data.price || 0,
        open: response.data.open || response.data.price || 0,
        previousClose: response.data.close || response.data.price || 0,
        timestamp: response.data.timestamp || new Date().toISOString(),
      };
      
      this.setCache(cacheKey, stockData);
      return stockData;
    }
    
    return null;
  }

  /**
   * 批量获取股票数据
   */
  static async getBatchStockData(symbols: string[]): Promise<Stock[]> {
    const promises = symbols.map(symbol => this.getStockData(symbol));
    const results = await Promise.allSettled(promises);
    
    return results
      .map(result => result.status === 'fulfilled' ? result.value : null)
      .filter((stock): stock is Stock => stock !== null);
  }

  /**
   * 获取市场概况数据
   */
  static async getMarketSummary(): Promise<MarketSummaryData> {
    const cacheKey = 'market_summary';
    const cached = this.getCache<MarketSummaryData>(cacheKey);
    if (cached) {
      return cached;
    }

    // 模拟市场概况数据
    const mockData: MarketSummaryData = {
      indices: [
        {
          code: '000001',
          name: '上证指数',
          value: 3150.25,
          change: 15.68,
          changePercent: 0.50,
        },
        {
          code: '399001',
          name: '深证成指',
          value: 12500.88,
          change: -25.30,
          changePercent: -0.20,
        },
        {
          code: '399006',
          name: '创业板指',
          value: 2800.45,
          change: 8.22,
          changePercent: 0.29,
        },
      ],
      stats: {
        totalStocks: 4500,
        upCount: 2100,
        downCount: 1800,
        flatCount: 600,
        limitUpCount: 45,
        limitDownCount: 28,
      },
      totalVolume: 35000000000,
      totalAmount: 420000000000,
      hotSectors: [
        { name: '新能源汽车', changePercent: 3.25 },
        { name: '人工智能', changePercent: 2.80 },
        { name: '生物医药', changePercent: 1.95 },
        { name: '半导体', changePercent: -1.20 },
        { name: '房地产', changePercent: -2.15 },
      ],
      timestamp: new Date().toISOString(),
    };
    
    this.setCache(cacheKey, mockData);
    return mockData;
  }

  /**
   * 获取自选股列表
   */
  static async getWatchList(): Promise<Stock[]> {
    try {
      const watchlistStr = await AsyncStorage.getItem(this.WATCHLIST_KEY);
      const symbols: string[] = watchlistStr ? JSON.parse(watchlistStr) : [
        '000001.SZ', // 平安银行
        '000002.SZ', // 万科A
        '600036.SH', // 招商银行  
        '600519.SH', // 贵州茅台
        '000858.SZ', // 五粮液
      ];
      
      return await this.getBatchStockData(symbols);
    } catch (error) {
      console.error('获取自选股失败:', error);
      return [];
    }
  }

  /**
   * 添加股票到自选股
   */
  static async addToWatchList(symbol: string): Promise<boolean> {
    try {
      const watchlistStr = await AsyncStorage.getItem(this.WATCHLIST_KEY);
      const symbols: string[] = watchlistStr ? JSON.parse(watchlistStr) : [];
      
      if (!symbols.includes(symbol)) {
        symbols.push(symbol);
        await AsyncStorage.setItem(this.WATCHLIST_KEY, JSON.stringify(symbols));
        
        // 清除相关缓存
        this.cache.delete('watchlist');
        
        return true;
      }
      
      return false;
    } catch (error) {
      console.error('添加自选股失败:', error);
      return false;
    }
  }

  /**
   * 从自选股移除股票
   */
  static async removeFromWatchList(symbol: string): Promise<boolean> {
    try {
      const watchlistStr = await AsyncStorage.getItem(this.WATCHLIST_KEY);
      const symbols: string[] = watchlistStr ? JSON.parse(watchlistStr) : [];
      
      const index = symbols.indexOf(symbol);
      if (index > -1) {
        symbols.splice(index, 1);
        await AsyncStorage.setItem(this.WATCHLIST_KEY, JSON.stringify(symbols));
        
        // 清除相关缓存
        this.cache.delete('watchlist');
        
        return true;
      }
      
      return false;
    } catch (error) {
      console.error('移除自选股失败:', error);
      return false;
    }
  }

  /**
   * 搜索股票
   */
  static async searchStocks(keyword: string): Promise<Array<{
    symbol: string;
    name: string;
    market: string;
  }>> {
    if (!keyword.trim()) return [];

    try {
      const response = await this.request<any[]>(`/market-data/search?q=${encodeURIComponent(keyword)}`);
      
      if (response.success && Array.isArray(response.data)) {
        return response.data.map(item => ({
          symbol: item.symbol,
          name: item.name,
          market: item.market || 'Unknown',
        }));
      }
    } catch (error) {
      console.error('搜索股票失败:', error);
    }

    // 模拟搜索结果
    const mockResults = [
      { symbol: '000001.SZ', name: '平安银行', market: '深圳' },
      { symbol: '600036.SH', name: '招商银行', market: '上海' },
      { symbol: '600000.SH', name: '浦发银行', market: '上海' },
    ].filter(item => 
      item.symbol.includes(keyword) || 
      item.name.includes(keyword)
    );

    return mockResults;
  }

  /**
   * 获取K线数据
   */
  static async getKlineData(
    symbol: string, 
    period: string = '1d',
    limit: number = 100
  ): Promise<Array<{
    timestamp: string;
    open: number;
    high: number;
    low: number;
    close: number;
    volume: number;
  }>> {
    const cacheKey = `kline_${symbol}_${period}_${limit}`;
    const cached = this.getCache<any[]>(cacheKey);
    if (cached) {
      return cached;
    }

    const response = await this.request<any>(
      `/market-data/kline?symbol=${symbol}&period=${period}&limit=${limit}`
    );
    
    if (response.success && response.data.data) {
      const klineData = response.data.data;
      this.setCache(cacheKey, klineData);
      return klineData;
    }
    
    return [];
  }

  /**
   * 清除所有缓存
   */
  static clearCache(): void {
    this.cache.clear();
  }

  /**
   * 检查网络连接
   */
  static async checkConnection(): Promise<boolean> {
    try {
      const response = await this.request<any>('/health');
      return response.success;
    } catch {
      return false;
    }
  }
}

export default MarketDataService;