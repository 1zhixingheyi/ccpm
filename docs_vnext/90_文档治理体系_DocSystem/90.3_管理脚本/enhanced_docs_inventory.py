#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
增强版文档清单系统 - Phase 1+: 综合文档分析

功能:
1. 创建包含元数据、依赖、风险等级的综合文档清单
2. 评估每个文档的保存价值和处理策略
3. 生成分类处理建议和优先级排序
4. 支持增量更新和缓存机制

使用:
  python scripts/enhanced_docs_inventory.py [--incremental]
"""
from __future__ import annotations

import json
import hashlib
import re
from pathlib import Path
from typing import Dict, List, Any, Optional, Set
from datetime import datetime
import yaml
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[4]  # 回到项目根目录
OUTPUT_DIR = ROOT / "docs" / "dedup" / "enhanced_inventory"
CACHE_FILE = OUTPUT_DIR / "inventory_cache.json"


class EnhancedDocumentInventory:
    """增强版文档清单系统"""
    
    def __init__(self, incremental: bool = False):
        self.root = ROOT
        self.output_dir = OUTPUT_DIR
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.incremental = incremental
        
        # 加载缓存
        self.cache = self._load_cache() if incremental else {}
        
        # 风险关键词
        self.risk_keywords = {
            'critical': ['CRITICAL', 'IMPORTANT', 'BREAKING', 'DEPRECATED', '重要', '关键', '废弃'],
            'decision': ['ADR', 'DECISION', 'RFC', 'PROPOSAL', '决策', '方案', '选择'],
            'architecture': ['ARCHITECTURE', 'DESIGN', '架构', '设计', '模块', '组件'],
            'process': ['WORKFLOW', 'PROCESS', 'PROCEDURE', '流程', '步骤', '规范'],
            'historical': ['CHANGELOG', 'HISTORY', 'MIGRATION', '历史', '变更', '迁移']
        }
        
        # 文档类型模式
        self.doc_type_patterns = {
            'readme': r'README|index|首页|说明',
            'guide': r'guide|tutorial|manual|指南|教程|手册',
            'api': r'api|interface|接口|API',
            'config': r'config|setting|配置|设置',
            'spec': r'spec|specification|规格|规范',
            'example': r'example|demo|sample|示例|演示',
            'test': r'test|测试|验证',
            'deployment': r'deploy|部署|发布',
            'troubleshoot': r'trouble|problem|issue|问题|故障'
        }
    
    def _load_cache(self) -> Dict[str, Any]:
        """加载缓存"""
        if CACHE_FILE.exists():
            try:
                with open(CACHE_FILE, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                print(f"⚠️  缓存加载失败: {e}")
        return {}
    
    def _save_cache(self, cache_data: Dict[str, Any]):
        """保存缓存"""
        try:
            with open(CACHE_FILE, 'w', encoding='utf-8') as f:
                json.dump(cache_data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"⚠️  缓存保存失败: {e}")
    
    def create_comprehensive_inventory(self) -> Dict[str, Any]:
        """创建综合文档清单"""
        print("📋 创建增强版文档清单...")
        
        inventory = {
            'metadata': {
                'created_at': datetime.now().isoformat(),
                'analysis_type': 'enhanced_comprehensive',
                'incremental': self.incremental,
                'total_files': 0,
                'processed_files': 0,
                'cached_files': 0
            },
            'documents': [],
            'statistics': {},
            'categories': defaultdict(list),
            'risk_levels': defaultdict(list),
            'recommendations': {}
        }
        
        # 扫描所有文档
        md_files = list(self.root.rglob("*.md"))
        inventory['metadata']['total_files'] = len(md_files)
        
        processed_count = 0
        cached_count = 0
        
        for md_file in md_files:
            relative_path = str(md_file.relative_to(self.root))
            
            # 检查是否可以使用缓存
            if self.incremental and self._can_use_cache(md_file, relative_path):
                doc_info = self.cache['documents'].get(relative_path)
                if doc_info:
                    cached_count += 1
                    inventory['documents'].append(doc_info)
                    continue
            
            # 处理文档
            try:
                doc_info = self._analyze_document_comprehensive(md_file)
                inventory['documents'].append(doc_info)
                processed_count += 1
                
                if processed_count % 50 == 0:
                    print(f"  📄 已处理: {processed_count}/{len(md_files)}")
                    
            except Exception as e:
                print(f"  ❌ 处理失败 {relative_path}: {e}")
        
        inventory['metadata']['processed_files'] = processed_count
        inventory['metadata']['cached_files'] = cached_count
        
        # 生成统计信息
        inventory['statistics'] = self._generate_statistics(inventory['documents'])
        
        # 分类整理
        inventory['categories'], inventory['risk_levels'] = self._categorize_documents(inventory['documents'])
        
        # 生成处理建议
        inventory['recommendations'] = self._generate_processing_recommendations(inventory)
        
        print(f"  ✅ 清单创建完成: {len(inventory['documents'])} 个文档")
        print(f"     - 新处理: {processed_count}, 缓存: {cached_count}")
        
        return inventory
    
    def _can_use_cache(self, file_path: Path, relative_path: str) -> bool:
        """检查是否可以使用缓存"""
        if relative_path not in self.cache.get('documents', {}):
            return False
        
        cached_info = self.cache['documents'][relative_path]
        current_mtime = file_path.stat().st_mtime
        cached_mtime = cached_info.get('file_mtime', 0)
        
        return abs(current_mtime - cached_mtime) < 1  # 1秒误差范围内
    
    def _analyze_document_comprehensive(self, file_path: Path) -> Dict[str, Any]:
        """综合分析单个文档"""
        relative_path = str(file_path.relative_to(self.root))
        
        try:
            content = file_path.read_text(encoding='utf-8')
            stat_info = file_path.stat()
            
            # 基础信息
            doc_info = {
                'path': relative_path,
                'filename': file_path.name,
                'directory': str(file_path.parent.relative_to(self.root)),
                'size': stat_info.st_size,
                'created': datetime.fromtimestamp(stat_info.st_ctime).isoformat(),
                'modified': datetime.fromtimestamp(stat_info.st_mtime).isoformat(),
                'file_mtime': stat_info.st_mtime,
                'content_hash': hashlib.md5(content.encode()).hexdigest()
            }
            
            # 内容分析
            doc_info.update(self._analyze_content(content))
            
            # 元数据提取
            doc_info.update(self._extract_metadata(content))
            
            # 依赖关系分析
            doc_info['dependencies'] = self._analyze_document_dependencies(content, file_path)
            
            # 历史价值评估
            doc_info['historical_value'] = self._assess_historical_value(file_path, content)
            
            # 风险等级计算
            doc_info['risk_assessment'] = self._calculate_risk_level(file_path, content)
            
            # 文档类型分类
            doc_info['document_type'] = self._classify_document_type(file_path.name, content)
            
            # 保存建议
            doc_info['preservation_strategy'] = self._determine_preservation_strategy(doc_info)
            
            return doc_info
            
        except Exception as e:
            return {
                'path': relative_path,
                'error': str(e),
                'status': 'failed_to_analyze',
                'risk_assessment': {'level': 'unknown', 'score': 0}
            }
    
    def _analyze_content(self, content: str) -> Dict[str, Any]:
        """分析文档内容"""
        lines = content.split('\n')
        
        # 提取标题
        title = self._extract_title(content)
        
        # 章节分析
        sections = self._extract_sections(content)
        
        # 链接分析
        internal_links, external_links = self._extract_links(content)
        
        # 代码块分析
        code_blocks = len(re.findall(r'```', content)) // 2
        
        # 表格分析
        tables = len(re.findall(r'^\|.*\|$', content, re.MULTILINE))
        
        # 图片分析
        images = len(re.findall(r'!\[.*?\]\(.*?\)', content))
        
        return {
            'title': title,
            'word_count': len(content.split()),
            'line_count': len(lines),
            'section_count': len(sections),
            'sections': sections[:10],  # 只保存前10个章节
            'internal_links_count': len(internal_links),
            'external_links_count': len(external_links),
            'internal_links': internal_links[:5],  # 只保存前5个链接
            'code_blocks_count': code_blocks,
            'tables_count': tables,
            'images_count': images,
            'has_yaml_frontmatter': content.startswith('---\n'),
            'content_density': len(content.strip()) / max(len(lines), 1)  # 每行平均字符数
        }
    
    def _extract_title(self, content: str) -> str:
        """提取文档标题"""
        # YAML front matter中的title
        yaml_match = re.search(r'^---\n(.*?)\n---', content, re.DOTALL)
        if yaml_match:
            try:
                yaml_content = yaml.safe_load(yaml_match.group(1))
                if isinstance(yaml_content, dict) and 'title' in yaml_content:
                    return yaml_content['title']
            except:
                pass
        
        # 第一个一级标题
        h1_match = re.search(r'^#\s+(.+)$', content, re.MULTILINE)
        if h1_match:
            return h1_match.group(1).strip()
        
        return "未命名文档"
    
    def _extract_sections(self, content: str) -> List[Dict[str, Any]]:
        """提取章节信息"""
        sections = []
        lines = content.split('\n')
        
        for i, line in enumerate(lines):
            match = re.match(r'^(#{2,6})\s+(.+)$', line)
            if match:
                level = len(match.group(1))
                title = match.group(2).strip()
                sections.append({
                    'level': level,
                    'title': title,
                    'line': i + 1
                })
        
        return sections
    
    def _extract_links(self, content: str) -> tuple[List[str], List[str]]:
        """提取内部和外部链接"""
        internal_links = []
        external_links = []
        
        # Markdown链接模式
        links = re.findall(r'\[([^\]]*)\]\(([^)]+)\)', content)
        
        for link_text, link_url in links:
            if link_url.startswith('http'):
                external_links.append(link_url)
            elif link_url.endswith('.md') or '/' in link_url:
                internal_links.append(link_url)
        
        return internal_links, external_links
    
    def _extract_metadata(self, content: str) -> Dict[str, Any]:
        """提取YAML前置元数据"""
        metadata = {}
        
        yaml_match = re.search(r'^---\n(.*?)\n---', content, re.DOTALL)
        if yaml_match:
            try:
                yaml_content = yaml.safe_load(yaml_match.group(1))
                if isinstance(yaml_content, dict):
                    metadata = {
                        'yaml_metadata': yaml_content,
                        'has_author': 'author' in yaml_content,
                        'has_date': any(key in yaml_content for key in ['date', 'created', 'updated']),
                        'has_tags': 'tags' in yaml_content,
                        'has_category': 'category' in yaml_content or 'categories' in yaml_content
                    }
            except Exception as e:
                metadata['yaml_parse_error'] = str(e)
        
        return metadata
    
    def _analyze_document_dependencies(self, content: str, file_path: Path) -> Dict[str, Any]:
        """分析文档依赖关系"""
        dependencies = {
            'references_to': [],  # 该文档引用的其他文档
            'referenced_by': [],  # 引用该文档的其他文档 (需要全局分析才能确定)
            'has_includes': False,
            'has_code_refs': False
        }
        
        # 查找文档引用
        doc_refs = re.findall(r'\[([^\]]*)\]\(([^)]+\.md)\)', content)
        for link_text, link_path in doc_refs:
            dependencies['references_to'].append({
                'text': link_text,
                'path': link_path,
                'type': 'markdown_link'
            })
        
        # 查找包含语句
        if re.search(r'{%\s*include\s+', content) or re.search(r'{{.*}}', content):
            dependencies['has_includes'] = True
        
        # 查找代码引用
        if re.search(r'```\w*\n.*?```', content, re.DOTALL):
            dependencies['has_code_refs'] = True
        
        return dependencies
    
    def _assess_historical_value(self, file_path: Path, content: str) -> Dict[str, Any]:
        """评估历史价值"""
        historical_value = {
            'score': 0,
            'factors': [],
            'category': 'normal'
        }
        
        filename = file_path.name.upper()
        content_upper = content.upper()
        
        # 特殊文件类型评分
        special_files = {
            'README': 5, 'CHANGELOG': 4, 'HISTORY': 3, 
            'MIGRATION': 3, 'ADR': 4, 'ARCHITECTURE': 3,
            'INDEX': 2, 'MAIN': 2, 'INTRO': 2
        }
        
        for special, score in special_files.items():
            if special in filename:
                historical_value['score'] += score
                historical_value['factors'].append(f"特殊文件类型: {special}")
        
        # 关键词评分
        for category, keywords in self.risk_keywords.items():
            matches = [kw for kw in keywords if kw in filename or kw in content]
            if matches:
                historical_value['score'] += len(matches)
                historical_value['factors'].append(f"{category}: {', '.join(matches[:3])}")
        
        # 长度因素(长文档通常更重要)
        if len(content) > 5000:
            historical_value['score'] += 2
            historical_value['factors'].append("长文档 (>5000字符)")
        elif len(content) > 1000:
            historical_value['score'] += 1
            historical_value['factors'].append("中等长度文档")
        
        # 确定类别
        if historical_value['score'] >= 8:
            historical_value['category'] = 'critical'
        elif historical_value['score'] >= 4:
            historical_value['category'] = 'important'
        elif historical_value['score'] >= 2:
            historical_value['category'] = 'moderate'
        else:
            historical_value['category'] = 'normal'
        
        return historical_value
    
    def _calculate_risk_level(self, file_path: Path, content: str) -> Dict[str, Any]:
        """计算风险等级"""
        risk_assessment = {
            'level': 'low',
            'score': 0,
            'factors': [],
            'safety_concerns': []
        }
        
        # 基于历史价值的风险评分
        historical_value = self._assess_historical_value(file_path, content)
        risk_assessment['score'] += historical_value['score']
        
        # 依赖关系风险
        dependencies = self._analyze_document_dependencies(content, file_path)
        if len(dependencies['references_to']) > 0:
            risk_assessment['score'] += len(dependencies['references_to'])
            risk_assessment['factors'].append(f"引用其他文档: {len(dependencies['references_to'])}个")
        
        # 文件位置风险(根目录文件通常更重要)
        depth = len(file_path.parts) - len(self.root.parts)
        if depth <= 2:  # 根目录或一级子目录
            risk_assessment['score'] += 3
            risk_assessment['factors'].append("位于项目根目录或重要目录")
        
        # 确定风险等级
        if risk_assessment['score'] >= 10:
            risk_assessment['level'] = 'critical'
            risk_assessment['safety_concerns'].append("删除前必须确认100%覆盖")
        elif risk_assessment['score'] >= 6:
            risk_assessment['level'] = 'high'
            risk_assessment['safety_concerns'].append("需要仔细验证覆盖情况")
        elif risk_assessment['score'] >= 3:
            risk_assessment['level'] = 'medium'
            risk_assessment['safety_concerns'].append("建议进行人工审核")
        else:
            risk_assessment['level'] = 'low'
        
        return risk_assessment
    
    def _classify_document_type(self, filename: str, content: str) -> Dict[str, Any]:
        """分类文档类型"""
        doc_type = {
            'primary_type': 'general',
            'secondary_types': [],
            'confidence': 0.0
        }
        
        filename_upper = filename.upper()
        content_sample = content[:1000].upper()  # 只检查前1000字符
        
        type_scores = {}
        
        for doc_type_name, pattern in self.doc_type_patterns.items():
            score = 0
            
            # 文件名匹配
            if re.search(pattern, filename_upper, re.IGNORECASE):
                score += 3
            
            # 内容匹配
            if re.search(pattern, content_sample, re.IGNORECASE):
                score += 1
            
            if score > 0:
                type_scores[doc_type_name] = score
        
        if type_scores:
            # 确定主要类型
            primary_type = max(type_scores.items(), key=lambda x: x[1])
            doc_type['primary_type'] = primary_type[0]
            doc_type['confidence'] = min(primary_type[1] / 4.0, 1.0)  # 标准化到0-1
            
            # 确定次要类型
            doc_type['secondary_types'] = [
                doc_type_name for doc_type_name, score in type_scores.items()
                if score >= 1 and doc_type_name != doc_type['primary_type']
            ]
        
        return doc_type
    
    def _determine_preservation_strategy(self, doc_info: Dict[str, Any]) -> Dict[str, Any]:
        """确定保存策略"""
        strategy = {
            'action': 'standard',  # standard, careful, critical, archive_only
            'priority': 'normal',  # critical, high, normal, low
            'special_handling': [],
            'estimated_coverage_threshold': 0.98
        }
        
        risk_level = doc_info.get('risk_assessment', {}).get('level', 'low')
        historical_category = doc_info.get('historical_value', {}).get('category', 'normal')
        doc_type = doc_info.get('document_type', {}).get('primary_type', 'general')
        
        # 基于风险等级确定策略
        if risk_level == 'critical':
            strategy['action'] = 'critical'
            strategy['priority'] = 'critical'
            strategy['estimated_coverage_threshold'] = 1.0  # 要求100%覆盖
            strategy['special_handling'].append('manual_review_required')
            strategy['special_handling'].append('backup_before_processing')
            
        elif risk_level == 'high':
            strategy['action'] = 'careful'
            strategy['priority'] = 'high'
            strategy['estimated_coverage_threshold'] = 0.99
            strategy['special_handling'].append('extended_quarantine')
            
        elif risk_level == 'medium':
            strategy['action'] = 'careful'
            strategy['priority'] = 'normal'
            strategy['estimated_coverage_threshold'] = 0.98
        
        # 基于文档类型调整
        if doc_type in ['readme', 'guide', 'api']:
            strategy['priority'] = 'high' if strategy['priority'] == 'normal' else strategy['priority']
            strategy['special_handling'].append('user_facing_document')
        
        # 基于历史价值调整
        if historical_category in ['critical', 'important']:
            strategy['special_handling'].append('historical_significance')
            if 'manual_review_required' not in strategy['special_handling']:
                strategy['special_handling'].append('manual_review_recommended')
        
        return strategy
    
    def _generate_statistics(self, documents: List[Dict[str, Any]]) -> Dict[str, Any]:
        """生成统计信息"""
        if not documents:
            return {}
        
        stats = {
            'total_documents': len(documents),
            'total_size': sum(doc.get('size', 0) for doc in documents),
            'total_words': sum(doc.get('word_count', 0) for doc in documents),
            'risk_levels': defaultdict(int),
            'document_types': defaultdict(int),
            'preservation_strategies': defaultdict(int),
            'historical_categories': defaultdict(int),
            'directories': defaultdict(int),
            'file_sizes': {'small': 0, 'medium': 0, 'large': 0, 'xlarge': 0}
        }
        
        for doc in documents:
            # 风险等级统计
            risk_level = doc.get('risk_assessment', {}).get('level', 'unknown')
            stats['risk_levels'][risk_level] += 1
            
            # 文档类型统计
            doc_type = doc.get('document_type', {}).get('primary_type', 'unknown')
            stats['document_types'][doc_type] += 1
            
            # 保存策略统计
            strategy = doc.get('preservation_strategy', {}).get('action', 'unknown')
            stats['preservation_strategies'][strategy] += 1
            
            # 历史价值统计
            historical = doc.get('historical_value', {}).get('category', 'unknown')
            stats['historical_categories'][historical] += 1
            
            # 目录统计
            directory = doc.get('directory', 'root')
            stats['directories'][directory] += 1
            
            # 文件大小统计
            size = doc.get('size', 0)
            if size < 1000:
                stats['file_sizes']['small'] += 1
            elif size < 10000:
                stats['file_sizes']['medium'] += 1
            elif size < 100000:
                stats['file_sizes']['large'] += 1
            else:
                stats['file_sizes']['xlarge'] += 1
        
        return dict(stats)
    
    def _categorize_documents(self, documents: List[Dict[str, Any]]) -> tuple[Dict[str, List], Dict[str, List]]:
        """分类整理文档"""
        categories = defaultdict(list)
        risk_levels = defaultdict(list)
        
        for doc in documents:
            doc_path = doc.get('path', 'unknown')
            
            # 按文档类型分类
            doc_type = doc.get('document_type', {}).get('primary_type', 'general')
            categories[f"type_{doc_type}"].append(doc_path)
            
            # 按保存策略分类
            strategy = doc.get('preservation_strategy', {}).get('action', 'standard')
            categories[f"strategy_{strategy}"].append(doc_path)
            
            # 按风险等级分类
            risk_level = doc.get('risk_assessment', {}).get('level', 'low')
            risk_levels[risk_level].append(doc_path)
            
            # 按目录分类
            directory = doc.get('directory', 'root').split('/')[0] if '/' in doc.get('directory', '') else doc.get('directory', 'root')
            categories[f"dir_{directory}"].append(doc_path)
        
        return dict(categories), dict(risk_levels)
    
    def _generate_processing_recommendations(self, inventory: Dict[str, Any]) -> Dict[str, Any]:
        """生成处理建议"""
        recommendations = {
            'immediate_actions': [],
            'processing_order': [],
            'special_attention': [],
            'automation_candidates': [],
            'manual_review_required': []
        }
        
        stats = inventory['statistics']
        
        # 立即行动建议
        if stats.get('risk_levels', {}).get('critical', 0) > 0:
            recommendations['immediate_actions'].append(
                f"发现 {stats['risk_levels']['critical']} 个关键风险文档，需要立即人工审核"
            )
        
        if stats.get('preservation_strategies', {}).get('critical', 0) > 0:
            recommendations['immediate_actions'].append(
                f"发现 {stats['preservation_strategies']['critical']} 个需要特殊处理的文档"
            )
        
        # 处理顺序建议
        recommendations['processing_order'] = [
            "1. 首先处理 critical 策略的文档(需要人工审核)",
            "2. 处理 careful 策略的文档(需要高覆盖率)",
            "3. 处理 standard 策略的文档(标准流程)",
            "4. 最后处理 archive_only 的文档"
        ]
        
        # 特别关注列表
        for doc in inventory['documents']:
            strategy = doc.get('preservation_strategy', {})
            if 'manual_review_required' in strategy.get('special_handling', []):
                recommendations['manual_review_required'].append(doc.get('path'))
            elif 'manual_review_recommended' in strategy.get('special_handling', []):
                recommendations['special_attention'].append(doc.get('path'))
            elif doc.get('risk_assessment', {}).get('level') == 'low':
                recommendations['automation_candidates'].append(doc.get('path'))
        
        return recommendations
    
    def save_inventory(self, inventory: Dict[str, Any]):
        """保存清单"""
        print("💾 保存增强版文档清单...")
        
        # 保存完整清单
        with open(self.output_dir / "enhanced_inventory.json", 'w', encoding='utf-8') as f:
            json.dump(inventory, f, ensure_ascii=False, indent=2)
        
        # 保存缓存(用于增量更新)
        cache_data = {
            'last_updated': inventory['metadata']['created_at'],
            'documents': {doc['path']: doc for doc in inventory['documents'] if 'error' not in doc}
        }
        self._save_cache(cache_data)
        
        # 生成人类可读报告
        self._generate_inventory_report(inventory)
        
        print(f"  📁 清单已保存到: {self.output_dir}")
    
    def _generate_inventory_report(self, inventory: Dict[str, Any]):
        """生成清单报告"""
        stats = inventory['statistics']
        
        report = f"""# 增强版文档清单报告

