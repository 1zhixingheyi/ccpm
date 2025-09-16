#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MCP文档导入脚本 - 将docs_vnext文档自动导入知识图谱

功能:
1. 扫描docs_vnext目录结构
2. 解析每个.md文件的章节和内容  
3. 提取关键概念和技术术语
4. 自动创建知识图谱实体和关系

使用:
  python scripts/mcp_import_docs.py
"""
from __future__ import annotations

import json
import hashlib
import re
from pathlib import Path
from typing import Dict, List, Any, Optional
import yaml

# MCP导入 - 需要在项目中配置MCP服务器
try:
    from mcp__coaia_structural_memory import create_entities, create_relations
except ImportError:
    print("警告: MCP coaia-structural-memory 未配置，将生成模拟数据")
    create_entities = None
    create_relations = None


# 脚本位置: docs_vnext/90_文档治理体系_DocSystem/90.3_管理脚本/
# 需要往上3层到达项目根目录
ROOT = Path(__file__).resolve().parents[3]
DOCS_VNEXT = ROOT / "docs_vnext"
OUTPUT_DIR = ROOT / "docs" / "dedup" / "mcp_integration"


class DocumentParser:
    """文档解析器"""
    
    def __init__(self):
        self.entities = []
        self.relations = []
        
    def parse_markdown(self, file_path: Path) -> Dict[str, Any]:
        """解析Markdown文件"""
        content = file_path.read_text(encoding='utf-8')
        
        # 提取基本信息
        doc_info = {
            'path': str(file_path.relative_to(ROOT)),
            'title': self._extract_title(content),
            'sections': self._extract_sections(content),
            'keywords': self._extract_keywords(content),
            'concepts': self._extract_concepts(content),
            'links': self._extract_links(content),
            'word_count': len(content.split()),
            'file_hash': hashlib.md5(content.encode()).hexdigest()
        }
        
        return doc_info
    
    def _extract_title(self, content: str) -> str:
        """提取文档标题"""
        # 查找第一个一级标题
        match = re.search(r'^#\s+(.+)$', content, re.MULTILINE)
        if match:
            return match.group(1).strip()
        
        # 查找YAML front matter中的title
        yaml_match = re.search(r'^---\n(.*?)\n---', content, re.DOTALL)
        if yaml_match:
            try:
                yaml_content = yaml.safe_load(yaml_match.group(1))
                if 'title' in yaml_content:
                    return yaml_content['title']
            except:
                pass
                
        return "未命名文档"
    
    def _extract_sections(self, content: str) -> List[Dict[str, Any]]:
        """提取章节信息"""
        sections = []
        lines = content.split('\n')
        
        for i, line in enumerate(lines):
            # 匹配标题 (## 到 ######)
            match = re.match(r'^(#{2,6})\s+(.+)$', line)
            if match:
                level = len(match.group(1))
                title = match.group(2).strip()
                
                # 提取该章节的内容
                section_content = self._get_section_content(lines, i)
                
                sections.append({
                    'level': level,
                    'title': title,
                    'line_number': i + 1,
                    'content_preview': section_content[:200] + '...' if len(section_content) > 200 else section_content,
                    'word_count': len(section_content.split())
                })
        
        return sections
    
    def _get_section_content(self, lines: List[str], start_idx: int) -> str:
        """获取章节内容"""
        content_lines = []
        current_level = len(re.match(r'^(#+)', lines[start_idx]).group(1))
        
        for i in range(start_idx + 1, len(lines)):
            line = lines[i]
            
            # 遇到同级或更高级标题时停止
            if re.match(r'^#{1,' + str(current_level) + r'}\s', line):
                break
                
            content_lines.append(line)
        
        return '\n'.join(content_lines).strip()
    
    def _extract_keywords(self, content: str) -> List[str]:
        """提取关键词"""
        keywords = []
        
        # 技术术语模式
        tech_patterns = [
            r'\b(API|HTTP|JSON|YAML|SQL|Redis|MySQL|Neo4j|Docker)\b',
            r'\bL_(UI|GATEWAY|SERVICE|ADAPTER|STORAGE)\b',
            r'\b(FastAPI|Pydantic|Uvicorn|Gunicorn)\b'
        ]
        
        for pattern in tech_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            keywords.extend(matches)
        
        # 中文关键词 (专业术语)
        chinese_patterns = [
            r'(量化交易|数据分析|架构设计|模块开发|文档治理)',
            r'(配置管理|测试覆盖|部署方案|性能优化)',
            r'(知识图谱|智能推荐|语义搜索|结构化)'
        ]
        
        for pattern in chinese_patterns:
            matches = re.findall(pattern, content)
            keywords.extend(matches)
        
        # 去重并返回
        return list(set(keywords))
    
    def _extract_concepts(self, content: str) -> List[Dict[str, str]]:
        """提取核心概念"""
        concepts = []
        
        # 定义模式 (概念: 定义)
        definition_patterns = [
            r'^\*\*([^*]+)\*\*:\s*(.+)$',  # **概念**: 定义
            r'^-\s*\*\*([^*]+)\*\*:\s*(.+)$',  # - **概念**: 定义  
            r'^>\s*\*\*([^*]+)\*\*:\s*(.+)$'   # > **概念**: 定义
        ]
        
        lines = content.split('\n')
        for line in lines:
            for pattern in definition_patterns:
                match = re.search(pattern, line.strip(), re.MULTILINE)
                if match:
                    concept_name = match.group(1).strip()
                    definition = match.group(2).strip()
                    if len(definition) > 10:  # 过滤太短的定义
                        concepts.append({
                            'name': concept_name,
                            'definition': definition
                        })
        
        return concepts
    
    def _extract_links(self, content: str) -> List[Dict[str, str]]:
        """提取文档链接"""
        links = []
        
        # Markdown链接模式
        md_pattern = r'\[([^\]]+)\]\(([^)]+)\)'
        matches = re.findall(md_pattern, content)
        
        for text, url in matches:
            if url.endswith('.md') or url.endswith('.yaml'):
                links.append({
                    'text': text.strip(),
                    'target': url.strip(),
                    'type': 'internal'
                })
            elif url.startswith('http'):
                links.append({
                    'text': text.strip(), 
                    'target': url.strip(),
                    'type': 'external'
                })
        
        return links


class MCPKnowledgeGraphBuilder:
    """MCP知识图谱构建器"""
    
    def __init__(self):
        self.entities = []
        self.relations = []
    
    def build_document_entities(self, docs_info: List[Dict[str, Any]]) -> None:
        """构建文档实体"""
        for doc in docs_info:
            # 创建文档实体
            doc_entity = {
                'name': f"doc_{hashlib.md5(doc['path'].encode()).hexdigest()[:8]}",
                'entityType': 'Document',
                'observations': [
                    f"路径: {doc['path']}",
                    f"标题: {doc['title']}",
                    f"字数: {doc['word_count']}",
                    f"章节数: {len(doc['sections'])}",
                    f"关键词: {', '.join(doc['keywords'][:10])}"
                ]
            }
            self.entities.append(doc_entity)
            
            # 创建章节实体
            for i, section in enumerate(doc['sections']):
                section_entity = {
                    'name': f"section_{doc_entity['name']}_{i}",
                    'entityType': 'Section',
                    'observations': [
                        f"标题: {section['title']}",
                        f"级别: H{section['level']}",
                        f"行号: {section['line_number']}",
                        f"字数: {section['word_count']}",
                        f"内容预览: {section['content_preview']}"
                    ]
                }
                self.entities.append(section_entity)
                
                # 创建文档-章节关系
                self.relations.append({
                    'from': doc_entity['name'],
                    'to': section_entity['name'],
                    'relationType': 'contains'
                })
            
            # 创建概念实体
            for concept in doc['concepts']:
                concept_name = f"concept_{hashlib.md5(concept['name'].encode()).hexdigest()[:8]}"
                concept_entity = {
                    'name': concept_name,
                    'entityType': 'Concept',
                    'observations': [
                        f"名称: {concept['name']}",
                        f"定义: {concept['definition']}",
                        f"来源文档: {doc['title']}"
                    ]
                }
                
                # 检查是否已存在相同概念
                if not any(e['name'] == concept_name for e in self.entities):
                    self.entities.append(concept_entity)
                
                # 创建文档-概念关系
                self.relations.append({
                    'from': doc_entity['name'],
                    'to': concept_name,
                    'relationType': 'defines'
                })
    
    def build_link_relations(self, docs_info: List[Dict[str, Any]]) -> None:
        """构建链接关系"""
        # 创建路径到实体名的映射
        path_to_entity = {}
        for doc in docs_info:
            entity_name = f"doc_{hashlib.md5(doc['path'].encode()).hexdigest()[:8]}"
            path_to_entity[doc['path']] = entity_name
        
        # 建立链接关系
        for doc in docs_info:
            source_entity = f"doc_{hashlib.md5(doc['path'].encode()).hexdigest()[:8]}"
            
            for link in doc['links']:
                if link['type'] == 'internal':
                    # 尝试解析内部链接目标
                    target_path = self._resolve_link_path(doc['path'], link['target'])
                    if target_path in path_to_entity:
                        target_entity = path_to_entity[target_path]
                        self.relations.append({
                            'from': source_entity,
                            'to': target_entity,
                            'relationType': 'references'
                        })
    
    def _resolve_link_path(self, current_path: str, link_target: str) -> str:
        """解析链接路径"""
        current_dir = Path(current_path).parent
        
        # 处理相对路径
        if not link_target.startswith('/') and not link_target.startswith('docs_vnext/'):
            resolved = (current_dir / link_target).resolve()
            try:
                return str(resolved.relative_to(ROOT))
            except ValueError:
                return link_target
        
        return link_target
    
    def save_to_mcp(self) -> bool:
        """保存到MCP知识图谱"""
        if create_entities is None:
            print("⚠️  MCP未配置，保存到本地JSON文件")
            return self._save_to_json()
        
        try:
            # 批量创建实体
            create_entities({'entities': self.entities})
            
            # 批量创建关系
            create_relations({'relations': self.relations})
            
            print("✅ 成功导入到MCP知识图谱")
            return True
            
        except Exception as e:
            print(f"❌ MCP导入失败: {e}")
            return self._save_to_json()
    
    def _save_to_json(self) -> bool:
        """保存到JSON文件(备份方案)"""
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        
        # 保存实体
        entities_file = OUTPUT_DIR / "mcp_entities.json"
        with open(entities_file, 'w', encoding='utf-8') as f:
            json.dump(self.entities, f, ensure_ascii=False, indent=2)
        
        # 保存关系
        relations_file = OUTPUT_DIR / "mcp_relations.json"
        with open(relations_file, 'w', encoding='utf-8') as f:
            json.dump(self.relations, f, ensure_ascii=False, indent=2)
        
        print(f"📁 数据已保存到: {OUTPUT_DIR}")
        return True


def main():
    """主函数"""
    print("🚀 启动docs_vnext文档导入MCP知识图谱...")
    
    if not DOCS_VNEXT.exists():
        print(f"❌ docs_vnext目录不存在: {DOCS_VNEXT}")
        return
    
    # 扫描文档
    parser = DocumentParser()
    docs_info = []
    
    print("📖 扫描docs_vnext目录...")
    md_files = list(DOCS_VNEXT.rglob("*.md"))
    print(f"发现 {len(md_files)} 个Markdown文件")
    
    for md_file in md_files:
        try:
            doc_info = parser.parse_markdown(md_file)
            docs_info.append(doc_info)
            print(f"  ✅ {md_file.relative_to(DOCS_VNEXT)}")
        except Exception as e:
            print(f"  ❌ {md_file.relative_to(DOCS_VNEXT)}: {e}")
    
    print(f"\n📊 解析统计:")
    print(f"  - 文档总数: {len(docs_info)}")
    print(f"  - 章节总数: {sum(len(d['sections']) for d in docs_info)}")
    print(f"  - 概念总数: {sum(len(d['concepts']) for d in docs_info)}")
    print(f"  - 链接总数: {sum(len(d['links']) for d in docs_info)}")
    
    # 构建知识图谱
    print("\n🧠 构建MCP知识图谱...")
    builder = MCPKnowledgeGraphBuilder()
    builder.build_document_entities(docs_info)
    builder.build_link_relations(docs_info)
    
    print(f"  - 实体总数: {len(builder.entities)}")
    print(f"  - 关系总数: {len(builder.relations)}")
    
    # 保存到MCP
    print("\n💾 保存到知识图谱...")
    success = builder.save_to_mcp()
    
    if success:
        print("🎉 docs_vnext文档导入完成!")
    else:
        print("⚠️  文档导入部分完成，请检查MCP配置")


if __name__ == "__main__":
    main()