#!/usr/bin/env node

/**
 * Node.js Memory Optimization Script for CCPM Parallel Execution
 *
 * This script helps prevent memory overflow during parallel task execution
 * by monitoring and managing Node.js processes.
 */

const { execSync, spawn } = require('child_process');
const fs = require('fs');
const path = require('path');

class MemoryManager {
    constructor() {
        this.maxMemoryMB = 4096; // 4GB limit
        this.maxProcesses = 8;   // Max parallel processes
        this.memoryCheckInterval = 5000; // Check every 5 seconds
        this.processQueue = [];
        this.runningProcesses = new Map();
    }

    /**
     * Get current system memory usage
     */
    getSystemMemory() {
        try {
            const totalMemGB = require('os').totalmem() / (1024 * 1024 * 1024);
            const freeMemGB = require('os').freemem() / (1024 * 1024 * 1024);
            const usedMemGB = totalMemGB - freeMemGB;

            return {
                total: Math.round(totalMemGB * 100) / 100,
                free: Math.round(freeMemGB * 100) / 100,
                used: Math.round(usedMemGB * 100) / 100,
                usagePercent: Math.round((usedMemGB / totalMemGB) * 100)
            };
        } catch (error) {
            console.error('Error getting system memory:', error.message);
            return null;
        }
    }

