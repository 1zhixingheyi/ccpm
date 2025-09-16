#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
压力测试情景模型(Scenario Models) - 监管合规风险情景
================================================

功能说明:
- 提供标准化的压力测试情景定义
- 支持监管要求的风险情景建模
- 包含市场风险、流动性风险、信用风险等多维度情景
- 符合银保监会、证监会等监管机构要求

架构设计:
- 基于Pydantic v2的数据模型
- 支持动态情景生成和参数调整
- 集成蒙特卡洛模拟和历史情景重演
- 提供情景相关性分析和组合情景构建

作者: Claude-07 (风控管理系统专家)
创建时间: 2025-08-29
版本: v1.0
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Union, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum
import numpy as np
import pandas as pd
from pydantic import BaseModel, Field, validator
import json
from pathlib import Path


class ScenarioType(str, Enum):
    """情景类型枚举"""
    MARKET_SHOCK = "market_shock"              # 市场冲击
    SECTOR_ROTATION = "sector_rotation"        # 板块轮动
    LIQUIDITY_CRISIS = "liquidity_crisis"      # 流动性危机
    INTEREST_RATE_SHOCK = "interest_rate_shock"  # 利率冲击
    CREDIT_EVENT = "credit_event"              # 信用事件
    VOLATILITY_SPIKE = "volatility_spike"      # 波动率激增
    CURRENCY_CRISIS = "currency_crisis"        # 货币危机
    BLACK_SWAN = "black_swan"                  # 黑天鹅事件
    REGULATORY_CHANGE = "regulatory_change"    # 监管变化
    GEOPOLITICAL_RISK = "geopolitical_risk"   # 地缘政治风险


class ScenarioSeverity(str, Enum):
    """情景严重程度枚举"""
    MILD = "mild"          # 轻微 (1-2个标准差)
    MODERATE = "moderate"  # 中度 (2-3个标准差)
    SEVERE = "severe"      # 严重 (3-4个标准差)
    EXTREME = "extreme"    # 极端 (>4个标准差)


class RegulatoryFramework(str, Enum):
    """监管框架枚举"""
    CBIRC = "cbirc"        # 银保监会
    CSRC = "csrc"          # 证监会
    PBOC = "pboc"          # 央行
    CIFIC = "cific"        # 保险业协会
    SAC = "sac"            # 证券业协会
    AMAC = "amac"          # 基金业协会


@dataclass
class MarketFactorShock:
    """市场因子冲击定义"""
    factor_name: str
    shock_magnitude: float          # 冲击幅度 (百分比)
    shock_direction: str = "down"   # 冲击方向: up/down/both
    probability: float = 0.05       # 发生概率
    persistence_days: int = 5       # 持续天数
    recovery_days: int = 20         # 恢复天数
    correlation_decay: float = 0.1  # 相关性衰减


class ScenarioParameters(BaseModel):
    """情景参数模型"""
    scenario_id: str = Field(description="情景唯一标识")
    scenario_name: str = Field(description="情景名称")
    scenario_type: ScenarioType = Field(description="情景类型")
    severity: ScenarioSeverity = Field(description="严重程度")
    regulatory_framework: Optional[RegulatoryFramework] = Field(description="监管框架")
    
    # 时间参数
    shock_duration_days: int = Field(default=5, description="冲击持续天数")
    recovery_duration_days: int = Field(default=20, description="恢复期天数")
    total_duration_days: int = Field(default=25, description="总持续天数")
    
    # 市场因子冲击
    market_shocks: Dict[str, float] = Field(default_factory=dict, description="市场因子冲击幅度")
    sector_shocks: Dict[str, float] = Field(default_factory=dict, description="行业因子冲击幅度")
    style_shocks: Dict[str, float] = Field(default_factory=dict, description="风格因子冲击幅度")
    
    # 风险因子变化
    volatility_multiplier: float = Field(default=2.0, description="波动率倍数")
    correlation_adjustment: float = Field(default=0.3, description="相关性调整")
    liquidity_impact: float = Field(default=-0.1, description="流动性影响")
    
    # 概率参数
    occurrence_probability: float = Field(default=0.05, description="发生概率")
    conditional_probability: Dict[str, float] = Field(default_factory=dict, description="条件概率")
    
    # 元数据
    description: str = Field(description="情景描述")
    data_source: str = Field(description="数据来源")
    last_updated: datetime = Field(default_factory=datetime.now, description="最后更新时间")
    
    @validator('occurrence_probability')
    def validate_probability(cls, v):
        if not 0 <= v <= 1:
            raise ValueError("概率必须在0-1之间")
        return v
        
    @validator('total_duration_days')
    def validate_duration(cls, v, values):
        shock_days = values.get('shock_duration_days', 0)
        recovery_days = values.get('recovery_duration_days', 0)
        if v != shock_days + recovery_days:
            values['total_duration_days'] = shock_days + recovery_days
        return values['total_duration_days']


