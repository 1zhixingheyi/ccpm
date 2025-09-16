"""
智能信号融合系统 - Phase 7 AI增强交易信号集成核心

Version: v1.0 - AI增强交易实施版
Created: 2025-08-31
Purpose: 多模型集成和智能信号融合系统

Description:
    智能信号融合系统，提供以下功能：
    - 多模型集成框架 (Stacking/Blending/Voting)
    - 动态权重分配算法
    - 模型置信度评估
    - 在线学习和模型更新
    - 信号质量监控
    - 自适应融合策略

Architecture: 五层架构 - L_SERVICE/ml_strategy_service
Dependencies: 
    - ML策略引擎
    - 特征工程平台
    - Phase 4-5 统一交易接口
"""

import asyncio
import logging
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple, Union, Callable
from decimal import Decimal
from enum import Enum
from dataclasses import dataclass, field
import warnings
from collections import deque, defaultdict
import json

# 机器学习库
from sklearn.ensemble import (
    VotingRegressor, VotingClassifier,
    StackingRegressor, StackingClassifier
)
from sklearn.linear_model import Ridge, LogisticRegression
from sklearn.model_selection import cross_val_score
from sklearn.metrics import mean_squared_error, accuracy_score, r2_score
import scipy.stats as stats
from scipy.optimize import minimize

from pydantic import BaseModel, Field

# 融合方法
class FusionMethod(str, Enum):
    """信号融合方法"""
    SIMPLE_AVERAGE = "simple_average"       # 简单平均
    WEIGHTED_AVERAGE = "weighted_average"   # 加权平均
    VOTING = "voting"                       # 投票法
    STACKING = "stacking"                  # Stacking集成
    BLENDING = "blending"                  # Blending集成
    BAYESIAN = "bayesian"                  # 贝叶斯融合
    ADAPTIVE = "adaptive"                  # 自适应融合
    CONFIDENCE_BASED = "confidence_based"   # 基于置信度融合

class WeightingScheme(str, Enum):
    """权重方案"""
    EQUAL = "equal"                        # 等权重
    PERFORMANCE_BASED = "performance_based" # 基于历史表现
    CONFIDENCE_BASED = "confidence_based"   # 基于置信度
    VOLATILITY_INVERSE = "volatility_inverse" # 反波动率加权
    SHARPE_RATIO = "sharpe_ratio"          # 基于夏普比率
    DECAY = "decay"                        # 时间衰减权重
    ADAPTIVE_LEARNING = "adaptive_learning" # 自适应学习权重

class SignalType(str, Enum):
    """信号类型"""
    DIRECTION = "direction"                # 方向信号 (买入/卖出)
    MAGNITUDE = "magnitude"                # 强度信号 (预测值)
    PROBABILITY = "probability"            # 概率信号 (0-1)
    RANKING = "ranking"                    # 排名信号
    CATEGORICAL = "categorical"            # 分类信号

class ModelSignal(BaseModel):
    """模型信号"""
    model_id: str
    model_name: str
    signal_type: SignalType
    signal_value: Union[float, int, str]
    confidence: float = Field(ge=0, le=1)
    timestamp: datetime = Field(default_factory=datetime.now)
    
    # 模型元信息
    model_performance: Optional[Dict[str, float]] = None
    feature_importance: Optional[Dict[str, float]] = None
    prediction_horizon: int = 1
    
    # 信号质量指标
    signal_strength: Optional[float] = None
    signal_consistency: Optional[float] = None

class FusedSignal(BaseModel):
    """融合信号"""
    symbol: str
    fusion_method: FusionMethod
    final_signal: Union[float, int, str]
    confidence: float = Field(ge=0, le=1)
    constituent_signals: List[ModelSignal]
    
    # 融合元信息
    fusion_weights: Dict[str, float]
    fusion_quality: float = Field(ge=0, le=1)
    consensus_level: float = Field(ge=0, le=1)  # 一致性程度
    
    timestamp: datetime = Field(default_factory=datetime.now)

