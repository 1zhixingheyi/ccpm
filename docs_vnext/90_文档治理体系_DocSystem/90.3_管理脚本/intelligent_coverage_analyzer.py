#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
智能覆盖率分析器 - Phase 2+: 多维度覆盖率分析

功能:
1. 不仅计算内容覆盖率，还分析语义、元数据、历史信息覆盖率
2. 基于文档风险等级动态调整覆盖率要求
3. 识别覆盖盲区和潜在遗漏点
4. 生成安全删除建议和保护措施

使用:
  python scripts/intelligent_coverage_analyzer.py --source docs/ --target docs_vnext/
"""
from __future__ import annotations

import json
import re
import difflib
import hashlib
from pathlib import Path
from typing import Dict, List, Any, Optional, Set, Tuple
from datetime import datetime
from collections import defaultdict
import yaml

ROOT = Path(__file__).resolve().parents[4]  # 回到项目根目录
OUTPUT_DIR = ROOT / "docs" / "dedup" / "coverage_analysis"


class IntelligentCoverageAnalyzer:
    """智能覆盖率分析器"""
    
    def __init__(self, source_dir: str, target_dir: str):
        self.root = ROOT
        self.source_dir = self.root / source_dir
        self.target_dir = self.root / target_dir
        self.output_dir = OUTPUT_DIR
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # 覆盖率阈值配置
        self.coverage_thresholds = {
            'critical': {
                'content': 1.0,     # 100%内容覆盖
                'semantic': 0.95,   # 95%语义覆盖
                'metadata': 0.9,    # 90%元数据覆盖
                'historical': 1.0   # 100%历史信息覆盖
            },
            'high': {
                'content': 0.99,
                'semantic': 0.9,
                'metadata': 0.8,
                'historical': 0.95
            },
            'medium': {
                'content': 0.98,
                'semantic': 0.85,
                'metadata': 0.7,
                'historical': 0.9
            },
            'low': {
                'content': 0.95,
                'semantic': 0.8,
                'metadata': 0.6,
                'historical': 0.8
            }
        }
        
        # 加载增强清单数据
        self.enhanced_inventory = self._load_enhanced_inventory()
    
    def _load_enhanced_inventory(self) -> Dict[str, Any]:
        """加载增强版文档清单"""
        inventory_file = self.root / "docs" / "dedup" / "enhanced_inventory" / "enhanced_inventory.json"
        if inventory_file.exists():
            try:
                with open(inventory_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                print(f"⚠️  加载增强清单失败: {e}")
        return {'documents': []}
    
    def analyze_comprehensive_coverage(self) -> Dict[str, Any]:
        """执行综合覆盖率分析"""
        print("🧠 开始智能覆盖率分析...")
        
        analysis_results = {
            'metadata': {
                'analysis_timestamp': datetime.now().isoformat(),
                'source_directory': str(self.source_dir.relative_to(self.root)),
                'target_directory': str(self.target_dir.relative_to(self.root)),
                'total_source_documents': 0,
                'analyzed_documents': 0,
                'failed_analyses': 0
            },
            'document_coverage': [],
            'overall_statistics': {},
            'risk_assessment': {},
            'deletion_recommendations': {},
            'protection_measures': {}
        }
        
        # 获取源文档列表
        source_docs = list(self.source_dir.rglob("*.md"))
        target_docs = list(self.target_dir.rglob("*.md"))
        
        analysis_results['metadata']['total_source_documents'] = len(source_docs)
        
        print(f"  📁 源目录: {len(source_docs)} 个文档")
        print(f"  🎯 目标目录: {len(target_docs)} 个文档")
        
        # 构建目标文档内容索引
        target_index = self._build_target_content_index(target_docs)
        
        analyzed_count = 0
        failed_count = 0
        
        for source_doc in source_docs:
            try:
                coverage_result = self._analyze_single_document_coverage(source_doc, target_index)
                analysis_results['document_coverage'].append(coverage_result)
                analyzed_count += 1
                
                if analyzed_count % 20 == 0:
                    print(f"  📄 已分析: {analyzed_count}/{len(source_docs)}")
                    
            except Exception as e:
                print(f"  ❌ 分析失败 {source_doc.relative_to(self.root)}: {e}")
                failed_count += 1
        
        analysis_results['metadata']['analyzed_documents'] = analyzed_count
        analysis_results['metadata']['failed_analyses'] = failed_count
        
        # 生成统计信息和建议
        analysis_results['overall_statistics'] = self._generate_coverage_statistics(analysis_results['document_coverage'])
        analysis_results['risk_assessment'] = self._assess_coverage_risks(analysis_results['document_coverage'])
        analysis_results['deletion_recommendations'] = self._generate_deletion_recommendations(analysis_results['document_coverage'])
        analysis_results['protection_measures'] = self._generate_protection_measures(analysis_results['document_coverage'])
        
        print(f"  ✅ 覆盖率分析完成: {analyzed_count} 个文档分析完成")
        
        return analysis_results
    
    def _build_target_content_index(self, target_docs: List[Path]) -> Dict[str, Any]:
        """构建目标文档内容索引"""
        print("  🔍 构建目标内容索引...")
        
        index = {
            'documents': {},
            'content_chunks': [],
            'semantic_keywords': set(),
            'code_blocks': [],
            'metadata_fields': set()
        }
        
        for target_doc in target_docs:
            try:
                content = target_doc.read_text(encoding='utf-8')
                relative_path = str(target_doc.relative_to(self.root))
                
                # 存储完整文档信息
                index['documents'][relative_path] = {
                    'content': content,
                    'path': relative_path,
                    'size': len(content),
                    'word_count': len(content.split()),
                    'sections': self._extract_sections(content),
                    'keywords': self._extract_keywords(content),
                    'code_blocks': self._extract_code_blocks(content),
                    'metadata': self._extract_yaml_metadata(content)
                }
                
                # 构建内容块索引(用于快速匹配)
                chunks = self._split_into_chunks(content)
                for chunk in chunks:
                    if len(chunk.strip()) > 50:  # 忽略太短的块
                        index['content_chunks'].append({
                            'content': chunk,
                            'source_doc': relative_path,
                            'hash': hashlib.md5(chunk.encode()).hexdigest()
                        })
                
                # 构建语义关键词索引
                index['semantic_keywords'].update(self._extract_keywords(content))
                
                # 构建代码块索引
                index['code_blocks'].extend([
                    {'content': block, 'source_doc': relative_path}
                    for block in self._extract_code_blocks(content)
                ])
                
                # 构建元数据字段索引
                metadata = self._extract_yaml_metadata(content)
                if metadata:
                    index['metadata_fields'].update(metadata.keys())
                    
            except Exception as e:
                print(f"    ❌ 索引构建失败 {target_doc.relative_to(self.root)}: {e}")
        
        # 转换集合为列表(用于JSON序列化)
        index['semantic_keywords'] = list(index['semantic_keywords'])
        index['metadata_fields'] = list(index['metadata_fields'])
        
        print(f"    📋 索引构建完成: {len(index['documents'])} 个文档, {len(index['content_chunks'])} 个内容块")
        
        return index
    
    def _analyze_single_document_coverage(self, source_doc: Path, target_index: Dict[str, Any]) -> Dict[str, Any]:
        """分析单个文档的覆盖情况"""
        relative_path = str(source_doc.relative_to(self.root))
        
        try:
            source_content = source_doc.read_text(encoding='utf-8')
        except Exception as e:
            return {
                'source_path': relative_path,
                'error': f"读取失败: {e}",
                'coverage_status': 'failed'
            }
        
        # 获取文档风险等级(来自增强清单)
        risk_level = self._get_document_risk_level(relative_path)
        
        coverage_result = {
            'source_path': relative_path,
            'source_size': len(source_content),
            'source_word_count': len(source_content.split()),
            'risk_level': risk_level,
            'coverage_thresholds': self.coverage_thresholds.get(risk_level, self.coverage_thresholds['medium']),
            'coverage_analysis': {
                'content_coverage': self._calculate_content_coverage(source_content, target_index),
                'semantic_coverage': self._calculate_semantic_coverage(source_content, target_index),
                'metadata_coverage': self._calculate_metadata_coverage(source_content, target_index),
                'historical_coverage': self._calculate_historical_coverage(source_content, target_index),
                'structural_coverage': self._calculate_structural_coverage(source_content, target_index)
            },
            'coverage_gaps': [],
            'safety_assessment': {},
            'deletion_recommendation': 'pending'
        }
        
        # 分析覆盖盲区
        coverage_result['coverage_gaps'] = self._identify_coverage_gaps(source_content, coverage_result['coverage_analysis'], target_index)
        
        # 安全评估
        coverage_result['safety_assessment'] = self._assess_deletion_safety(coverage_result)
        
        # 删除建议
        coverage_result['deletion_recommendation'] = self._determine_deletion_recommendation(coverage_result)
        
        return coverage_result
    
    def _get_document_risk_level(self, doc_path: str) -> str:
        """从增强清单获取文档风险等级"""
        for doc in self.enhanced_inventory.get('documents', []):
            if doc.get('path') == doc_path:
                return doc.get('risk_assessment', {}).get('level', 'medium')
        return 'medium'  # 默认风险等级
    
    def _calculate_content_coverage(self, source_content: str, target_index: Dict[str, Any]) -> Dict[str, Any]:
        """计算内容覆盖率"""
        content_coverage = {
            'overall_score': 0.0,
            'exact_matches': [],
            'similar_matches': [],
            'uncovered_content': [],
            'best_matches': []
        }
        
        # 将源内容分割成段落
        source_paragraphs = [p.strip() for p in source_content.split('\n\n') if p.strip() and len(p.strip()) > 20]
        
        covered_paragraphs = 0
        total_chars_covered = 0
        
        for paragraph in source_paragraphs:
            best_match = self._find_best_content_match(paragraph, target_index)
            
            if best_match['score'] >= 0.95:  # 95%以上相似度视为精确匹配
                content_coverage['exact_matches'].append({
                    'source_text': paragraph[:100] + "...",
                    'target_doc': best_match['doc'],
                    'score': best_match['score']
                })
                covered_paragraphs += 1
                total_chars_covered += len(paragraph)
                
            elif best_match['score'] >= 0.8:  # 80%以上相似度视为相似匹配
                content_coverage['similar_matches'].append({
                    'source_text': paragraph[:100] + "...",
                    'target_doc': best_match['doc'],
                    'score': best_match['score']
                })
                covered_paragraphs += 1
                total_chars_covered += len(paragraph) * best_match['score']  # 按相似度加权
                
            else:
                content_coverage['uncovered_content'].append({
                    'text': paragraph[:100] + "...",
                    'full_length': len(paragraph),
                    'best_score': best_match['score']
                })
        
        # 计算总体覆盖率
        total_source_chars = len(source_content)
        content_coverage['overall_score'] = min(total_chars_covered / total_source_chars, 1.0) if total_source_chars > 0 else 0.0
        content_coverage['paragraph_coverage'] = covered_paragraphs / len(source_paragraphs) if source_paragraphs else 0.0
        
        return content_coverage
    
    def _find_best_content_match(self, source_text: str, target_index: Dict[str, Any]) -> Dict[str, Any]:
        """找到最佳内容匹配"""
        best_match = {'score': 0.0, 'doc': '', 'text': ''}
        
        # 与目标内容块比较
        for chunk in target_index['content_chunks']:
            similarity = difflib.SequenceMatcher(None, source_text, chunk['content']).ratio()
            if similarity > best_match['score']:
                best_match = {
                    'score': similarity,
                    'doc': chunk['source_doc'],
                    'text': chunk['content'][:100] + "..."
                }
        
        return best_match
    
    def _calculate_semantic_coverage(self, source_content: str, target_index: Dict[str, Any]) -> Dict[str, Any]:
        """计算语义覆盖率"""
        semantic_coverage = {
            'keyword_coverage': 0.0,
            'concept_coverage': 0.0,
            'overall_score': 0.0,
            'covered_keywords': [],
            'missing_keywords': [],
            'covered_concepts': [],
            'missing_concepts': []
        }
        
        # 提取源文档关键词和概念
        source_keywords = set(self._extract_keywords(source_content))
        source_concepts = set(self._extract_concepts(source_content))
        
        # 目标索引中的关键词和概念
        target_keywords = set(target_index['semantic_keywords'])
        
        # 计算关键词覆盖率
        covered_keywords = source_keywords.intersection(target_keywords)
        semantic_coverage['keyword_coverage'] = len(covered_keywords) / len(source_keywords) if source_keywords else 1.0
        semantic_coverage['covered_keywords'] = list(covered_keywords)
        semantic_coverage['missing_keywords'] = list(source_keywords - covered_keywords)
        
        # 计算概念覆盖率(简化版本，基于关键词组合)
        target_concepts = set()
        for doc_info in target_index['documents'].values():
            target_concepts.update(self._extract_concepts(doc_info['content']))
        
        covered_concepts = source_concepts.intersection(target_concepts)
        semantic_coverage['concept_coverage'] = len(covered_concepts) / len(source_concepts) if source_concepts else 1.0
        semantic_coverage['covered_concepts'] = list(covered_concepts)
        semantic_coverage['missing_concepts'] = list(source_concepts - covered_concepts)
        
        # 总体语义覆盖率
        semantic_coverage['overall_score'] = (semantic_coverage['keyword_coverage'] + semantic_coverage['concept_coverage']) / 2
        
        return semantic_coverage
    
    def _calculate_metadata_coverage(self, source_content: str, target_index: Dict[str, Any]) -> Dict[str, Any]:
        """计算元数据覆盖率"""
        metadata_coverage = {
            'overall_score': 0.0,
            'covered_fields': [],
            'missing_fields': [],
            'title_covered': False,
            'author_covered': False,
            'tags_covered': False
        }
        
        source_metadata = self._extract_yaml_metadata(source_content)
        
        if not source_metadata:
            metadata_coverage['overall_score'] = 1.0  # 无元数据视为完全覆盖
            return metadata_coverage
        
        target_metadata_fields = set(target_index['metadata_fields'])
        source_metadata_fields = set(source_metadata.keys())
        
        covered_fields = source_metadata_fields.intersection(target_metadata_fields)
        metadata_coverage['covered_fields'] = list(covered_fields)
        metadata_coverage['missing_fields'] = list(source_metadata_fields - covered_fields)
        metadata_coverage['overall_score'] = len(covered_fields) / len(source_metadata_fields) if source_metadata_fields else 1.0
        
        # 检查关键元数据字段
        metadata_coverage['title_covered'] = 'title' in covered_fields
        metadata_coverage['author_covered'] = 'author' in covered_fields or 'authors' in covered_fields
        metadata_coverage['tags_covered'] = 'tags' in covered_fields or 'categories' in covered_fields
        
        return metadata_coverage
    
    def _calculate_historical_coverage(self, source_content: str, target_index: Dict[str, Any]) -> Dict[str, Any]:
        """计算历史信息覆盖率"""
        historical_coverage = {
            'overall_score': 0.0,
            'decision_records_covered': 0.0,
            'rationale_covered': 0.0,
            'context_covered': 0.0,
            'covered_decisions': [],
            'missing_decisions': [],
            'covered_rationale': [],
            'missing_rationale': []
        }
        
        # 提取历史信息要素
        source_decisions = self._extract_decisions(source_content)
        source_rationale = self._extract_rationale(source_content)
        source_context = self._extract_context(source_content)
        
        # 在目标文档中查找对应信息
        target_decisions = []
        target_rationale = []
        target_context = []
        
        for doc_info in target_index['documents'].values():
            target_decisions.extend(self._extract_decisions(doc_info['content']))
            target_rationale.extend(self._extract_rationale(doc_info['content']))
            target_context.extend(self._extract_context(doc_info['content']))
        
        # 计算各类覆盖率
        if source_decisions:
            covered_decisions = self._find_matching_items(source_decisions, target_decisions)
            historical_coverage['decision_records_covered'] = len(covered_decisions) / len(source_decisions)
            historical_coverage['covered_decisions'] = covered_decisions
            historical_coverage['missing_decisions'] = [d for d in source_decisions if d not in covered_decisions]
        else:
            historical_coverage['decision_records_covered'] = 1.0
        
        if source_rationale:
            covered_rationale = self._find_matching_items(source_rationale, target_rationale)
            historical_coverage['rationale_covered'] = len(covered_rationale) / len(source_rationale)
            historical_coverage['covered_rationale'] = covered_rationale
            historical_coverage['missing_rationale'] = [r for r in source_rationale if r not in covered_rationale]
        else:
            historical_coverage['rationale_covered'] = 1.0
        
        if source_context:
            covered_context = self._find_matching_items(source_context, target_context)
            historical_coverage['context_covered'] = len(covered_context) / len(source_context)
        else:
            historical_coverage['context_covered'] = 1.0
        
        # 总体历史信息覆盖率
        historical_coverage['overall_score'] = (
            historical_coverage['decision_records_covered'] + 
            historical_coverage['rationale_covered'] + 
            historical_coverage['context_covered']
        ) / 3
        
        return historical_coverage
    
    def _calculate_structural_coverage(self, source_content: str, target_index: Dict[str, Any]) -> Dict[str, Any]:
        """计算结构覆盖率"""
        structural_coverage = {
            'overall_score': 0.0,
            'section_coverage': 0.0,
            'hierarchy_coverage': 0.0,
            'covered_sections': [],
            'missing_sections': []
        }
        
        source_sections = self._extract_sections(source_content)
        
        if not source_sections:
            structural_coverage['overall_score'] = 1.0
            return structural_coverage
        
        # 收集所有目标文档的章节
        target_sections = []
        for doc_info in target_index['documents'].values():
            target_sections.extend(doc_info['sections'])
        
        # 匹配章节标题
        covered_count = 0
        for source_section in source_sections:
            source_title = source_section['title'].lower()
            for target_section in target_sections:
                target_title = target_section['title'].lower()
                if difflib.SequenceMatcher(None, source_title, target_title).ratio() > 0.8:
                    structural_coverage['covered_sections'].append(source_section['title'])
                    covered_count += 1
                    break
            else:
                structural_coverage['missing_sections'].append(source_section['title'])
        
        structural_coverage['section_coverage'] = covered_count / len(source_sections)
        structural_coverage['overall_score'] = structural_coverage['section_coverage']
        
        return structural_coverage
    
    def _extract_sections(self, content: str) -> List[Dict[str, Any]]:
        """提取章节信息"""
        sections = []
        lines = content.split('\n')
        
        for i, line in enumerate(lines):
            match = re.match(r'^(#{1,6})\s+(.+)$', line)
            if match:
                level = len(match.group(1))
                title = match.group(2).strip()
                sections.append({
                    'level': level,
                    'title': title,
                    'line': i + 1
                })
        
        return sections
    
    def _extract_keywords(self, content: str) -> List[str]:
        """提取关键词"""
        keywords = []
        
        # 技术术语
        tech_patterns = [
            r'\b(API|HTTP|JSON|YAML|SQL|Redis|MySQL|Neo4j|Docker|FastAPI|Pydantic)\b',
            r'\bL_(UI|GATEWAY|SERVICE|ADAPTER|STORAGE)\b',
            r'\b(架构|设计|模块|组件|接口|配置|部署|测试|文档|用户|系统|数据|服务|功能|方法|流程)\b'
        ]
        
        for pattern in tech_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            keywords.extend([m if isinstance(m, str) else m[0] for m in matches])
        
        return list(set(keywords))
    
    def _extract_concepts(self, content: str) -> List[str]:
        """提取概念"""
        concepts = []
        
        # 定义模式
        concept_patterns = [
            r'\*\*([^*]+)\*\*:\s*([^。\n]+)',  # **概念**: 定义
            r'`([^`]+)`\s*[:：]\s*([^。\n]+)',  # `概念`: 定义
            r'## ([^#\n]+)\n',  # 二级标题作为概念
        ]
        
        for pattern in concept_patterns:
            matches = re.findall(pattern, content)
            for match in matches:
                if isinstance(match, tuple):
                    concepts.append(match[0].strip())
                else:
                    concepts.append(match.strip())
        
        return list(set(concepts))
    
    def _extract_code_blocks(self, content: str) -> List[str]:
        """提取代码块"""
        code_blocks = re.findall(r'```[\w]*\n(.*?)\n```', content, re.DOTALL)
        return [block.strip() for block in code_blocks if block.strip()]
    
    def _extract_yaml_metadata(self, content: str) -> Optional[Dict[str, Any]]:
        """提取YAML前置元数据"""
        yaml_match = re.search(r'^---\n(.*?)\n---', content, re.DOTALL)
        if yaml_match:
            try:
                return yaml.safe_load(yaml_match.group(1))
            except Exception:
                pass
        return None
    
    def _extract_decisions(self, content: str) -> List[str]:
        """提取决策记录"""
        decision_indicators = ['决策', 'decision', '选择', '方案', '建议', '推荐']
        decisions = []
        
        lines = content.split('\n')
        for line in lines:
            if any(indicator in line.lower() for indicator in decision_indicators):
                if len(line.strip()) > 10:
                    decisions.append(line.strip())
        
        return decisions
    
    def _extract_rationale(self, content: str) -> List[str]:
        """提取设计理由"""
        rationale_indicators = ['原因', '理由', 'reason', '因为', 'because', '为什么', 'why']
        rationale = []
        
        lines = content.split('\n')
        for line in lines:
            if any(indicator in line.lower() for indicator in rationale_indicators):
                if len(line.strip()) > 10:
                    rationale.append(line.strip())
        
        return rationale
    
    def _extract_context(self, content: str) -> List[str]:
        """提取上下文信息"""
        context_indicators = ['背景', 'background', '上下文', 'context', '场景', 'scenario']
        context = []
        
        lines = content.split('\n')
        for line in lines:
            if any(indicator in line.lower() for indicator in context_indicators):
                if len(line.strip()) > 10:
                    context.append(line.strip())
        
        return context
    
    def _find_matching_items(self, source_items: List[str], target_items: List[str]) -> List[str]:
        """找到匹配的项目"""
        matched = []
        for source_item in source_items:
            for target_item in target_items:
                if difflib.SequenceMatcher(None, source_item.lower(), target_item.lower()).ratio() > 0.8:
                    matched.append(source_item)
                    break
        return matched
    
    def _split_into_chunks(self, content: str, chunk_size: int = 500) -> List[str]:
        """将内容分割成块"""
        paragraphs = content.split('\n\n')
        chunks = []
        current_chunk = ""
        
        for paragraph in paragraphs:
            if len(current_chunk) + len(paragraph) <= chunk_size:
                current_chunk += paragraph + "\n\n"
            else:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                current_chunk = paragraph + "\n\n"
        
        if current_chunk:
            chunks.append(current_chunk.strip())
        
        return chunks
    
    def _identify_coverage_gaps(self, source_content: str, coverage_analysis: Dict[str, Any], target_index: Dict[str, Any]) -> List[Dict[str, Any]]:
        """识别覆盖盲区"""
        gaps = []
        
        # 内容覆盖盲区
        if coverage_analysis['content_coverage']['uncovered_content']:
            gaps.append({
                'type': 'content_gap',
                'severity': 'high',
                'description': f"发现 {len(coverage_analysis['content_coverage']['uncovered_content'])} 个未覆盖内容段落",
                'details': coverage_analysis['content_coverage']['uncovered_content'][:3]  # 只保存前3个
            })
        
        # 语义覆盖盲区
        missing_keywords = coverage_analysis['semantic_coverage']['missing_keywords']
        if missing_keywords:
            gaps.append({
                'type': 'semantic_gap',
                'severity': 'medium',
                'description': f"缺失关键词: {len(missing_keywords)}个",
                'details': missing_keywords[:10]  # 只保存前10个
            })
        
        # 历史信息盲区
        historical_coverage = coverage_analysis['historical_coverage']
        if historical_coverage['missing_decisions']:
            gaps.append({
                'type': 'historical_gap',
                'severity': 'critical',
                'description': f"缺失决策记录: {len(historical_coverage['missing_decisions'])}个",
                'details': historical_coverage['missing_decisions'][:3]
            })
        
        return gaps
    
    def _assess_deletion_safety(self, coverage_result: Dict[str, Any]) -> Dict[str, Any]:
        """评估删除安全性"""
        safety_assessment = {
            'safety_level': 'unknown',
            'safety_score': 0.0,
            'risks': [],
            'requirements': []
        }
        
        coverage_analysis = coverage_result['coverage_analysis']
        thresholds = coverage_result['coverage_thresholds']
        risk_level = coverage_result['risk_level']
        
        # 计算各维度安全评分
        content_safe = coverage_analysis['content_coverage']['overall_score'] >= thresholds['content']
        semantic_safe = coverage_analysis['semantic_coverage']['overall_score'] >= thresholds['semantic']
        metadata_safe = coverage_analysis['metadata_coverage']['overall_score'] >= thresholds['metadata']
        historical_safe = coverage_analysis['historical_coverage']['overall_score'] >= thresholds['historical']
        
        safety_scores = [
            coverage_analysis['content_coverage']['overall_score'] / thresholds['content'],
            coverage_analysis['semantic_coverage']['overall_score'] / thresholds['semantic'], 
            coverage_analysis['metadata_coverage']['overall_score'] / thresholds['metadata'],
            coverage_analysis['historical_coverage']['overall_score'] / thresholds['historical']
        ]
        
        safety_assessment['safety_score'] = min(safety_scores)  # 取最低分作为安全分数
        
        # 确定安全等级
        if all([content_safe, semantic_safe, metadata_safe, historical_safe]):
            safety_assessment['safety_level'] = 'safe'
        elif safety_assessment['safety_score'] >= 0.9:
            safety_assessment['safety_level'] = 'mostly_safe'
        elif safety_assessment['safety_score'] >= 0.8:
            safety_assessment['safety_level'] = 'caution'
        else:
            safety_assessment['safety_level'] = 'unsafe'
        
        # 识别具体风险
        if not content_safe:
            safety_assessment['risks'].append(f"内容覆盖率不足: {coverage_analysis['content_coverage']['overall_score']:.2%} < {thresholds['content']:.2%}")
        if not semantic_safe:
            safety_assessment['risks'].append(f"语义覆盖率不足: {coverage_analysis['semantic_coverage']['overall_score']:.2%} < {thresholds['semantic']:.2%}")
        if not metadata_safe:
            safety_assessment['risks'].append(f"元数据覆盖率不足: {coverage_analysis['metadata_coverage']['overall_score']:.2%} < {thresholds['metadata']:.2%}")
        if not historical_safe:
            safety_assessment['risks'].append(f"历史信息覆盖率不足: {coverage_analysis['historical_coverage']['overall_score']:.2%} < {thresholds['historical']:.2%}")
        
        # 生成安全要求
        if risk_level in ['critical', 'high']:
            safety_assessment['requirements'].append("需要人工审核确认")
        if coverage_result['coverage_gaps']:
            safety_assessment['requirements'].append("需要填补覆盖盲区")
        if safety_assessment['safety_level'] in ['unsafe', 'caution']:
            safety_assessment['requirements'].append("需要延长隔离期")
        
        return safety_assessment
    
    def _determine_deletion_recommendation(self, coverage_result: Dict[str, Any]) -> str:
        """确定删除建议"""
        safety_level = coverage_result['safety_assessment']['safety_level']
        risk_level = coverage_result['risk_level']
        
        if safety_level == 'safe' and risk_level in ['low', 'medium']:
            return 'approved'
        elif safety_level == 'mostly_safe' and risk_level != 'critical':
            return 'approved_with_monitoring'
        elif safety_level == 'caution':
            return 'extended_quarantine'
        else:
            return 'blocked'
    
    def _generate_coverage_statistics(self, document_coverage: List[Dict[str, Any]]) -> Dict[str, Any]:
        """生成覆盖率统计"""
        if not document_coverage:
            return {}
        
        stats = {
            'total_documents': len(document_coverage),
            'coverage_summary': {
                'content': {'scores': [], 'average': 0.0},
                'semantic': {'scores': [], 'average': 0.0},
                'metadata': {'scores': [], 'average': 0.0},
                'historical': {'scores': [], 'average': 0.0}
            },
            'safety_levels': defaultdict(int),
            'deletion_recommendations': defaultdict(int),
            'risk_levels': defaultdict(int)
        }
        
        for doc_coverage in document_coverage:
            if 'coverage_analysis' not in doc_coverage:
                continue
            
            coverage = doc_coverage['coverage_analysis']
            
            # 收集覆盖率分数
            stats['coverage_summary']['content']['scores'].append(coverage['content_coverage']['overall_score'])
            stats['coverage_summary']['semantic']['scores'].append(coverage['semantic_coverage']['overall_score'])
            stats['coverage_summary']['metadata']['scores'].append(coverage['metadata_coverage']['overall_score'])
            stats['coverage_summary']['historical']['scores'].append(coverage['historical_coverage']['overall_score'])
            
            # 统计安全等级
            safety_level = doc_coverage.get('safety_assessment', {}).get('safety_level', 'unknown')
            stats['safety_levels'][safety_level] += 1
            
            # 统计删除建议
            recommendation = doc_coverage.get('deletion_recommendation', 'pending')
            stats['deletion_recommendations'][recommendation] += 1
            
            # 统计风险等级
            risk_level = doc_coverage.get('risk_level', 'unknown')
            stats['risk_levels'][risk_level] += 1
        
        # 计算平均值
        for coverage_type in stats['coverage_summary']:
            scores = stats['coverage_summary'][coverage_type]['scores']
            if scores:
                stats['coverage_summary'][coverage_type]['average'] = sum(scores) / len(scores)
        
        return dict(stats)
    
    def _assess_coverage_risks(self, document_coverage: List[Dict[str, Any]]) -> Dict[str, Any]:
        """评估覆盖风险"""
        risk_assessment = {
            'overall_risk_level': 'low',
            'high_risk_documents': [],
            'critical_gaps': [],
            'systemic_issues': []
        }
        
        high_risk_count = 0
        critical_gaps_count = 0
        
        for doc_coverage in document_coverage:
            if doc_coverage.get('safety_assessment', {}).get('safety_level') in ['unsafe', 'caution']:
                high_risk_count += 1
                risk_assessment['high_risk_documents'].append({
                    'path': doc_coverage['source_path'],
                    'safety_level': doc_coverage.get('safety_assessment', {}).get('safety_level'),
                    'risks': doc_coverage.get('safety_assessment', {}).get('risks', [])
                })
            
            gaps = doc_coverage.get('coverage_gaps', [])
            critical_gaps = [gap for gap in gaps if gap.get('severity') == 'critical']
            if critical_gaps:
                critical_gaps_count += 1
                risk_assessment['critical_gaps'].extend(critical_gaps)
        
        # 评估总体风险等级
        total_docs = len(document_coverage)
        high_risk_ratio = high_risk_count / total_docs if total_docs > 0 else 0
        
        if high_risk_ratio > 0.2:  # 超过20%为高风险
            risk_assessment['overall_risk_level'] = 'high'
        elif high_risk_ratio > 0.1:  # 超过10%为中等风险
            risk_assessment['overall_risk_level'] = 'medium'
        else:
            risk_assessment['overall_risk_level'] = 'low'
        
        # 识别系统性问题
        if critical_gaps_count > total_docs * 0.15:
            risk_assessment['systemic_issues'].append("决策记录覆盖不足问题普遍存在")
        
        return risk_assessment
    
    def _generate_deletion_recommendations(self, document_coverage: List[Dict[str, Any]]) -> Dict[str, Any]:
        """生成删除建议"""
        recommendations = {
            'approved': [],
            'approved_with_monitoring': [],
            'extended_quarantine': [],
            'blocked': [],
            'processing_summary': {}
        }
        
        for doc_coverage in document_coverage:
            recommendation = doc_coverage.get('deletion_recommendation', 'pending')
            if recommendation in recommendations:
                recommendations[recommendation].append({
                    'path': doc_coverage['source_path'],
                    'risk_level': doc_coverage['risk_level'],
                    'safety_score': doc_coverage.get('safety_assessment', {}).get('safety_score', 0.0),
                    'requirements': doc_coverage.get('safety_assessment', {}).get('requirements', [])
                })
        
        # 生成处理摘要
        total = len(document_coverage)
        recommendations['processing_summary'] = {
            'total_documents': total,
            'can_delete_immediately': len(recommendations['approved']),
            'can_delete_with_monitoring': len(recommendations['approved_with_monitoring']),
            'need_extended_review': len(recommendations['extended_quarantine']),
            'deletion_blocked': len(recommendations['blocked']),
            'immediate_deletion_rate': len(recommendations['approved']) / total if total > 0 else 0,
            'total_safe_deletion_rate': (len(recommendations['approved']) + len(recommendations['approved_with_monitoring'])) / total if total > 0 else 0
        }
        
        return recommendations
    
    def _generate_protection_measures(self, document_coverage: List[Dict[str, Any]]) -> Dict[str, Any]:
        """生成保护措施"""
        protection = {
            'backup_requirements': [],
            'monitoring_requirements': [],
            'rollback_preparations': [],
            'special_procedures': []
        }
        
        for doc_coverage in document_coverage:
            doc_path = doc_coverage['source_path']
            risk_level = doc_coverage['risk_level']
            safety_level = doc_coverage.get('safety_assessment', {}).get('safety_level', 'unknown')
            
            # 备份要求
            if risk_level in ['critical', 'high']:
                protection['backup_requirements'].append({
                    'path': doc_path,
                    'type': 'full_backup_with_metadata',
                    'retention': '90_days'
                })
            elif risk_level == 'medium':
                protection['backup_requirements'].append({
                    'path': doc_path,
                    'type': 'standard_backup',
                    'retention': '30_days'
                })
            
            # 监控要求
            if safety_level in ['mostly_safe', 'caution']:
                protection['monitoring_requirements'].append({
                    'path': doc_path,
                    'monitoring_period': '7_days',
                    'check_frequency': 'daily'
                })
            elif safety_level == 'unsafe':
                protection['monitoring_requirements'].append({
                    'path': doc_path,
                    'monitoring_period': '14_days',
                    'check_frequency': 'twice_daily'
                })
            
            # 回滚准备
            if doc_coverage.get('coverage_gaps'):
                protection['rollback_preparations'].append({
                    'path': doc_path,
                    'quick_rollback': True,
                    'reason': 'coverage_gaps_detected'
                })
            
            # 特殊程序
            requirements = doc_coverage.get('safety_assessment', {}).get('requirements', [])
            if 'manual_review_required' in requirements:
                protection['special_procedures'].append({
                    'path': doc_path,
                    'procedure': 'manual_expert_review',
                    'required_approvers': 2
                })
        
        return protection
    
    def save_analysis_results(self, analysis_results: Dict[str, Any]):
        """保存分析结果"""
        print("💾 保存智能覆盖率分析结果...")
        
        # 保存完整分析结果
        with open(self.output_dir / "intelligent_coverage_analysis.json", 'w', encoding='utf-8') as f:
            json.dump(analysis_results, f, ensure_ascii=False, indent=2)
        
        # 生成人类可读报告
        self._generate_coverage_report(analysis_results)
        
        print(f"  📁 分析结果已保存到: {self.output_dir}")
    
    def _generate_coverage_report(self, analysis_results: Dict[str, Any]):
        """生成覆盖率报告"""
        stats = analysis_results.get('overall_statistics', {})
        risks = analysis_results.get('risk_assessment', {})
        recommendations = analysis_results.get('deletion_recommendations', {})
        
        report = f"""# 智能覆盖率分析报告

