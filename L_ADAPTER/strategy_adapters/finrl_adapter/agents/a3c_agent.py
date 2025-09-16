"""
File Version: v1.0
Created Date: 2025-08-29
Last Modified: 2025-08-29
Author: Claude-05 (Adapter Layer专用开发者)
Purpose: FinRL A3C智能体实现
Dependencies: stable-baselines3, torch, gym, finrl
Status: Production Ready

Description:
    Asynchronous Actor-Critic (A3C) 智能体实现，支持多进程异步学习。
    通过多个并行环境提高样本效率和训练稳定性，适合长期量化策略学习。

Change History:
- v1.0 (2025-08-29): 初始版本，实现完整A3C智能体
"""

import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
import torch.nn.functional as F
import torch.multiprocessing as mp
from torch.distributions import Categorical, Normal
from typing import Dict, List, Tuple, Optional, Any, Union
import logging
from datetime import datetime
from dataclasses import dataclass
import threading
import time

from L_ADAPTER.base.services.base_adapter import BaseAdapter
from L_ADAPTER.base.models.adapter_models import AdapterConfig
from L_ADAPTER.base.exceptions.adapter_exceptions import AdapterError, ModelError
from L_ADAPTER.strategy_adapters.models.neural_networks import ActorCriticNetwork
from L_ADAPTER.strategy_adapters.environments.base_env import TradingEnvironment

logger = logging.getLogger(__name__)


@dataclass
class A3CConfig:
    """A3C配置参数"""
    learning_rate: float = 1e-4
    discount_factor: float = 0.99
    entropy_coeff: float = 0.01
    value_loss_coeff: float = 0.5
    max_grad_norm: float = 50.0
    local_update_steps: int = 20
    hidden_dim: int = 256
    num_workers: int = 4
    action_space_type: str = "discrete"  # "discrete" or "continuous"
    shared_optimizer: bool = True
    tau: float = 1.0  # 软更新参数


class SharedAdam(torch.optim.Adam):
    """共享Adam优化器，用于A3C的参数共享"""
    
    def __init__(self, params, lr=1e-3, betas=(0.9, 0.99), eps=1e-8, weight_decay=0):
        super(SharedAdam, self).__init__(params, lr=lr, betas=betas, eps=eps, weight_decay=weight_decay)
        
        # 将状态字典共享到共享内存
        for group in self.param_groups:
            for p in group['params']:
                state = self.state[p]
                state['step'] = torch.zeros(1)
                state['exp_avg'] = torch.zeros_like(p.data)
                state['exp_avg_sq'] = torch.zeros_like(p.data)
                
                # 共享内存
                state['step'].share_memory_()
                state['exp_avg'].share_memory_()
                state['exp_avg_sq'].share_memory_()


class GlobalNetwork:
    """全局网络，包含共享参数"""
    
    def __init__(self, state_dim: int, action_dim: int, hidden_dim: int, 
                 action_space_type: str = "discrete"):
        self.action_space_type = action_space_type
        
        self.network = ActorCriticNetwork(
            state_dim, action_dim, hidden_dim, discrete=(action_space_type == "discrete")
        )
        
        # 共享网络参数
        for param in self.network.parameters():
            param.share_memory_()
    
    def parameters(self):
        return self.network.parameters()


