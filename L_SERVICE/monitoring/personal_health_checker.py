"""
个人实盘健康检查简化版
===============================

Purpose: 专为个人量化交易实盘设计的轻量级健康检查系统
Author: Claude-03 (监控专家 → 个人健康检查专家)
Created: 2025-08-31
Version: 1.0.0

核心功能:
- 四层存储快速健康检查
- QMT连接状态检查
- 关键业务服务状态检查  
- 系统资源监控
- 网络连接检查
- 简化版报告生成

设计特色:
- 轻量级设计，适合个人使用
- 5秒内完成全部检查
- 异常自动重试机制
- 健康状态缓存
- 简洁的状态报告
"""

import asyncio
import logging
import time
import psutil
import socket
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple, Callable
from dataclasses import dataclass, field
from enum import Enum
import aioredis
import aiomysql
import aiohttp

logger = logging.getLogger(__name__)

class ComponentStatus(Enum):
    """组件状态"""
    HEALTHY = "healthy"         # 健康
    DEGRADED = "degraded"       # 降级
    UNHEALTHY = "unhealthy"     # 不健康
    UNKNOWN = "unknown"         # 未知

@dataclass
class HealthCheckItem:
    """健康检查项"""
    component: str              # 组件名称
    status: ComponentStatus     # 状态
    response_time: float        # 响应时间(毫秒)
    message: str = ""          # 状态消息
    last_check: datetime = field(default_factory=datetime.now)
    error: Optional[str] = None # 错误信息

@dataclass 
class SystemHealthReport:
    """系统健康报告"""
    overall_status: ComponentStatus
    check_items: List[HealthCheckItem] = field(default_factory=list)
    check_duration: float = 0.0         # 总检查时间
    healthy_components: int = 0
    total_components: int = 0
    system_load: Dict[str, float] = field(default_factory=dict)
    generated_at: datetime = field(default_factory=datetime.now)

