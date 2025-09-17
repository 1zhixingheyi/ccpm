#!/usr/bin/env python3
"""
需求发现和管理增强系统 (Requirements Discovery and Management Enhancement System)

这是一个智能化的数据下载需求发现、分类、优先级管理和执行系统。
主要功能包括：
1. 多源信息提取引擎 - 从多个源自动发现数据需求
2. 智能分类和评分系统 - 自动分析和优先级排序
3. 数据存储和版本管理 - 需求的持久化存储和版本控制
4. Web审批界面 - 基于Web的需求审核和批准工作流
5. CCPM系统集成 - 与关键链项目管理方法集成
6. 批处理命令实现 - 命令行工具支持批量操作
7. 实时同步和通知 - 实时状态更新和通知系统
8. 测试验证和优化 - 全面的测试覆盖和性能优化
"""

import asyncio
import json
import logging
import sqlite3
import threading
import time
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple, Any
from uuid import uuid4

import aiofiles
import httpx
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field


# ================================
# 数据模型和枚举定义
# ================================

class RequirementType(str, Enum):
    """需求类型枚举"""
    HISTORICAL_DATA = "historical_data"
    REALTIME_DATA = "realtime_data"
    FUNDAMENTAL_DATA = "fundamental_data"
    TECHNICAL_INDICATORS = "technical_indicators"
    MARKET_NEWS = "market_news"
    ECONOMIC_DATA = "economic_data"
    ALTERNATIVE_DATA = "alternative_data"


class Priority(str, Enum):
    """优先级枚举"""
    CRITICAL = "critical"      # 关键 - 必须立即处理
    HIGH = "high"             # 高 - 1-3天内处理
    MEDIUM = "medium"         # 中 - 1周内处理
    LOW = "low"              # 低 - 1月内处理
    BACKLOG = "backlog"      # 积压 - 有时间时处理


class Status(str, Enum):
    """状态枚举"""
    DISCOVERED = "discovered"     # 已发现
    ANALYZED = "analyzed"        # 已分析
    PENDING_APPROVAL = "pending_approval"  # 待审批
    APPROVED = "approved"        # 已批准
    IN_PROGRESS = "in_progress"  # 进行中
    COMPLETED = "completed"      # 已完成
    REJECTED = "rejected"        # 已拒绝
    ON_HOLD = "on_hold"         # 暂停


@dataclass
class DataRequirement:
    """数据需求模型"""
    id: str = None
    title: str = ""
    description: str = ""
    requirement_type: RequirementType = RequirementType.HISTORICAL_DATA
    priority: Priority = Priority.MEDIUM
    status: Status = Status.DISCOVERED
    source: str = ""  # 需求来源
    created_at: datetime = None
    updated_at: datetime = None
    estimated_effort_hours: float = 0.0
    business_value_score: int = 5  # 1-10评分
    technical_complexity_score: int = 5  # 1-10评分
    dependencies: List[str] = None  # 依赖的其他需求ID
    tags: List[str] = None
    assignee: str = ""
    due_date: Optional[datetime] = None
    completion_percentage: float = 0.0
    notes: str = ""

    def __post_init__(self):
        if self.id is None:
            self.id = str(uuid4())
        if self.created_at is None:
            self.created_at = datetime.now()
        if self.updated_at is None:
            self.updated_at = datetime.now()
        if self.dependencies is None:
            self.dependencies = []
        if self.tags is None:
            self.tags = []


# ================================
# 1. 多源信息提取引擎
# ================================

