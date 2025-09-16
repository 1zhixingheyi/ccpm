# {{ROUTER_NAME}} FastAPI 路由模块
# 遵循项目五层架构 - L_GATEWAY 层标准路由模板
# 生成时间: {{TIMESTAMP}}

from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Dict, Any, Optional, List
from loguru import logger
import asyncio
from datetime import datetime

# 导入项目依赖（需要根据实际项目调整）
# from L_SERVICE.{{service_name}} import {{SERVICE_CLASS}}
# from config.configuration_manager import get_config

router = APIRouter(
    prefix="/{{router_name}}",
    tags=["{{router_name}}"],
    responses={
        404: {"description": "资源未找到"},
        500: {"description": "服务器内部错误"}
    }
)

# === 数据模型定义 ===

class {{ROUTER_NAME}}CreateRequest(BaseModel):
    """创建 {{router_name}} 的请求模型"""
    name: str = Field(..., min_length=1, max_length=100, description="名称")
    description: Optional[str] = Field(None, max_length=500, description="描述")
    config: Optional[Dict[str, Any]] = Field(default_factory=dict, description="配置参数")
    enabled: bool = Field(default=True, description="是否启用")
    
    class Config:
        schema_extra = {
            "example": {
                "name": "示例{{router_name}}",
                "description": "这是一个示例{{router_name}}描述",
                "config": {"param1": "value1"},
                "enabled": True
            }
        }

class {{ROUTER_NAME}}UpdateRequest(BaseModel):
    """更新 {{router_name}} 的请求模型"""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    config: Optional[Dict[str, Any]] = None
    enabled: Optional[bool] = None

class {{ROUTER_NAME}}Response(BaseModel):
    """{{router_name}} 响应模型"""
    id: str = Field(..., description="唯一标识符")
    name: str = Field(..., description="名称")
    description: Optional[str] = Field(None, description="描述")
    config: Dict[str, Any] = Field(default_factory=dict, description="配置参数")
    enabled: bool = Field(..., description="是否启用")
    created_at: datetime = Field(..., description="创建时间")
    updated_at: datetime = Field(..., description="更新时间")
    status: str = Field(..., description="当前状态")

class {{ROUTER_NAME}}ListResponse(BaseModel):
    """{{router_name}} 列表响应模型"""
    items: List[{{ROUTER_NAME}}Response] = Field(..., description="{{router_name}}列表")
    total: int = Field(..., description="总数量")
    page: int = Field(..., description="当前页码")
    size: int = Field(..., description="每页大小")

class HealthCheckResponse(BaseModel):
    """健康检查响应模型"""
    status: str = Field(..., description="健康状态")
    timestamp: datetime = Field(..., description="检查时间")
    details: Optional[Dict[str, Any]] = Field(None, description="详细信息")

# === 依赖注入 ===

async def get_{{router_name}}_service():
    """获取 {{router_name}} 服务实例
    
    这里应该从依赖注入容器中获取服务实例
    """
    # TODO: 实现服务获取逻辑
    # return await get_service_instance({{SERVICE_CLASS}})
    pass

async def validate_{{router_name}}_access({{router_name}}_id: str):
    """验证 {{router_name}} 访问权限"""
    # TODO: 实现权限验证逻辑
    pass

# === API 端点定义 ===

@router.get("/health", response_model=HealthCheckResponse, summary="健康检查")
async def health_check():
    """
    健康检查端点
    
    遵循项目健康检查规范，返回服务状态
    """
    try:
        # TODO: 实现实际的健康检查逻辑
        # service = await get_{{router_name}}_service()
        # health_info = await service.health_check()
        
        return HealthCheckResponse(
            status="healthy",
            timestamp=datetime.now(),
            details={
                "service": "{{router_name}}",
                "version": "1.0.0",
                "latency_ms": 1.5
            }
        )
    except Exception as e:
        logger.error(f"{{router_name}} 健康检查失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"服务不可用: {str(e)}"
        )

@router.post("/", response_model={{ROUTER_NAME}}Response, status_code=status.HTTP_201_CREATED, summary="创建{{router_name}}")
async def create_{{router_name}}(
    request: {{ROUTER_NAME}}CreateRequest,
    background_tasks: BackgroundTasks,
    service = Depends(get_{{router_name}}_service)
):
    """
    创建新的 {{router_name}}
    
    - **name**: {{router_name}} 名称（必填）
    - **description**: {{router_name}} 描述（可选）
    - **config**: 配置参数（可选）
    - **enabled**: 是否启用（默认true）
    """
    try:
        logger.info(f"创建 {{router_name}}: {request.name}")
        
        # TODO: 实现创建逻辑
        # result = await service.create(request)
        
        # 模拟响应
        response = {{ROUTER_NAME}}Response(
            id="{{router_name}}_001",
            name=request.name,
            description=request.description,
            config=request.config,
            enabled=request.enabled,
            created_at=datetime.now(),
            updated_at=datetime.now(),
            status="active"
        )
        
        # 添加后台任务
        background_tasks.add_task(log_{{router_name}}_operation, "create", response.id)
        
        return response
        
    except ValueError as e:
        logger.warning(f"创建 {{router_name}} 参数错误: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"参数错误: {str(e)}"
        )
    except Exception as e:
        logger.error(f"创建 {{router_name}} 失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"创建失败: {str(e)}"
        )