class HistoricalScenario(BaseModel):
    """历史情景模型"""
    scenario_id: str = Field(description="历史情景标识")
    event_name: str = Field(description="事件名称")
    start_date: datetime = Field(description="开始日期")
    end_date: datetime = Field(description="结束日期")
    peak_date: datetime = Field(description="峰值日期")
    
    # 市场表现
    market_returns: Dict[str, float] = Field(description="市场收益率")
    sector_returns: Dict[str, float] = Field(description="行业收益率")
    volatility_changes: Dict[str, float] = Field(description="波动率变化")
    correlation_changes: Dict[str, float] = Field(description="相关性变化")
    
    # 经济指标
    economic_indicators: Dict[str, float] = Field(default_factory=dict, description="经济指标变化")
    
    # 情景特征
    max_drawdown: float = Field(description="最大回撤")
    recovery_time_days: int = Field(description="恢复时间(天)")
    affected_sectors: List[str] = Field(description="受影响行业")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class MonteCarloScenario(BaseModel):
    """蒙特卡洛情景模型"""
    scenario_id: str = Field(description="蒙特卡洛情景标识")
    simulation_method: str = Field(description="模拟方法")
    num_simulations: int = Field(default=10000, description="模拟次数")
    random_seed: Optional[int] = Field(description="随机种子")
    
    # 分布参数
    return_distributions: Dict[str, Dict] = Field(description="收益率分布参数")
    volatility_distributions: Dict[str, Dict] = Field(description="波动率分布参数")
    correlation_matrix: Optional[List[List[float]]] = Field(description="相关性矩阵")
    
    # 跳跃扩散参数
    jump_intensity: float = Field(default=0.1, description="跳跃强度")
    jump_magnitude_mean: float = Field(default=-0.05, description="跳跃幅度均值")
    jump_magnitude_std: float = Field(default=0.02, description="跳跃幅度标准差")
    
    # 政权转换参数
    regime_switching: bool = Field(default=False, description="是否包含政权转换")
    regime_probabilities: Optional[Dict[str, float]] = Field(description="政权转换概率")


class StressTestScenario(BaseModel):
    """压力测试情景模型"""
    scenario_id: str = Field(description="压力测试情景标识")
    test_name: str = Field(description="测试名称")
    test_type: str = Field(description="测试类型")
    regulatory_requirement: bool = Field(default=False, description="是否为监管要求")
    
    # 压力参数
    stress_factors: Dict[str, float] = Field(description="压力因子")
    factor_correlations: Dict[str, Dict[str, float]] = Field(default_factory=dict, description="因子相关性")
    
    # 时间序列
    shock_timeline: List[Dict[str, Any]] = Field(description="冲击时间序列")
    
    # 阈值设定
    loss_thresholds: Dict[str, float] = Field(description="损失阈值")
    liquidity_thresholds: Dict[str, float] = Field(description="流动性阈值")
    concentration_thresholds: Dict[str, float] = Field(description="集中度阈值")


