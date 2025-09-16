"""
检查Neo4j数据库状态和数据位置
"""

from py2neo import Graph
import sys

def check_neo4j_database():
    """检查Neo4j数据库连接和内容"""
    
    print("🔍 Neo4j数据库状态检查")
    print("="*50)
    
    try:
        # 连接数据库
        graph = Graph("bolt://localhost:7687", auth=("neo4j", "liuyan860721"))
        
        # 测试连接
        result = graph.run("RETURN 1 as test").data()
        print("✅ 数据库连接成功")
        
        # 获取数据库信息
        db_info = graph.run("CALL db.info() YIELD name, value RETURN name, value").data()
        print(f"\n📊 数据库信息:")
        for info in db_info:
            print(f"  {info['name']}: {info['value']}")
        
        # 检查数据是否存在
        print(f"\n📋 数据内容检查:")
        
        # 策略节点
        strategy_count = graph.run("MATCH (s:Strategy) RETURN count(s) as count").data()[0]['count']
        print(f"  策略数量: {strategy_count}")
        
        if strategy_count > 0:
            strategies = graph.run("MATCH (s:Strategy) RETURN s.name as name").data()
            print(f"  策略列表: {[s['name'] for s in strategies]}")
        
        # 指标节点
        indicator_count = graph.run("MATCH (i:Indicator) RETURN count(i) as count").data()[0]['count']
        print(f"  指标数量: {indicator_count}")
        
        # 市场节点
        market_count = graph.run("MATCH (m:Market) RETURN count(m) as count").data()[0]['count']
        print(f"  市场数量: {market_count}")
        
        # 关系统计
        rel_count = graph.run("MATCH ()-[r]->() RETURN count(r) as count").data()[0]['count']
        print(f"  关系数量: {rel_count}")
        
        if strategy_count == 0:
            print("\n⚠️ 数据库为空，可能需要重新初始化数据")
            return False
        else:
            print(f"\n✅ 数据库包含完整的策略知识图谱")
            return True
            
    except Exception as e:
        print(f"❌ 数据库连接失败: {e}")
        print("\n🔧 可能的原因:")
        print("  1. Neo4j Desktop未启动")
        print("  2. 数据库实例未运行") 
        print("  3. 密码不正确")
        print("  4. 端口7687被占用")
        return False

def get_database_location():
    """获取Neo4j数据库文件位置"""
    print(f"\n📁 Neo4j数据库文件通常位于:")
    print("  Windows: %USERPROFILE%\\.Neo4jDesktop\\relate-data\\dbmss\\")
    print("  或: C:\\Users\\{用户名}\\.Neo4jDesktop\\relate-data\\dbmss\\")
    print("\n💡 在Neo4j Desktop中可以通过以下方式查看具体路径:")
    print("  1. 选择数据库实例")
    print("  2. 点击 '...' 菜单")
    print("  3. 选择 'Open folder' -> 'Data'")

if __name__ == "__main__":
    print("🚀 Neo4j策略知识图谱数据库检查工具\n")
    
    # 检查数据库状态
    db_ok = check_neo4j_database()
    
    # 显示数据库位置信息
    get_database_location()
    
    if not db_ok:
        print(f"\n🔄 如需重新初始化数据库，请运行:")
        print("python -c \"import asyncio; from src.strategy_graph.neo4j_strategy_model import StrategyGraphManager; asyncio.run(StrategyGraphManager().initialize())\"")