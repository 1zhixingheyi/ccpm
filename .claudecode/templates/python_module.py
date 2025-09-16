# {{MODULE_NAME}} 模块
# 符合五层架构设计原则的Python模块模板
# 生成时间: {{TIMESTAMP}}
# 所属层级: {{LAYER}}

from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field
from loguru import logger
import asyncio

class {{MODULE_NAME}}Config(BaseModel):
    """{{MODULE_NAME}} 配置模型
    
    遵循项目配置管理规范，所有配置项都有类型注解和默认值
    """
    enabled: bool = True
    batch_size: int = Field(default=100, ge=1, le=1000)
    timeout_seconds: int = Field(default=30, ge=1, le=300)
    retry_attempts: int = Field(default=3, ge=1, le=10)
    
    class Config:
        extra = "forbid"  # 禁止额外字段

class {{MODULE_NAME}}Request(BaseModel):
    """{{MODULE_NAME}} 请求模型"""
    data: Dict[str, Any]
    options: Optional[Dict[str, Any]] = None

class {{MODULE_NAME}}Response(BaseModel):
    """{{MODULE_NAME}} 响应模型"""
    success: bool
    data: Optional[Dict[str, Any]] = None
    message: str = ""
    processing_time_ms: Optional[float] = None

class {{MODULE_NAME}}Service:
    """{{MODULE_NAME}} 业务服务类
    
    设计原则:
    1. 单一职责 - 只处理 {{MODULE_NAME}} 相关业务
    2. 依赖注入 - 通过构造函数注入配置和依赖
    3. 异步优先 - 所有IO操作使用async/await
    4. 错误处理 - 统一异常处理和日志记录
    """

    def __init__(self, config: {{MODULE_NAME}}Config):
        self.config = config
        self._initialized = False
        logger.info(f"初始化 {{MODULE_NAME}} 服务，配置: {config.dict()}")

    async def initialize(self) -> None:
        """异步初始化服务"""
        if self._initialized:
            return
        
        # 在这里进行异步初始化操作
        # 例如: 数据库连接、外部服务连接等
        logger.info(f"{{MODULE_NAME}} 服务初始化完成")
        self._initialized = True

    async def process(self, request: {{MODULE_NAME}}Request) -> {{MODULE_NAME}}Response:
        """处理业务逻辑的主要方法
        
        Args:
            request: 请求数据
            
        Returns:
            处理结果
            
        Raises:
            ValueError: 当请求数据无效时
            RuntimeError: 当服务未初始化时
        """
        if not self._initialized:
            raise RuntimeError(f"{{MODULE_NAME}} 服务未初始化")
        
        start_time = asyncio.get_event_loop().time()
        
        try:
            # 业务逻辑处理
            result = await self._execute_business_logic(request.data)
            
            processing_time = (asyncio.get_event_loop().time() - start_time) * 1000
            
            logger.info(f"{{MODULE_NAME}} 处理完成，耗时: {processing_time:.2f}ms")
            
            return {{MODULE_NAME}}Response(
                success=True,
                data=result,
                message="处理成功",
                processing_time_ms=processing_time
            )
            
        except Exception as e:
            processing_time = (asyncio.get_event_loop().time() - start_time) * 1000
            logger.error(f"{{MODULE_NAME}} 处理失败: {str(e)}, 耗时: {processing_time:.2f}ms")
            
            return {{MODULE_NAME}}Response(
                success=False,
                message=f"处理失败: {str(e)}",
                processing_time_ms=processing_time
            )

    async def _execute_business_logic(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """执行具体的业务逻辑
        
        这是需要根据实际需求实现的方法
        """
        # TODO: 实现具体的业务逻辑
        await asyncio.sleep(0.1)  # 模拟异步操作
        
        return {
            "processed": True,
            "input_data": data,
            "timestamp": asyncio.get_event_loop().time()
        }

    async def health_check(self) -> Dict[str, Any]:
        """健康检查方法
        
        遵循项目健康检查规范
        """
        try:
            if not self._initialized:
                return {
                    "status": "unhealthy",
                    "error": "服务未初始化",
                    "suggestion": "调用 initialize() 方法"
                }
            
            # 执行简单的健康检查
            test_request = {{MODULE_NAME}}Request(data={"test": True})
            result = await self.process(test_request)
            
            return {
                "status": "healthy" if result.success else "degraded",
                "latency_ms": result.processing_time_ms,
                "last_check": asyncio.get_event_loop().time()
            }
            
        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e),
                "suggestion": "检查服务配置和依赖"
            }

# 工厂函数
async def create_{{MODULE_NAME}}_service(config: {{MODULE_NAME}}Config) -> {{MODULE_NAME}}Service:
    """创建并初始化 {{MODULE_NAME}} 服务的工厂函数"""
    service = {{MODULE_NAME}}Service(config)
    await service.initialize()
    return service

# 使用示例
if __name__ == "__main__":
    async def main():
        # 配置服务
        config = {{MODULE_NAME}}Config(
            batch_size=50,
            timeout_seconds=60
        )
        
        # 创建服务
        service = await create_{{MODULE_NAME}}_service(config)
        
        # 处理请求
        request = {{MODULE_NAME}}Request(
            data={"message": "Hello, {{MODULE_NAME}}!"}
        )
        
        response = await service.process(request)
        print(f"处理结果: {response.dict()}")
        
        # 健康检查
        health = await service.health_check()
        print(f"健康状态: {health}")

    asyncio.run(main())