"""
File Version: v1.0
Created Date: 2025-08-29
Last Modified: 2025-08-29
Author: Claude-05 (Adapter Layer专用开发者)
Purpose: FinRL主适配器实现
Dependencies: finrl, torch, pandas, asyncio
Status: Production Ready

Description:
    FinRL强化学习库的主适配器实现，提供统一接口封装FinRL的各种算法和环境。
    支持多种强化学习算法(DQN/PPO/A3C/DDPG)，完整的训练流程和模型管理。

Change History:
- v1.0 (2025-08-29): 初始版本，实现完整FinRL适配器
"""

import asyncio
import logging
from typing import Dict, List, Optional, Any, Union, Tuple
from datetime import datetime, timedelta
import pandas as pd
import numpy as np
from pathlib import Path
import json
import pickle
from concurrent.futures import ThreadPoolExecutor
import threading

from L_ADAPTER.base.services.base_adapter import BaseAdapter
from L_ADAPTER.base.models.adapter_models import AdapterConfig, AdapterStatus
from L_ADAPTER.base.exceptions.adapter_exceptions import AdapterError, ModelError, EnvironmentError

# FinRL组件导入
from L_ADAPTER.strategy_adapters.finrl_adapter.agents.dqn_agent import DQNAgent, DQNConfig
from L_ADAPTER.strategy_adapters.finrl_adapter.agents.ppo_agent import PPOAgent, PPOConfig
from L_ADAPTER.strategy_adapters.finrl_adapter.agents.a3c_agent import A3CAgent, A3CConfig
from L_ADAPTER.strategy_adapters.finrl_adapter.agents.ddpg_agent import DDPGAgent, DDPGConfig
from L_ADAPTER.strategy_adapters.finrl_adapter.environments.base_env import TradingEnvironment, TradingConfig
from L_ADAPTER.strategy_adapters.finrl_adapter.environments.single_asset_env import SingleAssetTradingEnv, EnhancedSingleAssetTradingEnv
from L_ADAPTER.strategy_adapters.finrl_adapter.models.feature_extractors import FeatureExtractor, FeatureConfig
from L_ADAPTER.strategy_adapters.finrl_adapter.models.neural_networks import create_network

logger = logging.getLogger(__name__)


class FinRLAdapterConfig(AdapterConfig):
    """FinRL适配器配置"""
    
    # 算法配置
    algorithm: str = "PPO"  # DQN, PPO, A3C, DDPG
    environment_type: str = "single_asset"  # single_asset, portfolio, enhanced
    
    # 训练配置
    total_episodes: int = 1000
    max_steps_per_episode: int = 1000
    eval_episodes: int = 10
    eval_frequency: int = 100
    save_frequency: int = 200
    
    # 环境配置
    trading_config: Dict[str, Any] = None
    feature_config: Dict[str, Any] = None
    
    # 模型保存路径
    model_save_dir: str = "./models/finrl"
    log_dir: str = "./logs/finrl"
    
    # 并行训练配置
    enable_parallel_training: bool = False
    num_workers: int = 4
    
    # 高级配置
    enable_curriculum_learning: bool = False
    enable_meta_learning: bool = False
    enable_transfer_learning: bool = False
    
    def __post_init__(self):
        if self.trading_config is None:
            self.trading_config = {}
        if self.feature_config is None:
            self.feature_config = {}


