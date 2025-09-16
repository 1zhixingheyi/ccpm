"""
基础策略引擎实现

提供策略引擎的基础实现和通用功能：
1. 策略初始化和配置管理
2. 数据获取和预处理
3. 信号生成基础框架
4. 错误处理和状态管理
"""

import asyncio
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
from abc import abstractmethod

from L_SERVICE.strategy_service.models.strategy_models import Strategy, TradingSignal, SignalType, StrategyType
from L_SERVICE.strategy_service.interfaces.strategy_interface import IStrategyEngine


class BaseStrategyEngine(IStrategyEngine):
    """基础策略引擎"""
    
    def __init__(self, strategy: Strategy):
        self.strategy = strategy
        self.logger = logging.getLogger(f"{__name__}.{strategy.name}")
        self.is_initialized = False
        
        # 数据缓存
        self._data_cache: Dict[str, Any] = {}
        self._last_update_time: Optional[datetime] = None
        
        # 执行状态
        self._last_signals: List[TradingSignal] = []
        self._execution_count = 0
    
    async def initialize(self, strategy: Strategy) -> None:
        """初始化策略引擎"""
        try:
            self.strategy = strategy
            
            # 验证策略配置
            await self.validate_parameters(strategy.parameters)
            
            # 初始化策略特定组件
            await self._initialize_strategy_components()
            
            # 预加载必要数据
            await self._preload_required_data()
            
            self.is_initialized = True
            self.logger.info(f"Strategy engine initialized: {strategy.name}")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize strategy engine: {e}")
            self.is_initialized = False
            raise
    
    async def generate_signals(self, market_data: Dict[str, Any]) -> List[TradingSignal]:
        """生成交易信号"""
        if not self.is_initialized:
            raise RuntimeError("Strategy engine not initialized")
        
        try:
            self._execution_count += 1
            
            # 数据预处理
            processed_data = await self._preprocess_market_data(market_data)
            
            # 生成信号
            signals = await self._execute_strategy_logic(processed_data)
            
            # 后处理信号
            processed_signals = await self._postprocess_signals(signals)
            
            # 更新缓存
            self._last_signals = processed_signals
            self._last_update_time = datetime.now()
            
            self.logger.debug(f"Generated {len(processed_signals)} signals")
            return processed_signals
            
        except Exception as e:
            self.logger.error(f"Signal generation failed: {e}")
            return []
    
    async def validate_parameters(self, parameters: Dict[str, Any]) -> bool:
        """验证策略参数"""
        try:
            # 基础参数验证
            required_params = await self._get_required_parameters()
            
            for param_name in required_params:
                if param_name not in parameters:
                    raise ValueError(f"Missing required parameter: {param_name}")
            
            # 参数范围验证
            await self._validate_parameter_ranges(parameters)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Parameter validation failed: {e}")
            return False
    
    async def get_required_data(self) -> Dict[str, Any]:
        """获取所需数据配置"""
        return {
            'symbols': self.strategy.universe,
            'frequency': self.strategy.frequency,
            'history_length': self.strategy.parameters.get('history_length', 250),
            'data_types': ['ohlcv', 'volume', 'indicators']
        }
    
    # 抽象方法 - 子类必须实现
    
    @abstractmethod
    async def _execute_strategy_logic(self, market_data: Dict[str, Any]) -> List[TradingSignal]:
        """执行策略逻辑 - 子类实现"""
        pass
    
    @abstractmethod
    async def _get_required_parameters(self) -> List[str]:
        """获取必需参数列表 - 子类实现"""
        pass
    
    # 可重写的方法
    
    async def _initialize_strategy_components(self) -> None:
        """初始化策略组件 - 子类可重写"""
        pass
    
    async def _preload_required_data(self) -> None:
        """预加载必要数据 - 子类可重写"""
        pass
    
    async def _preprocess_market_data(self, market_data: Dict[str, Any]) -> Dict[str, Any]:
        """预处理市场数据 - 子类可重写"""
        # 基础数据清洗
        processed = {}
        
        for symbol, data in market_data.items():
            if symbol in self.strategy.universe:
                # 数据有效性检查
                if self._is_valid_market_data(data):
                    processed[symbol] = data
        
        return processed
    
    async def _postprocess_signals(self, signals: List[TradingSignal]) -> List[TradingSignal]:
        """后处理信号 - 子类可重写"""
        processed_signals = []
        
        for signal in signals:
            # 添加策略信息
            signal.strategy_id = self.strategy.id
            signal.strategy_name = self.strategy.name
            
            # 应用风险控制
            if await self._apply_risk_controls(signal):
                processed_signals.append(signal)
        
        return processed_signals
    
    async def _validate_parameter_ranges(self, parameters: Dict[str, Any]) -> None:
        """验证参数范围 - 子类可重写"""
        # 通用范围检查
        for param_name, param_value in parameters.items():
            if isinstance(param_value, (int, float)):
                if param_name.endswith('_period') and param_value <= 0:
                    raise ValueError(f"Period parameter must be positive: {param_name}")
    
    def _is_valid_market_data(self, data: Any) -> bool:
        """检查市场数据有效性"""
        if data is None:
            return False
        
        # 检查数据结构
        if isinstance(data, dict):
            required_fields = ['timestamp', 'close']
            return all(field in data for field in required_fields)
        
        return True
    
    async def _apply_risk_controls(self, signal: TradingSignal) -> bool:
        """应用风险控制"""
        try:
            # 检查信号强度
            if signal.strength < 0.3:
                self.logger.debug(f"Signal rejected due to low strength: {signal.strength}")
                return False
            
            # 检查置信度
            if signal.confidence < 0.5:
                self.logger.debug(f"Signal rejected due to low confidence: {signal.confidence}")
                return False
            
            # 检查仓位限制
            if signal.position_size and signal.position_size > self.strategy.max_position_ratio:
                signal.position_size = self.strategy.max_position_ratio
                self.logger.debug(f"Position size adjusted to max ratio: {self.strategy.max_position_ratio}")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Risk control error: {e}")
            return False
    
    # 工具方法
    
    def get_engine_info(self) -> Dict[str, Any]:
        """获取引擎信息"""
        return {
            'engine_type': self.__class__.__name__,
            'strategy_id': self.strategy.id,
            'strategy_name': self.strategy.name,
            'strategy_type': self.strategy.strategy_type,
            'is_initialized': self.is_initialized,
            'execution_count': self._execution_count,
            'last_update_time': self._last_update_time,
            'last_signals_count': len(self._last_signals)
        }