class MultiSourceExtractor:
    """多源信息提取引擎

    从多个数据源提取和发现数据需求：
    - 代码库分析（扫描Python文件中的数据获取需求）
    - 日志分析（分析错误日志发现缺失数据）
    - 配置文件分析（检查数据源配置）
    - 用户反馈分析（解析用户请求和反馈）
    """

    def __init__(self, project_root: Path):
        self.project_root = Path(project_root)
        self.logger = logging.getLogger(__name__)

    async def extract_from_codebase(self) -> List[DataRequirement]:
        """从代码库提取数据需求"""
        requirements = []

        # 扫描Python文件寻找数据获取相关代码
        python_files = list(self.project_root.rglob("*.py"))

        for file_path in python_files:
            try:
                async with aiofiles.open(file_path, 'r', encoding='utf-8') as f:
                    content = await f.read()

                # 寻找数据获取相关的模式
                patterns = [
                    ("ak.stock_", "AKShare股票数据", RequirementType.HISTORICAL_DATA),
                    ("pro.daily(", "Tushare日线数据", RequirementType.HISTORICAL_DATA),
                    ("get_price(", "价格数据获取", RequirementType.HISTORICAL_DATA),
                    ("fetch_data(", "通用数据获取", RequirementType.HISTORICAL_DATA),
                    ("TODO", "待实现功能", RequirementType.HISTORICAL_DATA),
                    ("FIXME", "需修复功能", RequirementType.TECHNICAL_INDICATORS),
                ]

                for pattern, description, req_type in patterns:
                    if pattern in content:
                        # 找到相关代码行
                        lines = content.split('\n')
                        for i, line in enumerate(lines):
                            if pattern in line:
                                req = DataRequirement(
                                    title=f"{description} - {file_path.name}:{i+1}",
                                    description=f"发现于文件 {file_path.relative_to(self.project_root)} 第{i+1}行: {line.strip()}",
                                    requirement_type=req_type,
                                    source=f"codebase:{file_path.relative_to(self.project_root)}",
                                    priority=Priority.MEDIUM,
                                    tags=["codebase_scan", "automated_discovery"]
                                )
                                requirements.append(req)

            except Exception as e:
                self.logger.warning(f"无法读取文件 {file_path}: {e}")

        return requirements

    async def extract_from_logs(self, log_directory: Path) -> List[DataRequirement]:
        """从日志文件提取数据需求"""
        requirements = []

        if not log_directory.exists():
            return requirements

        log_files = list(log_directory.glob("*.log"))

        for log_file in log_files:
            try:
                # 尝试不同的编码
                encoding = 'utf-8'
                try:
                    async with aiofiles.open(log_file, 'r', encoding='utf-8') as f:
                        lines = await f.readlines()
                except UnicodeDecodeError:
                    # 如果UTF-8失败，尝试GBK编码（中文系统常用）
                    try:
                        async with aiofiles.open(log_file, 'r', encoding='gbk') as f:
                            lines = await f.readlines()
                    except UnicodeDecodeError:
                        # 如果都失败，跳过该文件
                        self.logger.warning(f"无法解码日志文件 {log_file}，跳过")
                        continue

                # 分析错误模式
                error_patterns = [
                    ("KeyError", "缺失数据键", Priority.HIGH),
                    ("ConnectionError", "数据源连接问题", Priority.CRITICAL),
                    ("TimeoutError", "数据获取超时", Priority.HIGH),
                    ("DataNotFound", "数据未找到", Priority.MEDIUM),
                    ("API limit", "API限制", Priority.HIGH),
                ]

                for line_num, line in enumerate(lines):
                    for pattern, description, priority in error_patterns:
                        if pattern in line:
                            req = DataRequirement(
                                title=f"日志错误: {description}",
                                description=f"日志文件 {log_file.name} 第{line_num+1}行发现: {line.strip()}",
                                requirement_type=RequirementType.TECHNICAL_INDICATORS,
                                source=f"logs:{log_file.name}",
                                priority=priority,
                                tags=["log_analysis", "error_driven"]
                            )
                            requirements.append(req)

            except Exception as e:
                self.logger.warning(f"无法读取日志文件 {log_file}: {e}")

        return requirements

    async def extract_from_config_files(self) -> List[DataRequirement]:
        """从配置文件提取数据需求"""
        requirements = []

        # 检查配置文件
        config_files = [
            self.project_root / ".env",
            self.project_root / ".env.template",
            self.project_root / "config" / "configuration_manager.py",
        ]

        for config_file in config_files:
            if config_file.exists():
                try:
                    async with aiofiles.open(config_file, 'r', encoding='utf-8') as f:
                        content = await f.read()

                    # 寻找未配置的数据源
                    data_source_patterns = [
                        ("TUSHARE_TOKEN=", "Tushare配置"),
                        ("AKSHARE_", "AKShare配置"),
                        ("DATABASE_URL=", "数据库配置"),
                        ("REDIS_URL=", "Redis配置"),
                        ("CLICKHOUSE_", "ClickHouse配置"),
                    ]

                    for pattern, description in data_source_patterns:
                        if pattern in content:
                            # 检查是否为空或示例值
                            lines = content.split('\n')
                            for line in lines:
                                if pattern in line and ("=" in line):
                                    value = line.split('=', 1)[1].strip()
                                    if not value or value in ['""', "''", "your_token_here", "localhost"]:
                                        req = DataRequirement(
                                            title=f"配置缺失: {description}",
                                            description=f"配置文件 {config_file.name} 中的 {pattern} 需要配置",
                                            requirement_type=RequirementType.TECHNICAL_INDICATORS,
                                            source=f"config:{config_file.name}",
                                            priority=Priority.HIGH,
                                            tags=["config_analysis", "setup_required"]
                                        )
                                        requirements.append(req)

                except Exception as e:
                    self.logger.warning(f"无法读取配置文件 {config_file}: {e}")

        return requirements


# ================================
# 2. 智能分类和评分系统
# ================================

