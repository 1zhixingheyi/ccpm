"""
File Version: v1.0
Created Date: 2025-08-29
Last Modified: 2025-08-29
Author: Claude-05 (Adapter Layer专用开发者)
Purpose: FinRL适配器模块初始化
Dependencies: All FinRL adapter components
Status: Production Ready

Description:
    FinRL适配器模块的统一入口，提供便捷的导入接口和模块版本管理。
    包含完整的强化学习算法、交易环境和特征提取能力。

Change History:
- v1.0 (2025-08-29): 初始版本，统一FinRL适配器导出
"""

__version__ = "1.0.0"
__author__ = "Claude-05 (Adapter Layer专用开发者)"
__description__ = "FinRL Reinforcement Learning Adapter for Quantitative Trading"

# 主适配器导入
from L_ADAPTER.strategy_adapters.finrl_adapter.finrl_adapter import FinRLAdapter, FinRLAdapterConfig

# 智能体导入
from L_ADAPTER.strategy_adapters.finrl_adapter.agents.dqn_agent import DQNAgent, DQNConfig
from L_ADAPTER.strategy_adapters.finrl_adapter.agents.ppo_agent import PPOAgent, PPOConfig  
from L_ADAPTER.strategy_adapters.finrl_adapter.agents.a3c_agent import A3CAgent, A3CConfig
from L_ADAPTER.strategy_adapters.finrl_adapter.agents.ddpg_agent import DDPGAgent, DDPGConfig

# 环境导入
from L_ADAPTER.strategy_adapters.finrl_adapter.environments.base_env import TradingEnvironment, TradingConfig, PortfolioState, MarketData
from L_ADAPTER.strategy_adapters.finrl_adapter.environments.single_asset_env import SingleAssetTradingEnv, EnhancedSingleAssetTradingEnv

# 模型导入
from L_ADAPTER.strategy_adapters.finrl_adapter.models.neural_networks import (
    DQNNetwork, DuelingDQNNetwork, ActorNetwork, CriticNetwork, 
    ActorCriticNetwork, CNNFeatureExtractor, LSTMFeatureExtractor,
    NoiseNetwork, create_network, analyze_network
)

# 特征提取器导入
from L_ADAPTER.strategy_adapters.finrl_adapter.models.feature_extractors import (
    FeatureExtractor, FeatureConfig, TechnicalIndicators,
    PatternRecognition, AdvancedFeatures, create_feature_extractor,
    analyze_feature_correlation, select_features_by_importance
)

# 支持的算法列表
SUPPORTED_ALGORITHMS = ["DQN", "PPO", "A3C", "DDPG"]

# 支持的环境类型
SUPPORTED_ENVIRONMENTS = ["single_asset", "enhanced"]

# 算法配置映射
ALGORITHM_CONFIGS = {
    "DQN": DQNConfig,
    "PPO": PPOConfig,
    "A3C": A3CConfig,
    "DDPG": DDPGConfig
}

# 智能体映射
ALGORITHM_AGENTS = {
    "DQN": DQNAgent,
    "PPO": PPOAgent,
    "A3C": A3CAgent,
    "DDPG": DDPGAgent
}

# 环境映射
ENVIRONMENT_TYPES = {
    "single_asset": SingleAssetTradingEnv,
    "enhanced": EnhancedSingleAssetTradingEnv
}

def create_finrl_adapter(algorithm: str = "PPO", **kwargs) -> FinRLAdapter:
    """
    创建FinRL适配器的便捷函数
    
    Args:
        algorithm: 强化学习算法 ("DQN", "PPO", "A3C", "DDPG")
        **kwargs: 其他配置参数
        
    Returns:
        FinRLAdapter: 配置好的FinRL适配器实例
        
    Example:
        ```python
        # 创建PPO适配器
        adapter = create_finrl_adapter(
            algorithm="PPO",
            environment_type="single_asset",
            total_episodes=1000
        )
        
        # 初始化并训练
        await adapter.initialize(data=stock_data, symbol="000001.SZ")
        result = await adapter.train()
        ```
    """
    if algorithm not in SUPPORTED_ALGORITHMS:
        raise ValueError(f"Unsupported algorithm: {algorithm}. "
                        f"Supported: {SUPPORTED_ALGORITHMS}")
    
    # 构建配置
    config_dict = {
        "adapter_name": f"FinRL_{algorithm}_Adapter",
        "algorithm": algorithm,
        **kwargs
    }
    
    config = FinRLAdapterConfig(**config_dict)
    return FinRLAdapter(config)