class ScenarioModelManager:
    """情景模型管理器"""
    
    def __init__(self, config_path: Optional[Path] = None):
        """
        初始化情景模型管理器
        
        Args:
            config_path: 配置文件路径
        """
        self.logger = logging.getLogger(__name__)
        self.config_path = config_path or Path(__file__).parent / "scenario_config"
        self.config_path.mkdir(exist_ok=True)
        
        # 情景库
        self.scenario_library: Dict[str, ScenarioParameters] = {}
        self.historical_scenarios: Dict[str, HistoricalScenario] = {}
        self.stress_test_scenarios: Dict[str, StressTestScenario] = {}
        
        # 加载预定义情景
        self._initialize_default_scenarios()
        
    def _initialize_default_scenarios(self):
        """初始化默认情景"""
        
        # 1. 2015年股灾情景
        crash_2015 = ScenarioParameters(
            scenario_id="stock_crash_2015",
            scenario_name="2015年A股股灾",
            scenario_type=ScenarioType.MARKET_SHOCK,
            severity=ScenarioSeverity.EXTREME,
            regulatory_framework=RegulatoryFramework.CSRC,
            shock_duration_days=30,
            recovery_duration_days=90,
            market_shocks={
                "shanghai_composite": -0.45,
                "shenzhen_component": -0.42,
                "chinext": -0.50
            },
            sector_shocks={
                "technology": -0.55,
                "finance": -0.38,
                "manufacturing": -0.42,
                "real_estate": -0.48
            },
            volatility_multiplier=3.5,
            correlation_adjustment=0.6,
            liquidity_impact=-0.3,
            occurrence_probability=0.02,
            description="2015年6-9月A股市场大幅下跌情景重现",
            data_source="历史数据"
        )
        self.scenario_library["stock_crash_2015"] = crash_2015
        
        # 2. COVID-19疫情冲击情景
        covid_shock = ScenarioParameters(
            scenario_id="covid19_shock_2020",
            scenario_name="COVID-19疫情冲击",
            scenario_type=ScenarioType.BLACK_SWAN,
            severity=ScenarioSeverity.SEVERE,
            shock_duration_days=20,
            recovery_duration_days=60,
            market_shocks={
                "shanghai_composite": -0.25,
                "shenzhen_component": -0.22,
                "chinext": -0.18
            },
            sector_shocks={
                "tourism": -0.60,
                "aviation": -0.55,
                "retail": -0.45,
                "technology": 0.10,
                "healthcare": 0.15
            },
            volatility_multiplier=2.8,
            correlation_adjustment=0.4,
            liquidity_impact=-0.2,
            occurrence_probability=0.01,
            description="COVID-19疫情对A股市场的冲击情景",
            data_source="2020年1-3月历史数据"
        )
        self.scenario_library["covid19_shock_2020"] = covid_shock
        
        # 3. 利率冲击情景
        rate_shock = ScenarioParameters(
            scenario_id="interest_rate_shock",
            scenario_name="利率急升冲击",
            scenario_type=ScenarioType.INTEREST_RATE_SHOCK,
            severity=ScenarioSeverity.MODERATE,
            shock_duration_days=10,
            recovery_duration_days=30,
            market_shocks={
                "10y_treasury": 0.02,  # 10年期国债收益率上升200bp
                "money_market": 0.015  # 货币市场利率上升150bp
            },
            sector_shocks={
                "banks": -0.15,
                "insurance": -0.12,
                "real_estate": -0.25,
                "utilities": -0.08
            },
            style_shocks={
                "high_dividend": -0.10,
                "growth": -0.18,
                "value": -0.05
            },
            volatility_multiplier=1.8,
            correlation_adjustment=0.2,
            liquidity_impact=-0.05,
            occurrence_probability=0.15,
            description="货币政策紧缩导致的利率冲击情景",
            data_source="PBOC政策情景分析"
        )
        self.scenario_library["interest_rate_shock"] = rate_shock
        
        # 4. 流动性危机情景
        liquidity_crisis = ScenarioParameters(
            scenario_id="liquidity_crisis",
            scenario_name="流动性危机",
            scenario_type=ScenarioType.LIQUIDITY_CRISIS,
            severity=ScenarioSeverity.SEVERE,
            shock_duration_days=15,
            recovery_duration_days=45,
            market_shocks={
                "market_liquidity": -0.50,  # 市场流动性下降50%
                "bid_ask_spread": 2.0       # 买卖价差扩大2倍
            },
            sector_shocks={
                "small_cap": -0.30,
                "mid_cap": -0.20,
                "large_cap": -0.10
            },
            volatility_multiplier=2.5,
            correlation_adjustment=0.5,
            liquidity_impact=-0.5,
            occurrence_probability=0.05,
            description="系统性流动性短缺导致的市场冲击",
            data_source="历史流动性危机分析"
        )
        self.scenario_library["liquidity_crisis"] = liquidity_crisis
        
        # 5. 监管政策变化情景
        regulatory_change = ScenarioParameters(
            scenario_id="regulatory_tightening",
            scenario_name="监管政策收紧",
            scenario_type=ScenarioType.REGULATORY_CHANGE,
            severity=ScenarioSeverity.MODERATE,
            regulatory_framework=RegulatoryFramework.CSRC,
            shock_duration_days=3,
            recovery_duration_days=15,
            sector_shocks={
                "internet_finance": -0.25,
                "education": -0.30,
                "gaming": -0.20,
                "data_security": -0.15
            },
            volatility_multiplier=2.0,
            correlation_adjustment=0.3,
            occurrence_probability=0.20,
            description="监管政策收紧对相关行业的冲击",
            data_source="监管政策历史影响分析"
        )
        self.scenario_library["regulatory_tightening"] = regulatory_change
        
    async def get_scenario(self, scenario_id: str) -> Optional[ScenarioParameters]:
        """
        获取情景参数
        
        Args:
            scenario_id: 情景标识
            
        Returns:
            情景参数对象
        """
        return self.scenario_library.get(scenario_id)
        
    async def create_custom_scenario(
        self,
        scenario_params: Dict[str, Any]
    ) -> ScenarioParameters:
        """
        创建自定义情景
        
        Args:
            scenario_params: 情景参数字典
            
        Returns:
            创建的情景对象
        """
        try:
            scenario = ScenarioParameters(**scenario_params)
            self.scenario_library[scenario.scenario_id] = scenario
            
            # 持久化保存
            await self._save_scenario(scenario)
            
            self.logger.info(f"Created custom scenario: {scenario.scenario_id}")
            return scenario
            
        except Exception as e:
            self.logger.error(f"Failed to create custom scenario: {str(e)}")
            raise
            
    async def generate_monte_carlo_scenarios(
        self,
        base_scenario: ScenarioParameters,
        num_scenarios: int = 1000,
        variation_factor: float = 0.1
    ) -> List[ScenarioParameters]:
        """
        生成蒙特卡洛情景
        
        Args:
            base_scenario: 基础情景
            num_scenarios: 生成情景数量
            variation_factor: 变异因子
            
        Returns:
            生成的情景列表
        """
        scenarios = []
        
        try:
            np.random.seed(42)  # 设置随机种子以保证可复现性
            
            for i in range(num_scenarios):
                # 复制基础情景
                scenario_dict = base_scenario.dict()
                scenario_dict['scenario_id'] = f"{base_scenario.scenario_id}_mc_{i+1}"
                
                # 添加随机变异
                for shock_type in ['market_shocks', 'sector_shocks', 'style_shocks']:
                    if shock_type in scenario_dict and scenario_dict[shock_type]:
                        for key, value in scenario_dict[shock_type].items():
                            # 添加正态分布扰动
                            perturbation = np.random.normal(0, abs(value) * variation_factor)
                            scenario_dict[shock_type][key] = value + perturbation
                
                # 调整其他参数
                scenario_dict['volatility_multiplier'] *= (1 + np.random.normal(0, variation_factor))
                scenario_dict['correlation_adjustment'] *= (1 + np.random.normal(0, variation_factor))
                
                # 创建情景对象
                mc_scenario = ScenarioParameters(**scenario_dict)
                scenarios.append(mc_scenario)
                
            self.logger.info(f"Generated {num_scenarios} Monte Carlo scenarios")
            return scenarios
            
        except Exception as e:
            self.logger.error(f"Failed to generate Monte Carlo scenarios: {str(e)}")
            raise
            
    async def create_combined_scenario(
        self,
        scenario_ids: List[str],
        weights: List[float],
        combination_name: str
    ) -> ScenarioParameters:
        """
        创建组合情景
        
        Args:
            scenario_ids: 要组合的情景ID列表
            weights: 组合权重
            combination_name: 组合情景名称
            
        Returns:
            组合后的情景
        """
        if len(scenario_ids) != len(weights):
            raise ValueError("情景ID数量与权重数量不匹配")
            
        if abs(sum(weights) - 1.0) > 1e-6:
            raise ValueError("权重之和必须为1")
            
        try:
            # 获取基础情景
            base_scenarios = []
            for scenario_id in scenario_ids:
                scenario = await self.get_scenario(scenario_id)
                if scenario is None:
                    raise ValueError(f"未找到情景: {scenario_id}")
                base_scenarios.append(scenario)
            
            # 创建组合情景
            combined_dict = {
                'scenario_id': f"combined_{combination_name}",
                'scenario_name': f"组合情景: {combination_name}",
                'scenario_type': ScenarioType.BLACK_SWAN,  # 组合情景默认为黑天鹅
                'severity': ScenarioSeverity.SEVERE,
                'market_shocks': {},
                'sector_shocks': {},
                'style_shocks': {},
                'volatility_multiplier': 0,
                'correlation_adjustment': 0,
                'liquidity_impact': 0,
                'occurrence_probability': 0,
                'description': f"由 {', '.join(scenario_ids)} 组合而成",
                'data_source': "组合情景"
            }
            
            # 计算加权平均
            for i, (scenario, weight) in enumerate(zip(base_scenarios, weights)):
                # 合并市场冲击
                for key, value in scenario.market_shocks.items():
                    if key not in combined_dict['market_shocks']:
                        combined_dict['market_shocks'][key] = 0
                    combined_dict['market_shocks'][key] += value * weight
                
                # 合并行业冲击
                for key, value in scenario.sector_shocks.items():
                    if key not in combined_dict['sector_shocks']:
                        combined_dict['sector_shocks'][key] = 0
                    combined_dict['sector_shocks'][key] += value * weight
                
                # 合并风格冲击
                for key, value in scenario.style_shocks.items():
                    if key not in combined_dict['style_shocks']:
                        combined_dict['style_shocks'][key] = 0
                    combined_dict['style_shocks'][key] += value * weight
                
                # 加权其他参数
                combined_dict['volatility_multiplier'] += scenario.volatility_multiplier * weight
                combined_dict['correlation_adjustment'] += scenario.correlation_adjustment * weight
                combined_dict['liquidity_impact'] += scenario.liquidity_impact * weight
                combined_dict['occurrence_probability'] += scenario.occurrence_probability * weight
            
            # 创建组合情景对象
            combined_scenario = ScenarioParameters(**combined_dict)
            self.scenario_library[combined_scenario.scenario_id] = combined_scenario
            
            self.logger.info(f"Created combined scenario: {combination_name}")
            return combined_scenario
            
        except Exception as e:
            self.logger.error(f"Failed to create combined scenario: {str(e)}")
            raise
            
    async def get_regulatory_scenarios(
        self,
        framework: RegulatoryFramework
    ) -> List[ScenarioParameters]:
        """
        获取指定监管框架的情景
        
        Args:
            framework: 监管框架
            
        Returns:
            符合条件的情景列表
        """
        return [
            scenario for scenario in self.scenario_library.values()
            if scenario.regulatory_framework == framework
        ]
        
    async def validate_scenario(self, scenario: ScenarioParameters) -> Tuple[bool, List[str]]:
        """
        验证情景参数
        
        Args:
            scenario: 要验证的情景
            
        Returns:
            验证结果和错误信息列表
        """
        errors = []
        
        # 检查必要参数
        if not scenario.scenario_id:
            errors.append("缺少情景标识")
            
        if not scenario.scenario_name:
            errors.append("缺少情景名称")
            
        # 检查时间参数
        if scenario.shock_duration_days <= 0:
            errors.append("冲击持续天数必须大于0")
            
        if scenario.recovery_duration_days <= 0:
            errors.append("恢复期天数必须大于0")
            
        # 检查概率参数
        if not 0 <= scenario.occurrence_probability <= 1:
            errors.append("发生概率必须在0-1之间")
            
        # 检查冲击幅度合理性
        for shock_dict in [scenario.market_shocks, scenario.sector_shocks, scenario.style_shocks]:
            for key, value in shock_dict.items():
                if abs(value) > 0.8:  # 冲击幅度超过80%可能不合理
                    errors.append(f"{key}的冲击幅度{value:.1%}可能过大")
                    
        return len(errors) == 0, errors
        
    async def export_scenarios(self, export_path: Path, scenario_ids: List[str] = None):
        """
        导出情景到文件
        
        Args:
            export_path: 导出路径
            scenario_ids: 要导出的情景ID列表，None表示导出全部
        """
        try:
            scenarios_to_export = {}
            
            if scenario_ids is None:
                scenarios_to_export = self.scenario_library
            else:
                for scenario_id in scenario_ids:
                    if scenario_id in self.scenario_library:
                        scenarios_to_export[scenario_id] = self.scenario_library[scenario_id]
            
            # 转换为字典格式
            export_data = {
                scenario_id: scenario.dict() 
                for scenario_id, scenario in scenarios_to_export.items()
            }
            
            # 写入JSON文件
            with open(export_path, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, ensure_ascii=False, indent=2, default=str)
                
            self.logger.info(f"Exported {len(export_data)} scenarios to {export_path}")
            
        except Exception as e:
            self.logger.error(f"Failed to export scenarios: {str(e)}")
            raise
            
    async def import_scenarios(self, import_path: Path):
        """
        从文件导入情景
        
        Args:
            import_path: 导入文件路径
        """
        try:
            with open(import_path, 'r', encoding='utf-8') as f:
                import_data = json.load(f)
            
            imported_count = 0
            for scenario_id, scenario_dict in import_data.items():
                try:
                    scenario = ScenarioParameters(**scenario_dict)
                    self.scenario_library[scenario_id] = scenario
                    imported_count += 1
                except Exception as e:
                    self.logger.warning(f"Failed to import scenario {scenario_id}: {str(e)}")
                    
            self.logger.info(f"Imported {imported_count} scenarios from {import_path}")
            
        except Exception as e:
            self.logger.error(f"Failed to import scenarios: {str(e)}")
            raise
            
    async def _save_scenario(self, scenario: ScenarioParameters):
        """保存情景到配置文件"""
        try:
            scenario_file = self.config_path / f"{scenario.scenario_id}.json"
            with open(scenario_file, 'w', encoding='utf-8') as f:
                json.dump(scenario.dict(), f, ensure_ascii=False, indent=2, default=str)
        except Exception as e:
            self.logger.warning(f"Failed to save scenario {scenario.scenario_id}: {str(e)}")
            
    def get_all_scenario_ids(self) -> List[str]:
        """获取所有情景ID"""
        return list(self.scenario_library.keys())
        
    def get_scenarios_by_type(self, scenario_type: ScenarioType) -> List[ScenarioParameters]:
        """按类型获取情景"""
        return [
            scenario for scenario in self.scenario_library.values()
            if scenario.scenario_type == scenario_type
        ]
        
    def get_scenarios_by_severity(self, severity: ScenarioSeverity) -> List[ScenarioParameters]:
        """按严重程度获取情景"""
        return [
            scenario for scenario in self.scenario_library.values()
            if scenario.severity == severity
        ]


