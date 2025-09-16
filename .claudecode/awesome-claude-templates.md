# Awesome Claude Code Templates for lianghuakaifa_v2

## 🎯 项目专用模板

### 量化策略开发模板
```claude
/claude-strategy 策略名称
- 创建五层架构策略模块
- 自动生成测试文件
- 集成回测框架
- 更新文档结构
```

### MCP知识管理模板
```claude
/claude-mcp-learn 主题
- 使用COAIA创建学习计划
- Memory Keeper管理学习进度
- 自动结构化笔记
- 知识图谱更新
```

### 模块开发模板
```claude
/claude-module 模块名称 层级
- 生成对应层级的标准模块
- 自动配置依赖关系
- 创建API接口
- 生成测试用例
```

## 🚀 快捷命令配置

### 项目导航
```claude
/nav-docs - 快速打开docs_vnext导航
/nav-arch - 查看五层架构图
/nav-storage - 四层存储配置
```

### 开发工作流
```claude
/dev-start - 启动完整开发环境
/dev-test - 运行测试套件
/dev-lint - 代码质量检查
/dev-deploy - 部署流程
```

### MCP集成命令
```claude
/mcp-status - 查看MCP服务状态
/mcp-sync - 同步知识图谱
/mcp-chart - 创建结构化张力图
```

## 📁 文件模板

### Python模块模板
```python
# 位置：.claudecode/templates/python_module.py
from typing import Optional, Dict, Any
from pydantic import BaseModel
from loguru import logger

class {ModuleName}Config(BaseModel):
    """配置模型"""
    pass

class {ModuleName}Service:
    """业务服务类"""

    def __init__(self, config: {ModuleName}Config):
        self.config = config
        logger.info(f"初始化{ModuleName}服务")

    async def process(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """处理业务逻辑"""
        pass
```

### FastAPI路由模板
```python
# 位置：.claudecode/templates/fastapi_router.py
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from typing import Dict, Any

router = APIRouter(prefix="/{router_name}", tags=["{router_name}"])

class {RouterName}Request(BaseModel):
    """请求模型"""
    pass

class {RouterName}Response(BaseModel):
    """响应模型"""
    pass

@router.post("/", response_model={RouterName}Response)
async def create_{router_name}(request: {RouterName}Request):
    """创建{router_name}"""
    pass
```

## 🔧 配置激活说明

1. **创建.claudecode目录**（如果不存在）
2. **放置模板文件**到对应目录
3. **重启Claude Code**以加载模板
4. **使用斜杠命令**快速调用模板