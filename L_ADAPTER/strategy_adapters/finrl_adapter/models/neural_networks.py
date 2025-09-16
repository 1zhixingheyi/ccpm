"""
File Version: v1.0
Created Date: 2025-08-29
Last Modified: 2025-08-29
Author: Claude-05 (Adapter Layer专用开发者)
Purpose: FinRL神经网络模型实现
Dependencies: torch, numpy
Status: Production Ready

Description:
    强化学习中使用的神经网络模型集合，包括DQN、PPO、A3C、DDPG等算法
    所需的网络架构。支持离散和连续动作空间，具备完整的前向传播和训练能力。

Change History:
- v1.0 (2025-08-29): 初始版本，实现完整神经网络模型集合
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from typing import Tuple, Optional, Dict, Any
import logging

logger = logging.getLogger(__name__)


class DQNNetwork(nn.Module):
    """Deep Q-Network 神经网络"""
    
    def __init__(self, state_dim: int, action_dim: int, hidden_dim: int = 256):
        super(DQNNetwork, self).__init__()
        
        self.network = nn.Sequential(
            nn.Linear(state_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.1),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.1),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Linear(hidden_dim // 2, action_dim)
        )
        
        # 权重初始化
        self.apply(self._init_weights)
    
    def _init_weights(self, module):
        """Xavier初始化"""
        if isinstance(module, nn.Linear):
            nn.init.xavier_uniform_(module.weight)
            nn.init.constant_(module.bias, 0)
    
    def forward(self, state: torch.Tensor) -> torch.Tensor:
        """前向传播"""
        return self.network(state)


class DuelingDQNNetwork(nn.Module):
    """Dueling DQN 神经网络"""
    
    def __init__(self, state_dim: int, action_dim: int, hidden_dim: int = 256):
        super(DuelingDQNNetwork, self).__init__()
        
        # 公共特征层
        self.feature_layer = nn.Sequential(
            nn.Linear(state_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.1),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.1)
        )
        
        # 价值函数流
        self.value_stream = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Linear(hidden_dim // 2, 1)
        )
        
        # 优势函数流
        self.advantage_stream = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Linear(hidden_dim // 2, action_dim)
        )
        
        self.apply(self._init_weights)
    
    def _init_weights(self, module):
        """Xavier初始化"""
        if isinstance(module, nn.Linear):
            nn.init.xavier_uniform_(module.weight)
            nn.init.constant_(module.bias, 0)
    
    def forward(self, state: torch.Tensor) -> torch.Tensor:
        """前向传播 - Dueling架构"""
        features = self.feature_layer(state)
        
        value = self.value_stream(features)
        advantage = self.advantage_stream(features)
        
        # Q(s,a) = V(s) + A(s,a) - mean(A(s,a))
        q_values = value + advantage - advantage.mean(dim=1, keepdim=True)
        
        return q_values


class ActorNetwork(nn.Module):
    """Actor网络 (策略网络)"""
    
    def __init__(self, state_dim: int, action_dim: int, hidden_dim: int = 256, 
                 action_bound: float = 1.0):
        super(ActorNetwork, self).__init__()
        
        self.action_bound = action_bound
        
        self.network = nn.Sequential(
            nn.Linear(state_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.1),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.1),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Linear(hidden_dim // 2, action_dim),
            nn.Tanh()  # 输出范围 [-1, 1]
        )
        
        self.apply(self._init_weights)
    
    def _init_weights(self, module):
        """Xavier初始化"""
        if isinstance(module, nn.Linear):
            nn.init.xavier_uniform_(module.weight)
            nn.init.constant_(module.bias, 0)
    
    def forward(self, state: torch.Tensor) -> torch.Tensor:
        """前向传播"""
        action = self.network(state)
        return action * self.action_bound


class CriticNetwork(nn.Module):
    """Critic网络 (价值网络)"""
    
    def __init__(self, state_dim: int, action_dim: int, hidden_dim: int = 256):
        super(CriticNetwork, self).__init__()
        
        # Q1网络
        self.q1_network = nn.Sequential(
            nn.Linear(state_dim + action_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.1),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.1),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Linear(hidden_dim // 2, 1)
        )
        
        # Q2网络 (TD3风格的双critic)
        self.q2_network = nn.Sequential(
            nn.Linear(state_dim + action_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.1),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.1),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Linear(hidden_dim // 2, 1)
        )
        
        self.apply(self._init_weights)
    
    def _init_weights(self, module):
        """Xavier初始化"""
        if isinstance(module, nn.Linear):
            nn.init.xavier_uniform_(module.weight)
            nn.init.constant_(module.bias, 0)
    
    def forward(self, state: torch.Tensor, action: torch.Tensor) -> torch.Tensor:
        """前向传播 - 返回Q1值"""
        state_action = torch.cat([state, action], dim=1)
        return self.q1_network(state_action)
    
    def forward_both(self, state: torch.Tensor, action: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        """前向传播 - 返回Q1和Q2值"""
        state_action = torch.cat([state, action], dim=1)
        return self.q1_network(state_action), self.q2_network(state_action)


class ActorCriticNetwork(nn.Module):
    """Actor-Critic网络 (用于A3C/PPO)"""
    
    def __init__(self, state_dim: int, action_dim: int, hidden_dim: int = 256, 
                 is_discrete: bool = True):
        super(ActorCriticNetwork, self).__init__()
        
        self.is_discrete = is_discrete
        self.action_dim = action_dim
        
        # 公共特征层
        self.feature_layer = nn.Sequential(
            nn.Linear(state_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.1),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU()
        )
        
        # 价值函数头
        self.value_head = nn.Sequential(
            nn.Dropout(0.1),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Linear(hidden_dim // 2, 1)
        )
        
        # 策略函数头
        if is_discrete:
            # 离散动作空间 - 输出动作概率
            self.policy_head = nn.Sequential(
                nn.Dropout(0.1),
                nn.Linear(hidden_dim, hidden_dim // 2),
                nn.ReLU(),
                nn.Linear(hidden_dim // 2, action_dim)
            )
        else:
            # 连续动作空间 - 输出均值和标准差
            self.policy_mean_head = nn.Sequential(
                nn.Dropout(0.1),
                nn.Linear(hidden_dim, hidden_dim // 2),
                nn.ReLU(),
                nn.Linear(hidden_dim // 2, action_dim),
                nn.Tanh()
            )
            
            self.policy_std_head = nn.Sequential(
                nn.Dropout(0.1),
                nn.Linear(hidden_dim, hidden_dim // 2),
                nn.ReLU(),
                nn.Linear(hidden_dim // 2, action_dim),
                nn.Softplus()
            )
        
        self.apply(self._init_weights)
    
    def _init_weights(self, module):
        """Xavier初始化"""
        if isinstance(module, nn.Linear):
            nn.init.xavier_uniform_(module.weight)
            nn.init.constant_(module.bias, 0)
    
    def forward(self, state: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        """前向传播"""
        features = self.feature_layer(state)
        
        # 价值函数
        value = self.value_head(features)
        
        # 策略函数
        if self.is_discrete:
            # 离散动作 - 返回logits
            policy_logits = self.policy_head(features)
            return policy_logits, value
        else:
            # 连续动作 - 返回均值和标准差
            policy_mean = self.policy_mean_head(features)
            policy_std = self.policy_std_head(features) + 1e-6  # 避免标准差为0
            return (policy_mean, policy_std), value
    
    def get_action_and_value(self, state: torch.Tensor, action: Optional[torch.Tensor] = None):
        """获取动作和价值 (用于PPO训练)"""
        features = self.feature_layer(state)
        value = self.value_head(features)
        
        if self.is_discrete:
            # 离散动作空间
            logits = self.policy_head(features)
            probs = F.softmax(logits, dim=-1)
            dist = torch.distributions.Categorical(probs)
            
            if action is None:
                action = dist.sample()
            
            return action, dist.log_prob(action), dist.entropy(), value
        else:
            # 连续动作空间
            mean = self.policy_mean_head(features)
            std = self.policy_std_head(features) + 1e-6
            dist = torch.distributions.Normal(mean, std)
            
            if action is None:
                action = dist.sample()
            
            return action, dist.log_prob(action).sum(-1), dist.entropy().sum(-1), value


class CNNFeatureExtractor(nn.Module):
    """CNN特征提取器 (用于图像状态)"""
    
    def __init__(self, input_channels: int, feature_dim: int = 512):
        super(CNNFeatureExtractor, self).__init__()
        
        self.conv_layers = nn.Sequential(
            # 第一层卷积
            nn.Conv2d(input_channels, 32, kernel_size=8, stride=4),
            nn.ReLU(),
            
            # 第二层卷积
            nn.Conv2d(32, 64, kernel_size=4, stride=2),
            nn.ReLU(),
            
            # 第三层卷积
            nn.Conv2d(64, 64, kernel_size=3, stride=1),
            nn.ReLU(),
            
            # 全局平均池化
            nn.AdaptiveAvgPool2d((7, 7))
        )
        
        # 计算展平后的维度
        self.feature_size = 64 * 7 * 7
        
        # 全连接层
        self.fc = nn.Sequential(
            nn.Linear(self.feature_size, feature_dim),
            nn.ReLU(),
            nn.Dropout(0.1)
        )
        
        self.apply(self._init_weights)
    
    def _init_weights(self, module):
        """权重初始化"""
        if isinstance(module, nn.Conv2d):
            nn.init.kaiming_normal_(module.weight, mode='fan_out', nonlinearity='relu')
            nn.init.constant_(module.bias, 0)
        elif isinstance(module, nn.Linear):
            nn.init.xavier_uniform_(module.weight)
            nn.init.constant_(module.bias, 0)
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """前向传播"""
        x = self.conv_layers(x)
        x = x.view(x.size(0), -1)  # 展平
        x = self.fc(x)
        return x


class LSTMFeatureExtractor(nn.Module):
    """LSTM特征提取器 (用于时序数据)"""
    
    def __init__(self, input_dim: int, hidden_dim: int = 256, num_layers: int = 2,
                 feature_dim: int = 512):
        super(LSTMFeatureExtractor, self).__init__()
        
        self.hidden_dim = hidden_dim
        self.num_layers = num_layers
        
        self.lstm = nn.LSTM(
            input_size=input_dim,
            hidden_size=hidden_dim,
            num_layers=num_layers,
            batch_first=True,
            dropout=0.1 if num_layers > 1 else 0
        )
        
        self.fc = nn.Sequential(
            nn.Linear(hidden_dim, feature_dim),
            nn.ReLU(),
            nn.Dropout(0.1)
        )
        
        self.apply(self._init_weights)
    
    def _init_weights(self, module):
        """权重初始化"""
        if isinstance(module, nn.LSTM):
            for name, param in module.named_parameters():
                if 'weight' in name:
                    nn.init.xavier_uniform_(param)
                elif 'bias' in name:
                    nn.init.constant_(param, 0)
        elif isinstance(module, nn.Linear):
            nn.init.xavier_uniform_(module.weight)
            nn.init.constant_(module.bias, 0)
    
    def forward(self, x: torch.Tensor, hidden: Optional[Tuple[torch.Tensor, torch.Tensor]] = None) -> Tuple[torch.Tensor, Tuple[torch.Tensor, torch.Tensor]]:
        """前向传播"""
        # x shape: (batch_size, seq_len, input_dim)
        lstm_out, hidden = self.lstm(x, hidden)
        
        # 取最后一个时间步的输出
        last_output = lstm_out[:, -1, :]  # (batch_size, hidden_dim)
        
        # 通过全连接层
        features = self.fc(last_output)
        
        return features, hidden
    
    def init_hidden(self, batch_size: int, device: torch.device) -> Tuple[torch.Tensor, torch.Tensor]:
        """初始化隐藏状态"""
        h0 = torch.zeros(self.num_layers, batch_size, self.hidden_dim).to(device)
        c0 = torch.zeros(self.num_layers, batch_size, self.hidden_dim).to(device)
        return h0, c0


class NoiseNetwork(nn.Module):
    """噪声网络层 (用于NoisyNet)"""
    
    def __init__(self, input_dim: int, output_dim: int, std_init: float = 0.5):
        super(NoiseNetwork, self).__init__()
        
        self.input_dim = input_dim
        self.output_dim = output_dim
        self.std_init = std_init
        
        # 权重参数
        self.weight_mu = nn.Parameter(torch.empty(output_dim, input_dim))
        self.weight_sigma = nn.Parameter(torch.empty(output_dim, input_dim))
        self.register_buffer('weight_epsilon', torch.empty(output_dim, input_dim))
        
        # 偏置参数
        self.bias_mu = nn.Parameter(torch.empty(output_dim))
        self.bias_sigma = nn.Parameter(torch.empty(output_dim))
        self.register_buffer('bias_epsilon', torch.empty(output_dim))
        
        self.reset_parameters()
        self.reset_noise()
    
    def reset_parameters(self):
        """重置参数"""
        mu_range = 1 / np.sqrt(self.input_dim)
        self.weight_mu.data.uniform_(-mu_range, mu_range)
        self.weight_sigma.data.fill_(self.std_init / np.sqrt(self.input_dim))
        
        self.bias_mu.data.uniform_(-mu_range, mu_range)
        self.bias_sigma.data.fill_(self.std_init / np.sqrt(self.output_dim))
    
    def reset_noise(self):
        """重置噪声"""
        epsilon_in = self._scale_noise(self.input_dim)
        epsilon_out = self._scale_noise(self.output_dim)
        
        self.weight_epsilon.copy_(epsilon_out.ger(epsilon_in))
        self.bias_epsilon.copy_(epsilon_out)
    
    def _scale_noise(self, size: int) -> torch.Tensor:
        """缩放噪声"""
        x = torch.randn(size)
        return x.sign().mul_(x.abs().sqrt_())
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """前向传播"""
        if self.training:
            weight = self.weight_mu + self.weight_sigma * self.weight_epsilon
            bias = self.bias_mu + self.bias_sigma * self.bias_epsilon
        else:
            weight = self.weight_mu
            bias = self.bias_mu
        
        return F.linear(x, weight, bias)


def create_network(network_type: str, **kwargs) -> nn.Module:
    """网络工厂函数"""
    network_registry = {
        'dqn': DQNNetwork,
        'dueling_dqn': DuelingDQNNetwork,
        'actor': ActorNetwork,
        'critic': CriticNetwork,
        'actor_critic': ActorCriticNetwork,
        'cnn_extractor': CNNFeatureExtractor,
        'lstm_extractor': LSTMFeatureExtractor,
        'noise_layer': NoiseNetwork
    }
    
    if network_type not in network_registry:
        raise ValueError(f"Unknown network type: {network_type}")
    
    return network_registry[network_type](**kwargs)


# 网络诊断工具
def analyze_network(network: nn.Module, input_shape: Tuple[int, ...]) -> Dict[str, Any]:
    """分析网络结构和参数"""
    device = next(network.parameters()).device
    dummy_input = torch.randn(1, *input_shape).to(device)
    
    # 计算参数数量
    total_params = sum(p.numel() for p in network.parameters())
    trainable_params = sum(p.numel() for p in network.parameters() if p.requires_grad)
    
    # 计算网络输出形状
    with torch.no_grad():
        output = network(dummy_input)
        if isinstance(output, tuple):
            output_shapes = [o.shape for o in output]
        else:
            output_shapes = output.shape
    
    # 估计内存使用
    param_memory = sum(p.numel() * p.element_size() for p in network.parameters())
    buffer_memory = sum(b.numel() * b.element_size() for b in network.buffers())
    
    return {
        "total_parameters": total_params,
        "trainable_parameters": trainable_params,
        "output_shapes": output_shapes,
        "parameter_memory_mb": param_memory / (1024 * 1024),
        "buffer_memory_mb": buffer_memory / (1024 * 1024),
        "device": str(device)
    }