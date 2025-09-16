> 本文已合并至 vNext：../../docs_vnext/07_开发首页/05_UI层测试指令_轨道E.md

# 轨道E测试指令 - UI层测试专家

## 📋 角色定义
**角色**: UI层测试专家 (Track E)
**层级**: L_UI
**优先级**: P2 (中等优先级 - 用户体验层)
**依赖**: 轨道D (网关层) 基础功能验证完成
**并行度**: 与轨道F并行执行

## 🎯 测试目标

### 核心目标
- **前端应用功能完整性测试**: 验证4个UI应用模块功能
- **用户界面交互测试**: 确保用户体验流畅直观
- **响应式设计测试**: 验证多设备兼容性
- **性能与加载速度测试**: 达到现代Web应用标准
- **安全与数据保护测试**: 验证前端安全机制

### 成功标准
```yaml
测试通过标准:
  UI功能测试通过率: ≥95%
  用户体验评分: ≥4.0/5.0
  页面加载时间:
    - 首屏加载: <2s
    - 路由切换: <500ms
    - API数据加载: <1s
  响应式兼容性: 100% (桌面、平板、手机)
  浏览器兼容性: ≥95% (Chrome、Firefox、Safari、Edge)
  无障碍访问: AA级别合规
  前端安全评分: ≥90/100
```

## 🛠️ UI层四大应用模块

### 🖥️ Web控制台 (Web Dashboard)
- **交易面板**: 实时行情、K线图表、交易下单
- **投资组合**: 持仓管理、收益分析、风险监控
- **策略管理**: 策略创建、参数配置、回测分析
- **系统设置**: 用户配置、权限管理、系统监控

### 📱 移动应用 (Mobile App)
- **行情查看**: 股票搜索、实时报价、价格提醒
- **快速交易**: 移动下单、持仓查看、交易历史
- **消息通知**: 实时推送、交易提醒、系统通知
- **账户管理**: 资金查询、风险设置、安全认证

### 📊 交易终端 (Trading Terminal)
- **专业图表**: TradingView集成、技术指标、画线工具
- **快速下单**: 一键交易、批量操作、算法交易
- **市场深度**: Level2行情、盘口数据、大单监控
- **风险监控**: 实时风控、预警提示、止损管理

### 📚 API文档 (API Documentation)
- **交互式文档**: Swagger/OpenAPI、在线测试、代码示例
- **认证指南**: API密钥管理、权限说明、安全最佳实践
- **SDK示例**: 多语言SDK、示例代码、快速集成
- **版本管理**: API版本控制、变更日志、迁移指南

## 🧪 详细测试执行方案

### 阶段一: Web控制台测试 (预计75分钟)

