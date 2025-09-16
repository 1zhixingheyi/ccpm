> 本文已合并至 vNext：../../docs_vnext/03_模块/L_ADAPTER层/QMT/QMT_API_标准使用模板.md

# QMT API 标准使用模板

## 版本信息
- **版本**: v2.0 标准模板
- **创建日期**: 2025-08-26
- **适用范围**: 量化交易系统所有QMT相关模块
- **状态**: 生产就绪

## 🎯 标准API使用模式

### ✅ 正确的API使用方式

```python
# 1. 标准导入方式
import xtquant.xtdata as xtdata
import xtquant.xttrader as xttrader
from xtquant.xttrader import XtQuantTrader, XtQuantTraderCallback
from xtquant.xttype import StockAccount

# 2. 数据连接（行情数据）
def connect_market_data():
    """连接QMT行情数据"""
    try:
        # 使用xtdata.connect()连接行情数据
        if xtdata.connect():
            print("✅ QMT行情数据连接成功")
            return True
        else:
            print("❌ QMT行情数据连接失败")
            return False
    except Exception as e:
        print(f"❌ 连接异常: {e}")
        return False

# 3. 交易连接（标准XtQuantTrader模式）
class QMTTraderManager:
    """QMT交易管理器标准实现"""
    
    def __init__(self, path: str, session_id: int = 1):
        self.path = path
        self.session_id = session_id
        self.trader = None
        self.is_connected = False
    
    def connect(self) -> bool:
        """建立交易连接"""
        try:
            # ✅ 使用XtQuantTrader类创建交易实例
            self.trader = XtQuantTrader(self.path, self.session_id)
            
            # ✅ 调用connect方法建立连接
            connect_result = self.trader.connect()
            
            if connect_result == 0:
                self.is_connected = True
                print(f"✅ QMT交易连接成功 - 会话ID: {self.session_id}")
                return True
            else:
                print(f"❌ QMT交易连接失败 - 错误代码: {connect_result}")
                return False
                
        except Exception as e:
            print(f"❌ 交易连接异常: {e}")
            return False
    
    def subscribe_account(self, account_id: str) -> bool:
        """订阅交易账户"""
        try:
            if not self.is_connected:
                print("❌ 未建立交易连接")
                return False
            
            # 创建账户对象
            account = StockAccount(account_id)
            
            # 订阅账户
            subscribe_result = self.trader.subscribe(account)
            
            if subscribe_result == 0:
                print(f"✅ 账户订阅成功: {account_id}")
                return True
            else:
                print(f"❌ 账户订阅失败: {subscribe_result}")
                return False
                
        except Exception as e:
            print(f"❌ 账户订阅异常: {e}")
            return False
    
    def disconnect(self):
        """断开连接"""
        try:
            if self.trader and self.is_connected:
                self.trader.disconnect()
                self.is_connected = False
                print("✅ QMT连接已断开")
        except Exception as e:
            print(f"⚠️ 断开连接异常: {e}")

# 4. 完整的QMT服务类模板
class QMTService:
    """QMT服务完整模板"""
    
    def __init__(self, config: dict):
        self.config = config
        self.trader_manager = None
        self.data_connected = False
    
    def initialize(self) -> bool:
        """初始化QMT服务"""
        try:
            # 1. 连接行情数据
            if not self.connect_market_data():
                return False
            
            # 2. 初始化交易管理器（如果需要）
            if self.config.get('enable_trading', False):
                path = self.config.get('path', '')
                session_id = self.config.get('session_id', 1)
                
                self.trader_manager = QMTTraderManager(path, session_id)
                
                if not self.trader_manager.connect():
                    return False
                
                # 订阅账户
                account_id = self.config.get('account_id')
                if account_id:
                    if not self.trader_manager.subscribe_account(account_id):
                        return False
            
            print("✅ QMT服务初始化成功")
            return True
            
        except Exception as e:
            print(f"❌ QMT服务初始化失败: {e}")
            return False
    
    def connect_market_data(self) -> bool:
        """连接市场数据"""
        try:
            self.data_connected = xtdata.connect()
            return self.data_connected
        except Exception as e:
            print(f"❌ 市场数据连接失败: {e}")
            return False
    
    def get_realtime_data(self, symbols: list) -> dict:
        """获取实时数据"""
        try:
            if not self.data_connected:
                print("❌ 市场数据未连接")
                return {}
            
            # ✅ 使用xtdata.get_full_tick获取实时数据
            tick_data = xtdata.get_full_tick(symbols)
            return tick_data
            
        except Exception as e:
            print(f"❌ 获取实时数据失败: {e}")
            return {}
    
    def cleanup(self):
        """清理资源"""
        try:
            if self.trader_manager:
                self.trader_manager.disconnect()
            print("✅ QMT服务清理完成")
        except Exception as e:
            print(f"⚠️ 清理异常: {e}")

# 5. 使用示例
def main():
    """使用示例"""
    config = {
        'enable_trading': True,
        'path': 'D:\\国金证券QMT交易端\\userdata_mini',
        'session_id': 102,
        'account_id': '8886163456'
    }
    
    # 创建QMT服务
    qmt_service = QMTService(config)
    
    try:
        # 初始化
        if qmt_service.initialize():
            print("🎉 QMT服务启动成功")
            
            # 获取实时数据示例
            symbols = ['000001.SZ', '000002.SZ']
            data = qmt_service.get_realtime_data(symbols)
            print(f"实时数据: {len(data)} 个股票")
            
        else:
            print("❌ QMT服务启动失败")
    
    finally:
        # 清理
        qmt_service.cleanup()

if __name__ == "__main__":
    main()
```