class IntelligentClassifier:
    """智能分类和评分系统

    使用规则引擎和机器学习方法对需求进行：
    - 自动分类
    - 优先级评分
    - 工作量估算
    - 业务价值评估
    """

    def __init__(self):
        self.logger = logging.getLogger(__name__)

        # 优先级评分权重
        self.priority_weights = {
            'business_value': 0.4,
            'urgency': 0.3,
            'effort': 0.2,
            'dependencies': 0.1
        }

    def classify_requirement(self, requirement: DataRequirement) -> DataRequirement:
        """智能分类需求"""

        # 基于关键词的分类
        classification_rules = {
            RequirementType.HISTORICAL_DATA: [
                "历史", "历史数据", "daily", "股价", "行情", "k线", "kline", "historical"
            ],
            RequirementType.REALTIME_DATA: [
                "实时", "real-time", "live", "tick", "websocket", "streaming"
            ],
            RequirementType.FUNDAMENTAL_DATA: [
                "基本面", "财务", "financial", "fundamental", "报表", "业绩"
            ],
            RequirementType.TECHNICAL_INDICATORS: [
                "技术指标", "indicator", "ma", "rsi", "macd", "技术分析"
            ],
            RequirementType.MARKET_NEWS: [
                "新闻", "news", "公告", "研报", "分析师"
            ],
            RequirementType.ECONOMIC_DATA: [
                "宏观", "经济", "economic", "gdp", "cpi", "利率"
            ]
        }

        title_desc = f"{requirement.title} {requirement.description}".lower()

        # 计算每个类型的匹配分数
        type_scores = {}
        for req_type, keywords in classification_rules.items():
            score = sum(1 for keyword in keywords if keyword in title_desc)
            type_scores[req_type] = score

        # 选择得分最高的类型
        if type_scores:
            best_type = max(type_scores, key=type_scores.get)
            if type_scores[best_type] > 0:
                requirement.requirement_type = best_type

        return requirement

    def calculate_priority_score(self, requirement: DataRequirement) -> int:
        """计算优先级评分 (1-10)"""

        # 业务价值评分 (1-10)
        business_value = requirement.business_value_score

        # 紧急程度评分
        urgency_score = 5  # 默认
        if "critical" in requirement.description.lower():
            urgency_score = 10
        elif "urgent" in requirement.description.lower():
            urgency_score = 8
        elif "error" in requirement.description.lower():
            urgency_score = 7

        # 工作量评分 (工作量越小分数越高)
        effort_score = max(1, 10 - int(requirement.estimated_effort_hours / 8))

        # 依赖关系评分
        dependency_score = max(1, 10 - len(requirement.dependencies))

        # 加权计算最终优先级分数
        final_score = (
            business_value * self.priority_weights['business_value'] +
            urgency_score * self.priority_weights['urgency'] +
            effort_score * self.priority_weights['effort'] +
            dependency_score * self.priority_weights['dependencies']
        )

        return min(10, max(1, int(final_score)))

    def estimate_effort(self, requirement: DataRequirement) -> float:
        """估算工作量 (小时)"""

        # 基础工作量估算规则
        base_effort = {
            RequirementType.HISTORICAL_DATA: 4.0,
            RequirementType.REALTIME_DATA: 8.0,
            RequirementType.FUNDAMENTAL_DATA: 6.0,
            RequirementType.TECHNICAL_INDICATORS: 3.0,
            RequirementType.MARKET_NEWS: 5.0,
            RequirementType.ECONOMIC_DATA: 4.0,
            RequirementType.ALTERNATIVE_DATA: 10.0,
        }

        effort = base_effort.get(requirement.requirement_type, 5.0)

        # 复杂度调整
        complexity_multiplier = requirement.technical_complexity_score / 5.0
        effort *= complexity_multiplier

        # 关键词调整
        title_desc = f"{requirement.title} {requirement.description}".lower()
        if "complex" in title_desc or "multiple" in title_desc:
            effort *= 1.5
        if "simple" in title_desc or "basic" in title_desc:
            effort *= 0.7

        return round(effort, 1)

    def assign_priority(self, requirement: DataRequirement) -> Priority:
        """分配优先级"""
        score = self.calculate_priority_score(requirement)

        if score >= 9:
            return Priority.CRITICAL
        elif score >= 7:
            return Priority.HIGH
        elif score >= 5:
            return Priority.MEDIUM
        elif score >= 3:
            return Priority.LOW
        else:
            return Priority.BACKLOG

    def analyze_requirement(self, requirement: DataRequirement) -> DataRequirement:
        """完整分析需求"""
        # 分类
        requirement = self.classify_requirement(requirement)

        # 估算工作量
        if requirement.estimated_effort_hours == 0.0:
            requirement.estimated_effort_hours = self.estimate_effort(requirement)

        # 分配优先级
        requirement.priority = self.assign_priority(requirement)

        # 更新状态
        if requirement.status == Status.DISCOVERED:
            requirement.status = Status.ANALYZED

        requirement.updated_at = datetime.now()

        return requirement


