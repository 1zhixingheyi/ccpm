> 本文已合并至 vNext：../../docs_vnext/70_报告存档/文档管理报告/Misc/neo4j_import_guide.md

# Neo4j项目文档导入操作指南

> **目标**: 将项目文档系统化地导入Neo4j知识图谱，建立文档间的关联关系

## 🎯 导入准备

### 文档结构化准备
在导入前，需要对项目文档进行结构化整理：

```yaml
推荐文档分类:
  技术文档:
    - API文档
    - 架构设计文档  
    - 代码设计文档
    - 数据库设计文档

  管理文档:
    - 项目计划
    - 需求文档
    - 会议纪要
    - 决策记录

  开发文档:
    - 开发指南
    - 部署文档
    - 测试文档
    - 故障排查指南
```

### 元数据标准
为每个文档准备必要的元数据：

```json
{
  "title": "文档标题",
  "category": "技术文档|管理文档|开发文档",
  "type": "API|架构|需求|指南",
  "author": "作者",
  "created_date": "2025-01-15",
  "last_modified": "2025-01-15",
  "version": "1.0",
  "tags": ["标签1", "标签2"],
  "file_path": "相对路径",
  "related_modules": ["L_SERVICE", "L_STORAGE"],
  "importance": "高|中|低"
}
```

## 🔧 导入方法

### 方法1: 自动化脚本导入（推荐）
创建专用的文档导入脚本：

```python
# knowledge_management/scripts/import_docs_to_neo4j.py
import os
import json
from pathlib import Path
from neo4j import GraphDatabase

class DocumentImporter:
    def __init__(self):
        self.driver = GraphDatabase.driver(
            "bolt://localhost:7687",
            auth=("neo4j", "liuyan860721")
        )
        self.project_root = Path("E:/AI/code_2/lianghua/lianghuakaifa_v2")
    
    def import_document(self, file_path, metadata):
        """导入单个文档"""
        with self.driver.session(database="lianghuakaifa") as session:
            # 创建文档节点
            session.run("""
                MERGE (doc:Document {file_path: $file_path})
                SET doc.title = $title,
                    doc.category = $category,
                    doc.type = $type,
                    doc.author = $author,
                    doc.created_date = $created_date,
                    doc.last_modified = $last_modified,
                    doc.version = $version,
                    doc.importance = $importance,
                    doc.content = $content
            """, 
                file_path=file_path,
                title=metadata.get('title'),
                category=metadata.get('category'),
                type=metadata.get('type'),
                author=metadata.get('author'),
                created_date=metadata.get('created_date'),
                last_modified=metadata.get('last_modified'),
                version=metadata.get('version'),
                importance=metadata.get('importance'),
                content=self.read_file_content(file_path)
            )
            
            # 创建标签关系
            for tag in metadata.get('tags', []):
                session.run("""
                    MERGE (tag:Tag {name: $tag})
                    MERGE (doc:Document {file_path: $file_path})
                    MERGE (doc)-[:HAS_TAG]->(tag)
                """, tag=tag, file_path=file_path)
            
            # 创建模块关系
            for module in metadata.get('related_modules', []):
                session.run("""
                    MERGE (mod:Module {name: $module})
                    MERGE (doc:Document {file_path: $file_path})
                    MERGE (doc)-[:RELATES_TO]->(mod)
                """, module=module, file_path=file_path)
```

### 方法2: 使用existing-neo4j-mcp工具
如果你已配置了neo4j-mcp工具，可以通过Claude直接操作：

```bash
# 在Claude Code中使用
# 创建文档节点
neo4j-mcp create-pulse --name "项目架构文档" --description "五层架构设计文档" --file-location "docs/architecture.md"
```

### 方法3: 手动Cypher查询
对于简单场景，可以直接使用Cypher查询：

```cypher
// 创建文档节点
CREATE (doc:Document {
  title: "量化交易系统架构",
  category: "技术文档",
  type: "架构",
  file_path: "docs/architecture.md",
  created_date: "2025-01-15",
  importance: "高"
})

// 创建标签关系
MERGE (tag:Tag {name: "架构"})
MERGE (doc:Document {title: "量化交易系统架构"})
MERGE (doc)-[:HAS_TAG]->(tag)

// 创建模块关系
MERGE (mod:Module {name: "L_SERVICE"})
MERGE (doc:Document {title: "量化交易系统架构"})
MERGE (doc)-[:RELATES_TO]->(mod)
```

## 📊 导入流程

### 第一阶段：批量文档导入
```bash
# 1. 准备文档清单
python scripts/prepare_doc_inventory.py

# 2. 生成元数据
python scripts/generate_metadata.py

# 3. 执行批量导入
python scripts/import_docs_to_neo4j.py --batch

# 4. 验证导入结果
python scripts/verify_import.py
```

### 第二阶段：关系建立
```cypher
// 建立文档间的引用关系
MATCH (doc1:Document), (doc2:Document)
WHERE doc1.content CONTAINS doc2.title
MERGE (doc1)-[:REFERENCES]->(doc2)

// 建立文档的依赖关系
MATCH (api:Document {type: "API"}), (impl:Document {type: "实现"})
WHERE api.related_modules = impl.related_modules
MERGE (impl)-[:IMPLEMENTS]->(api)

// 建立文档的版本关系
MATCH (old:Document), (new:Document)
WHERE old.title = new.title AND old.version < new.version
MERGE (old)-[:UPDATED_TO]->(new)
```