def get_algorithm_info(algorithm: str = None) -> dict:
    """
    获取算法信息
    
    Args:
        algorithm: 算法名称，为空则返回所有算法信息
        
    Returns:
        dict: 算法信息字典
    """
    algorithm_info = {
        "DQN": {
            "name": "Deep Q-Network",
            "type": "Value-based",
            "action_space": "Discrete",
            "description": "深度Q网络，适用于离散动作空间的强化学习",
            "features": ["Experience Replay", "Target Network", "Double DQN", "Dueling DQN"]
        },
        "PPO": {
            "name": "Proximal Policy Optimization", 
            "type": "Policy-based",
            "action_space": "Discrete/Continuous",
            "description": "近端策略优化，稳定高效的策略梯度算法",
            "features": ["Clipped Surrogate", "GAE", "Value Function", "Entropy Regularization"]
        },
        "A3C": {
            "name": "Asynchronous Actor-Critic",
            "type": "Actor-Critic", 
            "action_space": "Discrete/Continuous",
            "description": "异步优势演员-评论家，支持并行训练",
            "features": ["Parallel Training", "Shared Network", "Advantage Estimation", "Async Updates"]
        },
        "DDPG": {
            "name": "Deep Deterministic Policy Gradient",
            "type": "Actor-Critic",
            "action_space": "Continuous", 
            "description": "深度确定性策略梯度，专为连续控制设计",
            "features": ["Deterministic Policy", "Experience Replay", "Target Networks", "Noise Exploration"]
        }
    }
    
    if algorithm:
        return algorithm_info.get(algorithm, {})
    
    return algorithm_info

def list_supported_features() -> dict:
    """
    列出支持的特征
    
    Returns:
        dict: 支持的特征列表
    """
    return {
        "algorithms": SUPPORTED_ALGORITHMS,
        "environments": SUPPORTED_ENVIRONMENTS,
        "technical_indicators": [
            "SMA", "EMA", "MACD", "RSI", "Bollinger Bands", 
            "ATR", "ADX", "Stochastic", "Williams %R", "CCI", "ROC", "MFI"
        ],
        "pattern_recognition": [
            "Candlestick Patterns", "Chart Patterns", "Support/Resistance",
            "Breakouts", "Gaps", "Trend Analysis"
        ],
        "advanced_features": [
            "Fractal Analysis", "Fourier Transform", "Wavelet Analysis",
            "Hurst Exponent", "Fractal Dimension"
        ],
        "environment_features": [
            "Transaction Costs", "Slippage", "Risk Management",
            "Portfolio Management", "Market Regime Detection"
        ]
    }

# 模块导出列表
__all__ = [
    # 版本信息
    "__version__", "__author__", "__description__",
    
    # 主适配器
    "FinRLAdapter", "FinRLAdapterConfig",
    
    # 智能体
    "DQNAgent", "DQNConfig",
    "PPOAgent", "PPOConfig", 
    "A3CAgent", "A3CConfig",
    "DDPGAgent", "DDPGConfig",
    
    # 环境
    "TradingEnvironment", "TradingConfig", "PortfolioState", "MarketData",
    "SingleAssetTradingEnv", "EnhancedSingleAssetTradingEnv",
    
    # 神经网络
    "DQNNetwork", "DuelingDQNNetwork", "ActorNetwork", "CriticNetwork",
    "ActorCriticNetwork", "CNNFeatureExtractor", "LSTMFeatureExtractor",
    "NoiseNetwork", "create_network", "analyze_network",
    
    # 特征提取
    "FeatureExtractor", "FeatureConfig", "TechnicalIndicators",
    "PatternRecognition", "AdvancedFeatures", "create_feature_extractor",
    "analyze_feature_correlation", "select_features_by_importance",
    
    # 工具函数
    "create_finrl_adapter", "get_algorithm_info", "list_supported_features",
    
    # 常量
    "SUPPORTED_ALGORITHMS", "SUPPORTED_ENVIRONMENTS",
    "ALGORITHM_CONFIGS", "ALGORITHM_AGENTS", "ENVIRONMENT_TYPES"
]