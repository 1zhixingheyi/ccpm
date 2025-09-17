# CCPM 系统复用迁移指南

## 🎯 概述

本指南详细说明如何将成熟的量化交易系统 v2 的 CCPM 框架和需求发现系统复用到新项目中。基于 99 个配置文件的完整生态系统，提供三种不同层次的迁移方案。

## 📋 前置条件检查

### 目标项目要求
- [ ] 已初始化 CCPM 框架（基础版本）
- [ ] Python 3.8+ 环境
- [ ] Node.js 14+ 环境（如需内存优化工具）
- [ ] Git 版本控制
- [ ] 端口 8000、8001 可用

### 源项目准备
- [ ] 确认源项目路径：`E:\AI\code_2\lianghua\lianghuakaifa_v2`
- [ ] 验证系统可正常运行（`python main.py` 和 `python run_requirements_discovery.py`）
- [ ] 备份重要配置文件

## 🔄 迁移方案对比

| 方案 | 复制内容 | 适用场景 | 复杂度 | 功能完整度 |
|------|----------|----------|--------|------------|
| 完整系统复用 | 全部文件 | 需要完整功能的新项目 | 高 | 100% |
| CCPM框架 | 项目管理框架 | 只需项目管理功能 | 中 | 60% |
| 需求发现 | 需求发现系统 | 只需需求管理功能 | 低 | 40% |

## 📦 方案一：完整系统复用

### 适用场景
- 新的量化交易项目
- 需要完整的需求发现和项目管理生态
- 团队规模较大，需要完整工具链

### 复制步骤

#### 1. 核心文件复制
```bash
# 复制完整.claude目录
cp -r E:\AI\code_2\lianghua\lianghuakaifa_v2\.claude\* /path/to/new/project/.claude/

# 复制需求发现系统
cp -r E:\AI\code_2\lianghua\lianghuakaifa_v2\requirements_discovery /path/to/new/project/

# 复制启动脚本
cp E:\AI\code_2\lianghua\lianghuakaifa_v2\main.py /path/to/new/project/
cp E:\AI\code_2\lianghua\lianghuakaifa_v2\run_requirements_discovery.py /path/to/new/project/

# 复制测试文件
cp E:\AI\code_2\lianghua\lianghuakaifa_v2\test_requirements_extraction.py /path/to/new/project/
```

#### 2. 配置文件更新
```bash
# 更新项目元数据
vim /path/to/new/project/.claude/project.json
```

**项目特定配置更新清单：**
- [ ] 项目名称和描述
- [ ] 项目路径配置
- [ ] GitHub 仓库信息
- [ ] 端口配置（如有冲突）
- [ ] 数据库路径（如使用）

#### 3. 上下文信息更新
```bash
# 更新各个上下文文件
cd /path/to/new/project/.claude/context/

# 需要更新的文件列表
files=(
    "project-brief.md"
    "project-overview.md" 
    "project-vision.md"
    "tech-context.md"
    "product-context.md"
    "progress.md"
    "project-structure.md"
    "system-patterns.md"
    "project-style-guide.md"
)

for file in "${files[@]}"; do
    echo "更新 $file 中的项目特定信息..."
    # 手动编辑或使用脚本替换项目名称等信息
done
```

#### 4. 依赖安装
```bash
cd /path/to/new/project/

# 安装Python依赖
pip install fastapi uvicorn jinja2 python-multipart aiofiles

# 如果有requirements.txt
pip install -r requirements.txt

# 验证Node.js工具（内存优化）
node .claude/scripts/memory-optimization.js --help
```

#### 5. 系统验证
```bash
# 启动主服务
python main.py &

# 启动需求发现服务
python run_requirements_discovery.py &

# 验证服务可访问
curl http://localhost:8000/health
curl http://localhost:8001/

# 验证Web界面
# 浏览器访问 http://localhost:8000 和 http://localhost:8001
```

### 预期结果
- ✅ 完整的需求发现Web界面
- ✅ 全套CCPM项目管理工具
- ✅ 内存优化和性能监控
- ✅ 完整的上下文信息系统
- ✅ 生产级工具链

## 📋 方案二：仅CCPM框架复用

