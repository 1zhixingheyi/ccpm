> 本文已合并至 vNext：../../docs_vnext/70_报告存档/文档管理报告/Misc/MinIO重配置执行计划.md

# MinIO重配置执行计划

**执行时间**: 2025-09-10  
**目标**: 将MinIO服务配置为使用.env文件中的标准凭据  
**当前状态**: MinIO使用 minioadmin/minioadmin，需要改为 lianghua_minio/liuyan860721

---

## 📊 当前状态分析

### 验证结果
- ✅ 配置文件(.env): 已正确设置为 `lianghua_minio/liuyan860721`
- ❌ MinIO服务: 仍使用旧凭据 `minioadmin/minioadmin`
- ✅ 控制台访问: http://localhost:9002 可访问
- ❌ API连接: 使用配置文件凭据连接失败

### 问题根源
MinIO服务在启动时没有使用环境变量中的新凭据，仍在使用之前的默认凭据。

---

## 🔧 立即执行步骤

### 步骤1: 停止MinIO服务
```bash
# 在任务管理器中找到 minio.exe 进程并结束
# 或者在MinIO运行的命令行窗口按 Ctrl+C
```

### 步骤2: 设置环境变量
在新的命令行窗口中执行：
```bash
set MINIO_ROOT_USER=lianghua_minio
set MINIO_ROOT_PASSWORD=liuyan860721
echo 环境变量已设置: %MINIO_ROOT_USER% / %MINIO_ROOT_PASSWORD%
```

### 步骤3: 重新启动MinIO
```bash
E:\Programs\DatabaseTools\MinIO\minio.exe server E:\Database\databases\minio --console-address ":9002"
```

### 步骤4: 验证重配置
运行验证脚本：
```bash
cd E:\AI\code_2\lianghua\lianghuakaifa_v2
python scripts/verify_minio_config.py
```

---

## 📋 验证检查清单

重配置完成后，以下项目应该全部为 ✅：

- [ ] **配置加载**: 配置管理器正确读取 lianghua_minio 凭据
- [ ] **API连接**: Python代码能使用配置文件凭据连接MinIO
- [ ] **存储桶访问**: 能够列出和访问 lianghua-minio 存储桶
- [ ] **权限测试**: 能够上传、下载、删除测试对象
- [ ] **控制台登录**: http://localhost:9002 使用新凭据登录成功

### 预期的成功输出
```
🔧 MinIO配置一致性验证
==================================================
✅ 配置加载成功:
  访问密钥: lianghua_minio
  密码: liuyan860721

✅ MinIO连接成功!
  发现存储桶数量: 6

✅ 存储桶 'lianghua-minio' 存在
  存储桶中的对象数量: 5

✅ 上传权限正常
✅ 下载权限正常  
✅ 删除权限正常

✅ 控制台可访问
  控制台地址: http://localhost:9002
  登录凭据: lianghua_minio / liuyan860721

总体状态: 🎉 配置一致性验证通过!
```

---

## ⚠️ 如果重配置失败

### 备用方案A: 完全重置
如果环境变量方式不生效，执行完全重置：

1. **停止MinIO服务**
2. **删除配置目录**:
   ```bash
   rmdir /s /q "E:\Database\databases\minio\.minio"
   ```
3. **重新启动**:
   ```bash
   set MINIO_ROOT_USER=lianghua_minio
   set MINIO_ROOT_PASSWORD=liuyan860721
   E:\Programs\DatabaseTools\MinIO\minio.exe server E:\Database\databases\minio --console-address ":9002"
   ```

### 备用方案B: 使用配置文件
创建 MinIO 配置文件：

1. 创建 `E:\Database\databases\minio\config.json`:
   ```json
   {
     "version": "1",
     "credential": {
       "accessKey": "lianghua_minio",
       "secretKey": "liuyan860721"
     }
   }
   ```

2. 使用 `--config-dir` 参数启动：
   ```bash
   E:\Programs\DatabaseTools\MinIO\minio.exe server E:\Database\databases\minio --config-dir E:\Database\databases\minio --console-address ":9002"
   ```

---

## 🎯 重配置完成确认

当验证脚本显示以下内容时，表示重配置成功：
- ✅ 所有连接测试通过
- ✅ 存储桶访问正常
- ✅ 权限测试成功
- 🎉 总体状态: 配置一致性验证通过

此时，Claude在任何测试中都将自动使用.env文件中的正确凭据，无需手动调整配置。

---

## 📞 需要协助时

如果按照以上步骤仍无法成功重配置，请提供：
1. MinIO启动时的完整输出日志
2. 验证脚本的完整输出
3. 任务管理器中MinIO进程的状态
4. 环境变量设置的确认信息

这样可以进一步诊断和解决配置问题。
