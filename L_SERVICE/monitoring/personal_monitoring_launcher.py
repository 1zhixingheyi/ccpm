"""
个人监控系统启动器
===============================

Purpose: 个人量化交易监控系统的统一启动和管理入口
Author: Claude-03 (监控专家 → 个人监控系统集成专家)
Created: 2025-08-31
Version: 1.0.0

核心功能:
- 一键启动完整个人监控系统
- 智能配置初始化
- 服务健康检查和自动重启
- 优雅关闭和资源清理
- 配置向导和个人化设置

启动组件:
1. 个人告警配置管理器
2. 个人通知服务 
3. 交易状态监控器
4. 系统健康检查器
5. 个人监控仪表板

使用方式:
```python
from monitoring.personal_monitoring_launcher import launch_personal_monitoring
await launch_personal_monitoring()
```
"""

import asyncio
import logging
import signal
import sys
from datetime import datetime
from typing import Dict, List, Optional, Any
from pathlib import Path
import json

# 导入个人监控组件
from L_SERVICE.monitoring.personal_alert_config import PersonalAlertManager, PersonalAlertConfig
from L_SERVICE.monitoring.personal_notification_service import PersonalNotificationService, initialize_personal_notification_service
from L_SERVICE.monitoring.trading_status_monitor import TradingStatusMonitor, initialize_trading_monitor
from L_SERVICE.monitoring.personal_health_checker import PersonalHealthChecker, ScheduledHealthChecker
from L_SERVICE.monitoring.personal_dashboard import PersonalDashboard, create_personal_dashboard
from L_SERVICE.monitoring.config.personal_config import (
    PersonalConfigManager, 
    PersonalTradingConfig, 
    PersonalNotificationConfig,
    get_personal_config_manager
)

logger = logging.getLogger(__name__)

