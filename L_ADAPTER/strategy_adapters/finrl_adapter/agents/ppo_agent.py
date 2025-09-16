"""
File Version: v1.0
Created Date: 2025-08-29
Last Modified: 2025-08-29
Author: Claude-05 (Adapter Layer专用开发者)
Purpose: FinRL PPO智能体实现
Dependencies: stable-baselines3, torch, gym, finrl
Status: Production Ready

Description:
    Proximal Policy Optimization (PPO) 智能体实现，支持连续和离散动作空间。
    具有更好的样本效率和稳定性，适合复杂的量化交易策略学习。

Change History:
- v1.0 (2025-08-29): 初始版本，实现完整PPO智能体
"""

import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
import torch.nn.functional as F
from torch.distributions import Categorical, Normal
from collections import deque
from typing import Dict, List, Tuple, Optional, Any, Union
import logging
from datetime import datetime
from dataclasses import dataclass

from L_ADAPTER.base.services.base_adapter import BaseAdapter
from L_ADAPTER.base.models.adapter_models import AdapterConfig
from L_ADAPTER.base.exceptions.adapter_exceptions import AdapterError, ModelError
from L_ADAPTER.strategy_adapters.models.neural_networks import ActorCriticNetwork, PolicyNetwork, ValueNetwork
from L_ADAPTER.strategy_adapters.environments.base_env import TradingEnvironment

logger = logging.getLogger(__name__)


@dataclass
class PPOConfig:
    """PPO配置参数"""
    learning_rate: float = 3e-4
    discount_factor: float = 0.99
    gae_lambda: float = 0.95
    clip_epsilon: float = 0.2
    value_clip_epsilon: float = 0.2
    entropy_coeff: float = 0.01
    value_loss_coeff: float = 0.5
    max_grad_norm: float = 0.5
    ppo_epochs: int = 4
    batch_size: int = 64
    buffer_size: int = 2048
    hidden_dim: int = 256
    action_space_type: str = "discrete"  # "discrete" or "continuous"
    normalize_advantages: bool = True
    use_gae: bool = True
    use_value_clipping: bool = True