@router.get("/", response_model={{ROUTER_NAME}}ListResponse, summary="获取{{router_name}}列表")
async def list_{{router_name}}s(
    page: int = Field(default=1, ge=1, description="页码"),
    size: int = Field(default=20, ge=1, le=100, description="每页大小"),
    enabled: Optional[bool] = Field(default=None, description="过滤启用状态"),
    search: Optional[str] = Field(default=None, description="搜索关键词"),
    service = Depends(get_{{router_name}}_service)
):
    """
    获取 {{router_name}} 列表
    
    支持分页、过滤和搜索功能
    """
    try:
        logger.info(f"获取 {{router_name}} 列表，页码: {page}, 大小: {size}")
        
        # TODO: 实现列表查询逻辑
        # result = await service.list(page=page, size=size, enabled=enabled, search=search)
        
        # 模拟响应
        items = [
            {{ROUTER_NAME}}Response(
                id=f"{{router_name}}_{i:03d}",
                name=f"{{router_name}} {i}",
                description=f"这是第 {i} 个{{router_name}}",
                config={"param": f"value_{i}"},
                enabled=True,
                created_at=datetime.now(),
                updated_at=datetime.now(),
                status="active"
            ) for i in range(1, min(size + 1, 6))
        ]
        
        return {{ROUTER_NAME}}ListResponse(
            items=items,
            total=100,  # 模拟总数
            page=page,
            size=size
        )
        
    except Exception as e:
        logger.error(f"获取 {{router_name}} 列表失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取列表失败: {str(e)}"
        )

@router.get("/{{{router_name}}_id}", response_model={{ROUTER_NAME}}Response, summary="获取{{router_name}}详情")
async def get_{{router_name}}(
    {{router_name}}_id: str,
    service = Depends(get_{{router_name}}_service),
    _: None = Depends(validate_{{router_name}}_access)
):
    """
    根据ID获取 {{router_name}} 详情
    """
    try:
        logger.info(f"获取 {{router_name}} 详情: {{{router_name}}_id}")
        
        # TODO: 实现获取逻辑
        # result = await service.get_by_id({{router_name}}_id)
        # if not result:
        #     raise HTTPException(status_code=404, detail="{{router_name}} 不存在")
        
        # 模拟响应
        return {{ROUTER_NAME}}Response(
            id={{router_name}}_id,
            name=f"{{router_name}} {{{router_name}}_id}",
            description=f"这是 {{router_name}} {{{router_name}}_id} 的详情",
            config={"param": "value"},
            enabled=True,
            created_at=datetime.now(),
            updated_at=datetime.now(),
            status="active"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取 {{router_name}} 详情失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取详情失败: {str(e)}"
        )

@router.put("/{{{router_name}}_id}", response_model={{ROUTER_NAME}}Response, summary="更新{{router_name}}")
async def update_{{router_name}}(
    {{router_name}}_id: str,
    request: {{ROUTER_NAME}}UpdateRequest,
    service = Depends(get_{{router_name}}_service),
    _: None = Depends(validate_{{router_name}}_access)
):
    """
    更新 {{router_name}} 信息
    """
    try:
        logger.info(f"更新 {{router_name}}: {{{router_name}}_id}")
        
        # TODO: 实现更新逻辑
        # result = await service.update({{router_name}}_id, request)
        
        # 模拟响应
        return {{ROUTER_NAME}}Response(
            id={{router_name}}_id,
            name=request.name or f"Updated {{router_name}}",
            description=request.description or "Updated description",
            config=request.config or {"param": "updated_value"},
            enabled=request.enabled if request.enabled is not None else True,
            created_at=datetime.now(),
            updated_at=datetime.now(),
            status="active"
        )
        
    except ValueError as e:
        logger.warning(f"更新 {{router_name}} 参数错误: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"参数错误: {str(e)}"
        )
    except Exception as e:
        logger.error(f"更新 {{router_name}} 失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"更新失败: {str(e)}"
        )

@router.delete("/{{{router_name}}_id}", status_code=status.HTTP_204_NO_CONTENT, summary="删除{{router_name}}")
async def delete_{{router_name}}(
    {{router_name}}_id: str,
    service = Depends(get_{{router_name}}_service),
    _: None = Depends(validate_{{router_name}}_access)
):
    """
    删除 {{router_name}}
    """
    try:
        logger.info(f"删除 {{router_name}}: {{{router_name}}_id}")
        
        # TODO: 实现删除逻辑
        # await service.delete({{router_name}}_id)
        
        return JSONResponse(
            status_code=status.HTTP_204_NO_CONTENT,
            content=None
        )
        
    except ValueError as e:
        logger.warning(f"删除 {{router_name}} 参数错误: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"参数错误: {str(e)}"
        )
    except Exception as e:
        logger.error(f"删除 {{router_name}} 失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"删除失败: {str(e)}"
        )

# === 后台任务 ===

async def log_{{router_name}}_operation(operation: str, {{router_name}}_id: str):
    """记录 {{router_name}} 操作日志"""
    logger.info(f"{{router_name}} 操作记录: {operation} - {{{router_name}}_id}")
    # TODO: 实现操作日志记录