class LocalWorker(mp.Process):
    """本地工作进程"""
    
    def __init__(self, worker_id: int, global_network: GlobalNetwork, 
                 optimizer: SharedAdam, config: A3CConfig,
                 env_fn, shared_stats: dict, device: str = "cpu"):
        super(LocalWorker, self).__init__()
        
        self.worker_id = worker_id
        self.global_network = global_network
        self.optimizer = optimizer
        self.config = config
        self.env_fn = env_fn
        self.shared_stats = shared_stats
        self.device = torch.device(device)
        
        # 本地网络
        state_dim = global_network.network.state_dim
        action_dim = global_network.network.action_dim
        
        self.local_network = ActorCriticNetwork(
            state_dim, action_dim, config.hidden_dim, 
            discrete=(config.action_space_type == "discrete")
        ).to(self.device)
        
        # 同步全局参数
        self._sync_with_global()
        
        logger.info(f"Worker {worker_id} initialized on device: {device}")
    
    def _sync_with_global(self):
        """同步全局网络参数到本地网络"""
        self.local_network.load_state_dict(self.global_network.network.state_dict())
    
    def _select_action(self, state: np.ndarray) -> Tuple[Union[int, np.ndarray], float, float]:
        """选择动作"""
        with torch.no_grad():
            state_tensor = torch.FloatTensor(state).unsqueeze(0).to(self.device)
            
            if self.config.action_space_type == "discrete":
                logits, value = self.local_network(state_tensor)
                dist = Categorical(logits=logits)
                
                action = dist.sample()
                log_prob = dist.log_prob(action)
                action = action.item()
                
            else:  # continuous
                mean, log_std, value = self.local_network(state_tensor)
                std = log_std.exp()
                dist = Normal(mean, std)
                
                action = dist.sample()
                log_prob = dist.log_prob(action).sum(dim=-1)
                action = action.cpu().numpy().flatten()
            
            return action, log_prob.item(), value.item()
    
    def _compute_returns_and_advantages(self, rewards: List[float], values: List[float], 
                                      next_value: float, dones: List[bool]) -> Tuple[List[float], List[float]]:
        """计算回报和优势"""
        returns = []
        advantages = []
        
        # 计算回报
        R = next_value
        for i in reversed(range(len(rewards))):
            R = rewards[i] + self.config.discount_factor * R * (1 - dones[i])
            returns.insert(0, R)
        
        # 计算优势 (TD Error)
        for i in range(len(rewards)):
            advantage = returns[i] - values[i]
            advantages.append(advantage)
        
        return returns, advantages
    
    def _update_global_network(self, states: List[np.ndarray], actions: List[Union[int, np.ndarray]],
                              returns: List[float], advantages: List[float]):
        """更新全局网络"""
        states_tensor = torch.FloatTensor(np.array(states)).to(self.device)
        returns_tensor = torch.FloatTensor(returns).to(self.device)
        advantages_tensor = torch.FloatTensor(advantages).to(self.device)
        
        # 标准化优势
        advantages_tensor = (advantages_tensor - advantages_tensor.mean()) / (advantages_tensor.std() + 1e-8)
        
        if self.config.action_space_type == "discrete":
            actions_tensor = torch.LongTensor(actions).to(self.device)
            
            logits, values = self.local_network(states_tensor)
            dist = Categorical(logits=logits)
            
            log_probs = dist.log_prob(actions_tensor)
            entropy = dist.entropy().mean()
            
        else:  # continuous
            actions_tensor = torch.FloatTensor(np.array(actions)).to(self.device)
            
            mean, log_std, values = self.local_network(states_tensor)
            std = log_std.exp()
            dist = Normal(mean, std)
            
            log_probs = dist.log_prob(actions_tensor).sum(dim=-1)
            entropy = dist.entropy().sum(dim=-1).mean()
        
        # 计算损失
        actor_loss = -(log_probs * advantages_tensor).mean()
        critic_loss = F.mse_loss(values.squeeze(), returns_tensor)
        entropy_loss = -entropy
        
        total_loss = (actor_loss + 
                     self.config.value_loss_coeff * critic_loss + 
                     self.config.entropy_coeff * entropy_loss)
        
        # 计算梯度
        self.optimizer.zero_grad()
        total_loss.backward()
        
        # 梯度裁剪
        torch.nn.utils.clip_grad_norm_(self.local_network.parameters(), self.config.max_grad_norm)
        
        # 确保梯度在全局网络中
        for local_param, global_param in zip(self.local_network.parameters(), 
                                           self.global_network.parameters()):
            if global_param.grad is None:
                global_param.grad = local_param.grad.clone()
            else:
                global_param.grad += local_param.grad
        
        # 更新全局网络
        self.optimizer.step()
        
        # 同步本地网络
        self._sync_with_global()
        
        return {
            "actor_loss": actor_loss.item(),
            "critic_loss": critic_loss.item(),
            "entropy_loss": entropy_loss.item(),
            "total_loss": total_loss.item()
        }
    
    def run(self):
        """工作进程主循环"""
        env = self.env_fn()
        state = env.reset()
        
        episode_reward = 0
        episode_length = 0
        episode_count = 0
        
        while True:
            # 收集经验
            states = []
            actions = []
            rewards = []
            values = []
            dones = []
            
            for step in range(self.config.local_update_steps):
                action, log_prob, value = self._select_action(state)
                next_state, reward, done, info = env.step(action)
                
                states.append(state)
                actions.append(action)
                rewards.append(reward)
                values.append(value)
                dones.append(done)
                
                episode_reward += reward
                episode_length += 1
                
                state = next_state
                
                if done:
                    state = env.reset()
                    episode_count += 1
                    
                    # 更新共享统计
                    with self.shared_stats['lock']:
                        self.shared_stats['episodes'].append(episode_reward)
                        self.shared_stats['episode_lengths'].append(episode_length)
                    
                    episode_reward = 0
                    episode_length = 0
                    break
            
            # 计算下一状态的价值
            if done:
                next_value = 0
            else:
                _, _, next_value = self._select_action(state)
            
            # 计算回报和优势
            returns, advantages = self._compute_returns_and_advantages(
                rewards, values, next_value, dones
            )
            
            # 更新全局网络
            loss_stats = self._update_global_network(states, actions, returns, advantages)
            
            # 记录统计信息
            with self.shared_stats['lock']:
                for key, value in loss_stats.items():
                    if key not in self.shared_stats:
                        self.shared_stats[key] = []
                    self.shared_stats[key].append(value)
                
                self.shared_stats['updates'] += 1
                
                # 定期打印统计信息
                if self.shared_stats['updates'] % 100 == 0:
                    avg_reward = np.mean(self.shared_stats['episodes'][-100:]) if self.shared_stats['episodes'] else 0
                    logger.info(f"Worker {self.worker_id}: Updates={self.shared_stats['updates']}, "
                              f"Avg Reward={avg_reward:.2f}, Episodes={len(self.shared_stats['episodes'])}")