> **生成时间**: {inventory['metadata']['created_at']}  
> **分析模式**: {'增量更新' if self.incremental else '全量分析'}

## 📊 总体统计

- **文档总数**: {stats['total_documents']}
- **总文件大小**: {stats['total_size']:,} 字节 ({stats['total_size']/1024/1024:.1f} MB)
- **总字数**: {stats['total_words']:,}
- **处理文档**: {inventory['metadata']['processed_files']}
- **缓存文档**: {inventory['metadata']['cached_files']}

## 🎯 风险等级分布

"""
        
        for level, count in sorted(stats.get('risk_levels', {}).items()):
            percentage = count / stats['total_documents'] * 100
            report += f"- **{level.title()}**: {count} 个 ({percentage:.1f}%)\n"
        
        report += f"""

## 📁 文档类型分布

"""
        
        for doc_type, count in sorted(stats.get('document_types', {}).items(), key=lambda x: x[1], reverse=True)[:10]:
            report += f"- **{doc_type}**: {count} 个\n"
        
        report += f"""

## 🔧 处理策略分布

"""
        
        for strategy, count in sorted(stats.get('preservation_strategies', {}).items()):
            report += f"- **{strategy}**: {count} 个\n"
        
        report += f"""

## 📋 处理建议

### 立即行动
"""
        
        for action in inventory['recommendations']['immediate_actions']:
            report += f"- {action}\n"
        
        report += f"""

