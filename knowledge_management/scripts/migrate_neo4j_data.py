#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Neo4j数据迁移脚本
从默认neo4j数据库迁移数据到lianghuakaifa数据库
"""

from neo4j import GraphDatabase
import json
import sys

def migrate_data():
    """执行数据迁移"""
    # 连接数据库
    driver = GraphDatabase.driver('bolt://localhost:7687', auth=('neo4j', 'liuyan860721'))
    
    print('开始数据迁移...')
    
    try:
        # 1. 从默认数据库导出数据
        print('正在导出默认数据库数据...')
        nodes = []
        relationships = []
        
        with driver.session(database='neo4j') as source_session:
            # 导出节点
            result = source_session.run("MATCH (n) RETURN id(n) as id, labels(n) as labels, properties(n) as props")
            for record in result:
                nodes.append({
                    'id': record['id'],
                    'labels': record['labels'],
                    'properties': dict(record['props'])
                })
            print(f'导出节点数量: {len(nodes)}')
            
            # 导出关系
            result = source_session.run("MATCH (a)-[r]->(b) RETURN id(a) as from_id, id(b) as to_id, type(r) as rel_type, properties(r) as props")
            for record in result:
                relationships.append({
                    'from_id': record['from_id'],
                    'to_id': record['to_id'],
                    'type': record['rel_type'],
                    'properties': dict(record['props'])
                })
            print(f'导出关系数量: {len(relationships)}')
        
        # 2. 导入到lianghuakaifa数据库
        print('正在导入到lianghuakaifa数据库...')
        with driver.session(database='lianghuakaifa') as target_session:
            # 清空目标数据库
            target_session.run("MATCH (n) DETACH DELETE n")
            print('已清空lianghuakaifa数据库')
            
            # 创建ID映射
            id_mapping = {}
            
            # 批量创建节点
            for i, node in enumerate(nodes):
                try:
                    # 构建标签字符串
                    labels_str = ':'.join(node['labels'])
                    
                    # 创建节点
                    query = f"CREATE (n:{labels_str}) SET n = $props RETURN id(n) as new_id"
                    result = target_session.run(query, props=node['properties'])
                    new_id = result.single()['new_id']
                    id_mapping[node['id']] = new_id
                    
                    if (i + 1) % 1000 == 0:
                        print(f'已导入节点: {i + 1}/{len(nodes)}')
                        
                except Exception as e:
                    print(f'节点导入错误 (ID: {node["id"]}): {e}')
                    continue
            
            print(f'成功导入节点: {len(id_mapping)}/{len(nodes)}')
            
            # 批量创建关系
            imported_rels = 0
            for i, rel in enumerate(relationships):
                try:
                    if rel['from_id'] in id_mapping and rel['to_id'] in id_mapping:
                        from_id = id_mapping[rel['from_id']]
                        to_id = id_mapping[rel['to_id']]
                        
                        query = f"""
                        MATCH (a), (b) 
                        WHERE id(a) = $from_id AND id(b) = $to_id 
                        CREATE (a)-[r:{rel['type']}]->(b) 
                        SET r = $props
                        """
                        
                        target_session.run(query, 
                                         from_id=from_id, 
                                         to_id=to_id, 
                                         props=rel['properties'])
                        imported_rels += 1
                        
                        if (i + 1) % 1000 == 0:
                            print(f'已导入关系: {imported_rels}/{len(relationships)}')
                            
                except Exception as e:
                    print(f'关系导入错误 (from: {rel["from_id"]}, to: {rel["to_id"]}): {e}')
                    continue
            
            print(f'成功导入关系: {imported_rels}/{len(relationships)}')
        
        print('数据迁移完成！')
        return True
        
    except Exception as e:
        print(f'迁移过程中出错: {e}')
        return False
    finally:
        driver.close()

if __name__ == '__main__':
    success = migrate_data()
    sys.exit(0 if success else 1)