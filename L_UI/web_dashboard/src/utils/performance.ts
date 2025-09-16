/**
 * 性能优化工具
 * 提供性能监控、内存管理、渲染优化等功能
 */

// 性能指标类型
export interface PerformanceMetrics {
  // 页面性能
  fcp: number // First Contentful Paint
  lcp: number // Largest Contentful Paint
  cls: number // Cumulative Layout Shift
  fid: number // First Input Delay
  
  // 内存使用
  usedJSHeapSize: number
  totalJSHeapSize: number
  jsHeapSizeLimit: number
  
  // 网络性能
  networkLatency: number
  resourceLoadTime: number
  
  // 自定义指标
  apiResponseTime: number
  chartRenderTime: number
  componentMountTime: number
}

// 性能监控器
export class PerformanceMonitor {
  private static instance: PerformanceMonitor
  private metrics: Partial<PerformanceMetrics> = {}
  private observers: PerformanceObserver[] = []
  
  static getInstance(): PerformanceMonitor {
    if (!this.instance) {
      this.instance = new PerformanceMonitor()
    }
    return this.instance
  }
  
  private constructor() {
    this.initializeObservers()
    this.startMemoryMonitoring()
  }
  
  private initializeObservers() {
    // Web Vitals 监控
    if ('PerformanceObserver' in window) {
      // LCP 监控
      const lcpObserver = new PerformanceObserver((list) => {
        const entries = list.getEntries()
        const lastEntry = entries[entries.length - 1] as PerformanceEntry
        this.metrics.lcp = lastEntry.startTime
      })
      lcpObserver.observe({ type: 'largest-contentful-paint', buffered: true })
      this.observers.push(lcpObserver)
      
      // FID 监控
      const fidObserver = new PerformanceObserver((list) => {
        const entries = list.getEntries()
        entries.forEach((entry: any) => {
          this.metrics.fid = entry.processingStart - entry.startTime
        })
      })
      fidObserver.observe({ type: 'first-input', buffered: true })
      this.observers.push(fidObserver)
      
      // CLS 监控
      const clsObserver = new PerformanceObserver((list) => {
        let clsValue = 0
        const entries = list.getEntries()
        entries.forEach((entry: any) => {
          if (!entry.hadRecentInput) {
            clsValue += entry.value
          }
        })
        this.metrics.cls = clsValue
      })
      clsObserver.observe({ type: 'layout-shift', buffered: true })
      this.observers.push(clsObserver)
    }
  }
  
  private startMemoryMonitoring() {
    if ('memory' in performance) {
      setInterval(() => {
        const memory = (performance as any).memory
        this.metrics.usedJSHeapSize = memory.usedJSHeapSize
        this.metrics.totalJSHeapSize = memory.totalJSHeapSize
        this.metrics.jsHeapSizeLimit = memory.jsHeapSizeLimit
      }, 5000) // 每5秒检查一次内存使用
    }
  }
  
  // 测量API响应时间
  measureAPICall<T>(apiCall: () => Promise<T>, label: string): Promise<T> {
    const startTime = performance.now()
    
    return apiCall().then(result => {
      const endTime = performance.now()
      const responseTime = endTime - startTime
      
      this.metrics.apiResponseTime = responseTime
      
      if (responseTime > 1000) {
        console.warn(`[Performance] 慢API调用 ${label}: ${responseTime.toFixed(2)}ms`)
      }
      
      return result
    })
  }
  
  // 测量组件渲染时间
  measureComponentRender(componentName: string, renderFn: () => void): void {
    const startTime = performance.now()
    renderFn()
    const endTime = performance.now()
    
    const renderTime = endTime - startTime
    this.metrics.componentMountTime = renderTime
    
    if (renderTime > 16) { // 60fps = 16ms per frame
      console.warn(`[Performance] 慢组件渲染 ${componentName}: ${renderTime.toFixed(2)}ms`)
    }
  }
  
  // 测量图表渲染时间
  measureChartRender(chartType: string, renderFn: () => void): void {
    const startTime = performance.now()
    renderFn()
    const endTime = performance.now()
    
    const renderTime = endTime - startTime
    this.metrics.chartRenderTime = renderTime
    
    if (renderTime > 100) { // 图表渲染阈值100ms
      console.warn(`[Performance] 慢图表渲染 ${chartType}: ${renderTime.toFixed(2)}ms`)
    }
  }
  
  // 获取当前性能指标
  getMetrics(): Partial<PerformanceMetrics> {
    return { ...this.metrics }
  }
  
  // 生成性能报告
  generateReport(): string {
    const metrics = this.getMetrics()
    const memoryUsageMB = metrics.usedJSHeapSize ? 
      (metrics.usedJSHeapSize / 1024 / 1024).toFixed(2) : 'N/A'
    
    return `
性能报告:
- LCP: ${metrics.lcp?.toFixed(2) || 'N/A'}ms
- FID: ${metrics.fid?.toFixed(2) || 'N/A'}ms  
- CLS: ${metrics.cls?.toFixed(3) || 'N/A'}
- 内存使用: ${memoryUsageMB}MB
- API响应时间: ${metrics.apiResponseTime?.toFixed(2) || 'N/A'}ms
- 图表渲染时间: ${metrics.chartRenderTime?.toFixed(2) || 'N/A'}ms
    `.trim()
  }
  
  // 清理监听器
  cleanup(): void {
    this.observers.forEach(observer => observer.disconnect())
    this.observers = []
  }
}

