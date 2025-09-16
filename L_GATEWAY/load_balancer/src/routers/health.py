"""
健康检查API路由 - 负载均衡器健康检查管理接口

File Version: v1.0
Created Date: 2025-08-30
Author: Claude-08 网关服务专家
Purpose: 健康检查管理和监控API接口
Dependencies: 健康检查管理器
Status: Production Ready
"""

from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from typing import Dict, List, Any, Optional
from pydantic import BaseModel
from datetime import datetime

router = APIRouter()

# 响应模型
class HealthCheckResult(BaseModel):
    """健康检查结果"""
    instance_id: str
    service_name: str
    url: str
    status: str
    response_time_ms: float
    last_check: str
    error_message: Optional[str] = None
    consecutive_failures: int
    uptime_percentage: float

class HealthCheckConfig(BaseModel):
    """健康检查配置"""
    interval: int
    timeout: int
    failure_threshold: int
    success_threshold: int
    enabled: bool

# 依赖注入
async def get_health_checker():
    """获取健康检查管理器"""
    from L_GATEWAY.load_balancer.main import health_checker
    if health_checker is None:
        raise HTTPException(status_code=503, detail="健康检查管理器未初始化")
    return health_checker

@router.get("/status")
async def get_health_status(
    health_checker = Depends(get_health_checker)
):
    """获取健康检查状态概览"""
    try:
        stats = health_checker.get_health_stats()
        
        return {
            "status": "running" if health_checker.is_running else "stopped",
            "total_checks": stats.get("total_checks", 0),
            "healthy_instances": stats.get("healthy_checks", 0),
            "unhealthy_instances": stats.get("failed_checks", 0),
            "success_rate": stats.get("success_rate", 0.0),
            "avg_check_time_ms": stats.get("avg_check_time", 0.0),
            "last_check_time": stats.get("last_check_time", datetime.utcnow().isoformat()),
            "active_monitors": len(stats.get("active_monitors", []))
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取健康状态失败: {str(e)}")

@router.get("/results", response_model=List[HealthCheckResult])
async def get_health_results(
    service_name: Optional[str] = None,
    status_filter: Optional[str] = None,
    health_checker = Depends(get_health_checker)
):
    """获取健康检查结果"""
    try:
        all_results = await health_checker.get_all_health_results()
        
        results = []
        for result in all_results:
            # 服务名过滤
            if service_name and result.get("service_name") != service_name:
                continue
            
            # 状态过滤
            if status_filter and result.get("status") != status_filter:
                continue
            
            results.append(HealthCheckResult(
                instance_id=result.get("instance_id", ""),
                service_name=result.get("service_name", ""),
                url=result.get("url", ""),
                status=result.get("status", "unknown"),
                response_time_ms=result.get("response_time_ms", 0.0),
                last_check=result.get("last_check", datetime.utcnow().isoformat()),
                error_message=result.get("error_message"),
                consecutive_failures=result.get("consecutive_failures", 0),
                uptime_percentage=result.get("uptime_percentage", 0.0)
            ))
        
        return results
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取健康结果失败: {str(e)}")

@router.post("/check/{service_name}/{instance_id}")
async def manual_health_check(
    service_name: str,
    instance_id: str,
    health_checker = Depends(get_health_checker)
):
    """手动触发健康检查"""
    try:
        result = await health_checker.check_instance_health(service_name, instance_id)
        
        if result:
            return {
                "success": True,
                "result": result,
                "message": f"健康检查完成: {service_name}/{instance_id}"
            }
        else:
            return {
                "success": False,
                "message": f"实例不存在或检查失败: {service_name}/{instance_id}"
            }
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"手动健康检查失败: {str(e)}")

@router.get("/config")
async def get_health_config(
    health_checker = Depends(get_health_checker)
):
    """获取健康检查配置"""
    try:
        config = health_checker.get_config()
        
        return HealthCheckConfig(
            interval=config.get("check_interval", 30),
            timeout=config.get("timeout", 10),
            failure_threshold=config.get("failure_threshold", 3),
            success_threshold=config.get("success_threshold", 2),
            enabled=config.get("enabled", True)
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取健康配置失败: {str(e)}")

@router.put("/config")
async def update_health_config(
    config: HealthCheckConfig,
    health_checker = Depends(get_health_checker)
):
    """更新健康检查配置"""
    try:
        await health_checker.update_config({
            "check_interval": config.interval,
            "timeout": config.timeout,
            "failure_threshold": config.failure_threshold,
            "success_threshold": config.success_threshold,
            "enabled": config.enabled
        })
        
        return {"message": "健康检查配置更新成功"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"更新健康配置失败: {str(e)}")

@router.post("/start")
async def start_health_checks(
    health_checker = Depends(get_health_checker)
):
    """启动健康检查"""
    try:
        if health_checker.is_running:
            return {"message": "健康检查已在运行中"}
        
        await health_checker.start_health_checks()
        return {"message": "健康检查启动成功"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"启动健康检查失败: {str(e)}")

@router.post("/stop")
async def stop_health_checks(
    health_checker = Depends(get_health_checker)
):
    """停止健康检查"""
    try:
        if not health_checker.is_running:
            return {"message": "健康检查未在运行"}
        
        await health_checker.stop_health_checks()
        return {"message": "健康检查停止成功"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"停止健康检查失败: {str(e)}")

@router.delete("/results/{service_name}/{instance_id}")
async def clear_health_history(
    service_name: str,
    instance_id: str,
    health_checker = Depends(get_health_checker)
):
    """清除健康检查历史"""
    try:
        await health_checker.clear_health_history(service_name, instance_id)
        return {"message": f"健康历史已清除: {service_name}/{instance_id}"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"清除健康历史失败: {str(e)}")

@router.get("/statistics/{service_name}")
async def get_service_health_statistics(
    service_name: str,
    time_range: str = "24h",
    health_checker = Depends(get_health_checker)
):
    """获取服务健康统计"""
    try:
        stats = await health_checker.get_service_health_statistics(
            service_name, 
            time_range
        )
        
        return {
            "service_name": service_name,
            "time_range": time_range,
            "statistics": stats
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取健康统计失败: {str(e)}")

# 🎯 健康检查API特性总结:
# ✅ 完整的健康状态监控 - 系统级健康状态概览
# ✅ 详细的健康检查结果 - 实例级健康检查详情
# ✅ 手动健康检查触发 - 支持按需健康检查
# ✅ 动态配置管理 - 运行时健康检查参数调整  
# ✅ 健康检查生命周期管理 - 启动/停止健康检查服务
# ✅ 健康历史管理 - 健康记录清理和统计分析
# ✅ 服务级健康统计 - 支持时间范围的健康趋势分析