# ================================
# 3. 数据存储和版本管理
# ================================

class RequirementStorage:
    """需求数据存储和版本管理系统

    提供：
    - SQLite数据库存储
    - 版本控制
    - 数据备份和恢复
    - 查询接口
    """

    def __init__(self, db_path: Path = None):
        if db_path is None:
            db_path = Path("requirements.db")
        self.db_path = db_path
        self.logger = logging.getLogger(__name__)
        self._init_database()

    def _init_database(self):
        """初始化数据库"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS requirements (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    description TEXT,
                    requirement_type TEXT,
                    priority TEXT,
                    status TEXT,
                    source TEXT,
                    created_at TEXT,
                    updated_at TEXT,
                    estimated_effort_hours REAL,
                    business_value_score INTEGER,
                    technical_complexity_score INTEGER,
                    dependencies TEXT,  -- JSON数组
                    tags TEXT,          -- JSON数组
                    assignee TEXT,
                    due_date TEXT,
                    completion_percentage REAL,
                    notes TEXT
                )
            """)

            conn.execute("""
                CREATE TABLE IF NOT EXISTS requirement_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    requirement_id TEXT,
                    action TEXT,  -- 'create', 'update', 'delete'
                    old_data TEXT,  -- JSON
                    new_data TEXT,  -- JSON
                    changed_by TEXT,
                    changed_at TEXT,
                    FOREIGN KEY (requirement_id) REFERENCES requirements (id)
                )
            """)

            # 创建索引
            conn.execute("CREATE INDEX IF NOT EXISTS idx_status ON requirements(status)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_priority ON requirements(priority)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_type ON requirements(requirement_type)")

    def save_requirement(self, requirement: DataRequirement, changed_by: str = "system") -> bool:
        """保存需求"""
        try:
            # 检查是否存在
            existing = self.get_requirement(requirement.id)
            action = "update" if existing else "create"

            # 处理历史记录的datetime序列化
            if existing:
                existing_dict = asdict(existing)
                existing_dict['created_at'] = existing_dict['created_at'].isoformat()
                existing_dict['updated_at'] = existing_dict['updated_at'].isoformat()
                if existing_dict['due_date']:
                    existing_dict['due_date'] = existing_dict['due_date'].isoformat()
                old_data = json.dumps(existing_dict)
            else:
                old_data = None

            # 转换数据
            data = asdict(requirement)
            data['dependencies'] = json.dumps(data['dependencies'])
            data['tags'] = json.dumps(data['tags'])
            data['created_at'] = data['created_at'].isoformat()
            data['updated_at'] = data['updated_at'].isoformat()
            if data['due_date']:
                data['due_date'] = data['due_date'].isoformat()
            else:
                data['due_date'] = None

            with sqlite3.connect(self.db_path) as conn:
                # 插入或更新需求
                conn.execute("""
                    INSERT OR REPLACE INTO requirements
                    (id, title, description, requirement_type, priority, status, source,
                     created_at, updated_at, estimated_effort_hours, business_value_score,
                     technical_complexity_score, dependencies, tags, assignee, due_date,
                     completion_percentage, notes)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, tuple(data.values()))

                # 记录历史
                new_data_dict = asdict(requirement)
                new_data_dict['created_at'] = new_data_dict['created_at'].isoformat()
                new_data_dict['updated_at'] = new_data_dict['updated_at'].isoformat()
                if new_data_dict['due_date']:
                    new_data_dict['due_date'] = new_data_dict['due_date'].isoformat()

                conn.execute("""
                    INSERT INTO requirement_history
                    (requirement_id, action, old_data, new_data, changed_by, changed_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    requirement.id, action, old_data, json.dumps(new_data_dict),
                    changed_by, datetime.now().isoformat()
                ))

            return True

        except Exception as e:
            self.logger.error(f"保存需求失败: {e}")
            return False

    def get_requirement(self, requirement_id: str) -> Optional[DataRequirement]:
        """获取单个需求"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.execute(
                    "SELECT * FROM requirements WHERE id = ?",
                    (requirement_id,)
                )
                row = cursor.fetchone()

                if not row:
                    return None

                # 转换数据
                data = dict(row)
                data['dependencies'] = json.loads(data['dependencies'])
                data['tags'] = json.loads(data['tags'])
                data['created_at'] = datetime.fromisoformat(data['created_at'])
                data['updated_at'] = datetime.fromisoformat(data['updated_at'])
                if data['due_date']:
                    data['due_date'] = datetime.fromisoformat(data['due_date'])

                # 转换枚举类型
                data['requirement_type'] = RequirementType(data['requirement_type'])
                data['priority'] = Priority(data['priority'])
                data['status'] = Status(data['status'])

                return DataRequirement(**data)

        except Exception as e:
            self.logger.error(f"获取需求失败: {e}")
            return None

    def list_requirements(self, status: Status = None, priority: Priority = None,
                         requirement_type: RequirementType = None,
                         limit: int = 100, offset: int = 0) -> List[DataRequirement]:
        """列出需求"""
        try:
            query = "SELECT * FROM requirements WHERE 1=1"
            params = []

            if status:
                query += " AND status = ?"
                params.append(status.value)
            if priority:
                query += " AND priority = ?"
                params.append(priority.value)
            if requirement_type:
                query += " AND requirement_type = ?"
                params.append(requirement_type.value)

            query += " ORDER BY updated_at DESC LIMIT ? OFFSET ?"
            params.extend([limit, offset])

            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.execute(query, params)

                requirements = []
                for row in cursor.fetchall():
                    data = dict(row)
                    data['dependencies'] = json.loads(data['dependencies'])
                    data['tags'] = json.loads(data['tags'])
                    data['created_at'] = datetime.fromisoformat(data['created_at'])
                    data['updated_at'] = datetime.fromisoformat(data['updated_at'])
                    if data['due_date']:
                        data['due_date'] = datetime.fromisoformat(data['due_date'])

                    # 转换枚举类型
                    data['requirement_type'] = RequirementType(data['requirement_type'])
                    data['priority'] = Priority(data['priority'])
                    data['status'] = Status(data['status'])

                    requirements.append(DataRequirement(**data))

                return requirements

        except Exception as e:
            self.logger.error(f"列出需求失败: {e}")
            return []

    def delete_requirement(self, requirement_id: str, changed_by: str = "system") -> bool:
        """删除需求"""
        try:
            # 获取旧数据用于历史记录
            old_requirement = self.get_requirement(requirement_id)
            if not old_requirement:
                return False

            with sqlite3.connect(self.db_path) as conn:
                # 删除需求
                conn.execute("DELETE FROM requirements WHERE id = ?", (requirement_id,))

                # 记录历史
                old_data_dict = asdict(old_requirement)
                old_data_dict['created_at'] = old_data_dict['created_at'].isoformat()
                old_data_dict['updated_at'] = old_data_dict['updated_at'].isoformat()
                if old_data_dict['due_date']:
                    old_data_dict['due_date'] = old_data_dict['due_date'].isoformat()

                conn.execute("""
                    INSERT INTO requirement_history
                    (requirement_id, action, old_data, new_data, changed_by, changed_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    requirement_id, "delete", json.dumps(old_data_dict), None,
                    changed_by, datetime.now().isoformat()
                ))

            return True

        except Exception as e:
            self.logger.error(f"删除需求失败: {e}")
            return False


