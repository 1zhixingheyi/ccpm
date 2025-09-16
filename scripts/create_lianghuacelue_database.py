"""
创建lianghuacelue数据库并初始化策略知识图谱
"""

from py2neo import Graph
import asyncio
from src.strategy_graph.neo4j_strategy_model import StrategyGraphManager

def create_lianghuacelue_database():
    """创建lianghuacelue数据库并初始化数据"""
    
    print("🚀 Neo4j lianghuacelue数据库创建工具")
    print("="*60)
    
    try:
        # 连接到system数据库创建新数据库
        print("🔌 连接Neo4j系统数据库...")
        system_graph = Graph("bolt://localhost:7687", auth=("neo4j", "liuyan860721"))
        
        # 检查系统连接
        system_graph.run("RETURN 1 as test")
        print("✅ 系统数据库连接成功")
        
        # 创建lianghuacelue数据库
        print("🗄️ 创建lianghuacelue数据库...")
        try:
            # Neo4j 4.0+ 语法创建数据库
            system_graph.run("CREATE DATABASE lianghuacelue IF NOT EXISTS")
            print("✅ lianghuacelue数据库创建成功")
        except Exception as e:
            if "already exists" in str(e).lower() or "database exists" in str(e).lower():
                print("ℹ️ lianghuacelue数据库已存在")
            else:
                print(f"⚠️ 创建数据库时遇到问题: {e}")
                print("💡 可能是Neo4j版本不支持多数据库，将使用默认数据库")
        
        # 连接到lianghuacelue数据库并检查状态
        print("\n🔍 连接lianghuacelue数据库...")
        target_graph = Graph(
            "bolt://localhost:7687", 
            auth=("neo4j", "liuyan860721"),
            name="lianghuacelue"
        )
        
        # 测试连接
        result = target_graph.run("RETURN 1 as test").data()
        print("✅ lianghuacelue数据库连接成功")
        
        # 检查数据内容
        print("\n📊 检查数据库内容:")
        
        # 策略节点
        strategy_count = target_graph.run("MATCH (s:Strategy) RETURN count(s) as count").data()[0]['count']
        print(f"  策略数量: {strategy_count}")
        
        # 指标节点
        indicator_count = target_graph.run("MATCH (i:Indicator) RETURN count(i) as count").data()[0]['count']
        print(f"  指标数量: {indicator_count}")
        
        # 市场节点
        market_count = target_graph.run("MATCH (m:Market) RETURN count(m) as count").data()[0]['count']
        print(f"  市场数量: {market_count}")
        
        # 关系统计
        rel_count = target_graph.run("MATCH ()-[r]->() RETURN count(r) as count").data()[0]['count']
        print(f"  关系数量: {rel_count}")
        
        if strategy_count == 0:
            print("\n🔄 数据库为空，开始初始化策略知识图谱...")
            return True, target_graph
        else:
            print(f"\n✅ 数据库已包含策略知识图谱数据")
            return False, target_graph
            
    except Exception as e:
        print(f"❌ 操作失败: {e}")
        return False, None

async def initialize_strategy_graph():
    """初始化策略知识图谱数据"""
    print("\n🎯 初始化策略知识图谱...")
    
    try:
        manager = StrategyGraphManager()
        await manager.initialize()
        print("✅ 策略知识图谱初始化完成")
        
        # 验证数据
        print("\n🔍 验证创建的数据:")
        macd_info = manager.get_strategy_info("MACD策略")
        if macd_info and "未找到策略" not in macd_info:
            print("✅ MACD策略数据验证成功")
            print(f"📋 策略信息预览:\n{macd_info[:200]}...")
        else:
            print("⚠️ 策略数据验证失败")
            
    except Exception as e:
        print(f"❌ 初始化失败: {e}")

def show_database_access_info():
    """显示数据库访问信息"""
    print("\n" + "="*60)
    print("📋 lianghuacelue数据库访问信息")
    print("="*60)
    print("🔗 连接信息:")
    print("  URI: bolt://localhost:7687")
    print("  用户名: neo4j")
    print("  密码: liuyan860721")
    print("  数据库名: lianghuacelue")
    
    print("\n🌐 Neo4j Browser访问:")
    print("  URL: http://localhost:7474/browser/")
    print("  在浏览器中可以执行Cypher查询:")
    print("  :use lianghuacelue")
    print("  MATCH (s:Strategy) RETURN s LIMIT 10")
    
    print("\n🐍 Python代码访问:")
    print("  from py2neo import Graph")
    print('  graph = Graph("bolt://localhost:7687", auth=("neo4j", "liuyan860721"), name="lianghuacelue")')
    
    print("\n📊 Claude查询接口:")
    print("  from src.strategy_graph.neo4j_strategy_model import StrategyGraphManager")
    print("  manager = StrategyGraphManager()")
    print('  info = manager.get_strategy_info("MACD策略")')

if __name__ == "__main__":
    # 创建数据库
    needs_init, graph = create_lianghuacelue_database()
    
    # 如果需要初始化数据
    if needs_init and graph:
        print("\n" + "="*60)
        print("开始异步初始化策略知识图谱数据...")
        asyncio.run(initialize_strategy_graph())
    
    # 显示访问信息
    show_database_access_info()