"""
File Version: v1.0
Created Date: 2025-08-29
Last Modified: 2025-08-29
Author: Claude-05 (Adapter Layer专用开发者)
Purpose: FinRL DQN智能体实现
Dependencies: stable-baselines3, torch, gym, finrl
Status: Production Ready

Description:
    Deep Q-Network (DQN) 强化学习智能体实现，支持离散动作空间的量化交易决策。
    集成经验回放、目标网络、双重DQN等高级技术，适合股票买卖决策场景。

Change History:
- v1.0 (2025-08-29): 初始版本，实现完整DQN智能体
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

from L_ADAPTER.base.services.base_adapter import BaseAdapter
from L_ADAPTER.base.models.adapter_models import AdapterConfig
from L_ADAPTER.base.exceptions.adapter_exceptions import AdapterError, ModelError
from L_ADAPTER.strategy_adapters.models.neural_networks import DQNNetwork, DuelingDQNNetwork
from L_ADAPTER.strategy_adapters.environments.base_env import TradingEnvironment

logger = logging.getLogger(__name__)


@dataclass
class DQNConfig:
    """DQN配置参数"""
    learning_rate: float = 1e-4
    discount_factor: float = 0.95
    epsilon_start: float = 1.0
    epsilon_end: float = 0.01
    epsilon_decay: float = 0.995
    memory_size: int = 100000
    batch_size: int = 64
    target_update_freq: int = 1000
    hidden_dim: int = 256
    use_dueling: bool = True
    use_double_dqn: bool = True
    use_priority_replay: bool = True


class PriorityReplayBuffer:
    """优先经验回放缓冲区"""
    
    def __init__(self, capacity: int, alpha: float = 0.6):
        self.capacity = capacity
        self.alpha = alpha
        self.buffer = deque(maxlen=capacity)
        self.priorities = deque(maxlen=capacity)
        self.max_priority = 1.0
    
    def add(self, experience: Tuple, priority: Optional[float] = None):
        """添加经验"""
        if priority is None:
            priority = self.max_priority
        
        self.buffer.append(experience)
        self.priorities.append(priority ** self.alpha)
        
        if priority > self.max_priority:
            self.max_priority = priority
    
    def sample(self, batch_size: int, beta: float = 0.4) -> Tuple[List, np.ndarray, List[int]]:
        """优先级采样"""
        if len(self.buffer) < batch_size:
            return self.buffer, np.ones(len(self.buffer)), list(range(len(self.buffer)))
        
        # 计算采样概率
        priorities = np.array(self.priorities)
        probabilities = priorities / priorities.sum()
        
        # 重要性权重
        weights = (len(self.buffer) * probabilities) ** (-beta)
        weights = weights / weights.max()
        
        # 采样
        indices = np.random.choice(len(self.buffer), batch_size, p=probabilities)
        experiences = [self.buffer[idx] for idx in indices]
        
        return experiences, weights[indices], indices.tolist()
    
    def update_priorities(self, indices: List[int], priorities: List[float]):
        """更新优先级"""
        for idx, priority in zip(indices, priorities):
            if 0 <= idx < len(self.priorities):
                self.priorities[idx] = (priority + 1e-6) ** self.alpha
                if priority > self.max_priority:
                    self.max_priority = priority
    
    def __len__(self):
        return len(self.buffer)


class DQNAgent:
    """Deep Q-Network 智能体"""
    
    def __init__(self, config: DQNConfig, state_dim: int, action_dim: int, device: str = "cuda"):
        self.config = config
        self.state_dim = state_dim
        self.action_dim = action_dim
        self.device = torch.device(device if torch.cuda.is_available() else "cpu")
        
        # 网络初始化
        if config.use_dueling:
            self.q_network = DuelingDQNNetwork(state_dim, action_dim, config.hidden_dim).to(self.device)
            self.target_network = DuelingDQNNetwork(state_dim, action_dim, config.hidden_dim).to(self.device)
        else:
            self.q_network = DQNNetwork(state_dim, action_dim, config.hidden_dim).to(self.device)
            self.target_network = DQNNetwork(state_dim, action_dim, config.hidden_dim).to(self.device)
        
        # 复制网络权重到目标网络
        self.target_network.load_state_dict(self.q_network.state_dict())
        
        # 优化器
        self.optimizer = optim.Adam(self.q_network.parameters(), lr=config.learning_rate)
        
        # 经验回放
        if config.use_priority_replay:
            self.memory = PriorityReplayBuffer(config.memory_size)
        else:
            self.memory = deque(maxlen=config.memory_size)
        
        # 训练参数
        self.epsilon = config.epsilon_start
        self.steps_done = 0
        self.episode_count = 0
        
        # 性能指标
        self.training_losses = []
        self.episode_rewards = []
        self.q_values_history = []
        
        logger.info(f"DQN Agent initialized with device: {self.device}")
    
    def select_action(self, state: np.ndarray, training: bool = True) -> int:
        """选择动作 (epsilon-greedy策略)"""
        if training and random.random() < self.epsilon:
            return random.randrange(self.action_dim)
        
        with torch.no_grad():
            state_tensor = torch.FloatTensor(state).unsqueeze(0).to(self.device)
            q_values = self.q_network(state_tensor)
            action = q_values.max(1)[1].item()
            
            # 记录Q值用于分析
            if len(self.q_values_history) < 1000:
                self.q_values_history.append(q_values.cpu().numpy().flatten())
            
            return action
    
    def store_experience(self, state: np.ndarray, action: int, reward: float, 
                        next_state: np.ndarray, done: bool):
        """存储经验"""
        experience = (state, action, reward, next_state, done)
        
        if isinstance(self.memory, PriorityReplayBuffer):
            # 计算TD误差作为优先级
            with torch.no_grad():
                state_tensor = torch.FloatTensor(state).unsqueeze(0).to(self.device)
                next_state_tensor = torch.FloatTensor(next_state).unsqueeze(0).to(self.device)
                
                current_q = self.q_network(state_tensor)[0][action]
                if done:
                    target_q = reward
                else:
                    target_q = reward + self.config.discount_factor * self.target_network(next_state_tensor).max(1)[0]
                
                td_error = abs(current_q - target_q).item()
                self.memory.add(experience, td_error)
        else:
            self.memory.append(experience)
    
    def train_step(self) -> Optional[float]:
        """训练步骤"""
        if len(self.memory) < self.config.batch_size:
            return None
        
        # 采样经验
        if isinstance(self.memory, PriorityReplayBuffer):
            experiences, weights, indices = self.memory.sample(
                self.config.batch_size, beta=0.4 + 0.6 * (self.steps_done / 100000)
            )
            weights = torch.FloatTensor(weights).to(self.device)
        else:
            experiences = random.sample(self.memory, self.config.batch_size)
            weights = torch.ones(self.config.batch_size).to(self.device)
            indices = None
        
        # 解包经验
        states, actions, rewards, next_states, dones = zip(*experiences)
        
        states = torch.FloatTensor(np.array(states)).to(self.device)
        actions = torch.LongTensor(actions).to(self.device)
        rewards = torch.FloatTensor(rewards).to(self.device)
        next_states = torch.FloatTensor(np.array(next_states)).to(self.device)
        dones = torch.BoolTensor(dones).to(self.device)
        
        # 计算当前Q值
        current_q_values = self.q_network(states).gather(1, actions.unsqueeze(1))
        
        # 计算目标Q值
        with torch.no_grad():
            if self.config.use_double_dqn:
                # Double DQN
                next_actions = self.q_network(next_states).max(1)[1].unsqueeze(1)
                next_q_values = self.target_network(next_states).gather(1, next_actions)
            else:
                # Standard DQN
                next_q_values = self.target_network(next_states).max(1)[0].unsqueeze(1)
            
            target_q_values = rewards.unsqueeze(1) + (self.config.discount_factor * next_q_values * ~dones.unsqueeze(1))
        
        # 计算损失
        td_errors = target_q_values - current_q_values
        loss = (weights.unsqueeze(1) * (td_errors ** 2)).mean()
        
        # 反向传播
        self.optimizer.zero_grad()
        loss.backward()
        
        # 梯度裁剪
        torch.nn.utils.clip_grad_norm_(self.q_network.parameters(), 1.0)
        
        self.optimizer.step()
        
        # 更新优先级
        if isinstance(self.memory, PriorityReplayBuffer) and indices is not None:
            priorities = abs(td_errors.detach().cpu().numpy().flatten())
            self.memory.update_priorities(indices, priorities)
        
        # 更新epsilon
        if self.epsilon > self.config.epsilon_end:
            self.epsilon *= self.config.epsilon_decay
        
        # 更新目标网络
        self.steps_done += 1
        if self.steps_done % self.config.target_update_freq == 0:
            self.target_network.load_state_dict(self.q_network.state_dict())
        
        # 记录损失
        self.training_losses.append(loss.item())
        
        return loss.item()
    
    def train_episode(self, env: TradingEnvironment, max_steps: int = 1000) -> Dict[str, float]:
        """训练一个episode"""
        state = env.reset()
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
            if step % 4 == 0:  # 每4步训练一次
                loss = self.train_step()
                if loss is not None:
                    losses.append(loss)
            
            total_reward += reward
            state = next_state
            steps += 1
            
            if done:
                break
        
        self.episode_count += 1
        self.episode_rewards.append(total_reward)
        
        # 返回训练统计
        return {
            "episode": self.episode_count,
            "reward": total_reward,
            "steps": steps,
            "epsilon": self.epsilon,
            "avg_loss": np.mean(losses) if losses else 0,
            "q_mean": np.mean([np.mean(q) for q in self.q_values_history[-10:]]) if self.q_values_history else 0,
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
            "q_network": self.q_network.state_dict(),
            "target_network": self.target_network.state_dict(),
            "optimizer": self.optimizer.state_dict(),
            "config": self.config,
            "episode_count": self.episode_count,
            "epsilon": self.epsilon
        }, filepath)
        
        logger.info(f"DQN model saved to {filepath}")
    
    def load_model(self, filepath: str):
        """加载模型"""
        checkpoint = torch.load(filepath, map_location=self.device)
        
        self.q_network.load_state_dict(checkpoint["q_network"])
        self.target_network.load_state_dict(checkpoint["target_network"])
        self.optimizer.load_state_dict(checkpoint["optimizer"])
        self.episode_count = checkpoint.get("episode_count", 0)
        self.epsilon = checkpoint.get("epsilon", self.config.epsilon_end)
        
        logger.info(f"DQN model loaded from {filepath}")
    
    def get_training_stats(self) -> Dict[str, Any]:
        """获取训练统计信息"""
        return {
            "total_episodes": self.episode_count,
            "total_steps": self.steps_done,
            "epsilon": self.epsilon,
            "avg_episode_reward": np.mean(self.episode_rewards[-100:]) if self.episode_rewards else 0,
            "avg_loss": np.mean(self.training_losses[-100:]) if self.training_losses else 0,
            "memory_size": len(self.memory),
            "device": str(self.device)
        }
    
    def reset_training_stats(self):
        """重置训练统计"""
        self.training_losses.clear()
        self.episode_rewards.clear()
        self.q_values_history.clear()
        self.episode_count = 0
        self.steps_done = 0
        self.epsilon = self.config.epsilon_start