class PersonalMonitoringSystem:
    """个人监控系统管理器"""
    
    def __init__(self):
        # 核心组件
        self.config_manager: Optional[PersonalConfigManager] = None
        self.alert_manager: Optional[PersonalAlertManager] = None
        self.notification_service: Optional[PersonalNotificationService] = None
        self.trading_monitor: Optional[TradingStatusMonitor] = None
        self.health_checker: Optional[PersonalHealthChecker] = None
        self.dashboard: Optional[PersonalDashboard] = None
        self.scheduled_health_checker: Optional[ScheduledHealthChecker] = None
        
        # 运行状态
        self.is_running = False
        self.startup_time: Optional[datetime] = None
        
        # 配置
        self.dashboard_port = 8080
        self.auto_start_dashboard = True
        
    async def initialize(self, config_overrides: Optional[Dict[str, Any]] = None) -> bool:
        """初始化个人监控系统"""
        try:
            logger.info("🚀 开始初始化个人量化交易监控系统...")
            
            # 1. 初始化配置管理器
            logger.info("📋 加载个人配置...")
            self.config_manager = await get_personal_config_manager()
            
            # 应用配置覆盖
            if config_overrides:
                await self._apply_config_overrides(config_overrides)
            
            # 2. 初始化告警管理器
            logger.info("🚨 初始化告警管理器...")
            trading_config = self.config_manager.get_trading_config()
            alert_config = PersonalAlertConfig(
                user_name=trading_config.user_name,
                account_id=trading_config.account_id,
                total_capital=trading_config.total_capital,
                max_single_loss=trading_config.max_single_loss,
                max_position_ratio=trading_config.max_position_ratio,
                max_drawdown=trading_config.max_drawdown
            )
            
            self.alert_manager = PersonalAlertManager(alert_config)
            await self.alert_manager.initialize()
            
            # 3. 初始化通知服务
            logger.info("📬 初始化通知服务...")
            notification_config = self.config_manager.get_notification_config()
            self.notification_service = await initialize_personal_notification_service(notification_config)
            
            # 4. 初始化交易监控器
            logger.info("📊 初始化交易状态监控器...")
            self.trading_monitor = await initialize_trading_monitor(self.alert_manager)
            
            # 5. 初始化健康检查器
            logger.info("🏥 初始化健康检查器...")
            self.health_checker = await PersonalHealthChecker()
            
            # 6. 初始化定时健康检查
            self.scheduled_health_checker = ScheduledHealthChecker(check_interval=300)  # 5分钟
            await self.scheduled_health_checker.start()
            
            # 7. 创建仪表板 (不立即启动)
            if self.auto_start_dashboard:
                logger.info("🖥️ 创建监控仪表板...")
                self.dashboard = await create_personal_dashboard(
                    alert_manager=self.alert_manager,
                    notification_service=self.notification_service,
                    trading_monitor=self.trading_monitor,
                    health_checker=self.health_checker,
                    port=self.dashboard_port
                )
            
            self.startup_time = datetime.now()
            logger.info("✅ 个人监控系统初始化完成")
            return True
            
        except Exception as e:
            logger.error(f"❌ 个人监控系统初始化失败: {e}")
            await self.shutdown()
            return False
    
    async def start(self) -> None:
        """启动个人监控系统"""
        try:
            if self.is_running:
                logger.warning("监控系统已在运行")
                return
            
            logger.info("🚀 启动个人监控系统...")
            
            # 执行启动前检查
            if not await self._pre_start_checks():
                logger.error("启动前检查失败")
                return
            
            self.is_running = True
            
            # 发送启动通知
            await self._send_startup_notification()
            
            # 如果启用仪表板，则启动
            if self.dashboard and self.auto_start_dashboard:
                logger.info(f"🖥️ 启动监控仪表板: http://localhost:{self.dashboard_port}")
                # 注意: 这会阻塞当前协程，实际使用时可能需要在单独的进程中运行
                await self.dashboard.start_dashboard()
            else:
                logger.info("✅ 个人监控系统已启动 (后台模式)")
                # 保持系统运行
                try:
                    while self.is_running:
                        await asyncio.sleep(60)  # 每分钟检查一次运行状态
                except KeyboardInterrupt:
                    logger.info("收到停止信号")
                    await self.shutdown()
            
        except Exception as e:
            logger.error(f"启动个人监控系统失败: {e}")
            await self.shutdown()
            raise
    
    async def shutdown(self) -> None:
        """关闭个人监控系统"""
        try:
            logger.info("🛑 关闭个人监控系统...")
            
            self.is_running = False
            
            # 发送关闭通知
            await self._send_shutdown_notification()
            
            # 关闭各个组件
            shutdown_tasks = []
            
            if self.dashboard:
                shutdown_tasks.append(self.dashboard.stop_dashboard())
            
            if self.scheduled_health_checker:
                shutdown_tasks.append(self.scheduled_health_checker.stop())
            
            if self.trading_monitor:
                shutdown_tasks.append(self.trading_monitor.shutdown())
            
            if self.notification_service:
                shutdown_tasks.append(self.notification_service.shutdown())
            
            if self.alert_manager:
                shutdown_tasks.append(self.alert_manager.shutdown())
            
            # 等待所有组件关闭
            if shutdown_tasks:
                await asyncio.gather(*shutdown_tasks, return_exceptions=True)
            
            logger.info("✅ 个人监控系统已完全关闭")
            
        except Exception as e:
            logger.error(f"关闭个人监控系统失败: {e}")
    
    async def _apply_config_overrides(self, overrides: Dict[str, Any]) -> None:
        """应用配置覆盖"""
        try:
            # 分离交易配置和通知配置
            trading_overrides = {k: v for k, v in overrides.items() 
                                if k in PersonalTradingConfig.__annotations__}
            notification_overrides = {k: v for k, v in overrides.items()
                                    if k in PersonalNotificationConfig.__annotations__}
            
            # 应用覆盖
            if trading_overrides:
                await self.config_manager.update_trading_config(trading_overrides)
            
            if notification_overrides:
                await self.config_manager.update_notification_config(notification_overrides)
            
        except Exception as e:
            logger.error(f"应用配置覆盖失败: {e}")
    
    async def _pre_start_checks(self) -> bool:
        """启动前检查"""
        try:
            logger.info("🔍 执行启动前检查...")
            
            # 检查必要组件是否初始化
            required_components = [
                ("配置管理器", self.config_manager),
                ("告警管理器", self.alert_manager),
                ("通知服务", self.notification_service),
                ("交易监控器", self.trading_monitor),
                ("健康检查器", self.health_checker)
            ]
            
            for name, component in required_components:
                if component is None:
                    logger.error(f"启动检查失败: {name} 未初始化")
                    return False
            
            # 执行快速健康检查
            health_report = await self.health_checker.quick_health_check()
            critical_unhealthy = sum(
                1 for item in health_report.check_items 
                if item.component in ['mysql', 'qmt_connection'] and item.status.value == 'unhealthy'
            )
            
            if critical_unhealthy > 0:
                logger.warning(f"启动检查发现 {critical_unhealthy} 个关键组件不健康")
                # 不阻止启动，但发出警告
            
            logger.info("✅ 启动前检查通过")
            return True
            
        except Exception as e:
            logger.error(f"启动前检查失败: {e}")
            return False
    
    async def _send_startup_notification(self) -> None:
        """发送启动通知"""
        try:
            startup_message = f"""
🚀 个人量化交易监控系统已启动

启动时间: {self.startup_time.strftime('%Y-%m-%d %H:%M:%S')}
账户ID: {self.alert_manager.config.account_id}
仪表板: http://localhost:{self.dashboard_port} {'(已启动)' if self.auto_start_dashboard else '(未启动)'}

系统已开始实时监控交易状态和风险指标。
            """.strip()
            
            from L_SERVICE.monitoring.personal_notification_service import send_info_notification
            await send_info_notification(startup_message)
            
        except Exception as e:
            logger.error(f"发送启动通知失败: {e}")
    
    async def _send_shutdown_notification(self) -> None:
        """发送关闭通知"""
        try:
            if not self.startup_time:
                return
            
            uptime = datetime.now() - self.startup_time
            uptime_str = f"{int(uptime.total_seconds() // 3600)}小时{int((uptime.total_seconds() % 3600) // 60)}分钟"
            
            shutdown_message = f"""
🛑 个人量化交易监控系统已关闭

运行时长: {uptime_str}
关闭时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

监控系统已停止，建议手动检查交易状态。
            """.strip()
            
            from L_SERVICE.monitoring.personal_notification_service import send_info_notification
            await send_info_notification(shutdown_message)
            
        except Exception as e:
            logger.error(f"发送关闭通知失败: {e}")
    
    async def get_system_status(self) -> Dict[str, Any]:
        """获取系统状态"""
        try:
            status = {
                "system_running": self.is_running,
                "startup_time": self.startup_time.isoformat() if self.startup_time else None,
                "uptime_seconds": (datetime.now() - self.startup_time).total_seconds() if self.startup_time else 0,
                "components": {}
            }
            
            # 检查各组件状态
            if self.alert_manager:
                alert_summary = await self.alert_manager.get_alert_summary()
                status["components"]["alert_manager"] = {
                    "status": "running" if alert_summary["monitoring_status"] == "running" else "stopped",
                    "active_alerts": alert_summary.get("active_alerts", 0)
                }
            
            if self.notification_service:
                notification_stats = await self.notification_service.get_notification_stats()
                status["components"]["notification_service"] = {
                    "status": "running",
                    "notifications_24h": notification_stats.get("total_notifications_24h", 0)
                }
            
            if self.trading_monitor:
                trading_summary = await self.trading_monitor.get_performance_summary()
                status["components"]["trading_monitor"] = {
                    "status": "running",
                    "trading_status": trading_summary.get("trading_status", "unknown")
                }
            
            if self.health_checker:
                health_summary = await self.health_checker.get_simple_status()
                status["components"]["health_checker"] = {
                    "status": "running",
                    "overall_health": health_summary.get("overall_status", "unknown")
                }
            
            if self.dashboard:
                status["components"]["dashboard"] = {
                    "status": "running" if self.auto_start_dashboard else "disabled",
                    "url": f"http://localhost:{self.dashboard_port}" if self.auto_start_dashboard else None
                }
            
            return status
            
        except Exception as e:
            logger.error(f"获取系统状态失败: {e}")
            return {"error": str(e)}
    
    async def restart_component(self, component_name: str) -> bool:
        """重启指定组件"""
        try:
            logger.info(f"🔄 重启组件: {component_name}")
            
            if component_name == "alert_manager" and self.alert_manager:
                await self.alert_manager.shutdown()
                await self.alert_manager.initialize()
                
            elif component_name == "notification_service" and self.notification_service:
                await self.notification_service.shutdown()
                notification_config = self.config_manager.get_notification_config()
                self.notification_service = await initialize_personal_notification_service(notification_config)
                
            elif component_name == "trading_monitor" and self.trading_monitor:
                await self.trading_monitor.shutdown()
                self.trading_monitor = await initialize_trading_monitor(self.alert_manager)
                
            elif component_name == "health_checker" and self.scheduled_health_checker:
                await self.scheduled_health_checker.stop()
                self.scheduled_health_checker = ScheduledHealthChecker()
                await self.scheduled_health_checker.start()
                
            else:
                logger.error(f"未知组件或组件未初始化: {component_name}")
                return False
            
            logger.info(f"✅ 组件重启成功: {component_name}")
            return True
            
        except Exception as e:
            logger.error(f"重启组件失败 {component_name}: {e}")
            return False