### 第三阶段：知识关联优化
```cypher
// 创建主题聚类
MATCH (doc:Document)-[:HAS_TAG]->(tag:Tag)
WITH tag, collect(doc) as docs
WHERE size(docs) >= 3
CREATE (topic:Topic {name: tag.name, doc_count: size(docs)})
WITH topic, docs
UNWIND docs as doc
MERGE (doc)-[:BELONGS_TO]->(topic)

// 创建作者网络
MATCH (doc:Document)
MERGE (author:Author {name: doc.author})
MERGE (author)-[:AUTHORED]->(doc)
```

## 🔍 质量检查

### 导入验证脚本
```python
def verify_import_quality():
    with driver.session(database="lianghuakaifa") as session:
        # 检查导入数量
        result = session.run("MATCH (doc:Document) RETURN count(doc) as doc_count")
        doc_count = result.single()['doc_count']
        print(f"导入文档数量: {doc_count}")
        
        # 检查孤立文档
        result = session.run("""
            MATCH (doc:Document)
            WHERE NOT (doc)-[:HAS_TAG|RELATES_TO|REFERENCES]-()
            RETURN count(doc) as orphan_count
        """)
        orphan_count = result.single()['orphan_count']
        print(f"孤立文档数量: {orphan_count}")
        
        # 检查标签分布
        result = session.run("""
            MATCH (tag:Tag)<-[:HAS_TAG]-(doc:Document)
            RETURN tag.name, count(doc) as doc_count
            ORDER BY doc_count DESC LIMIT 10
        """)
        print("标签分布:")
        for record in result:
            print(f"  {record['tag.name']}: {record['doc_count']}篇文档")
```

### 数据质量指标
```yaml
质量检查项:
  完整性:
    - 文档标题不能为空
    - 必须有分类和类型
    - 文件路径必须存在

  一致性:
    - 标签命名规范统一
    - 作者名称标准化
    - 日期格式统一

  关联性:
    - 每个文档至少有一个标签
    - 技术文档必须关联到模块
    - 引用关系的准确性

  可用性:
    - 文档内容可读性
    - 关键信息提取准确
    - 搜索结果相关度
```

## 🛠️ 实用工具

### 1. 文档元数据提取工具
```python
def extract_metadata_from_file(file_path):
    """从文件中提取元数据"""
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 提取标题（第一个#标题）
    title_match = re.search(r'^#\s+(.+)$', content, re.MULTILINE)
    title = title_match.group(1) if title_match else file_path.stem
    
    # 提取标签（从内容或文件名推断）
    tags = extract_tags_from_content(content)
    
    # 提取相关模块
    modules = extract_modules_from_content(content)
    
    return {
        'title': title,
        'category': infer_category(file_path),
        'type': infer_type(file_path, content),
        'tags': tags,
        'related_modules': modules,
        'file_path': str(file_path.relative_to(project_root))
    }
```

### 2. 关系发现工具
```python
def discover_document_relationships():
    """发现文档间的潜在关系"""
    # 基于内容相似度
    # 基于标签共同性
    # 基于引用关系
    # 基于时间序列
    pass
```

### 3. 导入状态监控
```python
def monitor_import_progress():
    """监控导入进度"""
    # 实时显示导入状态
    # 错误日志记录
    # 性能统计
    pass
```

## 🚨 常见问题

### Q: 导入过程中出现编码错误？
**A**: 
1. 确保所有文档使用UTF-8编码
2. 使用 `encoding='utf-8'` 参数读取文件
3. 处理特殊字符和emoji

### Q: 导入后关系混乱？
**A**:
1. 清理数据前先备份
2. 使用事务确保操作原子性
3. 分阶段导入，逐步验证

### Q: 性能问题，导入很慢？
**A**:
1. 批量操作，避免单个文档单次事务
2. 使用索引加速查询
3. 考虑使用APOC插件

### Q: 重复导入问题？
**A**:
1. 使用MERGE而不是CREATE
2. 建立唯一性约束
3. 导入前检查已存在的节点

## 📈 导入后优化

### 1. 创建索引
```cypher
// 文档标题索引
CREATE INDEX doc_title_idx FOR (doc:Document) ON (doc.title)

// 文件路径索引
CREATE INDEX doc_path_idx FOR (doc:Document) ON (doc.file_path)

// 标签索引
CREATE INDEX tag_name_idx FOR (tag:Tag) ON (tag.name)
```

### 2. 定期维护
```python
# 每周执行的维护任务
def weekly_maintenance():
    # 清理孤立节点
    # 更新文档修改时间
    # 重新计算关系权重
    # 优化索引性能
    pass
```

### 3. 增量更新
```python
def incremental_update():
    """增量更新变更的文档"""
    # 检测文件变更
    # 只更新修改的文档
    # 更新关联关系
    pass
```

## 📚 相关命令参考

### Neo4j常用查询
```cypher
// 查看所有文档
MATCH (doc:Document) RETURN doc LIMIT 25

// 查找特定标签的文档
MATCH (doc:Document)-[:HAS_TAG]->(tag:Tag {name: "架构"})
RETURN doc.title, doc.file_path

// 查找模块相关文档
MATCH (doc:Document)-[:RELATES_TO]->(mod:Module {name: "L_SERVICE"})
RETURN doc.title, doc.category

// 文档引用网络
MATCH path = (doc1:Document)-[:REFERENCES*1..3]->(doc2:Document)
RETURN path LIMIT 10
```

### 验证命令
```bash
# 检查Neo4j连接
python -c "from neo4j import GraphDatabase; print('Neo4j连接正常')"

# 查看数据库状态
python scripts/check_neo4j_status.py

# 导入验证
python scripts/verify_document_import.py
```

---

**导入成功后，你将拥有一个结构化的项目知识图谱，支持复杂的查询和关联分析！**

## 📚 相关文档

- [MCP系统选择指南](./mcp_selection_guide.md)
- [维护操作指南](./maintenance_guide.md)
- [最佳实践指导](./best_practices.md)