### 适用场景
- 已有业务系统，只需要项目管理功能
- 团队主要需要任务管理和进度跟踪
- 不需要需求发现的自动化功能

### 复制步骤

#### 1. 核心框架文件
```bash
# 复制核心配置
cp E:\AI\code_2\lianghua\lianghuakaifa_v2\.claude\CLAUDE.md /path/to/new/project/.claude/
cp E:\AI\code_2\lianghua\lianghuakaifa_v2\.claude\.mcp.json /path/to/new/project/.claude/
cp E:\AI\code_2\lianghua\lianghuakaifa_v2\.claude\project.json /path/to/new/project/.claude/

# 复制项目管理相关目录
cp -r E:\AI\code_2\lianghua\lianghuakaifa_v2\.claude\commands /path/to/new/project/.claude/
cp -r E:\AI\code_2\lianghua\lianghuakaifa_v2\.claude\agents /path/to/new/project/.claude/
cp -r E:\AI\code_2\lianghua\lianghuakaifa_v2\.claude\rules /path/to/new/project/.claude/
cp -r E:\AI\code_2\lianghua\lianghuakaifa_v2\.claude\context /path/to/new/project/.claude/

# 复制PRD和Epic（作为模板）
cp -r E:\AI\code_2\lianghua\lianghuakaifa_v2\.claude\prds /path/to/new/project/.claude/
cp -r E:\AI\code_2\lianghua\lianghuakaifa_v2\.claude\epics /path/to/new/project/.claude/
```

#### 2. 可选工具复制
```bash
# 如果需要内存优化工具
cp -r E:\AI\code_2\lianghua\lianghuakaifa_v2\.claude\scripts /path/to/new/project/.claude/

# 如果需要分析模板
cp -r E:\AI\code_2\lianghua\lianghuakaifa_v2\.claude\temp-analysis-files /path/to/new/project/.claude/
```

#### 3. 配置调整
- 清理 `prds/requirements.md`（需求发现相关）
- 清理 `epics/requirements/`（需求发现Epic）
- 更新 `context/` 文件以反映新项目信息

### 预期结果
- ✅ 完整的CCPM命令系统
- ✅ 项目上下文管理
- ✅ Epic和Task工作流
- ✅ 性能优化工具（可选）
- ❌ 需求发现Web界面

## 🔍 方案三：仅需求发现系统

### 适用场景
- 已有项目管理工具，只需要需求发现功能
- 希望独立使用需求发现系统
- 轻量级集成需求

### 复制步骤

#### 1. 需求发现核心文件
```bash
# 复制需求发现系统
cp -r E:\AI\code_2\lianghua\lianghuakaifa_v2\requirements_discovery /path/to/new/project/

# 复制启动脚本
cp E:\AI\code_2\lianghua\lianghuakaifa_v2\run_requirements_discovery.py /path/to/new/project/
cp E:\AI\code_2\lianghua\lianghuakaifa_v2\test_requirements_extraction.py /path/to/new/project/

# 可选：复制主服务（如需要API）
cp E:\AI\code_2\lianghua\lianghuakaifa_v2\main.py /path/to/new/project/
```

#### 2. 最小化配置
```bash
# 创建最小化的.claude配置
mkdir -p /path/to/new/project/.claude
echo '{"name": "需求发现项目", "version": "1.0.0"}' > /path/to/new/project/.claude/project.json
```

#### 3. 路径配置更新
编辑 `requirements_discovery/requirements_discovery_system.py`：
```python
# 更新项目路径配置
PROJECT_ROOT = "/path/to/new/project"
```

### 预期结果
- ✅ 需求发现Web界面（端口8001）
- ✅ 多源需求提取功能
- ✅ 智能分类和审批工作流
- ❌ CCPM项目管理功能
- ❌ 内存优化工具

## 🔧 迁移后配置调优

### 通用配置检查

#### 1. 端口配置
```python
# main.py
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)  # 确保端口可用

# run_requirements_discovery.py  
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8001)  # 确保端口可用
```

#### 2. 路径配置
```bash
# 检查所有硬编码路径
grep -r "E:\\AI\\code_2\\lianghua\\lianghuakaifa_v2" /path/to/new/project/
# 替换为新项目路径
```