## ❌ 常见错误模式（需要修复）

```python
# ❌ 错误1: 直接调用connect方法（老版本API）
connect_result = xt_trader.connect()  # 错误！

# ❌ 错误2: 不正确的导入方式
from xtquant import xttrader  # 不够完整

# ❌ 错误3: 缺少异常处理
trader = XtQuantTrader(path, session_id)  # 没有try-catch

# ❌ 错误4: 不检查连接结果
trader.connect()  # 没有检查返回值
```

## 🔧 批量修复脚本

```python
#!/usr/bin/env python3
"""
QMT API 批量修复脚本
自动检测和修复项目中的QMT API使用问题
"""

import os
import re
from pathlib import Path

def fix_qmt_api_usage(file_path: Path):
    """修复单个文件的QMT API使用"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 修复模式1: 添加必要的导入
        if 'xtquant' in content and 'XtQuantTrader' not in content:
            import_pattern = r'(import xtquant\.xttrader as xttrader)'
            replacement = r'\1\nfrom xtquant.xttrader import XtQuantTrader, XtQuantTraderCallback'
            content = re.sub(import_pattern, replacement, content)
        
        # 修复模式2: 修正连接调用方式
        # 这个需要根据具体情况手动处理
        
        # 保存修复后的文件
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
            
        return True
        
    except Exception as e:
        print(f"修复文件失败 {file_path}: {e}")
        return False

def scan_and_fix_project(project_root: str):
    """扫描并修复整个项目"""
    python_files = list(Path(project_root).rglob('*.py'))
    qmt_files = []
    
    for file_path in python_files:
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                if 'xtquant' in content or 'QMT' in content:
                    qmt_files.append(file_path)
        except:
            continue
    
    print(f"发现 {len(qmt_files)} 个QMT相关文件")
    
    for file_path in qmt_files:
        print(f"处理: {file_path}")
        # fix_qmt_api_usage(file_path)  # 谨慎使用自动修复

if __name__ == "__main__":
    project_root = "E:/AI/code_2/lianghua/lianghuakaifa"
    scan_and_fix_project(project_root)
```

## 📋 检查清单

### 修复前检查
- [ ] 确认QMT客户端已安装
- [ ] 确认xtquant库已安装
- [ ] 备份需要修复的文件
- [ ] 记录当前错误信息

### 修复过程
- [ ] 更新导入语句
- [ ] 修正API调用方式
- [ ] 添加异常处理
- [ ] 检查返回值处理

### 修复后验证
- [ ] 编译检查无语法错误
- [ ] 运行基础连接测试
- [ ] 检查日志输出
- [ ] 验证功能完整性

## 🏆 最佳实践

### 1. 统一配置管理
```python
QMT_CONFIG = {
    'path': 'D:\\国金证券QMT交易端\\userdata_mini',
    'session_id': 102,
    'account_id': '8886163456',
    'timeout': 30,
    'retry_count': 3
}
```

### 2. 错误处理模式
```python
def safe_qmt_operation(func):
    """QMT操作安全装饰器"""
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            logger.error(f"QMT操作失败: {e}")
            return None
    return wrapper
```

### 3. 连接状态管理
```python
class QMTConnectionState(Enum):
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    ERROR = "error"
```

## 📞 技术支持

如需帮助，请参考：
- QMT官方文档: http://dict.thinktrader.net/
- 项目内部文档: `docs/三层DRY模块化规范/`
- 技术支持: 量化交易系统开发团队

---

**重要提醒**: 
1. 所有QMT相关代码都应该遵循此模板
2. 修复前务必备份原文件
3. 修复后进行完整的功能测试
4. 遇到问题及时查看日志并反馈