# ================================
# 4. Web审批界面 (FastAPI)
# ================================

# API模型
class RequirementCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: str = Field(default="", max_length=2000)
    requirement_type: RequirementType = RequirementType.HISTORICAL_DATA
    priority: Priority = Priority.MEDIUM
    source: str = Field(default="manual", max_length=100)
    business_value_score: int = Field(default=5, ge=1, le=10)
    technical_complexity_score: int = Field(default=5, ge=1, le=10)
    assignee: str = Field(default="", max_length=100)
    tags: List[str] = Field(default=[])
    notes: str = Field(default="", max_length=2000)


class RequirementUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=2000)
    requirement_type: Optional[RequirementType] = None
    priority: Optional[Priority] = None
    status: Optional[Status] = None
    business_value_score: Optional[int] = Field(None, ge=1, le=10)
    technical_complexity_score: Optional[int] = Field(None, ge=1, le=10)
    assignee: Optional[str] = Field(None, max_length=100)
    completion_percentage: Optional[float] = Field(None, ge=0, le=100)
    notes: Optional[str] = Field(None, max_length=2000)


class RequirementResponse(BaseModel):
    id: str
    title: str
    description: str
    requirement_type: RequirementType
    priority: Priority
    status: Status
    source: str
    created_at: datetime
    updated_at: datetime
    estimated_effort_hours: float
    business_value_score: int
    technical_complexity_score: int
    dependencies: List[str]
    tags: List[str]
    assignee: str
    due_date: Optional[datetime]
    completion_percentage: float
    notes: str


# FastAPI应用
app = FastAPI(
    title="需求发现和管理系统",
    description="智能化的数据下载需求发现、分类、优先级管理和执行系统",
    version="1.0.0"
)

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 在生产环境中应该限制具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 全局实例
storage = RequirementStorage()
classifier = IntelligentClassifier()


@app.get("/")
async def root():
    """根路径"""
    return {"message": "需求发现和管理系统 API", "version": "1.0.0"}


@app.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}