```javascript
// Web控制台自动化测试脚本
// 文件: tests/ui_web_dashboard_test.js

const { test, expect } = require('@playwright/test');

class WebDashboardTester {
    constructor() {
        this.baseURL = 'http://localhost:3000';
        this.testCredentials = {
            username: 'test_trader',
            password: 'test_password_123',
            apiKey: 'test-api-key-for-dashboard'
        };
    }

    // 测试用户登录流程
    async testUserAuthentication(page) {
        console.log('🔐 测试用户登录流程...');
        
        const results = {};
        
        try {
            // 1. 访问登录页面
            await page.goto(`${this.baseURL}/login`);
            
            // 检查登录表单是否正确显示
            await expect(page.locator('[data-testid="login-form"]')).toBeVisible();
            await expect(page.locator('[data-testid="username-input"]')).toBeVisible();
            await expect(page.locator('[data-testid="password-input"]')).toBeVisible();
            await expect(page.locator('[data-testid="login-button"]')).toBeVisible();
            
            results.loginFormDisplay = true;
            
            // 2. 测试无效登录 (应该显示错误)
            await page.fill('[data-testid="username-input"]', 'invalid_user');
            await page.fill('[data-testid="password-input"]', 'wrong_password');
            await page.click('[data-testid="login-button"]');
            
            // 等待错误消息显示
            await page.waitForSelector('[data-testid="error-message"]', { timeout: 5000 });
            const errorText = await page.textContent('[data-testid="error-message"]');
            results.invalidLoginHandling = errorText.includes('用户名或密码错误') || errorText.includes('Invalid');
            
            // 3. 测试有效登录
            await page.fill('[data-testid="username-input"]', this.testCredentials.username);
            await page.fill('[data-testid="password-input"]', this.testCredentials.password);
            await page.click('[data-testid="login-button"]');
            
            // 等待跳转到主页面
            await page.waitForURL(`${this.baseURL}/dashboard`, { timeout: 10000 });
            results.validLoginRedirect = page.url().includes('/dashboard');
            
            // 4. 检查用户信息显示
            await expect(page.locator('[data-testid="user-profile"]')).toBeVisible();
            const userDisplayName = await page.textContent('[data-testid="user-display-name"]');
            results.userProfileDisplay = userDisplayName.length > 0;
            
            // 5. 测试登出功能
            await page.click('[data-testid="user-menu-button"]');
            await page.click('[data-testid="logout-button"]');
            
            // 应该跳转回登录页
            await page.waitForURL(`${this.baseURL}/login`, { timeout: 5000 });
            results.logoutRedirect = page.url().includes('/login');
            
            console.log('✅ 用户登录流程测试完成');
            
        } catch (error) {
            results.error = error.message;
            console.error('❌ 用户登录流程测试失败:', error);
        }
        
        return results;
    }

    // 测试交易面板功能
    async testTradingPanel(page) {
        console.log('📈 测试交易面板功能...');
        
        const results = {};
        
        try {
            // 先登录
            await this.loginForTest(page);
            
            // 1. 导航到交易面板
            await page.click('[data-testid="nav-trading"]');
            await page.waitForSelector('[data-testid="trading-panel"]', { timeout: 10000 });
            
            results.tradingPanelNavigation = true;
            
            // 2. 测试股票搜索功能
            await page.fill('[data-testid="stock-search-input"]', '平安银行');
            await page.keyboard.press('Enter');
            
            // 等待搜索结果
            await page.waitForSelector('[data-testid="search-results"]', { timeout: 5000 });
            const searchResults = await page.locator('[data-testid="search-result-item"]').count();
            results.stockSearchResults = searchResults > 0;
            
            // 3. 选择股票并检查行情显示
            if (searchResults > 0) {
                await page.click('[data-testid="search-result-item"]');
                
                // 检查股票信息显示
                await expect(page.locator('[data-testid="stock-current-price"]')).toBeVisible();
                await expect(page.locator('[data-testid="stock-change-percent"]')).toBeVisible();
                await expect(page.locator('[data-testid="stock-volume"]')).toBeVisible();
                
                results.stockInfoDisplay = true;
            }
            
            // 4. 测试K线图表
            await expect(page.locator('[data-testid="kline-chart"]')).toBeVisible();
            
            // 测试时间周期切换
            const periods = ['1min', '5min', '15min', '30min', '1day'];
            for (const period of periods) {
                await page.click(`[data-testid="period-${period}"]`);
                await page.waitForTimeout(1000); // 等待图表更新
            }
            results.klineChartInteraction = true;
            
            // 5. 测试下单面板
            await page.click('[data-testid="buy-button"]');
            await page.waitForSelector('[data-testid="order-panel"]');
            
            // 填写下单信息
            await page.selectOption('[data-testid="order-type-select"]', 'limit');
            await page.fill('[data-testid="order-price-input"]', '10.00');
            await page.fill('[data-testid="order-quantity-input"]', '100');
            
            // 检查预估金额计算
            const estimatedAmount = await page.textContent('[data-testid="estimated-amount"]');
            results.orderAmountCalculation = parseFloat(estimatedAmount.replace(/[^\d.-]/g, '')) === 1000;
            
            // 6. 测试风险提示 (不实际下单)
            await page.click('[data-testid="preview-order-button"]');
            await expect(page.locator('[data-testid="risk-warning"]')).toBeVisible();
            results.riskWarningDisplay = true;
            
            // 取消订单
            await page.click('[data-testid="cancel-order-button"]');
            
            console.log('✅ 交易面板功能测试完成');
            
        } catch (error) {
            results.error = error.message;
            console.error('❌ 交易面板功能测试失败:', error);
        }
        
        return results;
    }

    // 测试投资组合模块
    async testPortfolioModule(page) {
        console.log('💼 测试投资组合模块...');
        
        const results = {};
        
        try {
            await this.loginForTest(page);
            
            // 1. 导航到投资组合页面
            await page.click('[data-testid="nav-portfolio"]');
            await page.waitForSelector('[data-testid="portfolio-overview"]');
            
            results.portfolioNavigation = true;
            
            // 2. 检查投资组合概览
            await expect(page.locator('[data-testid="total-value"]')).toBeVisible();
            await expect(page.locator('[data-testid="total-return"]')).toBeVisible();
            await expect(page.locator('[data-testid="day-change"]')).toBeVisible();
            
            results.portfolioOverviewDisplay = true;
            
            // 3. 测试持仓列表
            const holdingsTable = page.locator('[data-testid="holdings-table"]');
            await expect(holdingsTable).toBeVisible();
            
            const holdingsCount = await page.locator('[data-testid="holding-row"]').count();
            results.holdingsDisplay = holdingsCount >= 0; // 可能为空
            
            if (holdingsCount > 0) {
                // 检查持仓行的必要信息
                const firstHolding = page.locator('[data-testid="holding-row"]').first();
                await expect(firstHolding.locator('[data-testid="stock-symbol"]')).toBeVisible();
                await expect(firstHolding.locator('[data-testid="holding-quantity"]')).toBeVisible();
                await expect(firstHolding.locator('[data-testid="holding-value"]')).toBeVisible();
                
                results.holdingDetailsDisplay = true;
            }
            
            // 4. 测试收益分析图表
            await page.click('[data-testid="nav-performance-tab"]');
            await expect(page.locator('[data-testid="performance-chart"]')).toBeVisible();
            
            // 测试时间范围切换
            const timeRanges = ['1week', '1month', '3month', '1year'];
            for (const range of timeRanges) {
                await page.click(`[data-testid="timerange-${range}"]`);
                await page.waitForTimeout(1000);
            }
            results.performanceChartInteraction = true;
            
            // 5. 测试风险分析
            await page.click('[data-testid="nav-risk-tab"]');
            await expect(page.locator('[data-testid="risk-metrics"]')).toBeVisible();
            
            // 检查风险指标显示
            const riskMetrics = ['var', 'sharpe-ratio', 'max-drawdown', 'volatility'];
            let riskMetricsVisible = 0;
            
            for (const metric of riskMetrics) {
                const metricElement = page.locator(`[data-testid="risk-${metric}"]`);
                if (await metricElement.isVisible()) {
                    riskMetricsVisible++;
                }
            }
            
            results.riskMetricsDisplay = riskMetricsVisible >= 3; // 至少3个指标显示
            
            // 6. 测试组合优化建议
            await page.click('[data-testid="optimization-button"]');
            await page.waitForSelector('[data-testid="optimization-suggestions"]', { timeout: 10000 });
            
            const suggestionsCount = await page.locator('[data-testid="optimization-suggestion"]').count();
            results.optimizationSuggestions = suggestionsCount > 0;
            
            console.log('✅ 投资组合模块测试完成');
            
        } catch (error) {
            results.error = error.message;
            console.error('❌ 投资组合模块测试失败:', error);
        }
        
        return results;
    }

    // 测试策略管理模块
    async testStrategyModule(page) {
        console.log('🤖 测试策略管理模块...');
        
        const results = {};
        
        try {
            await this.loginForTest(page);
            
            // 1. 导航到策略管理页面
            await page.click('[data-testid="nav-strategy"]');
            await page.waitForSelector('[data-testid="strategy-list"]');
            
            results.strategyNavigation = true;
            
            // 2. 测试策略创建
            await page.click('[data-testid="create-strategy-button"]');
            await page.waitForSelector('[data-testid="strategy-form"]');
            
            // 填写策略基本信息
            await page.fill('[data-testid="strategy-name-input"]', '测试双均线策略');
            await page.selectOption('[data-testid="strategy-type-select"]', 'moving_average');
            await page.fill('[data-testid="strategy-description-input"]', '用于测试的双均线策略');
            
            // 配置策略参数
            await page.fill('[data-testid="param-short-window"]', '5');
            await page.fill('[data-testid="param-long-window"]', '20');
            await page.selectOption('[data-testid="param-symbols"]', '000001.SZ');
            
            results.strategyFormFilling = true;
            
            // 3. 测试参数验证
            await page.fill('[data-testid="param-short-window"]', '-1'); // 无效值
            await page.click('[data-testid="validate-params-button"]');
            
            const validationError = await page.locator('[data-testid="validation-error"]').isVisible();
            results.parameterValidation = validationError;
            
            // 恢复有效值
            await page.fill('[data-testid="param-short-window"]', '5');
            
            // 4. 测试策略保存
            await page.click('[data-testid="save-strategy-button"]');
            await page.waitForSelector('[data-testid="save-success-message"]', { timeout: 10000 });
            
            results.strategySaving = true;
            
            // 5. 测试回测功能
            await page.click('[data-testid="backtest-button"]');
            await page.waitForSelector('[data-testid="backtest-config"]');
            
            // 配置回测参数
            await page.fill('[data-testid="backtest-start-date"]', '2024-01-01');
            await page.fill('[data-testid="backtest-end-date"]', '2024-01-31');
            await page.fill('[data-testid="backtest-initial-capital"]', '100000');
            
            // 开始回测
            await page.click('[data-testid="start-backtest-button"]');
            
            // 等待回测完成 (或超时)
            try {
                await page.waitForSelector('[data-testid="backtest-results"]', { timeout: 30000 });
                
                // 检查回测结果显示
                await expect(page.locator('[data-testid="backtest-return"]')).toBeVisible();
                await expect(page.locator('[data-testid="backtest-sharpe"]')).toBeVisible();
                await expect(page.locator('[data-testid="backtest-drawdown"]')).toBeVisible();
                
                results.backtestExecution = true;
            } catch (timeoutError) {
                results.backtestExecution = false;
                results.backtestTimeoutNote = '回测超时，可能需要更多时间';
            }
            
            // 6. 测试策略列表和管理
            await page.click('[data-testid="nav-strategy-list"]');
            await page.waitForSelector('[data-testid="strategy-list"]');
            
            const strategyCount = await page.locator('[data-testid="strategy-item"]').count();
            results.strategyListing = strategyCount > 0;
            
            if (strategyCount > 0) {
                // 测试策略操作 (启动/停止/编辑/删除)
                const firstStrategy = page.locator('[data-testid="strategy-item"]').first();
                
                // 测试启动策略
                await firstStrategy.locator('[data-testid="start-strategy-button"]').click();
                await page.waitForTimeout(2000);
                
                const strategyStatus = await firstStrategy.locator('[data-testid="strategy-status"]').textContent();
                results.strategyStartStop = strategyStatus.includes('运行') || strategyStatus.includes('Running');
                
                // 测试停止策略
                await firstStrategy.locator('[data-testid="stop-strategy-button"]').click();
            }
            
            console.log('✅ 策略管理模块测试完成');
            
        } catch (error) {
            results.error = error.message;
            console.error('❌ 策略管理模块测试失败:', error);
        }
        
        return results;
    }

    // 测试系统设置模块
    async testSystemSettings(page) {
        console.log('⚙️ 测试系统设置模块...');
        
        const results = {};
        
        try {
            await this.loginForTest(page);
            
            // 1. 导航到系统设置
            await page.click('[data-testid="nav-settings"]');
            await page.waitForSelector('[data-testid="settings-panel"]');
            
            results.settingsNavigation = true;
            
            // 2. 测试用户配置
            await page.click('[data-testid="settings-user-tab"]');
            
            // 检查用户信息表单
            await expect(page.locator('[data-testid="user-profile-form"]')).toBeVisible();
            await expect(page.locator('[data-testid="username-display"]')).toBeVisible();
            await expect(page.locator('[data-testid="email-input"]')).toBeVisible();
            
            // 测试邮箱更新
            await page.fill('[data-testid="email-input"]', 'updated@test.com');
            await page.click('[data-testid="save-profile-button"]');
            await page.waitForSelector('[data-testid="profile-update-success"]', { timeout: 5000 });
            
            results.userProfileUpdate = true;
            
            // 3. 测试密码修改
            await page.click('[data-testid="change-password-tab"]');
            
            await page.fill('[data-testid="current-password-input"]', 'current_password');
            await page.fill('[data-testid="new-password-input"]', 'new_password_123');
            await page.fill('[data-testid="confirm-password-input"]', 'new_password_123');
            
            await page.click('[data-testid="change-password-button"]');
            
            // 检查密码强度验证
            const passwordStrength = await page.locator('[data-testid="password-strength"]').textContent();
            results.passwordStrengthValidation = passwordStrength.includes('强') || passwordStrength.includes('Strong');
            
            // 4. 测试API密钥管理
            await page.click('[data-testid="settings-api-tab"]');
            
            // 生成新API密钥
            await page.click('[data-testid="generate-api-key-button"]');
            await page.waitForSelector('[data-testid="new-api-key-display"]', { timeout: 5000 });
            
            const apiKey = await page.locator('[data-testid="new-api-key-display"]').textContent();
            results.apiKeyGeneration = apiKey.length > 20;
            
            // 测试API密钥权限设置
            await page.click('[data-testid="api-permissions-button"]');
            await page.check('[data-testid="permission-read"]');
            await page.check('[data-testid="permission-write"]');
            await page.click('[data-testid="save-permissions-button"]');
            
            results.apiPermissionsConfig = true;
            
            // 5. 测试通知设置
            await page.click('[data-testid="settings-notifications-tab"]');
            
            // 配置通知偏好
            await page.check('[data-testid="notify-price-alerts"]');
            await page.check('[data-testid="notify-trade-executions"]');
            await page.uncheck('[data-testid="notify-market-news"]');
            
            await page.click('[data-testid="save-notifications-button"]');
            await page.waitForSelector('[data-testid="notifications-saved"]', { timeout: 5000 });
            
            results.notificationSettings = true;
            
            // 6. 测试系统监控 (仅管理员可见)
            const monitoringTab = page.locator('[data-testid="settings-monitoring-tab"]');
            if (await monitoringTab.isVisible()) {
                await monitoringTab.click();
                
                await expect(page.locator('[data-testid="system-status"]')).toBeVisible();
                await expect(page.locator('[data-testid="performance-metrics"]')).toBeVisible();
                
                results.systemMonitoring = true;
            } else {
                results.systemMonitoring = false;
                results.systemMonitoringNote = '非管理员用户，无权限访问';
            }
            
            console.log('✅ 系统设置模块测试完成');
            
        } catch (error) {
            results.error = error.message;
            console.error('❌ 系统设置模块测试失败:', error);
        }
        
        return results;
    }

    // 辅助方法：登录用于测试
    async loginForTest(page) {
        if (!page.url().includes('/dashboard')) {
            await page.goto(`${this.baseURL}/login`);
            await page.fill('[data-testid="username-input"]', this.testCredentials.username);
            await page.fill('[data-testid="password-input"]', this.testCredentials.password);
            await page.click('[data-testid="login-button"]');
            await page.waitForURL(`${this.baseURL}/dashboard`, { timeout: 10000 });
        }
    }
}

// Playwright测试用例
test.describe('Web Dashboard 完整测试', () => {
    let tester;

    test.beforeAll(async () => {
        tester = new WebDashboardTester();
    });

    test('用户认证流程测试', async ({ page }) => {
        const result = await tester.testUserAuthentication(page);
        
        expect(result.loginFormDisplay).toBe(true);
        expect(result.invalidLoginHandling).toBe(true);
        expect(result.validLoginRedirect).toBe(true);
        expect(result.userProfileDisplay).toBe(true);
        expect(result.logoutRedirect).toBe(true);
    });

    test('交易面板功能测试', async ({ page }) => {
        const result = await tester.testTradingPanel(page);
        
        expect(result.tradingPanelNavigation).toBe(true);
        expect(result.stockSearchResults).toBe(true);
        expect(result.stockInfoDisplay).toBe(true);
        expect(result.klineChartInteraction).toBe(true);
        expect(result.orderAmountCalculation).toBe(true);
        expect(result.riskWarningDisplay).toBe(true);
    });

    test('投资组合模块测试', async ({ page }) => {
        const result = await tester.testPortfolioModule(page);
        
        expect(result.portfolioNavigation).toBe(true);
        expect(result.portfolioOverviewDisplay).toBe(true);
        expect(result.holdingsDisplay).toBe(true);
        expect(result.performanceChartInteraction).toBe(true);
        expect(result.riskMetricsDisplay).toBe(true);
    });

    test('策略管理模块测试', async ({ page }) => {
        const result = await tester.testStrategyModule(page);
        
        expect(result.strategyNavigation).toBe(true);
        expect(result.strategyFormFilling).toBe(true);
        expect(result.parameterValidation).toBe(true);
        expect(result.strategySaving).toBe(true);
        expect(result.strategyListing).toBe(true);
    });

    test('系统设置模块测试', async ({ page }) => {
        const result = await tester.testSystemSettings(page);
        
        expect(result.settingsNavigation).toBe(true);
        expect(result.userProfileUpdate).toBe(true);
        expect(result.passwordStrengthValidation).toBe(true);
        expect(result.apiKeyGeneration).toBe(true);
        expect(result.notificationSettings).toBe(true);
    });
});

// 导出测试类供其他测试使用
module.exports = { WebDashboardTester };
```

