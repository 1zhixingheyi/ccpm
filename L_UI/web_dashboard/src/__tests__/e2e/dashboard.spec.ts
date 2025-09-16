/**
 * Dashboard E2E测试
 * 端到端用户交互测试
 */

import { test, expect, Page } from '@playwright/test'

// 测试前准备
test.beforeEach(async ({ page }) => {
  // 模拟登录状态
  await page.addInitScript(() => {
    window.localStorage.setItem('auth_token', 'test_token_123')
  })
  
  // 访问Dashboard页面
  await page.goto('/dashboard')
  
  // 等待页面加载完成
  await page.waitForLoadState('networkidle')
})

test.describe('Dashboard页面', () => {
  test('应该正确加载和显示主要内容', async ({ page }) => {
    // 检查页面标题
    await expect(page).toHaveTitle(/量化交易系统/)
    
    // 检查导航菜单
    await expect(page.locator('[data-test-id="main-menu"]')).toBeVisible()
    await expect(page.getByText('交易看板')).toBeVisible()
    
    // 检查统计卡片
    await expect(page.getByText('总资产')).toBeVisible()
    await expect(page.getByText('总盈亏')).toBeVisible()
    await expect(page.getByText('今日盈亏')).toBeVisible()
    await expect(page.getByText('可用资金')).toBeVisible()
  })

  test('应该支持标签页切换', async ({ page }) => {
    // 点击持仓标签
    await page.getByText('持仓').click()
    await expect(page.getByText('持仓明细')).toBeVisible()
    
    // 点击策略标签
    await page.getByText('策略').click() 
    await expect(page.getByText('策略信号')).toBeVisible()
    
    // 点击市场分析标签
    await page.getByText('市场分析').click()
    await expect(page.getByText('技术指标')).toBeVisible()
  })

  test('应该显示实时市场数据', async ({ page }) => {
    // 等待市场数据加载
    await page.waitForSelector('[data-test-id="market-widget"]')
    
    // 检查股票代码显示
    await expect(page.getByText(/000001\.SZ|600000\.SH/)).toBeVisible()
    
    // 检查价格显示格式
    await expect(page.locator('text=/¥[0-9]+\.[0-9]{2}/')).toBeVisible()
    
    // 检查涨跌幅显示
    await expect(page.locator('text=/[+-][0-9]+\.[0-9]{2}%/')).toBeVisible()
  })

  test('应该支持自选股管理', async ({ page }) => {
    // 添加自选股
    await page.getByText('添加自选').click()
    await page.fill('[data-test-id="stock-search-input"]', '000002.SZ')
    await page.getByText('万科A').click()
    await page.getByText('确定').click()
    
    // 验证自选股已添加
    await expect(page.getByText('000002.SZ')).toBeVisible()
    await expect(page.getByText('万科A')).toBeVisible()
  })

  test('应该正确显示持仓信息', async ({ page }) => {
    // 切换到持仓标签
    await page.getByText('持仓').click()
    
    // 等待持仓数据加载
    await page.waitForSelector('[data-test-id="positions-table"]')
    
    // 检查表格列标题
    await expect(page.getByText('股票代码')).toBeVisible()
    await expect(page.getByText('持仓数量')).toBeVisible()
    await expect(page.getByText('成本价')).toBeVisible()
    await expect(page.getByText('现价')).toBeVisible()
    await expect(page.getByText('盈亏')).toBeVisible()
  })

  test('应该支持数据刷新', async ({ page }) => {
    // 点击刷新按钮
    await page.getByText('刷新').click()
    
    // 检查loading状态
    await expect(page.locator('.ant-spin')).toBeVisible()
    
    // 等待数据重新加载
    await page.waitForLoadState('networkidle')
    
    // 验证数据已更新
    await expect(page.locator('.ant-spin')).not.toBeVisible()
  })
})

