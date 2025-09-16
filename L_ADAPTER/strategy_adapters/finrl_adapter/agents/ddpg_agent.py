"""
File Version: v1.0
Created Date: 2025-08-29
Last Modified: 2025-08-29
Author: Claude-05 (Adapter Layer专用开发者)
Purpose: FinRL DDPG智能体实现
Dependencies: stable-baselines3, torch, gym, finrl
Status: Production Ready

Description:
    Deep Deterministic Policy Gradient (DDPG) 强化学习智能体实现，支持连续动作空间
    的量化交易决策。集成经验回放、目标网络、噪声探索等技术，适合连续仓位控制。

Change History:
- v1.0 (2025-08-29): 初始版本，实现完整DDPG智能体
"""

import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
import torch.nn.functional as F
from collections import deque
import random
from typing import Dict, List, Tuple, Optional, Any
import logging
from datetime import datetime
from dataclasses import dataclass
import copy

from L_ADAPTER.base.services.base_adapter import BaseAdapter
from L_ADAPTER.base.models.adapter_models import AdapterConfig
from L_ADAPTER.base.exceptions.adapter_exceptions import AdapterError, ModelError
from L_ADAPTER.strategy_adapters.models.neural_networks import ActorNetwork, CriticNetwork
from L_ADAPTER.strategy_adapters.environments.base_env import TradingEnvironment

logger = logging.getLogger(__name__)


@dataclass
class DDPGConfig:
    """DDPG配置参数"""
    actor_lr: float = 1e-4
    critic_lr: float = 1e-3
    discount_factor: float = 0.99
    tau: float = 0.005  # 软更新系数
    memory_size: int = 1000000
    batch_size: int = 256
    hidden_dim: int = 400
    noise_std: float = 0.2
    noise_clip: float = 0.5
    policy_delay: int = 2  # TD3风格的延迟策略更新
    target_noise: float = 0.2
    exploration_noise: float = 0.1


class OUNoise:
    """Ornstein-Uhlenbeck噪声生成器"""
    
    def __init__(self, size: int, mu: float = 0.0, theta: float = 0.15, sigma: float = 0.2):
        self.size = size
        self.mu = mu * np.ones(size)
        self.theta = theta
        self.sigma = sigma
        self.reset()
    
    def reset(self):
        """重置噪声状态"""
        self.state = copy.copy(self.mu)
    
    def sample(self) -> np.ndarray:
        """生成噪声样本"""
        dx = self.theta * (self.mu - self.state) + self.sigma * np.random.normal(size=self.size)
        self.state += dx
        return self.state


class ReplayBuffer:
    """经验回放缓冲区"""
    
    def __init__(self, capacity: int, state_dim: int, action_dim: int, device: str):
        self.capacity = capacity
        self.device = torch.device(device)
        
        # 预分配内存提高效率
        self.states = torch.zeros((capacity, state_dim), dtype=torch.float32)
        self.actions = torch.zeros((capacity, action_dim), dtype=torch.float32)
        self.rewards = torch.zeros((capacity, 1), dtype=torch.float32)
        self.next_states = torch.zeros((capacity, state_dim), dtype=torch.float32)
        self.dones = torch.zeros((capacity, 1), dtype=torch.bool)
        
        self.ptr = 0
        self.size = 0
    
    def add(self, state: np.ndarray, action: np.ndarray, reward: float,
            next_state: np.ndarray, done: bool):
        """添加经验"""
        self.states[self.ptr] = torch.FloatTensor(state)
        self.actions[self.ptr] = torch.FloatTensor(action)
        self.rewards[self.ptr] = reward
        self.next_states[self.ptr] = torch.FloatTensor(next_state)
        self.dones[self.ptr] = done
        
        self.ptr = (self.ptr + 1) % self.capacity
        self.size = min(self.size + 1, self.capacity)
    
    def sample(self, batch_size: int) -> Tuple[torch.Tensor, ...]:
        """随机采样经验"""
        indices = torch.randint(0, self.size, (batch_size,))
        
        return (
            self.states[indices].to(self.device),
            self.actions[indices].to(self.device),
            self.rewards[indices].to(self.device),
            self.next_states[indices].to(self.device),
            self.dones[indices].to(self.device)
        )
    
    def __len__(self):
        return self.size


