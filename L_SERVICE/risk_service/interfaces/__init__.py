"""
风险管理服务接口定义
"""

from L_SERVICE.risk_service.interfaces.risk_interface import IRiskService, RiskCheckResult
from L_SERVICE.risk_service.interfaces.alert_interface import IAlertService, AlertLevel

__all__ = [
    'IRiskService',
    'RiskCheckResult', 
    'IAlertService',
    'AlertLevel',
]