#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
接口补充后的模块同步更新脚本

检查并更新接口补充后需要同步的模块：
1. L_SERVICE统一混合下载器 - 更新接口数量描述
2. L_GATEWAY路由配置 - 添加缺失接口的路由  
3. L_ADAPTER适配器 - 检查新数据源适配需求
4. 测试脚本 - 更新测试覆盖范围
5. 文档更新 - 同步接口数量和覆盖率

Author: 量化交易系统开发团队
Date: 2025-09-03
Version: 1.0
Purpose: 确保接口补充后各模块保持同步和一致性
"""

import sys
import pymysql
import logging
import json
from pathlib import Path
from typing import Dict, List, Set

# 添加项目路径
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# MySQL连接配置
MYSQL_CONFIG = {
    'host': 'localhost',
    'port': 3306,
    'user': 'root',
    'password': '860721',
    'database': 'lianghua_mysql',
    'charset': 'utf8mb4'
}

class ModuleSyncManager:
    """模块同步管理器"""
    
    def __init__(self):
        self.connection = None
        self.current_interfaces = {}
        self.new_interfaces = set()
        
    def connect_database(self):
        """连接数据库"""
        try:
            self.connection = pymysql.connect(**MYSQL_CONFIG)
            logger.info("✅ 数据库连接成功")
            return True
        except Exception as e:
            logger.error(f"❌ 数据库连接失败: {e}")
            return False
            
    def load_current_interfaces(self):
        """加载当前接口配置"""
        try:
            cursor = self.connection.cursor()
            
            cursor.execute("""
                SELECT interface_name, priority, data_source, config_json 
                FROM hybrid_interface_config 
                WHERE is_active = TRUE 
                ORDER BY priority, interface_name
            """)
            
            results = cursor.fetchall()
            
            for interface_name, priority, data_source, config_json in results:
                config = json.loads(config_json) if config_json else {}
                self.current_interfaces[interface_name] = {
                    'priority': priority,
                    'data_source': data_source,
                    'config': config
                }
                
            logger.info(f"✅ 加载 {len(self.current_interfaces)} 个接口配置")
            cursor.close()
            return True
            
        except Exception as e:
            logger.error(f"❌ 加载接口配置失败: {e}")
            return False
    
    def identify_new_interfaces(self):
        """识别新增接口"""
        # 这些是本次实施新增的接口
        implemented_new_interfaces = {
            'cancel_order_stock', 'fut_basic', 'fund_nav', 'cb_basic', 
            'hk_basic', 'us_basic', 'cn_gdp', 'cn_cpi', 'cn_pmi',
            'stock_individual_fund_flow', 'futures_spot_price',
            'option_50etf_spot_sina', 'ma_ema_indicators'
        }
        
        # 检查这些接口在数据库中的实际存在情况
        existing_new_interfaces = set()
        for interface_name in implemented_new_interfaces:
            if interface_name in self.current_interfaces:
                existing_new_interfaces.add(interface_name)
        
        self.new_interfaces = existing_new_interfaces
        logger.info(f"✅ 识别到 {len(self.new_interfaces)} 个新增接口")
        return True
    
    def update_service_layer_docs(self):
        """更新L_SERVICE层文档和注释"""
        try:
            # 1. 更新统一混合下载器
            downloader_file = project_root / "L_SERVICE" / "hybrid_data_service" / "unified_hybrid_downloader.py"
            
            if downloader_file.exists():
                with open(downloader_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # 检查是否需要更新接口数量
                total_interfaces = len(self.current_interfaces)
                old_pattern = f"支持{total_interfaces-15}个接口"  # 假设之前是25个
                new_pattern = f"支持41个数据内容({total_interfaces}个有效接口)"
                
                if old_pattern in content:
                    content = content.replace(old_pattern, new_pattern)
                    
                    with open(downloader_file, 'w', encoding='utf-8') as f:
                        f.write(content)
                    logger.info("✅ 更新统一混合下载器文档")
                else:
                    logger.info("✅ 统一混合下载器文档已是最新")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ 更新SERVICE层文档失败: {e}")
            return False
    
    def check_gateway_routes_needed(self):
        """检查L_GATEWAY路由是否需要添加"""
        try:
            router_file = project_root / "L_GATEWAY" / "routers" / "enhanced_data_router.py"
            
            if not router_file.exists():
                logger.warning("⚠️ 路由文件不存在")
                return True
                
            with open(router_file, 'r', encoding='utf-8') as f:
                router_content = f.read()
            
            # 检查新增接口中哪些需要添加路由
            missing_routes = []
            route_needed_interfaces = {
                'ma_ema_indicators': '技术指标计算',
                'futures_spot_price': '商品现货价格',
                'option_50etf_spot_sina': '50ETF期权数据',
                'cn_gdp': 'GDP数据',
                'cn_cpi': 'CPI数据', 
                'cn_pmi': 'PMI数据'
            }
            
            for interface_name, description in route_needed_interfaces.items():
                if interface_name in self.new_interfaces:
                    # 检查路由是否存在
                    if interface_name.replace('_', '-') not in router_content and interface_name not in router_content:
                        missing_routes.append((interface_name, description))
            
            if missing_routes:
                logger.info(f"⚠️ 发现 {len(missing_routes)} 个接口需要添加路由:")
                for interface, desc in missing_routes:
                    logger.info(f"   - {interface}: {desc}")
                    
                # 生成路由建议
                self._generate_route_suggestions(missing_routes)
            else:
                logger.info("✅ 所有新增接口的路由已存在或不需要路由")
                
            return True
            
        except Exception as e:
            logger.error(f"❌ 检查GATEWAY路由失败: {e}")
            return False
    
    def _generate_route_suggestions(self, missing_routes):
        """生成路由建议"""
        logger.info("\n📋 建议添加以下路由:")
        
        for interface_name, description in missing_routes:
            route_path = f"/api/v1/enhanced/{interface_name.replace('_', '-')}"
            logger.info(f"""