class RolloutBuffer:
    """PPO经验缓冲区"""
    
    def __init__(self, buffer_size: int, state_dim: int, action_dim: int, action_space_type: str):
        self.buffer_size = buffer_size
        self.state_dim = state_dim
        self.action_dim = action_dim
        self.action_space_type = action_space_type
        
        # 缓冲区存储
        self.states = np.zeros((buffer_size, state_dim), dtype=np.float32)
        self.actions = np.zeros((buffer_size, action_dim if action_space_type == "continuous" else 1), dtype=np.float32)
        self.rewards = np.zeros(buffer_size, dtype=np.float32)
        self.values = np.zeros(buffer_size, dtype=np.float32)
        self.log_probs = np.zeros(buffer_size, dtype=np.float32)
        self.dones = np.zeros(buffer_size, dtype=np.bool_)
        self.advantages = np.zeros(buffer_size, dtype=np.float32)
        self.returns = np.zeros(buffer_size, dtype=np.float32)
        
        self.ptr = 0
        self.path_start_idx = 0
        self.max_size = buffer_size
    
    def store(self, state: np.ndarray, action: Union[int, np.ndarray], reward: float, 
              value: float, log_prob: float, done: bool):
        """存储经验"""
        assert self.ptr < self.max_size
        
        self.states[self.ptr] = state
        if self.action_space_type == "discrete":
            self.actions[self.ptr] = action
        else:
            self.actions[self.ptr] = action
        self.rewards[self.ptr] = reward
        self.values[self.ptr] = value
        self.log_probs[self.ptr] = log_prob
        self.dones[self.ptr] = done
        
        self.ptr += 1
    
    def finish_path(self, last_value: float = 0):
        """完成一个episode的路径"""
        path_slice = slice(self.path_start_idx, self.ptr)
        rewards = np.append(self.rewards[path_slice], last_value)
        values = np.append(self.values[path_slice], last_value)
        
        # 计算GAE优势
        deltas = rewards[:-1] + 0.99 * values[1:] * (1 - self.dones[path_slice]) - values[:-1]
        self.advantages[path_slice] = self._compute_gae(deltas, 0.99, 0.95)
        
        # 计算回报
        self.returns[path_slice] = self.advantages[path_slice] + self.values[path_slice]
        
        self.path_start_idx = self.ptr
    
    def _compute_gae(self, deltas: np.ndarray, gamma: float, lam: float) -> np.ndarray:
        """计算广义优势估计"""
        advantages = np.zeros_like(deltas)
        advantage = 0
        
        for t in reversed(range(len(deltas))):
            advantage = deltas[t] + gamma * lam * advantage * (1 - self.dones[self.path_start_idx + t])
            advantages[t] = advantage
        
        return advantages
    
    def get_batch(self, batch_size: Optional[int] = None) -> Dict[str, torch.Tensor]:
        """获取批次数据"""
        assert self.ptr == self.max_size
        
        # 标准化优势
        advantages = self.advantages.copy()
        advantages = (advantages - advantages.mean()) / (advantages.std() + 1e-8)
        
        # 随机排列索引
        indices = np.random.permutation(self.ptr)
        
        if batch_size is None:
            batch_size = self.ptr
        
        # 创建批次
        batches = []
        for start in range(0, self.ptr, batch_size):
            end = min(start + batch_size, self.ptr)
            batch_indices = indices[start:end]
            
            batch = {
                'states': torch.FloatTensor(self.states[batch_indices]),
                'actions': torch.LongTensor(self.actions[batch_indices].astype(int)) if self.action_space_type == "discrete" 
                         else torch.FloatTensor(self.actions[batch_indices]),
                'old_log_probs': torch.FloatTensor(self.log_probs[batch_indices]),
                'advantages': torch.FloatTensor(advantages[batch_indices]),
                'returns': torch.FloatTensor(self.returns[batch_indices]),
                'values': torch.FloatTensor(self.values[batch_indices])
            }
            batches.append(batch)
        
        return batches
    
    def clear(self):
        """清空缓冲区"""
        self.ptr = 0
        self.path_start_idx = 0