# 全局系统实例
_personal_monitoring_system: Optional[PersonalMonitoringSystem] = None

async def launch_personal_monitoring(
    config_overrides: Optional[Dict[str, Any]] = None,
    dashboard_port: int = 8080,
    auto_start_dashboard: bool = True
) -> PersonalMonitoringSystem:
    """启动个人监控系统"""
    global _personal_monitoring_system
    
    try:
        if _personal_monitoring_system is not None:
            logger.warning("个人监控系统已启动")
            return _personal_monitoring_system
        
        # 创建系统实例
        _personal_monitoring_system = PersonalMonitoringSystem()
        _personal_monitoring_system.dashboard_port = dashboard_port
        _personal_monitoring_system.auto_start_dashboard = auto_start_dashboard
        
        # 初始化系统
        success = await _personal_monitoring_system.initialize(config_overrides)
        if not success:
            _personal_monitoring_system = None
            raise RuntimeError("个人监控系统初始化失败")
        
        # 启动系统
        await _personal_monitoring_system.start()
        
        return _personal_monitoring_system
        
    except Exception as e:
        logger.error(f"启动个人监控系统失败: {e}")
        _personal_monitoring_system = None
        raise

async def stop_personal_monitoring() -> None:
    """停止个人监控系统"""
    global _personal_monitoring_system
    
    if _personal_monitoring_system:
        await _personal_monitoring_system.shutdown()
        _personal_monitoring_system = None

