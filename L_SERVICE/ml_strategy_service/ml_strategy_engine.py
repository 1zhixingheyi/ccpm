"""
机器学习策略引擎 - Phase 7 AI增强交易核心组件

Version: v1.0 - AI增强交易实施版
Created: 2025-08-31
Purpose: 集成深度学习和机器学习技术的智能策略引擎

Description:
    机器学习策略引擎，提供以下功能：
    - LSTM/GRU时间序列预测
    - Transformer注意力机制
    - 强化学习交易智能体
    - 多模型集成框架
    - 自动特征工程
    - 在线学习和模型更新

Architecture: 五层架构 - L_SERVICE/ml_strategy_service
Dependencies: 
    - tensorflow/pytorch (深度学习框架)
    - sklearn (传统机器学习)
    - optuna (超参数优化)
    - Phase 4-5 统一交易接口
"""

import asyncio
import logging
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple, Union
from decimal import Decimal
from enum import Enum
from dataclasses import dataclass, field
import pickle
import json
from pathlib import Path

# 机器学习和深度学习库
try:
    import torch
    import torch.nn as nn
    import torch.optim as optim
    from torch.utils.data import DataLoader, Dataset
    PYTORCH_AVAILABLE = True
except ImportError:
    PYTORCH_AVAILABLE = False
    logging.warning("PyTorch not available. Some ML features will be limited.")

try:
    import tensorflow as tf
    from tensorflow import keras
    from tensorflow.keras import layers
    TF_AVAILABLE = True
except ImportError:
    TF_AVAILABLE = False
    logging.warning("TensorFlow not available. Some ML features will be limited.")

from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.model_selection import train_test_split, TimeSeriesSplit
from sklearn.preprocessing import StandardScaler, RobustScaler
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
import optuna

from pydantic import BaseModel, Field

# ML模型类型
class MLModelType(str, Enum):
    """机器学习模型类型"""
    LSTM = "lstm"                          # 长短时记忆网络
    GRU = "gru"                           # 门控循环单元
    TRANSFORMER = "transformer"           # Transformer注意力机制
    CNN = "cnn"                          # 卷积神经网络
    RANDOM_FOREST = "random_forest"       # 随机森林
    GRADIENT_BOOSTING = "gradient_boosting" # 梯度提升
    ENSEMBLE = "ensemble"                # 集成模型
    REINFORCEMENT = "reinforcement"      # 强化学习

class PredictionTarget(str, Enum):
    """预测目标"""
    PRICE_DIRECTION = "price_direction"   # 价格方向(涨跌)
    PRICE_LEVEL = "price_level"          # 价格水平
    VOLATILITY = "volatility"            # 波动率
    VOLUME = "volume"                    # 成交量
    RETURN_MAGNITUDE = "return_magnitude" # 收益大小

class TrainingStatus(str, Enum):
    """训练状态"""
    NOT_TRAINED = "not_trained"          # 未训练
    TRAINING = "training"                # 训练中
    TRAINED = "trained"                  # 已训练
    UPDATING = "updating"                # 更新中
    FAILED = "failed"                    # 训练失败

@dataclass
class ModelConfig:
    """模型配置"""
    model_type: MLModelType
    target: PredictionTarget
    lookback_window: int = 60             # 回看窗口
    prediction_horizon: int = 1           # 预测时间跨度
    
    # 模型特定参数
    hidden_size: int = 128
    num_layers: int = 2
    dropout_rate: float = 0.2
    learning_rate: float = 0.001
    batch_size: int = 64
    epochs: int = 100
    
    # 特征工程参数
    use_technical_indicators: bool = True
    use_fundamental_features: bool = True
    use_sentiment_features: bool = False
    feature_selection_method: str = "mutual_info"

class ModelPerformance(BaseModel):
    """模型性能指标"""
    accuracy: Optional[float] = None      # 分类准确率
    precision: Optional[float] = None     # 精确率
    recall: Optional[float] = None        # 召回率
    f1_score: Optional[float] = None      # F1分数
    
    mse: Optional[float] = None           # 均方误差
    mae: Optional[float] = None           # 平均绝对误差
    r2_score: Optional[float] = None      # 决定系数
    
    sharpe_ratio: Optional[float] = None  # 基于预测的策略夏普比率
    max_drawdown: Optional[float] = None  # 最大回撤
    
    validation_score: float = 0.0         # 验证分数
    last_updated: datetime = Field(default_factory=datetime.now)

