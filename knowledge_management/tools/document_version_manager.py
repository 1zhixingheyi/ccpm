#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
历史文档版本管理和有效性分析系统
Document Version Management and Validity Analysis System

针对多版本历史文档的智能管理、版本有效性分析和自动整理功能。
解决文档版本混乱、重复内容、过时信息等问题。

主要功能:
1. 文档版本识别 - 自动识别文档版本信息和创建时间
2. 内容相似度分析 - 检测重复和类似文档
3. 有效性评估 - 评估文档的时效性和准确性
4. 版本关系建模 - 构建文档演进关系图
5. 智能整理建议 - 提供文档合并、归档、删除建议
6. 知识图谱集成 - 将版本信息集成到知识管理系统
"""

import os
import re
import hashlib
import json
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional, Set, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from collections import defaultdict, Counter
import difflib
import yaml

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
import sys
sys.path.insert(0, str(project_root))

logger = logging.getLogger(__name__)

@dataclass
class DocumentVersion:
    """文档版本信息"""
    file_path: str
    version: Optional[str] = None
    created_date: Optional[datetime] = None
    modified_date: Optional[datetime] = None
    file_size: int = 0
    content_hash: str = ""
    title: str = ""
    author: Optional[str] = None
    content_length: int = 0
    content_type: str = ""  # markdown, yaml, json, txt
    version_indicators: List[str] = field(default_factory=list)
    semantic_concepts: List[str] = field(default_factory=list)
    
@dataclass
class DocumentSimilarity:
    """文档相似度信息"""
    doc1_path: str
    doc2_path: str
    content_similarity: float
    title_similarity: float
    structure_similarity: float
    concept_overlap: float
    overall_similarity: float
    similarity_type: str  # duplicate, similar, related, different

@dataclass
class ValidityAssessment:
    """文档有效性评估"""
    file_path: str
    validity_score: float  # 0.0-1.0
    freshness_score: float  # 时效性得分
    accuracy_score: float   # 准确性得分
    completeness_score: float  # 完整性得分
    relevance_score: float  # 相关性得分
    issues: List[str] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)
    action_suggestion: str = ""  # keep, archive, merge, delete

class DocumentVersionManager:
    """历史文档版本管理器"""
    
    def __init__(self, base_directory: str = None):
        """初始化文档版本管理器"""
        self.base_directory = Path(base_directory or project_root)
        self.documents = {}  # file_path -> DocumentVersion
        self.similarities = []  # List[DocumentSimilarity]
        self.validity_assessments = {}  # file_path -> ValidityAssessment
        
        # 版本识别模式
        self.version_patterns = [
            r'[vV](\d+\.?\d*\.?\d*)',           # v1.0, v2.1.3
            r'版本[:：]?\s*(\d+\.?\d*\.?\d*)',    # 版本: 1.0
            r'version[:：]?\s*(\d+\.?\d*\.?\d*)', # version: 1.0
            r'(\d{4}-\d{2}-\d{2})',            # 2024-01-01
            r'(\d{8})',                        # 20240101
            r'第(\d+)版',                       # 第2版
            r'修订(\d+)',                       # 修订3
        ]
        
        # 文档类型识别
        self.content_type_patterns = {
            '.md': 'markdown',
            '.markdown': 'markdown', 
            '.yaml': 'yaml',
            '.yml': 'yaml',
            '.json': 'json',
            '.txt': 'text',
            '.doc': 'word',
            '.docx': 'word',
            '.pdf': 'pdf'
        }
        
        # 时效性关键词
        self.freshness_keywords = {
            'very_fresh': ['最新', '今日', '本周', '当前', '实时', '最近更新'],
            'fresh': ['本月', '近期', '新增', '更新', '改进'],
            'moderate': ['上月', '季度', '半年'],
            'stale': ['去年', '过时', '废弃', '不再使用', '已停用'],
            'deprecated': ['弃用', '停止维护', '不推荐', 'legacy', 'deprecated']
        }
    
    def scan_documents(self, include_patterns: List[str] = None, exclude_patterns: List[str] = None) -> int:
        """扫描指定目录下的所有文档"""
        include_patterns = include_patterns or ['*.md', '*.yaml', '*.yml', '*.json', '*.txt']
        exclude_patterns = exclude_patterns or ['**/node_modules/**', '**/.git/**', '**/__pycache__/**']
        
        document_count = 0
        
        for pattern in include_patterns:
            for file_path in self.base_directory.rglob(pattern):
                # 检查排除模式
                if any(file_path.match(exclude) for exclude in exclude_patterns):
                    continue
                
                try:
                    doc_version = self._analyze_document(file_path)
                    if doc_version:
                        self.documents[str(file_path)] = doc_version
                        document_count += 1
                        
                except Exception as e:
                    logger.warning(f"分析文档失败 {file_path}: {e}")
        
        logger.info(f"扫描完成，发现 {document_count} 个文档")
        return document_count
    
    def _analyze_document(self, file_path: Path) -> Optional[DocumentVersion]:
        """分析单个文档的版本信息"""
        try:
            # 获取文件基本信息
            stat = file_path.stat()
            content = self._read_file_content(file_path)
            
            if not content:
                return None
            
            # 创建文档版本对象
            doc_version = DocumentVersion(
                file_path=str(file_path),
                file_size=stat.st_size,
                content_length=len(content),
                content_hash=hashlib.md5(content.encode()).hexdigest(),
                created_date=datetime.fromtimestamp(stat.st_ctime),
                modified_date=datetime.fromtimestamp(stat.st_mtime),
                content_type=self._detect_content_type(file_path)
            )
            
            # 提取版本信息
            self._extract_version_info(doc_version, content)
            
            # 提取标题
            self._extract_title(doc_version, content)
            
            # 提取语义概念
            self._extract_semantic_concepts(doc_version, content)
            
            return doc_version
            
        except Exception as e:
            logger.error(f"分析文档失败 {file_path}: {e}")
            return None
    
    def _read_file_content(self, file_path: Path) -> str:
        """读取文件内容"""
        try:
            # 尝试不同编码
            encodings = ['utf-8', 'gbk', 'gb2312', 'utf-16']
            
            for encoding in encodings:
                try:
                    with open(file_path, 'r', encoding=encoding) as f:
                        return f.read()
                except UnicodeDecodeError:
                    continue
            
            # 如果所有编码都失败，使用二进制读取
            with open(file_path, 'rb') as f:
                content = f.read()
                return content.decode('utf-8', errors='ignore')
                
        except Exception as e:
            logger.error(f"读取文件失败 {file_path}: {e}")
            return ""
    
    def _detect_content_type(self, file_path: Path) -> str:
        """检测文档内容类型"""
        suffix = file_path.suffix.lower()
        return self.content_type_patterns.get(suffix, 'unknown')
    
    def _extract_version_info(self, doc_version: DocumentVersion, content: str):
        """提取版本信息"""
        version_indicators = []
        
        # 从文件名提取版本
        filename = Path(doc_version.file_path).name
        for pattern in self.version_patterns:
            matches = re.findall(pattern, filename, re.IGNORECASE)
            version_indicators.extend(matches)
        
        # 从内容提取版本
        content_lines = content.split('\n')[:20]  # 只检查前20行
        for line in content_lines:
            for pattern in self.version_patterns:
                matches = re.findall(pattern, line, re.IGNORECASE)
                version_indicators.extend(matches)
        
        # 设置版本信息
        doc_version.version_indicators = list(set(version_indicators))
        if version_indicators:
            # 选择最可能的版本号
            doc_version.version = self._select_best_version(version_indicators)
    
    def _select_best_version(self, version_indicators: List[str]) -> str:
        """从版本指示符中选择最佳版本号"""
        if not version_indicators:
            return None
        
        # 优先选择语义版本号格式 (x.y.z)
        semantic_versions = [v for v in version_indicators if re.match(r'\d+\.\d+\.\d+', v)]
        if semantic_versions:
            return semantic_versions[0]
        
        # 次优选择两段版本号 (x.y)
        two_part_versions = [v for v in version_indicators if re.match(r'\d+\.\d+', v)]
        if two_part_versions:
            return two_part_versions[0]
        
        # 最后选择单一版本号
        single_versions = [v for v in version_indicators if re.match(r'\d+', v)]
        if single_versions:
            return single_versions[0]
        
        return version_indicators[0]
    
    def _extract_title(self, doc_version: DocumentVersion, content: str):
        """提取文档标题"""
        lines = content.split('\n')
        
        for line in lines[:10]:  # 检查前10行
            line = line.strip()
            if not line:
                continue
                
            # Markdown标题
            if line.startswith('#'):
                doc_version.title = line.lstrip('#').strip()
                break
            
            # YAML frontmatter中的title
            if line.startswith('title:'):
                doc_version.title = line.split(':', 1)[1].strip().strip('"\'')
                break
        
        # 如果没有找到标题，使用文件名
        if not doc_version.title:
            doc_version.title = Path(doc_version.file_path).stem
    
    def _extract_semantic_concepts(self, doc_version: DocumentVersion, content: str):
        """提取语义概念"""
        concepts = []
        
        # 提取常见技术概念
        tech_patterns = {
            'architecture': r'架构|architecture|设计模式|design pattern',
            'api': r'API|接口|interface|endpoint',
            'database': r'数据库|database|存储|storage',
            'security': r'安全|security|认证|authentication|授权|authorization',
            'performance': r'性能|performance|优化|optimization',
            'testing': r'测试|test|单元测试|集成测试',
            'documentation': r'文档|documentation|说明|guide|manual',
            'configuration': r'配置|config|设置|settings',
            'deployment': r'部署|deployment|发布|release',
            'monitoring': r'监控|monitoring|日志|logging',
        }
        
        for concept, pattern in tech_patterns.items():
            if re.search(pattern, content, re.IGNORECASE):
                concepts.append(concept)
        
        doc_version.semantic_concepts = concepts
    
    def analyze_similarities(self, similarity_threshold: float = 0.8) -> List[DocumentSimilarity]:
        """分析文档相似度"""
        similarities = []
        doc_list = list(self.documents.values())
        
        for i in range(len(doc_list)):
            for j in range(i + 1, len(doc_list)):
                doc1, doc2 = doc_list[i], doc_list[j]
                
                similarity = self._calculate_similarity(doc1, doc2)
                similarities.append(similarity)
                
                # 如果相似度高于阈值，记录
                if similarity.overall_similarity >= similarity_threshold:
                    logger.info(f"发现高相似度文档: {doc1.title} <-> {doc2.title} ({similarity.overall_similarity:.2f})")
        
        self.similarities = similarities
        return similarities
    
    def _calculate_similarity(self, doc1: DocumentVersion, doc2: DocumentVersion) -> DocumentSimilarity:
        """计算两个文档的相似度"""
        try:
            # 读取文档内容
            content1 = self._read_file_content(Path(doc1.file_path))
            content2 = self._read_file_content(Path(doc2.file_path))
            
            # 内容相似度
            content_sim = self._text_similarity(content1, content2)
            
            # 标题相似度
            title_sim = self._text_similarity(doc1.title, doc2.title)
            
            # 结构相似度（基于文档类型和大小）
            structure_sim = self._structure_similarity(doc1, doc2)
            
            # 概念重叠度
            concept_overlap = self._concept_overlap(doc1.semantic_concepts, doc2.semantic_concepts)
            
            # 综合相似度
            overall_sim = (content_sim * 0.5 + title_sim * 0.2 + 
                          structure_sim * 0.1 + concept_overlap * 0.2)
            
            # 确定相似度类型
            similarity_type = self._classify_similarity(overall_sim)
            
            return DocumentSimilarity(
                doc1_path=doc1.file_path,
                doc2_path=doc2.file_path,
                content_similarity=content_sim,
                title_similarity=title_sim,
                structure_similarity=structure_sim,
                concept_overlap=concept_overlap,
                overall_similarity=overall_sim,
                similarity_type=similarity_type
            )
            
        except Exception as e:
            logger.error(f"计算相似度失败: {e}")
            return DocumentSimilarity(
                doc1_path=doc1.file_path,
                doc2_path=doc2.file_path,
                content_similarity=0.0,
                title_similarity=0.0,
                structure_similarity=0.0,
                concept_overlap=0.0,
                overall_similarity=0.0,
                similarity_type="different"
            )
    
    def _text_similarity(self, text1: str, text2: str) -> float:
        """计算文本相似度"""
        if not text1 or not text2:
            return 0.0
        
        # 使用difflib计算序列相似度
        return difflib.SequenceMatcher(None, text1, text2).ratio()
    
    def _structure_similarity(self, doc1: DocumentVersion, doc2: DocumentVersion) -> float:
        """计算结构相似度"""
        # 文档类型相同得分更高
        type_score = 1.0 if doc1.content_type == doc2.content_type else 0.5
        
        # 文档大小相似度
        size_ratio = min(doc1.file_size, doc2.file_size) / max(doc1.file_size, doc2.file_size)
        
        return (type_score + size_ratio) / 2
    
    def _concept_overlap(self, concepts1: List[str], concepts2: List[str]) -> float:
        """计算概念重叠度"""
        if not concepts1 or not concepts2:
            return 0.0
        
        set1, set2 = set(concepts1), set(concepts2)
        intersection = len(set1 & set2)
        union = len(set1 | set2)
        
        return intersection / union if union > 0 else 0.0
    
    def _classify_similarity(self, similarity: float) -> str:
        """分类相似度"""
        if similarity >= 0.95:
            return "duplicate"
        elif similarity >= 0.7:
            return "similar"
        elif similarity >= 0.3:
            return "related"
        else:
            return "different"
    
    def assess_document_validity(self) -> Dict[str, ValidityAssessment]:
        """评估文档有效性"""
        assessments = {}
        
        for file_path, doc in self.documents.items():
            assessment = self._assess_single_document(doc)
            assessments[file_path] = assessment
            
        self.validity_assessments = assessments
        return assessments
    
    def _assess_single_document(self, doc: DocumentVersion) -> ValidityAssessment:
        """评估单个文档的有效性"""
        # 时效性评估
        freshness_score = self._assess_freshness(doc)
        
        # 准确性评估  
        accuracy_score = self._assess_accuracy(doc)
        
        # 完整性评估
        completeness_score = self._assess_completeness(doc)
        
        # 相关性评估
        relevance_score = self._assess_relevance(doc)
        
        # 综合有效性得分
        validity_score = (freshness_score * 0.3 + accuracy_score * 0.3 + 
                         completeness_score * 0.2 + relevance_score * 0.2)
        
        # 生成问题和建议
        issues, recommendations, action = self._generate_validity_advice(
            doc, freshness_score, accuracy_score, completeness_score, relevance_score
        )
        
        return ValidityAssessment(
            file_path=doc.file_path,
            validity_score=validity_score,
            freshness_score=freshness_score,
            accuracy_score=accuracy_score,
            completeness_score=completeness_score,
            relevance_score=relevance_score,
            issues=issues,
            recommendations=recommendations,
            action_suggestion=action
        )
    
    def _assess_freshness(self, doc: DocumentVersion) -> float:
        """评估文档时效性"""
        if not doc.modified_date:
            return 0.5
        
        # 计算文档年龄
        age_days = (datetime.now() - doc.modified_date).days
        
        # 读取内容检查时效性关键词
        content = self._read_file_content(Path(doc.file_path))
        content_lower = content.lower()
        
        # 关键词加权
        keyword_score = 0.5
        for category, keywords in self.freshness_keywords.items():
            for keyword in keywords:
                if keyword in content_lower:
                    if category == 'very_fresh':
                        keyword_score = 1.0
                    elif category == 'fresh':
                        keyword_score = 0.8
                    elif category == 'moderate':
                        keyword_score = 0.6
                    elif category == 'stale':
                        keyword_score = 0.3
                    elif category == 'deprecated':
                        keyword_score = 0.1
                    break
        
        # 基于年龄的时效性得分
        if age_days < 30:
            age_score = 1.0
        elif age_days < 90:
            age_score = 0.8
        elif age_days < 180:
            age_score = 0.6
        elif age_days < 365:
            age_score = 0.4
        else:
            age_score = 0.2
        
        return (keyword_score + age_score) / 2
    
    def _assess_accuracy(self, doc: DocumentVersion) -> float:
        """评估文档准确性"""
        content = self._read_file_content(Path(doc.file_path))
        
        # 基础准确性得分
        accuracy_score = 0.7
        
        # 检查是否有明确的错误标识
        error_indicators = ['错误', 'error', '有误', '不正确', 'incorrect', '过时', 'outdated']
        for indicator in error_indicators:
            if indicator in content.lower():
                accuracy_score -= 0.2
                break
        
        # 检查是否有版本信息（有版本信息通常更准确）
        if doc.version or doc.version_indicators:
            accuracy_score += 0.1
        
        # 检查文档完整性（有明确结构的文档通常更准确）
        if any(marker in content for marker in ['#', '##', '- ', '1. ', '```']):
            accuracy_score += 0.1
        
        return max(0.0, min(1.0, accuracy_score))
    
    def _assess_completeness(self, doc: DocumentVersion) -> float:
        """评估文档完整性"""
        content = self._read_file_content(Path(doc.file_path))
        
        completeness_score = 0.5
        
        # 检查文档长度
        if doc.content_length > 1000:
            completeness_score += 0.2
        elif doc.content_length > 500:
            completeness_score += 0.1
        
        # 检查结构完整性
        structure_indicators = ['目录', '概述', '总结', '结论', 'toc', 'summary', 'conclusion']
        if any(indicator in content.lower() for indicator in structure_indicators):
            completeness_score += 0.2
        
        # 检查是否有代码示例
        if '```' in content or 'example' in content.lower() or '示例' in content:
            completeness_score += 0.1
        
        return max(0.0, min(1.0, completeness_score))
    
    def _assess_relevance(self, doc: DocumentVersion) -> float:
        """评估文档相关性"""
        # 基于语义概念的相关性
        if doc.semantic_concepts:
            return 0.8
        
        # 基于文件路径的相关性
        path_lower = doc.file_path.lower()
        if any(keyword in path_lower for keyword in ['docs', 'documentation', 'guide', 'manual']):
            return 0.7
        
        return 0.6
    
    def _generate_validity_advice(self, doc: DocumentVersion, freshness: float, 
                                accuracy: float, completeness: float, relevance: float) -> Tuple[List[str], List[str], str]:
        """生成有效性建议"""
        issues = []
        recommendations = []
        
        # 时效性问题
        if freshness < 0.3:
            issues.append("文档可能已过时")
            recommendations.append("检查内容是否需要更新")
        
        # 准确性问题
        if accuracy < 0.5:
            issues.append("文档可能存在准确性问题")
            recommendations.append("验证文档内容的正确性")
        
        # 完整性问题
        if completeness < 0.4:
            issues.append("文档内容可能不完整")
            recommendations.append("补充缺失的章节或信息")
        
        # 相关性问题
        if relevance < 0.4:
            issues.append("文档相关性较低")
            recommendations.append("考虑归档或删除此文档")
        
        # 决定行动建议
        overall_score = (freshness + accuracy + completeness + relevance) / 4
        
        if overall_score >= 0.8:
            action = "keep"  # 保留
        elif overall_score >= 0.6:
            action = "archive"  # 归档
        elif overall_score >= 0.4:
            action = "merge"  # 考虑合并
        else:
            action = "delete"  # 建议删除
        
        return issues, recommendations, action
    
    def generate_cleanup_plan(self) -> Dict[str, Any]:
        """生成文档清理计划"""
        plan = {
            "duplicates": [],
            "outdated": [],
            "incomplete": [],
            "merge_candidates": [],
            "keep": [],
            "archive": [],
            "delete": [],
            "statistics": {}
        }
        
        # 分析重复文档
        for similarity in self.similarities:
            if similarity.similarity_type == "duplicate":
                plan["duplicates"].append({
                    "doc1": similarity.doc1_path,
                    "doc2": similarity.doc2_path,
                    "similarity": similarity.overall_similarity
                })
        
        # 根据有效性评估分类文档
        for file_path, assessment in self.validity_assessments.items():
            action = assessment.action_suggestion
            
            document_info = {
                "path": file_path,
                "validity_score": assessment.validity_score,
                "issues": assessment.issues,
                "recommendations": assessment.recommendations
            }
            
            if action == "keep":
                plan["keep"].append(document_info)
            elif action == "archive":
                plan["archive"].append(document_info)
            elif action == "delete":
                plan["delete"].append(document_info)
            elif action == "merge":
                plan["merge_candidates"].append(document_info)
            
            # 特殊分类
            if assessment.freshness_score < 0.3:
                plan["outdated"].append(document_info)
            if assessment.completeness_score < 0.4:
                plan["incomplete"].append(document_info)
        
        # 生成统计信息
        plan["statistics"] = {
            "total_documents": len(self.documents),
            "duplicates_count": len(plan["duplicates"]),
            "outdated_count": len(plan["outdated"]),
            "incomplete_count": len(plan["incomplete"]),
            "keep_count": len(plan["keep"]),
            "archive_count": len(plan["archive"]),
            "delete_count": len(plan["delete"]),
            "merge_candidates_count": len(plan["merge_candidates"])
        }
        
        return plan
    
    def detect_version(self, file_path: str) -> Dict[str, Any]:
        """
        检测单个文档的版本信息
        
        Args:
            file_path: 文档文件路径
            
        Returns:
            版本信息字典
        """
        try:
            path = Path(file_path)
            if not path.exists():
                return {"version": None, "error": "File not found"}
            
            # 从现有documents中获取，如果不存在则分析
            if file_path in self.documents:
                doc = self.documents[file_path]
            else:
                doc = self._analyze_document(path)
                if doc:
                    self.documents[file_path] = doc
            
            if doc:
                return {
                    "version": doc.version,
                    "title": doc.title,
                    "created_date": doc.created_date.isoformat() if doc.created_date else None,
                    "modified_date": doc.modified_date.isoformat() if doc.modified_date else None,
                    "content_type": doc.content_type,
                    "file_size": doc.file_size,
                    "semantic_concepts": doc.semantic_concepts[:5] if doc.semantic_concepts else []
                }
            else:
                return {"version": None, "error": "Failed to analyze document"}
                
        except Exception as e:
            logger.error(f"版本检测失败 {file_path}: {e}")
            return {"version": None, "error": str(e)}
    
    def analyze_document_versions(self, document_paths: List[str]) -> Dict[str, Any]:
        """
        分析多个文档的版本关系和重复情况
        
        Args:
            document_paths: 文档路径列表
            
        Returns:
            分析结果字典
        """
        logger.info(f"开始分析 {len(document_paths)} 个文档的版本关系")
        
        # 清空现有数据
        self.documents.clear()
        self.similarities.clear()
        self.validity_assessments.clear()
        
        # 分析每个文档
        analyzed_count = 0
        for doc_path in document_paths:
            try:
                path = Path(doc_path)
                if path.exists() and path.is_file():
                    doc = self._analyze_document(path)
                    if doc:
                        self.documents[doc_path] = doc
                        analyzed_count += 1
            except Exception as e:
                logger.warning(f"分析文档失败 {doc_path}: {e}")
        
        logger.info(f"成功分析 {analyzed_count} 个文档")
        
        # 分析文档相似度
        similarities = self.analyze_similarities()
        
        # 评估文档有效性
        validity_assessments = self.assess_document_validity()
        
        # 生成清理计划
        cleanup_plan = self.generate_cleanup_plan()
        
        # 构建版本组
        version_groups = self._build_version_groups()
        
        # 识别重复文档组
        duplicate_groups = self._build_duplicate_groups()
        
        analysis_result = {
            "total_documents": analyzed_count,
            "version_groups": version_groups,
            "duplicates": duplicate_groups,
            "cleanup_plan": cleanup_plan,
            "similarity_statistics": {
                "total_similarities": len(similarities),
                "duplicate_pairs": len([s for s in similarities if s.similarity_type == "duplicate"]),
                "similar_pairs": len([s for s in similarities if s.similarity_type == "similar"]),
                "variant_pairs": len([s for s in similarities if s.similarity_type == "variant"])
            },
            "validity_statistics": {
                "high_validity": len([a for a in validity_assessments.values() if a.validity_score > 0.7]),
                "medium_validity": len([a for a in validity_assessments.values() if 0.4 <= a.validity_score <= 0.7]),
                "low_validity": len([a for a in validity_assessments.values() if a.validity_score < 0.4])
            }
        }
        
        logger.info(f"分析完成: {version_groups} 个版本组, {len(duplicate_groups)} 个重复组")
        return analysis_result
    
    def _build_version_groups(self) -> Dict[str, Any]:
        """构建版本组"""
        version_groups = defaultdict(lambda: {"versions": [], "latest": None, "base_name": ""})
        
        # 根据文件名相似性和版本信息分组
        for doc_path, doc in self.documents.items():
            path = Path(doc_path)
            base_name = self._extract_base_name(path.stem)
            
            group_key = base_name.lower()
            version_info = {
                "path": doc_path,
                "version": doc.version,
                "title": doc.title,
                "created_date": doc.created_date.isoformat() if doc.created_date else None,
                "modified_date": doc.modified_date.isoformat() if doc.modified_date else None,
                "validity_score": self.validity_assessments.get(doc_path, {}).validity_score if hasattr(self.validity_assessments.get(doc_path, {}), 'validity_score') else 0.5
            }
            
            version_groups[group_key]["versions"].append(version_info)
            version_groups[group_key]["base_name"] = base_name
            
            # 确定最新版本
            current_latest = version_groups[group_key]["latest"]
            if not current_latest or self._is_newer_version(version_info, current_latest):
                version_groups[group_key]["latest"] = version_info
        
        # 过滤单文档组（没有版本关系的）
        filtered_groups = {k: v for k, v in version_groups.items() if len(v["versions"]) > 1}
        
        return dict(filtered_groups)
    
    def _build_duplicate_groups(self) -> List[Dict[str, Any]]:
        """构建重复文档组"""
        duplicate_groups = []
        processed_files = set()
        
        for similarity in self.similarities:
            if similarity.similarity_type == "duplicate":
                if similarity.doc1_path not in processed_files and similarity.doc2_path not in processed_files:
                    group = {
                        "files": [similarity.doc1_path, similarity.doc2_path],
                        "similarity_score": similarity.overall_similarity,
                        "representative_file": similarity.doc1_path,  # 选择第一个作为代表
                        "similarity_details": {
                            "text_similarity": similarity.text_similarity,
                            "structure_similarity": similarity.structure_similarity,
                            "concept_overlap": similarity.concept_overlap
                        }
                    }
                    
                    # 选择更好的代表文件（基于有效性评分）
                    doc1_validity = self.validity_assessments.get(similarity.doc1_path, {}).validity_score if hasattr(self.validity_assessments.get(similarity.doc1_path, {}), 'validity_score') else 0.5
                    doc2_validity = self.validity_assessments.get(similarity.doc2_path, {}).validity_score if hasattr(self.validity_assessments.get(similarity.doc2_path, {}), 'validity_score') else 0.5
                    
                    if doc2_validity > doc1_validity:
                        group["representative_file"] = similarity.doc2_path
                    
                    duplicate_groups.append(group)
                    processed_files.add(similarity.doc1_path)
                    processed_files.add(similarity.doc2_path)
        
        return duplicate_groups
    
    def _extract_base_name(self, filename: str) -> str:
        """提取文件的基础名称（去除版本信息）"""
        # 移除常见的版本标识
        base_name = filename
        
        # 移除版本号模式
        for pattern in self.version_patterns:
            base_name = re.sub(pattern, '', base_name)
        
        # 移除常见的版本后缀
        suffixes_to_remove = [
            r'_final', r'_最终', r'_latest', r'_new', r'_新',
            r'_old', r'_旧', r'_backup', r'_备份', r'_copy', r'_副本',
            r'_draft', r'_草稿', r'_temp', r'_临时', r'_test', r'_测试'
        ]
        
        for suffix in suffixes_to_remove:
            base_name = re.sub(suffix, '', base_name, flags=re.IGNORECASE)
        
        # 清理多余的分隔符
        base_name = re.sub(r'[_\-\s]+', '_', base_name).strip('_-')
        
        return base_name or filename  # 如果清理后为空，返回原文件名
    
    def _is_newer_version(self, version1: Dict[str, Any], version2: Dict[str, Any]) -> bool:
        """判断version1是否比version2更新"""
        # 首先比较修改时间
        date1 = version1.get("modified_date")
        date2 = version2.get("modified_date")
        
        if date1 and date2:
            return date1 > date2
        
        # 其次比较版本号
        ver1 = version1.get("version")
        ver2 = version2.get("version")
        
        if ver1 and ver2:
            return self._compare_versions(ver1, ver2) > 0
        
        # 最后比较有效性评分
        score1 = version1.get("validity_score", 0)
        score2 = version2.get("validity_score", 0)
        
        return score1 > score2
    
    def _compare_versions(self, version1: str, version2: str) -> int:
        """比较两个版本号，返回1(v1>v2)、0(相等)、-1(v1<v2)"""
        try:
            # 提取数字版本
            v1_nums = re.findall(r'\d+', version1)
            v2_nums = re.findall(r'\d+', version2)
            
            # 转换为整数列表并补齐长度
            v1_ints = [int(x) for x in v1_nums]
            v2_ints = [int(x) for x in v2_nums]
            
            max_len = max(len(v1_ints), len(v2_ints))
            v1_ints.extend([0] * (max_len - len(v1_ints)))
            v2_ints.extend([0] * (max_len - len(v2_ints)))
            
            # 逐位比较
            for i in range(max_len):
                if v1_ints[i] > v2_ints[i]:
                    return 1
                elif v1_ints[i] < v2_ints[i]:
                    return -1
            
            return 0
            
        except Exception:
            # 如果无法解析，按字符串比较
            return 1 if version1 > version2 else (-1 if version1 < version2 else 0)
    
    def export_analysis_report(self, output_path: str) -> bool:
        """导出分析报告"""
        try:
            report = {
                "analysis_date": datetime.now().isoformat(),
                "base_directory": str(self.base_directory),
                "documents": {path: {
                    "version": doc.version,
                    "title": doc.title,
                    "created_date": doc.created_date.isoformat() if doc.created_date else None,
                    "modified_date": doc.modified_date.isoformat() if doc.modified_date else None,
                    "content_type": doc.content_type,
                    "file_size": doc.file_size,
                    "semantic_concepts": doc.semantic_concepts
                } for path, doc in self.documents.items()},
                "similarities": [{
                    "doc1": sim.doc1_path,
                    "doc2": sim.doc2_path,
                    "overall_similarity": sim.overall_similarity,
                    "similarity_type": sim.similarity_type
                } for sim in self.similarities],
                "validity_assessments": {path: {
                    "validity_score": assessment.validity_score,
                    "freshness_score": assessment.freshness_score,
                    "accuracy_score": assessment.accuracy_score,
                    "completeness_score": assessment.completeness_score,
                    "relevance_score": assessment.relevance_score,
                    "action_suggestion": assessment.action_suggestion,
                    "issues": assessment.issues,
                    "recommendations": assessment.recommendations
                } for path, assessment in self.validity_assessments.items()},
                "cleanup_plan": self.generate_cleanup_plan()
            }
            
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(report, f, indent=2, ensure_ascii=False)
            
            logger.info(f"分析报告已导出: {output_path}")
            return True
            
        except Exception as e:
            logger.error(f"导出分析报告失败: {e}")
            return False

def main():
    """主函数 - 演示文档版本管理功能"""
    print("📄 历史文档版本管理和有效性分析系统")
    print("=" * 50)
    
    # 初始化管理器
    manager = DocumentVersionManager()
    
    # 扫描文档
    print("🔍 扫描文档...")
    doc_count = manager.scan_documents()
    print(f"发现 {doc_count} 个文档")
    
    # 分析相似度
    print("\n🔄 分析文档相似度...")
    similarities = manager.analyze_similarities()
    duplicate_count = len([s for s in similarities if s.similarity_type == "duplicate"])
    print(f"发现 {duplicate_count} 组重复文档")
    
    # 评估有效性
    print("\n📊 评估文档有效性...")
    assessments = manager.assess_document_validity()
    
    # 生成清理计划
    print("\n🗂️ 生成清理计划...")
    cleanup_plan = manager.generate_cleanup_plan()
    
    print("\n📋 清理计划统计:")
    stats = cleanup_plan["statistics"]
    print(f"  总文档数: {stats['total_documents']}")
    print(f"  重复文档: {stats['duplicates_count']}")
    print(f"  过时文档: {stats['outdated_count']}")
    print(f"  建议保留: {stats['keep_count']}")
    print(f"  建议归档: {stats['archive_count']}")
    print(f"  建议删除: {stats['delete_count']}")
    print(f"  建议合并: {stats['merge_candidates_count']}")
    
    # 导出报告
    report_path = manager.base_directory / "knowledge_management" / "logs" / f"document_analysis_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    
    if manager.export_analysis_report(str(report_path)):
        print(f"\n📄 详细报告已保存: {report_path}")
    
    print("\n✅ 文档版本管理分析完成！")

if __name__ == "__main__":
    main()