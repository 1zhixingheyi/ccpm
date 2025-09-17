#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
多源信息提取引擎演示示例
=====================================

文件用途：
    展示如何使用多源信息提取引擎进行需求发现和分析

演示功能：
    1. 单文件需求提取
    2. 批量文件处理
    3. 目录递归分析
    4. 事件监听和统计

使用场景：
    - 快速了解系统使用方法
    - 验证功能完整性
    - 性能测试和调优

作者: 量化交易系统开发团队
版本: v1.0
日期: 2025-09-16
状态: IMPLEMENTATION
"""

import asyncio
import tempfile
import json
from pathlib import Path
from decimal import Decimal

# 导入需求提取引擎
from L_SERVICE.requirements_engine import (
    ExtractionEngine,
    ExtractionConfig,
    SourceType,
    RequirementType,
    Priority
)


class RequirementsEngineDemo:
    """需求提取引擎演示类"""

    def __init__(self):
        """初始化演示环境"""
        self.temp_dir = Path(tempfile.mkdtemp())
        self.config = ExtractionConfig(
            min_confidence=Decimal('0.3'),  # 降低阈值获得更多结果
            max_keywords=8,
            concurrent_limit=3
        )
        self.engine = ExtractionEngine(self.config)
        
        # 设置事件监听
        self.engine.register_event_callback('task_completed', self._on_task_completed)
        self.engine.register_event_callback('batch_completed', self._on_batch_completed)

    def _on_task_completed(self, event_type, data):
        """任务完成回调"""
        result = data.get('result')
        if result and result.is_successful:
            print(f"✅ 文件处理完成: {data['file_path']} "
                  f"(提取 {len(result.extracted_items)} 项)")
        else:
            print(f"❌ 文件处理失败: {data['file_path']}")

    def _on_batch_completed(self, event_type, data):
        """批次完成回调"""
        batch_result = data.get('batch_result')
        if batch_result:
            print(f"🎉 批量处理完成: {batch_result.successful_files}/{batch_result.total_files} 文件成功")

    def create_sample_files(self):
        """创建示例文件用于测试"""
        print("📁 创建示例文件...")
        
        # Python代码文件
        py_file = self.temp_dir / "user_service.py"
        py_content = '''
class UserService:
    """用户服务类"""
    
    def authenticate(self, username, password):
        """用户认证"""
        # TODO: 实现更强的密码验证策略
        # FIXME: 修复并发登录时的竞态条件
        # SECURITY: 需要添加防暴力破解机制
        if not username or not password:
            return False
        return self._verify_credentials(username, password)
    
    def register_user(self, user_data):
        """注册新用户"""
        # OPTIMIZE: 优化用户注册流程性能
        # TODO: 添加邮箱验证功能
        pass
    
    def reset_password(self, email):
        """重置密码"""
        # BUG: 重置邮件发送失败时没有错误处理
        # REVIEW: 密码重置安全策略需要评审
        pass
'''
        with open(py_file, 'w', encoding='utf-8') as f:
            f.write(py_content)

        # Markdown需求文档
        md_file = self.temp_dir / "requirements.md"
        md_content = '''
# 用户管理系统需求规范

## 1. 功能需求

### 1.1 用户认证
**需求**: 系统应该提供安全的用户认证功能
- 用户可以使用邮箱和密码登录
- 系统必须支持密码强度验证
- 需要实现防止暴力破解的机制

### 1.2 用户注册
**功能**: 新用户能够注册账户
- 邮箱验证是必需的
- 用户信息收集要符合隐私规范
- 注册流程应该简单直观

### 1.3 密码管理
**特性**: 用户应该能够管理自己的密码
- 支持密码重置功能
- 密码修改需要验证身份
- 密码历史记录防止重复使用

## 2. 非功能需求

### 2.1 性能要求
- 登录响应时间：< 2秒
- 注册处理时间：< 5秒
- 系统并发用户：1000+

### 2.2 安全要求
- 密码加密存储（bcrypt）
- HTTPS强制传输
- 会话管理和超时控制

### 2.3 可用性要求
- 系统可用性：99.9%
- 维护窗口：每周不超过2小时

## 3. 技术需求

### 3.1 架构要求
**实现**: 系统架构要支持微服务部署
- API接口设计符合RESTful规范
- 数据库设计支持水平扩展
- 缓存策略提升性能

### 3.2 集成要求
- 支持第三方登录（OAuth2）
- 与现有用户数据库集成
- 消息队列处理异步任务
'''
        with open(md_file, 'w', encoding='utf-8') as f:
            f.write(md_content)

        # JSONL对话记录
        jsonl_file = self.temp_dir / "product_discussion.jsonl"
        conversations = [
            {"role": "product_manager", "content": "我们需要重新设计用户注册流程，当前的转化率太低"},
            {"role": "developer", "content": "建议简化注册表单，只收集必要信息"},
            {"role": "product_manager", "content": "还需要添加社交媒体登录选项，用户希望快速注册"},
            {"role": "ux_designer", "content": "我建议实现渐进式注册，先让用户体验核心功能"},
            {"role": "security_engineer", "content": "任何简化都不能compromis安全性，必须保留邮箱验证"},
            {"role": "developer", "content": "可以实现异步邮箱验证，不阻塞用户体验"},
            {"role": "product_manager", "content": "好想法，我们需要开发一个更智能的验证系统"}
        ]
        
        with open(jsonl_file, 'w', encoding='utf-8') as f:
            for conv in conversations:
                f.write(json.dumps(conv, ensure_ascii=False) + '\n')

        # JavaScript配置文件
        js_file = self.temp_dir / "config.js"
        js_content = '''
// 用户服务配置
const userConfig = {
    // TODO: 从环境变量读取数据库配置
    database: {
        host: 'localhost',
        port: 5432,
        name: 'userdb'
    },
    
    // FIXME: 密码策略配置需要加强
    passwordPolicy: {
        minLength: 8,
        requireNumbers: true,
        requireSymbols: false  // WARNING: 建议启用符号要求
    },
    
    // NOTE: JWT配置可能需要调整
    jwt: {
        secret: 'your-secret-key',  // SECURITY: 使用环境变量
        expiry: '24h'
    },
    
    // OPTIMIZE: 缓存配置需要根据负载调优
    cache: {
        ttl: 300,
        maxSize: 1000
    }
};

module.exports = userConfig;
'''
        with open(js_file, 'w', encoding='utf-8') as f:
            f.write(js_content)

        print(f"✨ 创建了 4 个示例文件在: {self.temp_dir}")
        return [py_file, md_file, jsonl_file, js_file]

    async def demo_single_file_extraction(self, file_path):
        """演示单文件提取"""
        print(f"\n🔍 单文件提取演示: {file_path.name}")
        
        result = await self.engine.extract_single_file(file_path)
        
        if result.is_successful:
            print(f"✅ 提取成功，共发现 {len(result.extracted_items)} 个需求项")
            
            # 按需求类型分组显示
            by_type = {}
            for item in result.extracted_items:
                req_type = item.requirement_type.value if item.requirement_type else 'unknown'
                if req_type not in by_type:
                    by_type[req_type] = []
                by_type[req_type].append(item)
            
            for req_type, items in by_type.items():
                print(f"  📋 {req_type.upper()}: {len(items)} 项")
                for item in items[:2]:  # 显示前2项
                    print(f"    • {item.text[:60]}...")
                    if item.keywords:
                        print(f"      关键词: {', '.join(item.keywords[:5])}")
        else:
            print(f"❌ 提取失败: {', '.join(result.errors)}")

    async def demo_batch_extraction(self, file_paths):
        """演示批量提取"""
        print(f"\n📦 批量提取演示: {len(file_paths)} 个文件")
        
        batch_result = await self.engine.extract_batch(file_paths)
        
        print(f"📊 批量处理结果:")
        print(f"  总文件数: {batch_result.total_files}")
        print(f"  成功处理: {batch_result.successful_files}")
        print(f"  处理失败: {batch_result.failed_files}")
        print(f"  提取项总数: {batch_result.total_items}")
        print(f"  平均置信度: {batch_result.average_confidence:.2f}")
        print(f"  处理耗时: {batch_result.processing_time:.2f} 秒")

        # 按来源类型统计
        print("\n📈 按来源类型统计:")
        source_stats = {}
        for result in batch_result.get_successful_results():
            source_type = result.source_type.value
            if source_type not in source_stats:
                source_stats[source_type] = 0
            source_stats[source_type] += len(result.extracted_items)
        
        for source_type, count in source_stats.items():
            print(f"  {source_type}: {count} 项")

        # 显示一些高置信度的需求
        all_items = batch_result.get_all_items()
        high_confidence_items = [item for item in all_items if item.confidence >= 0.7]
        
        if high_confidence_items:
            print(f"\n⭐ 高置信度需求 (>= 0.7): {len(high_confidence_items)} 项")
            for item in sorted(high_confidence_items, key=lambda x: x.confidence, reverse=True)[:3]:
                print(f"  • [{item.confidence:.2f}] {item.text[:80]}...")

    async def demo_directory_extraction(self):
        """演示目录提取"""
        print(f"\n📂 目录递归提取演示: {self.temp_dir}")
        
        batch_result = await self.engine.extract_directory(
            self.temp_dir,
            recursive=True
        )
        
        print(f"📁 目录处理结果:")
        print(f"  发现文件: {batch_result.total_files}")
        print(f"  成功处理: {batch_result.successful_files}")
        print(f"  提取需求: {batch_result.total_items}")

    def demo_statistics(self):
        """演示统计信息"""
        print("\n📊 引擎统计信息:")
        stats = self.engine.get_statistics()
        
        print(f"  支持的提取器: {stats['extractors_count']}")
        print(f"  支持的文件格式: {len(stats['supported_extensions'])}")
        print(f"  已处理文件数: {stats['total_files_processed']}")
        print(f"  成功提取数: {stats['successful_extractions']}")
        print(f"  提取项总数: {stats['total_items_extracted']}")
        print(f"  平均处理时间: {stats['average_processing_time']:.3f} 秒")
        
        nlp_stats = stats['nlp_processor_stats']
        print(f"  NLP词汇库: 技术词汇 {nlp_stats['tech_vocabulary_size']}, "
              f"业务词汇 {nlp_stats['business_vocabulary_size']}")

    async def run_demo(self):
        """运行完整演示"""
        print("🚀 多源信息提取引擎演示开始")
        print("=" * 50)
        
        try:
            # 1. 创建示例文件
            sample_files = self.create_sample_files()
            
            # 2. 单文件提取演示
            for file_path in sample_files[:2]:  # 演示前两个文件
                await self.demo_single_file_extraction(file_path)
            
            # 3. 批量提取演示
            await self.demo_batch_extraction(sample_files)
            
            # 4. 目录提取演示
            await self.demo_directory_extraction()
            
            # 5. 统计信息演示
            self.demo_statistics()
            
            print("\n✨ 演示完成！")
            
        except Exception as e:
            print(f"❌ 演示过程中发生错误: {e}")
            import traceback
            traceback.print_exc()
        
        finally:
            # 清理资源
            await self.engine.shutdown()
            import shutil
            shutil.rmtree(self.temp_dir, ignore_errors=True)


async def main():
    """主函数"""
    demo = RequirementsEngineDemo()
    await demo.run_demo()


if __name__ == "__main__":
    asyncio.run(main())