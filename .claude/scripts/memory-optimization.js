#!/usr/bin/env node
/**
 * Node.js内存优化工具
 * 监控和优化Node.js进程内存使用
 */

const os = require('os');
const process = require('process');

class MemoryOptimizer {
    constructor(options = {}) {
        this.maxMemoryMB = options.maxMemoryMB || 512;
        this.checkIntervalMs = options.checkIntervalMs || 30000;
        this.logLevel = options.logLevel || 'info';
        this.warningThreshold = options.warningThreshold || 0.8;
    }

    // 获取内存使用情况
    getMemoryUsage() {
        const usage = process.memoryUsage();
        const totalMemory = os.totalmem();
        const freeMemory = os.freemem();
        const usedMemory = totalMemory - freeMemory;

        return {
            heap: {
                used: Math.round(usage.heapUsed / 1024 / 1024 * 100) / 100,
                total: Math.round(usage.heapTotal / 1024 / 1024 * 100) / 100
            },
            external: Math.round(usage.external / 1024 / 1024 * 100) / 100,
            rss: Math.round(usage.rss / 1024 / 1024 * 100) / 100,
            system: {
                total: Math.round(totalMemory / 1024 / 1024 / 1024 * 100) / 100,
                used: Math.round(usedMemory / 1024 / 1024 / 1024 * 100) / 100,
                free: Math.round(freeMemory / 1024 / 1024 / 1024 * 100) / 100
            }
        };
    }

    // 分析内存使用
    analyzeMemory() {
        const usage = this.getMemoryUsage();
        const heapUsageRatio = usage.heap.used / usage.heap.total;
        const systemUsageRatio = usage.system.used / usage.system.total;

        const analysis = {
            status: 'healthy',
            warnings: [],
            recommendations: []
        };

        // 检查堆内存使用
        if (heapUsageRatio > this.warningThreshold) {
            analysis.status = 'warning';
            analysis.warnings.push(`堆内存使用率高: ${Math.round(heapUsageRatio * 100)}%`);
            analysis.recommendations.push('考虑调用 global.gc() 进行垃圾回收');
            analysis.recommendations.push('检查是否存在内存泄漏');
        }

        // 检查RSS内存
        if (usage.rss > this.maxMemoryMB) {
            analysis.status = 'critical';
            analysis.warnings.push(`RSS内存超过限制: ${usage.rss}MB > ${this.maxMemoryMB}MB`);
            analysis.recommendations.push('减少内存使用或增加内存限制');
        }

        // 检查系统内存
        if (systemUsageRatio > 0.9) {
            analysis.status = 'warning';
            analysis.warnings.push(`系统内存使用率过高: ${Math.round(systemUsageRatio * 100)}%`);
            analysis.recommendations.push('关闭不必要的应用程序');
        }

        return { usage, analysis };
    }

    // 执行内存优化
    optimize() {
        console.log('🔧 执行内存优化...');

        const beforeUsage = this.getMemoryUsage();

        // 强制垃圾回收（如果可用）
        if (global.gc) {
            global.gc();
            console.log('✅ 执行垃圾回收');
        } else {
            console.log('⚠️ 垃圾回收不可用（需要 --expose-gc 标志）');
        }

        // 清理可能的缓存
        if (require.cache) {
            console.log('🗑️ 清理require缓存...');
            // 谨慎清理缓存，只清理特定模块
        }

        const afterUsage = this.getMemoryUsage();
        const heapSaved = beforeUsage.heap.used - afterUsage.heap.used;

        console.log(`📊 优化结果: 节省 ${heapSaved.toFixed(2)}MB 堆内存`);

        return {
            before: beforeUsage,
            after: afterUsage,
            saved: heapSaved
        };
    }