# 全局情景管理器实例
scenario_manager = ScenarioModelManager()


# 便捷函数
async def get_scenario_by_id(scenario_id: str) -> Optional[ScenarioParameters]:
    """根据ID获取情景"""
    return await scenario_manager.get_scenario(scenario_id)


async def create_market_crash_scenario(
    crash_magnitude: float = -0.3,
    recovery_days: int = 60
) -> ScenarioParameters:
    """创建市场崩盘情景"""
    scenario_params = {
        'scenario_id': f"market_crash_{abs(crash_magnitude):.0%}",
        'scenario_name': f"市场崩盘情景({crash_magnitude:.1%})",
        'scenario_type': ScenarioType.MARKET_SHOCK,
        'severity': ScenarioSeverity.SEVERE if abs(crash_magnitude) > 0.2 else ScenarioSeverity.MODERATE,
        'shock_duration_days': 5,
        'recovery_duration_days': recovery_days,
        'market_shocks': {
            'shanghai_composite': crash_magnitude,
            'shenzhen_component': crash_magnitude * 0.9,
            'chinext': crash_magnitude * 1.2
        },
        'volatility_multiplier': 3.0 if abs(crash_magnitude) > 0.3 else 2.0,
        'correlation_adjustment': 0.5,
        'liquidity_impact': crash_magnitude * 0.5,
        'description': f"模拟{crash_magnitude:.1%}幅度的市场崩盘情景",
        'data_source': '参数化生成'
    }
    
    return await scenario_manager.create_custom_scenario(scenario_params)


if __name__ == "__main__":
    # 示例用法
    import asyncio
    
    async def demo():
        # 获取预定义情景
        crash_scenario = await scenario_manager.get_scenario("stock_crash_2015")
        if crash_scenario:
            print(f"情景: {crash_scenario.scenario_name}")
            print(f"市场冲击: {crash_scenario.market_shocks}")
        
        # 创建自定义情景
        custom_scenario = await create_market_crash_scenario(-0.25, 45)
        print(f"自定义情景: {custom_scenario.scenario_name}")
        
        # 生成蒙特卡洛情景
        if crash_scenario:
            mc_scenarios = await scenario_manager.generate_monte_carlo_scenarios(
                crash_scenario, num_scenarios=10
            )
            print(f"生成了{len(mc_scenarios)}个蒙特卡洛情景")
        
        # 获取监管情景
        csrc_scenarios = await scenario_manager.get_regulatory_scenarios(
            RegulatoryFramework.CSRC
        )
        print(f"证监会相关情景数量: {len(csrc_scenarios)}")
    
    asyncio.run(demo())