"""
实时风险监控服务
提供持续的组合风险监控，实时告警和自动风控措施
"""

import asyncio
from typing import Dict, List, Optional, Any, AsyncIterator
from datetime import datetime, timedelta
from decimal import Decimal
from collections import deque
import logging

from L_SERVICE.base.services.base_service import BaseService
from L_SERVICE.risk_service.interfaces.risk_interface import RiskCheckResult, RiskLevel, CheckStatus, IRiskMonitor
from L_SERVICE.risk_service.models.risk_models import RiskAlert, RiskMetrics
from L_SERVICE.risk_service.models.limit_models import LimitViolation


class MonitoringStatus(Enum):
    """监控状态"""
    STOPPED = "stopped"
    STARTING = "starting"
    RUNNING = "running"
    ERROR = "error"
    PAUSED = "paused"


class RealtimeRiskService(BaseService, IRiskMonitor):
    """
    实时风险监控服务
    
    核心功能：
    1. 持续监控组合风险指标
    2. 实时检测风险阈值突破
    3. 自动触发风险告警和措施
    4. 风险指标趋势分析
    5. 异常风险模式识别
    """
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        
        # 监控配置
        self.monitoring_interval = float(config.get('monitoring_interval', 10.0))  # 10秒监控间隔
        self.risk_calculation_interval = float(config.get('risk_calculation_interval', 60.0))  # 1分钟风险计算
        self.alert_cooldown = float(config.get('alert_cooldown', 300.0))  # 5分钟告警冷却
        
        # 监控状态管理
        self.monitoring_tasks: Dict[str, asyncio.Task] = {}
        self.monitoring_status: Dict[str, MonitoringStatus] = {}
        
        # 数据缓存
        self.risk_history: Dict[str, deque] = {}  # 风险指标历史
        self.alert_history: Dict[str, deque] = {}  # 告警历史
        self.last_alerts: Dict[str, datetime] = {}  # 最后告警时间
        
        # 风险阈值配置
        self.risk_thresholds = {
            'var_threshold': float(config.get('var_threshold', 0.02)),        # VaR 2%
            'volatility_threshold': float(config.get('vol_threshold', 0.3)),   # 波动率30%
            'drawdown_threshold': float(config.get('dd_threshold', 0.05)),     # 回撤5%
            'concentration_threshold': float(config.get('conc_threshold', 0.3)), # 集中度30%
        }
        
        # 趋势检测配置
        self.trend_window_size = int(config.get('trend_window', 20))
        self.trend_alert_threshold = float(config.get('trend_alert_threshold', 0.02))
        
        self.logger = logging.getLogger(__name__)
    
    async def initialize(self) -> None:
        """初始化实时风险监控服务"""
        try:
            # 初始化与其他服务的连接
            await self._initialize_service_connections()
            
            # 加载历史风险数据
            await self._load_historical_data()
            
            self.logger.info("实时风险监控服务初始化完成")
            
        except Exception as e:
            self.logger.error(f"实时风险监控服务初始化失败: {e}")
            raise
    
    async def start_monitoring(self, portfolio_id: str) -> AsyncIterator[RiskCheckResult]:
        """
        启动实时监控
        
        为指定组合启动持续的风险监控，生成实时风险检查结果流
        """
        try:
            if portfolio_id in self.monitoring_tasks:
                self.logger.warning(f"组合 {portfolio_id} 已在监控中")
                return
            
            self.logger.info(f"启动实时风险监控: {portfolio_id}")
            
            # 更新监控状态
            self.monitoring_status[portfolio_id] = MonitoringStatus.STARTING
            
            # 初始化风险历史缓存
            if portfolio_id not in self.risk_history:
                self.risk_history[portfolio_id] = deque(maxlen=100)  # 保留最近100个数据点
                self.alert_history[portfolio_id] = deque(maxlen=50)   # 保留最近50个告警
            
            # 启动监控任务
            monitoring_task = asyncio.create_task(
                self._continuous_monitoring(portfolio_id)
            )
            self.monitoring_tasks[portfolio_id] = monitoring_task
            
            self.monitoring_status[portfolio_id] = MonitoringStatus.RUNNING
            
            # 开始产生监控结果流
            async for risk_result in self._generate_monitoring_stream(portfolio_id):
                yield risk_result
                
        except Exception as e:
            self.logger.error(f"启动实时监控失败: {portfolio_id}, {e}")
            self.monitoring_status[portfolio_id] = MonitoringStatus.ERROR
            
            # 产生错误结果
            yield RiskCheckResult(
                check_type="monitoring_start_error",
                status=CheckStatus.BLOCKED,
                risk_level=RiskLevel.CRITICAL,
                message=f"实时监控启动失败: {str(e)}",
                details={'error': str(e), 'portfolio_id': portfolio_id}
            )
    
    async def stop_monitoring(self, portfolio_id: str) -> None:
        """停止监控"""
        try:
            if portfolio_id in self.monitoring_tasks:
                task = self.monitoring_tasks[portfolio_id]
                task.cancel()
                
                try:
                    await task
                except asyncio.CancelledError:
                    pass
                
                del self.monitoring_tasks[portfolio_id]
                self.monitoring_status[portfolio_id] = MonitoringStatus.STOPPED
                
                self.logger.info(f"已停止组合监控: {portfolio_id}")
            
        except Exception as e:
            self.logger.error(f"停止监控失败: {portfolio_id}, {e}")
    
    async def get_monitoring_status(self, portfolio_id: str) -> Dict[str, Any]:
        """获取监控状态"""
        return {
            'portfolio_id': portfolio_id,
            'status': self.monitoring_status.get(portfolio_id, MonitoringStatus.STOPPED).value,
            'is_running': portfolio_id in self.monitoring_tasks,
            'task_active': self.monitoring_tasks.get(portfolio_id, {}).done() if portfolio_id in self.monitoring_tasks else False,
            'risk_history_size': len(self.risk_history.get(portfolio_id, [])),
            'last_check_time': self.risk_history[portfolio_id][-1]['timestamp'] if portfolio_id in self.risk_history and self.risk_history[portfolio_id] else None
        }
    
    async def _continuous_monitoring(self, portfolio_id: str) -> None:
        """持续监控任务"""
        try:
            self.logger.info(f"开始持续监控任务: {portfolio_id}")
            
            last_risk_calculation = datetime.now() - timedelta(seconds=self.risk_calculation_interval)
            
            while True:
                current_time = datetime.now()
                
                try:
                    # 基础健康检查
                    basic_checks = await self._perform_basic_checks(portfolio_id)
                    await self._process_check_results(portfolio_id, basic_checks)
                    
                    # 定期进行完整风险计算
                    if (current_time - last_risk_calculation).seconds >= self.risk_calculation_interval:
                        comprehensive_checks = await self._perform_comprehensive_risk_calculation(portfolio_id)
                        await self._process_check_results(portfolio_id, comprehensive_checks)
                        last_risk_calculation = current_time
                    
                    # 趋势分析
                    trend_checks = await self._perform_trend_analysis(portfolio_id)
                    if trend_checks:
                        await self._process_check_results(portfolio_id, trend_checks)
                    
                    # 等待下次检查
                    await asyncio.sleep(self.monitoring_interval)
                    
                except asyncio.CancelledError:
                    self.logger.info(f"监控任务被取消: {portfolio_id}")
                    break
                except Exception as e:
                    self.logger.error(f"监控任务异常: {portfolio_id}, {e}")
                    await asyncio.sleep(self.monitoring_interval * 2)  # 异常时延长间隔
            
        except Exception as e:
            self.logger.error(f"持续监控任务失败: {portfolio_id}, {e}")
            self.monitoring_status[portfolio_id] = MonitoringStatus.ERROR
    
    async def _generate_monitoring_stream(self, portfolio_id: str) -> AsyncIterator[RiskCheckResult]:
        """生成监控结果流"""
        try:
            while portfolio_id in self.monitoring_tasks:
                # 从风险历史中获取最新结果
                if portfolio_id in self.risk_history and self.risk_history[portfolio_id]:
                    latest_entry = self.risk_history[portfolio_id][-1]
                    
                    # 转换为RiskCheckResult
                    for check_name, check_data in latest_entry.get('checks', {}).items():
                        yield RiskCheckResult(
                            check_type=check_name,
                            status=CheckStatus(check_data['status']),
                            risk_level=RiskLevel(check_data['risk_level']),
                            message=check_data['message'],
                            current_value=check_data.get('current_value'),
                            threshold=check_data.get('threshold'),
                            details=check_data.get('details', {})
                        )
                
                # 等待下次数据更新
                await asyncio.sleep(self.monitoring_interval / 2)
                
        except asyncio.CancelledError:
            self.logger.info(f"监控流生成器被取消: {portfolio_id}")
        except Exception as e:
            self.logger.error(f"监控流生成异常: {portfolio_id}, {e}")
    
    async def _perform_basic_checks(self, portfolio_id: str) -> List[Dict[str, Any]]:
        """执行基础风险检查"""
        try:
            check_results = []
            
            # 1. 实时持仓检查
            position_check = await self._check_current_positions(portfolio_id)
            check_results.append(position_check)
            
            # 2. 实时盈亏检查
            pnl_check = await self._check_current_pnl(portfolio_id)
            check_results.append(pnl_check)
            
            # 3. 流动性状态检查
            liquidity_check = await self._check_liquidity_status(portfolio_id)
            check_results.append(liquidity_check)
            
            # 4. 市场异常检查
            market_check = await self._check_market_conditions()
            check_results.append(market_check)
            
            return [check for check in check_results if check is not None]
            
        except Exception as e:
            self.logger.error(f"基础风险检查失败: {e}")
            return []
    
    async def _perform_comprehensive_risk_calculation(self, portfolio_id: str) -> List[Dict[str, Any]]:
        """执行全面风险计算"""
        try:
            check_results = []
            
            # 1. VaR计算检查
            var_check = await self._check_var_threshold(portfolio_id)
            if var_check:
                check_results.append(var_check)
            
            # 2. 集中度检查
            concentration_check = await self._check_concentration_risk(portfolio_id)
            if concentration_check:
                check_results.append(concentration_check)
            
            # 3. 波动率检查
            volatility_check = await self._check_volatility_risk(portfolio_id)
            if volatility_check:
                check_results.append(volatility_check)
            
            # 4. 回撤检查
            drawdown_check = await self._check_drawdown_risk(portfolio_id)
            if drawdown_check:
                check_results.append(drawdown_check)
            
            # 5. 杠杆检查
            leverage_check = await self._check_leverage_risk(portfolio_id)
            if leverage_check:
                check_results.append(leverage_check)
            
            return check_results
            
        except Exception as e:
            self.logger.error(f"全面风险计算失败: {e}")
            return []
    
    async def _perform_trend_analysis(self, portfolio_id: str) -> List[Dict[str, Any]]:
        """执行趋势分析"""
        try:
            if portfolio_id not in self.risk_history or len(self.risk_history[portfolio_id]) < self.trend_window_size:
                return []
            
            check_results = []
            
            # 获取历史风险数据
            history = list(self.risk_history[portfolio_id])[-self.trend_window_size:]
            
            # 分析VaR趋势
            var_trend = await self._analyze_var_trend(history)
            if var_trend:
                check_results.append(var_trend)
            
            # 分析波动率趋势
            vol_trend = await self._analyze_volatility_trend(history)
            if vol_trend:
                check_results.append(vol_trend)
            
            # 分析持仓集中度趋势
            concentration_trend = await self._analyze_concentration_trend(history)
            if concentration_trend:
                check_results.append(concentration_trend)
            
            return check_results
            
        except Exception as e:
            self.logger.error(f"趋势分析失败: {e}")
            return []
    
    async def _check_current_positions(self, portfolio_id: str) -> Optional[Dict[str, Any]]:
        """检查当前持仓状态"""
        try:
            # 获取实时持仓数据
            positions = await self._get_realtime_positions(portfolio_id)
            if not positions:
                return None
            
            # 检查持仓数量异常
            position_count = len(positions)
            if position_count > 100:  # 持仓过于分散
                return {
                    'check_type': 'position_count',
                    'status': CheckStatus.WARNING.value,
                    'risk_level': RiskLevel.MEDIUM.value,
                    'message': f'持仓数量过多: {position_count}',
                    'current_value': position_count,
                    'threshold': 100,
                    'details': {'position_count': position_count}
                }
            
            # 检查单一持仓过大
            total_value = sum(pos['market_value'] for pos in positions)
            if total_value > 0:
                max_position_pct = max(pos['market_value'] / total_value for pos in positions)
                
                if max_position_pct > 0.15:  # 单一持仓超过15%
                    max_symbol = max(positions, key=lambda x: x['market_value'])['symbol']
                    
                    return {
                        'check_type': 'single_position_risk',
                        'status': CheckStatus.WARNING.value,
                        'risk_level': RiskLevel.MEDIUM.value,
                        'message': f'单一持仓过大: {max_symbol} ({max_position_pct:.2%})',
                        'current_value': max_position_pct,
                        'threshold': 0.15,
                        'details': {
                            'symbol': max_symbol,
                            'position_pct': max_position_pct,
                            'total_value': total_value
                        }
                    }
            
            return None
            
        except Exception as e:
            self.logger.error(f"持仓检查失败: {e}")
            return None
    
    async def _check_current_pnl(self, portfolio_id: str) -> Optional[Dict[str, Any]]:
        """检查当前盈亏状态"""
        try:
            # 获取当日盈亏
            daily_pnl = await self._get_daily_pnl(portfolio_id)
            if daily_pnl is None:
                return None
            
            portfolio_value = await self._get_portfolio_value(portfolio_id)
            if portfolio_value <= 0:
                return None
            
            daily_pnl_pct = daily_pnl / portfolio_value
            
            # 检查日损失阈值
            daily_loss_threshold = -0.02  # -2%
            if daily_pnl_pct < daily_loss_threshold:
                risk_level = RiskLevel.HIGH if daily_pnl_pct < -0.05 else RiskLevel.MEDIUM
                
                return {
                    'check_type': 'daily_pnl',
                    'status': CheckStatus.FAILED.value if risk_level == RiskLevel.HIGH else CheckStatus.WARNING.value,
                    'risk_level': risk_level.value,
                    'message': f'当日损失过大: {daily_pnl_pct:.2%}',
                    'current_value': float(daily_pnl_pct),
                    'threshold': daily_loss_threshold,
                    'details': {
                        'daily_pnl': float(daily_pnl),
                        'daily_pnl_pct': float(daily_pnl_pct),
                        'portfolio_value': float(portfolio_value)
                    }
                }
            
            # 检查盈利过大(可能存在数据异常)
            if daily_pnl_pct > 0.1:  # 单日盈利超过10%
                return {
                    'check_type': 'daily_pnl',
                    'status': CheckStatus.WARNING.value,
                    'risk_level': RiskLevel.MEDIUM.value,
                    'message': f'单日盈利异常: {daily_pnl_pct:.2%} (请检查数据)',
                    'current_value': float(daily_pnl_pct),
                    'threshold': 0.1,
                    'details': {'unusual_gain': True, 'daily_pnl_pct': float(daily_pnl_pct)}
                }
            
            return None
            
        except Exception as e:
            self.logger.error(f"盈亏检查失败: {e}")
            return None
    
    async def _check_var_threshold(self, portfolio_id: str) -> Optional[Dict[str, Any]]:
        """检查VaR阈值"""
        try:
            # 计算当前VaR
            from L_SERVICE.risk_service.services.var_calculator import VarCalculatorService
            var_calculator = VarCalculatorService(self.config)
            
            var_result = await var_calculator.calculate_portfolio_var(portfolio_id)
            current_var_pct = var_result.get('var_pct', 0)
            
            # 检查VaR阈值
            var_threshold = self.risk_thresholds['var_threshold']
            if current_var_pct > var_threshold:
                risk_level = RiskLevel.HIGH if current_var_pct > var_threshold * 1.5 else RiskLevel.MEDIUM
                
                return {
                    'check_type': 'var_threshold',
                    'status': CheckStatus.WARNING.value,
                    'risk_level': risk_level.value,
                    'message': f'VaR超出阈值: {current_var_pct:.2%}',
                    'current_value': current_var_pct,
                    'threshold': var_threshold,
                    'details': {
                        'var_value': var_result.get('var_value', 0),
                        'calculation_method': var_result.get('calculation_method', 'unknown')
                    }
                }
            
            return None
            
        except Exception as e:
            self.logger.error(f"VaR阈值检查失败: {e}")
            return None
    
    async def _check_concentration_risk(self, portfolio_id: str) -> Optional[Dict[str, Any]]:
        """检查集中度风险"""
        try:
            # 获取持仓数据
            positions = await self._get_realtime_positions(portfolio_id)
            if not positions:
                return None
            
            total_value = sum(pos['market_value'] for pos in positions)
            if total_value <= 0:
                return None
            
            # 计算前十大持仓集中度
            position_values = [pos['market_value'] for pos in positions]
            position_values.sort(reverse=True)
            top10_value = sum(position_values[:10])
            top10_concentration = top10_value / total_value
            
            # 检查集中度阈值
            concentration_threshold = self.risk_thresholds['concentration_threshold']
            if top10_concentration > concentration_threshold:
                return {
                    'check_type': 'concentration_risk',
                    'status': CheckStatus.WARNING.value,
                    'risk_level': RiskLevel.MEDIUM.value,
                    'message': f'持仓集中度过高: {top10_concentration:.2%}',
                    'current_value': top10_concentration,
                    'threshold': concentration_threshold,
                    'details': {
                        'top10_value': top10_value,
                        'total_value': total_value,
                        'position_count': len(positions)
                    }
                }
            
            return None
            
        except Exception as e:
            self.logger.error(f"集中度风险检查失败: {e}")
            return None
    
    async def _check_liquidity_status(self, portfolio_id: str) -> Optional[Dict[str, Any]]:
        """检查流动性状态"""
        try:
            # 获取组合流动性评分
            liquidity_score = await self._calculate_portfolio_liquidity_score(portfolio_id)
            
            # 流动性评分过低
            if liquidity_score < 5.0:  # 0-10评分，5分以下为低流动性
                risk_level = RiskLevel.HIGH if liquidity_score < 3.0 else RiskLevel.MEDIUM
                
                return {
                    'check_type': 'liquidity_risk',
                    'status': CheckStatus.WARNING.value,
                    'risk_level': risk_level.value,
                    'message': f'组合流动性不足: {liquidity_score:.1f}/10',
                    'current_value': liquidity_score,
                    'threshold': 5.0,
                    'details': {'liquidity_score': liquidity_score}
                }
            
            return None
            
        except Exception as e:
            self.logger.error(f"流动性检查失败: {e}")
            return None
    
    async def _check_market_conditions(self) -> Optional[Dict[str, Any]]:
        """检查市场条件"""
        try:
            # 获取市场指数数据
            market_data = await self._get_market_indices_data()
            if not market_data:
                return None
            
            # 检查市场波动率
            market_volatility = market_data.get('volatility', 0)
            if market_volatility > 0.4:  # 市场波动率超过40%
                return {
                    'check_type': 'market_volatility',
                    'status': CheckStatus.WARNING.value,
                    'risk_level': RiskLevel.MEDIUM.value,
                    'message': f'市场波动率过高: {market_volatility:.2%}',
                    'current_value': market_volatility,
                    'threshold': 0.4,
                    'details': {'market_condition': 'high_volatility'}
                }
            
            # 检查市场流动性
            market_liquidity = market_data.get('liquidity_score', 10)
            if market_liquidity < 3.0:
                return {
                    'check_type': 'market_liquidity',
                    'status': CheckStatus.WARNING.value,
                    'risk_level': RiskLevel.MEDIUM.value,
                    'message': f'市场流动性不足: {market_liquidity:.1f}/10',
                    'current_value': market_liquidity,
                    'threshold': 3.0,
                    'details': {'market_condition': 'low_liquidity'}
                }
            
            return None
            
        except Exception as e:
            self.logger.error(f"市场条件检查失败: {e}")
            return None
    
    async def _analyze_var_trend(self, history: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        """分析VaR趋势"""
        try:
            var_values = []
            for entry in history:
                var_data = entry.get('risk_metrics', {}).get('var_95_1d')
                if var_data and 'var_pct' in var_data:
                    var_values.append(var_data['var_pct'])
            
            if len(var_values) < 10:
                return None
            
            # 计算趋势
            import numpy as np
            var_array = np.array(var_values)
            
            # 线性回归拟合趋势
            x = np.arange(len(var_array))
            slope, intercept = np.polyfit(x, var_array, 1)
            
            # 检查VaR上升趋势
            if slope > self.trend_alert_threshold / len(var_values):  # 归一化趋势阈值
                recent_var = var_array[-1]
                return {
                    'check_type': 'var_trend',
                    'status': CheckStatus.WARNING.value,
                    'risk_level': RiskLevel.MEDIUM.value,
                    'message': f'VaR呈上升趋势: 当前{recent_var:.2%}, 趋势斜率: {slope:.6f}',
                    'current_value': slope,
                    'threshold': self.trend_alert_threshold / len(var_values),
                    'details': {
                        'trend_slope': slope,
                        'recent_var': recent_var,
                        'trend_analysis_window': len(var_values)
                    }
                }
            
            return None
            
        except Exception as e:
            self.logger.error(f"VaR趋势分析失败: {e}")
            return None
    
    async def _process_check_results(self, portfolio_id: str, 
                                   check_results: List[Dict[str, Any]]) -> None:
        """处理检查结果"""
        try:
            if not check_results:
                return
            
            # 记录到风险历史
            risk_entry = {
                'portfolio_id': portfolio_id,
                'timestamp': datetime.now().isoformat(),
                'checks': {result['check_type']: result for result in check_results}
            }
            
            self.risk_history[portfolio_id].append(risk_entry)
            
            # 处理需要告警的结果
            for result in check_results:
                if result['status'] in [CheckStatus.FAILED.value, CheckStatus.WARNING.value]:
                    await self._handle_risk_alert(portfolio_id, result)
            
        except Exception as e:
            self.logger.error(f"处理检查结果失败: {e}")
    
    async def _handle_risk_alert(self, portfolio_id: str, 
                               check_result: Dict[str, Any]) -> None:
        """处理风险告警"""
        try:
            check_type = check_result['check_type']
            
            # 检查告警冷却
            alert_key = f"{portfolio_id}_{check_type}"
            if alert_key in self.last_alerts:
                time_since_last = (datetime.now() - self.last_alerts[alert_key]).seconds
                if time_since_last < self.alert_cooldown:
                    return  # 在冷却期内，不重复告警
            
            # 创建告警
            alert_level = AlertLevel.HIGH if check_result['risk_level'] == RiskLevel.HIGH.value else AlertLevel.WARNING
            
            # TODO: 调用告警服务创建告警
            # await self.alert_manager.create_alert(...)
            
            # 记录告警时间
            self.last_alerts[alert_key] = datetime.now()
            
            self.logger.warning(
                f"风险告警: {portfolio_id}, "
                f"类型: {check_type}, "
                f"级别: {check_result['risk_level']}, "
                f"消息: {check_result['message']}"
            )
            
        except Exception as e:
            self.logger.error(f"处理风险告警失败: {e}")
    
    # ==================== 数据获取方法 ====================
    
    async def _get_realtime_positions(self, portfolio_id: str) -> List[Dict[str, Any]]:
        """获取实时持仓数据"""
        # TODO: 从持仓服务获取实时数据
        return []
    
    async def _get_daily_pnl(self, portfolio_id: str) -> Optional[Decimal]:
        """获取当日盈亏"""
        # TODO: 从组合服务获取当日盈亏
        return Decimal('0')
    
    async def _get_portfolio_value(self, portfolio_id: str) -> Decimal:
        """获取组合价值"""
        # TODO: 从组合服务获取总价值
        return Decimal('1000000')
    
    async def _calculate_portfolio_liquidity_score(self, portfolio_id: str) -> float:
        """计算组合流动性评分"""
        # TODO: 根据持仓的流动性数据计算综合评分
        return 7.0  # 模拟评分
    
    async def _get_market_indices_data(self) -> Optional[Dict[str, Any]]:
        """获取市场指数数据"""
        # TODO: 从市场数据服务获取指数数据
        return {
            'volatility': 0.2,
            'liquidity_score': 8.0,
            'market_return': 0.01
        }
    
    async def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        try:
            return {
                'service': 'realtime_risk_service',
                'status': 'healthy',
                'active_monitoring_tasks': len(self.monitoring_tasks),
                'monitoring_interval': self.monitoring_interval,
                'risk_cache_size': sum(len(history) for history in self.risk_history.values()),
                'last_calculation_time': datetime.now().isoformat(),
                'timestamp': datetime.now().isoformat()
            }
        except Exception as e:
            return {
                'service': 'realtime_risk_service',
                'status': 'unhealthy',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
    
    async def shutdown(self) -> None:
        """优雅关闭"""
        try:
            self.logger.info("正在关闭实时风险监控服务")
            
            # 停止所有监控任务
            tasks_to_cancel = list(self.monitoring_tasks.values())
            for task in tasks_to_cancel:
                task.cancel()
            
            # 等待任务结束
            if tasks_to_cancel:
                await asyncio.gather(*tasks_to_cancel, return_exceptions=True)
            
            # 清理状态
            self.monitoring_tasks.clear()
            self.monitoring_status.clear()
            
            self.logger.info("实时风险监控服务已关闭")
            
        except Exception as e:
            self.logger.error(f"关闭实时风险监控服务失败: {e}")