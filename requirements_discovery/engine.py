#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Requirements Discovery Engine - 简化独立版本

提供需求提取的核心功能，完全自包含不依赖外部模块。
"""

import asyncio
import re
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class RequirementEngine:
    """简化的需求提取引擎"""

    def __init__(self, config: Dict[str, Any] = None):
        """
        初始化需求提取引擎

        Args:
            config: 配置字典
                - concurrent_limit: 并发限制 (默认: 5)
                - enable_nlp: 是否启用NLP处理 (默认: True)
                - min_confidence: 最小置信度 (默认: 0.5)
        """
        self.config = config or {}
        self.concurrent_limit = self.config.get('concurrent_limit', 5)
        self.enable_nlp = self.config.get('enable_nlp', True)
        self.min_confidence = self.config.get('min_confidence', 0.5)

        # 需求识别模式
        self.patterns = {
            'todo': r'(?i)todo\s*:?\s*(.+?)(?:\n|$)',
            'fixme': r'(?i)fixme\s*:?\s*(.+?)(?:\n|$)',
            'bug': r'(?i)bug\s*:?\s*(.+?)(?:\n|$)',
            'requirement': r'(?i)(?:需求|要求|应该|必须)\s*:?\s*(.+?)(?:\n|$)',
            'feature': r'(?i)(?:功能|特性|feature)\s*:?\s*(.+?)(?:\n|$)',
        }

    async def extract_from_files(self, file_paths: List[str], callback=None) -> 'ExtractionResult':
        """
        从文件列表提取需求

        Args:
            file_paths: 文件路径列表
            callback: 进度回调函数

        Returns:
            ExtractionResult: 提取结果
        """
        from . import RequirementData, ExtractionResult

        requirements = []
        successful = 0
        failed = 0
        start_time = datetime.now()

        for file_path in file_paths:
            try:
                if callback:
                    callback(f"处理文件: {file_path}")

                file_requirements = await self._extract_from_file(file_path)
                requirements.extend(file_requirements)
                successful += 1

            except Exception as e:
                logger.error(f"处理文件 {file_path} 时出错: {e}")
                failed += 1

        processing_time = (datetime.now() - start_time).total_seconds()

        return ExtractionResult(
            requirements=requirements,
            total_files=len(file_paths),
            successful=successful,
            failed=failed,
            processing_time=processing_time
        )

    async def extract_from_directory(self, directory_path: str, file_patterns: List[str] = None, callback=None) -> 'ExtractionResult':
        """
        从目录提取需求

        Args:
            directory_path: 目录路径
            file_patterns: 文件模式过滤
            callback: 进度回调函数

        Returns:
            ExtractionResult: 提取结果
        """
        directory = Path(directory_path)
        if not directory.exists():
            raise FileNotFoundError(f"目录不存在: {directory_path}")

        files = []
        patterns = file_patterns or ['*.py', '*.md', '*.txt', '*.js', '*.ts']

        for pattern in patterns:
            files.extend(directory.rglob(pattern))

        file_paths = [str(f) for f in files if f.is_file()]
        return await self.extract_from_files(file_paths, callback)

    async def _extract_from_file(self, file_path: str) -> List['RequirementData']:
        """从单个文件提取需求"""
        from . import RequirementData

        requirements = []
        file_path = Path(file_path)

        if not file_path.exists():
            return requirements

        try:
            content = file_path.read_text(encoding='utf-8')
        except UnicodeDecodeError:
            try:
                content = file_path.read_text(encoding='gbk')
            except:
                logger.warning(f"无法读取文件 {file_path}")
                return requirements

        # 使用模式匹配提取需求
        for pattern_type, pattern in self.patterns.items():
            matches = re.findall(pattern, content, re.MULTILINE)
            for match in matches:
                if isinstance(match, tuple):
                    match = match[0] if match else ""

                if len(match.strip()) < 3:  # 过滤太短的匹配
                    continue

                requirement = RequirementData(
                    title=self._generate_title(match, pattern_type),
                    description=match.strip(),
                    source=pattern_type,
                    source_file=str(file_path),
                    confidence=self._calculate_confidence(match, pattern_type),
                    priority=self._guess_priority(match),
                    category=self._guess_category(match),
                    status='discovered',
                    tags=[pattern_type, file_path.suffix[1:] if file_path.suffix else 'unknown']
                )

                if requirement.confidence >= self.min_confidence:
                    requirements.append(requirement)

        return requirements

    def _generate_title(self, text: str, pattern_type: str) -> str:
        """生成需求标题"""
        # 取前50个字符作为标题
        title = text.strip()[:50]
        if len(text) > 50:
            title += "..."

        # 添加类型前缀
        type_prefix = {
            'todo': 'TODO: ',
            'fixme': 'FIXME: ',
            'bug': 'BUG: ',
            'requirement': '需求: ',
            'feature': '功能: '
        }.get(pattern_type, '')

        if not title.startswith(type_prefix):
            title = type_prefix + title

        return title

    def _calculate_confidence(self, text: str, pattern_type: str) -> float:
        """计算置信度"""
        base_confidence = {
            'todo': 0.9,
            'fixme': 0.9,
            'bug': 0.8,
            'requirement': 0.95,
            'feature': 0.85
        }.get(pattern_type, 0.7)

        # 根据文本长度和内容调整置信度
        if len(text) < 10:
            base_confidence *= 0.7
        elif len(text) > 100:
            base_confidence *= 1.1

        # 包含关键词提升置信度
        keywords = ['实现', '添加', '修复', '优化', '支持', '功能', '需要']
        for keyword in keywords:
            if keyword in text:
                base_confidence *= 1.05

        return min(base_confidence, 1.0)

    def _guess_priority(self, text: str) -> str:
        """推测优先级"""
        text_lower = text.lower()

        if any(word in text_lower for word in ['紧急', 'urgent', '重要', 'critical', '严重']):
            return 'critical'
        elif any(word in text_lower for word in ['高', 'high', '优先']):
            return 'high'
        elif any(word in text_lower for word in ['低', 'low', '简单']):
            return 'low'
        else:
            return 'medium'

    def _guess_category(self, text: str) -> str:
        """推测需求类别"""
        text_lower = text.lower()

        if any(word in text_lower for word in ['性能', '优化', 'performance', '速度', '内存']):
            return 'performance'
        elif any(word in text_lower for word in ['安全', 'security', '权限', '认证', '加密']):
            return 'security'
        elif any(word in text_lower for word in ['界面', 'ui', 'ux', '用户体验', '交互']):
            return 'ui_ux'
        elif any(word in text_lower for word in ['测试', 'test', '验证', 'validate']):
            return 'testing'
        elif any(word in text_lower for word in ['集成', 'integration', '接口', 'api']):
            return 'integration'
        else:
            return 'functional'

    def get_statistics(self) -> Dict[str, Any]:
        """获取引擎统计信息"""
        return {
            "engine_version": "1.0.0",
            "supported_patterns": list(self.patterns.keys()),
            "config": self.config
        }