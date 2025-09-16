#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
分批聚类分析 - 避免大规模文档聚类超时

功能:
1. 将584个文档分批进行聚类分析
2. 重点关注docs_vnext, Claude文档体系, docs等目录的重复内容
3. 生成细颗粒度的聚类报告

使用:
  python 分批聚类分析.py --batch-size 50 --focus-dirs docs_vnext,Claude文档体系,docs
"""

import json
import sys
from pathlib import Path
from typing import Dict, Any, List

# 添加脚本工具路径
sys.path.insert(0, str(Path(__file__).parent))
from docs_tools.common import sim_ratio

ROOT = Path(__file__).resolve().parents[4]
DEDUP = ROOT / "docs" / "dedup"

def load_chunks() -> Dict[str, Any]:
    """加载文档chunks数据"""
    chunks_file = DEDUP / "docs_chunks.json"
    if not chunks_file.exists():
        raise FileNotFoundError("docs_chunks.json not found. Run docs_inventory.py first.")
    
    return json.loads(chunks_file.read_text(encoding='utf-8'))

def filter_focus_docs(chunks: Dict[str, Any], focus_dirs: List[str]) -> Dict[str, Any]:
    """筛选重点关注的文档目录"""
    if not focus_dirs:
        return chunks
    
    filtered = {}
    for path, data in chunks.items():
        if any(focus_dir in path for focus_dir in focus_dirs):
            filtered[path] = data
    
    return filtered

def analyze_section_similarity_batch(chunks: Dict[str, Any], batch_size: int = 50) -> Dict[str, Any]:
    """分批分析section级别的相似性"""
    print(f"🔍 开始分批聚类分析 (批量大小: {batch_size})")
    
    # 收集所有sections
    all_sections = []
    for path, data in chunks.items():
        for i, section in enumerate(data.get('sections', [])):
            all_sections.append({
                'path': path,
                'index': i,
                'title': section.get('title', ''),
                'paragraphs': section.get('paragraphs', []),
                'code_blocks': section.get('code_blocks', []),
                'content_length': sum(len(p.get('text', '')) for p in section.get('paragraphs', []))
            })
    
    print(f"📊 总sections数: {len(all_sections)}")
    
    # 按内容长度排序，优先分析有实质内容的sections
    content_sections = [s for s in all_sections if s['content_length'] > 50]
    content_sections.sort(key=lambda x: x['content_length'], reverse=True)
    
    print(f"📖 有效内容sections: {len(content_sections)}")
    
    # 分批处理
    clusters = []
    high_similarity_pairs = []
    
    for batch_start in range(0, len(content_sections), batch_size):
        batch_end = min(batch_start + batch_size, len(content_sections))
        batch = content_sections[batch_start:batch_end]
        
        print(f"🔄 处理批次: {batch_start//batch_size + 1}/{(len(content_sections)-1)//batch_size + 1} ({len(batch)}个sections)")
        
        # 在批次内进行两两比较
        for i in range(len(batch)):
            for j in range(i + 1, len(batch)):
                sec1, sec2 = batch[i], batch[j]
                
                # 跳过同一文档的sections
                if sec1['path'] == sec2['path']:
                    continue
                
                # 计算文本相似度
                text1 = '\n'.join(p.get('text', '') for p in sec1['paragraphs'])
                text2 = '\n'.join(p.get('text', '') for p in sec2['paragraphs'])
                
                if not text1 or not text2:
                    continue
                
                similarity = sim_ratio(text1, text2)
                
                if similarity >= 0.8:  # 高相似度阈值
                    high_similarity_pairs.append({
                        'section1': {
                            'path': sec1['path'],
                            'title': sec1['title'],
                            'content_preview': text1[:200] + '...' if len(text1) > 200 else text1
                        },
                        'section2': {
                            'path': sec2['path'], 
                            'title': sec2['title'],
                            'content_preview': text2[:200] + '...' if len(text2) > 200 else text2
                        },
                        'similarity': round(similarity, 4),
                        'content_lengths': [len(text1), len(text2)]
                    })
    
    return {
        'total_sections': len(all_sections),
        'analyzed_sections': len(content_sections),
        'high_similarity_pairs': high_similarity_pairs,
        'similarity_threshold': 0.8
    }

def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='分批聚类分析')
    parser.add_argument('--batch-size', type=int, default=50, help='批处理大小')
    parser.add_argument('--focus-dirs', type=str, help='重点关注目录，逗号分隔')
    args = parser.parse_args()
    
    # 加载数据
    chunks = load_chunks()
    print(f"📂 加载文档数: {len(chunks)}")
    
    # 筛选重点目录
    if args.focus_dirs:
        focus_dirs = [d.strip() for d in args.focus_dirs.split(',')]
        chunks = filter_focus_docs(chunks, focus_dirs)
        print(f"🎯 筛选后文档数: {len(chunks)} (关注目录: {focus_dirs})")
    
    # 执行分批聚类分析
    try:
        result = analyze_section_similarity_batch(chunks, args.batch_size)
        
        # 保存结果
        output_file = DEDUP / "batch_clustering_analysis.json"
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        with output_file.open('w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        
        print(f"\n📊 分析结果:")
        print(f"  - 总sections: {result['total_sections']}")
        print(f"  - 分析sections: {result['analyzed_sections']}")
        print(f"  - 高相似度对: {len(result['high_similarity_pairs'])}")
        print(f"  - 结果保存: {output_file}")
        
        # 显示前5个高相似度对
        if result['high_similarity_pairs']:
            print(f"\n🔍 高相似度示例 (前5个):")
            for i, pair in enumerate(result['high_similarity_pairs'][:5]):
                print(f"  {i+1}. 相似度: {pair['similarity']}")
                print(f"     - {pair['section1']['path']} | {pair['section1']['title']}")
                print(f"     - {pair['section2']['path']} | {pair['section2']['title']}")
                
    except Exception as e:
        print(f"❌ 分析失败: {e}")
        return False
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)