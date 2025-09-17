#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
多源信息提取引擎测试套件
=====================================

文件用途：
    全面测试多源信息提取引擎的各个组件和功能

主要测试：
    1. 各种提取器的功能测试
    2. NLP处理器的语言处理能力
    3. 统一引擎的协调和批量处理
    4. 数据模型的验证和序列化

测试场景：
    - 单文件提取测试
    - 批量处理性能测试
    - 错误处理和边界情况
    - 配置和参数验证

作者: 量化交易系统开发团队
版本: v1.0
日期: 2025-09-16
状态: IMPLEMENTATION
"""

import pytest
import asyncio
import json
import tempfile
import shutil
from pathlib import Path
from decimal import Decimal
from unittest.mock import Mock, AsyncMock, patch

# 导入被测试的模块
from L_SERVICE.requirements_engine import (
    ExtractionEngine,
    ExtractionConfig,
    ConversationExtractor,
    GitExtractor,
    CodeExtractor,
    DocumentExtractor,
    NLPProcessor,
    ExtractionResult,
    BatchExtractionResult,
    ExtractedItem,
    SourceType,
    RequirementType,
    Priority
)


class TestExtractionModels:
    """测试数据模型"""

    def test_extracted_item_creation(self):
        """测试提取项创建"""
        item = ExtractedItem(
            text="实现用户登录功能",
            confidence=Decimal('0.85'),
            keywords=['登录', '用户', '功能'],
            entities=['UserService', 'LoginAPI'],
            line_number=42,
            context="用户模块需求",
            requirement_type=RequirementType.FUNCTIONAL,
            priority=Priority.HIGH,
            metadata={'source': 'test'}
        )
        
        assert item.text == "实现用户登录功能"
        assert item.confidence == Decimal('0.85')
        assert len(item.keywords) == 3
        assert item.requirement_type == RequirementType.FUNCTIONAL
        assert item.priority == Priority.HIGH

    def test_extracted_item_validation(self):
        """测试提取项验证"""
        # 测试空文本验证
        with pytest.raises(ValueError):
            ExtractedItem(
                text="",
                confidence=Decimal('0.5')
            )

        # 测试置信度范围验证
        with pytest.raises(ValueError):
            ExtractedItem(
                text="测试文本",
                confidence=Decimal('1.5')  # 超出范围
            )

    def test_extraction_result_creation(self):
        """测试提取结果创建"""
        result = ExtractionResult(
            source_type=SourceType.CONVERSATION,
            source_path="/test/conversation.jsonl"
        )
        
        assert result.source_type == SourceType.CONVERSATION
        assert result.source_path == "/test/conversation.jsonl"
        assert result.is_successful == True
        assert len(result.extracted_items) == 0
        assert len(result.errors) == 0

    def test_extraction_result_methods(self):
        """测试提取结果方法"""
        result = ExtractionResult(
            source_type=SourceType.CODE,
            source_path="/test/code.py"
        )
        
        # 添加提取项
        item = ExtractedItem(
            text="TODO: 优化查询性能",
            confidence=Decimal('0.7'),
            requirement_type=RequirementType.ENHANCEMENT
        )
        result.add_extracted_item(item)
        
        assert len(result.extracted_items) == 1
        assert result.get_total_confidence() == Decimal('0.7')
        
        # 添加错误
        result.add_error("测试错误")
        assert len(result.errors) == 1
        assert result.is_successful == False

    def test_batch_extraction_result(self):
        """测试批量提取结果"""
        batch_result = BatchExtractionResult(
            batch_id="test-batch-001",
            total_files=3
        )
        
        # 添加成功结果
        success_result = ExtractionResult(
            source_type=SourceType.DOCUMENT,
            source_path="/test/doc.md"
        )
        success_result.add_extracted_item(ExtractedItem(
            text="需求文档测试",
            confidence=Decimal('0.8')
        ))
        
        batch_result.add_result(success_result)
        
        # 添加失败结果
        fail_result = ExtractionResult(
            source_type=SourceType.CODE,
            source_path="/test/error.py"
        )
        fail_result.add_error("文件读取失败")
        
        batch_result.add_result(fail_result)
        
        batch_result.finalize_statistics()
        
        assert batch_result.successful_files == 1
        assert batch_result.failed_files == 1
        assert batch_result.total_items == 1

    def test_extraction_config(self):
        """测试提取配置"""
        config = ExtractionConfig(
            max_file_size=5*1024*1024,
            min_confidence=Decimal('0.6'),
            max_keywords=15,
            concurrent_limit=10
        )
        
        assert config.max_file_size == 5*1024*1024
        assert config.min_confidence == Decimal('0.6')
        assert config.max_keywords == 15
        assert config.concurrent_limit == 10


class TestNLPProcessor:
    """测试NLP处理器"""

    def setup_method(self):
        """设置测试环境"""
        self.nlp_processor = NLPProcessor()

    @pytest.mark.asyncio
    async def test_extract_keywords_chinese(self):
        """测试中文关键词提取"""
        text = "系统需要实现用户认证功能，包括登录、注册和密码重置"
        keywords = await self.nlp_processor.extract_keywords(text, max_keywords=5)
        
        assert len(keywords) <= 5
        assert any('用户' in kw or '认证' in kw or '功能' in kw for kw in keywords)

    @pytest.mark.asyncio
    async def test_extract_keywords_english(self):
        """测试英文关键词提取"""
        text = "The system should implement user authentication including login and registration"
        keywords = await self.nlp_processor.extract_keywords(text, max_keywords=5)
        
        assert len(keywords) <= 5
        assert any(kw in ['system', 'user', 'authentication', 'login', 'registration'] 
                  for kw in keywords)

    @pytest.mark.asyncio
    async def test_extract_entities(self):
        """测试实体提取"""
        text = "联系邮箱: test@example.com，API地址: https://api.test.com/v1/users，配置文件: config.yaml"
        entities = await self.nlp_processor.extract_entities(text)
        
        assert 'email' in entities
        assert 'test@example.com' in entities['email']
        assert 'url' in entities
        assert 'file_path' in entities
        assert 'config.yaml' in entities['file_path']

    @pytest.mark.asyncio
    async def test_detect_language(self):
        """测试语言检测"""
        # 中文文本
        chinese_text = "这是一个中文需求描述，需要实现用户管理功能"
        lang = await self.nlp_processor.detect_language(chinese_text)
        assert lang == "zh-CN"
        
        # 英文文本
        english_text = "This is an English requirement description for user management"
        lang = await self.nlp_processor.detect_language(english_text)
        assert lang == "en-US"
        
        # 混合文本
        mixed_text = "系统需要实现API interface for user authentication"
        lang = await self.nlp_processor.detect_language(mixed_text)
        assert lang in ["mixed", "zh-CN"]

    @pytest.mark.asyncio
    async def test_calculate_similarity(self):
        """测试文本相似度计算"""
        text1 = "用户登录功能"
        text2 = "实现用户登录"
        similarity = await self.nlp_processor.calculate_text_similarity(text1, text2)
        
        assert 0.0 <= similarity <= 1.0
        assert similarity > 0  # 应该有一定相似度

    @pytest.mark.asyncio
    async def test_classify_requirement_type(self):
        """测试需求类型分类"""
        # 功能需求
        functional_text = "系统应该提供用户注册功能"
        req_type = await self.nlp_processor.classify_requirement_type(functional_text)
        assert req_type == "functional"
        
        # 性能需求
        performance_text = "系统响应时间应该小于100ms"
        req_type = await self.nlp_processor.classify_requirement_type(performance_text)
        assert req_type == "non_functional"

    @pytest.mark.asyncio
    async def test_batch_processing(self):
        """测试批量处理"""
        texts = [
            "实现用户登录功能",
            "系统性能要求响应时间小于100ms",
            "API接口设计和实现"
        ]
        
        results = await self.nlp_processor.process_batch(texts)
        
        assert len(results) == 3
        for result in results:
            assert 'text' in result
            assert 'keywords' in result
            assert 'entities' in result
            assert 'language' in result


class TestConversationExtractor:
    """测试对话提取器"""

    def setup_method(self):
        """设置测试环境"""
        self.config = ExtractionConfig()
        self.extractor = ConversationExtractor(self.config)
        self.temp_dir = Path(tempfile.mkdtemp())

    def teardown_method(self):
        """清理测试环境"""
        shutil.rmtree(self.temp_dir)

    @pytest.mark.asyncio
    async def test_extract_from_jsonl(self):
        """测试从JSONL文件提取"""
        # 创建测试JSONL文件
        jsonl_file = self.temp_dir / "test_conversation.jsonl"
        test_data = [
            {"role": "human", "content": "我需要实现一个用户认证系统"},
            {"role": "assistant", "content": "我来帮你设计用户认证系统的架构"},
            {"role": "human", "content": "系统应该支持多种登录方式"}
        ]
        
        with open(jsonl_file, 'w', encoding='utf-8') as f:
            for item in test_data:
                f.write(json.dumps(item, ensure_ascii=False) + '\n')
        
        # 执行提取
        result = await self.extractor.extract(jsonl_file)
        
        assert result.source_type == SourceType.CONVERSATION
        assert result.is_successful
        assert len(result.extracted_items) > 0
        
        # 检查提取的需求
        items_text = [item.text for item in result.extracted_items]
        assert any('用户认证' in text or '登录' in text for text in items_text)

    @pytest.mark.asyncio
    async def test_extract_from_text(self):
        """测试从文本文件提取"""
        # 创建测试文本文件
        text_file = self.temp_dir / "test_requirements.txt"
        test_content = """
        项目需求分析：
        1. 用户需要能够注册账户
        2. 系统应该支持密码重置功能
        3. 需要实现邮箱验证机制
        """
        
        with open(text_file, 'w', encoding='utf-8') as f:
            f.write(test_content)
        
        # 执行提取
        result = await self.extractor.extract(text_file)
        
        assert result.source_type == SourceType.CONVERSATION
        assert result.is_successful
        assert len(result.extracted_items) > 0

    def test_calculate_confidence(self):
        """测试置信度计算"""
        # 高置信度需求
        high_conf = self.extractor._calculate_confidence(
            "用户需要登录功能来访问系统", 
            "用户需要登录功能"
        )
        
        # 低置信度需求
        low_conf = self.extractor._calculate_confidence(
            "测试", 
            "测试"
        )
        
        assert high_conf > low_conf
        assert 0 <= high_conf <= 1
        assert 0 <= low_conf <= 1

    def test_extract_keywords(self):
        """测试关键词提取"""
        text = "实现用户认证API接口"
        keywords = self.extractor._extract_keywords(text)
        
        assert len(keywords) > 0
        assert any(kw in ['用户', '认证', 'api', '接口'] for kw in keywords)

    def test_extract_entities(self):
        """测试实体提取"""
        text = "UserService.authenticate() 方法需要优化"
        entities = self.extractor._extract_entities(text)
        
        assert len(entities) > 0
        assert any('UserService' in entity for entity in entities)

    def test_assess_priority(self):
        """测试优先级评估"""
        # 高优先级
        high_priority = self.extractor._assess_priority("紧急修复用户登录问题")
        assert high_priority in [Priority.HIGH, Priority.CRITICAL]
        
        # 低优先级
        low_priority = self.extractor._assess_priority("将来可以考虑添加的功能")
        assert low_priority == Priority.LOW


class TestCodeExtractor:
    """测试代码提取器"""

    def setup_method(self):
        """设置测试环境"""
        self.config = ExtractionConfig()
        self.extractor = CodeExtractor(self.config)
        self.temp_dir = Path(tempfile.mkdtemp())

    def teardown_method(self):
        """清理测试环境"""
        shutil.rmtree(self.temp_dir)

    @pytest.mark.asyncio
    async def test_extract_from_python_file(self):
        """测试从Python文件提取"""
        py_file = self.temp_dir / "test_code.py"
        test_code = '''
def login_user(username, password):
    """用户登录函数"""
    # TODO: 添加密码强度验证
    # FIXME: 修复并发登录问题
    # BUG: 登录失败时没有正确的错误提示
    if username and password:
        return authenticate(username, password)
    return False

class UserManager:
    # NOTE: 需要添加用户权限管理
    # OPTIMIZE: 优化用户查询性能
    def create_user(self, user_data):
        pass
'''
        
        with open(py_file, 'w', encoding='utf-8') as f:
            f.write(test_code)
        
        result = await self.extractor.extract(py_file)
        
        assert result.source_type == SourceType.CODE
        assert result.is_successful
        assert len(result.extracted_items) > 0
        
        # 检查不同类型的注释标记
        found_markers = set()
        for item in result.extracted_items:
            if item.metadata and 'marker' in item.metadata:
                found_markers.add(item.metadata['marker'])
        
        expected_markers = {'TODO', 'FIXME', 'BUG', 'NOTE', 'OPTIMIZE'}
        assert len(found_markers.intersection(expected_markers)) > 0

    @pytest.mark.asyncio
    async def test_extract_from_javascript_file(self):
        """测试从JavaScript文件提取"""
        js_file = self.temp_dir / "test_code.js"
        test_code = '''
// TODO: 实现用户权限检查
function checkUserPermission(user, action) {
    /* FIXME: 修复权限检查逻辑
       当前实现有安全漏洞 */
    return user.hasPermission(action);
}

/**
 * HACK: 临时解决方案，需要重构
 * 处理用户登录
 */
function handleLogin(credentials) {
    // WARNING: 密码未加密存储
    return processLogin(credentials);
}
'''
        
        with open(js_file, 'w', encoding='utf-8') as f:
            f.write(test_code)
        
        result = await self.extractor.extract(js_file)
        
        assert result.source_type == SourceType.CODE
        assert result.is_successful
        assert len(result.extracted_items) > 0

    def test_detect_encoding(self):
        """测试编码检测"""
        # 创建UTF-8文件
        utf8_file = self.temp_dir / "utf8.py"
        with open(utf8_file, 'w', encoding='utf-8') as f:
            f.write("# 中文注释测试\nprint('hello')")
        
        encoding = asyncio.run(self.extractor._detect_encoding(utf8_file))
        assert encoding == 'utf-8'

    def test_calculate_confidence(self):
        """测试置信度计算"""
        # 有明确标记的高置信度
        high_conf = self.extractor._calculate_code_confidence(
            "添加用户权限验证功能", "TODO"
        )
        
        # 无标记的较低置信度
        low_conf = self.extractor._calculate_code_confidence(
            "添加用户权限验证功能", None
        )
        
        assert high_conf > low_conf

    def test_extract_code_entities(self):
        """测试代码实体提取"""
        text = "UserService.authenticate() 调用 AuthAPI.verify(token)"
        entities = self.extractor._extract_code_entities(text)
        
        assert len(entities) > 0
        expected_entities = ['UserService', 'authenticate()', 'AuthAPI', 'verify()']
        found_entities = [entity for entity in entities 
                         if any(expected in entity for expected in expected_entities)]
        assert len(found_entities) > 0


class TestDocumentExtractor:
    """测试文档提取器"""

    def setup_method(self):
        """设置测试环境"""
        self.config = ExtractionConfig()
        self.extractor = DocumentExtractor(self.config)
        self.temp_dir = Path(tempfile.mkdtemp())

    def teardown_method(self):
        """清理测试环境"""
        shutil.rmtree(self.temp_dir)

    @pytest.mark.asyncio
    async def test_extract_from_markdown(self):
        """测试从Markdown文件提取"""
        md_file = self.temp_dir / "requirements.md"
        test_content = '''
# 用户管理系统需求

## 功能需求

### 用户注册
系统应该提供用户注册功能，包括：
- 邮箱验证
- 密码强度检查
- 用户信息收集

### 用户认证
功能：用户能够通过邮箱和密码登录系统

## 非功能需求

### 性能要求
- 响应时间：登录操作应在2秒内完成
- 并发用户：系统应支持1000个并发用户

### 安全要求
- 密码加密存储
- 防止SQL注入攻击
'''
        
        with open(md_file, 'w', encoding='utf-8') as f:
            f.write(test_content)
        
        result = await self.extractor.extract(md_file)
        
        assert result.source_type == SourceType.DOCUMENT
        assert result.is_successful
        assert len(result.extracted_items) > 0
        
        # 验证不同类型的需求都被识别
        req_types = {item.requirement_type for item in result.extracted_items}
        assert RequirementType.FUNCTIONAL in req_types
        assert RequirementType.NON_FUNCTIONAL in req_types

    @pytest.mark.asyncio
    async def test_extract_from_text_file(self):
        """测试从文本文件提取"""
        txt_file = self.temp_dir / "requirements.txt"
        test_content = '''
项目需求文档
===========

业务需求：
1. 用户需要能够在线购买商品
2. 系统应该支持多种支付方式
3. 商家希望能够管理库存

技术需求：
- API接口设计要符合RESTful规范
- 数据库设计要支持高并发访问
- 系统架构要支持水平扩展
'''
        
        with open(txt_file, 'w', encoding='utf-8') as f:
            f.write(test_content)
        
        result = await self.extractor.extract(txt_file)
        
        assert result.source_type == SourceType.DOCUMENT
        assert result.is_successful
        assert len(result.extracted_items) > 0

    def test_split_markdown_sections(self):
        """测试Markdown章节分割"""
        content = '''
# 主标题
这是主标题内容

## 子标题1
这是子标题1的内容

### 子子标题
这是子子标题的内容

## 子标题2
这是子标题2的内容
'''
        sections = self.extractor._split_markdown_sections(content)
        
        assert len(sections) > 0
        section_titles = [title for title, content in sections]
        assert any('主标题' in title for title in section_titles)
        assert any('子标题1' in title for title in section_titles)

    def test_calculate_document_confidence(self):
        """测试文档置信度计算"""
        # 明确的需求表述
        high_conf = self.extractor._calculate_document_confidence(
            "系统必须支持用户登录和注册功能",
            "功能需求",
            RequirementType.FUNCTIONAL
        )
        
        # 模糊的描述
        low_conf = self.extractor._calculate_document_confidence(
            "可能需要考虑",
            "其他",
            RequirementType.BUSINESS
        )
        
        assert high_conf > low_conf

    def test_identify_document_type(self):
        """测试文档类型识别"""
        # 需求文档
        req_content = "系统需求分析和功能规范说明"
        doc_type = self.extractor._identify_document_type(req_content, Path("req.md"))
        assert doc_type == "requirements_document"
        
        # API文档
        api_content = "API接口文档和调用说明"
        doc_type = self.extractor._identify_document_type(api_content, Path("api.md"))
        assert doc_type == "api_document"


class TestExtractionEngine:
    """测试提取引擎"""

    def setup_method(self):
        """设置测试环境"""
        self.config = ExtractionConfig(concurrent_limit=2)
        self.engine = ExtractionEngine(self.config)
        self.temp_dir = Path(tempfile.mkdtemp())

    def teardown_method(self):
        """清理测试环境"""
        shutil.rmtree(self.temp_dir)

    def test_engine_initialization(self):
        """测试引擎初始化"""
        assert len(self.engine.extractors) == 4
        assert 'conversation' in self.engine.extractors
        assert 'git' in self.engine.extractors
        assert 'code' in self.engine.extractors
        assert 'document' in self.engine.extractors

    def test_select_extractor(self):
        """测试提取器选择"""
        # 测试Python文件
        py_file = Path("test.py")
        extractor_type = self.engine._select_extractor(py_file)
        assert extractor_type == "code"
        
        # 测试Markdown文件
        md_file = Path("test.md")
        extractor_type = self.engine._select_extractor(md_file)
        assert extractor_type == "document"
        
        # 测试JSONL文件
        jsonl_file = Path("test.jsonl")
        extractor_type = self.engine._select_extractor(jsonl_file)
        assert extractor_type == "conversation"

    @pytest.mark.asyncio
    async def test_extract_single_file(self):
        """测试单文件提取"""
        # 创建测试Markdown文件
        md_file = self.temp_dir / "test.md"
        with open(md_file, 'w', encoding='utf-8') as f:
            f.write("# 需求\n系统需要实现用户登录功能")
        
        result = await self.engine.extract_single_file(md_file)
        
        assert isinstance(result, ExtractionResult)
        assert result.source_type == SourceType.DOCUMENT

    @pytest.mark.asyncio
    async def test_extract_batch(self):
        """测试批量提取"""
        # 创建多个测试文件
        files = []
        for i in range(3):
            file_path = self.temp_dir / f"test_{i}.md"
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(f"# 需求{i}\n系统需要功能{i}")
            files.append(file_path)
        
        batch_result = await self.engine.extract_batch(files)
        
        assert isinstance(batch_result, BatchExtractionResult)
        assert batch_result.total_files == 3
        assert batch_result.successful_files > 0

    def test_is_supported_file(self):
        """测试文件支持检查"""
        # 创建支持的文件
        supported_file = self.temp_dir / "test.py"
        with open(supported_file, 'w') as f:
            f.write("# test code")
        
        assert self.engine._is_supported_file(supported_file) == True
        
        # 测试不支持的扩展名
        unsupported_file = self.temp_dir / "test.unknown"
        with open(unsupported_file, 'w') as f:
            f.write("unknown format")
        
        assert self.engine._is_supported_file(unsupported_file) == False

    def test_event_system(self):
        """测试事件系统"""
        callback_called = False
        
        def test_callback(event_type, data):
            nonlocal callback_called
            callback_called = True
        
        self.engine.register_event_callback('task_started', test_callback)
        
        # 模拟事件触发
        asyncio.run(self.engine._emit_event('task_started', {'test': 'data'}))
        
        assert callback_called == True

    def test_get_statistics(self):
        """测试统计信息获取"""
        stats = self.engine.get_statistics()
        
        assert 'extractors_count' in stats
        assert 'supported_extensions' in stats
        assert 'nlp_processor_stats' in stats
        assert stats['extractors_count'] == 4

    @pytest.mark.asyncio
    async def test_engine_shutdown(self):
        """测试引擎关闭"""
        await self.engine.shutdown()
        # 验证资源已释放（这里主要测试不抛异常）
        assert True


class TestIntegration:
    """集成测试"""

    def setup_method(self):
        """设置测试环境"""
        self.temp_dir = Path(tempfile.mkdtemp())

    def teardown_method(self):
        """清理测试环境"""
        shutil.rmtree(self.temp_dir)

    @pytest.mark.asyncio
    async def test_end_to_end_processing(self):
        """测试端到端处理流程"""
        # 创建多种类型的测试文件
        files = {}
        
        # Python代码文件
        py_file = self.temp_dir / "app.py"
        with open(py_file, 'w', encoding='utf-8') as f:
            f.write('''
def user_login(username, password):
    # TODO: 实现密码加密验证
    # FIXME: 修复登录重试逻辑
    return authenticate(username, password)
''')
        files['code'] = py_file
        
        # Markdown文档
        md_file = self.temp_dir / "requirements.md"
        with open(md_file, 'w', encoding='utf-8') as f:
            f.write('''
# 系统需求

## 功能需求
系统应该提供用户认证功能

## 技术需求  
API接口要符合REST规范
''')
        files['document'] = md_file
        
        # JSONL对话文件
        jsonl_file = self.temp_dir / "conversation.jsonl"
        with open(jsonl_file, 'w', encoding='utf-8') as f:
            f.write('{"role": "human", "content": "我需要实现用户管理系统"}\n')
            f.write('{"role": "assistant", "content": "让我帮你设计用户管理功能"}\n')
        files['conversation'] = jsonl_file
        
        # 使用引擎处理所有文件
        config = ExtractionConfig(min_confidence=Decimal('0.1'))  # 降低阈值确保提取到内容
        engine = ExtractionEngine(config)
        
        try:
            batch_result = await engine.extract_batch(list(files.values()))
            
            # 验证结果
            assert batch_result.total_files == 3
            assert batch_result.successful_files > 0
            assert batch_result.total_items > 0
            
            # 验证包含不同来源类型
            source_types = set()
            for result in batch_result.get_successful_results():
                source_types.add(result.source_type)
            
            assert len(source_types) >= 2  # 至少有两种不同的来源类型
            
        finally:
            await engine.shutdown()

    @pytest.mark.asyncio
    async def test_performance_benchmark(self):
        """性能基准测试"""
        import time
        
        # 创建多个文件用于性能测试
        files = []
        for i in range(10):
            file_path = self.temp_dir / f"perf_test_{i}.md"
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(f'''
# 测试文档 {i}

## 功能需求
系统需要实现功能{i}

## 性能要求
响应时间要求{i}秒内完成

## 技术实现
使用技术栈{i}进行开发
''')
            files.append(file_path)
        
        config = ExtractionConfig(concurrent_limit=5)
        engine = ExtractionEngine(config)
        
        try:
            start_time = time.time()
            batch_result = await engine.extract_batch(files)
            end_time = time.time()
            
            processing_time = end_time - start_time
            
            # 验证性能要求
            assert processing_time < 30  # 10个文件应该在30秒内完成
            assert batch_result.successful_files == 10
            
            # 验证平均处理时间
            avg_time = processing_time / len(files)
            assert avg_time < 5  # 单文件平均处理时间应小于5秒
            
        finally:
            await engine.shutdown()


if __name__ == '__main__':
    pytest.main([__file__, '-v'])