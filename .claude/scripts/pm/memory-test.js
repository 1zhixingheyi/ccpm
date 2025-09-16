#!/usr/bin/env node

/**
 * 简化版内存测试脚本 - 用于验证概念
 * 不修改原有文件，独立测试内存管理功能
 */

const { execSync } = require('child_process');
const fs = require('fs');
const path = require('path');

class SimpleMemoryTest {
    constructor() {
        this.maxProcesses = 4;   // 较小的限制用于测试
        this.maxMemoryMB = 2048; // 2GB测试限制
    }

    /**
     * 检查系统内存状态
     */
    checkMemoryStatus() {
        try {
            const totalMemGB = require('os').totalmem() / (1024 * 1024 * 1024);
            const freeMemGB = require('os').freemem() / (1024 * 1024 * 1024);
            const usedMemGB = totalMemGB - freeMemGB;

            console.log('📊 系统内存状态:');
            console.log(`  总内存: ${totalMemGB.toFixed(2)} GB`);
            console.log(`  已用内存: ${usedMemGB.toFixed(2)} GB`);
            console.log(`  可用内存: ${freeMemGB.toFixed(2)} GB`);
            console.log(`  使用率: ${((usedMemGB / totalMemGB) * 100).toFixed(1)}%`);

            return {
                total: totalMemGB,
                used: usedMemGB,
                free: freeMemGB,
                usagePercent: (usedMemGB / totalMemGB) * 100
            };
        } catch (error) {
            console.error('❌ 获取内存信息失败:', error.message);
            return null;
        }
    }

    /**
     * 检查Node.js进程
     */
    checkNodeProcesses() {
        try {
            console.log('\n🔍 Node.js 进程检查:');

            if (process.platform === 'win32') {
                const output = execSync('powershell "Get-Process -Name node* | Measure-Object WorkingSet -Sum"',
                    { encoding: 'utf8', timeout: 10000 });

                const lines = output.split('\n');
                let count = 0, totalMemory = 0;

                lines.forEach(line => {
                    if (line.includes('Count')) {
                        const match = line.match(/Count\s*:\s*(\d+)/);
                        if (match) count = parseInt(match[1]);
                    }
                    if (line.includes('Sum')) {
                        const match = line.match(/Sum\s*:\s*(\d+)/);
                        if (match) totalMemory = parseInt(match[1]) / (1024 * 1024); // 转换为MB
                    }
                });

                console.log(`  Node.js 进程数: ${count}`);
                console.log(`  总内存使用: ${totalMemory.toFixed(1)} MB`);
                console.log(`  平均每进程: ${count > 0 ? (totalMemory / count).toFixed(1) : 0} MB`);

                return { count, totalMemory };
            } else {
                // Linux/macOS 简化处理
                const output = execSync('ps aux | grep node | grep -v grep | wc -l', { encoding: 'utf8' });
                const count = parseInt(output.trim());
                console.log(`  Node.js 进程数: ${count}`);
                return { count, totalMemory: 0 };
            }
        } catch (error) {
            console.warn('⚠️  无法获取 Node.js 进程信息:', error.message);
            return { count: 0, totalMemory: 0 };
        }
    }

    /**
     * 评估是否可以安全启动更多进程
     */
    canSafelyStartMore() {
        const memStatus = this.checkMemoryStatus();
        const nodeStatus = this.checkNodeProcesses();

        console.log('\n🛡️  安全性评估:');

        const checks = [];

        // 检查系统内存使用率
        if (memStatus && memStatus.usagePercent < 80) {
            console.log('  ✅ 系统内存使用率正常 (<80%)');
            checks.push(true);
        } else {
            console.log('  ❌ 系统内存使用率过高 (>=80%)');
            checks.push(false);
        }

        // 检查Node.js进程数量
        if (nodeStatus.count < this.maxProcesses) {
            console.log(`  ✅ Node.js 进程数量合理 (<${this.maxProcesses})`);
            checks.push(true);
        } else {
            console.log(`  ❌ Node.js 进程数量过多 (>=${this.maxProcesses})`);
            checks.push(false);
        }

        // 检查Node.js内存使用
        if (nodeStatus.totalMemory < this.maxMemoryMB) {
            console.log(`  ✅ Node.js 总内存使用合理 (<${this.maxMemoryMB}MB)`);
            checks.push(true);
        } else {
            console.log(`  ❌ Node.js 总内存使用过高 (>=${this.maxMemoryMB}MB)`);
            checks.push(false);
        }

        const allGood = checks.every(check => check);

        console.log(`\n📋 评估结果: ${allGood ? '✅ 可以安全启动更多进程' : '❌ 建议等待或清理资源'}`);

        return allGood;
    }

