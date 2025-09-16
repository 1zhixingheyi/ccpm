"""
负载均衡核心API路由 - 负载均衡服务主要接口

File Version: v1.0
Created Date: 2025-08-30
Author: Claude-08 网关服务专家
Purpose: 负载均衡核心功能API接口，包括实例选择、算法管理等
Dependencies: 负载均衡管理器、服务发现、健康检查
Status: Production Ready
"""

from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from typing import Dict, List, Any, Optional
from pydantic import BaseModel
import asyncio
from datetime import datetime

router = APIRouter()

# 请求/响应模型
class BalanceRequest(BaseModel):
    """负载均衡请求"""
    service_name: str
    algorithm: str = "ai_adaptive"
    client_info: Optional[Dict[str, Any]] = None

class BalanceResponse(BaseModel):
    """负载均衡响应"""
    success: bool
    instance: Optional[Dict[str, Any]] = None
    metadata: Optional[Dict[str, Any]] = None
    algorithm_used: str
    selection_time_ms: float
    reason: str

class ServiceRegistration(BaseModel):
    """服务注册请求"""
    service_name: str
    url: str
    weight: int = 1
    zone: str = "default"
    metadata: Optional[Dict[str, Any]] = None

class AlgorithmConfig(BaseModel):
    """算法配置"""
    name: str
    enabled: bool
    config: Dict[str, Any]

# 依赖注入
async def get_load_balancer_manager():
    """获取负载均衡管理器"""
    from L_GATEWAY.load_balancer.main import load_balancer_manager
    if load_balancer_manager is None:
        raise HTTPException(status_code=503, detail="负载均衡管理器未初始化")
    return load_balancer_manager

async def get_service_discovery():
    """获取服务发现管理器"""
    from L_GATEWAY.load_balancer.main import service_discovery
    if service_discovery is None:
        raise HTTPException(status_code=503, detail="服务发现管理器未初始化")
    return service_discovery

@router.post("/select", response_model=BalanceResponse)
async def select_instance(
    request: BalanceRequest,
    lb_manager = Depends(get_load_balancer_manager)
):
    """选择服务实例"""
    try:
        result = await lb_manager.select_instance(
            service_name=request.service_name,
            algorithm=request.algorithm,
            client_info=request.client_info or {}
        )
        
        if result.is_successful():
            instance_data = {
                "id": result.selected_instance.id,
                "url": result.selected_instance.url,
                "weight": result.selected_instance.weight,
                "zone": result.selected_instance.zone,
                "status": result.selected_instance.status.value,
                "metadata": result.selected_instance.metadata
            }
            
            return BalanceResponse(
                success=True,
                instance=instance_data,
                metadata=result.selection_metadata,
                algorithm_used=result.algorithm_used,
                selection_time_ms=result.selection_time_ms,
                reason=result.reason
            )
        else:
            return BalanceResponse(
                success=False,
                instance=None,
                metadata=result.selection_metadata,
                algorithm_used=result.algorithm_used,
                selection_time_ms=result.selection_time_ms,
                reason=result.reason
            )
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"实例选择失败: {str(e)}")

@router.get("/algorithms")
async def get_algorithms(
    lb_manager = Depends(get_load_balancer_manager)
):
    """获取所有负载均衡算法"""
    try:
        algorithms = lb_manager.get_all_algorithms()
        
        result = {}
        for name, algorithm in algorithms.items():
            state = algorithm.get_state()
            result[name] = {
                "name": state["name"],
                "type": state["type"],
                "enabled": state["enabled"],
                "metrics": state["metrics"]
            }
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取算法失败: {str(e)}")

@router.get("/algorithms/{algorithm_name}")
async def get_algorithm_details(
    algorithm_name: str,
    lb_manager = Depends(get_load_balancer_manager)
):
    """获取特定算法详情"""
    try:
        algorithm = lb_manager.get_algorithm(algorithm_name)
        if not algorithm:
            raise HTTPException(status_code=404, detail=f"算法不存在: {algorithm_name}")
        
        state = algorithm.get_state()
        
        # 如果是AI算法，获取更详细的状态
        if algorithm_name == "ai_adaptive":
            try:
                ai_state = algorithm.get_ai_state()
                state["ai_details"] = ai_state
            except AttributeError:
                pass
        
        return state
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取算法详情失败: {str(e)}")

@router.put("/algorithms/{algorithm_name}/config")
async def update_algorithm_config(
    algorithm_name: str,
    config: Dict[str, Any],
    lb_manager = Depends(get_load_balancer_manager)
):
    """更新算法配置"""
    try:
        algorithm = lb_manager.get_algorithm(algorithm_name)
        if not algorithm:
            raise HTTPException(status_code=404, detail=f"算法不存在: {algorithm_name}")
        
        algorithm.configure(config)
        
        return {
            "message": f"算法配置更新成功: {algorithm_name}",
            "new_config": algorithm.config
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"更新算法配置失败: {str(e)}")

@router.post("/algorithms/{algorithm_name}/enable")
async def enable_algorithm(
    algorithm_name: str,
    lb_manager = Depends(get_load_balancer_manager)
):
    """启用算法"""
    try:
        algorithm = lb_manager.get_algorithm(algorithm_name)
        if not algorithm:
            raise HTTPException(status_code=404, detail=f"算法不存在: {algorithm_name}")
        
        algorithm.enable()
        
        return {"message": f"算法已启用: {algorithm_name}"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"启用算法失败: {str(e)}")

