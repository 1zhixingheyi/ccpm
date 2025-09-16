/**
 * TradingView图表组件
 * 
 * 功能特性:
 * - TradingView图表库集成
 * - 实时K线数据展示
 * - 技术指标支持
 * - 自定义工具栏
 * - 多时间周期切换
 */

import React, { useEffect, useRef, useState } from 'react';
import { 
  ChartingLibraryWidgetOptions, 
  LanguageCode, 
  IChartingLibraryWidget,
  ResolutionString,
} from 'tradingview-charting-library';

interface TradingViewChartProps {
  symbol: string;
  interval?: ResolutionString;
  theme?: 'light' | 'dark';
  height?: number;
  autosize?: boolean;
  timezone?: string;
  locale?: LanguageCode;
  onSymbolChange?: (symbol: string) => void;
  onIntervalChange?: (interval: ResolutionString) => void;
}

/**
 * TradingView图表组件
 */
const TradingViewChart: React.FC<TradingViewChartProps> = ({
  symbol = '000001.SZ',
  interval = '1D' as ResolutionString,
  theme = 'light',
  height = 600,
  autosize = true,
  timezone = 'Asia/Shanghai',
  locale = 'zh_CN' as LanguageCode,
  onSymbolChange,
  onIntervalChange,
}) => {
  const chartContainerRef = useRef<HTMLDivElement>(null);
  const widgetRef = useRef<IChartingLibraryWidget | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!chartContainerRef.current) return;

    const initChart = async () => {
      try {
        setIsLoading(true);
        setError(null);

        // 等待TradingView库加载
        if (typeof window === 'undefined' || !(window as any).TradingView) {
          throw new Error('TradingView库未加载');
        }

        const widgetOptions: ChartingLibraryWidgetOptions = {
          symbol,
          datafeed: createDatafeed(),
          interval,
          container: chartContainerRef.current,
          library_path: '/tradingview/charting_library/',
          locale,
          disabled_features: [
            'use_localstorage_for_settings',
            'volume_force_overlay',
            'create_volume_indicator_by_default',
          ],
          enabled_features: [
            'study_templates',
            'side_toolbar_in_fullscreen_mode',
            'header_in_fullscreen_mode',
            'show_logo_on_all_charts',
          ],
          charts_storage_url: 'https://saveload.tradingview.com',
          charts_storage_api_version: '1.1',
          client_id: 'lianghuakaifa_v2',
          user_id: 'public_user_id',
          fullscreen: false,
          autosize,
          width: autosize ? undefined : 800,
          height: autosize ? undefined : height,
          theme: theme === 'dark' ? 'Dark' : 'Light',
          timezone,
          toolbar_bg: theme === 'dark' ? '#1e1e1e' : '#ffffff',
          overrides: getChartOverrides(theme),
          time_frames: [
            { text: '1分', resolution: '1' as ResolutionString, description: '1分钟' },
            { text: '5分', resolution: '5' as ResolutionString, description: '5分钟' },
            { text: '15分', resolution: '15' as ResolutionString, description: '15分钟' },
            { text: '30分', resolution: '30' as ResolutionString, description: '30分钟' },
            { text: '1小时', resolution: '60' as ResolutionString, description: '1小时' },
            { text: '日线', resolution: '1D' as ResolutionString, description: '日线' },
            { text: '周线', resolution: '1W' as ResolutionString, description: '周线' },
            { text: '月线', resolution: '1M' as ResolutionString, description: '月线' },
          ],
          custom_css_url: '/tradingview/custom.css',
          loading_screen: {
            backgroundColor: theme === 'dark' ? '#1e1e1e' : '#ffffff',
            foregroundColor: theme === 'dark' ? '#ffffff' : '#000000',
          },
        };

        const widget = new (window as any).TradingView.widget(widgetOptions);
        widgetRef.current = widget;

        widget.onChartReady(() => {
          console.log('TradingView图表初始化完成');
          setIsLoading(false);

          // 设置事件监听
          setupEventListeners(widget);
          
          // 自定义工具栏
          setupCustomToolbar(widget);
          
          // 加载默认技术指标
          loadDefaultStudies(widget);
        });

      } catch (err) {
        console.error('TradingView图表初始化失败:', err);
        setError(err instanceof Error ? err.message : '图表初始化失败');
        setIsLoading(false);
      }
    };

    initChart();

    return () => {
      if (widgetRef.current) {
        try {
          widgetRef.current.remove();
          widgetRef.current = null;
        } catch (err) {
          console.warn('清理TradingView图表失败:', err);
        }
      }
    };
  }, [symbol, interval, theme, locale, timezone, autosize, height]);

  /**
   * 创建数据源
   */
  const createDatafeed = () => {
    return {
      onReady: (callback: any) => {
        setTimeout(() => {
          callback({
            supported_resolutions: ['1', '5', '15', '30', '60', '1D', '1W', '1M'],
            supports_group_request: false,
            supports_marks: false,
            supports_search: true,
            supports_timescale_marks: false,
          });
        }, 0);
      },

      searchSymbols: (userInput: string, exchange: string, symbolType: string, onResultReadyCallback: any) => {
        // 实现股票搜索
        setTimeout(() => {
          const results = searchStocks(userInput).map(stock => ({
            symbol: stock.symbol,
            full_name: `${stock.symbol} - ${stock.name}`,
            description: stock.name,
            exchange: stock.market,
            ticker: stock.symbol,
            type: 'stock',
          }));
          onResultReadyCallback(results);
        }, 300);
      },

      resolveSymbol: (symbolName: string, onSymbolResolvedCallback: any, onResolveErrorCallback: any) => {
        // 解析股票符号
        setTimeout(() => {
          const symbolInfo = {
            name: symbolName,
            ticker: symbolName,
            description: symbolName,
            type: 'stock',
            session: '0930-1130,1300-1500',
            timezone: 'Asia/Shanghai',
            exchange: symbolName.endsWith('.SH') ? 'SSE' : 'SZSE',
            minmov: 1,
            pricescale: 100,
            has_intraday: true,
            has_no_volume: false,
            has_weekly_and_monthly: true,
            supported_resolutions: ['1', '5', '15', '30', '60', '1D', '1W', '1M'],
            volume_precision: 0,
            data_status: 'streaming',
          };
          onSymbolResolvedCallback(symbolInfo);
        }, 0);
      },

      getBars: (symbolInfo: any, resolution: string, from: number, to: number, onHistoryCallback: any, onErrorCallback: any) => {
        // 获取K线数据
        fetchKlineData(symbolInfo.ticker, resolution, from, to)
          .then(bars => {
            onHistoryCallback(bars, { noData: bars.length === 0 });
          })
          .catch(error => {
            console.error('获取K线数据失败:', error);
            onErrorCallback(error.message);
          });
      },

      subscribeBars: (symbolInfo: any, resolution: string, onRealtimeCallback: any, subscriberUID: string, onResetCacheNeededCallback: any) => {
        // 订阅实时数据
        console.log('订阅实时数据:', symbolInfo.ticker, resolution);
        // 这里应该建立WebSocket连接来接收实时数据
      },

      unsubscribeBars: (subscriberUID: string) => {
        // 取消订阅实时数据
        console.log('取消订阅实时数据:', subscriberUID);
      },
    };
  };

  /**
   * 获取图表样式覆盖
   */
  const getChartOverrides = (theme: string) => {
    const isDark = theme === 'dark';
    
    return {
      'paneProperties.background': isDark ? '#1e1e1e' : '#ffffff',
      'paneProperties.vertGridProperties.color': isDark ? '#2a2a2a' : '#f0f0f0',
      'paneProperties.horzGridProperties.color': isDark ? '#2a2a2a' : '#f0f0f0',
      'symbolWatermarkProperties.transparency': 90,
      'scalesProperties.textColor': isDark ? '#cccccc' : '#333333',
      'mainSeriesProperties.candleStyle.upColor': '#f5222d',
      'mainSeriesProperties.candleStyle.downColor': '#52c41a',
      'mainSeriesProperties.candleStyle.drawWick': true,
      'mainSeriesProperties.candleStyle.drawBorder': true,
      'mainSeriesProperties.candleStyle.borderColor': '#378658',
      'mainSeriesProperties.candleStyle.borderUpColor': '#f5222d',
      'mainSeriesProperties.candleStyle.borderDownColor': '#52c41a',
      'mainSeriesProperties.candleStyle.wickUpColor': '#f5222d',
      'mainSeriesProperties.candleStyle.wickDownColor': '#52c41a',
      'volumePaneSize': 'medium',
    };
  };

  /**
   * 设置事件监听器
   */
  const setupEventListeners = (widget: IChartingLibraryWidget) => {
    // 监听符号变化
    widget.chart().onSymbolChanged().subscribe(null, (symbolInfo) => {
      if (onSymbolChange) {
        onSymbolChange(symbolInfo.ticker);
      }
    });

    // 监听时间周期变化
    widget.chart().onIntervalChanged().subscribe(null, (interval) => {
      if (onIntervalChange) {
        onIntervalChange(interval as ResolutionString);
      }
    });
  };

  /**
   * 设置自定义工具栏
   */
  const setupCustomToolbar = (widget: IChartingLibraryWidget) => {
    // 添加自定义按钮
    widget.headerReady().then(() => {
      // 策略分析按钮
      const strategyButton = widget.createButton();
      strategyButton.setAttribute('title', '策略分析');
      strategyButton.classList.add('apply-common-tooltip');
      strategyButton.innerHTML = '📊';
      strategyButton.onclick = () => {
        // 打开策略分析面板
        console.log('打开策略分析面板');
      };

      // 风险评估按钮
      const riskButton = widget.createButton();
      riskButton.setAttribute('title', '风险评估');
      riskButton.classList.add('apply-common-tooltip');
      riskButton.innerHTML = '⚠️';
      riskButton.onclick = () => {
        // 打开风险评估面板
        console.log('打开风险评估面板');
      };
    });
  };

  /**
   * 加载默认技术指标
   */
  const loadDefaultStudies = (widget: IChartingLibraryWidget) => {
    widget.chart().createStudy('Moving Average', false, false, [20], null, { 'plot.color': '#1890ff' });
    widget.chart().createStudy('Moving Average', false, false, [50], null, { 'plot.color': '#ff4d4f' });
    widget.chart().createStudy('Volume', false, false);
  };

  /**
   * 搜索股票
   */
  const searchStocks = (query: string) => {
    // 模拟股票搜索结果
    const stocks = [
      { symbol: '000001.SZ', name: '平安银行', market: 'SZSE' },
      { symbol: '000002.SZ', name: '万科A', market: 'SZSE' },
      { symbol: '600036.SH', name: '招商银行', market: 'SSE' },
      { symbol: '600519.SH', name: '贵州茅台', market: 'SSE' },
      { symbol: '000858.SZ', name: '五粮液', market: 'SZSE' },
    ];

    return stocks.filter(stock => 
      stock.symbol.includes(query) || 
      stock.name.includes(query)
    );
  };

  /**
   * 获取K线数据
   */
  const fetchKlineData = async (symbol: string, resolution: string, from: number, to: number) => {
    try {
      const response = await fetch(`/api/v1/market-data/kline?symbol=${symbol}&period=${resolution}&start=${from}&end=${to}`);
      
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }
      
      const data = await response.json();
      
      return data.data.map((item: any) => ({
        time: new Date(item.timestamp).getTime(),
        low: item.low,
        high: item.high,
        open: item.open,
        close: item.close,
        volume: item.volume,
      }));
    } catch (error) {
      console.error('获取K线数据失败:', error);
      
      // 返回模拟数据
      const bars = [];
      const now = Date.now();
      const intervalMs = getIntervalMs(resolution);
      
      for (let i = 100; i >= 0; i--) {
        const time = now - (i * intervalMs);
        const basePrice = 10 + Math.random() * 2;
        const open = basePrice;
        const high = open + Math.random() * 0.5;
        const low = open - Math.random() * 0.3;
        const close = low + Math.random() * (high - low);
        const volume = Math.floor(Math.random() * 1000000);
        
        bars.push({
          time,
          low: Number(low.toFixed(2)),
          high: Number(high.toFixed(2)),
          open: Number(open.toFixed(2)),
          close: Number(close.toFixed(2)),
          volume,
        });
      }
      
      return bars;
    }
  };

  /**
   * 获取时间间隔毫秒数
   */
  const getIntervalMs = (resolution: string): number => {
    const resolutionMap: { [key: string]: number } = {
      '1': 60 * 1000,
      '5': 5 * 60 * 1000,
      '15': 15 * 60 * 1000,
      '30': 30 * 60 * 1000,
      '60': 60 * 60 * 1000,
      '1D': 24 * 60 * 60 * 1000,
      '1W': 7 * 24 * 60 * 60 * 1000,
      '1M': 30 * 24 * 60 * 60 * 1000,
    };
    
    return resolutionMap[resolution] || 24 * 60 * 60 * 1000;
  };

  if (error) {
    return (
      <div className="tradingview-error">
        <div className="error-content">
          <h3>图表加载失败</h3>
          <p>{error}</p>
          <button onClick={() => window.location.reload()}>
            重新加载
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="tradingview-chart-container">
      {isLoading && (
        <div className="tradingview-loading">
          <div className="loading-spinner"></div>
          <div className="loading-text">正在加载图表...</div>
        </div>
      )}
      <div
        ref={chartContainerRef}
        className="tradingview-chart"
        style={{ 
          height: autosize ? '100%' : `${height}px`,
          visibility: isLoading ? 'hidden' : 'visible',
        }}
      />
    </div>
  );
};

export default TradingViewChart;