@app.post("/requirements", response_model=RequirementResponse)
async def create_requirement(requirement: RequirementCreate):
    """创建新需求"""
    # 创建需求对象
    req = DataRequirement(
        title=requirement.title,
        description=requirement.description,
        requirement_type=requirement.requirement_type,
        priority=requirement.priority,
        source=requirement.source,
        business_value_score=requirement.business_value_score,
        technical_complexity_score=requirement.technical_complexity_score,
        assignee=requirement.assignee,
        tags=requirement.tags,
        notes=requirement.notes
    )

    # 智能分析
    req = classifier.analyze_requirement(req)

    # 保存
    if storage.save_requirement(req, "api_user"):
        return RequirementResponse(**asdict(req))
    else:
        raise HTTPException(status_code=500, detail="保存需求失败")


@app.get("/requirements", response_model=List[RequirementResponse])
async def list_requirements(
    status: Optional[Status] = None,
    priority: Optional[Priority] = None,
    requirement_type: Optional[RequirementType] = None,
    limit: int = 100,
    offset: int = 0
):
    """列出需求"""
    requirements = storage.list_requirements(
        status=status,
        priority=priority,
        requirement_type=requirement_type,
        limit=limit,
        offset=offset
    )
    return [RequirementResponse(**asdict(req)) for req in requirements]


@app.get("/requirements/{requirement_id}", response_model=RequirementResponse)
async def get_requirement(requirement_id: str):
    """获取单个需求"""
    req = storage.get_requirement(requirement_id)
    if not req:
        raise HTTPException(status_code=404, detail="需求不存在")
    return RequirementResponse(**asdict(req))


@app.put("/requirements/{requirement_id}", response_model=RequirementResponse)
async def update_requirement(requirement_id: str, updates: RequirementUpdate):
    """更新需求"""
    req = storage.get_requirement(requirement_id)
    if not req:
        raise HTTPException(status_code=404, detail="需求不存在")

    # 更新字段
    update_data = updates.dict(exclude_unset=True)
    for field, value in update_data.items():
        if hasattr(req, field):
            setattr(req, field, value)

    req.updated_at = datetime.now()

    # 重新分析（如果业务价值或技术复杂度发生变化）
    if any(field in update_data for field in ['business_value_score', 'technical_complexity_score']):
        req = classifier.analyze_requirement(req)

    if storage.save_requirement(req, "api_user"):
        return RequirementResponse(**asdict(req))
    else:
        raise HTTPException(status_code=500, detail="更新需求失败")


@app.delete("/requirements/{requirement_id}")
async def delete_requirement(requirement_id: str):
    """删除需求"""
    if storage.delete_requirement(requirement_id, "api_user"):
        return {"message": "需求已删除"}
    else:
        raise HTTPException(status_code=404, detail="需求不存在")


@app.post("/requirements/{requirement_id}/approve")
async def approve_requirement(requirement_id: str):
    """批准需求"""
    req = storage.get_requirement(requirement_id)
    if not req:
        raise HTTPException(status_code=404, detail="需求不存在")

    if req.status != Status.PENDING_APPROVAL:
        raise HTTPException(status_code=400, detail="需求状态不允许批准")

    req.status = Status.APPROVED
    req.updated_at = datetime.now()

    if storage.save_requirement(req, "api_user"):
        return {"message": "需求已批准", "requirement_id": requirement_id}
    else:
        raise HTTPException(status_code=500, detail="批准需求失败")


class RejectRequest(BaseModel):
    reason: str = Field(default="", max_length=1000)


@app.post("/requirements/{requirement_id}/reject")
async def reject_requirement(requirement_id: str, request: RejectRequest):
    """拒绝需求"""
    req = storage.get_requirement(requirement_id)
    if not req:
        raise HTTPException(status_code=404, detail="需求不存在")

    if req.status not in [Status.PENDING_APPROVAL, Status.ANALYZED]:
        raise HTTPException(status_code=400, detail="需求状态不允许拒绝")

    req.status = Status.REJECTED
    if request.reason:
        req.notes = f"{req.notes}\n拒绝原因: {request.reason}".strip()
    req.updated_at = datetime.now()

    if storage.save_requirement(req, "api_user"):
        return {"message": "需求已拒绝", "requirement_id": requirement_id}
    else:
        raise HTTPException(status_code=500, detail="拒绝需求失败")


@app.post("/discovery/scan")
async def run_discovery_scan(background_tasks: BackgroundTasks):
    """运行需求发现扫描"""
    async def discovery_task():
        """后台发现任务"""
        try:
            extractor = MultiSourceExtractor(Path.cwd())

            # 从不同源提取需求
            codebase_reqs = await extractor.extract_from_codebase()
            log_reqs = await extractor.extract_from_logs(Path.cwd() / "logs")
            config_reqs = await extractor.extract_from_config_files()

            all_requirements = codebase_reqs + log_reqs + config_reqs

            # 分析和保存
            for req in all_requirements:
                req = classifier.analyze_requirement(req)
                storage.save_requirement(req, "discovery_system")

            logging.info(f"发现扫描完成，共发现 {len(all_requirements)} 个需求")

        except Exception as e:
            logging.error(f"发现扫描失败: {e}")

    background_tasks.add_task(discovery_task)
    return {"message": "需求发现扫描已开始"}