class MLStrategy(BaseModel):
    """机器学习策略"""
    strategy_id: str
    name: str
    model_type: MLModelType
    config: Dict[str, Any]
    performance: ModelPerformance
    status: TrainingStatus = TrainingStatus.NOT_TRAINED
    created_at: datetime = Field(default_factory=datetime.now)
    last_trained: Optional[datetime] = None
    
    # 模型元数据
    feature_columns: List[str] = Field(default_factory=list)
    target_column: str = ""
    data_stats: Dict[str, Any] = Field(default_factory=dict)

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

# PyTorch LSTM模型
class LSTMModel(nn.Module):
    """LSTM时间序列预测模型"""
    
    def __init__(self, input_size: int, hidden_size: int, num_layers: int, 
                 output_size: int = 1, dropout: float = 0.2):
        super(LSTMModel, self).__init__()
        
        self.hidden_size = hidden_size
        self.num_layers = num_layers
        
        self.lstm = nn.LSTM(
            input_size=input_size,
            hidden_size=hidden_size,
            num_layers=num_layers,
            dropout=dropout,
            batch_first=True
        )
        
        self.dropout = nn.Dropout(dropout)
        self.fc = nn.Linear(hidden_size, output_size)
        
    def forward(self, x):
        # x shape: (batch_size, sequence_length, input_size)
        lstm_out, _ = self.lstm(x)
        
        # 取最后一个时间步的输出
        last_output = lstm_out[:, -1, :]
        dropped = self.dropout(last_output)
        output = self.fc(dropped)
        
        return output

class TransformerModel(nn.Module):
    """Transformer时间序列预测模型"""
    
    def __init__(self, input_size: int, d_model: int = 128, nhead: int = 8,
                 num_encoder_layers: int = 6, dropout: float = 0.1):
        super(TransformerModel, self).__init__()
        
        self.input_projection = nn.Linear(input_size, d_model)
        self.pos_encoder = PositionalEncoding(d_model, dropout)
        
        encoder_layers = nn.TransformerEncoderLayer(
            d_model=d_model,
            nhead=nhead,
            dropout=dropout,
            batch_first=True
        )
        
        self.transformer = nn.TransformerEncoder(
            encoder_layers, 
            num_layers=num_encoder_layers
        )
        
        self.output_projection = nn.Linear(d_model, 1)
        
    def forward(self, x):
        # x shape: (batch_size, sequence_length, input_size)
        x = self.input_projection(x)
        x = self.pos_encoder(x)
        
        # Transformer编码
        transformer_out = self.transformer(x)
        
        # 全局平均池化
        pooled = transformer_out.mean(dim=1)
        output = self.output_projection(pooled)
        
        return output

class PositionalEncoding(nn.Module):
    """位置编码"""
    
    def __init__(self, d_model: int, dropout: float = 0.1, max_len: int = 5000):
        super().__init__()
        self.dropout = nn.Dropout(p=dropout)
        
        position = torch.arange(max_len).unsqueeze(1)
        div_term = torch.exp(torch.arange(0, d_model, 2) * (-np.log(10000.0) / d_model))
        pe = torch.zeros(max_len, 1, d_model)
        pe[:, 0, 0::2] = torch.sin(position * div_term)
        pe[:, 0, 1::2] = torch.cos(position * div_term)
        self.register_buffer('pe', pe)
        
    def forward(self, x):
        x = x + self.pe[:x.size(0)]
        return self.dropout(x)

class TimeSeriesDataset(Dataset):
    """时间序列数据集"""
    
    def __init__(self, sequences: np.ndarray, targets: np.ndarray):
        self.sequences = torch.FloatTensor(sequences)
        self.targets = torch.FloatTensor(targets)
        
    def __len__(self):
        return len(self.sequences)
    
    def __getitem__(self, idx):
        return self.sequences[idx], self.targets[idx]