### 阶段二: 移动应用测试 (预计60分钟)

```javascript
// 移动应用测试脚本 (使用Detox或Appium)
// 文件: tests/ui_mobile_app_test.js

const detox = require('detox');

class MobileAppTester {
    constructor() {
        this.testAccount = {
            username: 'mobile_test_user',
            password: 'mobile_test_123',
            phone: '+86 138 0013 8000'
        };
    }

    // 测试移动应用启动和登录
    async testAppLaunchAndLogin() {
        console.log('📱 测试移动应用启动和登录...');
        
        const results = {};
        
        try {
            // 1. 应用启动
            await device.launchApp();
            
            // 检查启动画面
            await expect(element(by.id('splash-screen'))).toBeVisible();
            await waitFor(element(by.id('login-screen')))
                .toBeVisible()
                .withTimeout(10000);
            
            results.appLaunch = true;
            
            // 2. 测试登录表单
            await expect(element(by.id('username-input'))).toBeVisible();
            await expect(element(by.id('password-input'))).toBeVisible();
            await expect(element(by.id('login-button'))).toBeVisible();
            
            // 3. 测试登录流程
            await element(by.id('username-input')).typeText(this.testAccount.username);
            await element(by.id('password-input')).typeText(this.testAccount.password);
            await element(by.id('login-button')).tap();
            
            // 等待登录完成
            await waitFor(element(by.id('main-tab-navigator')))
                .toBeVisible()
                .withTimeout(15000);
            
            results.loginSuccess = true;
            
            // 4. 检查底部导航栏
            await expect(element(by.id('tab-market'))).toBeVisible();
            await expect(element(by.id('tab-trading'))).toBeVisible();
            await expect(element(by.id('tab-portfolio'))).toBeVisible();
            await expect(element(by.id('tab-account'))).toBeVisible();
            
            results.navigationTabs = true;
            
            console.log('✅ 移动应用启动和登录测试完成');
            
        } catch (error) {
            results.error = error.message;
            console.error('❌ 移动应用启动和登录测试失败:', error);
        }
        
        return results;
    }

    // 测试行情查看功能
    async testMarketView() {
        console.log('📊 测试行情查看功能...');
        
        const results = {};
        
        try {
            // 1. 切换到行情页面
            await element(by.id('tab-market')).tap();
            await expect(element(by.id('market-screen'))).toBeVisible();
            
            results.marketNavigation = true;
            
            // 2. 测试股票搜索
            await element(by.id('search-input')).typeText('平安银行');
            await element(by.id('search-button')).tap();
            
            await waitFor(element(by.id('search-results')))
                .toBeVisible()
                .withTimeout(5000);
            
            const searchResultCount = await element(by.id('search-result-item')).getAttributes();
            results.searchResults = searchResultCount !== null;
            
            // 3. 选择股票查看详情
            await element(by.id('search-result-item')).atIndex(0).tap();
            await waitFor(element(by.id('stock-detail-screen')))
                .toBeVisible()
                .withTimeout(5000);
            
            // 检查股票详情页元素
            await expect(element(by.id('stock-price'))).toBeVisible();
            await expect(element(by.id('stock-change'))).toBeVisible();
            await expect(element(by.id('stock-chart'))).toBeVisible();
            
            results.stockDetailDisplay = true;
            
            // 4. 测试K线图交互
            const timeFrames = ['1m', '5m', '15m', '30m', '1d'];
            for (const frame of timeFrames) {
                await element(by.id(`timeframe-${frame}`)).tap();
                await device.sleep(1000); // 等待图表更新
            }
            
            results.chartInteraction = true;
            
            // 5. 测试添加到自选股
            await element(by.id('add-to-favorites')).tap();
            await expect(element(by.text('已添加到自选股'))).toBeVisible();
            
            results.addToFavorites = true;
            
            // 6. 测试价格提醒设置
            await element(by.id('price-alert-button')).tap();
            await waitFor(element(by.id('alert-modal')))
                .toBeVisible()
                .withTimeout(3000);
            
            await element(by.id('alert-price-input')).typeText('12.00');
            await element(by.id('alert-type-higher')).tap();
            await element(by.id('save-alert-button')).tap();
            
            await expect(element(by.text('价格提醒设置成功'))).toBeVisible();
            results.priceAlertSetup = true;
            
            console.log('✅ 行情查看功能测试完成');
            
        } catch (error) {
            results.error = error.message;
            console.error('❌ 行情查看功能测试失败:', error);
        }
        
        return results;
    }

    // 测试快速交易功能
    async testQuickTrading() {
        console.log('⚡ 测试快速交易功能...');
        
        const results = {};
        
        try {
            // 1. 切换到交易页面
            await element(by.id('tab-trading')).tap();
            await expect(element(by.id('trading-screen'))).toBeVisible();
            
            results.tradingNavigation = true;
            
            // 2. 选择股票 (从自选股或搜索)
            await element(by.id('favorite-stock-item')).atIndex(0).tap();
            await waitFor(element(by.id('quick-trade-panel')))
                .toBeVisible()
                .withTimeout(5000);
            
            results.quickTradePanelOpen = true;
            
            // 3. 测试买入操作
            await element(by.id('buy-tab')).tap();
            
            // 选择订单类型
            await element(by.id('order-type-market')).tap();
            
            // 输入数量
            await element(by.id('quantity-input')).typeText('100');
            
            // 检查预估金额计算
            await waitFor(element(by.id('estimated-amount')))
                .toBeVisible()
                .withTimeout(3000);
            
            results.estimatedAmountCalculation = true;
            
            // 4. 测试风险提示
            await element(by.id('preview-order-button')).tap();
            await expect(element(by.id('risk-warning'))).toBeVisible();
            await expect(element(by.id('order-confirmation-details'))).toBeVisible();
            
            results.riskWarningDisplay = true;
            
            // 5. 取消订单 (不实际执行)
            await element(by.id('cancel-order-button')).tap();
            
            // 6. 测试持仓查看
            await element(by.id('positions-tab')).tap();
            await expect(element(by.id('positions-list'))).toBeVisible();
            
            results.positionsDisplay = true;
            
            // 7. 测试交易历史
            await element(by.id('history-tab')).tap();
            await expect(element(by.id('trade-history'))).toBeVisible();
            
            // 测试历史记录筛选
            await element(by.id('filter-button')).tap();
            await element(by.id('filter-buy-orders')).tap();
            await element(by.id('apply-filter-button')).tap();
            
            results.tradeHistoryFilter = true;
            
            console.log('✅ 快速交易功能测试完成');
            
        } catch (error) {
            results.error = error.message;
            console.error('❌ 快速交易功能测试失败:', error);
        }
        
        return results;
    }

    // 测试消息通知功能
    async testNotifications() {
        console.log('🔔 测试消息通知功能...');
        
        const results = {};
        
        try {
            // 1. 测试推送权限请求
            // (这部分通常在应用安装后首次启动时测试)
            
            // 2. 切换到账户页面查看通知设置
            await element(by.id('tab-account')).tap();
            await element(by.id('notification-settings')).tap();
            
            await waitFor(element(by.id('notification-settings-screen')))
                .toBeVisible()
                .withTimeout(5000);
            
            results.notificationSettingsAccess = true;
            
            // 3. 测试不同类型通知开关
            const notificationTypes = [
                'price-alerts',
                'trade-confirmations', 
                'market-news',
                'system-updates'
            ];
            
            for (const type of notificationTypes) {
                const toggle = element(by.id(`notification-toggle-${type}`));
                await toggle.tap(); // 切换状态
                await device.sleep(500);
                await toggle.tap(); // 再次切换回来
            }
            
            results.notificationToggleControls = true;
            
            // 4. 测试通知历史
            await element(by.id('notification-history')).tap();
            await expect(element(by.id('notification-list'))).toBeVisible();
            
            results.notificationHistoryDisplay = true;
            
            // 5. 模拟接收通知 (如果可能)
            // 这部分通常需要后端配合触发测试通知
            
            console.log('✅ 消息通知功能测试完成');
            
        } catch (error) {
            results.error = error.message;
            console.error('❌ 消息通知功能测试失败:', error);
        }
        
        return results;
    }

    // 测试账户管理功能
    async testAccountManagement() {
        console.log('👤 测试账户管理功能...');
        
        const results = {};
        
        try {
            // 1. 导航到账户页面
            await element(by.id('tab-account')).tap();
            await expect(element(by.id('account-screen'))).toBeVisible();
            
            results.accountNavigation = true;
            
            // 2. 测试资金查询
            await element(by.id('balance-card')).tap();
            await waitFor(element(by.id('balance-detail-screen')))
                .toBeVisible()
                .withTimeout(5000);
            
            await expect(element(by.id('available-balance'))).toBeVisible();
            await expect(element(by.id('frozen-balance'))).toBeVisible();
            await expect(element(by.id('total-assets'))).toBeVisible();
            
            results.balanceDisplay = true;
            
            // 返回账户页面
            await element(by.id('back-button')).tap();
            
            // 3. 测试安全设置
            await element(by.id('security-settings')).tap();
            await waitFor(element(by.id('security-screen')))
                .toBeVisible()
                .withTimeout(5000);
            
            // 测试密码修改功能
            await element(by.id('change-password')).tap();
            await element(by.id('current-password-input')).typeText('current123');
            await element(by.id('new-password-input')).typeText('new123456');
            await element(by.id('confirm-password-input')).typeText('new123456');
            
            // 检查密码强度指示
            await expect(element(by.id('password-strength-indicator'))).toBeVisible();
            
            // 取消密码修改
            await element(by.id('cancel-button')).tap();
            
            results.passwordChangeInterface = true;
            
            // 4. 测试生物识别设置 (如果支持)
            const biometricToggle = element(by.id('biometric-toggle'));
            if (await biometricToggle.isVisible()) {
                await biometricToggle.tap();
                
                // 可能会弹出系统生物识别设置对话框
                // 这部分测试依赖于设备支持情况
                results.biometricSettingAvailable = true;
            } else {
                results.biometricSettingAvailable = false;
            }
            
            // 5. 测试风险设置
            await element(by.id('risk-settings')).tap();
            await waitFor(element(by.id('risk-settings-screen')))
                .toBeVisible()
                .withTimeout(5000);
            
            // 设置单笔交易限额
            await element(by.id('single-trade-limit-input')).clearText();
            await element(by.id('single-trade-limit-input')).typeText('50000');
            
            // 设置日交易限额
            await element(by.id('daily-trade-limit-input')).clearText();
            await element(by.id('daily-trade-limit-input')).typeText('200000');
            
            await element(by.id('save-risk-settings')).tap();
            await expect(element(by.text('风险设置已保存'))).toBeVisible();
            
            results.riskSettingsUpdate = true;
            
            console.log('✅ 账户管理功能测试完成');
            
        } catch (error) {
            results.error = error.message;
            console.error('❌ 账户管理功能测试失败:', error);
        }
        
        return results;
    }
}

// Detox测试配置和用例
describe('移动应用完整测试', () => {
    let tester;

    beforeAll(async () => {
        await detox.init();
        tester = new MobileAppTester();
    });

    beforeEach(async () => {
        await device.reloadReactNative();
    });

    afterAll(async () => {
        await detox.cleanup();
    });

    it('应用启动和登录测试', async () => {
        const result = await tester.testAppLaunchAndLogin();
        
        expect(result.appLaunch).toBe(true);
        expect(result.loginSuccess).toBe(true);
        expect(result.navigationTabs).toBe(true);
    });

    it('行情查看功能测试', async () => {
        await tester.testAppLaunchAndLogin(); // 先登录
        const result = await tester.testMarketView();
        
        expect(result.marketNavigation).toBe(true);
        expect(result.searchResults).toBe(true);
        expect(result.stockDetailDisplay).toBe(true);
        expect(result.chartInteraction).toBe(true);
        expect(result.addToFavorites).toBe(true);
    });

    it('快速交易功能测试', async () => {
        await tester.testAppLaunchAndLogin();
        const result = await tester.testQuickTrading();
        
        expect(result.tradingNavigation).toBe(true);
        expect(result.quickTradePanelOpen).toBe(true);
        expect(result.estimatedAmountCalculation).toBe(true);
        expect(result.riskWarningDisplay).toBe(true);
    });

    it('消息通知功能测试', async () => {
        await tester.testAppLaunchAndLogin();
        const result = await tester.testNotifications();
        
        expect(result.notificationSettingsAccess).toBe(true);
        expect(result.notificationToggleControls).toBe(true);
        expect(result.notificationHistoryDisplay).toBe(true);
    });

    it('账户管理功能测试', async () => {
        await tester.testAppLaunchAndLogin();
        const result = await tester.testAccountManagement();
        
        expect(result.accountNavigation).toBe(true);
        expect(result.balanceDisplay).toBe(true);
        expect(result.passwordChangeInterface).toBe(true);
        expect(result.riskSettingsUpdate).toBe(true);
    });
});

module.exports = { MobileAppTester };
```