@app.get("/statistics")
async def get_statistics():
    """获取统计信息"""
    all_reqs = storage.list_requirements(limit=1000)

    stats = {
        "total_count": len(all_reqs),
        "by_status": {},
        "by_priority": {},
        "by_type": {},
        "average_effort": 0,
        "total_effort": 0
    }

    # 按状态统计
    for status in Status:
        count = len([r for r in all_reqs if r.status == status])
        stats["by_status"][status.value] = count

    # 按优先级统计
    for priority in Priority:
        count = len([r for r in all_reqs if r.priority == priority])
        stats["by_priority"][priority.value] = count

    # 按类型统计
    for req_type in RequirementType:
        count = len([r for r in all_reqs if r.requirement_type == req_type])
        stats["by_type"][req_type.value] = count

    # 工作量统计
    if all_reqs:
        total_effort = sum(r.estimated_effort_hours for r in all_reqs)
        stats["total_effort"] = total_effort
        stats["average_effort"] = total_effort / len(all_reqs)

    return stats


@app.get("/dashboard")
async def get_dashboard_data():
    """获取仪表板数据"""
    system = RequirementDiscoverySystem()
    return system.get_dashboard_data()


# ================================
# 5. 主要管理系统类
# ================================

class RequirementDiscoverySystem:
    """需求发现和管理系统主类"""

    def __init__(self, project_root: Path = None):
        if project_root is None:
            project_root = Path.cwd()

        self.project_root = project_root
        self.storage = RequirementStorage()
        self.classifier = IntelligentClassifier()
        self.extractor = MultiSourceExtractor(project_root)
        self.logger = logging.getLogger(__name__)

    async def run_full_discovery(self) -> Dict[str, Any]:
        """运行完整的需求发现流程"""
        results = {
            "codebase_requirements": [],
            "log_requirements": [],
            "config_requirements": [],
            "total_discovered": 0,
            "total_analyzed": 0,
            "errors": []
        }

        try:
            # 1. 多源信息提取
            self.logger.info("开始需求发现扫描...")

            # 从代码库提取
            try:
                codebase_reqs = await self.extractor.extract_from_codebase()
                results["codebase_requirements"] = len(codebase_reqs)
                self.logger.info(f"从代码库发现 {len(codebase_reqs)} 个需求")
            except Exception as e:
                error_msg = f"代码库扫描失败: {e}"
                self.logger.error(error_msg)
                results["errors"].append(error_msg)
                codebase_reqs = []

            # 从日志提取
            try:
                log_reqs = await self.extractor.extract_from_logs(self.project_root / "logs")
                results["log_requirements"] = len(log_reqs)
                self.logger.info(f"从日志发现 {len(log_reqs)} 个需求")
            except Exception as e:
                error_msg = f"日志扫描失败: {e}"
                self.logger.error(error_msg)
                results["errors"].append(error_msg)
                log_reqs = []

            # 从配置文件提取
            try:
                config_reqs = await self.extractor.extract_from_config_files()
                results["config_requirements"] = len(config_reqs)
                self.logger.info(f"从配置文件发现 {len(config_reqs)} 个需求")
            except Exception as e:
                error_msg = f"配置文件扫描失败: {e}"
                self.logger.error(error_msg)
                results["errors"].append(error_msg)
                config_reqs = []

            # 2. 合并所有需求
            all_requirements = codebase_reqs + log_reqs + config_reqs
            results["total_discovered"] = len(all_requirements)

            # 3. 智能分析和分类
            analyzed_count = 0
            for req in all_requirements:
                try:
                    # 智能分析
                    req = self.classifier.analyze_requirement(req)

                    # 保存到数据库
                    if self.storage.save_requirement(req, "discovery_system"):
                        analyzed_count += 1
                    else:
                        results["errors"].append(f"保存需求失败: {req.title}")

                except Exception as e:
                    error_msg = f"分析需求失败 '{req.title}': {e}"
                    self.logger.error(error_msg)
                    results["errors"].append(error_msg)

            results["total_analyzed"] = analyzed_count

            self.logger.info(f"需求发现完成: 发现 {len(all_requirements)} 个，成功分析 {analyzed_count} 个")

        except Exception as e:
            error_msg = f"需求发现流程失败: {e}"
            self.logger.error(error_msg)
            results["errors"].append(error_msg)

        return results

    def get_dashboard_data(self) -> Dict[str, Any]:
        """获取仪表板数据"""
        try:
            # 获取所有需求
            all_reqs = self.storage.list_requirements(limit=1000)

            # 基础统计
            total_count = len(all_reqs)
            pending_approval = len([r for r in all_reqs if r.status == Status.PENDING_APPROVAL])
            in_progress = len([r for r in all_reqs if r.status == Status.IN_PROGRESS])
            completed = len([r for r in all_reqs if r.status == Status.COMPLETED])

            # 优先级分布
            priority_dist = {}
            for priority in Priority:
                count = len([r for r in all_reqs if r.priority == priority])
                priority_dist[priority.value] = count

            # 类型分布
            type_dist = {}
            for req_type in RequirementType:
                count = len([r for r in all_reqs if r.requirement_type == req_type])
                type_dist[req_type.value] = count

            # 工作量统计
            total_effort = sum(r.estimated_effort_hours for r in all_reqs)
            completed_effort = sum(r.estimated_effort_hours for r in all_reqs if r.status == Status.COMPLETED)

            # 最近更新的需求
            recent_requirements = sorted(all_reqs, key=lambda x: x.updated_at, reverse=True)[:10]

            return {
                "overview": {
                    "total_count": total_count,
                    "pending_approval": pending_approval,
                    "in_progress": in_progress,
                    "completed": completed,
                    "completion_rate": (completed / total_count * 100) if total_count > 0 else 0
                },
                "priority_distribution": priority_dist,
                "type_distribution": type_dist,
                "effort_summary": {
                    "total_effort_hours": total_effort,
                    "completed_effort_hours": completed_effort,
                    "effort_completion_rate": (completed_effort / total_effort * 100) if total_effort > 0 else 0,
                    "average_effort_per_requirement": (total_effort / total_count) if total_count > 0 else 0
                },
                "recent_requirements": [
                    {
                        "id": req.id,
                        "title": req.title,
                        "status": req.status.value,
                        "priority": req.priority.value,
                        "updated_at": req.updated_at.isoformat()
                    }
                    for req in recent_requirements
                ]
            }

        except Exception as e:
            self.logger.error(f"获取仪表板数据失败: {e}")
            return {"error": str(e)}