class ModelPerformanceTracker:
    """模型性能跟踪器"""
    
    def __init__(self, window_size: int = 100):
        self.window_size = window_size
        self.performance_history: Dict[str, deque] = defaultdict(
            lambda: deque(maxlen=window_size)
        )
        self.prediction_history: Dict[str, deque] = defaultdict(
            lambda: deque(maxlen=window_size)
        )
        self.actual_history: deque = deque(maxlen=window_size)
        
    def add_prediction(self, model_id: str, prediction: float, actual: Optional[float] = None):
        """添加预测记录"""
        self.prediction_history[model_id].append({
            'prediction': prediction,
            'timestamp': datetime.now()
        })
        
        if actual is not None:
            self.actual_history.append(actual)
            
            # 计算最新性能
            if len(self.prediction_history[model_id]) > 0:
                recent_predictions = [p['prediction'] for p in self.prediction_history[model_id]]
                recent_actuals = list(self.actual_history)[-len(recent_predictions):]
                
                if len(recent_actuals) > 0:
                    mse = mean_squared_error(recent_actuals, recent_predictions[-len(recent_actuals):])
                    r2 = r2_score(recent_actuals, recent_predictions[-len(recent_actuals):]) if len(recent_actuals) > 1 else 0
                    
                    self.performance_history[model_id].append({
                        'mse': mse,
                        'r2': r2,
                        'timestamp': datetime.now()
                    })
    
    def get_recent_performance(self, model_id: str) -> Dict[str, float]:
        """获取最近性能"""
        if model_id not in self.performance_history or not self.performance_history[model_id]:
            return {'mse': float('inf'), 'r2': 0.0}
        
        recent_performance = self.performance_history[model_id][-1]
        return {
            'mse': recent_performance['mse'],
            'r2': recent_performance['r2']
        }
    
    def get_average_performance(self, model_id: str, window: int = 20) -> Dict[str, float]:
        """获取平均性能"""
        if model_id not in self.performance_history:
            return {'mse': float('inf'), 'r2': 0.0}
        
        recent_records = list(self.performance_history[model_id])[-window:]
        if not recent_records:
            return {'mse': float('inf'), 'r2': 0.0}
        
        avg_mse = np.mean([r['mse'] for r in recent_records])
        avg_r2 = np.mean([r['r2'] for r in recent_records])
        
        return {'mse': avg_mse, 'r2': avg_r2}

@dataclass
class DataResponse:
    """统一数据响应格式"""
    success: bool
    data: Any = None
    message: str = ""
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()