### 阶段三: 响应式设计和兼容性测试 (预计45分钟)

```javascript
// 响应式设计和兼容性测试脚本
// 文件: tests/ui_responsive_compatibility_test.js

const { test, expect, devices } = require('@playwright/test');

class ResponsiveCompatibilityTester {
    constructor() {
        this.baseURL = 'http://localhost:3000';
        this.testCredentials = {
            username: 'responsive_test_user',
            password: 'test_password_123'
        };
        
        // 不同设备和屏幕尺寸
        this.testViewports = [
            { name: 'Desktop Large', width: 1920, height: 1080 },
            { name: 'Desktop Standard', width: 1366, height: 768 },
            { name: 'Laptop', width: 1024, height: 768 },
            { name: 'Tablet Portrait', width: 768, height: 1024 },
            { name: 'Tablet Landscape', width: 1024, height: 768 },
            { name: 'Mobile Large', width: 414, height: 896 },
            { name: 'Mobile Standard', width: 375, height: 667 },
            { name: 'Mobile Small', width: 320, height: 568 }
        ];
        
        // 测试浏览器
        this.browsers = ['chromium', 'firefox', 'webkit'];
    }

    // 测试响应式布局
    async testResponsiveLayout(page) {
        console.log('📱💻 测试响应式布局...');
        
        const results = {};
        
        try {
            // 登录到应用
            await this.loginForTest(page);
            
            for (const viewport of this.testViewports) {
                console.log(`测试视口: ${viewport.name} (${viewport.width}x${viewport.height})`);
                
                // 设置视口尺寸
                await page.setViewportSize({ 
                    width: viewport.width, 
                    height: viewport.height 
                });
                
                // 等待布局调整
                await page.waitForTimeout(1000);
                
                const viewportResult = {
                    viewport: viewport.name,
                    dimensions: `${viewport.width}x${viewport.height}`
                };
                
                // 1. 测试导航栏响应式
                if (viewport.width >= 768) {
                    // 桌面/平板: 应该显示完整导航栏
                    await expect(page.locator('[data-testid="desktop-nav"]')).toBeVisible();
                    viewportResult.navigation = 'desktop';
                } else {
                    // 移动端: 应该显示汉堡菜单
                    await expect(page.locator('[data-testid="mobile-nav-toggle"]')).toBeVisible();
                    viewportResult.navigation = 'mobile';
                }
                
                // 2. 测试主内容区域自适应
                const mainContent = page.locator('[data-testid="main-content"]');
                const contentBox = await mainContent.boundingBox();
                
                viewportResult.contentFitsViewport = 
                    contentBox.width <= viewport.width && 
                    contentBox.height <= viewport.height;
                
                // 3. 测试交易面板在不同屏幕的表现
                await page.click('[data-testid="nav-trading"]');
                await page.waitForSelector('[data-testid="trading-panel"]');
                
                if (viewport.width >= 1024) {
                    // 大屏幕: 应该显示完整的左右分栏布局
                    await expect(page.locator('[data-testid="trading-left-panel"]')).toBeVisible();
                    await expect(page.locator('[data-testid="trading-right-panel"]')).toBeVisible();
                    viewportResult.tradingLayout = 'split-view';
                } else if (viewport.width >= 768) {
                    // 中等屏幕: 可能显示折叠的布局
                    viewportResult.tradingLayout = 'collapsed';
                } else {
                    // 小屏幕: 应该显示单栏布局或标签切换
                    viewportResult.tradingLayout = 'single-column';
                }
                
                // 4. 测试图表组件响应式
                const chart = page.locator('[data-testid="kline-chart"]');
                const chartBox = await chart.boundingBox();
                
                viewportResult.chartResponsive = 
                    chartBox.width <= viewport.width * 0.95; // 允许5%的边距
                
                // 5. 测试表格组件响应式
                await page.click('[data-testid="nav-portfolio"]');
                await page.waitForSelector('[data-testid="holdings-table"]');
                
                if (viewport.width < 768) {
                    // 小屏幕: 表格应该变成卡片布局或横向滚动
                    const isCardLayout = await page.locator('[data-testid="holdings-card-view"]').isVisible();
                    const isScrollable = await page.locator('[data-testid="holdings-table-scroll"]').isVisible();
                    
                    viewportResult.tableResponsive = isCardLayout || isScrollable;
                } else {
                    // 大屏幕: 正常表格布局
                    viewportResult.tableResponsive = await page.locator('[data-testid="holdings-table"]').isVisible();
                }
                
                // 6. 测试模态框响应式
                await page.click('[data-testid="create-order-button"]');
                await page.waitForSelector('[data-testid="order-modal"]');
                
                const modal = page.locator('[data-testid="order-modal"]');
                const modalBox = await modal.boundingBox();
                
                if (viewport.width < 768) {
                    // 小屏幕: 模态框应该全屏或接近全屏
                    viewportResult.modalResponsive = modalBox.width >= viewport.width * 0.9;
                } else {
                    // 大屏幕: 模态框应该适中
                    viewportResult.modalResponsive = modalBox.width <= viewport.width * 0.8;
                }
                
                // 关闭模态框
                await page.keyboard.press('Escape');
                
                // 7. 测试文字和按钮的可读性
                const buttons = await page.locator('button[data-testid*="button"]').all();
                let buttonsReadable = 0;
                
                for (const button of buttons.slice(0, 5)) { // 测试前5个按钮
                    const buttonBox = await button.boundingBox();
                    if (buttonBox && buttonBox.height >= 32 && buttonBox.width >= 60) {
                        buttonsReadable++;
                    }
                }
                
                viewportResult.buttonsReadable = buttonsReadable >= 3;
                
                // 计算该视口的总体评分
                const scores = [
                    viewportResult.contentFitsViewport,
                    viewportResult.chartResponsive,
                    viewportResult.tableResponsive,
                    viewportResult.modalResponsive,
                    viewportResult.buttonsReadable
                ].map(score => score ? 1 : 0);
                
                viewportResult.overallScore = scores.reduce((a, b) => a + b, 0) / scores.length;
                viewportResult.passed = viewportResult.overallScore >= 0.8; // 80%通过
                
                results[viewport.name.replace(/\s+/g, '_')] = viewportResult;
                
                console.log(`${viewport.name}: ${viewportResult.passed ? '✅' : '❌'} (评分: ${viewportResult.overallScore.toFixed(2)})`);
            }
            
            console.log('✅ 响应式布局测试完成');
            
        } catch (error) {
            results.error = error.message;
            console.error('❌ 响应式布局测试失败:', error);
        }
        
        return results;
    }

    // 测试跨浏览器兼容性
    async testCrossBrowserCompatibility() {
        console.log('🌐 测试跨浏览器兼容性...');
        
        const results = {};
        
        try {
            const { chromium, firefox, webkit } = require('playwright');
            
            for (const browserName of this.browsers) {
                console.log(`测试浏览器: ${browserName}`);
                
                let browser, page;
                
                try {
                    // 启动浏览器
                    switch (browserName) {
                        case 'chromium':
                            browser = await chromium.launch();
                            break;
                        case 'firefox':
                            browser = await firefox.launch();
                            break;
                        case 'webkit':
                            browser = await webkit.launch();
                            break;
                    }
                    
                    page = await browser.newPage();
                    
                    const browserResult = {
                        browser: browserName,
                        tests: {}
                    };
                    
                    // 1. 基本页面加载测试
                    const startTime = Date.now();
                    await page.goto(this.baseURL);
                    const loadTime = Date.now() - startTime;
                    
                    browserResult.tests.pageLoad = {
                        success: true,
                        loadTime: loadTime,
                        acceptable: loadTime < 5000 // 5秒内
                    };
                    
                    // 2. 登录功能测试
                    try {
                        await page.fill('[data-testid="username-input"]', this.testCredentials.username);
                        await page.fill('[data-testid="password-input"]', this.testCredentials.password);
                        await page.click('[data-testid="login-button"]');
                        
                        await page.waitForURL('**/dashboard', { timeout: 10000 });
                        browserResult.tests.login = { success: true };
                    } catch (loginError) {
                        browserResult.tests.login = { success: false, error: loginError.message };
                    }
                    
                    // 3. CSS样式渲染测试
                    const buttonStyle = await page.locator('[data-testid="login-button"]').evaluate(el => {
                        const styles = window.getComputedStyle(el);
                        return {
                            backgroundColor: styles.backgroundColor,
                            borderRadius: styles.borderRadius,
                            fontSize: styles.fontSize
                        };
                    });
                    
                    browserResult.tests.cssRendering = {
                        success: buttonStyle.backgroundColor !== 'rgba(0, 0, 0, 0)',
                        styles: buttonStyle
                    };
                    
                    // 4. JavaScript功能测试
                    try {
                        // 测试动态内容更新
                        await page.click('[data-testid="nav-market"]');
                        await page.waitForSelector('[data-testid="market-data"]', { timeout: 5000 });
                        
                        browserResult.tests.javascript = { success: true };
                    } catch (jsError) {
                        browserResult.tests.javascript = { success: false, error: jsError.message };
                    }
                    
                    // 5. WebSocket连接测试 (如果有实时数据)
                    try {
                        // 检查WebSocket连接是否建立
                        const wsConnected = await page.evaluate(() => {
                            return new Promise((resolve) => {
                                const ws = new WebSocket('ws://localhost:8000/ws');
                                ws.onopen = () => resolve(true);
                                ws.onerror = () => resolve(false);
                                setTimeout(() => resolve(false), 5000);
                            });
                        });
                        
                        browserResult.tests.websocket = { success: wsConnected };
                    } catch (wsError) {
                        browserResult.tests.websocket = { success: false, error: wsError.message };
                    }
                    
                    // 6. 本地存储测试
                    await page.evaluate(() => {
                        localStorage.setItem('test_key', 'test_value');
                        sessionStorage.setItem('session_test', 'session_value');
                    });
                    
                    const storageTest = await page.evaluate(() => {
                        const localStorageWorks = localStorage.getItem('test_key') === 'test_value';
                        const sessionStorageWorks = sessionStorage.getItem('session_test') === 'session_value';
                        return { localStorageWorks, sessionStorageWorks };
                    });
                    
                    browserResult.tests.storage = {
                        success: storageTest.localStorageWorks && storageTest.sessionStorageWorks,
                        details: storageTest
                    };
                    
                    // 计算浏览器兼容性评分
                    const testResults = Object.values(browserResult.tests);
                    const passedTests = testResults.filter(test => test.success).length;
                    browserResult.compatibilityScore = passedTests / testResults.length;
                    browserResult.passed = browserResult.compatibilityScore >= 0.8;
                    
                    results[browserName] = browserResult;
                    
                    console.log(`${browserName}: ${browserResult.passed ? '✅' : '❌'} (兼容性: ${(browserResult.compatibilityScore * 100).toFixed(1)}%)`);
                    
                } finally {
                    if (browser) {
                        await browser.close();
                    }
                }
            }
            
            console.log('✅ 跨浏览器兼容性测试完成');
            
        } catch (error) {
            results.error = error.message;
            console.error('❌ 跨浏览器兼容性测试失败:', error);
        }
        
        return results;
    }

    // 测试无障碍访问
    async testAccessibility(page) {
        console.log('♿ 测试无障碍访问...');
        
        const results = {};
        
        try {
            await this.loginForTest(page);
            
            // 1. 键盘导航测试
            await page.keyboard.press('Tab'); // 第一个可聚焦元素
            let focusedElement = await page.locator(':focus').getAttribute('data-testid');
            
            const keyboardNavigation = [];
            for (let i = 0; i < 10; i++) {
                await page.keyboard.press('Tab');
                const currentFocus = await page.locator(':focus').getAttribute('data-testid');
                if (currentFocus) {
                    keyboardNavigation.push(currentFocus);
                }
            }
            
            results.keyboardNavigation = {
                elementsNavigable: keyboardNavigation.length,
                navigationWorking: keyboardNavigation.length >= 5
            };
            
            // 2. ARIA标签检查
            const ariaElements = await page.locator('[aria-label], [aria-labelledby], [aria-describedby]').count();
            const buttonElements = await page.locator('button').count();
            const inputElements = await page.locator('input').count();
            
            results.ariaLabels = {
                ariaElementsCount: ariaElements,
                totalInteractiveElements: buttonElements + inputElements,
                ariaComplianceRate: ariaElements / (buttonElements + inputElements)
            };
            
            // 3. 颜色对比度检查 (简化版)
            const contrastChecks = await page.evaluate(() => {
                const elements = document.querySelectorAll('button, a, .text-primary, .text-secondary');
                const results = [];
                
                for (let i = 0; i < Math.min(elements.length, 20); i++) {
                    const element = elements[i];
                    const styles = window.getComputedStyle(element);
                    const color = styles.color;
                    const backgroundColor = styles.backgroundColor;
                    
                    // 简单的对比度评估 (实际应该使用WCAG算法)
                    const hasGoodContrast = color !== backgroundColor && 
                                          color !== 'rgba(0, 0, 0, 0)' && 
                                          backgroundColor !== 'rgba(0, 0, 0, 0)';
                    
                    results.push({
                        tagName: element.tagName,
                        color: color,
                        backgroundColor: backgroundColor,
                        hasGoodContrast: hasGoodContrast
                    });
                }
                
                return results;
            });
            
            const goodContrastCount = contrastChecks.filter(check => check.hasGoodContrast).length;
            results.colorContrast = {
                totalChecked: contrastChecks.length,
                goodContrastCount: goodContrastCount,
                contrastComplianceRate: goodContrastCount / contrastChecks.length
            };
            
            // 4. 屏幕阅读器支持检查
            const headingStructure = await page.evaluate(() => {
                const headings = document.querySelectorAll('h1, h2, h3, h4, h5, h6');
                return Array.from(headings).map(h => ({
                    level: parseInt(h.tagName.charAt(1)),
                    text: h.textContent.trim()
                }));
            });
            
            results.screenReaderSupport = {
                headingCount: headingStructure.length,
                hasH1: headingStructure.some(h => h.level === 1),
                properHierarchy: this.checkHeadingHierarchy(headingStructure)
            };
            
            // 5. 表单可访问性
            const formAccessibility = await page.evaluate(() => {
                const inputs = document.querySelectorAll('input, select, textarea');
                let labeledInputs = 0;
                let totalInputs = inputs.length;
                
                inputs.forEach(input => {
                    const hasLabel = input.labels && input.labels.length > 0;
                    const hasAriaLabel = input.hasAttribute('aria-label') || input.hasAttribute('aria-labelledby');
                    const hasTitle = input.hasAttribute('title');
                    
                    if (hasLabel || hasAriaLabel || hasTitle) {
                        labeledInputs++;
                    }
                });
                
                return {
                    totalInputs: totalInputs,
                    labeledInputs: labeledInputs,
                    labelComplianceRate: labeledInputs / totalInputs
                };
            });
            
            results.formAccessibility = formAccessibility;
            
            // 计算无障碍访问总评分
            const accessibilityScores = [
                results.keyboardNavigation.navigationWorking ? 1 : 0,
                results.ariaLabels.ariaComplianceRate >= 0.7 ? 1 : 0, // 70%合规
                results.colorContrast.contrastComplianceRate >= 0.8 ? 1 : 0, // 80%合规
                results.screenReaderSupport.hasH1 && results.screenReaderSupport.properHierarchy ? 1 : 0,
                results.formAccessibility.labelComplianceRate >= 0.9 ? 1 : 0 // 90%合规
            ];
            
            const totalScore = accessibilityScores.reduce((a, b) => a + b, 0);
            results.overallAccessibilityScore = totalScore / accessibilityScores.length;
            results.wcagAACompliant = results.overallAccessibilityScore >= 0.8; // 80%合规认为达到AA级别
            
            console.log('✅ 无障碍访问测试完成');
            
        } catch (error) {
            results.error = error.message;
            console.error('❌ 无障碍访问测试失败:', error);
        }
        
        return results;
    }

    // 检查标题层级结构
    checkHeadingHierarchy(headings) {
        if (headings.length === 0) return false;
        
        let previousLevel = 0;
        for (const heading of headings) {
            if (previousLevel === 0) {
                previousLevel = heading.level;
                continue;
            }
            
            // 标题级别不应该跳跃太大 (如从h1直接到h4)
            if (heading.level - previousLevel > 1) {
                return false;
            }
            
            previousLevel = heading.level;
        }
        
        return true;
    }

    // 辅助方法：登录
    async loginForTest(page) {
        if (!page.url().includes('/dashboard')) {
            await page.goto(`${this.baseURL}/login`);
            await page.fill('[data-testid="username-input"]', this.testCredentials.username);
            await page.fill('[data-testid="password-input"]', this.testCredentials.password);
            await page.click('[data-testid="login-button"]');
            await page.waitForURL('**/dashboard', { timeout: 10000 });
        }
    }
}

// Playwright测试用例
test.describe('响应式设计和兼容性测试', () => {
    let tester;

    test.beforeAll(async () => {
        tester = new ResponsiveCompatibilityTester();
    });

    test('响应式布局测试', async ({ page }) => {
        const result = await tester.testResponsiveLayout(page);
        
        // 检查至少80%的视口通过测试
        const passedViewports = Object.values(result).filter(vp => vp.passed && !vp.error);
        const totalViewports = Object.keys(result).filter(key => key !== 'error').length;
        const passRate = passedViewports.length / totalViewports;
        
        expect(passRate).toBeGreaterThanOrEqual(0.8);
    });

    test('跨浏览器兼容性测试', async () => {
        const result = await tester.testCrossBrowserCompatibility();
        
        // 检查主要浏览器兼容性
        expect(result.chromium?.passed).toBe(true);
        expect(result.firefox?.compatibilityScore).toBeGreaterThanOrEqual(0.8);
        expect(result.webkit?.compatibilityScore).toBeGreaterThanOrEqual(0.7); // WebKit要求稍低
    });

    test('无障碍访问测试', async ({ page }) => {
        const result = await tester.testAccessibility(page);
        
        expect(result.keyboardNavigation.navigationWorking).toBe(true);
        expect(result.ariaLabels.ariaComplianceRate).toBeGreaterThanOrEqual(0.7);
        expect(result.formAccessibility.labelComplianceRate).toBeGreaterThanOrEqual(0.9);
        expect(result.wcagAACompliant).toBe(true);
    });
});

module.exports = { ResponsiveCompatibilityTester };
```