#### 3. GitHub集成配置
```json
// .claude/project.json
{
  "github": {
    "owner": "your-username",
    "repo": "your-repo-name",
    "branch": "main"
  }
}
```

### 性能优化配置

#### 1. 内存优化配置
```javascript
// .claude/scripts/memory-optimization.js
const CONFIG = {
    maxMemoryMB: 512,        // 根据项目规模调整
    checkIntervalMs: 30000,  // 检查间隔
    logLevel: 'info'         // 日志级别
};
```

#### 2. 数据库配置
```python
# requirements_discovery/requirements_discovery_system.py
DATABASE_CONFIG = {
    'path': './data/requirements.db',  # 确保路径正确
    'backup_interval': 3600,           # 备份间隔
    'max_connections': 10              # 最大连接数
}
```

## 🧪 验证测试清单

### 功能验证

#### 完整系统验证
- [ ] 主服务正常启动（端口8000）
- [ ] 需求发现服务正常启动（端口8001）
- [ ] Web界面可正常访问
- [ ] 需求提取功能正常
- [ ] 内存优化工具可运行
- [ ] CCPM命令可正常使用

#### CCPM框架验证
- [ ] `/context:prime` 命令正常工作
- [ ] Epic和Task创建功能正常
- [ ] 上下文信息加载正确
- [ ] 项目管理工作流完整

#### 需求发现验证
- [ ] 需求提取界面可访问
- [ ] 文件上传功能正常
- [ ] 需求分类功能正常
- [ ] 审批工作流正常

### 性能验证
```bash
# 内存使用检查
node .claude/scripts/memory-test.js

# 并发测试
curl -X POST http://localhost:8001/api/extract-requirements \
  -F "file=@test_document.txt" \
  -H "Content-Type: multipart/form-data"

# 响应时间测试
time curl http://localhost:8000/health
```

## 🚨 常见问题排查

### 端口冲突
```bash
# 检查端口占用
netstat -an | grep :8000
netstat -an | grep :8001

# 修改配置文件中的端口号
```

### 依赖缺失
```bash
# Python依赖问题
pip install --upgrade pip
pip install -r requirements.txt

# Node.js依赖问题
npm install -g node-check-updates
```

### 权限问题
```bash
# 文件权限
chmod +x .claude/scripts/*.js
chmod 755 .claude/scripts/

# 目录权限
sudo chown -R $USER:$USER /path/to/new/project/
```

### 配置文件问题
```bash
# 验证JSON格式
python -m json.tool .claude/project.json

# 验证MCP配置
python -c "import json; print(json.load(open('.claude/.mcp.json')))"
```

## 📈 迁移后优化建议

### 短期优化（1-2周）
1. **配置调优**：根据新项目特点调整配置参数
2. **数据迁移**：如有历史数据需要迁移
3. **用户培训**：团队成员熟悉新系统
4. **监控设置**：配置系统监控和告警

### 中期优化（1-2个月）
1. **功能定制**：根据新项目需求定制功能
2. **性能调优**：基于实际使用情况优化性能
3. **集成扩展**：与现有工具链集成
4. **流程优化**：优化工作流程和标准

### 长期优化（3-6个月）
1. **功能增强**：基于使用反馈增强功能
2. **架构升级**：考虑架构优化和技术升级
3. **生态建设**：建设完整的工具生态
4. **最佳实践**：总结和推广最佳实践

## 🎯 成功标准

### 技术标准
- ✅ 所有服务正常启动和运行
- ✅ 核心功能100%可用
- ✅ 性能指标达到预期
- ✅ 系统稳定性良好

### 业务标准
- ✅ 团队能够熟练使用
- ✅ 工作效率显著提升
- ✅ 项目管理流程顺畅
- ✅ 需求管理质量改善

### 维护标准
- ✅ 文档完整且易于理解
- ✅ 配置管理规范
- ✅ 监控和告警完善
- ✅ 备份和恢复机制健全

---

> 本指南提供了完整的CCPM系统迁移方案，从简单的功能复用到完整的生态系统复制，确保新项目能够快速获得成熟的项目管理和需求发现能力。选择合适的方案，遵循详细的步骤，即可成功实现系统复用。