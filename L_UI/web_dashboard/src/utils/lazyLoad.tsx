/**
 * 懒加载工具
 * 实现组件懒加载和代码分割优化
 */

import React, { Suspense } from 'react'
import { Spin } from 'antd'

// 通用加载组件
export const PageLoading: React.FC = () => (
  <div style={{ 
    display: 'flex', 
    justifyContent: 'center', 
    alignItems: 'center', 
    height: '50vh' 
  }}>
    <Spin size="large" tip="页面加载中..." />
  </div>
)

// 组件加载组件
export const ComponentLoading: React.FC = () => (
  <div style={{ 
    display: 'flex', 
    justifyContent: 'center', 
    alignItems: 'center', 
    height: '200px' 
  }}>
    <Spin tip="组件加载中..." />
  </div>
)

// 懒加载HOC
export function withLazyLoading<P extends object>(
  Component: React.ComponentType<P>,
  fallback: React.ComponentType = PageLoading
) {
  const LazyComponent: React.FC<P> = (props) => (
    <Suspense fallback={<fallback />}>
      <Component {...props} />
    </Suspense>
  )
  
  LazyComponent.displayName = `LazyLoaded(${Component.displayName || Component.name})`
  
  return LazyComponent
}

// 页面懒加载工厂
export function createLazyPage(importFn: () => Promise<{ default: React.ComponentType<any> }>) {
  const LazyComponent = React.lazy(importFn)
  
  return withLazyLoading(LazyComponent, PageLoading)
}

// 组件懒加载工厂
export function createLazyComponent(importFn: () => Promise<{ default: React.ComponentType<any> }>) {
  const LazyComponent = React.lazy(importFn)
  
  return withLazyLoading(LazyComponent, ComponentLoading)
}

// 图表组件懒加载 - 特殊处理ECharts
export function createLazyChart(importFn: () => Promise<{ default: React.ComponentType<any> }>) {
  const ChartLoading: React.FC = () => (
    <div style={{ 
      display: 'flex', 
      justifyContent: 'center', 
      alignItems: 'center', 
      height: '300px',
      background: '#fafafa',
      borderRadius: '6px',
      border: '1px solid #d9d9d9'
    }}>
      <Spin tip="图表加载中..." />
    </div>
  )
  
  const LazyComponent = React.lazy(importFn)
  
  return withLazyLoading(LazyComponent, ChartLoading)
}

// 预加载工具
export class PreloadManager {
  private static preloadedModules = new Set<string>()
  
  static async preload(importFn: () => Promise<any>, key: string): Promise<void> {
    if (this.preloadedModules.has(key)) {
      return
    }
    
    try {
      await importFn()
      this.preloadedModules.add(key)
      console.log(`[Preload] ${key} 预加载完成`)
    } catch (error) {
      console.warn(`[Preload] ${key} 预加载失败:`, error)
    }
  }
  
  static preloadOnIdle(importFn: () => Promise<any>, key: string): void {
    if ('requestIdleCallback' in window) {
      window.requestIdleCallback(() => {
        this.preload(importFn, key)
      })
    } else {
      // 降级到setTimeout
      setTimeout(() => {
        this.preload(importFn, key)
      }, 1000)
    }
  }
  
  static preloadOnInteraction(
    importFn: () => Promise<any>, 
    key: string,
    element: HTMLElement | null,
    event: string = 'mouseenter'
  ): void {
    if (!element) return
    
    const handler = () => {
      this.preload(importFn, key)
      element.removeEventListener(event, handler)
    }
    
    element.addEventListener(event, handler, { once: true })
  }
}

// 资源优先级提示
export function setResourcePriority(href: string, priority: 'high' | 'low') {
  const link = document.createElement('link')
  link.rel = 'preload'
  link.href = href
  link.as = 'script'
  // @ts-ignore - fetchpriority还在实验阶段
  link.fetchPriority = priority
  document.head.appendChild(link)
}

// 关键资源预加载
export function preloadCriticalResources() {
  // 预加载关键页面
  PreloadManager.preloadOnIdle(() => import('../pages/Dashboard'), 'dashboard')
  
  // 预加载核心图表库
  PreloadManager.preloadOnIdle(() => import('echarts'), 'echarts')
  
  // 预加载Ant Design图标
  PreloadManager.preloadOnIdle(() => import('@ant-design/icons'), 'icons')
}

// 路由级别的代码分割
export const routeLazyMap = {
  Dashboard: () => import('../pages/Dashboard'),
  Strategy: () => import('../pages/Strategy'), 
  Portfolio: () => import('../pages/Portfolio'),
  Risk: () => import('../pages/Risk'),
  Settings: () => import('../pages/Settings')
}

// 组件级别的懒加载
export const componentLazyMap = {
  KLineChart: () => import('../components/charts/KLineChart'),
  TechnicalChart: () => import('../components/charts/TechnicalChart'),
  HeatmapChart: () => import('../components/charts/HeatmapChart'),
  MarketWidget: () => import('../components/widgets/MarketWidget'),
  PositionWidget: () => import('../components/widgets/PositionWidget'),
  StrategyWidget: () => import('../components/widgets/StrategyWidget')
}