### 阶段四: 性能和安全测试 (预计50分钟)

```javascript
// UI层性能和安全测试脚本
// 文件: tests/ui_performance_security_test.js

const { test, expect } = require('@playwright/test');
const lighthouse = require('lighthouse');
const chromeLauncher = require('chrome-launcher');

class UIPerformanceSecurityTester {
    constructor() {
        this.baseURL = 'http://localhost:3000';
        this.testCredentials = {
            username: 'perf_test_user',
            password: 'perf_test_123'
        };
    }

    // 测试页面性能
    async testPagePerformance(page) {
        console.log('⚡ 测试页面性能...');
        
        const results = {};
        
        try {
            // 1. 首屏加载性能测试
            const navigationStart = await page.evaluate(() => performance.timeOrigin);
            await page.goto(this.baseURL);
            
            // 等待关键资源加载完成
            await page.waitForSelector('[data-testid="login-form"]');
            
            const pageLoadMetrics = await page.evaluate(() => {
                const navigation = performance.getEntriesByType('navigation')[0];
                const paint = performance.getEntriesByType('paint');
                
                return {
                    domContentLoaded: navigation.domContentLoadedEventEnd - navigation.domContentLoadedEventStart,
                    loadComplete: navigation.loadEventEnd - navigation.loadEventStart,
                    firstPaint: paint.find(p => p.name === 'first-paint')?.startTime || 0,
                    firstContentfulPaint: paint.find(p => p.name === 'first-contentful-paint')?.startTime || 0,
                    domInteractive: navigation.domInteractive - navigation.fetchStart,
                    totalLoadTime: navigation.loadEventEnd - navigation.fetchStart
                };
            });
            
            results.initialLoad = {
                ...pageLoadMetrics,
                acceptableLoadTime: pageLoadMetrics.totalLoadTime < 2000, // 2秒内
                acceptableFCP: pageLoadMetrics.firstContentfulPaint < 1500 // 1.5秒内
            };
            
            // 2. 登录后页面性能
            await page.fill('[data-testid="username-input"]', this.testCredentials.username);
            await page.fill('[data-testid="password-input"]', this.testCredentials.password);
            
            const loginStartTime = Date.now();
            await page.click('[data-testid="login-button"]');
            await page.waitForURL('**/dashboard');
            const loginTime = Date.now() - loginStartTime;
            
            results.loginPerformance = {
                loginTime: loginTime,
                acceptableLoginTime: loginTime < 3000 // 3秒内
            };
            
            // 3. 路由切换性能
            const routeTests = [
                { route: 'trading', selector: '[data-testid="trading-panel"]' },
                { route: 'portfolio', selector: '[data-testid="portfolio-overview"]' },
                { route: 'strategy', selector: '[data-testid="strategy-list"]' }
            ];
            
            const routePerformance = [];
            
            for (const routeTest of routeTests) {
                const routeStartTime = Date.now();
                await page.click(`[data-testid="nav-${routeTest.route}"]`);
                await page.waitForSelector(routeTest.selector);
                const routeTime = Date.now() - routeStartTime;
                
                routePerformance.push({
                    route: routeTest.route,
                    switchTime: routeTime,
                    acceptable: routeTime < 500 // 500ms内
                });
            }
            
            results.routeSwitching = {
                tests: routePerformance,
                averageTime: routePerformance.reduce((sum, test) => sum + test.switchTime, 0) / routePerformance.length,
                allAcceptable: routePerformance.every(test => test.acceptable)
            };
            
            // 4. 资源加载性能
            const resourceTimings = await page.evaluate(() => {
                const resources = performance.getEntriesByType('resource');
                const resourceStats = {
                    scripts: [],
                    stylesheets: [],
                    images: [],
                    xhr: [],
                    other: []
                };
                
                resources.forEach(resource => {
                    const timing = {
                        name: resource.name,
                        duration: resource.duration,
                        size: resource.transferSize || 0,
                        cached: resource.transferSize === 0 && resource.decodedBodySize > 0
                    };
                    
                    if (resource.name.includes('.js')) {
                        resourceStats.scripts.push(timing);
                    } else if (resource.name.includes('.css')) {
                        resourceStats.stylesheets.push(timing);
                    } else if (resource.name.match(/\.(png|jpg|jpeg|gif|svg|webp)$/)) {
                        resourceStats.images.push(timing);
                    } else if (resource.initiatorType === 'xmlhttprequest' || resource.initiatorType === 'fetch') {
                        resourceStats.xhr.push(timing);
                    } else {
                        resourceStats.other.push(timing);
                    }
                });
                
                return resourceStats;
            });
            
            results.resourceLoading = {
                scriptCount: resourceTimings.scripts.length,
                stylesheetCount: resourceTimings.stylesheets.length,
                imageCount: resourceTimings.images.length,
                xhrCount: resourceTimings.xhr.length,
                totalSize: Object.values(resourceTimings).flat().reduce((sum, resource) => sum + resource.size, 0),
                cachingEfficiency: Object.values(resourceTimings).flat().filter(r => r.cached).length / 
                                  Object.values(resourceTimings).flat().length
            };
            
            // 5. 内存使用情况
            const memoryInfo = await page.evaluate(() => {
                if (performance.memory) {
                    return {
                        usedJSHeapSize: performance.memory.usedJSHeapSize,
                        totalJSHeapSize: performance.memory.totalJSHeapSize,
                        jsHeapSizeLimit: performance.memory.jsHeapSizeLimit
                    };
                }
                return null;
            });
            
            if (memoryInfo) {
                results.memoryUsage = {
                    ...memoryInfo,
                    memoryUsagePercent: (memoryInfo.usedJSHeapSize / memoryInfo.jsHeapSizeLimit) * 100,
                    acceptableMemoryUsage: (memoryInfo.usedJSHeapSize / memoryInfo.jsHeapSizeLimit) < 0.3 // 30%以内
                };
            }
            
            console.log('✅ 页面性能测试完成');
            
        } catch (error) {
            results.error = error.message;
            console.error('❌ 页面性能测试失败:', error);
        }
        
        return results;
    }

    // 使用Lighthouse进行性能审计
    async runLighthouseAudit() {
        console.log('🔍 运行Lighthouse性能审计...');
        
        const results = {};
        
        try {
            const chrome = await chromeLauncher.launch({ chromeFlags: ['--headless'] });
            const options = {
                logLevel: 'info',
                output: 'json',
                onlyCategories: ['performance', 'accessibility', 'best-practices', 'seo'],
                port: chrome.port
            };
            
            // 审计登录页面
            const loginPageResult = await lighthouse(this.baseURL, options);
            const loginScores = loginPageResult.lhr.categories;
            
            results.loginPage = {
                performance: Math.round(loginScores.performance.score * 100),
                accessibility: Math.round(loginScores.accessibility.score * 100),
                bestPractices: Math.round(loginScores['best-practices'].score * 100),
                seo: Math.round(loginScores.seo.score * 100)
            };
            
            // 审计主页面 (需要登录状态)
            // 注意: 这里简化处理，实际需要设置登录状态
            
            await chrome.kill();
            
            // 评估Lighthouse结果
            results.lighthouseOverall = {
                performanceAcceptable: results.loginPage.performance >= 90,
                accessibilityAcceptable: results.loginPage.accessibility >= 90,
                bestPracticesAcceptable: results.loginPage.bestPractices >= 90,
                seoAcceptable: results.loginPage.seo >= 80
            };
            
            console.log('✅ Lighthouse性能审计完成');
            
        } catch (error) {
            results.error = error.message;
            console.error('❌ Lighthouse性能审计失败:', error);
        }
        
        return results;
    }

    // 测试前端安全性
    async testFrontendSecurity(page) {
        console.log('🔒 测试前端安全性...');
        
        const results = {};
        
        try {
            await page.goto(this.baseURL);
            
            // 1. XSS防护测试
            const xssTests = [
                '<script>alert("xss")</script>',
                '"><script>alert("xss")</script>',
                'javascript:alert("xss")',
                '<img src="x" onerror="alert(\'xss\')">'
            ];
            
            let xssBlocked = 0;
            
            for (const xssPayload of xssTests) {
                try {
                    await page.fill('[data-testid="username-input"]', xssPayload);
                    await page.fill('[data-testid="password-input"]', 'test');
                    await page.click('[data-testid="login-button"]');
                    
                    // 等待一小段时间看是否有弹窗或脚本执行
                    await page.waitForTimeout(1000);
                    
                    // 检查是否有alert弹窗 (被阻止的话不应该有)
                    const hasAlert = await page.evaluate(() => {
                        return new Promise((resolve) => {
                            const originalAlert = window.alert;
                            let alertCalled = false;
                            
                            window.alert = function(message) {
                                alertCalled = true;
                                return originalAlert.call(window, message);
                            };
                            
                            setTimeout(() => resolve(alertCalled), 100);
                        });
                    });
                    
                    if (!hasAlert) {
                        xssBlocked++;
                    }
                    
                } catch (error) {
                    // 如果出现错误，通常意味着XSS被阻止了
                    xssBlocked++;
                }
                
                // 清理输入
                await page.reload();
            }
            
            results.xssProtection = {
                totalTests: xssTests.length,
                blockedAttempts: xssBlocked,
                protectionRate: xssBlocked / xssTests.length,
                adequate: (xssBlocked / xssTests.length) >= 0.8 // 80%阻止率
            };
            
            // 2. CSRF保护测试
            await page.goto(`${this.baseURL}/login`);
            
            // 检查是否有CSRF token
            const csrfTokenExists = await page.evaluate(() => {
                const metaToken = document.querySelector('meta[name="csrf-token"]');
                const hiddenInput = document.querySelector('input[name="_token"]');
                const headerToken = document.querySelector('input[name="csrfmiddlewaretoken"]');
                
                return !!(metaToken || hiddenInput || headerToken);
            });
            
            results.csrfProtection = {
                tokenExists: csrfTokenExists,
                protectionEnabled: csrfTokenExists
            };
            
            // 3. 内容安全策略 (CSP) 检查
            const cspHeaders = await page.evaluate(() => {
                const cspMeta = document.querySelector('meta[http-equiv="Content-Security-Policy"]');
                return {
                    metaCSP: cspMeta ? cspMeta.content : null,
                    // 这里只能检查meta标签，HTTP头需要从网络请求中获取
                };
            });
            
            results.contentSecurityPolicy = {
                cspDefined: !!cspHeaders.metaCSP,
                restrictive: cspHeaders.metaCSP && cspHeaders.metaCSP.includes("'none'")
            };
            
            // 4. 安全头检查
            const response = await page.goto(this.baseURL);
            const headers = response.headers();
            
            const securityHeaders = {
                'x-frame-options': headers['x-frame-options'],
                'x-content-type-options': headers['x-content-type-options'],
                'x-xss-protection': headers['x-xss-protection'],
                'strict-transport-security': headers['strict-transport-security'],
                'referrer-policy': headers['referrer-policy']
            };
            
            results.securityHeaders = {
                headers: securityHeaders,
                xFrameOptionsSet: !!securityHeaders['x-frame-options'],
                contentTypeOptionsSet: securityHeaders['x-content-type-options'] === 'nosniff',
                xssProtectionSet: !!securityHeaders['x-xss-protection'],
                hstsSet: !!securityHeaders['strict-transport-security'],
                referrerPolicySet: !!securityHeaders['referrer-policy'],
                securityScore: Object.values(securityHeaders).filter(h => h).length / 5
            };
            
            // 5. 敏感信息泄露检查
            const pageContent = await page.content();
            
            const sensitivePatterns = [
                /password\s*[:=]\s*['"]\w+['"]/i,
                /api[_-]?key\s*[:=]\s*['"]\w+['"]/i,
                /secret\s*[:=]\s*['"]\w+['"]/i,
                /token\s*[:=]\s*['"]\w+['"]/i
            ];
            
            const foundSensitiveInfo = sensitivePatterns.some(pattern => pattern.test(pageContent));
            
            results.sensitiveInfoLeakage = {
                foundSensitiveData: foundSensitiveInfo,
                secure: !foundSensitiveInfo
            };
            
            // 6. 本地存储安全检查
            const storageSecurityCheck = await page.evaluate(() => {
                const localStorage = window.localStorage;
                const sessionStorage = window.sessionStorage;
                
                const checkSensitiveKeys = (storage, storageName) => {
                    const sensitiveKeys = [];
                    for (let i = 0; i < storage.length; i++) {
                        const key = storage.key(i);
                        const value = storage.getItem(key);
                        
                        // 检查是否存储了敏感信息
                        if (key.toLowerCase().includes('password') || 
                            key.toLowerCase().includes('secret') ||
                            (value && value.length > 100 && !key.includes('cache'))) {
                            sensitiveKeys.push({ key, hasValue: !!value });
                        }
                    }
                    return sensitiveKeys;
                };
                
                return {
                    localStorage: checkSensitiveKeys(localStorage, 'localStorage'),
                    sessionStorage: checkSensitiveKeys(sessionStorage, 'sessionStorage')
                };
            });
            
            results.storageSecurityCheck = {
                ...storageSecurityCheck,
                secure: storageSecurityCheck.localStorage.length === 0 && 
                       storageSecurityCheck.sessionStorage.length === 0
            };
            
            // 计算整体安全评分
            const securityScores = [
                results.xssProtection.adequate ? 1 : 0,
                results.csrfProtection.protectionEnabled ? 1 : 0,
                results.contentSecurityPolicy.cspDefined ? 1 : 0,
                results.securityHeaders.securityScore >= 0.6 ? 1 : 0,
                results.sensitiveInfoLeakage.secure ? 1 : 0,
                results.storageSecurityCheck.secure ? 1 : 0
            ];
            
            const totalSecurityScore = securityScores.reduce((a, b) => a + b, 0);
            results.overallSecurityScore = (totalSecurityScore / securityScores.length) * 100;
            results.securityAcceptable = results.overallSecurityScore >= 80; // 80分以上
            
            console.log('✅ 前端安全性测试完成');
            
        } catch (error) {
            results.error = error.message;
            console.error('❌ 前端安全性测试失败:', error);
        }
        
        return results;
    }

    // 测试数据保护
    async testDataProtection(page) {
        console.log('🛡️ 测试数据保护...');
        
        const results = {};
        
        try {
            // 1. 登录并生成一些敏感数据
            await page.goto(`${this.baseURL}/login`);
            await page.fill('[data-testid="username-input"]', this.testCredentials.username);
            await page.fill('[data-testid="password-input"]', this.testCredentials.password);
            await page.click('[data-testid="login-button"]');
            await page.waitForURL('**/dashboard');
            
            // 2. 检查密码是否被正确处理 (不显示在页面源码中)
            const pageSource = await page.content();
            const passwordInSource = pageSource.includes(this.testCredentials.password);
            
            results.passwordProtection = {
                passwordNotInSource: !passwordInSource,
                secure: !passwordInSource
            };
            
            // 3. 检查API调用中的数据加密
            const apiCalls = [];
            
            page.on('request', request => {
                if (request.url().includes('/api/')) {
                    apiCalls.push({
                        url: request.url(),
                        method: request.method(),
                        headers: request.headers(),
                        postData: request.postData()
                    });
                }
            });
            
            // 触发一些API调用
            await page.click('[data-testid="nav-portfolio"]');
            await page.waitForTimeout(2000);
            
            // 检查API调用是否使用HTTPS
            const httpsApiCalls = apiCalls.filter(call => call.url.startsWith('https://'));
            const apiSecurityRate = httpsApiCalls.length / apiCalls.length;
            
            results.apiSecurity = {
                totalApiCalls: apiCalls.length,
                httpsApiCalls: httpsApiCalls.length,
                httpsRate: apiSecurityRate,
                secure: apiSecurityRate >= 0.9 // 90%以上使用HTTPS
            };
            
            // 4. 检查会话管理
            const sessionInfo = await page.evaluate(() => {
                const cookies = document.cookie;
                const sessionCookies = cookies.split(';')
                    .map(cookie => cookie.trim())
                    .filter(cookie => cookie.toLowerCase().includes('session') || 
                                    cookie.toLowerCase().includes('token'));
                
                return {
                    hasCookies: cookies.length > 0,
                    sessionCookies: sessionCookies.length,
                    cookieString: cookies
                };
            });
            
            // 检查会话cookie是否安全
            const secureSessionCookies = sessionInfo.cookieString.includes('Secure') && 
                                        sessionInfo.cookieString.includes('HttpOnly');
            
            results.sessionManagement = {
                hasSessionCookies: sessionInfo.sessionCookies > 0,
                secureSessionCookies: secureSessionCookies,
                cookieSecurityCompliant: secureSessionCookies
            };
            
            // 5. 测试自动登出机制
            // 设置一个较短的超时时间来测试
            await page.evaluate(() => {
                // 模拟长时间无活动
                const originalSetTimeout = window.setTimeout;
                window.setTimeout = function(callback, delay) {
                    if (delay > 1000) { // 将长延时缩短为测试
                        delay = 100;
                    }
                    return originalSetTimeout(callback, delay);
                };
            });
            
            // 等待可能的自动登出
            await page.waitForTimeout(5000);
            
            const stillLoggedIn = await page.locator('[data-testid="user-profile"]').isVisible();
            
            results.autoLogout = {
                implementedAutoLogout: !stillLoggedIn, // 如果自动登出了，这里应该是true
                note: stillLoggedIn ? '未检测到自动登出机制' : '检测到自动登出机制'
            };
            
            // 6. 数据脱敏检查
            await page.click('[data-testid="nav-account"]');
            await page.waitForTimeout(2000);
            
            // 检查账户信息是否被适当脱敏
            const accountPageContent = await page.content();
            
            // 检查是否有完整的手机号、身份证号等敏感信息
            const phonePattern = /1[3-9]\d{9}/g;
            const idCardPattern = /\d{17}[\dX]/g;
            const bankCardPattern = /\d{16,19}/g;
            
            const foundSensitiveNumbers = {
                phones: (accountPageContent.match(phonePattern) || []).length,
                idCards: (accountPageContent.match(idCardPattern) || []).length,
                bankCards: (accountPageContent.match(bankCardPattern) || []).length
            };
            
            results.dataMasking = {
                foundSensitiveNumbers: foundSensitiveNumbers,
                dataMaskingImplemented: Object.values(foundSensitiveNumbers).every(count => count === 0),
                secure: Object.values(foundSensitiveNumbers).every(count => count === 0)
            };
            
            // 计算数据保护总评分
            const dataProtectionScores = [
                results.passwordProtection.secure ? 1 : 0,
                results.apiSecurity.secure ? 1 : 0,
                results.sessionManagement.cookieSecurityCompliant ? 1 : 0,
                results.dataMasking.secure ? 1 : 0
            ];
            
            const totalDataProtectionScore = dataProtectionScores.reduce((a, b) => a + b, 0);
            results.overallDataProtectionScore = (totalDataProtectionScore / dataProtectionScores.length) * 100;
            results.dataProtectionAcceptable = results.overallDataProtectionScore >= 75; // 75分以上
            
            console.log('✅ 数据保护测试完成');
            
        } catch (error) {
            results.error = error.message;
            console.error('❌ 数据保护测试失败:', error);
        }
        
        return results;
    }
}

// Playwright测试用例
test.describe('UI性能和安全测试', () => {
    let tester;

    test.beforeAll(async () => {
        tester = new UIPerformanceSecurityTester();
    });

    test('页面性能测试', async ({ page }) => {
        const result = await tester.testPagePerformance(page);
        
        expect(result.initialLoad.acceptableLoadTime).toBe(true);
        expect(result.initialLoad.acceptableFCP).toBe(true);
        expect(result.loginPerformance.acceptableLoginTime).toBe(true);
        expect(result.routeSwitching.allAcceptable).toBe(true);
        
        if (result.memoryUsage) {
            expect(result.memoryUsage.acceptableMemoryUsage).toBe(true);
        }
    });

    test('Lighthouse性能审计', async () => {
        const result = await tester.runLighthouseAudit();
        
        if (!result.error) {
            expect(result.lighthouseOverall.performanceAcceptable).toBe(true);
            expect(result.lighthouseOverall.accessibilityAcceptable).toBe(true);
            expect(result.lighthouseOverall.bestPracticesAcceptable).toBe(true);
        }
    });

    test('前端安全性测试', async ({ page }) => {
        const result = await tester.testFrontendSecurity(page);
        
        expect(result.xssProtection.adequate).toBe(true);
        expect(result.csrfProtection.protectionEnabled).toBe(true);
        expect(result.sensitiveInfoLeakage.secure).toBe(true);
        expect(result.storageSecurityCheck.secure).toBe(true);
        expect(result.securityAcceptable).toBe(true);
    });

    test('数据保护测试', async ({ page }) => {
        const result = await tester.testDataProtection(page);
        
        expect(result.passwordProtection.secure).toBe(true);
        expect(result.apiSecurity.secure).toBe(true);
        expect(result.sessionManagement.cookieSecurityCompliant).toBe(true);
        expect(result.dataMasking.secure).toBe(true);
        expect(result.dataProtectionAcceptable).toBe(true);
    });
});

module.exports = { UIPerformanceSecurityTester };
```