### 处理顺序
"""
        
        for order in inventory['recommendations']['processing_order']:
            report += f"{order}\n"
        
        report += f"""

### 需要人工审核 ({len(inventory['recommendations']['manual_review_required'])} 个)
"""
        
        for doc_path in inventory['recommendations']['manual_review_required'][:20]:
            report += f"- `{doc_path}`\n"
        
        if len(inventory['recommendations']['manual_review_required']) > 20:
            report += f"... 还有 {len(inventory['recommendations']['manual_review_required']) - 20} 个\n"
        
        report += f"""

---

**详细数据**: `enhanced_inventory.json`  
**缓存文件**: `inventory_cache.json`
"""
        
        with open(self.output_dir / "INVENTORY_REPORT.md", 'w', encoding='utf-8') as f:
            f.write(report)


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="创建增强版文档清单")
    parser.add_argument('--incremental', action='store_true', help='启用增量更新模式')
    args = parser.parse_args()
    
    print("📋 启动增强版文档清单系统...")
    print("=" * 60)
    
    inventory_system = EnhancedDocumentInventory(incremental=args.incremental)
    
    try:
        # 创建综合清单
        inventory = inventory_system.create_comprehensive_inventory()
        
        # 保存结果
        inventory_system.save_inventory(inventory)
        
        print("=" * 60)
        print("✅ 增强版文档清单创建完成!")
        print(f"📊 分析了 {inventory['metadata']['total_files']} 个文档")
        print(f"🔍 发现 {inventory['statistics']['risk_levels'].get('critical', 0)} 个关键风险文档")
        print(f"⚠️  需要人工审核 {len(inventory['recommendations']['manual_review_required'])} 个文档")
        print(f"📁 详细报告: {OUTPUT_DIR / 'INVENTORY_REPORT.md'}")
        
    except Exception as e:
        print(f"❌ 清单创建失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()