@router.post("/algorithms/{algorithm_name}/disable")
async def disable_algorithm(
    algorithm_name: str,
    lb_manager = Depends(get_load_balancer_manager)
):
    """禁用算法"""
    try:
        algorithm = lb_manager.get_algorithm(algorithm_name)
        if not algorithm:
            raise HTTPException(status_code=404, detail=f"算法不存在: {algorithm_name}")
        
        algorithm.disable()
        
        return {"message": f"算法已禁用: {algorithm_name}"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"禁用算法失败: {str(e)}")

@router.get("/services")
async def get_services(
    service_discovery = Depends(get_service_discovery)
):
    """获取所有服务"""
    try:
        services = await service_discovery.get_all_services()
        return services
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取服务失败: {str(e)}")

@router.get("/services/{service_name}/instances")
async def get_service_instances(
    service_name: str,
    status_filter: Optional[str] = None,
    service_discovery = Depends(get_service_discovery)
):
    """获取服务实例"""
    try:
        from L_GATEWAY.load_balancer.services.service_discovery import ServiceStatus
        
        status_filter_enum = None
        if status_filter:
            try:
                status_filter_enum = ServiceStatus(status_filter)
            except ValueError:
                raise HTTPException(status_code=400, detail=f"无效的状态过滤器: {status_filter}")
        
        instances = await service_discovery.get_service_instances(
            service_name, 
            status_filter_enum
        )
        
        return [instance.to_dict() for instance in instances]
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取服务实例失败: {str(e)}")

@router.post("/services/register")
async def register_service(
    registration: ServiceRegistration,
    service_discovery = Depends(get_service_discovery)
):
    """注册服务实例"""
    try:
        service_info = {
            "url": registration.url,
            "weight": registration.weight,
            "zone": registration.zone,
            "metadata": registration.metadata or {}
        }
        
        success = await service_discovery.register_service(
            registration.service_name,
            service_info
        )
        
        if success:
            return {"message": f"服务注册成功: {registration.service_name}"}
        else:
            raise HTTPException(status_code=500, detail="服务注册失败")
            
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"服务注册失败: {str(e)}")

@router.delete("/services/{service_name}/instances/{instance_id}")
async def deregister_service(
    service_name: str,
    instance_id: str,
    service_discovery = Depends(get_service_discovery)
):
    """注销服务实例"""
    try:
        success = await service_discovery.deregister_service(service_name, instance_id)
        
        if success:
            return {"message": f"服务注销成功: {service_name}/{instance_id}"}
        else:
            raise HTTPException(status_code=500, detail="服务注销失败")
            
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"服务注销失败: {str(e)}")

@router.post("/services/{service_name}/instances/{instance_id}/heartbeat")
async def send_heartbeat(
    service_name: str,
    instance_id: str,
    service_discovery = Depends(get_service_discovery)
):
    """发送心跳"""
    try:
        success = await service_discovery.heartbeat(service_name, instance_id)
        
        if success:
            return {"message": f"心跳发送成功: {service_name}/{instance_id}"}
        else:
            raise HTTPException(status_code=404, detail="实例不存在或心跳发送失败")
            
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"心跳发送失败: {str(e)}")

@router.post("/test-balance/{service_name}")
async def test_balance(
    service_name: str,
    algorithm: str = "ai_adaptive",
    test_count: int = 10,
    lb_manager = Depends(get_load_balancer_manager)
):
    """测试负载均衡分布"""
    try:
        if test_count > 100:
            raise HTTPException(status_code=400, detail="测试次数不能超过100")
        
        results = []
        distribution = {}
        
        for i in range(test_count):
            client_info = {"test_id": i, "test_mode": True}
            
            result = await lb_manager.select_instance(
                service_name=service_name,
                algorithm=algorithm,
                client_info=client_info
            )
            
            if result.is_successful():
                instance_id = result.selected_instance.id
                distribution[instance_id] = distribution.get(instance_id, 0) + 1
                
                results.append({
                    "test_id": i,
                    "selected_instance": instance_id,
                    "selection_time_ms": result.selection_time_ms,
                    "algorithm_used": result.algorithm_used
                })
            else:
                results.append({
                    "test_id": i,
                    "error": result.reason
                })
        
        return {
            "service_name": service_name,
            "algorithm": algorithm,
            "test_count": test_count,
            "results": results,
            "distribution": distribution,
            "summary": {
                "successful_selections": len([r for r in results if "selected_instance" in r]),
                "failed_selections": len([r for r in results if "error" in r]),
                "avg_selection_time": sum(r.get("selection_time_ms", 0) for r in results) / len(results)
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"负载均衡测试失败: {str(e)}")

# 🎯 负载均衡核心API特性总结:
# ✅ 完整的实例选择接口 - 支持8种算法的实例选择
# ✅ 算法管理功能 - 算法启用/禁用、配置更新、详情查询
# ✅ 服务发现集成 - 服务注册/注销、实例查询、心跳管理
# ✅ 负载均衡测试工具 - 支持分布测试和性能分析
# ✅ AI算法特色支持 - AI自适应算法的详细状态查询
# ✅ 量化交易优化 - 客户端信息、业务上下文支持
# ✅ 企业级错误处理 - 完整的异常处理和错误信息