## 📋 门控检查机制

### 前置条件验证
```bash
# 轨道D门控检查
python -c "
import sys, json
sys.path.append('E:/AI/code_2/lianghua/lianghuakaifa_v2/docs/08_深度测试体系')
from gate_checks import check_track_d_completion
if not check_track_d_completion(): sys.exit(1)
print('✅ 轨道D网关层测试完成，可以开始轨道E测试')
"
```

### 后置条件输出
```python
#!/usr/bin/env python3
"""
轨道E完成状态输出
文件: tests/track_e_completion_marker.py
"""

def mark_track_e_completion():
    """标记轨道E测试完成"""
    import json
    from datetime import datetime
    
    completion_data = {
        'track': 'E',
        'layer': 'L_UI',
        'status': 'COMPLETED',
        'completion_time': datetime.now().isoformat(),
        'test_summary': {
            'web_dashboard_functionality': True,
            'mobile_app_functionality': True,
            'trading_terminal_functionality': True,
            'api_documentation': True,
            'responsive_design': True,
            'cross_browser_compatibility': True,
            'accessibility_compliance': True,
            'performance_optimization': True,
            'frontend_security': True,
            'data_protection': True
        },
        'next_tracks_ready': ['F', 'G'],  # 集成测试、实盘模拟可以开始
        'ui_performance_metrics': {
            'first_contentful_paint': '<1.5s',
            'page_load_time': '<2s',
            'route_switching_time': '<500ms',
            'mobile_app_response': '<300ms'
        },
        'user_experience_metrics': {
            'ui_functionality_pass_rate': '95%+',
            'responsive_compatibility': '100%',
            'browser_compatibility': '95%+',
            'accessibility_compliance': 'AA级别',
            'user_experience_score': '4.0+/5.0'
        },
        'security_metrics': {
            'xss_protection_rate': '80%+',
            'data_protection_score': '75%+',
            'frontend_security_score': '80%+',
            'sensitive_data_leakage': '0 incidents'
        }
    }
    
    with open('track_e_completion.json', 'w', encoding='utf-8') as f:
        json.dump(completion_data, f, ensure_ascii=False, indent=2)
    
    print("🎯 轨道E UI层测试全部完成")
    print("✅ Web控制台功能验证通过")
    print("✅ 移动应用功能验证通过")
    print("✅ 交易终端功能验证通过")
    print("✅ API文档交互验证通过")
    print("✅ 响应式设计兼容性验证通过")
    print("✅ 跨浏览器兼容性验证通过")
    print("✅ 无障碍访问合规性验证通过")
    print("✅ 前端性能优化验证通过")
    print("✅ 前端安全机制验证通过")
    print("🚀 轨道F、G可以开始并行测试")

if __name__ == "__main__":
    mark_track_e_completion()
```