> **分析时间**: {analysis_results['metadata']['analysis_timestamp']}  
> **源目录**: {analysis_results['metadata']['source_directory']}  
> **目标目录**: {analysis_results['metadata']['target_directory']}

## 📊 分析统计

- **分析文档总数**: {analysis_results['metadata']['total_source_documents']}
- **成功分析**: {analysis_results['metadata']['analyzed_documents']}
- **分析失败**: {analysis_results['metadata']['failed_analyses']}

## 📈 覆盖率概况

### 平均覆盖率
- **内容覆盖率**: {stats.get('coverage_summary', {}).get('content', {}).get('average', 0):.1%}
- **语义覆盖率**: {stats.get('coverage_summary', {}).get('semantic', {}).get('average', 0):.1%}
- **元数据覆盖率**: {stats.get('coverage_summary', {}).get('metadata', {}).get('average', 0):.1%}
- **历史信息覆盖率**: {stats.get('coverage_summary', {}).get('historical', {}).get('average', 0):.1%}

### 安全等级分布
"""
        
        for level, count in stats.get('safety_levels', {}).items():
            report += f"- **{level}**: {count} 个文档\n"
        
        report += f"""

## 🚨 风险评估

- **总体风险等级**: {risks.get('overall_risk_level', 'unknown').upper()}
- **高风险文档**: {len(risks.get('high_risk_documents', []))} 个
- **关键覆盖盲区**: {len(risks.get('critical_gaps', []))} 个