class TechnicalAnalysisEngine(BaseStrategyEngine):
    """技术分析策略引擎"""
    
    async def _execute_strategy_logic(self, market_data: Dict[str, Any]) -> List[TradingSignal]:
        """技术分析策略逻辑"""
        signals = []
        
        for symbol, data in market_data.items():
            try:
                # 获取技术指标参数
                ma_short = self.strategy.parameters.get('ma_short_period', 5)
                ma_long = self.strategy.parameters.get('ma_long_period', 20)
                
                # 简化技术分析逻辑 (实际需要完整技术指标计算)
                if self._calculate_ma_crossover_signal(data, ma_short, ma_long):
                    signal = TradingSignal(
                        strategy_id=self.strategy.id,
                        symbol=symbol,
                        signal_type=SignalType.BUY,
                        confidence=0.75,
                        strength=0.8,
                        strategy_name=self.strategy.name,
                        trigger_conditions={
                            'ma_short': ma_short,
                            'ma_long': ma_long,
                            'signal_type': 'ma_crossover'
                        }
                    )
                    signals.append(signal)
                    
            except Exception as e:
                self.logger.error(f"Technical analysis error for {symbol}: {e}")
        
        return signals
    
    async def _get_required_parameters(self) -> List[str]:
        """获取必需参数"""
        return ['ma_short_period', 'ma_long_period']
    
    def _calculate_ma_crossover_signal(self, data: Dict[str, Any], 
                                     short_period: int, long_period: int) -> bool:
        """计算移动平均线交叉信号"""
        # 简化实现，实际需要完整的技术指标库
        return True


class QuantitativeEngine(BaseStrategyEngine):
    """量化策略引擎"""
    
    async def _execute_strategy_logic(self, market_data: Dict[str, Any]) -> List[TradingSignal]:
        """量化策略逻辑"""
        signals = []
        
        for symbol, data in market_data.items():
            try:
                # 获取量化模型参数
                model_type = self.strategy.parameters.get('model_type', 'linear')
                threshold = self.strategy.parameters.get('signal_threshold', 0.6)
                
                # 模拟量化模型预测 (实际需要机器学习模型)
                prediction_score = await self._run_quantitative_model(data, model_type)
                
                if prediction_score > threshold:
                    signal = TradingSignal(
                        strategy_id=self.strategy.id,
                        symbol=symbol,
                        signal_type=SignalType.BUY if prediction_score > 0.7 else SignalType.HOLD,
                        confidence=prediction_score,
                        strength=min(prediction_score * 1.2, 1.0),
                        strategy_name=self.strategy.name,
                        trigger_conditions={
                            'model_type': model_type,
                            'prediction_score': prediction_score,
                            'threshold': threshold
                        }
                    )
                    signals.append(signal)
                    
            except Exception as e:
                self.logger.error(f"Quantitative analysis error for {symbol}: {e}")
        
        return signals
    
    async def _get_required_parameters(self) -> List[str]:
        """获取必需参数"""
        return ['model_type', 'signal_threshold']
    
    async def _run_quantitative_model(self, data: Dict[str, Any], model_type: str) -> float:
        """运行量化模型"""
        # 模拟模型预测，实际需要加载训练好的模型
        return 0.75