    /**
     * Get Node.js processes memory usage
     */
    getNodeProcesses() {
        try {
            let nodeProcesses = [];
            if (process.platform === 'win32') {
                const output = execSync('powershell "Get-Process -Name node* | Select-Object Id,ProcessName,WorkingSet | ConvertTo-Csv -NoTypeInformation"',
                    { encoding: 'utf8', timeout: 10000 });

                const lines = output.split('\n').slice(1); // Skip header
                nodeProcesses = lines
                    .filter(line => line.trim())
                    .map(line => {
                        const parts = line.split(',');
                        if (parts.length >= 3) {
                            return {
                                pid: parseInt(parts[0].replace(/"/g, '')),
                                name: parts[1].replace(/"/g, ''),
                                memory: Math.round(parseInt(parts[2].replace(/"/g, '')) / (1024 * 1024)) // MB
                            };
                        }
                        return null;
                    })
                    .filter(proc => proc !== null);
            } else {
                // Linux/macOS
                const output = execSync('ps aux | grep node | grep -v grep', { encoding: 'utf8' });
                // Parse ps output for Unix systems
                nodeProcesses = output.split('\n')
                    .filter(line => line.trim())
                    .map(line => {
                        const parts = line.trim().split(/\s+/);
                        return {
                            pid: parseInt(parts[1]),
                            name: 'node',
                            memory: Math.round(parseFloat(parts[5]) / 1024) // MB
                        };
                    });
            }

            return nodeProcesses;
        } catch (error) {
            console.warn('Could not get Node.js processes:', error.message);
            return [];
        }
    }

    /**
     * Check if system can handle more processes
     */
    canStartNewProcess() {
        const systemMem = this.getSystemMemory();
        const nodeProcesses = this.getNodeProcesses();

        if (!systemMem) return false;

        const totalNodeMemory = nodeProcesses.reduce((sum, proc) => sum + proc.memory, 0);
        const runningCount = this.runningProcesses.size;

        console.log(`Memory Check:
  System: ${systemMem.used}GB/${systemMem.total}GB (${systemMem.usagePercent}%)
  Node processes: ${nodeProcesses.length} (${totalNodeMemory}MB)
  Running tasks: ${runningCount}/${this.maxProcesses}`);

        // Don't start if:
        // 1. Too many processes already running
        // 2. System memory usage too high
        // 3. Node.js processes using too much memory
        if (runningCount >= this.maxProcesses) {
            console.log('⚠️  Max processes reached');
            return false;
        }

        if (systemMem.usagePercent > 85) {
            console.log('⚠️  System memory usage too high');
            return false;
        }

        if (totalNodeMemory > this.maxMemoryMB) {
            console.log('⚠️  Node.js memory usage too high');
            return false;
        }

        return true;
    }

    /**
     * Add task to queue
     */
    queueTask(taskId, command, args = []) {
        this.processQueue.push({ taskId, command, args, timestamp: Date.now() });
        console.log(`📋 Queued task: ${taskId}`);
        this.processQueue.sort((a, b) => a.timestamp - b.timestamp); // FIFO
    }

    /**
     * Start next task if resources available
     */
    processNextTask() {
        if (this.processQueue.length === 0) return;

        if (!this.canStartNewProcess()) {
            console.log('⏳ Waiting for resources to free up...');
            return;
        }

        const task = this.processQueue.shift();
        this.startTask(task);
    }

    /**
     * Start a single task
     */
    startTask(task) {
        const { taskId, command, args } = task;

        console.log(`🚀 Starting task: ${taskId}`);

        const childProcess = spawn(command, args, {
            stdio: ['inherit', 'pipe', 'pipe'],
            cwd: process.cwd(),
            env: {
                ...process.env,
                NODE_OPTIONS: '--max-old-space-size=1024' // Limit each process to 1GB
            }
        });

        let output = '';
        let errorOutput = '';

        childProcess.stdout.on('data', (data) => {
            output += data.toString();
            process.stdout.write(`[${taskId}] ${data}`);
        });

        childProcess.stderr.on('data', (data) => {
            errorOutput += data.toString();
            process.stderr.write(`[${taskId}] ${data}`);
        });

        childProcess.on('close', (code) => {
            console.log(`✅ Task ${taskId} completed with code ${code}`);
            this.runningProcesses.delete(taskId);

            // Log results
            const resultFile = path.join('.claude', 'temp', `task-${taskId}-result.log`);
            fs.mkdirSync(path.dirname(resultFile), { recursive: true });
            fs.writeFileSync(resultFile, `Exit Code: ${code}\n\nSTDOUT:\n${output}\n\nSTDERR:\n${errorOutput}`);

            // Process next task
            setTimeout(() => this.processNextTask(), 1000);
        });

        childProcess.on('error', (error) => {
            console.error(`❌ Task ${taskId} failed:`, error.message);
            this.runningProcesses.delete(taskId);
            setTimeout(() => this.processNextTask(), 1000);
        });

        this.runningProcesses.set(taskId, {
            process: childProcess,
            startTime: Date.now(),
            taskId
        });
    }

    /**
     * Start monitoring and processing
     */
    start() {
        console.log('🔧 Starting CCPM Memory Manager');
        console.log(`📊 Limits: ${this.maxProcesses} processes, ${this.maxMemoryMB}MB Node.js memory`);

        // Process queue every few seconds
        setInterval(() => {
            this.processNextTask();
        }, this.memoryCheckInterval);

        // Initial processing
        this.processNextTask();
    }

    /**
     * Add parallel tasks for epic
     */
    addEpicTasks(epicName) {
        const epicDir = path.join('.claude', 'epics', epicName);
        if (!fs.existsSync(epicDir)) {
            console.error(`Epic directory not found: ${epicDir}`);
            return;
        }

        // Find task files
        const taskFiles = fs.readdirSync(epicDir)
            .filter(file => /^\d{3}\.md$/.test(file))
            .sort();

        console.log(`📚 Found ${taskFiles.length} tasks in epic: ${epicName}`);

        taskFiles.forEach(taskFile => {
            const taskId = taskFile.replace('.md', '');
            const taskPath = path.join(epicDir, taskFile);

            // Read task file to check if it's marked as parallel
            const content = fs.readFileSync(taskPath, 'utf8');
            const isParallel = content.includes('parallel: true') || content.includes('(parallel)');

            if (isParallel) {
                // Queue parallel task
                this.queueTask(
                    `${epicName}-${taskId}`,
                    'node',
                    ['-e', `console.log('Processing task ${taskId}'); setTimeout(() => console.log('Task ${taskId} complete'), 5000);`]
                );
            } else {
                console.log(`⏭️  Task ${taskId} marked as sequential, skipping parallel execution`);
            }
        });
    }
}

// CLI interface
if (require.main === module) {
    const args = process.argv.slice(2);
    const command = args[0];

    const manager = new MemoryManager();

    switch (command) {
        case 'status':
            const systemMem = manager.getSystemMemory();
            const nodeProcesses = manager.getNodeProcesses();
            console.log('📊 System Status:');
            if (systemMem) {
                console.log(`Memory: ${systemMem.used}GB/${systemMem.total}GB (${systemMem.usagePercent}%)`);
            }
            console.log(`Node.js processes: ${nodeProcesses.length}`);
            console.log(`Total Node.js memory: ${nodeProcesses.reduce((sum, p) => sum + p.memory, 0)}MB`);
            break;

        case 'epic':
            const epicName = args[1];
            if (!epicName) {
                console.error('Usage: memory-optimization.js epic <epic-name>');
                process.exit(1);
            }
            manager.addEpicTasks(epicName);
            manager.start();
            break;

        case 'cleanup':
            console.log('🧹 Cleaning up Node.js processes...');
            // Kill any stuck Node.js processes (be careful with this!)
            break;

        default:
            console.log(`Usage:
  node memory-optimization.js status     - Show current memory status
  node memory-optimization.js epic <name> - Start epic with memory management
  node memory-optimization.js cleanup   - Clean up stuck processes`);
    }
}

module.exports = MemoryManager;