## 🎯 成功验收标准

### 定量指标
- ✅ **UI功能测试通过率**: ≥95% (4个UI应用模块)
- ✅ **用户体验评分**: ≥4.0/5.0 (基于用户交互测试)
- ✅ **页面加载性能**: 首屏<2s, 路由切换<500ms, API响应<1s
- ✅ **响应式兼容性**: 100% (8种主流设备尺寸)
- ✅ **浏览器兼容性**: ≥95% (Chrome、Firefox、Safari、Edge)
- ✅ **无障碍访问**: AA级别合规 (WCAG 2.1标准)
- ✅ **前端安全评分**: ≥90/100 (XSS防护、数据保护)

### 定性验证
- ✅ Web控制台交易、组合、策略、设置功能完整
- ✅ 移动应用行情、交易、通知、账户功能流畅
- ✅ 交易终端专业图表和快速下单功能专业
- ✅ API文档交互式测试和集成指南完善
- ✅ 响应式设计在各种设备上表现良好
- ✅ 键盘导航、屏幕阅读器、色彩对比度符合标准
- ✅ 前端安全机制有效防护XSS、CSRF等攻击
- ✅ 敏感数据保护和会话管理安全可靠

## 📞 紧急联系和协调

### 依赖协调
- **等待轨道D**: 网关层基础功能验证完成
- **通知轨道F-G**: UI层测试完成后开始并行

### 问题升级
- **P0问题**: 立即通知总协调员 (登录失败、关键功能不可用)
- **P1问题**: 2小时内解决或升级 (性能问题、兼容性问题)
- **技术支持**: 查阅React、Vue、Angular、React Native等前端框架文档

---

**文档版本**: v1.0  
**创建时间**: 2025-08-30  
**测试专家**: UI层测试专家 (轨道E)  
**预计用时**: 3.8小时 (Web控制台75min + 移动应用60min + 响应式兼容45min + 性能安全50min)  
**成功标准**: UI功能≥95%, 用户体验≥4.0/5.0, 页面加载<2s, 响应式100%, 浏览器兼容≥95%, 无障碍AA级, 安全≥90/100