class A3CAgent:
    """Asynchronous Actor-Critic 智能体"""
    
    def __init__(self, config: A3CConfig, state_dim: int, action_dim: int, 
                 env_fn, device: str = "cpu"):
        self.config = config
        self.state_dim = state_dim
        self.action_dim = action_dim
        self.env_fn = env_fn
        self.device = device
        
        # 全局网络
        self.global_network = GlobalNetwork(state_dim, action_dim, config.hidden_dim, config.action_space_type)
        
        # 共享优化器
        if config.shared_optimizer:
            self.optimizer = SharedAdam(self.global_network.parameters(), lr=config.learning_rate)
        else:
            self.optimizer = optim.Adam(self.global_network.parameters(), lr=config.learning_rate)
        
        # 共享统计信息
        self.manager = mp.Manager()
        self.shared_stats = self.manager.dict()
        self.shared_stats['episodes'] = self.manager.list()
        self.shared_stats['episode_lengths'] = self.manager.list()
        self.shared_stats['updates'] = 0
        self.shared_stats['lock'] = self.manager.Lock()
        
        # 工作进程
        self.workers = []
        self.training = False
        
        logger.info(f"A3C Agent initialized with {config.num_workers} workers")
    
    def train(self, max_episodes: int = 1000):
        """开始训练"""
        logger.info(f"Starting A3C training with {self.config.num_workers} workers for {max_episodes} episodes")
        
        self.training = True
        
        # 创建并启动工作进程
        for worker_id in range(self.config.num_workers):
            worker = LocalWorker(
                worker_id, self.global_network, self.optimizer, self.config,
                self.env_fn, self.shared_stats, self.device
            )
            worker.start()
            self.workers.append(worker)
        
        # 监控训练进度
        start_time = time.time()
        try:
            while len(self.shared_stats['episodes']) < max_episodes:
                time.sleep(10)  # 每10秒检查一次
                
                if len(self.shared_stats['episodes']) % 100 == 0:
                    elapsed_time = time.time() - start_time
                    avg_reward = np.mean(self.shared_stats['episodes'][-100:]) if self.shared_stats['episodes'] else 0
                    logger.info(f"Training progress: {len(self.shared_stats['episodes'])}/{max_episodes} episodes, "
                              f"Avg Reward: {avg_reward:.2f}, Time: {elapsed_time:.1f}s")
        
        except KeyboardInterrupt:
            logger.info("Training interrupted by user")
        
        finally:
            self.stop_training()
        
        logger.info("A3C training completed")
    
    def stop_training(self):
        """停止训练"""
        if self.training:
            logger.info("Stopping A3C training...")
            self.training = False
            
            # 终止所有工作进程
            for worker in self.workers:
                if worker.is_alive():
                    worker.terminate()
                    worker.join(timeout=5)
                    if worker.is_alive():
                        worker.kill()
            
            self.workers.clear()
    
    def select_action(self, state: np.ndarray, training: bool = False) -> Union[int, np.ndarray]:
        """选择动作 (用于评估)"""
        with torch.no_grad():
            state_tensor = torch.FloatTensor(state).unsqueeze(0).to(self.device)
            
            if self.config.action_space_type == "discrete":
                logits, _ = self.global_network.network(state_tensor)
                dist = Categorical(logits=logits)
                action = dist.probs.argmax(dim=-1).item()
                
            else:  # continuous
                mean, log_std, _ = self.global_network.network(state_tensor)
                action = mean.cpu().numpy().flatten()
            
            return action
    
    def evaluate(self, num_episodes: int = 10) -> Dict[str, float]:
        """评估智能体性能"""
        env = self.env_fn()
        total_rewards = []
        total_steps = []
        
        for episode in range(num_episodes):
            state = env.reset()
            episode_reward = 0
            steps = 0
            
            while True:
                action = self.select_action(state, training=False)
                state, reward, done, _ = env.step(action)
                episode_reward += reward
                steps += 1
                
                if done:
                    break
            
            total_rewards.append(episode_reward)
            total_steps.append(steps)
        
        return {
            "avg_reward": np.mean(total_rewards),
            "std_reward": np.std(total_rewards),
            "avg_steps": np.mean(total_steps),
            "success_rate": sum(1 for r in total_rewards if r > 0) / len(total_rewards)
        }
    
    def save_model(self, filepath: str):
        """保存模型"""
        torch.save({
            "global_network": self.global_network.network.state_dict(),
            "optimizer": self.optimizer.state_dict() if hasattr(self.optimizer, 'state_dict') else None,
            "config": self.config,
            "training_stats": dict(self.shared_stats) if hasattr(self, 'shared_stats') else {}
        }, filepath)
        
        logger.info(f"A3C model saved to {filepath}")
    
    def load_model(self, filepath: str):
        """加载模型"""
        checkpoint = torch.load(filepath, map_location=self.device)
        
        self.global_network.network.load_state_dict(checkpoint["global_network"])
        if checkpoint.get("optimizer") and hasattr(self.optimizer, 'load_state_dict'):
            self.optimizer.load_state_dict(checkpoint["optimizer"])
        
        logger.info(f"A3C model loaded from {filepath}")
    
    def get_training_stats(self) -> Dict[str, Any]:
        """获取训练统计信息"""
        if not hasattr(self, 'shared_stats'):
            return {}
        
        stats = dict(self.shared_stats)
        episodes = list(stats.get('episodes', []))
        episode_lengths = list(stats.get('episode_lengths', []))
        
        return {
            "total_episodes": len(episodes),
            "total_updates": stats.get('updates', 0),
            "avg_episode_reward": np.mean(episodes[-100:]) if episodes else 0,
            "avg_episode_length": np.mean(episode_lengths[-100:]) if episode_lengths else 0,
            "num_workers": self.config.num_workers,
            "device": str(self.device),
            "action_space_type": self.config.action_space_type,
            "training_active": self.training
        }
    
    def __del__(self):
        """清理资源"""
        if hasattr(self, 'training') and self.training:
            self.stop_training()