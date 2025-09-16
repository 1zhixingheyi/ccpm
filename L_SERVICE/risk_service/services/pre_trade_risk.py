"""
事前风险控制服务
在交易执行前进行全面风险检查，确保订单符合风险限额要求
"""

import uuid
import asyncio
from typing import List, Dict, Optional, Any
from datetime import datetime
from decimal import Decimal

from L_SERVICE.base.services.base_service import BaseService
from L_SERVICE.risk_service.interfaces.risk_interface import RiskCheckResult, RiskLevel, CheckStatus
from L_SERVICE.risk_service.models.limit_models import PositionLimit, CapitalLimit, ConcentrationLimit


class PreTradeRiskService(BaseService):
    """
    事前风险控制服务
    
    核心功能：
    1. 订单级别风险检查
    2. 持仓限额验证
    3. 资金充足性检查
    4. 集中度风险控制
    5. 流动性风险评估
    """
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        
        # 检查器注册表
        self.checkers = {}
        
        # 配置参数
        self.enable_parallel_checks = config.get('enable_parallel_checks', True)
        self.fail_fast = config.get('fail_fast', False)  # 是否遇到失败立即返回
        self.check_timeout = config.get('check_timeout', 10.0)  # 检查超时时间(秒)
    
    async def initialize(self) -> None:
        """初始化事前风控服务"""
        try:
            # 注册风险检查器
            self._register_checkers()
            
            # 加载风险限额配置
            await self._load_limits()
            
            self.logger.info("事前风控服务初始化完成")
            
        except Exception as e:
            self.logger.error(f"事前风控服务初始化失败: {e}")
            raise
    
    def _register_checkers(self) -> None:
        """注册风险检查器"""
        self.checkers = {
            'position_limit': self._check_position_limit,
            'capital_limit': self._check_capital_limit,
            'concentration_limit': self._check_concentration_limit,
            'liquidity_risk': self._check_liquidity_risk,
            'leverage_limit': self._check_leverage_limit,
            'sector_limit': self._check_sector_limit,
            'risk_budget': self._check_risk_budget,
        }
    
    async def comprehensive_check(self, order_data: Dict[str, Any], 
                                check_id: str) -> List[RiskCheckResult]:
        """
        综合风险检查
        
        执行所有必要的风险检查项目
        """
        try:
            self.logger.info(f"开始综合风险检查: {check_id}")
            
            # 验证订单数据
            validated_order = await self._validate_order_data(order_data)
            
            # 准备检查任务
            check_tasks = []
            
            for check_name, check_func in self.checkers.items():
                if self.enable_parallel_checks:
                    # 并行执行检查
                    task = asyncio.create_task(
                        self._execute_check_with_timeout(
                            check_name, check_func, validated_order, check_id
                        )
                    )
                    check_tasks.append(task)
                else:
                    # 串行执行检查
                    result = await self._execute_check_with_timeout(
                        check_name, check_func, validated_order, check_id
                    )
                    
                    # 如果启用快速失败且检查失败
                    if self.fail_fast and result.status == CheckStatus.FAILED:
                        return [result]
                    
                    check_tasks.append(result)
            
            # 等待所有检查完成
            if self.enable_parallel_checks:
                check_results = await asyncio.gather(*check_tasks, return_exceptions=True)
                # 过滤异常结果
                valid_results = [
                    r for r in check_results 
                    if isinstance(r, RiskCheckResult)
                ]
            else:
                valid_results = check_tasks
            
            # 分析检查结果
            failed_count = sum(1 for r in valid_results if r.status == CheckStatus.FAILED)
            warning_count = sum(1 for r in valid_results if r.status == CheckStatus.WARNING)
            
            self.logger.info(
                f"综合风险检查完成: {check_id}, "
                f"总检查: {len(valid_results)}, "
                f"失败: {failed_count}, "
                f"警告: {warning_count}"
            )
            
            return valid_results
            
        except Exception as e:
            self.logger.error(f"综合风险检查异常: {e}")
            # 返回阻塞结果
            return [RiskCheckResult(
                check_type="system_error",
                status=CheckStatus.BLOCKED,
                risk_level=RiskLevel.CRITICAL,
                message=f"风险检查系统异常: {str(e)}",
                details={'error': str(e), 'check_id': check_id}
            )]
    
    async def _execute_check_with_timeout(self, check_name: str, check_func, 
                                        order_data: Dict[str, Any], 
                                        check_id: str) -> RiskCheckResult:
        """执行带超时的风险检查"""
        try:
            # 设置超时
            result = await asyncio.wait_for(
                check_func(order_data, check_id),
                timeout=self.check_timeout
            )
            return result
            
        except asyncio.TimeoutError:
            return RiskCheckResult(
                check_type=check_name,
                status=CheckStatus.BLOCKED,
                risk_level=RiskLevel.HIGH,
                message=f"风险检查超时: {check_name}",
                details={'timeout': self.check_timeout, 'check_id': check_id}
            )
        except Exception as e:
            return RiskCheckResult(
                check_type=check_name,
                status=CheckStatus.FAILED,
                risk_level=RiskLevel.HIGH,
                message=f"风险检查异常: {check_name} - {str(e)}",
                details={'error': str(e), 'check_id': check_id}
            )
    
    async def _check_position_limit(self, order_data: Dict[str, Any], 
                                  check_id: str) -> RiskCheckResult:
        """检查持仓限额"""
        try:
            symbol = order_data['symbol']
            quantity = Decimal(str(order_data['quantity']))
            side = order_data['side']  # 'buy' or 'sell'
            price = Decimal(str(order_data.get('price', 0)))
            
            # 获取持仓限额
            position_limit = await self._get_position_limit(symbol)
            if not position_limit:
                return RiskCheckResult(
                    check_type="position_limit",
                    status=CheckStatus.PASSED,
                    risk_level=RiskLevel.LOW,
                    message=f"未设置持仓限额: {symbol}",
                    details={'symbol': symbol}
                )
            
            # 获取当前持仓
            current_position = await self._get_current_position(symbol)
            current_quantity = current_position.get('quantity', 0)
            current_value = current_position.get('market_value', 0)
            
            # 计算订单后的持仓
            if side == 'buy':
                new_quantity = current_quantity + quantity
                new_value = current_value + (quantity * price)
            else:  # sell
                new_quantity = current_quantity - quantity  
                new_value = current_value - (quantity * price)
            
            # 检查持仓股数限制
            if position_limit.max_position_shares:
                if new_quantity > position_limit.max_position_shares:
                    return RiskCheckResult(
                        check_type="position_limit",
                        status=CheckStatus.FAILED,
                        risk_level=RiskLevel.HIGH,
                        message=f"超出持仓股数限制: {symbol}",
                        current_value=float(new_quantity),
                        threshold=float(position_limit.max_position_shares),
                        details={
                            'symbol': symbol,
                            'current_quantity': current_quantity,
                            'order_quantity': quantity,
                            'new_quantity': new_quantity,
                            'limit': position_limit.max_position_shares
                        }
                    )
            
            # 检查持仓价值限制
            if new_value > position_limit.max_position_value:
                return RiskCheckResult(
                    check_type="position_limit",
                    status=CheckStatus.FAILED,
                    risk_level=RiskLevel.HIGH,
                    message=f"超出持仓价值限制: {symbol}",
                    current_value=float(new_value),
                    threshold=float(position_limit.max_position_value),
                    details={
                        'symbol': symbol,
                        'current_value': current_value,
                        'order_value': quantity * price,
                        'new_value': new_value,
                        'limit': position_limit.max_position_value
                    }
                )
            
            # 检查持仓比例限制
            portfolio_value = await self._get_portfolio_value(order_data.get('portfolio_id'))
            if portfolio_value > 0:
                new_position_pct = new_value / portfolio_value
                
                if new_position_pct > position_limit.max_position_pct:
                    return RiskCheckResult(
                        check_type="position_limit",
                        status=CheckStatus.FAILED,
                        risk_level=RiskLevel.HIGH,
                        message=f"超出持仓比例限制: {symbol}",
                        current_value=float(new_position_pct),
                        threshold=float(position_limit.max_position_pct),
                        details={
                            'symbol': symbol,
                            'new_position_pct': new_position_pct,
                            'limit_pct': position_limit.max_position_pct,
                            'portfolio_value': portfolio_value
                        }
                    )
            
            # 软限额警告检查
            if position_limit.soft_limit and new_value > position_limit.soft_limit:
                return RiskCheckResult(
                    check_type="position_limit",
                    status=CheckStatus.WARNING,
                    risk_level=RiskLevel.MEDIUM,
                    message=f"接近持仓限额: {symbol}",
                    current_value=float(new_value),
                    threshold=float(position_limit.soft_limit),
                    details={'soft_limit_breach': True}
                )
            
            # 检查通过
            return RiskCheckResult(
                check_type="position_limit",
                status=CheckStatus.PASSED,
                risk_level=RiskLevel.LOW,
                message=f"持仓限额检查通过: {symbol}",
                current_value=float(new_value),
                threshold=float(position_limit.max_position_value),
                details={'utilization_rate': float(new_value / position_limit.max_position_value)}
            )
            
        except Exception as e:
            self.logger.error(f"持仓限额检查异常: {e}")
            return RiskCheckResult(
                check_type="position_limit",
                status=CheckStatus.BLOCKED,
                risk_level=RiskLevel.CRITICAL,
                message=f"持仓限额检查异常: {str(e)}",
                details={'error': str(e)}
            )
    
    async def _check_capital_limit(self, order_data: Dict[str, Any],
                                 check_id: str) -> RiskCheckResult:
        """检查资金充足性"""
        try:
            quantity = Decimal(str(order_data['quantity']))
            price = Decimal(str(order_data.get('price', 0)))
            side = order_data['side']
            
            # 只检查买入订单的资金充足性
            if side != 'buy':
                return RiskCheckResult(
                    check_type="capital_limit",
                    status=CheckStatus.PASSED,
                    risk_level=RiskLevel.LOW,
                    message="卖出订单无需资金检查",
                    details={'side': side}
                )
            
            # 计算所需资金
            required_capital = quantity * price
            
            # 获取资金限额
            capital_limit = await self._get_capital_limit(order_data.get('portfolio_id'))
            if not capital_limit:
                return RiskCheckResult(
                    check_type="capital_limit",
                    status=CheckStatus.WARNING,
                    risk_level=RiskLevel.MEDIUM,
                    message="未设置资金限额",
                    details={'required_capital': float(required_capital)}
                )
            
            # 检查可用资金
            if required_capital > capital_limit.available_capital:
                return RiskCheckResult(
                    check_type="capital_limit",
                    status=CheckStatus.FAILED,
                    risk_level=RiskLevel.HIGH,
                    message="资金不足",
                    current_value=float(required_capital),
                    threshold=float(capital_limit.available_capital),
                    details={
                        'required_capital': float(required_capital),
                        'available_capital': float(capital_limit.available_capital),
                        'shortfall': float(required_capital - capital_limit.available_capital)
                    }
                )
            
            # 检查日内限额
            if capital_limit.intraday_limit:
                new_intraday_used = capital_limit.intraday_used + required_capital
                if new_intraday_used > capital_limit.intraday_limit:
                    return RiskCheckResult(
                        check_type="capital_limit",
                        status=CheckStatus.FAILED,
                        risk_level=RiskLevel.MEDIUM,
                        message="超出日内资金限额",
                        current_value=float(new_intraday_used),
                        threshold=float(capital_limit.intraday_limit),
                        details={
                            'intraday_limit': float(capital_limit.intraday_limit),
                            'intraday_used': float(capital_limit.intraday_used),
                            'new_usage': float(new_intraday_used)
                        }
                    )
            
            # 检查通过
            return RiskCheckResult(
                check_type="capital_limit",
                status=CheckStatus.PASSED,
                risk_level=RiskLevel.LOW,
                message="资金充足性检查通过",
                current_value=float(required_capital),
                threshold=float(capital_limit.available_capital),
                details={
                    'utilization_rate': float(capital_limit.capital_utilization_rate),
                    'remaining_capital': float(capital_limit.available_capital - required_capital)
                }
            )
            
        except Exception as e:
            self.logger.error(f"资金限额检查异常: {e}")
            return RiskCheckResult(
                check_type="capital_limit",
                status=CheckStatus.BLOCKED,
                risk_level=RiskLevel.CRITICAL,
                message=f"资金限额检查异常: {str(e)}",
                details={'error': str(e)}
            )
    
    async def _check_concentration_limit(self, order_data: Dict[str, Any],
                                       check_id: str) -> RiskCheckResult:
        """检查集中度限制"""
        try:
            portfolio_id = order_data.get('portfolio_id')
            symbol = order_data['symbol']
            quantity = Decimal(str(order_data['quantity']))
            price = Decimal(str(order_data.get('price', 0)))
            side = order_data['side']
            
            # 获取组合总价值
            portfolio_value = await self._get_portfolio_value(portfolio_id)
            if portfolio_value <= 0:
                return RiskCheckResult(
                    check_type="concentration_limit",
                    status=CheckStatus.WARNING,
                    risk_level=RiskLevel.MEDIUM,
                    message="无法获取组合价值",
                    details={'portfolio_id': portfolio_id}
                )
            
            # 计算订单价值
            order_value = quantity * price
            
            # 获取当前持仓
            current_positions = await self._get_portfolio_positions(portfolio_id)
            
            # 模拟订单执行后的持仓
            simulated_positions = self._simulate_position_after_order(
                current_positions, symbol, quantity, price, side
            )
            
            # 计算新的集中度
            position_values = [p['market_value'] for p in simulated_positions]
            position_values.sort(reverse=True)
            
            # 前十大持仓集中度
            top10_value = sum(position_values[:10])
            top10_concentration = top10_value / portfolio_value
            
            # 获取集中度限额
            concentration_limit = await self._get_concentration_limit(portfolio_id)
            if concentration_limit and top10_concentration > concentration_limit.max_concentration_pct:
                return RiskCheckResult(
                    check_type="concentration_limit",
                    status=CheckStatus.FAILED,
                    risk_level=RiskLevel.HIGH,
                    message="超出集中度限制",
                    current_value=float(top10_concentration),
                    threshold=float(concentration_limit.max_concentration_pct),
                    details={
                        'top10_concentration': float(top10_concentration),
                        'limit': float(concentration_limit.max_concentration_pct),
                        'portfolio_value': float(portfolio_value),
                        'top10_value': float(top10_value)
                    }
                )
            
            # 单一股票集中度检查
            target_position = next(
                (p for p in simulated_positions if p['symbol'] == symbol), 
                None
            )
            
            if target_position:
                single_concentration = target_position['market_value'] / portfolio_value
                max_single_concentration = 0.1  # 默认单股不超过10%
                
                if concentration_limit and hasattr(concentration_limit, 'max_single_position_pct'):
                    max_single_concentration = float(concentration_limit.max_single_position_pct)
                
                if single_concentration > max_single_concentration:
                    return RiskCheckResult(
                        check_type="concentration_limit", 
                        status=CheckStatus.FAILED,
                        risk_level=RiskLevel.MEDIUM,
                        message=f"单股集中度过高: {symbol}",
                        current_value=single_concentration,
                        threshold=max_single_concentration,
                        details={
                            'symbol': symbol,
                            'position_value': target_position['market_value'],
                            'portfolio_value': float(portfolio_value),
                            'concentration': single_concentration
                        }
                    )
            
            # 检查通过
            return RiskCheckResult(
                check_type="concentration_limit",
                status=CheckStatus.PASSED,
                risk_level=RiskLevel.LOW,
                message="集中度检查通过",
                current_value=float(top10_concentration),
                threshold=float(concentration_limit.max_concentration_pct) if concentration_limit else 1.0,
                details={'top10_concentration': float(top10_concentration)}
            )
            
        except Exception as e:
            self.logger.error(f"集中度检查异常: {e}")
            return RiskCheckResult(
                check_type="concentration_limit",
                status=CheckStatus.BLOCKED,
                risk_level=RiskLevel.CRITICAL,
                message=f"集中度检查异常: {str(e)}",
                details={'error': str(e)}
            )
    
    async def _check_liquidity_risk(self, order_data: Dict[str, Any],
                                  check_id: str) -> RiskCheckResult:
        """检查流动性风险"""
        try:
            symbol = order_data['symbol']
            quantity = Decimal(str(order_data['quantity']))
            
            # 获取股票流动性数据
            liquidity_data = await self._get_symbol_liquidity(symbol)
            
            if not liquidity_data:
                return RiskCheckResult(
                    check_type="liquidity_risk",
                    status=CheckStatus.WARNING,
                    risk_level=RiskLevel.MEDIUM,
                    message=f"无法获取流动性数据: {symbol}",
                    details={'symbol': symbol}
                )
            
            # 平均日成交量
            avg_daily_volume = liquidity_data.get('avg_daily_volume', 0)
            order_value = quantity * Decimal(str(order_data.get('price', 0)))
            
            # 成交量占比检查
            if avg_daily_volume > 0:
                volume_impact = float(quantity / avg_daily_volume)
                
                # 如果订单量超过日均成交量的10%，视为流动性风险
                if volume_impact > 0.1:
                    return RiskCheckResult(
                        check_type="liquidity_risk",
                        status=CheckStatus.FAILED,
                        risk_level=RiskLevel.MEDIUM,
                        message=f"订单对流动性影响过大: {symbol}",
                        current_value=volume_impact,
                        threshold=0.1,
                        details={
                            'symbol': symbol,
                            'order_quantity': float(quantity),
                            'avg_daily_volume': avg_daily_volume,
                            'volume_impact': volume_impact
                        }
                    )
                elif volume_impact > 0.05:  # 5-10%发出警告
                    return RiskCheckResult(
                        check_type="liquidity_risk",
                        status=CheckStatus.WARNING,
                        risk_level=RiskLevel.MEDIUM,
                        message=f"订单可能影响流动性: {symbol}",
                        current_value=volume_impact,
                        threshold=0.05,
                        details={'volume_impact': volume_impact}
                    )
            
            # 买卖价差检查
            bid_ask_spread = liquidity_data.get('bid_ask_spread_pct', 0)
            if bid_ask_spread > 0.02:  # 价差超过2%
                return RiskCheckResult(
                    check_type="liquidity_risk",
                    status=CheckStatus.WARNING,
                    risk_level=RiskLevel.MEDIUM,
                    message=f"买卖价差过大: {symbol}",
                    current_value=bid_ask_spread,
                    threshold=0.02,
                    details={'bid_ask_spread': bid_ask_spread}
                )
            
            # 流动性检查通过
            return RiskCheckResult(
                check_type="liquidity_risk",
                status=CheckStatus.PASSED,
                risk_level=RiskLevel.LOW,
                message=f"流动性检查通过: {symbol}",
                details={
                    'volume_impact': volume_impact if 'volume_impact' in locals() else 0,
                    'bid_ask_spread': bid_ask_spread
                }
            )
            
        except Exception as e:
            self.logger.error(f"流动性检查异常: {e}")
            return RiskCheckResult(
                check_type="liquidity_risk",
                status=CheckStatus.BLOCKED,
                risk_level=RiskLevel.CRITICAL,
                message=f"流动性检查异常: {str(e)}",
                details={'error': str(e)}
            )
    
    async def _check_leverage_limit(self, order_data: Dict[str, Any],
                                  check_id: str) -> RiskCheckResult:
        """检查杠杆限制"""
        try:
            portfolio_id = order_data.get('portfolio_id')
            
            # 获取当前杠杆状态
            current_leverage = await self._get_current_leverage(portfolio_id)
            
            # 模拟订单后的杠杆变化
            simulated_leverage = await self._simulate_leverage_after_order(
                portfolio_id, order_data
            )
            
            # 获取杠杆限额
            leverage_limit = await self._get_leverage_limit(portfolio_id)
            max_leverage = leverage_limit.max_leverage_ratio if leverage_limit else Decimal('1.0')
            
            if simulated_leverage > max_leverage:
                return RiskCheckResult(
                    check_type="leverage_limit",
                    status=CheckStatus.FAILED,
                    risk_level=RiskLevel.HIGH,
                    message="超出杠杆限制",
                    current_value=float(simulated_leverage),
                    threshold=float(max_leverage),
                    details={
                        'current_leverage': float(current_leverage),
                        'simulated_leverage': float(simulated_leverage),
                        'max_leverage': float(max_leverage)
                    }
                )
            
            # 检查通过
            return RiskCheckResult(
                check_type="leverage_limit",
                status=CheckStatus.PASSED,
                risk_level=RiskLevel.LOW,
                message="杠杆限制检查通过",
                current_value=float(simulated_leverage),
                threshold=float(max_leverage),
                details={'leverage_utilization': float(simulated_leverage / max_leverage)}
            )
            
        except Exception as e:
            self.logger.error(f"杠杆限制检查异常: {e}")
            return RiskCheckResult(
                check_type="leverage_limit",
                status=CheckStatus.BLOCKED,
                risk_level=RiskLevel.CRITICAL,
                message=f"杠杆检查异常: {str(e)}",
                details={'error': str(e)}
            )
    
    async def _check_sector_limit(self, order_data: Dict[str, Any],
                                check_id: str) -> RiskCheckResult:
        """检查行业限制"""
        try:
            symbol = order_data['symbol'] 
            portfolio_id = order_data.get('portfolio_id')
            
            # 获取股票行业信息
            sector_info = await self._get_symbol_sector(symbol)
            if not sector_info:
                return RiskCheckResult(
                    check_type="sector_limit",
                    status=CheckStatus.PASSED,
                    risk_level=RiskLevel.LOW,
                    message=f"未找到行业信息: {symbol}",
                    details={'symbol': symbol}
                )
            
            sector_code = sector_info['sector_code']
            
            # 获取行业限额
            sector_limit = await self._get_sector_limit(portfolio_id, sector_code)
            if not sector_limit:
                return RiskCheckResult(
                    check_type="sector_limit",
                    status=CheckStatus.PASSED,
                    risk_level=RiskLevel.LOW,
                    message=f"未设置行业限额: {sector_info['sector_name']}",
                    details={'sector': sector_info['sector_name']}
                )
            
            # 计算订单后的行业配置
            current_sector_value = await self._get_sector_value(portfolio_id, sector_code)
            portfolio_value = await self._get_portfolio_value(portfolio_id)
            
            quantity = Decimal(str(order_data['quantity']))
            price = Decimal(str(order_data.get('price', 0)))
            side = order_data['side']
            
            order_value = quantity * price
            if side == 'buy':
                new_sector_value = current_sector_value + order_value
            else:
                new_sector_value = max(Decimal('0'), current_sector_value - order_value)
            
            new_sector_pct = new_sector_value / portfolio_value if portfolio_value > 0 else Decimal('0')
            
            # 检查行业比例限制
            if new_sector_pct > sector_limit.max_sector_pct:
                return RiskCheckResult(
                    check_type="sector_limit",
                    status=CheckStatus.FAILED,
                    risk_level=RiskLevel.MEDIUM,
                    message=f"超出行业配置限制: {sector_info['sector_name']}",
                    current_value=float(new_sector_pct),
                    threshold=float(sector_limit.max_sector_pct),
                    details={
                        'sector_name': sector_info['sector_name'],
                        'current_sector_pct': float(current_sector_value / portfolio_value) if portfolio_value > 0 else 0,
                        'new_sector_pct': float(new_sector_pct),
                        'limit_pct': float(sector_limit.max_sector_pct)
                    }
                )
            
            # 检查行业持仓数量限制
            if sector_limit.max_positions_per_sector:
                current_positions_count = await self._get_sector_position_count(portfolio_id, sector_code)
                
                if side == 'buy' and symbol not in [p['symbol'] for p in await self._get_portfolio_positions(portfolio_id)]:
                    # 新增持仓
                    new_positions_count = current_positions_count + 1
                    if new_positions_count > sector_limit.max_positions_per_sector:
                        return RiskCheckResult(
                            check_type="sector_limit",
                            status=CheckStatus.FAILED,
                            risk_level=RiskLevel.MEDIUM,
                            message=f"超出行业持仓数量限制: {sector_info['sector_name']}",
                            current_value=float(new_positions_count),
                            threshold=float(sector_limit.max_positions_per_sector),
                            details={
                                'current_count': current_positions_count,
                                'max_count': sector_limit.max_positions_per_sector
                            }
                        )
            
            # 检查通过
            return RiskCheckResult(
                check_type="sector_limit",
                status=CheckStatus.PASSED,
                risk_level=RiskLevel.LOW,
                message=f"行业限制检查通过: {sector_info['sector_name']}",
                current_value=float(new_sector_pct),
                threshold=float(sector_limit.max_sector_pct),
                details={'sector_utilization': float(new_sector_pct / sector_limit.max_sector_pct)}
            )
            
        except Exception as e:
            self.logger.error(f"行业限制检查异常: {e}")
            return RiskCheckResult(
                check_type="sector_limit",
                status=CheckStatus.BLOCKED,
                risk_level=RiskLevel.CRITICAL,
                message=f"行业限制检查异常: {str(e)}",
                details={'error': str(e)}
            )
    
    async def _check_risk_budget(self, order_data: Dict[str, Any],
                               check_id: str) -> RiskCheckResult:
        """检查风险预算"""
        try:
            portfolio_id = order_data.get('portfolio_id')
            
            # 获取当前风险预算使用情况
            risk_budget = await self._get_risk_budget(portfolio_id)
            if not risk_budget:
                return RiskCheckResult(
                    check_type="risk_budget",
                    status=CheckStatus.PASSED,
                    risk_level=RiskLevel.LOW,
                    message="未设置风险预算",
                    details={'portfolio_id': portfolio_id}
                )
            
            # 估算订单的风险预算消耗
            order_risk_consumption = await self._estimate_order_risk_consumption(order_data)
            
            # 检查风险预算是否充足
            remaining_budget = risk_budget.available_amount
            if order_risk_consumption > remaining_budget:
                return RiskCheckResult(
                    check_type="risk_budget",
                    status=CheckStatus.FAILED,
                    risk_level=RiskLevel.MEDIUM,
                    message="风险预算不足",
                    current_value=float(order_risk_consumption),
                    threshold=float(remaining_budget),
                    details={
                        'risk_consumption': float(order_risk_consumption),
                        'remaining_budget': float(remaining_budget),
                        'utilization_rate': float(risk_budget.capital_utilization_rate)
                    }
                )
            
            # 检查预算使用率预警
            new_utilization = (risk_budget.used_amount + order_risk_consumption) / risk_budget.allocated_amount
            if new_utilization > 0.8:  # 80%使用率预警
                return RiskCheckResult(
                    check_type="risk_budget",
                    status=CheckStatus.WARNING,
                    risk_level=RiskLevel.MEDIUM,
                    message="风险预算使用率较高",
                    current_value=float(new_utilization),
                    threshold=0.8,
                    details={'utilization_warning': True}
                )
            
            # 检查通过
            return RiskCheckResult(
                check_type="risk_budget",
                status=CheckStatus.PASSED,
                risk_level=RiskLevel.LOW,
                message="风险预算检查通过",
                details={'remaining_budget_pct': float(remaining_budget / risk_budget.allocated_amount)}
            )
            
        except Exception as e:
            self.logger.error(f"风险预算检查异常: {e}")
            return RiskCheckResult(
                check_type="risk_budget",
                status=CheckStatus.BLOCKED,
                risk_level=RiskLevel.CRITICAL,
                message=f"风险预算检查异常: {str(e)}",
                details={'error': str(e)}
            )
    
    # ==================== 辅助数据获取方法 ====================
    
    async def _get_position_limit(self, symbol: str) -> Optional[PositionLimit]:
        """获取持仓限额"""
        # TODO: 从限额管理器获取
        return None
    
    async def _get_capital_limit(self, portfolio_id: str) -> Optional[CapitalLimit]:
        """获取资金限额"""
        # TODO: 从限额管理器获取
        return None
    
    async def _get_concentration_limit(self, portfolio_id: str) -> Optional[ConcentrationLimit]:
        """获取集中度限额"""
        # TODO: 从限额管理器获取
        return None
    
    async def _get_current_position(self, symbol: str) -> Dict[str, Any]:
        """获取当前持仓"""
        # TODO: 从持仓服务获取
        return {'quantity': 0, 'market_value': 0}
    
    async def _get_portfolio_value(self, portfolio_id: str) -> Decimal:
        """获取组合总价值"""
        # TODO: 从组合服务获取
        return Decimal('0')
    
    async def _get_portfolio_positions(self, portfolio_id: str) -> List[Dict[str, Any]]:
        """获取组合持仓列表"""
        # TODO: 从持仓服务获取
        return []
    
    async def _validate_order_data(self, order_data: Dict[str, Any]) -> Dict[str, Any]:
        """验证订单数据完整性"""
        required_fields = ['symbol', 'quantity', 'side']
        for field in required_fields:
            if field not in order_data:
                raise ValueError(f"缺少必需字段: {field}")
        
        # 验证数据类型和范围
        if not isinstance(order_data['quantity'], (int, float, Decimal)) or order_data['quantity'] <= 0:
            raise ValueError("订单数量必须为正数")
        
        if order_data['side'] not in ['buy', 'sell']:
            raise ValueError("订单方向必须是buy或sell")
        
        return order_data
    
    async def _load_limits(self) -> None:
        """加载风险限额配置"""
        try:
            # 获取存储管理器
            storage_manager = await self._get_storage_manager()
            
            # 从数据库加载风险限额配置
            self.position_limits = await storage_manager.load_position_limits()
            self.capital_limits = await storage_manager.load_capital_limits()
            self.concentration_limits = await storage_manager.load_concentration_limits()
            self.sector_limits = await storage_manager.load_sector_limits()
            self.leverage_limits = await storage_manager.load_leverage_limits()
            
            # 初始化默认限额
            if not hasattr(self, 'position_limits'):
                self.position_limits = {}
            if not hasattr(self, 'capital_limits'):
                self.capital_limits = {}
            if not hasattr(self, 'concentration_limits'):
                self.concentration_limits = {}
                
            self.logger.info(f"风险限额配置加载完成: 持仓限额{len(self.position_limits)}个, "
                           f"资金限额{len(self.capital_limits)}个, "
                           f"集中度限额{len(self.concentration_limits)}个")
                           
        except Exception as e:
            self.logger.warning(f"风险限额配置加载失败: {e}, 使用默认配置")
            # 初始化空配置，使用默认值
            self.position_limits = {}
            self.capital_limits = {}
            self.concentration_limits = {}
    
    async def _get_position_limit(self, symbol: str) -> Optional[PositionLimit]:
        """获取持仓限额"""
        try:
            # 从缓存的限额配置获取
            if hasattr(self, 'position_limits') and symbol in self.position_limits:
                return self.position_limits[symbol]
            
            # 如果没有特定股票的限额，使用默认限额
            default_limit = getattr(self, 'default_position_limit', None)
            if default_limit:
                return default_limit
            
            # 创建默认限额
            return PositionLimit(
                symbol=symbol,
                max_position_shares=Decimal('100000'),  # 默认最多10万股
                max_position_value=Decimal('1000000'),  # 默认最大100万元
                max_position_pct=Decimal('0.10'),       # 默认最多10%
                soft_limit=Decimal('800000')            # 软限额80万元
            )
            
        except Exception as e:
            self.logger.error(f"获取持仓限额异常: {e}")
            return None
    
    async def _get_capital_limit(self, portfolio_id: str) -> Optional[CapitalLimit]:
        """获取资金限额"""
        try:
            # 从缓存的限额配置获取
            if hasattr(self, 'capital_limits') and portfolio_id in self.capital_limits:
                return self.capital_limits[portfolio_id]
            
            # 获取存储管理器并查询当前资金状况
            storage_manager = await self._get_storage_manager()
            portfolio_info = await storage_manager.get_portfolio_info(portfolio_id)
            
            if not portfolio_info:
                return None
                
            # 计算可用资金
            total_assets = Decimal(str(portfolio_info.get('total_assets', 0)))
            used_capital = Decimal(str(portfolio_info.get('used_capital', 0)))
            available_capital = total_assets - used_capital
            
            # 创建资金限额对象
            return CapitalLimit(
                portfolio_id=portfolio_id,
                total_capital=total_assets,
                available_capital=max(Decimal('0'), available_capital),
                used_capital=used_capital,
                intraday_limit=total_assets * Decimal('0.8'),  # 日内限额为总资产的80%
                intraday_used=Decimal('0'),  # 日内已用资金
                capital_utilization_rate=float(used_capital / total_assets) if total_assets > 0 else 0.0
            )
            
        except Exception as e:
            self.logger.error(f"获取资金限额异常: {e}")
            return None
    
    async def _get_concentration_limit(self, portfolio_id: str) -> Optional[ConcentrationLimit]:
        """获取集中度限额"""
        try:
            # 从缓存的限额配置获取
            if hasattr(self, 'concentration_limits') and portfolio_id in self.concentration_limits:
                return self.concentration_limits[portfolio_id]
            
            # 创建默认集中度限额
            return ConcentrationLimit(
                portfolio_id=portfolio_id,
                max_concentration_pct=Decimal('0.60'),      # 前十大持仓不超过60%
                max_single_position_pct=Decimal('0.10'),    # 单一持仓不超过10%
                max_sector_concentration=Decimal('0.30'),   # 单一行业不超过30%
                diversification_requirement=10,             # 至少分散持10只股票
                rebalance_threshold=Decimal('0.05')         # 5%偏离触发再平衡
            )
            
        except Exception as e:
            self.logger.error(f"获取集中度限额异常: {e}")
            return None
    
    async def _get_current_position(self, symbol: str) -> Dict[str, Any]:
        """获取当前持仓"""
        try:
            # 获取存储管理器
            storage_manager = await self._get_storage_manager()
            
            # 查询持仓数据
            position_data = await storage_manager.get_position_by_symbol(symbol)
            
            if position_data:
                return {
                    'quantity': position_data.get('quantity', 0),
                    'market_value': position_data.get('market_value', 0),
                    'avg_cost': position_data.get('avg_cost', 0),
                    'unrealized_pnl': position_data.get('unrealized_pnl', 0)
                }
            
            return {'quantity': 0, 'market_value': 0, 'avg_cost': 0, 'unrealized_pnl': 0}
            
        except Exception as e:
            self.logger.error(f"获取当前持仓异常: {e}")
            return {'quantity': 0, 'market_value': 0, 'avg_cost': 0, 'unrealized_pnl': 0}
    
    async def _get_portfolio_value(self, portfolio_id: str) -> Decimal:
        """获取组合总价值"""
        try:
            # 获取存储管理器
            storage_manager = await self._get_storage_manager()
            
            # 查询组合价值
            portfolio_info = await storage_manager.get_portfolio_info(portfolio_id)
            
            if portfolio_info:
                total_value = portfolio_info.get('total_assets', 0)
                return Decimal(str(total_value))
            
            return Decimal('0')
            
        except Exception as e:
            self.logger.error(f"获取组合价值异常: {e}")
            return Decimal('0')
    
    async def _get_portfolio_positions(self, portfolio_id: str) -> List[Dict[str, Any]]:
        """获取组合持仓列表"""
        try:
            # 获取存储管理器
            storage_manager = await self._get_storage_manager()
            
            # 查询组合持仓
            positions = await storage_manager.get_portfolio_positions(portfolio_id)
            
            return positions if positions else []
            
        except Exception as e:
            self.logger.error(f"获取组合持仓列表异常: {e}")
            return []
    
    # ==================== 其他辅助方法 ====================
    
    async def _get_storage_manager(self):
        """获取存储管理器"""
        try:
            # 导入存储适配器
            from ...portfolio_service.adapters.storage_adapter import PortfolioStorageAdapter
            
            # 获取或创建存储适配器实例
            if not hasattr(self, '_storage_adapter'):
                self._storage_adapter = PortfolioStorageAdapter(self.config)
                await self._storage_adapter.initialize()
            
            return self._storage_adapter
            
        except Exception as e:
            self.logger.error(f"获取存储管理器异常: {e}")
            raise
    
    def _simulate_position_after_order(self, positions: List[Dict], symbol: str, 
                                      quantity: Decimal, price: Decimal, side: str) -> List[Dict]:
        """模拟订单执行后的持仓状态"""
        simulated_positions = positions.copy()
        
        # 查找目标股票的持仓
        target_position = None
        target_index = -1
        
        for i, pos in enumerate(simulated_positions):
            if pos['symbol'] == symbol:
                target_position = pos.copy()
                target_index = i
                break
        
        # 计算新的持仓
        if side == 'buy':
            if target_position:
                # 增加持仓
                new_quantity = target_position['quantity'] + quantity
                new_market_value = new_quantity * price
                target_position['quantity'] = new_quantity
                target_position['market_value'] = new_market_value
                simulated_positions[target_index] = target_position
            else:
                # 新建持仓
                new_position = {
                    'symbol': symbol,
                    'quantity': quantity,
                    'market_value': quantity * price,
                    'avg_cost': price
                }
                simulated_positions.append(new_position)
        else:  # sell
            if target_position:
                # 减少持仓
                new_quantity = max(0, target_position['quantity'] - quantity)
                new_market_value = new_quantity * price
                target_position['quantity'] = new_quantity
                target_position['market_value'] = new_market_value
                simulated_positions[target_index] = target_position
        
        return simulated_positions
    
    async def _get_symbol_liquidity(self, symbol: str) -> Optional[Dict[str, Any]]:
        """获取股票流动性数据"""
        try:
            # 获取存储管理器
            storage_manager = await self._get_storage_manager()
            
            # 查询流动性数据
            liquidity_data = await storage_manager.get_symbol_liquidity(symbol)
            
            return liquidity_data
            
        except Exception as e:
            self.logger.error(f"获取股票流动性数据异常: {e}")
            return None
    
    async def _get_current_leverage(self, portfolio_id: str) -> Decimal:
        """获取当前杠杆率"""
        try:
            # 获取存储管理器
            storage_manager = await self._get_storage_manager()
            
            # 查询杠杆数据
            leverage_data = await storage_manager.get_portfolio_leverage(portfolio_id)
            
            if leverage_data:
                return Decimal(str(leverage_data.get('current_leverage', 1.0)))
            
            return Decimal('1.0')  # 默认无杠杆
            
        except Exception as e:
            self.logger.error(f"获取当前杠杆率异常: {e}")
            return Decimal('1.0')
    
    async def _simulate_leverage_after_order(self, portfolio_id: str, order_data: Dict[str, Any]) -> Decimal:
        """模拟订单后的杠杆变化"""
        try:
            current_leverage = await self._get_current_leverage(portfolio_id)
            
            # 简化的杠杆计算：假设订单对杠杆率影响较小
            # 实际实现需要更复杂的净资产和总资产计算
            
            return current_leverage
            
        except Exception as e:
            self.logger.error(f"模拟杠杆变化异常: {e}")
            return Decimal('1.0')
    
    async def _get_leverage_limit(self, portfolio_id: str):
        """获取杠杆限额"""
        try:
            # 从配置或数据库获取杠杆限额
            return type('LeverageLimit', (), {
                'max_leverage_ratio': Decimal('2.0')  # 默认最大2倍杠杆
            })()
            
        except Exception as e:
            self.logger.error(f"获取杠杆限额异常: {e}")
            return None
    
    async def _get_symbol_sector(self, symbol: str) -> Optional[Dict[str, str]]:
        """获取股票行业信息"""
        try:
            # 获取存储管理器
            storage_manager = await self._get_storage_manager()
            
            # 查询行业数据
            sector_data = await storage_manager.get_symbol_sector(symbol)
            
            return sector_data
            
        except Exception as e:
            self.logger.error(f"获取股票行业信息异常: {e}")
            return None
    
    async def _get_sector_limit(self, portfolio_id: str, sector_code: str):
        """获取行业限额"""
        try:
            # 从配置或数据库获取行业限额
            return type('SectorLimit', (), {
                'max_sector_pct': Decimal('0.30'),  # 默认单行业不超过30%
                'max_positions_per_sector': 10      # 默认单行业不超过10只股票
            })()
            
        except Exception as e:
            self.logger.error(f"获取行业限额异常: {e}")
            return None
    
    async def _get_sector_value(self, portfolio_id: str, sector_code: str) -> Decimal:
        """获取行业配置价值"""
        try:
            # 获取存储管理器
            storage_manager = await self._get_storage_manager()
            
            # 查询行业配置数据
            sector_value = await storage_manager.get_sector_value(portfolio_id, sector_code)
            
            return Decimal(str(sector_value)) if sector_value else Decimal('0')
            
        except Exception as e:
            self.logger.error(f"获取行业配置价值异常: {e}")
            return Decimal('0')
    
    async def _get_sector_position_count(self, portfolio_id: str, sector_code: str) -> int:
        """获取行业持仓数量"""
        try:
            # 获取存储管理器
            storage_manager = await self._get_storage_manager()
            
            # 查询行业持仓数量
            count = await storage_manager.get_sector_position_count(portfolio_id, sector_code)
            
            return count if count else 0
            
        except Exception as e:
            self.logger.error(f"获取行业持仓数量异常: {e}")
            return 0
    
    async def _get_risk_budget(self, portfolio_id: str):
        """获取风险预算"""
        try:
            # 从配置或数据库获取风险预算
            return type('RiskBudget', (), {
                'allocated_amount': Decimal('1000000'),    # 分配的风险预算
                'used_amount': Decimal('200000'),          # 已使用的风险预算
                'available_amount': Decimal('800000'),     # 可用风险预算
                'capital_utilization_rate': 0.2           # 资本利用率
            })()
            
        except Exception as e:
            self.logger.error(f"获取风险预算异常: {e}")
            return None
    
    async def _estimate_order_risk_consumption(self, order_data: Dict[str, Any]) -> Decimal:
        """估算订单的风险预算消耗"""
        try:
            # 简化的风险预算消耗计算
            quantity = Decimal(str(order_data['quantity']))
            price = Decimal(str(order_data.get('price', 0)))
            
            # 假设风险消耗与订单价值成正比，使用简单的比例系数
            order_value = quantity * price
            risk_consumption = order_value * Decimal('0.1')  # 假设风险消耗为订单价值的10%
            
            return risk_consumption
            
        except Exception as e:
            self.logger.error(f"估算订单风险消耗异常: {e}")
            return Decimal('0')