class IntelligentSignalFusion:
    """智能信号融合系统"""
    
    def __init__(self):
        """初始化智能信号融合系统"""
        self.logger = logging.getLogger(f"{__name__}.IntelligentSignalFusion")
        
        # 性能跟踪
        self.performance_tracker = ModelPerformanceTracker()
        
        # 信号缓存
        self.recent_signals: Dict[str, List[ModelSignal]] = defaultdict(list)
        self.fusion_history: List[FusedSignal] = []
        
        # 权重管理
        self.model_weights: Dict[str, float] = {}
        self.weight_update_frequency = 50  # 每50个信号更新一次权重
        self.signal_count = 0
        
        # 融合配置
        self.default_fusion_method = FusionMethod.ADAPTIVE
        self.min_models_for_fusion = 2
        self.confidence_threshold = 0.3
        
        # 自适应学习参数
        self.learning_rate = 0.01
        self.momentum = 0.9
        self.weight_momentum: Dict[str, float] = {}
        
        self.logger.info("智能信号融合系统初始化完成")
    
    async def initialize(self) -> DataResponse:
        """初始化融合系统"""
        try:
            self.logger.info("初始化智能信号融合系统...")
            
            # 初始化默认权重
            self.model_weights = {}
            
            self.logger.info("智能信号融合系统初始化成功")
            return DataResponse(True, message="信号融合系统初始化成功")
            
        except Exception as e:
            self.logger.error(f"信号融合系统初始化失败: {e}")
            return DataResponse(False, message=f"初始化失败: {e}")
    
    async def add_model_signal(
        self,
        model_signal: ModelSignal,
        symbol: str
    ) -> DataResponse:
        """添加模型信号"""
        try:
            # 验证信号质量
            if model_signal.confidence < self.confidence_threshold:
                self.logger.warning(f"信号置信度过低: {model_signal.confidence}")
                return DataResponse(False, message="信号置信度不足")
            
            # 添加到缓存
            self.recent_signals[symbol].append(model_signal)
            
            # 限制缓存大小
            max_cache_size = 1000
            if len(self.recent_signals[symbol]) > max_cache_size:
                self.recent_signals[symbol] = self.recent_signals[symbol][-max_cache_size:]
            
            # 更新性能跟踪
            self.performance_tracker.add_prediction(
                model_signal.model_id,
                float(model_signal.signal_value) if isinstance(model_signal.signal_value, (int, float)) else 0.0
            )
            
            self.signal_count += 1
            
            # 定期更新权重
            if self.signal_count % self.weight_update_frequency == 0:
                await self._update_model_weights(symbol)
            
            return DataResponse(True, message="模型信号添加成功")
            
        except Exception as e:
            self.logger.error(f"添加模型信号失败: {e}")
            return DataResponse(False, message=f"添加信号失败: {e}")
    
    async def fuse_signals(
        self,
        symbol: str,
        fusion_method: FusionMethod = None,
        time_window: timedelta = timedelta(minutes=5)
    ) -> DataResponse:
        """融合信号"""
        try:
            fusion_method = fusion_method or self.default_fusion_method
            
            # 获取时间窗口内的信号
            current_time = datetime.now()
            recent_signals = [
                signal for signal in self.recent_signals[symbol]
                if (current_time - signal.timestamp) <= time_window
            ]
            
            if len(recent_signals) < self.min_models_for_fusion:
                return DataResponse(
                    False, 
                    message=f"信号数量不足，需要至少 {self.min_models_for_fusion} 个信号"
                )
            
            # 按模型分组（取每个模型最新的信号）
            latest_signals_by_model = {}
            for signal in recent_signals:
                if (signal.model_id not in latest_signals_by_model or 
                    signal.timestamp > latest_signals_by_model[signal.model_id].timestamp):
                    latest_signals_by_model[signal.model_id] = signal
            
            model_signals = list(latest_signals_by_model.values())
            
            if len(model_signals) < self.min_models_for_fusion:
                return DataResponse(
                    False,
                    message=f"有效模型信号不足: {len(model_signals)}"
                )
            
            # 执行信号融合
            fused_signal = await self._execute_fusion(
                model_signals,
                symbol,
                fusion_method
            )
            
            if fused_signal:
                # 添加到历史记录
                self.fusion_history.append(fused_signal)
                
                # 限制历史记录大小
                if len(self.fusion_history) > 1000:
                    self.fusion_history = self.fusion_history[-1000:]
                
                self.logger.info(
                    f"信号融合完成: {symbol} - "
                    f"方法: {fusion_method}, 信号: {fused_signal.final_signal}, "
                    f"置信度: {fused_signal.confidence:.3f}"
                )
                
                return DataResponse(True, data=fused_signal, message="信号融合成功")
            else:
                return DataResponse(False, message="信号融合失败")
                
        except Exception as e:
            self.logger.error(f"信号融合失败: {e}")
            return DataResponse(False, message=f"融合失败: {e}")
    
    async def _execute_fusion(
        self,
        model_signals: List[ModelSignal],
        symbol: str,
        fusion_method: FusionMethod
    ) -> Optional[FusedSignal]:
        """执行具体的融合逻辑"""
        try:
            if fusion_method == FusionMethod.SIMPLE_AVERAGE:
                return await self._simple_average_fusion(model_signals, symbol)
            
            elif fusion_method == FusionMethod.WEIGHTED_AVERAGE:
                return await self._weighted_average_fusion(model_signals, symbol)
            
            elif fusion_method == FusionMethod.CONFIDENCE_BASED:
                return await self._confidence_based_fusion(model_signals, symbol)
            
            elif fusion_method == FusionMethod.ADAPTIVE:
                return await self._adaptive_fusion(model_signals, symbol)
            
            elif fusion_method == FusionMethod.BAYESIAN:
                return await self._bayesian_fusion(model_signals, symbol)
            
            elif fusion_method == FusionMethod.VOTING:
                return await self._voting_fusion(model_signals, symbol)
            
            else:
                self.logger.error(f"不支持的融合方法: {fusion_method}")
                return None
                
        except Exception as e:
            self.logger.error(f"执行融合失败: {e}")
            return None
    
    async def _simple_average_fusion(
        self,
        model_signals: List[ModelSignal],
        symbol: str
    ) -> FusedSignal:
        """简单平均融合"""
        numeric_signals = []
        valid_signals = []
        
        for signal in model_signals:
            if isinstance(signal.signal_value, (int, float)):
                numeric_signals.append(signal.signal_value)
                valid_signals.append(signal)
        
        if not numeric_signals:
            raise ValueError("没有有效的数值信号")
        
        # 计算简单平均
        final_signal = np.mean(numeric_signals)
        
        # 计算平均置信度
        avg_confidence = np.mean([s.confidence for s in valid_signals])
        
        # 计算一致性（标准差的倒数）
        signal_std = np.std(numeric_signals) if len(numeric_signals) > 1 else 0
        consensus_level = 1.0 / (1.0 + signal_std) if signal_std > 0 else 1.0
        
        # 等权重
        weights = {s.model_id: 1.0/len(valid_signals) for s in valid_signals}
        
        return FusedSignal(
            symbol=symbol,
            fusion_method=FusionMethod.SIMPLE_AVERAGE,
            final_signal=final_signal,
            confidence=avg_confidence,
            constituent_signals=valid_signals,
            fusion_weights=weights,
            fusion_quality=avg_confidence * consensus_level,
            consensus_level=consensus_level
        )
    
    async def _weighted_average_fusion(
        self,
        model_signals: List[ModelSignal],
        symbol: str
    ) -> FusedSignal:
        """加权平均融合"""
        numeric_signals = []
        valid_signals = []
        weights = []
        
        for signal in model_signals:
            if isinstance(signal.signal_value, (int, float)):
                numeric_signals.append(signal.signal_value)
                valid_signals.append(signal)
                
                # 获取模型权重
                model_weight = self.model_weights.get(signal.model_id, 1.0)
                weights.append(model_weight)
        
        if not numeric_signals:
            raise ValueError("没有有效的数值信号")
        
        # 权重归一化
        weights = np.array(weights)
        weights = weights / np.sum(weights)
        
        # 计算加权平均
        final_signal = np.average(numeric_signals, weights=weights)
        
        # 加权平均置信度
        avg_confidence = np.average([s.confidence for s in valid_signals], weights=weights)
        
        # 计算一致性
        weighted_mean = final_signal
        weighted_variance = np.average((np.array(numeric_signals) - weighted_mean)**2, weights=weights)
        consensus_level = 1.0 / (1.0 + np.sqrt(weighted_variance))
        
        # 权重字典
        weight_dict = {s.model_id: w for s, w in zip(valid_signals, weights)}
        
        return FusedSignal(
            symbol=symbol,
            fusion_method=FusionMethod.WEIGHTED_AVERAGE,
            final_signal=final_signal,
            confidence=avg_confidence,
            constituent_signals=valid_signals,
            fusion_weights=weight_dict,
            fusion_quality=avg_confidence * consensus_level,
            consensus_level=consensus_level
        )
    
    async def _confidence_based_fusion(
        self,
        model_signals: List[ModelSignal],
        symbol: str
    ) -> FusedSignal:
        """基于置信度的融合"""
        numeric_signals = []
        valid_signals = []
        confidences = []
        
        for signal in model_signals:
            if isinstance(signal.signal_value, (int, float)) and signal.confidence > 0:
                numeric_signals.append(signal.signal_value)
                valid_signals.append(signal)
                confidences.append(signal.confidence)
        
        if not numeric_signals:
            raise ValueError("没有有效的数值信号")
        
        # 使用置信度作为权重
        weights = np.array(confidences)
        weights = weights / np.sum(weights)
        
        # 计算加权平均
        final_signal = np.average(numeric_signals, weights=weights)
        
        # 置信度加权平均
        avg_confidence = np.average(confidences, weights=weights)
        
        # 基于置信度分布计算一致性
        confidence_std = np.std(confidences)
        consensus_level = 1.0 / (1.0 + confidence_std)
        
        weight_dict = {s.model_id: w for s, w in zip(valid_signals, weights)}
        
        return FusedSignal(
            symbol=symbol,
            fusion_method=FusionMethod.CONFIDENCE_BASED,
            final_signal=final_signal,
            confidence=avg_confidence,
            constituent_signals=valid_signals,
            fusion_weights=weight_dict,
            fusion_quality=avg_confidence * consensus_level,
            consensus_level=consensus_level
        )
    
    async def _adaptive_fusion(
        self,
        model_signals: List[ModelSignal],
        symbol: str
    ) -> FusedSignal:
        """自适应融合 - 结合历史表现和置信度"""
        numeric_signals = []
        valid_signals = []
        adaptive_weights = []
        
        for signal in model_signals:
            if isinstance(signal.signal_value, (int, float)):
                numeric_signals.append(signal.signal_value)
                valid_signals.append(signal)
                
                # 计算自适应权重
                # 结合历史表现、置信度和最近表现
                perf = self.performance_tracker.get_recent_performance(signal.model_id)
                
                # 基于R²的表现权重（R²越高权重越大）
                performance_weight = max(0.1, perf['r2']) if perf['r2'] > 0 else 0.1
                
                # 基于MSE的表现权重（MSE越小权重越大）
                mse_weight = 1.0 / (1.0 + perf['mse']) if perf['mse'] != float('inf') else 0.1
                
                # 置信度权重
                confidence_weight = signal.confidence
                
                # 综合权重 (表现40% + MSE权重30% + 置信度30%)
                adaptive_weight = (
                    performance_weight * 0.4 + 
                    mse_weight * 0.3 + 
                    confidence_weight * 0.3
                )
                
                adaptive_weights.append(adaptive_weight)
        
        if not numeric_signals:
            raise ValueError("没有有效的数值信号")
        
        # 权重归一化
        weights = np.array(adaptive_weights)
        weights = weights / np.sum(weights) if np.sum(weights) > 0 else np.ones_like(weights) / len(weights)
        
        # 计算加权平均
        final_signal = np.average(numeric_signals, weights=weights)
        
        # 自适应置信度计算
        avg_confidence = np.average([s.confidence for s in valid_signals], weights=weights)
        
        # 基于权重分散度计算一致性
        weight_entropy = -np.sum(weights * np.log(weights + 1e-8))  # 避免log(0)
        max_entropy = np.log(len(weights))
        consensus_level = 1.0 - (weight_entropy / max_entropy) if max_entropy > 0 else 1.0
        
        weight_dict = {s.model_id: w for s, w in zip(valid_signals, weights)}
        
        return FusedSignal(
            symbol=symbol,
            fusion_method=FusionMethod.ADAPTIVE,
            final_signal=final_signal,
            confidence=avg_confidence,
            constituent_signals=valid_signals,
            fusion_weights=weight_dict,
            fusion_quality=avg_confidence * consensus_level,
            consensus_level=consensus_level
        )
    
    async def _bayesian_fusion(
        self,
        model_signals: List[ModelSignal],
        symbol: str
    ) -> FusedSignal:
        """贝叶斯融合"""
        numeric_signals = []
        valid_signals = []
        precisions = []  # 精度 = 1/方差
        
        for signal in model_signals:
            if isinstance(signal.signal_value, (int, float)):
                numeric_signals.append(signal.signal_value)
                valid_signals.append(signal)
                
                # 估计信号精度（基于历史表现和置信度）
                perf = self.performance_tracker.get_recent_performance(signal.model_id)
                
                # 基于MSE的精度估计
                signal_variance = max(0.001, perf['mse'])  # 避免零方差
                precision = 1.0 / signal_variance
                
                # 结合置信度调整精度
                adjusted_precision = precision * signal.confidence
                precisions.append(adjusted_precision)
        
        if not numeric_signals:
            raise ValueError("没有有效的数值信号")
        
        # 贝叶斯加权平均
        total_precision = sum(precisions)
        weights = [p / total_precision for p in precisions]
        
        # 后验均值
        final_signal = np.average(numeric_signals, weights=weights)
        
        # 后验方差
        posterior_variance = 1.0 / total_precision
        
        # 置信度基于后验分布的确定性
        avg_confidence = min(1.0, 1.0 / (1.0 + posterior_variance))
        
        # 一致性基于精度的分布
        precision_std = np.std(precisions)
        precision_mean = np.mean(precisions)
        consensus_level = 1.0 / (1.0 + precision_std / precision_mean) if precision_mean > 0 else 0.5
        
        weight_dict = {s.model_id: w for s, w in zip(valid_signals, weights)}
        
        return FusedSignal(
            symbol=symbol,
            fusion_method=FusionMethod.BAYESIAN,
            final_signal=final_signal,
            confidence=avg_confidence,
            constituent_signals=valid_signals,
            fusion_weights=weight_dict,
            fusion_quality=avg_confidence * consensus_level,
            consensus_level=consensus_level
        )
    
    async def _voting_fusion(
        self,
        model_signals: List[ModelSignal],
        symbol: str
    ) -> FusedSignal:
        """投票融合 - 适用于分类信号"""
        # 将数值信号转换为分类信号（买入/卖出/持有）
        votes = {'buy': 0, 'sell': 0, 'hold': 0}
        valid_signals = []
        vote_weights = []
        
        for signal in model_signals:
            if isinstance(signal.signal_value, (int, float)):
                valid_signals.append(signal)
                weight = signal.confidence
                vote_weights.append(weight)
                
                # 简单的信号分类逻辑
                if signal.signal_value > 0.6:
                    votes['buy'] += weight
                elif signal.signal_value < 0.4:
                    votes['sell'] += weight
                else:
                    votes['hold'] += weight
            elif isinstance(signal.signal_value, str):
                valid_signals.append(signal)
                weight = signal.confidence
                vote_weights.append(weight)
                
                vote_key = signal.signal_value.lower()
                if vote_key in votes:
                    votes[vote_key] += weight
        
        if not valid_signals:
            raise ValueError("没有有效的投票信号")
        
        # 确定获胜的投票
        winner = max(votes, key=votes.get)
        winner_votes = votes[winner]
        total_votes = sum(votes.values())
        
        # 转换为数值信号
        signal_mapping = {'buy': 0.8, 'hold': 0.5, 'sell': 0.2}
        final_signal = signal_mapping.get(winner, 0.5)
        
        # 置信度基于投票比例
        confidence = winner_votes / total_votes if total_votes > 0 else 0.5
        
        # 一致性基于投票分散度
        vote_values = list(votes.values())
        vote_entropy = -sum(v/total_votes * np.log(v/total_votes + 1e-8) for v in vote_values if v > 0)
        max_entropy = np.log(len(votes))
        consensus_level = 1.0 - (vote_entropy / max_entropy) if max_entropy > 0 else 1.0
        
        # 构建权重字典
        weight_dict = {s.model_id: w/sum(vote_weights) for s, w in zip(valid_signals, vote_weights)}
        
        return FusedSignal(
            symbol=symbol,
            fusion_method=FusionMethod.VOTING,
            final_signal=final_signal,
            confidence=confidence,
            constituent_signals=valid_signals,
            fusion_weights=weight_dict,
            fusion_quality=confidence * consensus_level,
            consensus_level=consensus_level
        )
    
    async def _update_model_weights(self, symbol: str = None):
        """更新模型权重"""
        try:
            # 获取所有模型的最近表现
            model_performances = {}
            
            for model_id in self.performance_tracker.performance_history.keys():
                perf = self.performance_tracker.get_average_performance(model_id)
                model_performances[model_id] = perf
            
            if not model_performances:
                return
            
            # 基于表现计算新权重
            new_weights = {}
            
            for model_id, perf in model_performances.items():
                # 基于R²和MSE的综合评分
                r2_score = max(0, perf['r2'])  # R²可能为负
                mse_score = 1.0 / (1.0 + perf['mse']) if perf['mse'] != float('inf') else 0.1
                
                # 综合评分
                combined_score = r2_score * 0.6 + mse_score * 0.4
                new_weights[model_id] = max(0.1, combined_score)  # 最小权重0.1
            
            # 权重归一化
            total_weight = sum(new_weights.values())
            if total_weight > 0:
                for model_id in new_weights:
                    new_weights[model_id] /= total_weight
            
            # 使用动量更新权重
            for model_id, new_weight in new_weights.items():
                if model_id in self.model_weights:
                    # 动量更新
                    if model_id not in self.weight_momentum:
                        self.weight_momentum[model_id] = 0.0
                    
                    momentum_term = self.momentum * self.weight_momentum[model_id]
                    gradient_term = self.learning_rate * (new_weight - self.model_weights[model_id])
                    
                    self.weight_momentum[model_id] = momentum_term + gradient_term
                    self.model_weights[model_id] = max(0.01, 
                        self.model_weights[model_id] + self.weight_momentum[model_id]
                    )
                else:
                    # 新模型
                    self.model_weights[model_id] = new_weight
                    self.weight_momentum[model_id] = 0.0
            
            # 最终归一化
            total_weight = sum(self.model_weights.values())
            if total_weight > 0:
                for model_id in self.model_weights:
                    self.model_weights[model_id] /= total_weight
            
            self.logger.info(f"模型权重已更新: {self.model_weights}")
            
        except Exception as e:
            self.logger.error(f"更新模型权重失败: {e}")
    
    async def get_fusion_statistics(self, symbol: str = None) -> DataResponse:
        """获取融合统计信息"""
        try:
            # 过滤特定股票的融合历史
            if symbol:
                relevant_fusions = [f for f in self.fusion_history if f.symbol == symbol]
            else:
                relevant_fusions = self.fusion_history
            
            if not relevant_fusions:
                return DataResponse(False, message="没有融合历史数据")
            
            # 计算统计信息
            fusion_methods_used = {}
            avg_confidence = []
            avg_consensus = []
            quality_scores = []
            
            for fusion in relevant_fusions:
                # 融合方法统计
                method = fusion.fusion_method
                if method not in fusion_methods_used:
                    fusion_methods_used[method] = 0
                fusion_methods_used[method] += 1
                
                # 性能统计
                avg_confidence.append(fusion.confidence)
                avg_consensus.append(fusion.consensus_level)
                quality_scores.append(fusion.fusion_quality)
            
            statistics = {
                "total_fusions": len(relevant_fusions),
                "fusion_methods_used": fusion_methods_used,
                "average_confidence": np.mean(avg_confidence),
                "average_consensus": np.mean(avg_consensus),
                "average_quality": np.mean(quality_scores),
                "confidence_std": np.std(avg_confidence),
                "consensus_std": np.std(avg_consensus),
                "current_model_weights": self.model_weights.copy(),
                "active_models": len(self.model_weights),
                "symbol": symbol
            }
            
            return DataResponse(True, data=statistics, message="融合统计信息获取成功")
            
        except Exception as e:
            self.logger.error(f"获取融合统计失败: {e}")
            return DataResponse(False, message=f"统计失败: {e}")
    
    async def evaluate_fusion_quality(
        self,
        actual_values: List[float],
        time_window: timedelta = timedelta(hours=1)
    ) -> DataResponse:
        """评估融合质量"""
        try:
            if not actual_values or not self.fusion_history:
                return DataResponse(False, message="数据不足以评估")
            
            # 对齐融合信号和实际值
            current_time = datetime.now()
            recent_fusions = [
                f for f in self.fusion_history
                if (current_time - f.timestamp) <= time_window
            ]
            
            if len(recent_fusions) != len(actual_values):
                self.logger.warning(f"数据长度不匹配: {len(recent_fusions)} vs {len(actual_values)}")
                # 取较短的长度
                min_len = min(len(recent_fusions), len(actual_values))
                recent_fusions = recent_fusions[-min_len:]
                actual_values = actual_values[-min_len:]
            
            if not recent_fusions:
                return DataResponse(False, message="没有对应时间窗口的融合数据")
            
            # 提取预测值
            predictions = [float(f.final_signal) for f in recent_fusions]
            
            # 计算评估指标
            mse = mean_squared_error(actual_values, predictions)
            r2 = r2_score(actual_values, predictions) if len(actual_values) > 1 else 0
            
            # 计算方向准确率
            actual_directions = [1 if v > 0 else 0 for v in actual_values[1:]]
            pred_directions = [1 if p > 0.5 else 0 for p in predictions[1:]]
            
            direction_accuracy = accuracy_score(actual_directions, pred_directions) if len(actual_directions) > 0 else 0
            
            # 计算置信度校准
            confidences = [f.confidence for f in recent_fusions]
            avg_confidence = np.mean(confidences)
            confidence_std = np.std(confidences)
            
            # 按方法评估
            method_performance = {}
            for method in FusionMethod:
                method_fusions = [f for f in recent_fusions if f.fusion_method == method]
                if method_fusions:
                    method_predictions = [float(f.final_signal) for f in method_fusions]
                    method_actuals = actual_values[-len(method_predictions):]
                    
                    if len(method_actuals) > 0:
                        method_mse = mean_squared_error(method_actuals, method_predictions)
                        method_r2 = r2_score(method_actuals, method_predictions) if len(method_actuals) > 1 else 0
                        
                        method_performance[method] = {
                            'mse': method_mse,
                            'r2': method_r2,
                            'count': len(method_fusions)
                        }
            
            evaluation_result = {
                "overall_performance": {
                    "mse": mse,
                    "r2_score": r2,
                    "direction_accuracy": direction_accuracy,
                    "sample_size": len(predictions)
                },
                "confidence_analysis": {
                    "average_confidence": avg_confidence,
                    "confidence_std": confidence_std,
                    "confidence_range": [min(confidences), max(confidences)]
                },
                "method_performance": method_performance,
                "evaluation_period": {
                    "start": min(f.timestamp for f in recent_fusions).isoformat(),
                    "end": max(f.timestamp for f in recent_fusions).isoformat(),
                    "duration_minutes": time_window.total_seconds() / 60
                }
            }
            
            # 更新性能跟踪器
            for i, fusion in enumerate(recent_fusions):
                if i < len(actual_values):
                    for signal in fusion.constituent_signals:
                        self.performance_tracker.add_prediction(
                            signal.model_id,
                            float(signal.signal_value) if isinstance(signal.signal_value, (int, float)) else 0.0,
                            actual_values[i]
                        )
            
            return DataResponse(
                True,
                data=evaluation_result,
                message="融合质量评估完成"
            )
            
        except Exception as e:
            self.logger.error(f"融合质量评估失败: {e}")
            return DataResponse(False, message=f"评估失败: {e}")
    
    async def health_check(self) -> DataResponse:
        """健康检查"""
        try:
            health_status = {
                "fusion_system_status": "healthy",
                "total_signals_processed": self.signal_count,
                "active_models": len(self.model_weights),
                "fusion_history_size": len(self.fusion_history),
                "recent_signals_cache_size": {
                    symbol: len(signals) for symbol, signals in self.recent_signals.items()
                },
                "default_fusion_method": self.default_fusion_method,
                "weight_update_frequency": self.weight_update_frequency,
                "current_model_weights": self.model_weights.copy()
            }
            
            return DataResponse(True, data=health_status, message="信号融合系统运行正常")
            
        except Exception as e:
            return DataResponse(False, message=f"健康检查失败: {e}")