// 防抖函数优化
export function debounce<T extends (...args: any[]) => any>(
  func: T,
  delay: number
): (...args: Parameters<T>) => void {
  let timeoutId: ReturnType<typeof setTimeout>
  
  return function (...args: Parameters<T>) {
    clearTimeout(timeoutId)
    timeoutId = setTimeout(() => func.apply(this, args), delay)
  }
}

// 节流函数优化
export function throttle<T extends (...args: any[]) => any>(
  func: T,
  limit: number
): (...args: Parameters<T>) => void {
  let inThrottle: boolean
  
  return function (...args: Parameters<T>) {
    if (!inThrottle) {
      func.apply(this, args)
      inThrottle = true
      setTimeout(() => inThrottle = false, limit)
    }
  }
}

// 虚拟滚动优化
export function useVirtualList<T>(
  items: T[],
  itemHeight: number,
  containerHeight: number
) {
  const [scrollTop, setScrollTop] = React.useState(0)
  
  const visibleCount = Math.ceil(containerHeight / itemHeight)
  const startIndex = Math.floor(scrollTop / itemHeight)
  const endIndex = Math.min(startIndex + visibleCount + 1, items.length)
  
  const visibleItems = items.slice(startIndex, endIndex).map((item, index) => ({
    item,
    index: startIndex + index,
    top: (startIndex + index) * itemHeight
  }))
  
  const totalHeight = items.length * itemHeight
  
  return {
    visibleItems,
    totalHeight,
    setScrollTop
  }
}

// 内存泄露检测
export class MemoryLeakDetector {
  private static timers: Set<NodeJS.Timeout> = new Set()
  private static listeners: Map<EventTarget, Array<{ event: string; handler: EventListener }>> = new Map()
  
  static addTimer(timer: NodeJS.Timeout): void {
    this.timers.add(timer)
  }
  
  static removeTimer(timer: NodeJS.Timeout): void {
    this.timers.delete(timer)
    clearTimeout(timer)
  }
  
  static addListener(
    target: EventTarget, 
    event: string, 
    handler: EventListener
  ): void {
    if (!this.listeners.has(target)) {
      this.listeners.set(target, [])
    }
    this.listeners.get(target)!.push({ event, handler })
    target.addEventListener(event, handler)
  }
  
  static removeListener(
    target: EventTarget, 
    event: string, 
    handler: EventListener
  ): void {
    const listeners = this.listeners.get(target)
    if (listeners) {
      const index = listeners.findIndex(l => l.event === event && l.handler === handler)
      if (index !== -1) {
        listeners.splice(index, 1)
        target.removeEventListener(event, handler)
      }
    }
  }
  
  static cleanup(): void {
    // 清理定时器
    this.timers.forEach(timer => clearTimeout(timer))
    this.timers.clear()
    
    // 清理事件监听器
    this.listeners.forEach((listeners, target) => {
      listeners.forEach(({ event, handler }) => {
        target.removeEventListener(event, handler)
      })
    })
    this.listeners.clear()
    
    console.log('[MemoryLeakDetector] 内存清理完成')
  }
}

// React性能优化Hooks
export function usePerformanceOptimization() {
  const monitor = React.useMemo(() => PerformanceMonitor.getInstance(), [])
  
  React.useEffect(() => {
    return () => {
      // 组件卸载时清理
      MemoryLeakDetector.cleanup()
    }
  }, [])
  
  const measureRender = React.useCallback((componentName: string, renderFn: () => void) => {
    monitor.measureComponentRender(componentName, renderFn)
  }, [monitor])
  
  const measureAPI = React.useCallback(<T,>(apiCall: () => Promise<T>, label: string) => {
    return monitor.measureAPICall(apiCall, label)
  }, [monitor])
  
  return {
    measureRender,
    measureAPI,
    getMetrics: () => monitor.getMetrics(),
    generateReport: () => monitor.generateReport()
  }
}

// 图片懒加载优化
export function useImageLazyLoading() {
  React.useEffect(() => {
    if ('IntersectionObserver' in window) {
      const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
          if (entry.isIntersecting) {
            const img = entry.target as HTMLImageElement
            if (img.dataset.src) {
              img.src = img.dataset.src
              observer.unobserve(img)
            }
          }
        })
      })
      
      // 观察所有data-src图片
      const lazyImages = document.querySelectorAll('img[data-src]')
      lazyImages.forEach(img => observer.observe(img))
      
      return () => observer.disconnect()
    }
  }, [])
}

// Bundle分析工具
export function analyzeBundleSize() {
  if (import.meta.env.DEV) {
    // 在实际项目中，webpack-bundle-analyzer通常在构建时使用
    // 这里只是一个占位符函数
    console.log('Bundle分析功能：仅在构建时可用')
  }
}

// 全局性能初始化
export function initializePerformanceOptimization() {
  // 预加载关键资源
  if (typeof window !== 'undefined') {
    import('./lazyLoad').then(({ preloadCriticalResources }) => {
      preloadCriticalResources()
    })
  }
  
  // 启动性能监控
  const monitor = PerformanceMonitor.getInstance()
  
  // 页面卸载时清理
  window.addEventListener('beforeunload', () => {
    MemoryLeakDetector.cleanup()
    monitor.cleanup()
  })
  
  // 开发环境性能警告
  if (process.env.NODE_ENV === 'development') {
    setInterval(() => {
      const metrics = monitor.getMetrics()
      if (metrics.usedJSHeapSize && metrics.usedJSHeapSize > 50 * 1024 * 1024) { // 50MB
        console.warn('[Performance] 内存使用过高:', (metrics.usedJSHeapSize / 1024 / 1024).toFixed(2) + 'MB')
      }
    }, 10000) // 每10秒检查一次
  }
  
  console.log('[Performance] 性能优化初始化完成')
}