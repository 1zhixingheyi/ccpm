"""
Neo4j连接诊断工具

诊断Neo4j连接问题并尝试不同的认证方案
"""

from py2neo import Graph
import sys

def test_neo4j_connections():
    """测试多种Neo4j连接配置"""
    
    # 常见的认证配置
    auth_configs = [
        ("neo4j", "neo4j"),      # 默认
        ("neo4j", "password"),   # 常见默认
        ("neo4j", "admin"),      # 另一个常见默认
        ("neo4j", ""),           # 空密码
        ("neo4j", "860721"),     # 您的常用密码
    ]
    
    for user, password in auth_configs:
        print(f"\n🔍 测试认证: 用户={user}, 密码={'*' * len(password) if password else '(空)'}")
        
        try:
            if password:
                graph = Graph("bolt://localhost:7687", auth=(user, password))
            else:
                graph = Graph("bolt://localhost:7687", auth=(user, None))
                
            # 测试简单查询
            result = graph.run("RETURN 1 as test").data()
            print(f"✅ 连接成功！用户名: {user}")
            
            # 测试数据库信息
            db_info = graph.run("CALL db.info()").data()
            print(f"📊 数据库信息: {db_info[0] if db_info else 'No info available'}")
            
            # 测试是否有现有数据
            node_count = graph.run("MATCH (n) RETURN count(n) as count").data()[0]['count']
            print(f"📈 现有节点数: {node_count}")
            
            return (user, password)  # 返回成功的认证信息
            
        except Exception as e:
            print(f"❌ 连接失败: {e}")
            continue
            
    print(f"\n❌ 所有认证配置都失败了")
    return None

def test_alternative_drivers():
    """测试替代驱动"""
    print(f"\n🔄 尝试neo4j官方驱动...")
    
    try:
        from neo4j import GraphDatabase
        
        # 尝试官方驱动
        driver = GraphDatabase.driver("bolt://localhost:7687", auth=("neo4j", "neo4j"))
        
        with driver.session() as session:
            result = session.run("RETURN 1 as test")
            record = result.single()
            print(f"✅ 官方驱动连接成功: {record['test']}")
            driver.close()
            return True
            
    except ImportError:
        print("📦 需要安装官方驱动: pip install neo4j")
        return False
    except Exception as e:
        print(f"❌ 官方驱动也失败: {e}")
        return False

if __name__ == "__main__":
    print("🔍 Neo4j连接诊断开始...\n")
    
    # 检查py2neo
    print("📦 检查py2neo安装...")
    try:
        import py2neo
        print(f"✅ py2neo版本: {py2neo.__version__}")
    except ImportError:
        print("❌ py2neo未安装")
        sys.exit(1)
        
    # 测试连接
    successful_auth = test_neo4j_connections()
    
    if not successful_auth:
        # 尝试官方驱动
        if test_alternative_drivers():
            print("\n💡 建议使用官方neo4j驱动替代py2neo")
        else:
            print("\n🚨 所有连接方式都失败，请检查:")
            print("1. Neo4j Desktop是否正常启动")
            print("2. 数据库是否已创建并启动")  
            print("3. 是否需要修改默认密码")
            print("4. 防火墙是否阻止了连接")
    else:
        user, password = successful_auth
        print(f"\n🎉 推荐使用认证: 用户={user}, 密码={password}")