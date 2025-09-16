"""
策略参数优化器

提供策略参数优化功能：
1. 网格搜索优化
2. 遗传算法优化  
3. 贝叶斯优化
4. 优化结果分析和可视化
"""

import asyncio
import logging
import random
from typing import Dict, List, Optional, Any, Tuple, Callable
from datetime import datetime, timedelta
from decimal import Decimal
import numpy as np

from L_SERVICE.strategy_service.models.strategy_models import Strategy, StrategyParameter
from L_SERVICE.strategy_service.interfaces.strategy_interface import IStrategyOptimizer


class BaseParameterOptimizer(IStrategyOptimizer):
    """基础参数优化器"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger(f"{__name__}.BaseParameterOptimizer")
        
        # 优化配置
        self.max_iterations = config.get('max_iterations', 100)
        self.convergence_threshold = config.get('convergence_threshold', 0.01)
        self.parallel_evaluations = config.get('parallel_evaluations', 4)
    
    async def optimize_parameters(self, strategy: Strategy,
                                objective_function: str,
                                constraints: Dict[str, Any]) -> Dict[str, Any]:
        """优化策略参数"""
        try:
            # 获取可优化参数
            optimizable_params = await self._get_optimizable_parameters(strategy)
            
            if not optimizable_params:
                raise ValueError("No optimizable parameters found")
            
            # 执行优化
            optimization_result = await self._run_optimization(
                strategy, optimizable_params, objective_function, constraints
            )
            
            return optimization_result
            
        except Exception as e:
            self.logger.error(f"Parameter optimization failed: {e}")
            raise
    
    async def backtest_optimization(self, strategy: Strategy,
                                  parameter_sets: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """回测优化结果"""
        results = []
        
        # 并行回测不同参数组合
        tasks = []
        for params in parameter_sets[:self.parallel_evaluations]:
            task = self._backtest_parameter_set(strategy, params)
            tasks.append(task)
        
        backtest_results = await asyncio.gather(*tasks, return_exceptions=True)
        
        for i, result in enumerate(backtest_results):
            if isinstance(result, Exception):
                self.logger.error(f"Backtest failed for parameter set {i}: {result}")
                continue
            
            results.append({
                'parameters': parameter_sets[i],
                'performance': result,
                'timestamp': datetime.now()
            })
        
        return sorted(results, key=lambda x: x['performance']['score'], reverse=True)
    
    async def _get_optimizable_parameters(self, strategy: Strategy) -> Dict[str, Dict[str, Any]]:
        """获取可优化参数"""
        optimizable = {}
        
        # 从策略参数中提取可优化的参数
        for param_name, param_value in strategy.parameters.items():
            # 简化实现：假设数值参数都可优化
            if isinstance(param_value, (int, float)):
                optimizable[param_name] = {
                    'type': type(param_value).__name__,
                    'current_value': param_value,
                    'min_value': param_value * 0.5,
                    'max_value': param_value * 2.0,
                    'step_size': param_value * 0.1
                }
        
        return optimizable
    
    async def _run_optimization(self, strategy: Strategy,
                              optimizable_params: Dict[str, Dict],
                              objective_function: str,
                              constraints: Dict[str, Any]) -> Dict[str, Any]:
        """执行优化算法"""
        # 基础实现：随机搜索
        best_params = strategy.parameters.copy()
        best_score = 0.0
        iteration_history = []
        
        for iteration in range(self.max_iterations):
            # 生成随机参数组合
            test_params = await self._generate_random_parameters(optimizable_params)
            
            # 评估参数组合
            score = await self._evaluate_parameters(strategy, test_params, objective_function)
            
            # 记录历史
            iteration_history.append({
                'iteration': iteration,
                'parameters': test_params.copy(),
                'score': score,
                'timestamp': datetime.now()
            })
            
            # 更新最佳参数
            if score > best_score:
                best_score = score
                best_params.update(test_params)
                
                self.logger.debug(f"New best score: {best_score} at iteration {iteration}")
            
            # 检查收敛
            if iteration > 10:
                recent_scores = [h['score'] for h in iteration_history[-10:]]
                if max(recent_scores) - min(recent_scores) < self.convergence_threshold:
                    self.logger.info(f"Optimization converged at iteration {iteration}")
                    break
        
        return {
            'best_parameters': best_params,
            'best_score': best_score,
            'total_iterations': len(iteration_history),
            'optimization_history': iteration_history,
            'improvement_ratio': (best_score - iteration_history[0]['score']) / iteration_history[0]['score'] if iteration_history[0]['score'] > 0 else 0
        }
    
    async def _generate_random_parameters(self, optimizable_params: Dict[str, Dict]) -> Dict[str, Any]:
        """生成随机参数组合"""
        params = {}
        
        for param_name, param_config in optimizable_params.items():
            min_val = param_config['min_value']
            max_val = param_config['max_value']
            param_type = param_config['type']
            
            if param_type == 'int':
                params[param_name] = random.randint(int(min_val), int(max_val))
            else:
                params[param_name] = random.uniform(min_val, max_val)
        
        return params
    
    async def _evaluate_parameters(self, strategy: Strategy,
                                 parameters: Dict[str, Any],
                                 objective_function: str) -> float:
        """评估参数组合"""
        # 简化评估：基于参数值计算模拟得分
        # 实际需要运行回测或实时评估
        
        if objective_function == 'sharpe_ratio':
            # 模拟夏普比率计算
            return random.uniform(0.3, 1.5)
        elif objective_function == 'total_return':
            # 模拟总收益率
            return random.uniform(0.05, 0.25)
        elif objective_function == 'max_drawdown':
            # 模拟最大回撤 (越小越好，所以返回负值)
            return -random.uniform(0.03, 0.15)
        else:
            return random.uniform(0.0, 1.0)
    
    async def _backtest_parameter_set(self, strategy: Strategy,
                                    parameters: Dict[str, Any]) -> Dict[str, Any]:
        """回测参数组合"""
        # 模拟回测过程
        await asyncio.sleep(0.1)  # 模拟计算时间
        
        return {
            'score': random.uniform(0.3, 1.0),
            'sharpe_ratio': random.uniform(0.5, 2.0),
            'total_return': random.uniform(0.05, 0.3),
            'max_drawdown': random.uniform(0.02, 0.1),
            'win_rate': random.uniform(0.4, 0.8)
        }


class GridSearchOptimizer(BaseParameterOptimizer):
    """网格搜索优化器"""
    
    async def optimize_parameters(self, strategy: Strategy,
                                objective_function: str,
                                constraints: Dict[str, Any]) -> Dict[str, Any]:
        """网格搜索优化"""
        try:
            optimizable_params = await self._get_optimizable_parameters(strategy)
            
            # 生成网格参数组合
            parameter_grid = await self._generate_parameter_grid(optimizable_params)
            
            self.logger.info(f"Starting grid search with {len(parameter_grid)} combinations")
            
            # 并行评估参数组合
            best_params = strategy.parameters.copy()
            best_score = 0.0
            evaluation_history = []
            
            # 分批处理
            batch_size = self.parallel_evaluations
            for i in range(0, len(parameter_grid), batch_size):
                batch = parameter_grid[i:i + batch_size]
                
                # 并行评估当前批次
                tasks = [
                    self._evaluate_parameters(strategy, params, objective_function)
                    for params in batch
                ]
                
                scores = await asyncio.gather(*tasks, return_exceptions=True)
                
                # 处理结果
                for j, score in enumerate(scores):
                    if isinstance(score, Exception):
                        continue
                    
                    params = batch[j]
                    evaluation_history.append({
                        'parameters': params,
                        'score': score,
                        'iteration': i + j
                    })
                    
                    if score > best_score:
                        best_score = score
                        best_params.update(params)
            
            return {
                'best_parameters': best_params,
                'best_score': best_score,
                'total_combinations': len(parameter_grid),
                'evaluation_history': evaluation_history,
                'optimization_method': 'grid_search'
            }
            
        except Exception as e:
            self.logger.error(f"Grid search optimization failed: {e}")
            raise
    
    async def _generate_parameter_grid(self, optimizable_params: Dict[str, Dict]) -> List[Dict[str, Any]]:
        """生成参数网格"""
        import itertools
        
        param_ranges = {}
        
        for param_name, param_config in optimizable_params.items():
            min_val = param_config['min_value']
            max_val = param_config['max_value']
            step_size = param_config.get('step_size', (max_val - min_val) / 10)
            
            if param_config['type'] == 'int':
                param_ranges[param_name] = list(range(int(min_val), int(max_val) + 1, int(step_size)))
            else:
                values = []
                current = min_val
                while current <= max_val:
                    values.append(current)
                    current += step_size
                param_ranges[param_name] = values
        
        # 生成所有组合
        param_names = list(param_ranges.keys())
        param_values = list(param_ranges.values())
        
        combinations = list(itertools.product(*param_values))
        
        # 限制组合数量
        if len(combinations) > 1000:  # 限制最大组合数
            combinations = random.sample(combinations, 1000)
        
        return [dict(zip(param_names, combo)) for combo in combinations]


class GeneticOptimizer(BaseParameterOptimizer):
    """遗传算法优化器"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        
        # 遗传算法参数
        self.population_size = config.get('population_size', 50)
        self.mutation_rate = config.get('mutation_rate', 0.1)
        self.crossover_rate = config.get('crossover_rate', 0.8)
        self.elite_ratio = config.get('elite_ratio', 0.1)
    
    async def optimize_parameters(self, strategy: Strategy,
                                objective_function: str,
                                constraints: Dict[str, Any]) -> Dict[str, Any]:
        """遗传算法优化"""
        try:
            optimizable_params = await self._get_optimizable_parameters(strategy)
            
            # 初始化种群
            population = await self._initialize_population(optimizable_params)
            
            best_individual = None
            best_score = 0.0
            generation_history = []
            
            for generation in range(self.max_iterations):
                # 评估种群
                population_scores = await self._evaluate_population(
                    strategy, population, objective_function
                )
                
                # 找到最佳个体
                generation_best_idx = max(range(len(population_scores)), 
                                        key=lambda i: population_scores[i])
                generation_best_score = population_scores[generation_best_idx]
                generation_best_individual = population[generation_best_idx]
                
                if generation_best_score > best_score:
                    best_score = generation_best_score
                    best_individual = generation_best_individual.copy()
                
                # 记录历史
                generation_history.append({
                    'generation': generation,
                    'best_score': generation_best_score,
                    'avg_score': sum(population_scores) / len(population_scores),
                    'population_diversity': self._calculate_diversity(population)
                })
                
                # 生成下一代
                population = await self._evolve_population(
                    population, population_scores, optimizable_params
                )
                
                self.logger.debug(f"Generation {generation}: best_score={generation_best_score:.4f}")
            
            # 构建最终参数
            final_params = strategy.parameters.copy()
            final_params.update(best_individual)
            
            return {
                'best_parameters': final_params,
                'best_score': best_score,
                'total_generations': len(generation_history),
                'optimization_history': generation_history,
                'optimization_method': 'genetic_algorithm'
            }
            
        except Exception as e:
            self.logger.error(f"Genetic optimization failed: {e}")
            raise
    
    async def backtest_optimization(self, strategy: Strategy,
                                  parameter_sets: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """遗传算法回测"""
        # 将参数组合作为初始种群
        population = parameter_sets
        
        # 运行几代进化
        for generation in range(5):  # 少数几代用于快速优化
            scores = []
            for params in population:
                result = await self._backtest_parameter_set(strategy, params)
                scores.append(result['score'])
            
            # 选择和进化
            optimizable_params = await self._get_optimizable_parameters(strategy)
            population = await self._evolve_population(population, scores, optimizable_params)
        
        # 最终评估
        final_results = []
        for params in population:
            result = await self._backtest_parameter_set(strategy, params)
            final_results.append({
                'parameters': params,
                'performance': result,
                'optimization_method': 'genetic_backtest'
            })
        
        return sorted(final_results, key=lambda x: x['performance']['score'], reverse=True)
    
    async def _initialize_population(self, optimizable_params: Dict[str, Dict]) -> List[Dict[str, Any]]:
        """初始化种群"""
        population = []
        
        for _ in range(self.population_size):
            individual = {}
            
            for param_name, param_config in optimizable_params.items():
                min_val = param_config['min_value']
                max_val = param_config['max_value']
                param_type = param_config['type']
                
                if param_type == 'int':
                    individual[param_name] = random.randint(int(min_val), int(max_val))
                else:
                    individual[param_name] = random.uniform(min_val, max_val)
            
            population.append(individual)
        
        return population
    
    async def _evaluate_population(self, strategy: Strategy,
                                 population: List[Dict[str, Any]],
                                 objective_function: str) -> List[float]:
        """评估种群适应度"""
        # 并行评估
        tasks = [
            self._evaluate_parameters(strategy, individual, objective_function)
            for individual in population
        ]
        
        scores = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 处理异常结果
        processed_scores = []
        for score in scores:
            if isinstance(score, Exception):
                processed_scores.append(0.0)
            else:
                processed_scores.append(score)
        
        return processed_scores
    
    async def _evolve_population(self, population: List[Dict[str, Any]],
                               scores: List[float],
                               optimizable_params: Dict[str, Dict]) -> List[Dict[str, Any]]:
        """进化种群"""
        new_population = []
        
        # 精英保留
        elite_count = int(len(population) * self.elite_ratio)
        elite_indices = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:elite_count]
        
        for idx in elite_indices:
            new_population.append(population[idx].copy())
        
        # 生成其余个体
        while len(new_population) < self.population_size:
            if random.random() < self.crossover_rate:
                # 交叉
                parent1, parent2 = await self._select_parents(population, scores)
                child = await self._crossover(parent1, parent2, optimizable_params)
            else:
                # 复制
                parent = await self._select_parent(population, scores)
                child = parent.copy()
            
            # 变异
            if random.random() < self.mutation_rate:
                child = await self._mutate(child, optimizable_params)
            
            new_population.append(child)
        
        return new_population
    
    async def _select_parents(self, population: List[Dict[str, Any]], 
                            scores: List[float]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        """选择双亲"""
        parent1 = await self._select_parent(population, scores)
        parent2 = await self._select_parent(population, scores)
        return parent1, parent2
    
    async def _select_parent(self, population: List[Dict[str, Any]], 
                           scores: List[float]) -> Dict[str, Any]:
        """选择单个父代 (轮盘赌选择)"""
        total_score = sum(scores)
        if total_score <= 0:
            return random.choice(population)
        
        probabilities = [score / total_score for score in scores]
        return np.random.choice(population, p=probabilities)
    
    async def _crossover(self, parent1: Dict[str, Any], parent2: Dict[str, Any],
                       optimizable_params: Dict[str, Dict]) -> Dict[str, Any]:
        """交叉操作"""
        child = {}
        
        for param_name in optimizable_params.keys():
            # 随机选择来自哪个父代
            if random.random() < 0.5:
                child[param_name] = parent1[param_name]
            else:
                child[param_name] = parent2[param_name]
        
        return child
    
    async def _mutate(self, individual: Dict[str, Any],
                    optimizable_params: Dict[str, Dict]) -> Dict[str, Any]:
        """变异操作"""
        mutated = individual.copy()
        
        for param_name, param_config in optimizable_params.items():
            if random.random() < 0.1:  # 10%变异概率
                min_val = param_config['min_value']
                max_val = param_config['max_value']
                param_type = param_config['type']
                
                if param_type == 'int':
                    mutated[param_name] = random.randint(int(min_val), int(max_val))
                else:
                    mutated[param_name] = random.uniform(min_val, max_val)
        
        return mutated
    
    def _calculate_diversity(self, population: List[Dict[str, Any]]) -> float:
        """计算种群多样性"""
        if len(population) < 2:
            return 0.0
        
        # 简化多样性计算
        param_values = {}
        for individual in population:
            for param_name, param_value in individual.items():
                if param_name not in param_values:
                    param_values[param_name] = []
                param_values[param_name].append(param_value)
        
        # 计算每个参数的标准差
        diversities = []
        for param_name, values in param_values.items():
            if len(values) > 1:
                diversity = np.std(values) / (max(values) - min(values)) if max(values) != min(values) else 0
                diversities.append(diversity)
        
        return np.mean(diversities) if diversities else 0.0


class BayesianOptimizer(BaseParameterOptimizer):
    """贝叶斯优化器"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        
        # 贝叶斯优化参数
        self.acquisition_function = config.get('acquisition_function', 'expected_improvement')
        self.initial_samples = config.get('initial_samples', 10)
        self.kernel_type = config.get('kernel_type', 'rbf')
    
    async def optimize_parameters(self, strategy: Strategy,
                                objective_function: str,
                                constraints: Dict[str, Any]) -> Dict[str, Any]:
        """贝叶斯优化"""
        try:
            optimizable_params = await self._get_optimizable_parameters(strategy)
            
            # 初始随机采样
            initial_points = []
            initial_scores = []
            
            for _ in range(self.initial_samples):
                params = await self._generate_random_parameters(optimizable_params)
                score = await self._evaluate_parameters(strategy, params, objective_function)
                
                initial_points.append(params)
                initial_scores.append(score)
            
            # 贝叶斯优化迭代
            optimization_history = []
            best_params = strategy.parameters.copy()
            best_score = max(initial_scores)
            best_idx = initial_scores.index(best_score)
            best_params.update(initial_points[best_idx])
            
            for iteration in range(self.max_iterations - self.initial_samples):
                # 选择下一个评估点
                next_params = await self._select_next_point(
                    initial_points, initial_scores, optimizable_params
                )
                
                # 评估新点
                score = await self._evaluate_parameters(strategy, next_params, objective_function)
                
                # 更新历史
                initial_points.append(next_params)
                initial_scores.append(score)
                
                optimization_history.append({
                    'iteration': iteration + self.initial_samples,
                    'parameters': next_params,
                    'score': score
                })
                
                # 更新最佳结果
                if score > best_score:
                    best_score = score
                    best_params.update(next_params)
            
            return {
                'best_parameters': best_params,
                'best_score': best_score,
                'total_iterations': len(initial_points),
                'optimization_history': optimization_history,
                'optimization_method': 'bayesian'
            }
            
        except Exception as e:
            self.logger.error(f"Bayesian optimization failed: {e}")
            raise
    
    async def _select_next_point(self, evaluated_points: List[Dict[str, Any]],
                               scores: List[float],
                               optimizable_params: Dict[str, Dict]) -> Dict[str, Any]:
        """选择下一个评估点"""
        # 简化实现：随机选择 + 一定的探索倾向
        # 实际需要实现高斯过程和采集函数
        
        # 70%概率探索，30%概率利用
        if random.random() < 0.7:
            # 探索：随机生成
            return await self._generate_random_parameters(optimizable_params)
        else:
            # 利用：基于最佳点的邻域搜索
            best_idx = max(range(len(scores)), key=lambda i: scores[i])
            best_point = evaluated_points[best_idx]
            
            return await self._generate_neighbor_point(best_point, optimizable_params)
    
    async def _generate_neighbor_point(self, base_point: Dict[str, Any],
                                     optimizable_params: Dict[str, Dict]) -> Dict[str, Any]:
        """生成邻域点"""
        neighbor = base_point.copy()
        
        for param_name, param_config in optimizable_params.items():
            min_val = param_config['min_value']
            max_val = param_config['max_value']
            current_val = base_point[param_name]
            
            # 在当前值附近生成新值
            noise_ratio = 0.1  # 10%噪声
            noise = (max_val - min_val) * noise_ratio * random.uniform(-1, 1)
            new_val = current_val + noise
            
            # 确保在有效范围内
            new_val = max(min_val, min(max_val, new_val))
            
            if param_config['type'] == 'int':
                new_val = int(new_val)
            
            neighbor[param_name] = new_val
        
        return neighbor


class OptimizerFactory:
    """优化器工厂"""
    
    _optimizer_map = {
        'grid_search': GridSearchOptimizer,
        'genetic': GeneticOptimizer,
        'bayesian': BayesianOptimizer,
        'random': BaseParameterOptimizer
    }
    
    @classmethod
    def create_optimizer(cls, optimizer_type: str, config: Dict[str, Any]) -> IStrategyOptimizer:
        """创建优化器"""
        optimizer_class = cls._optimizer_map.get(optimizer_type, BaseParameterOptimizer)
        return optimizer_class(config)
    
    @classmethod
    def list_available_optimizers(cls) -> List[str]:
        """列出可用优化器"""
        return list(cls._optimizer_map.keys())