class DDPGAgent:
    """Deep Deterministic Policy Gradient 智能体"""
    
    def __init__(self, config: DDPGConfig, state_dim: int, action_dim: int,
                 action_bound: float = 1.0, device: str = "cuda"):
        self.config = config
        self.state_dim = state_dim
        self.action_dim = action_dim
        self.action_bound = action_bound
        self.device = torch.device(device if torch.cuda.is_available() else "cpu")
        
        # 网络初始化
        self.actor = ActorNetwork(state_dim, action_dim, config.hidden_dim, action_bound).to(self.device)
        self.critic = CriticNetwork(state_dim, action_dim, config.hidden_dim).to(self.device)
        
        # 目标网络
        self.target_actor = ActorNetwork(state_dim, action_dim, config.hidden_dim, action_bound).to(self.device)
        self.target_critic = CriticNetwork(state_dim, action_dim, config.hidden_dim).to(self.device)
        
        # 复制参数到目标网络
        self.target_actor.load_state_dict(self.actor.state_dict())
        self.target_critic.load_state_dict(self.critic.state_dict())
        
        # 优化器
        self.actor_optimizer = optim.Adam(self.actor.parameters(), lr=config.actor_lr)
        self.critic_optimizer = optim.Adam(self.critic.parameters(), lr=config.critic_lr)
        
        # 经验回放
        self.memory = ReplayBuffer(config.memory_size, state_dim, action_dim, device)
        
        # 噪声生成器
        self.noise = OUNoise(action_dim, sigma=config.exploration_noise)
        
        # 训练参数
        self.total_steps = 0
        self.episode_count = 0
        
        # 性能指标
        self.actor_losses = []
        self.critic_losses = []
        self.episode_rewards = []
        self.q_values_history = []
        
        logger.info(f"DDPG Agent initialized with device: {self.device}")
    
    def select_action(self, state: np.ndarray, training: bool = True, 
                     add_noise: bool = True) -> np.ndarray:
        """选择动作"""
        with torch.no_grad():
            state_tensor = torch.FloatTensor(state).unsqueeze(0).to(self.device)
            action = self.actor(state_tensor).cpu().numpy()[0]
            
            # 记录Q值用于分析
            if len(self.q_values_history) < 1000:
                q_value = self.critic(state_tensor, torch.FloatTensor(action).unsqueeze(0).to(self.device))
                self.q_values_history.append(q_value.cpu().item())
        
        # 添加噪声进行探索
        if training and add_noise:
            noise = self.noise.sample()
            action += noise
            action = np.clip(action, -self.action_bound, self.action_bound)
        
        return action
    
    def store_experience(self, state: np.ndarray, action: np.ndarray, reward: float,
                        next_state: np.ndarray, done: bool):
        """存储经验"""
        self.memory.add(state, action, reward, next_state, done)
    
    def soft_update(self, target_net: nn.Module, source_net: nn.Module, tau: float):
        """软更新目标网络"""
        with torch.no_grad():
            for target_param, source_param in zip(target_net.parameters(), source_net.parameters()):
                target_param.data.copy_(tau * source_param.data + (1.0 - tau) * target_param.data)
    
    def train_step(self) -> Optional[Dict[str, float]]:
        """训练步骤"""
        if len(self.memory) < self.config.batch_size:
            return None
        
        # 采样经验
        states, actions, rewards, next_states, dones = self.memory.sample(self.config.batch_size)
        
        # 训练Critic网络
        with torch.no_grad():
            # 计算目标动作并添加噪声
            target_actions = self.target_actor(next_states)
            noise = torch.normal(0, self.config.target_noise, size=target_actions.shape).to(self.device)
            noise = torch.clamp(noise, -self.config.noise_clip, self.config.noise_clip)
            target_actions = torch.clamp(target_actions + noise, -self.action_bound, self.action_bound)
            
            # 计算目标Q值
            target_q = self.target_critic(next_states, target_actions)
            target_q = rewards + (self.config.discount_factor * target_q * (~dones))
        
        # 当前Q值
        current_q = self.critic(states, actions)
        
        # Critic损失
        critic_loss = F.mse_loss(current_q, target_q)
        
        # 更新Critic
        self.critic_optimizer.zero_grad()
        critic_loss.backward()
        torch.nn.utils.clip_grad_norm_(self.critic.parameters(), 1.0)
        self.critic_optimizer.step()
        
        # 延迟策略更新
        actor_loss = 0.0
        if self.total_steps % self.config.policy_delay == 0:
            # 训练Actor网络
            predicted_actions = self.actor(states)
            actor_loss = -self.critic(states, predicted_actions).mean()
            
            # 更新Actor
            self.actor_optimizer.zero_grad()
            actor_loss.backward()
            torch.nn.utils.clip_grad_norm_(self.actor.parameters(), 1.0)
            self.actor_optimizer.step()
            
            # 软更新目标网络
            self.soft_update(self.target_actor, self.actor, self.config.tau)
            self.soft_update(self.target_critic, self.critic, self.config.tau)
            
            actor_loss = actor_loss.item()
        
        # 记录损失
        self.critic_losses.append(critic_loss.item())
        if actor_loss != 0.0:
            self.actor_losses.append(actor_loss)
        
        self.total_steps += 1
        
        return {
            "critic_loss": critic_loss.item(),
            "actor_loss": actor_loss,
            "q_mean": current_q.mean().item()
        }
    
    def train_episode(self, env: TradingEnvironment, max_steps: int = 1000) -> Dict[str, float]:
        """训练一个episode"""
        state = env.reset()
        self.noise.reset()
        
        total_reward = 0
        steps = 0
        losses = []
        
        for step in range(max_steps):
            # 选择动作
            action = self.select_action(state, training=True)
            
            # 执行动作
            next_state, reward, done, info = env.step(action)
            
            # 存储经验
            self.store_experience(state, action, reward, next_state, done)
            
            # 训练
            if step % 1 == 0:  # 每步都训练
                loss_dict = self.train_step()
                if loss_dict:
                    losses.append(loss_dict)
            
            total_reward += reward
            state = next_state
            steps += 1
            
            if done:
                break
        
        self.episode_count += 1
        self.episode_rewards.append(total_reward)
        
        # 返回训练统计
        avg_critic_loss = np.mean([l["critic_loss"] for l in losses]) if losses else 0
        avg_actor_loss = np.mean([l["actor_loss"] for l in losses if l["actor_loss"] != 0.0]) if losses else 0
        avg_q_value = np.mean([l["q_mean"] for l in losses]) if losses else 0
        
        return {
            "episode": self.episode_count,
            "reward": total_reward,
            "steps": steps,
            "critic_loss": avg_critic_loss,
            "actor_loss": avg_actor_loss,
            "q_mean": avg_q_value,
            "memory_size": len(self.memory)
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
                action = self.select_action(state, training=False, add_noise=False)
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
            "actor": self.actor.state_dict(),
            "critic": self.critic.state_dict(),
            "target_actor": self.target_actor.state_dict(),
            "target_critic": self.target_critic.state_dict(),
            "actor_optimizer": self.actor_optimizer.state_dict(),
            "critic_optimizer": self.critic_optimizer.state_dict(),
            "config": self.config,
            "episode_count": self.episode_count,
            "total_steps": self.total_steps
        }, filepath)
        
        logger.info(f"DDPG model saved to {filepath}")
    
    def load_model(self, filepath: str):
        """加载模型"""
        checkpoint = torch.load(filepath, map_location=self.device)
        
        self.actor.load_state_dict(checkpoint["actor"])
        self.critic.load_state_dict(checkpoint["critic"])
        self.target_actor.load_state_dict(checkpoint["target_actor"])
        self.target_critic.load_state_dict(checkpoint["target_critic"])
        self.actor_optimizer.load_state_dict(checkpoint["actor_optimizer"])
        self.critic_optimizer.load_state_dict(checkpoint["critic_optimizer"])
        self.episode_count = checkpoint.get("episode_count", 0)
        self.total_steps = checkpoint.get("total_steps", 0)
        
        logger.info(f"DDPG model loaded from {filepath}")
    
    def get_training_stats(self) -> Dict[str, Any]:
        """获取训练统计信息"""
        return {
            "total_episodes": self.episode_count,
            "total_steps": self.total_steps,
            "avg_episode_reward": np.mean(self.episode_rewards[-100:]) if self.episode_rewards else 0,
            "avg_critic_loss": np.mean(self.critic_losses[-100:]) if self.critic_losses else 0,
            "avg_actor_loss": np.mean(self.actor_losses[-100:]) if self.actor_losses else 0,
            "avg_q_value": np.mean(self.q_values_history[-100:]) if self.q_values_history else 0,
            "memory_size": len(self.memory),
            "device": str(self.device)
        }
    
    def reset_training_stats(self):
        """重置训练统计"""
        self.actor_losses.clear()
        self.critic_losses.clear()
        self.episode_rewards.clear()
        self.q_values_history.clear()
        self.episode_count = 0
        self.total_steps = 0
        self.noise.reset()