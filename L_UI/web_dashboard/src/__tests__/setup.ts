/**
 * Jest测试环境配置
 * 配置测试框架和模拟环境
 */

import '@testing-library/jest-dom'
import { configure } from '@testing-library/react'

// 配置Testing Library
configure({ testIdAttribute: 'data-test-id' })

// 模拟WebSocket
global.WebSocket = class MockWebSocket {
  onopen: ((event: Event) => void) | null = null
  onclose: ((event: CloseEvent) => void) | null = null
  onmessage: ((event: MessageEvent) => void) | null = null
  onerror: ((event: Event) => void) | null = null
  
  constructor(url: string) {
    setTimeout(() => {
      if (this.onopen) {
        this.onopen(new Event('open'))
      }
    }, 100)
  }
  
  send(data: string) {
    // 模拟发送
  }
  
  close() {
    setTimeout(() => {
      if (this.onclose) {
        this.onclose(new CloseEvent('close'))
      }
    }, 100)
  }
} as any

// 模拟IntersectionObserver
global.IntersectionObserver = class IntersectionObserver {
  constructor(
    callback: IntersectionObserverCallback,
    options?: IntersectionObserverInit
  ) {}
  
  observe(target: Element): void {}
  unobserve(target: Element): void {}
  disconnect(): void {}
} as any

// 模拟ResizeObserver
global.ResizeObserver = class ResizeObserver {
  constructor(callback: ResizeObserverCallback) {}
  observe(target: Element): void {}
  unobserve(target: Element): void {}
  disconnect(): void {}
} as any

// 模拟ECharts
jest.mock('echarts', () => ({
  init: jest.fn(() => ({
    setOption: jest.fn(),
    resize: jest.fn(),
    dispose: jest.fn(),
    on: jest.fn(),
    off: jest.fn()
  })),
  registerTheme: jest.fn(),
  dispose: jest.fn()
}))

// 模拟Ant Design消息
jest.mock('antd', () => {
  const antd = jest.requireActual('antd')
  return {
    ...antd,
    message: {
      success: jest.fn(),
      error: jest.fn(),
      warning: jest.fn(),
      info: jest.fn()
    }
  }
})

// 模拟环境变量
process.env.REACT_APP_API_BASE_URL = 'http://localhost:8000'

// 控制台警告过滤
const originalConsoleWarn = console.warn
console.warn = (...args) => {
  // 过滤已知的测试警告
  const message = args[0]
  if (
    typeof message === 'string' &&
    (message.includes('Warning: ReactDOM.render') ||
     message.includes('Warning: componentWillMount'))
  ) {
    return
  }
  originalConsoleWarn(...args)
}

// 全局错误处理
window.addEventListener('error', (event) => {
  console.error('测试中捕获到全局错误:', event.error)
})

window.addEventListener('unhandledrejection', (event) => {
  console.error('测试中捕获到未处理的Promise拒绝:', event.reason)
})