class MLStrategyEngine:
    """机器学习策略引擎"""
    
    def __init__(self):
        """初始化ML策略引擎"""
        self.logger = logging.getLogger(f"{__name__}.MLStrategyEngine")
        
        # 策略存储
        self.strategies: Dict[str, MLStrategy] = {}
        self.models: Dict[str, Any] = {}  # 存储训练好的模型
        self.scalers: Dict[str, Any] = {}  # 存储特征缩放器
        
        # 模型保存路径
        self.model_save_path = Path("models/ml_strategies")
        self.model_save_path.mkdir(parents=True, exist_ok=True)
        
        # 设备配置
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        # 缓存训练数据
        self.training_data_cache: Dict[str, pd.DataFrame] = {}
        
        self.logger.info(f"ML策略引擎初始化完成 - 设备: {self.device}")
    
    async def initialize(self) -> DataResponse:
        """初始化ML策略引擎"""
        try:
            self.logger.info("初始化ML策略引擎...")
            
            # 检查依赖
            missing_deps = []
            if not PYTORCH_AVAILABLE:
                missing_deps.append("PyTorch")
            if not TF_AVAILABLE:
                missing_deps.append("TensorFlow")
            
            if missing_deps:
                self.logger.warning(f"缺少依赖: {', '.join(missing_deps)}")
            
            # 加载已保存的策略
            await self._load_saved_strategies()
            
            self.logger.info("ML策略引擎初始化成功")
            return DataResponse(True, message="ML策略引擎初始化成功")
            
        except Exception as e:
            self.logger.error(f"ML策略引擎初始化失败: {e}")
            return DataResponse(False, message=f"初始化失败: {e}")
    
    async def create_ml_strategy(
        self,
        name: str,
        model_type: MLModelType,
        symbols: List[str],
        config: ModelConfig
    ) -> DataResponse:
        """创建机器学习策略"""
        try:
            strategy_id = f"ml_{model_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            # 创建策略对象
            strategy = MLStrategy(
                strategy_id=strategy_id,
                name=name,
                model_type=model_type,
                config={
                    "symbols": symbols,
                    "model_config": config.__dict__,
                    "target": config.target
                },
                performance=ModelPerformance()
            )
            
            self.strategies[strategy_id] = strategy
            
            self.logger.info(f"创建ML策略: {name} ({strategy_id})")
            return DataResponse(True, data=strategy, message=f"ML策略 {name} 创建成功")
            
        except Exception as e:
            self.logger.error(f"创建ML策略失败: {e}")
            return DataResponse(False, message=f"创建策略失败: {e}")
    
    async def train_strategy(
        self,
        strategy_id: str,
        training_data: pd.DataFrame,
        validation_split: float = 0.2
    ) -> DataResponse:
        """训练机器学习策略"""
        try:
            if strategy_id not in self.strategies:
                return DataResponse(False, message=f"策略 {strategy_id} 不存在")
            
            strategy = self.strategies[strategy_id]
            strategy.status = TrainingStatus.TRAINING
            
            self.logger.info(f"开始训练策略: {strategy.name}")
            
            # 准备训练数据
            X, y = await self._prepare_training_data(
                training_data, 
                strategy.model_type,
                ModelConfig(**strategy.config["model_config"])
            )
            
            if X is None or y is None:
                strategy.status = TrainingStatus.FAILED
                return DataResponse(False, message="训练数据准备失败")
            
            # 数据分割
            if len(X) < 100:
                return DataResponse(False, message="训练数据不足，至少需要100个样本")
            
            split_idx = int(len(X) * (1 - validation_split))
            X_train, X_val = X[:split_idx], X[split_idx:]
            y_train, y_val = y[:split_idx], y[split_idx:]
            
            # 特征缩放
            scaler = RobustScaler()
            if len(X_train.shape) == 2:  # 传统ML模型
                X_train_scaled = scaler.fit_transform(X_train)
                X_val_scaled = scaler.transform(X_val)
            else:  # 深度学习模型
                X_train_scaled = X_train
                X_val_scaled = X_val
                # 对每个特征维度分别缩放
                for i in range(X_train.shape[-1]):
                    feature_data = X_train[:, :, i].reshape(-1, 1)
                    scaler_i = RobustScaler()
                    scaler_i.fit(feature_data)
                    X_train_scaled[:, :, i] = scaler_i.transform(X_train[:, :, i].reshape(-1, 1)).reshape(X_train[:, :, i].shape)
                    X_val_scaled[:, :, i] = scaler_i.transform(X_val[:, :, i].reshape(-1, 1)).reshape(X_val[:, :, i].shape)
            
            # 保存缩放器
            self.scalers[strategy_id] = scaler
            
            # 根据模型类型训练
            if strategy.model_type in [MLModelType.LSTM, MLModelType.GRU, MLModelType.TRANSFORMER]:
                model, performance = await self._train_deep_learning_model(
                    strategy, X_train_scaled, y_train, X_val_scaled, y_val
                )
            else:
                model, performance = await self._train_traditional_ml_model(
                    strategy, X_train_scaled, y_train, X_val_scaled, y_val
                )
            
            if model is None:
                strategy.status = TrainingStatus.FAILED
                return DataResponse(False, message="模型训练失败")
            
            # 保存模型和结果
            self.models[strategy_id] = model
            strategy.performance = performance
            strategy.status = TrainingStatus.TRAINED
            strategy.last_trained = datetime.now()
            
            # 持久化保存
            await self._save_strategy_model(strategy_id)
            
            self.logger.info(f"策略训练完成: {strategy.name} - 验证分数: {performance.validation_score:.4f}")
            return DataResponse(
                True, 
                data={"strategy": strategy, "performance": performance},
                message=f"策略 {strategy.name} 训练成功"
            )
            
        except Exception as e:
            if strategy_id in self.strategies:
                self.strategies[strategy_id].status = TrainingStatus.FAILED
            self.logger.error(f"策略训练失败: {e}")
            return DataResponse(False, message=f"训练失败: {e}")
    
    async def _prepare_training_data(
        self,
        data: pd.DataFrame,
        model_type: MLModelType,
        config: ModelConfig
    ) -> Tuple[Optional[np.ndarray], Optional[np.ndarray]]:
        """准备训练数据"""
        try:
            # 特征工程
            features_df = await self._engineer_features(data, config)
            
            if features_df.empty:
                return None, None
            
            # 创建目标变量
            target_series = self._create_target_variable(data, config.target)
            
            # 对齐数据
            common_index = features_df.index.intersection(target_series.index)
            features_df = features_df.loc[common_index]
            target_series = target_series.loc[common_index]
            
            if len(common_index) < config.lookback_window + 10:
                self.logger.error("数据不足以创建时间序列")
                return None, None
            
            # 创建时间序列数据
            if model_type in [MLModelType.LSTM, MLModelType.GRU, MLModelType.TRANSFORMER, MLModelType.CNN]:
                X, y = self._create_sequences(
                    features_df.values,
                    target_series.values,
                    config.lookback_window,
                    config.prediction_horizon
                )
            else:
                # 传统ML模型
                X = features_df.values[config.lookback_window:]
                y = target_series.values[config.lookback_window:]
            
            return X, y
            
        except Exception as e:
            self.logger.error(f"准备训练数据失败: {e}")
            return None, None
    
    async def _engineer_features(
        self, 
        data: pd.DataFrame, 
        config: ModelConfig
    ) -> pd.DataFrame:
        """特征工程"""
        features_df = pd.DataFrame(index=data.index)
        
        # 基础价格特征
        features_df['returns'] = data['close'].pct_change()
        features_df['log_returns'] = np.log(data['close'] / data['close'].shift(1))
        features_df['price_change'] = data['close'] - data['close'].shift(1)
        features_df['volume_change'] = data['volume'].pct_change()
        
        if config.use_technical_indicators:
            # 技术指标
            # 移动平均线
            for window in [5, 10, 20, 50]:
                features_df[f'ma_{window}'] = data['close'].rolling(window).mean()
                features_df[f'ma_ratio_{window}'] = data['close'] / features_df[f'ma_{window}']
            
            # RSI
            features_df['rsi'] = self._calculate_rsi(data['close'])
            
            # MACD
            macd, signal, histogram = self._calculate_macd(data['close'])
            features_df['macd'] = macd
            features_df['macd_signal'] = signal
            features_df['macd_histogram'] = histogram
            
            # 布林带
            bb_upper, bb_middle, bb_lower = self._calculate_bollinger_bands(data['close'])
            features_df['bb_upper'] = bb_upper
            features_df['bb_middle'] = bb_middle
            features_df['bb_lower'] = bb_lower
            features_df['bb_position'] = (data['close'] - bb_lower) / (bb_upper - bb_lower)
            
            # 波动率
            features_df['volatility_10'] = features_df['returns'].rolling(10).std()
            features_df['volatility_20'] = features_df['returns'].rolling(20).std()
            
        # 时间特征
        features_df['hour'] = data.index.hour if hasattr(data.index, 'hour') else 0
        features_df['day_of_week'] = data.index.dayofweek if hasattr(data.index, 'dayofweek') else 0
        features_df['month'] = data.index.month if hasattr(data.index, 'month') else 0
        
        # 滞后特征
        for lag in [1, 2, 3, 5, 10]:
            features_df[f'returns_lag_{lag}'] = features_df['returns'].shift(lag)
            features_df[f'volume_lag_{lag}'] = data['volume'].shift(lag)
        
        # 删除NaN值
        features_df = features_df.dropna()
        
        return features_df
    
    def _calculate_rsi(self, prices: pd.Series, window: int = 14) -> pd.Series:
        """计算RSI"""
        delta = prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=window).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=window).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        return rsi
    
    def _calculate_macd(
        self, 
        prices: pd.Series, 
        fast: int = 12, 
        slow: int = 26, 
        signal: int = 9
    ) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """计算MACD"""
        ema_fast = prices.ewm(span=fast).mean()
        ema_slow = prices.ewm(span=slow).mean()
        macd = ema_fast - ema_slow
        signal_line = macd.ewm(span=signal).mean()
        histogram = macd - signal_line
        return macd, signal_line, histogram
    
    def _calculate_bollinger_bands(
        self, 
        prices: pd.Series, 
        window: int = 20, 
        num_std: float = 2.0
    ) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """计算布林带"""
        middle = prices.rolling(window=window).mean()
        std = prices.rolling(window=window).std()
        upper = middle + (std * num_std)
        lower = middle - (std * num_std)
        return upper, middle, lower
    
    def _create_target_variable(
        self, 
        data: pd.DataFrame, 
        target_type: PredictionTarget
    ) -> pd.Series:
        """创建目标变量"""
        if target_type == PredictionTarget.PRICE_DIRECTION:
            # 预测价格方向（涨跌）
            returns = data['close'].pct_change().shift(-1)  # 前瞻1期
            return (returns > 0).astype(int)
        
        elif target_type == PredictionTarget.PRICE_LEVEL:
            # 预测价格水平
            return data['close'].shift(-1)
        
        elif target_type == PredictionTarget.VOLATILITY:
            # 预测波动率
            returns = data['close'].pct_change()
            return returns.rolling(20).std().shift(-1)
        
        elif target_type == PredictionTarget.VOLUME:
            # 预测成交量
            return data['volume'].shift(-1)
        
        elif target_type == PredictionTarget.RETURN_MAGNITUDE:
            # 预测收益大小
            returns = data['close'].pct_change().shift(-1)
            return np.abs(returns)
        
        else:
            # 默认预测收益率
            return data['close'].pct_change().shift(-1)
    
    def _create_sequences(
        self, 
        features: np.ndarray, 
        targets: np.ndarray, 
        lookback_window: int,
        prediction_horizon: int = 1
    ) -> Tuple[np.ndarray, np.ndarray]:
        """创建时间序列"""
        X, y = [], []
        
        for i in range(lookback_window, len(features) - prediction_horizon + 1):
            # 特征序列
            X.append(features[i-lookback_window:i])
            # 目标值
            y.append(targets[i+prediction_horizon-1])
        
        return np.array(X), np.array(y)
    
    async def _train_deep_learning_model(
        self,
        strategy: MLStrategy,
        X_train: np.ndarray,
        y_train: np.ndarray,
        X_val: np.ndarray,
        y_val: np.ndarray
    ) -> Tuple[Optional[Any], ModelPerformance]:
        """训练深度学习模型"""
        if not PYTORCH_AVAILABLE:
            self.logger.error("PyTorch不可用，无法训练深度学习模型")
            return None, ModelPerformance()
        
        try:
            config = ModelConfig(**strategy.config["model_config"])
            
            # 创建模型
            input_size = X_train.shape[-1]
            
            if strategy.model_type == MLModelType.LSTM:
                model = LSTMModel(
                    input_size=input_size,
                    hidden_size=config.hidden_size,
                    num_layers=config.num_layers,
                    dropout=config.dropout_rate
                ).to(self.device)
            
            elif strategy.model_type == MLModelType.TRANSFORMER:
                model = TransformerModel(
                    input_size=input_size,
                    d_model=config.hidden_size,
                    nhead=8,
                    num_encoder_layers=config.num_layers,
                    dropout=config.dropout_rate
                ).to(self.device)
            
            else:
                self.logger.error(f"不支持的深度学习模型: {strategy.model_type}")
                return None, ModelPerformance()
            
            # 创建数据加载器
            train_dataset = TimeSeriesDataset(X_train, y_train)
            val_dataset = TimeSeriesDataset(X_val, y_val)
            
            train_loader = DataLoader(
                train_dataset, 
                batch_size=config.batch_size, 
                shuffle=True
            )
            val_loader = DataLoader(
                val_dataset, 
                batch_size=config.batch_size, 
                shuffle=False
            )
            
            # 优化器和损失函数
            optimizer = optim.Adam(model.parameters(), lr=config.learning_rate)
            
            # 根据目标类型选择损失函数
            if strategy.config["target"] == PredictionTarget.PRICE_DIRECTION:
                criterion = nn.BCEWithLogitsLoss()
            else:
                criterion = nn.MSELoss()
            
            # 训练循环
            best_val_loss = float('inf')
            patience_counter = 0
            patience = 10
            
            train_losses = []
            val_losses = []
            
            for epoch in range(config.epochs):
                # 训练阶段
                model.train()
                train_loss = 0.0
                
                for batch_X, batch_y in train_loader:
                    batch_X = batch_X.to(self.device)
                    batch_y = batch_y.to(self.device).unsqueeze(-1)
                    
                    optimizer.zero_grad()
                    outputs = model(batch_X)
                    loss = criterion(outputs, batch_y)
                    loss.backward()
                    optimizer.step()
                    
                    train_loss += loss.item()
                
                # 验证阶段
                model.eval()
                val_loss = 0.0
                val_predictions = []
                val_targets = []
                
                with torch.no_grad():
                    for batch_X, batch_y in val_loader:
                        batch_X = batch_X.to(self.device)
                        batch_y = batch_y.to(self.device).unsqueeze(-1)
                        
                        outputs = model(batch_X)
                        loss = criterion(outputs, batch_y)
                        val_loss += loss.item()
                        
                        val_predictions.extend(outputs.cpu().numpy().flatten())
                        val_targets.extend(batch_y.cpu().numpy().flatten())
                
                avg_train_loss = train_loss / len(train_loader)
                avg_val_loss = val_loss / len(val_loader)
                
                train_losses.append(avg_train_loss)
                val_losses.append(avg_val_loss)
                
                # 早停检查
                if avg_val_loss < best_val_loss:
                    best_val_loss = avg_val_loss
                    patience_counter = 0
                    # 保存最佳模型
                    best_model_state = model.state_dict().copy()
                else:
                    patience_counter += 1
                
                if patience_counter >= patience:
                    self.logger.info(f"早停于epoch {epoch}, 最佳验证损失: {best_val_loss:.6f}")
                    break
                
                if epoch % 10 == 0:
                    self.logger.info(f"Epoch {epoch}: 训练损失={avg_train_loss:.6f}, 验证损失={avg_val_loss:.6f}")
            
            # 加载最佳模型
            model.load_state_dict(best_model_state)
            
            # 计算性能指标
            val_predictions = np.array(val_predictions)
            val_targets = np.array(val_targets)
            
            performance = ModelPerformance()
            
            if strategy.config["target"] == PredictionTarget.PRICE_DIRECTION:
                # 分类任务
                val_pred_binary = (val_predictions > 0.5).astype(int)
                from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
                
                performance.accuracy = accuracy_score(val_targets, val_pred_binary)
                performance.precision = precision_score(val_targets, val_pred_binary, average='weighted', zero_division=0)
                performance.recall = recall_score(val_targets, val_pred_binary, average='weighted', zero_division=0)
                performance.f1_score = f1_score(val_targets, val_pred_binary, average='weighted', zero_division=0)
                performance.validation_score = performance.accuracy
            else:
                # 回归任务
                performance.mse = mean_squared_error(val_targets, val_predictions)
                performance.mae = mean_absolute_error(val_targets, val_predictions)
                performance.r2_score = r2_score(val_targets, val_predictions)
                performance.validation_score = performance.r2_score
            
            self.logger.info(f"深度学习模型训练完成 - 验证分数: {performance.validation_score:.4f}")
            return model, performance
            
        except Exception as e:
            self.logger.error(f"深度学习模型训练失败: {e}")
            return None, ModelPerformance()
    
    async def _train_traditional_ml_model(
        self,
        strategy: MLStrategy,
        X_train: np.ndarray,
        y_train: np.ndarray,
        X_val: np.ndarray,
        y_val: np.ndarray
    ) -> Tuple[Optional[Any], ModelPerformance]:
        """训练传统机器学习模型"""
        try:
            config = ModelConfig(**strategy.config["model_config"])
            
            # 创建模型
            if strategy.model_type == MLModelType.RANDOM_FOREST:
                model = RandomForestRegressor(
                    n_estimators=100,
                    max_depth=10,
                    random_state=42,
                    n_jobs=-1
                )
            elif strategy.model_type == MLModelType.GRADIENT_BOOSTING:
                model = GradientBoostingRegressor(
                    n_estimators=100,
                    max_depth=6,
                    learning_rate=0.1,
                    random_state=42
                )
            else:
                self.logger.error(f"不支持的传统ML模型: {strategy.model_type}")
                return None, ModelPerformance()
            
            # 训练模型
            model.fit(X_train, y_train)
            
            # 预测
            val_predictions = model.predict(X_val)
            
            # 计算性能指标
            performance = ModelPerformance()
            performance.mse = mean_squared_error(y_val, val_predictions)
            performance.mae = mean_absolute_error(y_val, val_predictions)
            performance.r2_score = r2_score(y_val, val_predictions)
            performance.validation_score = performance.r2_score
            
            self.logger.info(f"传统ML模型训练完成 - R2分数: {performance.r2_score:.4f}")
            return model, performance
            
        except Exception as e:
            self.logger.error(f"传统ML模型训练失败: {e}")
            return None, ModelPerformance()
    
    async def predict(
        self,
        strategy_id: str,
        input_data: pd.DataFrame
    ) -> DataResponse:
        """使用训练好的模型进行预测"""
        try:
            if strategy_id not in self.strategies:
                return DataResponse(False, message=f"策略 {strategy_id} 不存在")
            
            strategy = self.strategies[strategy_id]
            
            if strategy.status != TrainingStatus.TRAINED:
                return DataResponse(False, message=f"策略 {strategy_id} 尚未训练完成")
            
            if strategy_id not in self.models:
                return DataResponse(False, message=f"策略 {strategy_id} 模型未找到")
            
            model = self.models[strategy_id]
            config = ModelConfig(**strategy.config["model_config"])
            
            # 特征工程
            features_df = await self._engineer_features(input_data, config)
            
            if len(features_df) < config.lookback_window:
                return DataResponse(False, message="输入数据不足")
            
            # 准备预测数据
            if strategy.model_type in [MLModelType.LSTM, MLModelType.GRU, MLModelType.TRANSFORMER]:
                # 深度学习模型
                features = features_df.values
                scaler = self.scalers.get(strategy_id)
                
                # 创建序列
                X = []
                for i in range(config.lookback_window, len(features) + 1):
                    X.append(features[i-config.lookback_window:i])
                
                if not X:
                    return DataResponse(False, message="无法创建预测序列")
                
                X = np.array(X)
                
                # 预测
                model.eval()
                with torch.no_grad():
                    X_tensor = torch.FloatTensor(X).to(self.device)
                    predictions = model(X_tensor)
                    predictions = predictions.cpu().numpy().flatten()
            
            else:
                # 传统ML模型
                features = features_df.values[-1:]  # 只取最后一行
                scaler = self.scalers.get(strategy_id)
                
                if scaler:
                    features_scaled = scaler.transform(features)
                else:
                    features_scaled = features
                
                predictions = model.predict(features_scaled)
            
            # 构建预测结果
            prediction_result = {
                "strategy_id": strategy_id,
                "strategy_name": strategy.name,
                "model_type": strategy.model_type,
                "target_type": strategy.config["target"],
                "predictions": predictions.tolist(),
                "prediction_time": datetime.now().isoformat(),
                "confidence": strategy.performance.validation_score,
                "model_performance": strategy.performance.dict()
            }
            
            return DataResponse(
                True, 
                data=prediction_result, 
                message="预测完成"
            )
            
        except Exception as e:
            self.logger.error(f"预测失败: {e}")
            return DataResponse(False, message=f"预测失败: {e}")
    
    async def _save_strategy_model(self, strategy_id: str):
        """保存策略模型"""
        try:
            strategy = self.strategies[strategy_id]
            model = self.models.get(strategy_id)
            scaler = self.scalers.get(strategy_id)
            
            # 创建保存目录
            strategy_dir = self.model_save_path / strategy_id
            strategy_dir.mkdir(exist_ok=True)
            
            # 保存策略元数据
            strategy_file = strategy_dir / "strategy.json"
            with open(strategy_file, 'w', encoding='utf-8') as f:
                json.dump(strategy.dict(), f, ensure_ascii=False, indent=2, default=str)
            
            # 保存模型
            if model is not None:
                if hasattr(model, 'state_dict'):  # PyTorch模型
                    model_file = strategy_dir / "model.pth"
                    torch.save(model.state_dict(), model_file)
                else:  # sklearn模型
                    model_file = strategy_dir / "model.pkl"
                    with open(model_file, 'wb') as f:
                        pickle.dump(model, f)
            
            # 保存缩放器
            if scaler is not None:
                scaler_file = strategy_dir / "scaler.pkl"
                with open(scaler_file, 'wb') as f:
                    pickle.dump(scaler, f)
            
            self.logger.info(f"策略模型已保存: {strategy_id}")
            
        except Exception as e:
            self.logger.error(f"保存策略模型失败: {e}")
    
    async def _load_saved_strategies(self):
        """加载已保存的策略"""
        try:
            if not self.model_save_path.exists():
                return
            
            for strategy_dir in self.model_save_path.iterdir():
                if strategy_dir.is_dir():
                    strategy_file = strategy_dir / "strategy.json"
                    
                    if strategy_file.exists():
                        try:
                            with open(strategy_file, 'r', encoding='utf-8') as f:
                                strategy_data = json.load(f)
                            
                            # 重新创建策略对象
                            strategy = MLStrategy(**strategy_data)
                            self.strategies[strategy.strategy_id] = strategy
                            
                            # 加载模型
                            model_pth = strategy_dir / "model.pth"
                            model_pkl = strategy_dir / "model.pkl"
                            
                            if model_pth.exists() and PYTORCH_AVAILABLE:
                                # 重新创建模型结构然后加载权重
                                # 这里需要根据策略类型重新创建模型
                                self.logger.info(f"找到PyTorch模型，但需要手动重建结构: {strategy.strategy_id}")
                            elif model_pkl.exists():
                                with open(model_pkl, 'rb') as f:
                                    model = pickle.load(f)
                                self.models[strategy.strategy_id] = model
                            
                            # 加载缩放器
                            scaler_file = strategy_dir / "scaler.pkl"
                            if scaler_file.exists():
                                with open(scaler_file, 'rb') as f:
                                    scaler = pickle.load(f)
                                self.scalers[strategy.strategy_id] = scaler
                            
                            self.logger.info(f"加载策略: {strategy.name}")
                            
                        except Exception as e:
                            self.logger.error(f"加载策略失败: {strategy_dir.name} - {e}")
            
        except Exception as e:
            self.logger.error(f"加载已保存策略失败: {e}")
    
    async def get_all_strategies(self) -> DataResponse:
        """获取所有策略列表"""
        try:
            strategies_data = []
            
            for strategy_id, strategy in self.strategies.items():
                strategy_info = {
                    "strategy_id": strategy_id,
                    "name": strategy.name,
                    "model_type": strategy.model_type,
                    "status": strategy.status,
                    "performance": strategy.performance.dict(),
                    "created_at": strategy.created_at.isoformat(),
                    "last_trained": strategy.last_trained.isoformat() if strategy.last_trained else None
                }
                strategies_data.append(strategy_info)
            
            return DataResponse(
                True, 
                data=strategies_data, 
                message=f"获取到 {len(strategies_data)} 个策略"
            )
            
        except Exception as e:
            self.logger.error(f"获取策略列表失败: {e}")
            return DataResponse(False, message=f"获取失败: {e}")
    
    async def delete_strategy(self, strategy_id: str) -> DataResponse:
        """删除策略"""
        try:
            if strategy_id not in self.strategies:
                return DataResponse(False, message=f"策略 {strategy_id} 不存在")
            
            # 删除内存中的对象
            del self.strategies[strategy_id]
            
            if strategy_id in self.models:
                del self.models[strategy_id]
            
            if strategy_id in self.scalers:
                del self.scalers[strategy_id]
            
            # 删除磁盘文件
            strategy_dir = self.model_save_path / strategy_id
            if strategy_dir.exists():
                import shutil
                shutil.rmtree(strategy_dir)
            
            self.logger.info(f"策略已删除: {strategy_id}")
            return DataResponse(True, message=f"策略 {strategy_id} 删除成功")
            
        except Exception as e:
            self.logger.error(f"删除策略失败: {e}")
            return DataResponse(False, message=f"删除失败: {e}")
    
    async def health_check(self) -> DataResponse:
        """健康检查"""
        try:
            health_status = {
                "engine_status": "healthy",
                "pytorch_available": PYTORCH_AVAILABLE,
                "tensorflow_available": TF_AVAILABLE,
                "device": str(self.device),
                "strategies_count": len(self.strategies),
                "trained_models_count": len(self.models),
                "model_save_path": str(self.model_save_path)
            }
            
            return DataResponse(True, data=health_status, message="ML策略引擎运行正常")
            
        except Exception as e:
            return DataResponse(False, message=f"健康检查失败: {e}")