async def get_personal_monitoring_system() -> PersonalMonitoringSystem:
    """获取个人监控系统实例"""
    global _personal_monitoring_system
    if _personal_monitoring_system is None:
        raise RuntimeError("个人监控系统未启动")
    return _personal_monitoring_system

# 配置向导
async def setup_personal_config_wizard() -> Dict[str, Any]:
    """个人配置向导"""
    try:
        print("🎯 个人量化交易监控系统配置向导")
        print("=" * 50)
        
        config = {}
        
        # 基本信息
        print("\\n📋 基本信息配置:")
        config["user_name"] = input("👤 用户名称 (默认: 个人交易员): ").strip() or "个人交易员"
        config["account_id"] = input("🏦 QMT账户ID (默认: 8886163456): ").strip() or "8886163456"
        
        # 资金配置
        print("\\n💰 资金管理配置:")
        try:
            total_capital = input("💵 总资金 (默认: 100000): ").strip()
            config["total_capital"] = float(total_capital) if total_capital else 100000.0
            
            max_loss_ratio = input("📉 单日最大亏损比例 (默认: 2%): ").strip()
            loss_ratio = float(max_loss_ratio.replace('%', '')) / 100 if max_loss_ratio else 0.02
            config["max_single_loss"] = config["total_capital"] * loss_ratio
            
        except ValueError:
            print("⚠️ 输入格式错误，使用默认值")
            config["total_capital"] = 100000.0
            config["max_single_loss"] = 2000.0
        
        # 风险偏好
        print("\\n⚠️ 风险偏好配置:")
        print("1. 保守型 (最大仓位30%, 最大回撤5%)")
        print("2. 稳健型 (最大仓位40%, 最大回撤10%)")  
        print("3. 激进型 (最大仓位60%, 最大回撤20%)")
        
        risk_choice = input("选择风险偏好 (1-3, 默认: 2): ").strip()
        risk_profiles = {
            "1": {"max_position_ratio": 0.3, "max_drawdown": 0.05},
            "2": {"max_position_ratio": 0.4, "max_drawdown": 0.10},
            "3": {"max_position_ratio": 0.6, "max_drawdown": 0.20}
        }
        
        risk_config = risk_profiles.get(risk_choice, risk_profiles["2"])
        config.update(risk_config)
        
        # 通知配置
        print("\\n📬 通知配置:")
        config["email_username"] = input("📧 QQ邮箱用户名: ").strip()
        if config["email_username"]:
            config["email_password"] = input("🔐 QQ邮箱应用密码: ").strip()
            config["email_to"] = input(f"📨 接收邮箱 (默认: {config['email_username']}): ").strip() or config["email_username"]
        
        wechat_enabled = input("💬 启用微信通知? (y/N): ").strip().lower()
        if wechat_enabled == 'y':
            config["wechat_enabled"] = True
            config["wechat_webhook_url"] = input("🔗 企业微信机器人Webhook URL: ").strip()
        else:
            config["wechat_enabled"] = False
        
        # 仪表板配置
        print("\\n🖥️ 仪表板配置:")
        dashboard_port = input("🌐 仪表板端口 (默认: 8080): ").strip()
        config["dashboard_port"] = int(dashboard_port) if dashboard_port else 8080
        
        auto_dashboard = input("🚀 自动启动仪表板? (Y/n): ").strip().lower()
        config["auto_start_dashboard"] = auto_dashboard != 'n'
        
        print("\\n✅ 配置完成！")
        print(f"💾 配置将保存到: {Path.home()}/.lianghua/personal_config/")
        
        return config
        
    except KeyboardInterrupt:
        print("\\n❌ 配置向导已取消")
        return {}
    except Exception as e:
        logger.error(f"配置向导失败: {e}")
        return {}