## 📋 删除建议摘要

### 处理统计
- **可立即删除**: {recommendations.get('processing_summary', {}).get('can_delete_immediately', 0)} 个
- **监控后删除**: {recommendations.get('processing_summary', {}).get('can_delete_with_monitoring', 0)} 个
- **需延长审查**: {recommendations.get('processing_summary', {}).get('need_extended_review', 0)} 个
- **阻止删除**: {recommendations.get('processing_summary', {}).get('deletion_blocked', 0)} 个

### 删除效率
- **立即删除率**: {recommendations.get('processing_summary', {}).get('immediate_deletion_rate', 0):.1%}
- **总体安全删除率**: {recommendations.get('processing_summary', {}).get('total_safe_deletion_rate', 0):.1%}

## ⚠️ 需要特别关注的文档

### 阻止删除的文档
"""
        
        for doc in recommendations.get('blocked', [])[:10]:
            report += f"- `{doc['path']}` (风险: {doc['risk_level']}, 安全分: {doc['safety_score']:.2f})\n"
        
        if len(recommendations.get('blocked', [])) > 10:
            report += f"... 还有 {len(recommendations.get('blocked', [])) - 10} 个文档\n"
        
        report += f"""

### 需要人工审查的文档
"""
        
        for doc in recommendations.get('extended_quarantine', [])[:10]:
            report += f"- `{doc['path']}` (风险: {doc['risk_level']})\n"
        
        if len(recommendations.get('extended_quarantine', [])) > 10:
            report += f"... 还有 {len(recommendations.get('extended_quarantine', [])) - 10} 个文档\n"
        
        report += f"""