@enhanced_router.get(
    "{route_path}",
    summary="获取{description}",
    description="{description}接口",
    response_model=StandardResponse
)
async def get_{interface_name}(
    service: EnhancedTradingService = Depends(get_enhanced_trading_service)
) -> JSONResponse:
    \"\""{description}API\"\"\"
    try:
        result = await service.get_{interface_name}()
        return JSONResponse(
            status_code=200,
            content={{
                "success": True,
                "message": "获取{description}成功",
                "data": result.get('data'),
                "timestamp": datetime.now().isoformat()
            }}
        )
    except Exception as e:
        logger.error(f"{description}API异常: {{e}}")
        raise HTTPException(status_code=500, detail=str(e))
""")
    
    def check_adapter_layer_updates(self):
        """检查L_ADAPTER适配器层更新需求"""
        try:
            # 统计各数据源的接口数量
            source_stats = {}
            for interface_name, config in self.current_interfaces.items():
                source = config['data_source']
                if source not in source_stats:
                    source_stats[source] = []
                source_stats[source].append(interface_name)
            
            logger.info("📊 数据源接口分布:")
            for source, interfaces in source_stats.items():
                logger.info(f"   {source}: {len(interfaces)}个接口")
                if source in ['Tushare', 'AKShare', 'QMT']:
                    # 检查对应适配器是否存在
                    adapter_dir = project_root / "L_ADAPTER" / f"{source.lower()}_*adapter*"
                    # 这里可以进一步检查适配器文件
            
            # 检查是否需要新的适配器
            if 'Internal' in source_stats:
                logger.info("⚠️ 发现Internal数据源，可能需要内部服务适配器")
                
            return True
            
        except Exception as e:
            logger.error(f"❌ 检查ADAPTER层更新失败: {e}")
            return False
    
    def check_test_coverage_updates(self):
        """检查测试覆盖范围更新需求"""
        try:
            test_files = [
                project_root / "scripts" / "test_p0_interfaces.py",
                project_root / "scripts" / "test_data_interfaces.py"
            ]
            
            updates_needed = []
            
            for test_file in test_files:
                if test_file.exists():
                    with open(test_file, 'r', encoding='utf-8') as f:
                        content = f.read()
                    
                    # 检查新增接口是否在测试中
                    missing_in_test = []
                    for interface_name in self.new_interfaces:
                        if interface_name not in content:
                            missing_in_test.append(interface_name)
                    
                    if missing_in_test:
                        updates_needed.append((test_file.name, missing_in_test))
            
            if updates_needed:
                logger.info("⚠️ 发现测试文件需要更新:")
                for test_file_name, missing_interfaces in updates_needed:
                    logger.info(f"   {test_file_name}: 缺少 {len(missing_interfaces)} 个接口测试")
                    for interface in missing_interfaces[:3]:  # 只显示前3个
                        logger.info(f"     - {interface}")
                    if len(missing_interfaces) > 3:
                        logger.info(f"     - ... 还有 {len(missing_interfaces) - 3} 个")
            else:
                logger.info("✅ 测试文件覆盖范围已是最新")
                
            return True
            
        except Exception as e:
            logger.error(f"❌ 检查测试覆盖更新失败: {e}")
            return False
    
    def generate_sync_report(self):
        """生成同步报告"""
        try:
            report = {
                'sync_time': str(Path(__file__).stat().st_mtime),
                'total_interfaces': len(self.current_interfaces),
                'new_interfaces_count': len(self.new_interfaces),
                'data_source_distribution': {},
                'priority_distribution': {}
            }
            
            # 统计数据源分布
            for interface_name, config in self.current_interfaces.items():
                source = config['data_source']
                priority = config['priority']
                
                if source not in report['data_source_distribution']:
                    report['data_source_distribution'][source] = 0
                report['data_source_distribution'][source] += 1
                
                if priority not in report['priority_distribution']:
                    report['priority_distribution'][priority] = 0
                report['priority_distribution'][priority] += 1
            
            # 写入报告文件
            report_file = project_root / "模块同步状态报告_2025-09-03.json"
            with open(report_file, 'w', encoding='utf-8') as f:
                json.dump(report, f, indent=2, ensure_ascii=False)
                
            logger.info(f"✅ 同步报告已生成: {report_file}")
            return True
            
        except Exception as e:
            logger.error(f"❌ 生成同步报告失败: {e}")
            return False
    
    def close_connection(self):
        """关闭数据库连接"""
        if self.connection:
            self.connection.close()
            logger.info("🔒 数据库连接已关闭")

def main():
    """主函数"""
    print("🔄 接口补充后模块同步检查")
    print("=" * 60)
    
    sync_manager = ModuleSyncManager()
    
    try:
        # 1. 连接数据库
        print("📋 步骤1: 连接数据库")
        if not sync_manager.connect_database():
            return False
        
        # 2. 加载当前接口
        print("\n💾 步骤2: 加载当前接口配置")
        if not sync_manager.load_current_interfaces():
            return False
        
        # 3. 识别新增接口
        print("\n🔍 步骤3: 识别新增接口")
        sync_manager.identify_new_interfaces()
        
        # 4. 检查SERVICE层更新
        print("\n🔧 步骤4: 检查SERVICE层文档更新")
        sync_manager.update_service_layer_docs()
        
        # 5. 检查GATEWAY路由更新
        print("\n🌐 步骤5: 检查GATEWAY路由更新")
        sync_manager.check_gateway_routes_needed()
        
        # 6. 检查ADAPTER层更新
        print("\n🔌 步骤6: 检查ADAPTER层更新")
        sync_manager.check_adapter_layer_updates()
        
        # 7. 检查测试覆盖更新
        print("\n🧪 步骤7: 检查测试覆盖更新")
        sync_manager.check_test_coverage_updates()
        
        # 8. 生成同步报告
        print("\n📊 步骤8: 生成同步报告")
        sync_manager.generate_sync_report()
        
        print("\n✅ 模块同步检查完成!")
        return True
        
    except Exception as e:
        logger.error(f"❌ 模块同步检查异常: {e}")
        return False
    
    finally:
        sync_manager.close_connection()

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)