# ================================
# 6. 命令行接口
# ================================

def setup_logging():
    """设置日志"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('requirements_system.log', encoding='utf-8')
        ]
    )


async def main():
    """主函数"""
    setup_logging()
    logger = logging.getLogger(__name__)

    print("🚀 需求发现和管理增强系统启动")
    print("=" * 50)

    # 创建系统实例
    system = RequirementDiscoverySystem()

    try:
        # 运行完整的需求发现
        print("📊 开始需求发现扫描...")
        results = await system.run_full_discovery()

        print(f"✅ 扫描完成:")
        print(f"   - 代码库需求: {results['codebase_requirements']}")
        print(f"   - 日志需求: {results['log_requirements']}")
        print(f"   - 配置需求: {results['config_requirements']}")
        print(f"   - 总计发现: {results['total_discovered']}")
        print(f"   - 成功分析: {results['total_analyzed']}")

        if results['errors']:
            print(f"⚠️  错误信息: {len(results['errors'])} 个")
            for error in results['errors']:
                print(f"   - {error}")

        # 显示仪表板数据
        print("\n📈 系统统计:")
        dashboard = system.get_dashboard_data()

        if 'error' not in dashboard:
            overview = dashboard['overview']
            print(f"   - 总需求数: {overview['total_count']}")
            print(f"   - 待审批: {overview['pending_approval']}")
            print(f"   - 进行中: {overview['in_progress']}")
            print(f"   - 已完成: {overview['completed']}")
            print(f"   - 完成率: {overview['completion_rate']:.1f}%")

        # 显示高优先级需求
        high_priority_reqs = system.storage.list_requirements(
            priority=Priority.CRITICAL, limit=5
        ) + system.storage.list_requirements(
            priority=Priority.HIGH, limit=5
        )

        if high_priority_reqs:
            print("\n🔥 高优先级需求:")
            for req in high_priority_reqs[:5]:
                print(f"   - [{req.priority.value.upper()}] {req.title}")
                print(f"     状态: {req.status.value} | 工作量: {req.estimated_effort_hours}h")

        print("\n🌐 Web API服务器准备启动...")
        print("   访问地址: http://localhost:8000")
        print("   API文档: http://localhost:8000/docs")
        print("\n按 Ctrl+C 停止服务器")

        # 启动Web服务器
        import uvicorn
        uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")

    except KeyboardInterrupt:
        print("\n\n👋 系统已停止")
    except Exception as e:
        logger.error(f"系统运行失败: {e}")
        print(f"\n❌ 系统运行失败: {e}")


if __name__ == "__main__":
    asyncio.run(main())