## 🛡️ 推荐保护措施

- **完整备份文档**: {len(analysis_results.get('protection_measures', {}).get('backup_requirements', []))} 个
- **需要监控文档**: {len(analysis_results.get('protection_measures', {}).get('monitoring_requirements', []))} 个
- **快速回滚准备**: {len(analysis_results.get('protection_measures', {}).get('rollback_preparations', []))} 个
- **特殊程序文档**: {len(analysis_results.get('protection_measures', {}).get('special_procedures', []))} 个

---

**详细数据**: `intelligent_coverage_analysis.json`
"""
        
        with open(self.output_dir / "COVERAGE_ANALYSIS_REPORT.md", 'w', encoding='utf-8') as f:
            f.write(report)


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="智能覆盖率分析器")
    parser.add_argument('--source', default='docs', help='源文档目录 (默认: docs)')
    parser.add_argument('--target', default='docs_vnext', help='目标文档目录 (默认: docs_vnext)')
    args = parser.parse_args()
    
    print("🧠 启动智能覆盖率分析器...")
    print("=" * 60)
    
    analyzer = IntelligentCoverageAnalyzer(args.source, args.target)
    
    try:
        # 执行覆盖率分析
        analysis_results = analyzer.analyze_comprehensive_coverage()
        
        # 保存结果
        analyzer.save_analysis_results(analysis_results)
        
        print("=" * 60)
        print("✅ 智能覆盖率分析完成!")
        print(f"📊 分析了 {analysis_results['metadata']['analyzed_documents']} 个文档")
        
        stats = analysis_results.get('overall_statistics', {})
        avg_content_coverage = stats.get('coverage_summary', {}).get('content', {}).get('average', 0)
        print(f"📈 平均内容覆盖率: {avg_content_coverage:.1%}")
        
        recommendations = analysis_results.get('deletion_recommendations', {})
        safe_deletion_rate = recommendations.get('processing_summary', {}).get('total_safe_deletion_rate', 0)
        print(f"🔒 安全删除率: {safe_deletion_rate:.1%}")
        
        blocked_count = len(recommendations.get('blocked', []))
        if blocked_count > 0:
            print(f"⚠️  发现 {blocked_count} 个文档阻止删除，需要人工处理")
        
        print(f"📁 详细报告: {OUTPUT_DIR / 'COVERAGE_ANALYSIS_REPORT.md'}")
        
    except Exception as e:
        print(f"❌ 覆盖率分析失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()