class PPOAgent:
    """Proximal Policy Optimization 智能体"""
    
    def __init__(self, config: PPOConfig, state_dim: int, action_dim: int, device: str = "cuda"):
        self.config = config
        self.state_dim = state_dim
        self.action_dim = action_dim
        self.device = torch.device(device if torch.cuda.is_available() else "cpu")
        
        # 网络初始化
        if config.action_space_type == "discrete":
            self.policy_net = ActorCriticNetwork(
                state_dim, action_dim, config.hidden_dim, discrete=True
            ).to(self.device)
        else:
            self.policy_net = ActorCriticNetwork(
                state_dim, action_dim, config.hidden_dim, discrete=False
            ).to(self.device)
        
        # 优化器
        self.optimizer = optim.Adam(self.policy_net.parameters(), lr=config.learning_rate)
        
        # 经验缓冲区
        self.buffer = RolloutBuffer(
            config.buffer_size, state_dim, action_dim, config.action_space_type
        )
        
        # 训练参数
        self.episode_count = 0
        self.step_count = 0
        
        # 性能指标
        self.policy_losses = []
        self.value_losses = []
        self.entropy_losses = []
        self.episode_rewards = []
        
        logger.info(f"PPO Agent initialized with device: {self.device}, action_space: {config.action_space_type}")
    
    def select_action(self, state: np.ndarray, training: bool = True) -> Tuple[Union[int, np.ndarray], float, float]:
        """选择动作并返回动作、对数概率和值函数"""
        with torch.no_grad():
            state_tensor = torch.FloatTensor(state).unsqueeze(0).to(self.device)
            
            if self.config.action_space_type == "discrete":
                logits, value = self.policy_net(state_tensor)
                dist = Categorical(logits=logits)
                
                if training:
                    action = dist.sample()
                else:
                    action = dist.probs.argmax(dim=-1)
                
                log_prob = dist.log_prob(action)
                action = action.item()
                
            else:  # continuous
                mean, log_std, value = self.policy_net(state_tensor)
                std = log_std.exp()
                dist = Normal(mean, std)
                
                if training:
                    action = dist.sample()
                else:
                    action = mean
                
                log_prob = dist.log_prob(action).sum(dim=-1)
                action = action.cpu().numpy().flatten()
            
            return action, log_prob.item(), value.item()
    
    def store_experience(self, state: np.ndarray, action: Union[int, np.ndarray], 
                        reward: float, value: float, log_prob: float, done: bool):
        """存储经验"""
        self.buffer.store(state, action, reward, value, log_prob, done)
    
    def update(self) -> Dict[str, float]:
        """PPO更新"""
        # 计算优势和回报
        with torch.no_grad():
            last_state = torch.FloatTensor(self.buffer.states[-1]).unsqueeze(0).to(self.device)
            if self.config.action_space_type == "discrete":
                _, last_value = self.policy_net(last_state)
            else:
                _, _, last_value = self.policy_net(last_state)
            last_value = last_value.item()
        
        self.buffer.finish_path(last_value)
        
        # 获取训练批次
        batches = self.buffer.get_batch(self.config.batch_size)
        
        policy_losses = []
        value_losses = []
        entropy_losses = []
        
        # PPO训练轮数
        for epoch in range(self.config.ppo_epochs):
            for batch in batches:
                # 移动到设备
                states = batch['states'].to(self.device)
                actions = batch['actions'].to(self.device)
                old_log_probs = batch['old_log_probs'].to(self.device)
                advantages = batch['advantages'].to(self.device)
                returns = batch['returns'].to(self.device)
                old_values = batch['values'].to(self.device)
                
                # 前向传播
                if self.config.action_space_type == "discrete":
                    logits, values = self.policy_net(states)
                    dist = Categorical(logits=logits)
                    
                    log_probs = dist.log_prob(actions.squeeze())
                    entropy = dist.entropy().mean()
                    
                else:  # continuous
                    mean, log_std, values = self.policy_net(states)
                    std = log_std.exp()
                    dist = Normal(mean, std)
                    
                    log_probs = dist.log_prob(actions).sum(dim=-1)
                    entropy = dist.entropy().sum(dim=-1).mean()
                
                # 计算概率比率
                ratio = torch.exp(log_probs - old_log_probs)
                
                # 策略损失 (PPO-Clip)
                surr1 = ratio * advantages
                surr2 = torch.clamp(ratio, 1 - self.config.clip_epsilon, 
                                   1 + self.config.clip_epsilon) * advantages
                policy_loss = -torch.min(surr1, surr2).mean()
                
                # 价值损失
                if self.config.use_value_clipping:
                    values_clipped = old_values + torch.clamp(
                        values.squeeze() - old_values,
                        -self.config.value_clip_epsilon,
                        self.config.value_clip_epsilon
                    )
                    value_loss1 = F.mse_loss(values.squeeze(), returns)
                    value_loss2 = F.mse_loss(values_clipped, returns)
                    value_loss = torch.max(value_loss1, value_loss2)
                else:
                    value_loss = F.mse_loss(values.squeeze(), returns)
                
                # 熵损失
                entropy_loss = -entropy
                
                # 总损失
                total_loss = (policy_loss + 
                             self.config.value_loss_coeff * value_loss + 
                             self.config.entropy_coeff * entropy_loss)
                
                # 反向传播
                self.optimizer.zero_grad()
                total_loss.backward()
                torch.nn.utils.clip_grad_norm_(self.policy_net.parameters(), 
                                             self.config.max_grad_norm)
                self.optimizer.step()
                
                # 记录损失
                policy_losses.append(policy_loss.item())
                value_losses.append(value_loss.item())
                entropy_losses.append(entropy_loss.item())
        
        # 清空缓冲区
        self.buffer.clear()
        
        # 更新统计
        avg_policy_loss = np.mean(policy_losses)
        avg_value_loss = np.mean(value_losses)
        avg_entropy_loss = np.mean(entropy_losses)
        
        self.policy_losses.append(avg_policy_loss)
        self.value_losses.append(avg_value_loss)
        self.entropy_losses.append(avg_entropy_loss)
        
        return {
            "policy_loss": avg_policy_loss,
            "value_loss": avg_value_loss,
            "entropy_loss": avg_entropy_loss,
            "total_loss": avg_policy_loss + avg_value_loss + avg_entropy_loss
        }
    
    def train_episode(self, env: TradingEnvironment) -> Dict[str, Any]:
        """训练一个episode"""
        state = env.reset()
        episode_reward = 0
        step_count = 0
        
        while not self.buffer.ptr == self.buffer.max_size:
            # 选择动作
            action, log_prob, value = self.select_action(state, training=True)
            
            # 执行动作
            next_state, reward, done, info = env.step(action)
            
            # 存储经验
            self.store_experience(state, action, reward, value, log_prob, done)
            
            episode_reward += reward
            step_count += 1
            self.step_count += 1
            
            state = next_state
            
            if done:
                state = env.reset()
                self.episode_rewards.append(episode_reward)
                episode_reward = 0
                self.episode_count += 1
        
        # 执行PPO更新
        update_stats = self.update()
        
        return {
            "episodes_completed": len([r for r in self.episode_rewards if r != 0]),
            "avg_episode_reward": np.mean(self.episode_rewards[-10:]) if self.episode_rewards else 0,
            "steps": step_count,
            **update_stats
        }
    
    def evaluate(self, env: TradingEnvironment, num_episodes: int = 10) -> Dict[str, float]:
        """评估智能体性能"""
        total_rewards = []
        total_steps = []
        
        for episode in range(num_episodes):
            state = env.reset()
            episode_reward = 0
            steps = 0
            
            while True:
                action, _, _ = self.select_action(state, training=False)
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
            "policy_net": self.policy_net.state_dict(),
            "optimizer": self.optimizer.state_dict(),
            "config": self.config,
            "episode_count": self.episode_count,
            "step_count": self.step_count
        }, filepath)
        
        logger.info(f"PPO model saved to {filepath}")
    
    def load_model(self, filepath: str):
        """加载模型"""
        checkpoint = torch.load(filepath, map_location=self.device)
        
        self.policy_net.load_state_dict(checkpoint["policy_net"])
        self.optimizer.load_state_dict(checkpoint["optimizer"])
        self.episode_count = checkpoint.get("episode_count", 0)
        self.step_count = checkpoint.get("step_count", 0)
        
        logger.info(f"PPO model loaded from {filepath}")
    
    def get_training_stats(self) -> Dict[str, Any]:
        """获取训练统计信息"""
        return {
            "total_episodes": self.episode_count,
            "total_steps": self.step_count,
            "avg_episode_reward": np.mean(self.episode_rewards[-100:]) if self.episode_rewards else 0,
            "avg_policy_loss": np.mean(self.policy_losses[-10:]) if self.policy_losses else 0,
            "avg_value_loss": np.mean(self.value_losses[-10:]) if self.value_losses else 0,
            "avg_entropy_loss": np.mean(self.entropy_losses[-10:]) if self.entropy_losses else 0,
            "device": str(self.device),
            "action_space_type": self.config.action_space_type
        }
    
    def reset_training_stats(self):
        """重置训练统计"""
        self.policy_losses.clear()
        self.value_losses.clear()
        self.entropy_losses.clear()
        self.episode_rewards.clear()
        self.episode_count = 0
        self.step_count = 0