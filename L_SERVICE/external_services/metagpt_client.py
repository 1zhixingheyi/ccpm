#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
MetaGPT量化交易系统客户端
============================

用于与独立部署的MetaGPT量化交易系统进行通信的客户端接口。
MetaGPT服务部署在: E:\AI\code_2\lianghua\MetaGPT_QuantTrading\

Author: lianghuakaifa_v2 team
Created: 2025-09-02
Version: 1.0.0
"""

import asyncio
import sys
import os
from pathlib import Path
from typing import Dict, Any, Optional, List
from pydantic import BaseModel, Field
from datetime import datetime
import logging

# 添加MetaGPT路径
METAGPT_PATH = Path("E:/AI/code_2/lianghua/MetaGPT_QuantTrading")
sys.path.insert(0, str(METAGPT_PATH))

logger = logging.getLogger(__name__)


class StrategyRequest(BaseModel):
    """策略开发请求模型"""
    strategy_name: str = Field(..., description="策略名称")
    strategy_type: str = Field(..., description="策略类型")
    target_assets: List[str] = Field(..., description="目标资产列表")
    timeframe: str = Field(default="1d", description="时间周期")
    expected_return: float = Field(..., description="期望收益率")
    max_drawdown: float = Field(..., description="最大回撤")
    capital_requirement: float = Field(..., description="资金需求")
    risk_tolerance: str = Field(default="中等", description="风险承受能力")


class StrategyResponse(BaseModel):
    """策略开发响应模型"""
    success: bool = Field(..., description="是否成功")
    strategy_id: str = Field(..., description="策略ID")
    strategy_code: Optional[str] = Field(None, description="策略代码")
    backtest_results: Optional[Dict[str, Any]] = Field(None, description="回测结果")
    risk_assessment: Optional[Dict[str, Any]] = Field(None, description="风险评估")
    error_message: Optional[str] = Field(None, description="错误信息")
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")


class MetaGPTClient:
    """MetaGPT量化交易系统客户端"""
    
    def __init__(self, metagpt_path: Optional[str] = None):
        """
        初始化MetaGPT客户端
        
        Args:
            metagpt_path: MetaGPT服务路径，默认使用全局路径
        """
        self.metagpt_path = Path(metagpt_path) if metagpt_path else METAGPT_PATH
        self.is_connected = False
        self._validate_metagpt_installation()
    
    def _validate_metagpt_installation(self) -> None:
        """验证MetaGPT安装和配置"""
        integration_path = self.metagpt_path / "MetaGPT_Integration"
        
        if not integration_path.exists():
            logger.error(f"MetaGPT集成目录不存在: {integration_path}")
            raise FileNotFoundError(f"MetaGPT集成目录不存在: {integration_path}")
        
        required_files = [
            "metagpt_service/__init__.py",
            "metagpt_service/quantitative_roles.py",
            "metagpt_service/strategy_workflow.py",
            "demo_metagpt_integration.py"
        ]
        
        for file_path in required_files:
            full_path = integration_path / file_path
            if not full_path.exists():
                logger.warning(f"MetaGPT必需文件缺失: {full_path}")
        
        logger.info("MetaGPT客户端验证完成")
    
    async def connect(self) -> bool:
        """
        连接到MetaGPT服务
        
        Returns:
            bool: 连接是否成功
        """
        try:
            # 尝试导入MetaGPT集成模块
            integration_path = str(self.metagpt_path / "MetaGPT_Integration")
            if integration_path not in sys.path:
                sys.path.insert(0, integration_path)
            
            # 测试导入
            from metagpt_service import develop_quantitative_strategy
            
            self.is_connected = True
            logger.info("MetaGPT客户端连接成功")
            return True
            
        except ImportError as e:
            logger.error(f"MetaGPT服务连接失败: {e}")
            self.is_connected = False
            return False
        except Exception as e:
            logger.error(f"MetaGPT连接异常: {e}")
            self.is_connected = False
            return False
    
    async def develop_strategy(self, request: StrategyRequest) -> StrategyResponse:
        """
        开发量化交易策略
        
        Args:
            request: 策略开发请求
            
        Returns:
            StrategyResponse: 策略开发响应
        """
        if not self.is_connected:
            await self.connect()
        
        if not self.is_connected:
            return StrategyResponse(
                success=False,
                strategy_id="",
                error_message="MetaGPT服务连接失败"
            )
        
        try:
            # 导入MetaGPT策略开发函数
            from metagpt_service import develop_quantitative_strategy
            
            # 调用MetaGPT策略开发
            result = await develop_quantitative_strategy(
                strategy_name=request.strategy_name,
                strategy_type=request.strategy_type,
                target_assets=request.target_assets,
                timeframe=request.timeframe,
                expected_return=request.expected_return,
                max_drawdown=request.max_drawdown,
                capital_requirement=request.capital_requirement,
                risk_tolerance=request.risk_tolerance
            )
            
            return StrategyResponse(
                success=True,
                strategy_id=f"metagpt_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                strategy_code=result.get("strategy_code", ""),
                backtest_results=result.get("backtest_results", {}),
                risk_assessment=result.get("risk_assessment", {})
            )
            
        except Exception as e:
            logger.error(f"策略开发失败: {e}")
            return StrategyResponse(
                success=False,
                strategy_id="",
                error_message=str(e)
            )
    
    async def develop_czsc_strategy(self, 
                                  strategy_name: str,
                                  target_symbols: List[str],
                                  primary_timeframe: str = "30min",
                                  expected_return: float = 0.20,
                                  max_drawdown: float = 0.08) -> StrategyResponse:
        """
        开发CZSC缠论策略
        
        Args:
            strategy_name: 策略名称
            target_symbols: 目标股票代码列表
            primary_timeframe: 主要时间框架
            expected_return: 期望收益率
            max_drawdown: 最大回撤
            
        Returns:
            StrategyResponse: 策略开发响应
        """
        if not self.is_connected:
            await self.connect()
        
        if not self.is_connected:
            return StrategyResponse(
                success=False,
                strategy_id="",
                error_message="MetaGPT服务连接失败"
            )
        
        try:
            from metagpt_service import develop_czsc_strategy
            
            result = await develop_czsc_strategy(
                strategy_name=strategy_name,
                target_symbols=target_symbols,
                primary_timeframe=primary_timeframe,
                expected_return=expected_return,
                max_drawdown=max_drawdown
            )
            
            return StrategyResponse(
                success=True,
                strategy_id=f"czsc_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                strategy_code=result.get("strategy_code", ""),
                backtest_results=result.get("backtest_results", {}),
                risk_assessment=result.get("risk_assessment", {})
            )
            
        except Exception as e:
            logger.error(f"CZSC策略开发失败: {e}")
            return StrategyResponse(
                success=False,
                strategy_id="",
                error_message=str(e)
            )
    
    async def get_strategy_status(self, strategy_id: str) -> Dict[str, Any]:
        """
        获取策略状态
        
        Args:
            strategy_id: 策略ID
            
        Returns:
            Dict: 策略状态信息
        """
        return {
            "strategy_id": strategy_id,
            "status": "active" if self.is_connected else "disconnected",
            "last_update": datetime.now().isoformat(),
            "metagpt_path": str(self.metagpt_path)
        }
    
    async def list_available_strategies(self) -> List[Dict[str, Any]]:
        """
        列出可用的策略类型
        
        Returns:
            List: 可用策略类型列表
        """
        return [
            {
                "strategy_type": "多因子选股",
                "description": "基于多因子模型的股票选择策略",
                "suitable_for": ["股票", "ETF"],
                "timeframes": ["1d", "1w"]
            },
            {
                "strategy_type": "CZSC缠论",
                "description": "基于缠论的多级别分析策略",
                "suitable_for": ["股票", "期货"],
                "timeframes": ["30min", "1h", "4h", "1d"]
            },
            {
                "strategy_type": "动量反转",
                "description": "动量和反转信号结合策略",
                "suitable_for": ["股票", "指数"],
                "timeframes": ["15min", "30min", "1h"]
            },
            {
                "strategy_type": "统计套利",
                "description": "基于统计模型的套利策略",
                "suitable_for": ["股票配对", "期货跨期"],
                "timeframes": ["1min", "5min", "15min"]
            }
        ]
    
    def __del__(self):
        """析构函数"""
        if hasattr(self, 'metagpt_path'):
            logger.info(f"MetaGPT客户端关闭: {self.metagpt_path}")


# 全局MetaGPT客户端实例
_global_client: Optional[MetaGPTClient] = None


def get_metagpt_client() -> MetaGPTClient:
    """获取全局MetaGPT客户端实例"""
    global _global_client
    if _global_client is None:
        _global_client = MetaGPTClient()
    return _global_client


async def quick_develop_strategy(
    strategy_name: str,
    strategy_type: str,
    target_assets: List[str],
    expected_return: float = 0.15,
    max_drawdown: float = 0.08
) -> StrategyResponse:
    """
    快速策略开发接口
    
    Args:
        strategy_name: 策略名称
        strategy_type: 策略类型
        target_assets: 目标资产
        expected_return: 期望收益率
        max_drawdown: 最大回撤
        
    Returns:
        StrategyResponse: 策略开发结果
    """
    client = get_metagpt_client()
    
    request = StrategyRequest(
        strategy_name=strategy_name,
        strategy_type=strategy_type,
        target_assets=target_assets,
        expected_return=expected_return,
        max_drawdown=max_drawdown,
        capital_requirement=1000000  # 默认100万资金
    )
    
    return await client.develop_strategy(request)


# 使用示例
async def main():
    """使用示例"""
    print("MetaGPT量化交易系统客户端测试")
    
    # 创建客户端
    client = MetaGPTClient()
    
    # 连接服务
    connected = await client.connect()
    print(f"连接状态: {connected}")
    
    if connected:
        # 获取可用策略类型
        strategies = await client.list_available_strategies()
        print(f"可用策略类型: {len(strategies)}个")
        
        # 开发简单策略
        request = StrategyRequest(
            strategy_name="测试多因子策略",
            strategy_type="多因子选股",
            target_assets=["000001.SZ", "000002.SZ"],
            expected_return=0.15,
            max_drawdown=0.08,
            capital_requirement=1000000
        )
        
        response = await client.develop_strategy(request)
        print(f"策略开发结果: {response.success}")
        if response.success:
            print(f"策略ID: {response.strategy_id}")
        else:
            print(f"错误信息: {response.error_message}")


if __name__ == "__main__":
    asyncio.run(main())