class PersonalHealthChecker:
    """个人健康检查器"""
    
    def __init__(self):
        # 检查配置
        self.check_timeout = 3.0  # 单项检查超时时间
        self.total_timeout = 10.0  # 总检查超时时间
        self.retry_count = 2       # 重试次数
        
        # 缓存配置
        self.cache_duration = 30   # 缓存有效期(秒)
        self.last_report: Optional[SystemHealthReport] = None
        self.last_check_time: Optional[datetime] = None
        
        # 检查项配置
        self.check_items = {
            "redis": self._check_redis,
            "mysql": self._check_mysql, 
            "clickhouse": self._check_clickhouse,
            "minio": self._check_minio,
            "qmt_connection": self._check_qmt_connection,
            "system_resources": self._check_system_resources,
            "network": self._check_network
        }
        
        # 数据库连接配置
        self.db_configs = {
            "redis": {"host": "localhost", "port": 6379, "db": 0},
            "mysql": {"host": "localhost", "port": 3306, "user": "root", "password": "860721", "db": "lianghua_mysql"},
            "clickhouse": {"host": "localhost", "port": 8123},
            "minio": {"host": "localhost", "port": 9001}
        }
    
    async def quick_health_check(self, use_cache: bool = True) -> SystemHealthReport:
        """快速健康检查"""
        try:
            # 检查缓存
            if use_cache and self._is_cache_valid():
                logger.debug("使用缓存的健康检查结果")
                return self.last_report
            
            start_time = time.time()
            logger.info("开始快速健康检查...")
            
            # 并发执行所有检查
            check_tasks = []
            for component, check_func in self.check_items.items():
                task = asyncio.create_task(self._safe_check(component, check_func))
                check_tasks.append(task)
            
            # 等待所有检查完成或超时
            try:
                check_results = await asyncio.wait_for(
                    asyncio.gather(*check_tasks, return_exceptions=True),
                    timeout=self.total_timeout
                )
            except asyncio.TimeoutError:
                logger.warning("健康检查超时")
                check_results = [HealthCheckItem(
                    component="timeout",
                    status=ComponentStatus.UNKNOWN,
                    response_time=self.total_timeout * 1000,
                    message="健康检查超时"
                )]
            
            # 处理检查结果
            valid_results = []
            for result in check_results:
                if isinstance(result, HealthCheckItem):
                    valid_results.append(result)
                elif isinstance(result, Exception):
                    logger.error(f"健康检查任务异常: {result}")
            
            # 生成报告
            report = self._generate_health_report(valid_results, time.time() - start_time)
            
            # 更新缓存
            self.last_report = report
            self.last_check_time = datetime.now()
            
            logger.info(f"健康检查完成，耗时 {report.check_duration:.2f}秒")
            return report
            
        except Exception as e:
            logger.error(f"健康检查失败: {e}")
            return SystemHealthReport(
                overall_status=ComponentStatus.UNKNOWN,
                check_items=[HealthCheckItem(
                    component="error",
                    status=ComponentStatus.UNHEALTHY,
                    response_time=0,
                    message=f"健康检查异常: {str(e)}"
                )],
                generated_at=datetime.now()
            )
    
    async def _safe_check(self, component: str, check_func: Callable) -> HealthCheckItem:
        """安全执行单项检查"""
        start_time = time.time()
        
        for attempt in range(self.retry_count + 1):
            try:
                result = await asyncio.wait_for(check_func(), timeout=self.check_timeout)
                result.response_time = (time.time() - start_time) * 1000  # 转换为毫秒
                return result
                
            except asyncio.TimeoutError:
                if attempt < self.retry_count:
                    await asyncio.sleep(0.5)  # 重试前短暂等待
                    continue
                else:
                    return HealthCheckItem(
                        component=component,
                        status=ComponentStatus.UNHEALTHY,
                        response_time=(time.time() - start_time) * 1000,
                        message="检查超时",
                        error="Timeout"
                    )
            except Exception as e:
                if attempt < self.retry_count:
                    await asyncio.sleep(0.5)
                    continue
                else:
                    return HealthCheckItem(
                        component=component,
                        status=ComponentStatus.UNHEALTHY,
                        response_time=(time.time() - start_time) * 1000,
                        message=f"检查失败: {str(e)}",
                        error=str(e)
                    )
    
    async def _check_redis(self) -> HealthCheckItem:
        """检查Redis连接"""
        try:
            config = self.db_configs["redis"]
            redis = aioredis.from_url(f"redis://{config['host']}:{config['port']}/{config['db']}")
            
            # 执行ping命令
            pong = await redis.ping()
            await redis.close()
            
            if pong:
                return HealthCheckItem(
                    component="redis",
                    status=ComponentStatus.HEALTHY,
                    response_time=0,
                    message="Redis连接正常"
                )
            else:
                return HealthCheckItem(
                    component="redis",
                    status=ComponentStatus.UNHEALTHY,
                    response_time=0,
                    message="Redis ping失败"
                )
                
        except Exception as e:
            return HealthCheckItem(
                component="redis",
                status=ComponentStatus.UNHEALTHY,
                response_time=0,
                message="Redis连接失败",
                error=str(e)
            )
    
    async def _check_mysql(self) -> HealthCheckItem:
        """检查MySQL连接"""
        try:
            config = self.db_configs["mysql"]
            
            conn = await aiomysql.connect(
                host=config['host'],
                port=config['port'],
                user=config['user'],
                password=config['password'],
                db=config['db'],
                connect_timeout=self.check_timeout
            )
            
            # 执行简单查询
            async with conn.cursor() as cursor:
                await cursor.execute("SELECT 1")
                result = await cursor.fetchone()
            
            await conn.ensure_closed()
            
            if result and result[0] == 1:
                return HealthCheckItem(
                    component="mysql",
                    status=ComponentStatus.HEALTHY,
                    response_time=0,
                    message="MySQL连接正常"
                )
            else:
                return HealthCheckItem(
                    component="mysql",
                    status=ComponentStatus.DEGRADED,
                    response_time=0,
                    message="MySQL查询异常"
                )
                
        except Exception as e:
            return HealthCheckItem(
                component="mysql",
                status=ComponentStatus.UNHEALTHY,
                response_time=0,
                message="MySQL连接失败",
                error=str(e)
            )
    
    async def _check_clickhouse(self) -> HealthCheckItem:
        """检查ClickHouse连接"""
        try:
            config = self.db_configs["clickhouse"]
            url = f"http://{config['host']}:{config['port']}/ping"
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=self.check_timeout)) as response:
                    if response.status == 200:
                        text = await response.text()
                        if "Ok." in text:
                            return HealthCheckItem(
                                component="clickhouse",
                                status=ComponentStatus.HEALTHY,
                                response_time=0,
                                message="ClickHouse连接正常"
                            )
            
            return HealthCheckItem(
                component="clickhouse",
                status=ComponentStatus.UNHEALTHY,
                response_time=0,
                message="ClickHouse ping失败"
            )
            
        except Exception as e:
            return HealthCheckItem(
                component="clickhouse",
                status=ComponentStatus.UNHEALTHY,
                response_time=0,
                message="ClickHouse连接失败",
                error=str(e)
            )
    
    async def _check_minio(self) -> HealthCheckItem:
        """检查MinIO连接"""
        try:
            config = self.db_configs["minio"]
            url = f"http://{config['host']}:{config['port']}/minio/health/live"
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=self.check_timeout)) as response:
                    if response.status == 200:
                        return HealthCheckItem(
                            component="minio",
                            status=ComponentStatus.HEALTHY,
                            response_time=0,
                            message="MinIO连接正常"
                        )
                    else:
                        return HealthCheckItem(
                            component="minio",
                            status=ComponentStatus.DEGRADED,
                            response_time=0,
                            message=f"MinIO响应异常: {response.status}"
                        )
            
        except Exception as e:
            return HealthCheckItem(
                component="minio",
                status=ComponentStatus.UNHEALTHY,
                response_time=0,
                message="MinIO连接失败",
                error=str(e)
            )
    
    async def _check_qmt_connection(self) -> HealthCheckItem:
        """检查QMT连接状态"""
        try:
            # 这里应该实际检查QMT连接状态
            # 可能通过文件锁、进程检查、端口检查等方式
            
            # 模拟QMT检查
            qmt_running = await self._check_qmt_process()
            
            if qmt_running:
                return HealthCheckItem(
                    component="qmt_connection",
                    status=ComponentStatus.HEALTHY,
                    response_time=0,
                    message="QMT连接正常"
                )
            else:
                return HealthCheckItem(
                    component="qmt_connection",
                    status=ComponentStatus.UNHEALTHY,
                    response_time=0,
                    message="QMT未连接或进程未运行"
                )
                
        except Exception as e:
            return HealthCheckItem(
                component="qmt_connection",
                status=ComponentStatus.UNKNOWN,
                response_time=0,
                message="QMT状态检查失败",
                error=str(e)
            )
    
    async def _check_qmt_process(self) -> bool:
        """检查QMT进程状态"""
        try:
            # 检查常见的QMT进程名
            qmt_process_names = ["qmt.exe", "迅投QMT交易端.exe", "ths.exe"]
            
            for proc in psutil.process_iter(['pid', 'name']):
                if any(qmt_name.lower() in proc.info['name'].lower() 
                      for qmt_name in qmt_process_names):
                    return True
            
            return False
            
        except Exception as e:
            logger.error(f"检查QMT进程失败: {e}")
            return False
    
    async def _check_system_resources(self) -> HealthCheckItem:
        """检查系统资源状态"""
        try:
            # CPU使用率
            cpu_percent = psutil.cpu_percent(interval=0.1)
            
            # 内存使用率
            memory = psutil.virtual_memory()
            memory_percent = memory.percent
            
            # 磁盘使用率
            disk = psutil.disk_usage('/')
            disk_percent = disk.percent
            
            # 判断系统状态
            if cpu_percent > 90 or memory_percent > 90 or disk_percent > 95:
                status = ComponentStatus.UNHEALTHY
                message = f"系统资源紧张 (CPU:{cpu_percent:.1f}% MEM:{memory_percent:.1f}% DISK:{disk_percent:.1f}%)"
            elif cpu_percent > 70 or memory_percent > 80 or disk_percent > 90:
                status = ComponentStatus.DEGRADED
                message = f"系统资源使用较高 (CPU:{cpu_percent:.1f}% MEM:{memory_percent:.1f}% DISK:{disk_percent:.1f}%)"
            else:
                status = ComponentStatus.HEALTHY
                message = f"系统资源正常 (CPU:{cpu_percent:.1f}% MEM:{memory_percent:.1f}% DISK:{disk_percent:.1f}%)"
            
            return HealthCheckItem(
                component="system_resources",
                status=status,
                response_time=0,
                message=message
            )
            
        except Exception as e:
            return HealthCheckItem(
                component="system_resources",
                status=ComponentStatus.UNKNOWN,
                response_time=0,
                message="系统资源检查失败",
                error=str(e)
            )
    
    async def _check_network(self) -> HealthCheckItem:
        """检查网络连接状态"""
        try:
            # 检查互联网连接
            internet_ok = await self._check_internet_connection()
            
            # 检查DNS解析
            dns_ok = await self._check_dns_resolution()
            
            if internet_ok and dns_ok:
                return HealthCheckItem(
                    component="network",
                    status=ComponentStatus.HEALTHY,
                    response_time=0,
                    message="网络连接正常"
                )
            elif internet_ok or dns_ok:
                return HealthCheckItem(
                    component="network",
                    status=ComponentStatus.DEGRADED,
                    response_time=0,
                    message="网络连接部分异常"
                )
            else:
                return HealthCheckItem(
                    component="network",
                    status=ComponentStatus.UNHEALTHY,
                    response_time=0,
                    message="网络连接失败"
                )
                
        except Exception as e:
            return HealthCheckItem(
                component="network",
                status=ComponentStatus.UNKNOWN,
                response_time=0,
                message="网络检查失败",
                error=str(e)
            )
    
    async def _check_internet_connection(self) -> bool:
        """检查互联网连接"""
        try:
            # 尝试连接百度 (国内稳定)
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    "http://www.baidu.com",
                    timeout=aiohttp.ClientTimeout(total=3.0)
                ) as response:
                    return response.status == 200
        except:
            return False
    
    async def _check_dns_resolution(self) -> bool:
        """检查DNS解析"""
        try:
            # 尝试解析常用域名
            socket.gethostbyname("www.baidu.com")
            return True
        except:
            return False
    
    def _is_cache_valid(self) -> bool:
        """检查缓存是否有效"""
        if not self.last_report or not self.last_check_time:
            return False
        
        time_diff = datetime.now() - self.last_check_time
        return time_diff.total_seconds() < self.cache_duration
    
    def _generate_health_report(self, check_items: List[HealthCheckItem], duration: float) -> SystemHealthReport:
        """生成健康报告"""
        healthy_count = sum(1 for item in check_items if item.status == ComponentStatus.HEALTHY)
        total_count = len(check_items)
        
        # 判断整体状态
        if healthy_count == total_count:
            overall_status = ComponentStatus.HEALTHY
        elif healthy_count >= total_count * 0.7:  # 70%以上健康
            overall_status = ComponentStatus.DEGRADED
        else:
            overall_status = ComponentStatus.UNHEALTHY
        
        # 收集系统负载信息
        try:
            system_load = {
                "cpu_percent": psutil.cpu_percent(),
                "memory_percent": psutil.virtual_memory().percent,
                "disk_percent": psutil.disk_usage('/').percent,
                "load_average": psutil.getloadavg()[0] if hasattr(psutil, 'getloadavg') else 0.0
            }
        except:
            system_load = {}
        
        return SystemHealthReport(
            overall_status=overall_status,
            check_items=check_items,
            check_duration=duration,
            healthy_components=healthy_count,
            total_components=total_count,
            system_load=system_load
        )
    
    async def get_simple_status(self) -> Dict[str, Any]:
        """获取简化状态信息"""
        try:
            report = await self.quick_health_check()
            
            # 简化状态信息
            status_emoji = {
                ComponentStatus.HEALTHY: "✅",
                ComponentStatus.DEGRADED: "⚠️", 
                ComponentStatus.UNHEALTHY: "❌",
                ComponentStatus.UNKNOWN: "❓"
            }
            
            component_status = {}
            for item in report.check_items:
                component_status[item.component] = {
                    "status": item.status.value,
                    "emoji": status_emoji[item.status],
                    "message": item.message,
                    "response_time": item.response_time
                }
            
            return {
                "overall_status": report.overall_status.value,
                "overall_emoji": status_emoji[report.overall_status],
                "healthy_ratio": f"{report.healthy_components}/{report.total_components}",
                "check_duration": f"{report.check_duration:.2f}s",
                "components": component_status,
                "system_load": report.system_load,
                "last_check": report.generated_at.strftime('%H:%M:%S')
            }
            
        except Exception as e:
            logger.error(f"获取简化状态失败: {e}")
            return {"error": str(e)}
    
    async def get_critical_status(self) -> Dict[str, Any]:
        """获取关键状态 (仅检查交易必需组件)"""
        try:
            # 只检查交易必需的关键组件
            critical_checks = ["mysql", "qmt_connection", "network"]
            
            start_time = time.time()
            check_tasks = []
            
            for component in critical_checks:
                if component in self.check_items:
                    task = asyncio.create_task(self._safe_check(component, self.check_items[component]))
                    check_tasks.append(task)
            
            results = await asyncio.gather(*check_tasks, return_exceptions=True)
            
            # 处理结果
            valid_results = [r for r in results if isinstance(r, HealthCheckItem)]
            healthy_count = sum(1 for item in valid_results if item.status == ComponentStatus.HEALTHY)
            
            # 判断交易就绪状态
            trading_ready = healthy_count == len(valid_results)
            
            return {
                "trading_ready": trading_ready,
                "critical_components": {
                    item.component: {
                        "status": item.status.value,
                        "message": item.message
                    } for item in valid_results
                },
                "check_duration": f"{time.time() - start_time:.2f}s",
                "last_check": datetime.now().strftime('%H:%M:%S')
            }
            
        except Exception as e:
            logger.error(f"获取关键状态失败: {e}")
            return {"trading_ready": False, "error": str(e)}
    
    async def diagnose_issue(self, component: str) -> Dict[str, Any]:
        """诊断特定组件问题"""
        try:
            if component not in self.check_items:
                return {"error": f"未知组件: {component}"}
            
            # 执行详细检查
            check_func = self.check_items[component]
            result = await self._safe_check(component, check_func)
            
            # 生成诊断信息
            diagnosis = {
                "component": component,
                "status": result.status.value,
                "message": result.message,
                "response_time": result.response_time,
                "error": result.error,
                "check_time": result.last_check.isoformat()
            }
            
            # 添加组件特定的诊断信息
            if component == "mysql":
                diagnosis["suggestions"] = [
                    "检查MySQL服务是否启动",
                    "验证数据库连接配置",
                    "检查网络连接",
                    "查看MySQL错误日志"
                ]
            elif component == "redis":
                diagnosis["suggestions"] = [
                    "检查Redis服务是否启动",
                    "验证Redis端口6379是否开放",
                    "检查Redis配置文件",
                    "查看Redis日志"
                ]
            elif component == "qmt_connection":
                diagnosis["suggestions"] = [
                    "检查QMT客户端是否运行",
                    "验证交易账户登录状态",
                    "检查网络连接",
                    "确认QMT API权限"
                ]
            
            return diagnosis
            
        except Exception as e:
            logger.error(f"诊断组件失败 {component}: {e}")
            return {"error": str(e)}
    
    async def get_health_trend(self, hours: int = 1) -> Dict[str, Any]:
        """获取健康趋势 (基于历史缓存)"""
        try:
            # 这里可以实现基于历史数据的趋势分析
            # 目前返回当前状态作为基线
            
            current_status = await self.get_simple_status()
            
            return {
                "trend_period": f"{hours}小时",
                "current_status": current_status,
                "trend_analysis": "趋势分析需要更长的历史数据",
                "recommendations": [
                    "继续监控系统状态",
                    "定期检查告警配置", 
                    "优化系统性能"
                ]
            }
            
        except Exception as e:
            logger.error(f"获取健康趋势失败: {e}")
            return {"error": str(e)}