# 便捷启动函数
async def quick_start_monitoring(
    total_capital: float = 100000.0,
    risk_profile: str = "moderate", 
    dashboard_port: int = 8080
) -> PersonalMonitoringSystem:
    """快速启动监控 (使用默认配置)"""
    
    # 风险偏好映射
    risk_configs = {
        "conservative": {"max_position_ratio": 0.3, "max_drawdown": 0.05, "max_single_loss": total_capital * 0.01},
        "moderate": {"max_position_ratio": 0.4, "max_drawdown": 0.10, "max_single_loss": total_capital * 0.02},
        "aggressive": {"max_position_ratio": 0.6, "max_drawdown": 0.20, "max_single_loss": total_capital * 0.05}
    }
    
    config_overrides = {
        "total_capital": total_capital,
        **risk_configs.get(risk_profile, risk_configs["moderate"])
    }
    
    return await launch_personal_monitoring(
        config_overrides=config_overrides,
        dashboard_port=dashboard_port,
        auto_start_dashboard=True
    )

# 命令行启动支持
async def main():
    """命令行启动入口"""
    try:
        # 设置信号处理
        def signal_handler(signum, frame):
            print("\\n收到停止信号，正在关闭系统...")
            asyncio.create_task(stop_personal_monitoring())
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
        # 检查命令行参数
        if len(sys.argv) > 1 and sys.argv[1] == "setup":
            # 运行配置向导
            config = await setup_personal_config_wizard()
            if config:
                print("\\n🚀 使用新配置启动监控系统...")
                await launch_personal_monitoring(config_overrides=config)
        else:
            # 快速启动
            print("🚀 快速启动个人监控系统...")
            await quick_start_monitoring()
            
    except KeyboardInterrupt:
        print("\\n👋 再见！")
    except Exception as e:
        logger.error(f"启动失败: {e}")
        print(f"❌ 启动失败: {e}")

if __name__ == "__main__":
    # 配置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('personal_monitoring.log', encoding='utf-8')
        ]
    )
    
    # 运行主程序
    asyncio.run(main())