    // 格式化输出
    formatReport(data) {
        const { usage, analysis } = data;

        console.log('\n📊 Node.js 内存使用报告');
        console.log('═'.repeat(50));

        // 状态指示器
        const statusIcon = {
            'healthy': '✅',
            'warning': '⚠️',
            'critical': '🚨'
        }[analysis.status];

        console.log(`状态: ${statusIcon} ${analysis.status.toUpperCase()}`);
        console.log('');

        // 内存详情
        console.log('💾 进程内存使用:');
        console.log(`  堆内存: ${usage.heap.used}MB / ${usage.heap.total}MB (${Math.round(usage.heap.used/usage.heap.total*100)}%)`);
        console.log(`  外部内存: ${usage.external}MB`);
        console.log(`  RSS内存: ${usage.rss}MB`);
        console.log('');

        console.log('🖥️ 系统内存:');
        console.log(`  总内存: ${usage.system.total}GB`);
        console.log(`  已用: ${usage.system.used}GB (${Math.round(usage.system.used/usage.system.total*100)}%)`);
        console.log(`  可用: ${usage.system.free}GB`);
        console.log('');

        // 警告信息
        if (analysis.warnings.length > 0) {
            console.log('⚠️ 警告:');
            analysis.warnings.forEach(warning => {
                console.log(`  • ${warning}`);
            });
            console.log('');
        }

        // 建议
        if (analysis.recommendations.length > 0) {
            console.log('💡 优化建议:');
            analysis.recommendations.forEach(rec => {
                console.log(`  • ${rec}`);
            });
            console.log('');
        }

        console.log('═'.repeat(50));
    }

    // 启动监控
    startMonitoring() {
        console.log(`🚀 启动内存监控 (间隔: ${this.checkIntervalMs/1000}秒)`);
        console.log(`📏 内存限制: ${this.maxMemoryMB}MB`);
        console.log('');

        const monitor = () => {
            const data = this.analyzeMemory();

            if (this.logLevel === 'verbose' || data.analysis.status !== 'healthy') {
                this.formatReport(data);
            } else {
                const usage = data.usage;
                console.log(`📊 ${new Date().toLocaleTimeString()} - 堆: ${usage.heap.used}MB, RSS: ${usage.rss}MB, 状态: ${data.analysis.status}`);
            }

            // 如果状态严重，自动优化
            if (data.analysis.status === 'critical') {
                console.log('🚨 检测到严重内存问题，执行自动优化...');
                this.optimize();
            }
        };

        // 立即执行一次
        monitor();

        // 设置定时器
        return setInterval(monitor, this.checkIntervalMs);
    }

    // 运行单次检查
    runCheck() {
        console.log('🔍 执行内存检查...\n');
        const data = this.analyzeMemory();
        this.formatReport(data);

        return data;
    }
}

// 命令行界面
function main() {
    const args = process.argv.slice(2);
    const command = args[0] || 'check';

    const optimizer = new MemoryOptimizer({
        maxMemoryMB: 512,
        checkIntervalMs: 30000,
        logLevel: 'info'
    });

    switch (command) {
        case 'check':
            optimizer.runCheck();
            break;

        case 'optimize':
            optimizer.optimize();
            break;

        case 'monitor':
            const interval = optimizer.startMonitoring();

            // 优雅关闭
            process.on('SIGINT', () => {
                console.log('\n🛑 停止监控...');
                clearInterval(interval);
                process.exit(0);
            });
            break;

        case 'help':
        case '--help':
            console.log(`
Node.js 内存优化工具

使用方法:
  node memory-optimization.js [command]

命令:
  check      执行单次内存检查 (默认)
  optimize   执行内存优化
  monitor    启动持续监控
  help       显示帮助信息

示例:
  node memory-optimization.js check
  node memory-optimization.js monitor
  node --expose-gc memory-optimization.js optimize

注意: 使用 --expose-gc 标志可以启用垃圾回收功能
            `);
            break;

        default:
            console.log(`❌ 未知命令: ${command}`);
            console.log('使用 "help" 查看可用命令');
            process.exit(1);
    }
}

// 如果直接运行此脚本
if (require.main === module) {
    main();
}

module.exports = MemoryOptimizer;