class CZSCEngine(BaseStrategyEngine):
    """缠中说禅策略引擎"""
    
    async def _execute_strategy_logic(self, market_data: Dict[str, Any]) -> List[TradingSignal]:
        """缠中说禅策略逻辑"""
        signals = []
        
        for symbol, data in market_data.items():
            try:
                # 获取CZSC参数
                bi_len = self.strategy.parameters.get('bi_len', 7)
                xd_len = self.strategy.parameters.get('xd_len', 3)
                
                # 简化CZSC逻辑 (实际需要集成CZSC库)
                if await self._analyze_czsc_pattern(data, bi_len, xd_len):
                    signal = TradingSignal(
                        strategy_id=self.strategy.id,
                        symbol=symbol,
                        signal_type=SignalType.BUY,
                        confidence=0.8,
                        strength=0.85,
                        strategy_name=self.strategy.name,
                        trigger_conditions={
                            'bi_len': bi_len,
                            'xd_len': xd_len,
                            'pattern': 'czsc_buy_point'
                        }
                    )
                    signals.append(signal)
                    
            except Exception as e:
                self.logger.error(f"CZSC analysis error for {symbol}: {e}")
        
        return signals
    
    async def _get_required_parameters(self) -> List[str]:
        """获取必需参数"""
        return ['bi_len', 'xd_len']
    
    async def _analyze_czsc_pattern(self, data: Dict[str, Any], 
                                  bi_len: int, xd_len: int) -> bool:
        """分析缠中说禅模式"""
        # 简化实现，实际需要完整的CZSC算法
        return True


class MachineLearningEngine(BaseStrategyEngine):
    """机器学习策略引擎"""
    
    def __init__(self, strategy: Strategy):
        super().__init__(strategy)
        self._model = None
        self._feature_extractor = None
    
    async def _initialize_strategy_components(self) -> None:
        """初始化ML组件"""
        # 加载训练好的模型
        await self._load_model()
        
        # 初始化特征提取器
        await self._initialize_feature_extractor()
    
    async def _execute_strategy_logic(self, market_data: Dict[str, Any]) -> List[TradingSignal]:
        """机器学习策略逻辑"""
        signals = []
        
        if not self._model:
            self.logger.warning("ML model not loaded")
            return signals
        
        for symbol, data in market_data.items():
            try:
                # 特征提取
                features = await self._extract_features(data)
                
                if features is None:
                    continue
                
                # 模型预测
                prediction = await self._predict(features)
                
                # 生成信号
                if prediction['confidence'] > self.strategy.parameters.get('confidence_threshold', 0.7):
                    signal = TradingSignal(
                        strategy_id=self.strategy.id,
                        symbol=symbol,
                        signal_type=SignalType.BUY if prediction['direction'] > 0 else SignalType.SELL,
                        confidence=prediction['confidence'],
                        strength=prediction['strength'],
                        strategy_name=self.strategy.name,
                        trigger_conditions={
                            'model_prediction': prediction,
                            'features': features
                        }
                    )
                    signals.append(signal)
                    
            except Exception as e:
                self.logger.error(f"ML prediction error for {symbol}: {e}")
        
        return signals
    
    async def _get_required_parameters(self) -> List[str]:
        """获取必需参数"""
        return ['model_path', 'confidence_threshold', 'feature_config']
    
    async def _load_model(self) -> None:
        """加载ML模型"""
        model_path = self.strategy.parameters.get('model_path')
        if model_path:
            # 实际需要加载具体的ML模型
            self._model = {'type': 'placeholder', 'path': model_path}
    
    async def _initialize_feature_extractor(self) -> None:
        """初始化特征提取器"""
        feature_config = self.strategy.parameters.get('feature_config', {})
        # 实际需要根据配置初始化特征提取器
        self._feature_extractor = feature_config
    
    async def _extract_features(self, data: Dict[str, Any]) -> Optional[Dict[str, float]]:
        """提取特征"""
        # 简化特征提取，实际需要完整的特征工程
        if 'close' in data:
            return {
                'price_change': 0.01,
                'volume_ratio': 1.2,
                'volatility': 0.15
            }
        return None
    
    async def _predict(self, features: Dict[str, float]) -> Dict[str, float]:
        """模型预测"""
        # 模拟预测结果，实际需要调用训练好的模型
        return {
            'direction': 1.0,
            'confidence': 0.75,
            'strength': 0.8
        }


class StrategyEngineFactory:
    """策略引擎工厂"""
    
    _engine_map = {
        StrategyType.TECHNICAL: TechnicalAnalysisEngine,
        StrategyType.QUANTITATIVE: QuantitativeEngine,
        StrategyType.CZSC: CZSCEngine,
        StrategyType.MACHINE_LEARNING: MachineLearningEngine
    }
    
    @classmethod
    async def create_engine(cls, strategy: Strategy) -> IStrategyEngine:
        """创建策略引擎"""
        engine_class = cls._engine_map.get(strategy.strategy_type, BaseStrategyEngine)
        
        engine = engine_class(strategy)
        await engine.initialize(strategy)
        
        return engine
    
    @classmethod
    def register_engine(cls, strategy_type: StrategyType, engine_class: type) -> None:
        """注册自定义策略引擎"""
        cls._engine_map[strategy_type] = engine_class
    
    @classmethod
    def list_supported_types(cls) -> List[StrategyType]:
        """列出支持的策略类型"""
        return list(cls._engine_map.keys())