# 全局健康检查器
_personal_health_checker: Optional[PersonalHealthChecker] = None

async def get_personal_health_checker() -> PersonalHealthChecker:
    """获取个人健康检查器实例"""
    global _personal_health_checker
    if _personal_health_checker is None:
        _personal_health_checker = PersonalHealthChecker()
    return _personal_health_checker

# 便捷检查函数
async def quick_system_check() -> Dict[str, Any]:
    """快速系统检查"""
    checker = await get_personal_health_checker()
    return await checker.get_simple_status()

async def check_trading_readiness() -> Dict[str, Any]:
    """检查交易就绪状态"""
    checker = await get_personal_health_checker()
    return await checker.get_critical_status()

async def diagnose_component(component: str) -> Dict[str, Any]:
    """诊断组件问题"""
    checker = await get_personal_health_checker()
    return await checker.diagnose_issue(component)

# 定时健康检查类
class ScheduledHealthChecker:
    """定时健康检查器"""
    
    def __init__(self, check_interval: int = 300):  # 5分钟检查一次
        self.check_interval = check_interval
        self.checker = None
        self.is_running = False
        self.check_task: Optional[asyncio.Task] = None
        self.last_results: Dict[str, Any] = {}
    
    async def start(self) -> None:
        """启动定时检查"""
        if self.is_running:
            return
        
        self.checker = await get_personal_health_checker()
        self.check_task = asyncio.create_task(self._scheduled_check_loop())
        self.is_running = True
        
        logger.info(f"定时健康检查已启动，间隔 {self.check_interval} 秒")
    
    async def stop(self) -> None:
        """停止定时检查"""
        self.is_running = False
        
        if self.check_task and not self.check_task.done():
            self.check_task.cancel()
            try:
                await self.check_task
            except asyncio.CancelledError:
                pass
        
        logger.info("定时健康检查已停止")
    
    async def _scheduled_check_loop(self) -> None:
        """定时检查循环"""
        while self.is_running:
            try:
                # 执行健康检查
                results = await self.checker.get_simple_status()
                self.last_results = results
                
                # 检查是否有严重问题需要告警
                if results.get('overall_status') == 'unhealthy':
                    await self._handle_unhealthy_status(results)
                
                await asyncio.sleep(self.check_interval)
                
            except Exception as e:
                logger.error(f"定时健康检查异常: {e}")
                await asyncio.sleep(30)
    
    async def _handle_unhealthy_status(self, results: Dict[str, Any]) -> None:
        """处理不健康状态"""
        try:
            unhealthy_components = []
            for component, info in results.get('components', {}).items():
                if info.get('status') == 'unhealthy':
                    unhealthy_components.append(f"{component}: {info.get('message', '')}")
            
            if unhealthy_components:
                message = f"系统健康检查发现问题:\n" + "\n".join(unhealthy_components)
                await send_emergency_alert(message, results)
                
        except Exception as e:
            logger.error(f"处理不健康状态失败: {e}")
    
    def get_last_results(self) -> Dict[str, Any]:
        """获取最后的检查结果"""
        return self.last_results