    /**
     * 分析Epic任务
     */
    analyzeEpicTasks(epicName) {
        const epicDir = path.join('.claude', 'epics', epicName);

        console.log(`\n📚 分析 Epic: ${epicName}`);
        console.log('================================');

        if (!fs.existsSync(epicDir)) {
            console.error(`❌ Epic目录不存在: ${epicDir}`);
            return;
        }

        // 查找任务文件
        const taskFiles = fs.readdirSync(epicDir)
            .filter(file => /^\d{3}\.md$/.test(file))
            .sort();

        console.log(`📁 找到 ${taskFiles.length} 个任务文件`);

        let parallelTasks = 0;
        let sequentialTasks = 0;

        taskFiles.forEach(taskFile => {
            const taskPath = path.join(epicDir, taskFile);
            const content = fs.readFileSync(taskPath, 'utf8');

            // 检查是否为并行任务
            const isParallel = content.includes('parallel: true') || content.includes('(parallel)');

            if (isParallel) {
                parallelTasks++;
                console.log(`  🔄 ${taskFile} - 并行任务`);
            } else {
                sequentialTasks++;
                console.log(`  ➡️  ${taskFile} - 顺序任务`);
            }
        });

        console.log(`\n📊 任务统计:`);
        console.log(`  并行任务: ${parallelTasks}`);
        console.log(`  顺序任务: ${sequentialTasks}`);
        console.log(`  总任务数: ${taskFiles.length}`);

        // 内存影响预估
        const estimatedMemoryMB = parallelTasks * 100; // 假设每个并行任务100MB
        console.log(`\n💾 预估内存影响:`);
        console.log(`  并行执行内存需求: ~${estimatedMemoryMB} MB`);

        if (estimatedMemoryMB > this.maxMemoryMB) {
            console.log(`  ⚠️  超出安全限制 (${this.maxMemoryMB}MB)`);
            console.log(`  💡 建议: 分批执行或增加内存限制`);
        } else {
            console.log(`  ✅ 在安全范围内`);
        }

        return {
            total: taskFiles.length,
            parallel: parallelTasks,
            sequential: sequentialTasks,
            estimatedMemoryMB
        };
    }

    /**
     * 生成优化建议
     */
    generateRecommendations() {
        console.log('\n💡 优化建议:');
        console.log('=============');

        const memStatus = this.checkMemoryStatus();
        const nodeStatus = this.checkNodeProcesses();

        if (memStatus && memStatus.usagePercent > 80) {
            console.log('🔴 高优先级建议:');
            console.log('  1. 关闭不必要的应用程序释放内存');
            console.log('  2. 清理浏览器标签页');
            console.log('  3. 重启系统释放内存碎片');
        }

        if (nodeStatus.count > 20) {
            console.log('🟡 中优先级建议:');
            console.log('  1. 检查并关闭不必要的 Node.js 进程');
            console.log('  2. 重启 VSCode 或其他开发工具');
            console.log('  3. 考虑使用进程管理器限制并发数');
        }

        console.log('🟢 常规建议:');
        console.log('  1. 使用内存管理脚本控制并发');
        console.log('  2. 分批执行并行任务');
        console.log('  3. 定期监控系统资源使用');
        console.log('  4. 设置合理的内存限制参数');
    }
}

// CLI 接口
if (require.main === module) {
    const args = process.argv.slice(2);
    const command = args[0];
    const target = args[1];

    const tester = new SimpleMemoryTest();

    console.log('🧪 CCPM 内存测试工具');
    console.log('==================');

    switch (command) {
        case 'status':
            tester.checkMemoryStatus();
            tester.checkNodeProcesses();
            break;

        case 'check':
            tester.canSafelyStartMore();
            break;

        case 'analyze':
            if (!target) {
                console.error('用法: node memory-test.js analyze <epic-name>');
                process.exit(1);
            }
            tester.analyzeEpicTasks(target);
            break;

        case 'full':
            if (!target) {
                console.error('用法: node memory-test.js full <epic-name>');
                process.exit(1);
            }
            tester.checkMemoryStatus();
            tester.checkNodeProcesses();
            tester.canSafelyStartMore();
            tester.analyzeEpicTasks(target);
            tester.generateRecommendations();
            break;

        default:
            console.log('用法:');
            console.log('  node memory-test.js status          - 检查内存状态');
            console.log('  node memory-test.js check           - 安全性评估');
            console.log('  node memory-test.js analyze <epic>  - 分析Epic任务');
            console.log('  node memory-test.js full <epic>     - 完整分析');
            console.log('');
            console.log('示例:');
            console.log('  node memory-test.js full requirements');
    }
}

module.exports = SimpleMemoryTest;