class FinRLAdapter(BaseAdapter):
    """FinRL主适配器"""
    
    def __init__(self, config: FinRLAdapterConfig):
        super().__init__(config)
        self.config = config
        
        # 组件初始化
        self.agent: Optional[Union[DQNAgent, PPOAgent, A3CAgent, DDPGAgent]] = None
        self.environment: Optional[TradingEnvironment] = None
        self.feature_extractor: Optional[FeatureExtractor] = None
        
        # 训练状态
        self.current_episode = 0
        self.total_steps = 0
        self.best_reward = -np.inf
        self.training_history = []
        self.evaluation_results = []
        
        # 异步训练控制
        self._training_task: Optional[asyncio.Task] = None
        self._training_lock = threading.Lock()
        self._stop_training = False
        
        # 创建保存目录
        Path(self.config.model_save_dir).mkdir(parents=True, exist_ok=True)
        Path(self.config.log_dir).mkdir(parents=True, exist_ok=True)
        
        logger.info(f"FinRL Adapter initialized with algorithm: {config.algorithm}")
    
    async def initialize(self, **kwargs) -> bool:
        """初始化适配器"""
        try:
            await super().initialize(**kwargs)
            
            # 初始化特征提取器
            feature_config = FeatureConfig(**self.config.feature_config)
            self.feature_extractor = FeatureExtractor(feature_config)
            
            # 从kwargs获取数据
            data = kwargs.get('data')
            symbol = kwargs.get('symbol', 'STOCK')
            
            if data is None:
                raise AdapterError("Training data is required for initialization")
            
            # 初始化环境
            await self._initialize_environment(data, symbol)
            
            # 初始化智能体
            await self._initialize_agent()
            
            self._status = AdapterStatus.READY
            logger.info("FinRL Adapter initialization completed")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize FinRL adapter: {e}")
            self._status = AdapterStatus.ERROR
            raise AdapterError(f"Initialization failed: {e}")
    
    async def _initialize_environment(self, data: pd.DataFrame, symbol: str):
        """初始化交易环境"""
        trading_config = TradingConfig(**self.config.trading_config)
        
        # 特征提取
        enhanced_data = self.feature_extractor.extract_features(data)
        
        # 创建环境
        if self.config.environment_type == "single_asset":
            self.environment = SingleAssetTradingEnv(trading_config, enhanced_data, symbol)
        elif self.config.environment_type == "enhanced":
            self.environment = EnhancedSingleAssetTradingEnv(trading_config, enhanced_data, symbol)
        else:
            raise EnvironmentError(f"Unsupported environment type: {self.config.environment_type}")
        
        logger.info(f"Environment initialized: {self.config.environment_type}")
    
    async def _initialize_agent(self):
        """初始化智能体"""
        if self.environment is None:
            raise AdapterError("Environment must be initialized before agent")
        
        state_dim = self.environment.observation_space.shape[0]
        action_dim = self.environment.action_space.n if hasattr(self.environment.action_space, 'n') else self.environment.action_space.shape[0]
        
        # 根据算法类型创建智能体
        if self.config.algorithm == "DQN":
            agent_config = DQNConfig()
            self.agent = DQNAgent(agent_config, state_dim, action_dim)
        
        elif self.config.algorithm == "PPO":
            agent_config = PPOConfig()
            is_discrete = hasattr(self.environment.action_space, 'n')
            self.agent = PPOAgent(agent_config, state_dim, action_dim, is_discrete)
        
        elif self.config.algorithm == "A3C":
            agent_config = A3CConfig()
            is_discrete = hasattr(self.environment.action_space, 'n')
            self.agent = A3CAgent(agent_config, state_dim, action_dim, is_discrete)
        
        elif self.config.algorithm == "DDPG":
            agent_config = DDPGConfig()
            action_bound = getattr(self.environment.action_space, 'high', [1.0])[0]
            self.agent = DDPGAgent(agent_config, state_dim, action_dim, action_bound)
        
        else:
            raise ModelError(f"Unsupported algorithm: {self.config.algorithm}")
        
        logger.info(f"Agent initialized: {self.config.algorithm}")
    
    async def train(self, episodes: Optional[int] = None, **kwargs) -> Dict[str, Any]:
        """训练模型"""
        if self.agent is None or self.environment is None:
            raise AdapterError("Agent and environment must be initialized before training")
        
        training_episodes = episodes or self.config.total_episodes
        
        try:
            # 设置训练状态
            self._status = AdapterStatus.TRAINING
            self._stop_training = False
            
            # 异步训练
            if self.config.enable_parallel_training:
                return await self._parallel_train(training_episodes, **kwargs)
            else:
                return await self._sequential_train(training_episodes, **kwargs)
            
        except Exception as e:
            logger.error(f"Training failed: {e}")
            self._status = AdapterStatus.ERROR
            raise AdapterError(f"Training failed: {e}")
        
        finally:
            self._status = AdapterStatus.READY
    
    async def _sequential_train(self, episodes: int, **kwargs) -> Dict[str, Any]:
        """顺序训练"""
        training_stats = {
            "episodes": [],
            "rewards": [],
            "losses": [],
            "evaluations": []
        }
        
        for episode in range(episodes):
            if self._stop_training:
                break
            
            # 训练一个episode
            episode_stats = await self._train_single_episode()
            
            # 记录统计信息
            training_stats["episodes"].append(episode)
            training_stats["rewards"].append(episode_stats.get("reward", 0))
            training_stats["losses"].append(episode_stats.get("avg_loss", 0))
            
            self.current_episode += 1
            self.training_history.append(episode_stats)
            
            # 定期评估
            if (episode + 1) % self.config.eval_frequency == 0:
                eval_result = await self.evaluate()
                training_stats["evaluations"].append(eval_result)
                
                # 保存最佳模型
                if eval_result["avg_reward"] > self.best_reward:
                    self.best_reward = eval_result["avg_reward"]
                    await self.save_model(f"best_model_episode_{episode + 1}")
            
            # 定期保存模型
            if (episode + 1) % self.config.save_frequency == 0:
                await self.save_model(f"checkpoint_episode_{episode + 1}")
            
            # 发送进度更新
            progress = (episode + 1) / episodes
            await self._notify_progress(progress, episode_stats)
        
        return training_stats
    
    async def _parallel_train(self, episodes: int, **kwargs) -> Dict[str, Any]:
        """并行训练"""
        if self.config.algorithm != "A3C":
            logger.warning("Parallel training is only fully supported for A3C, falling back to sequential")
            return await self._sequential_train(episodes, **kwargs)
        
        # A3C并行训练实现
        training_stats = await self.agent.parallel_train(
            self.environment, episodes, self.config.num_workers
        )
        
        return training_stats
    
    async def _train_single_episode(self) -> Dict[str, Any]:
        """训练单个episode"""
        if hasattr(self.agent, 'train_episode'):
            # 对于环境内训练的智能体
            episode_stats = self.agent.train_episode(self.environment, self.config.max_steps_per_episode)
        else:
            # 手动环境交互训练
            episode_stats = await self._manual_episode_training()
        
        return episode_stats
    
    async def _manual_episode_training(self) -> Dict[str, Any]:
        """手动环境交互训练"""
        state = self.environment.reset()
        total_reward = 0
        steps = 0
        
        for step in range(self.config.max_steps_per_episode):
            # 选择动作
            action = self.agent.select_action(state, training=True)
            
            # 执行动作
            next_state, reward, done, info = self.environment.step(action)
            
            # 存储经验
            self.agent.store_experience(state, action, reward, next_state, done)
            
            # 训练
            if hasattr(self.agent, 'train_step'):
                self.agent.train_step()
            
            total_reward += reward
            state = next_state
            steps += 1
            
            if done:
                break
        
        return {
            "reward": total_reward,
            "steps": steps,
            "episode": self.current_episode
        }
    
    async def evaluate(self, episodes: Optional[int] = None) -> Dict[str, Any]:
        """评估模型"""
        if self.agent is None or self.environment is None:
            raise AdapterError("Agent and environment must be initialized before evaluation")
        
        eval_episodes = episodes or self.config.eval_episodes
        
        try:
            self._status = AdapterStatus.EVALUATING
            
            # 执行评估
            if hasattr(self.agent, 'evaluate'):
                eval_result = self.agent.evaluate(self.environment, eval_episodes)
            else:
                eval_result = await self._manual_evaluation(eval_episodes)
            
            self.evaluation_results.append({
                "timestamp": datetime.now(),
                "episode": self.current_episode,
                **eval_result
            })
            
            logger.info(f"Evaluation completed: avg_reward={eval_result.get('avg_reward', 0):.2f}")
            return eval_result
            
        except Exception as e:
            logger.error(f"Evaluation failed: {e}")
            raise AdapterError(f"Evaluation failed: {e}")
        
        finally:
            self._status = AdapterStatus.READY
    
    async def _manual_evaluation(self, episodes: int) -> Dict[str, Any]:
        """手动评估"""
        total_rewards = []
        
        for episode in range(episodes):
            state = self.environment.reset()
            total_reward = 0
            
            while True:
                action = self.agent.select_action(state, training=False)
                state, reward, done, _ = self.environment.step(action)
                total_reward += reward
                
                if done:
                    break
            
            total_rewards.append(total_reward)
        
        return {
            "avg_reward": np.mean(total_rewards),
            "std_reward": np.std(total_rewards),
            "min_reward": np.min(total_rewards),
            "max_reward": np.max(total_rewards)
        }
    
    async def predict(self, data: Any, **kwargs) -> Any:
        """模型预测"""
        if self.agent is None:
            raise AdapterError("Agent must be initialized before prediction")
        
        try:
            self._status = AdapterStatus.PREDICTING
            
            # 处理输入数据
            if isinstance(data, pd.DataFrame):
                # 提取特征
                processed_data = self.feature_extractor.extract_features(data)
                
                # 重置环境并获取初始状态
                if self.environment is not None:
                    self.environment.data = processed_data
                    state = self.environment.reset()
                else:
                    # 直接从数据构建状态
                    state = self._extract_state_from_data(processed_data)
            else:
                state = data
            
            # 执行预测
            action = self.agent.select_action(state, training=False)
            
            # 返回预测结果
            return {
                "action": action,
                "timestamp": datetime.now(),
                "confidence": getattr(self.agent, 'last_confidence', 1.0)
            }
            
        except Exception as e:
            logger.error(f"Prediction failed: {e}")
            raise AdapterError(f"Prediction failed: {e}")
        
        finally:
            self._status = AdapterStatus.READY
    
    def _extract_state_from_data(self, data: pd.DataFrame) -> np.ndarray:
        """从数据中提取状态"""
        # 获取最后几行数据作为状态
        lookback = self.feature_extractor.config.lookback_window
        recent_data = data.tail(lookback)
        
        # 使用特征列构建状态
        feature_cols = self.feature_extractor.feature_columns
        if feature_cols:
            state = recent_data[feature_cols].values.flatten()
        else:
            # 使用基础OHLCV数据
            basic_cols = ['open', 'high', 'low', 'close', 'volume']
            available_cols = [col for col in basic_cols if col in recent_data.columns]
            state = recent_data[available_cols].values.flatten()
        
        return state.astype(np.float32)
    
    async def save_model(self, model_name: str, **kwargs) -> bool:
        """保存模型"""
        if self.agent is None:
            raise AdapterError("No agent to save")
        
        try:
            # 创建保存路径
            model_path = Path(self.config.model_save_dir) / f"{model_name}.pkl"
            
            # 保存智能体模型
            if hasattr(self.agent, 'save_model'):
                self.agent.save_model(str(model_path))
            else:
                # 手动保存
                model_data = {
                    'agent_state': self.agent.__dict__,
                    'config': self.config,
                    'training_history': self.training_history,
                    'evaluation_results': self.evaluation_results
                }
                with open(model_path, 'wb') as f:
                    pickle.dump(model_data, f)
            
            # 保存元数据
            metadata = {
                'algorithm': self.config.algorithm,
                'environment_type': self.config.environment_type,
                'current_episode': self.current_episode,
                'best_reward': self.best_reward,
                'save_time': datetime.now().isoformat()
            }
            
            metadata_path = model_path.with_suffix('.json')
            with open(metadata_path, 'w') as f:
                json.dump(metadata, f, indent=2)
            
            logger.info(f"Model saved: {model_path}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to save model: {e}")
            return False
    
    async def load_model(self, model_name: str, **kwargs) -> bool:
        """加载模型"""
        try:
            model_path = Path(self.config.model_save_dir) / f"{model_name}.pkl"
            
            if not model_path.exists():
                raise AdapterError(f"Model file not found: {model_path}")
            
            # 加载智能体模型
            if self.agent and hasattr(self.agent, 'load_model'):
                self.agent.load_model(str(model_path))
            else:
                # 手动加载
                with open(model_path, 'rb') as f:
                    model_data = pickle.load(f)
                
                # 恢复状态
                if 'training_history' in model_data:
                    self.training_history = model_data['training_history']
                if 'evaluation_results' in model_data:
                    self.evaluation_results = model_data['evaluation_results']
            
            # 加载元数据
            metadata_path = model_path.with_suffix('.json')
            if metadata_path.exists():
                with open(metadata_path, 'r') as f:
                    metadata = json.load(f)
                
                self.current_episode = metadata.get('current_episode', 0)
                self.best_reward = metadata.get('best_reward', -np.inf)
            
            logger.info(f"Model loaded: {model_path}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            return False
    
    async def stop_training(self):
        """停止训练"""
        self._stop_training = True
        if self._training_task and not self._training_task.done():
            self._training_task.cancel()
            try:
                await self._training_task
            except asyncio.CancelledError:
                pass
        
        logger.info("Training stopped")
    
    def get_training_stats(self) -> Dict[str, Any]:
        """获取训练统计信息"""
        stats = {
            "current_episode": self.current_episode,
            "total_steps": self.total_steps,
            "best_reward": self.best_reward,
            "training_history_length": len(self.training_history),
            "evaluation_results_length": len(self.evaluation_results)
        }
        
        if self.agent and hasattr(self.agent, 'get_training_stats'):
            agent_stats = self.agent.get_training_stats()
            stats.update({"agent_stats": agent_stats})
        
        return stats
    
    async def _notify_progress(self, progress: float, stats: Dict[str, Any]):
        """通知训练进度"""
        progress_info = {
            "progress": progress,
            "episode": self.current_episode,
            "stats": stats,
            "timestamp": datetime.now().isoformat()
        }
        
        # 可以在这里添加进度回调或事件发送
        logger.debug(f"Training progress: {progress:.1%}, Episode: {self.current_episode}")
    
    async def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        health_info = await super().health_check()
        
        # 添加FinRL特有的健康检查
        health_info.update({
            "agent_initialized": self.agent is not None,
            "environment_initialized": self.environment is not None,
            "feature_extractor_initialized": self.feature_extractor is not None,
            "current_episode": self.current_episode,
            "training_active": self._status == AdapterStatus.TRAINING
        })
        
        return health_info