test.describe('响应式设计', () => {
  test('应该在移动端正确显示', async ({ page }) => {
    // 设置移动端视口
    await page.setViewportSize({ width: 375, height: 667 })
    
    await page.goto('/dashboard')
    await page.waitForLoadState('networkidle')
    
    // 检查移动端布局
    await expect(page.locator('[data-test-id="mobile-menu-trigger"]')).toBeVisible()
    
    // 测试移动端菜单
    await page.locator('[data-test-id="mobile-menu-trigger"]').click()
    await expect(page.locator('[data-test-id="main-menu"]')).toBeVisible()
  })

  test('应该在平板端正确显示', async ({ page }) => {
    // 设置平板视口
    await page.setViewportSize({ width: 768, height: 1024 })
    
    await page.goto('/dashboard')
    await page.waitForLoadState('networkidle')
    
    // 检查平板端布局适配
    await expect(page.locator('[data-test-id="main-sider"]')).toBeVisible()
    
    // 检查统计卡片在平板上的显示
    const statsCards = page.locator('[data-test-id="stats-card"]')
    await expect(statsCards).toHaveCount(4)
  })
})

test.describe('实时数据功能', () => {
  test('应该显示WebSocket连接状态', async ({ page }) => {
    await page.goto('/dashboard')
    
    // 检查连接状态指示器
    await expect(page.locator('[data-test-id="ws-status"]')).toBeVisible()
    
    // 检查延迟显示
    await expect(page.locator('text=/延迟.*ms/')).toBeVisible()
  })

  test('应该处理连接断开情况', async ({ page }) => {
    await page.goto('/dashboard')
    
    // 模拟网络断开
    await page.context().setOffline(true)
    
    // 等待连接状态变化
    await page.waitForTimeout(2000)
    
    // 检查断线提示
    await expect(page.getByText(/连接已断开/)).toBeVisible()
    
    // 恢复网络
    await page.context().setOffline(false)
    
    // 检查重连成功
    await expect(page.getByText(/已重新连接/)).toBeVisible()
  })
})

test.describe('性能测试', () => {
  test('应该在合理时间内加载完成', async ({ page }) => {
    const startTime = Date.now()
    
    await page.goto('/dashboard')
    await page.waitForLoadState('networkidle')
    
    const loadTime = Date.now() - startTime
    
    // 页面应该在3秒内加载完成
    expect(loadTime).toBeLessThan(3000)
  })

  test('应该正确处理大量数据', async ({ page }) => {
    await page.goto('/dashboard')
    
    // 模拟大量持仓数据
    await page.evaluate(() => {
      // 这里可以注入大量测试数据
      window.performance.mark('data-load-start')
    })
    
    // 等待数据渲染
    await page.waitForTimeout(1000)
    
    await page.evaluate(() => {
      window.performance.mark('data-load-end')
      window.performance.measure('data-load', 'data-load-start', 'data-load-end')
    })
    
    // 检查性能指标
    const perfEntries = await page.evaluate(() => {
      return window.performance.getEntriesByName('data-load')[0]?.duration
    })
    
    // 数据渲染应该在500ms内完成
    expect(perfEntries).toBeLessThan(500)
  })
})

test.describe('错误处理', () => {
  test('应该正确处理API错误', async ({ page }) => {
    // 模拟API错误
    await page.route('**/api/**', route => {
      route.fulfill({
        status: 500,
        body: JSON.stringify({
          error: { message: '服务器错误' }
        })
      })
    })
    
    await page.goto('/dashboard')
    
    // 检查错误提示
    await expect(page.getByText(/服务器错误/)).toBeVisible()
    
    // 检查重试按钮
    await expect(page.getByText('重试')).toBeVisible()
  })

  test('应该在网络错误时显示适当提示', async ({ page }) => {
    await page.goto('/dashboard')
    
    // 断开网络
    await page.context().setOffline(true)
    
    // 尝试刷新数据
    await page.getByText('刷新').click()
    
    // 检查网络错误提示
    await expect(page.getByText(/网络连接失败/)).toBeVisible()
  })
})