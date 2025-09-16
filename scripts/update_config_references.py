#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-31
Author: 阶段2 - 配置引用更新专家
Purpose: 更新代码中的配置引用到统一配置管理系统
Dependencies: config.core.config_manager, ast, re
Status: Implementation - Phase 2

Description:
    自动扫描并更新项目中所有Python文件的配置引用，
    从分散的配置导入迁移到统一配置管理系统API。
    
    更新范围:
    - Python文件中的配置import语句
    - 配置访问方式更新
    - 向后兼容性处理
    - 引用完整性验证
"""

import ast
import re
import logging
from pathlib import Path
from typing import Dict, List, Set, Tuple, Optional
from dataclasses import dataclass
from datetime import datetime


@dataclass
class ConfigReference:
    """配置引用记录"""
    file_path: Path
    line_number: int
    original_code: str
    updated_code: str
    reference_type: str  # import, call, attribute
    confidence: float  # 更新置信度 0-1


@dataclass
class UpdateResult:
    """更新结果记录"""
    file_path: Path
    total_references: int
    updated_references: int
    errors: List[str]
    warnings: List[str]
    references: List[ConfigReference]


class ConfigReferenceUpdater:
    """配置引用更新工具"""
    
    def __init__(self, project_root: Optional[Path] = None):
        self.project_root = project_root or Path(__file__).parent.parent
        self.update_log: List[UpdateResult] = []
        
        # 设置日志
        self._setup_logging()
        
        # 构建更新规则
        self.update_rules = self._build_update_rules()
        
        # 排除目录
        self.exclude_dirs = {".git", "__pycache__", ".pytest_cache", "node_modules", ".venv", "venv"}
    
    def _setup_logging(self):
        """设置日志系统"""
        log_dir = self.project_root / "logs"
        log_dir.mkdir(exist_ok=True)
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_dir / "config_reference_update.log"),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
    
    def _build_update_rules(self) -> Dict[str, Dict[str, str]]:
        """构建配置引用更新规则"""
        return {
            # Import语句更新规则
            "imports": {
                # 存储层配置
                r"from\s+L_STORAGE\..*?config.*?import": "from config.layers.storage_unified import",
                r"from\s+.*storage.*config.*import": "from config.layers.storage_unified import",
                
                # 服务层配置
                r"from\s+L_SERVICE\..*?config.*?import": "from config.layers.service_unified import",
                r"from\s+.*service.*config.*import": "from config.layers.service_unified import",
                
                # 网关层配置
                r"from\s+L_GATEWAY\..*?config.*?import": "from config.layers.gateway_unified import",
                r"from\s+.*gateway.*config.*import": "from config.layers.gateway_unified import",
                
                # 核心配置管理
                r"from\s+config\.settings": "from config.core.config_manager",
                r"import\s+config\.settings": "from config.core.config_manager import ConfigManager",
            },
            
            # 函数调用更新规则
            "calls": {
                # 数据库配置调用
                r"get_database_config\(\s*['\"]mysql['\"]?\s*\)": "await config_manager.get_database_url('mysql')",
                r"get_database_config\(\s*['\"]redis['\"]?\s*\)": "await config_manager.get_database_url('redis')",
                r"get_database_config\(\s*['\"]clickhouse['\"]?\s*\)": "await config_manager.get_database_url('clickhouse')",
                r"get_database_config\(\s*['\"]minio['\"]?\s*\)": "await config_manager.get_database_url('minio')",
                
                # 存储配置调用
                r"get_storage_config\(\s*\)": "await storage_config.get_all_storage_services()",
                r"get_redis_config\(\s*\)": "await storage_config.get_hot_storage_config()",
                r"get_clickhouse_config\(\s*\)": "await storage_config.get_warm_storage_config()",
                r"get_mysql_config\(\s*\)": "await storage_config.get_cool_storage_config()",
                r"get_minio_config\(\s*\)": "await storage_config.get_cold_storage_config()",
                
                # 服务配置调用
                r"get_service_config\(\s*['\"]market_data['\"]?\s*\)": "await service_config.get_market_data_config()",
                r"get_service_config\(\s*['\"]strategy['\"]?\s*\)": "await service_config.get_strategy_config()",
                r"get_service_config\(\s*['\"]trading['\"]?\s*\)": "await service_config.get_trading_config()",
                r"get_service_config\(\s*['\"]risk['\"]?\s*\)": "await service_config.get_risk_config()",
            },
            
            # 属性访问更新规则
            "attributes": {
                r"config\.database\.mysql": "await config_manager.get_database_config('mysql')",
                r"config\.database\.redis": "await config_manager.get_database_config('redis')",
                r"config\.storage\.hot": "await storage_config.get_hot_storage_config()",
                r"config\.storage\.warm": "await storage_config.get_warm_storage_config()",
                r"settings\.DATABASE_URL": "await config_manager.get_database_url('mysql')",
                r"settings\.REDIS_URL": "await config_manager.get_database_url('redis')",
            }
        }
    
    async def run_full_update(self) -> bool:
        """执行完整的配置引用更新"""
        self.logger.info("开始配置引用更新")
        
        try:
            # 1. 扫描Python文件
            python_files = await self._scan_python_files()
            self.logger.info(f"发现 {len(python_files)} 个Python文件")
            
            # 2. 更新配置引用
            update_success = await self._update_config_references(python_files)
            
            # 3. 验证更新结果
            validation_success = await self._validate_updates()
            
            # 4. 生成更新报告
            await self._generate_update_report()
            
            success = update_success and validation_success
            self.logger.info(f"配置引用更新{'成功' if success else '失败'}")
            
            return success
            
        except Exception as e:
            self.logger.error(f"配置引用更新异常: {e}")
            return False
    
    async def _scan_python_files(self) -> List[Path]:
        """扫描Python文件"""
        self.logger.info("扫描Python文件")
        
        python_files = []
        
        for py_file in self.project_root.rglob("*.py"):
            # 排除特定目录
            if any(exclude_dir in py_file.parts for exclude_dir in self.exclude_dirs):
                continue
            
            # 排除临时文件和备份文件
            if py_file.name.startswith('.') or py_file.name.endswith('.bak'):
                continue
            
            python_files.append(py_file)
            self.logger.debug(f"  发现Python文件: {py_file}")
        
        return python_files
    
    async def _update_config_references(self, python_files: List[Path]) -> bool:
        """更新配置引用"""
        self.logger.info("开始更新配置引用")
        
        update_success = True
        
        for py_file in python_files:
            try:
                result = await self._update_single_file(py_file)
                self.update_log.append(result)
                
                if result.updated_references > 0:
                    self.logger.info(f"  ✓ 更新文件: {py_file.relative_to(self.project_root)} ({result.updated_references}/{result.total_references})")
                
                if result.errors:
                    self.logger.error(f"  ✗ 更新错误: {py_file.relative_to(self.project_root)}")
                    for error in result.errors:
                        self.logger.error(f"    - {error}")
                    update_success = False
                
                for warning in result.warnings:
                    self.logger.warning(f"    - {warning}")
                    
            except Exception as e:
                self.logger.error(f"  ✗ 更新异常: {py_file} - {e}")
                update_success = False
        
        return update_success
    
    async def _update_single_file(self, py_file: Path) -> UpdateResult:
        """更新单个Python文件"""
        result = UpdateResult(
            file_path=py_file,
            total_references=0,
            updated_references=0,
            errors=[],
            warnings=[],
            references=[]
        )
        
        try:
            # 读取文件内容
            original_content = py_file.read_text(encoding='utf-8')
            updated_content = original_content
            
            # 检测配置引用
            references = await self._detect_config_references(py_file, original_content)
            result.total_references = len(references)
            
            if references:
                # 更新配置引用
                for ref in references:
                    if ref.confidence >= 0.8:  # 高置信度才更新
                        updated_content = updated_content.replace(ref.original_code, ref.updated_code)
                        result.updated_references += 1
                        result.references.append(ref)
                    else:
                        result.warnings.append(f"低置信度引用跳过: {ref.original_code}")
                
                # 写入更新内容
                if result.updated_references > 0:
                    # 创建备份
                    backup_file = py_file.with_suffix('.py.bak')
                    backup_file.write_text(original_content, encoding='utf-8')
                    
                    # 写入更新内容
                    py_file.write_text(updated_content, encoding='utf-8')
                    result.warnings.append(f"已创建备份: {backup_file.name}")
        
        except Exception as e:
            result.errors.append(f"文件更新异常: {e}")
        
        return result
    
    async def _detect_config_references(self, py_file: Path, content: str) -> List[ConfigReference]:
        """检测配置引用"""
        references = []
        lines = content.split('\n')
        
        for line_num, line in enumerate(lines, 1):
            # 检测Import语句
            import_refs = self._detect_import_references(line, line_num)
            references.extend(import_refs)
            
            # 检测函数调用
            call_refs = self._detect_call_references(line, line_num)
            references.extend(call_refs)
            
            # 检测属性访问
            attr_refs = self._detect_attribute_references(line, line_num)
            references.extend(attr_refs)
        
        # 为每个引用设置文件路径
        for ref in references:
            ref.file_path = py_file
        
        return references
    
    def _detect_import_references(self, line: str, line_num: int) -> List[ConfigReference]:
        """检测Import引用"""
        references = []
        
        for pattern, replacement in self.update_rules["imports"].items():
            if re.search(pattern, line, re.IGNORECASE):
                # 构建更新的import语句
                updated_line = re.sub(pattern, replacement, line, flags=re.IGNORECASE)
                
                ref = ConfigReference(
                    file_path=Path(),  # 后续设置
                    line_number=line_num,
                    original_code=line.strip(),
                    updated_code=updated_line.strip(),
                    reference_type="import",
                    confidence=0.9
                )
                references.append(ref)
        
        return references
    
    def _detect_call_references(self, line: str, line_num: int) -> List[ConfigReference]:
        """检测函数调用引用"""
        references = []
        
        for pattern, replacement in self.update_rules["calls"].items():
            matches = list(re.finditer(pattern, line))
            for match in matches:
                # 需要添加config_manager实例获取
                updated_code = replacement
                if "config_manager." in updated_code and "config_manager =" not in line:
                    # 需要先获取config_manager实例
                    updated_code = f"config_manager = await ConfigManager.get_instance(); {updated_code}"
                
                ref = ConfigReference(
                    file_path=Path(),
                    line_number=line_num,
                    original_code=match.group(),
                    updated_code=updated_code,
                    reference_type="call",
                    confidence=0.85
                )
                references.append(ref)
        
        return references
    
    def _detect_attribute_references(self, line: str, line_num: int) -> List[ConfigReference]:
        """检测属性访问引用"""
        references = []
        
        for pattern, replacement in self.update_rules["attributes"].items():
            matches = list(re.finditer(pattern, line))
            for match in matches:
                ref = ConfigReference(
                    file_path=Path(),
                    line_number=line_num,
                    original_code=match.group(),
                    updated_code=replacement,
                    reference_type="attribute",
                    confidence=0.8
                )
                references.append(ref)
        
        return references
    
    async def _validate_updates(self) -> bool:
        """验证更新结果"""
        self.logger.info("验证配置引用更新结果")
        
        validation_success = True
        total_files = len(self.update_log)
        updated_files = len([r for r in self.update_log if r.updated_references > 0])
        total_references = sum(r.total_references for r in self.update_log)
        updated_references = sum(r.updated_references for r in self.update_log)
        
        self.logger.info(f"  文件统计: {updated_files}/{total_files} 个文件已更新")
        self.logger.info(f"  引用统计: {updated_references}/{total_references} 个引用已更新")
        
        # 检查错误
        files_with_errors = [r for r in self.update_log if r.errors]
        if files_with_errors:
            self.logger.error(f"  {len(files_with_errors)} 个文件存在更新错误")
            validation_success = False
        
        # 语法验证 (检查更新后的文件是否能正常解析)
        for result in self.update_log:
            if result.updated_references > 0:
                try:
                    content = result.file_path.read_text(encoding='utf-8')
                    ast.parse(content)
                    self.logger.debug(f"  ✓ 语法验证通过: {result.file_path.name}")
                except SyntaxError as e:
                    self.logger.error(f"  ✗ 语法错误: {result.file_path.name} - {e}")
                    validation_success = False
                except Exception as e:
                    self.logger.warning(f"  ? 语法验证异常: {result.file_path.name} - {e}")
        
        return validation_success
    
    async def _generate_update_report(self):
        """生成更新报告"""
        report_file = self.project_root / "logs" / f"config_reference_update_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
        
        total_files = len(self.update_log)
        updated_files = len([r for r in self.update_log if r.updated_references > 0])
        total_references = sum(r.total_references for r in self.update_log)
        updated_references = sum(r.updated_references for r in self.update_log)
        files_with_errors = [r for r in self.update_log if r.errors]
        
        report_content = f"""# 配置引用更新报告

**更新时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
**更新工具**: 配置引用更新脚本 v1.0

## 更新概览

- **总文件数**: {total_files}
- **已更新文件**: {updated_files}
- **总配置引用**: {total_references}
- **已更新引用**: {updated_references}
- **更新成功率**: {(updated_references/total_references*100) if total_references > 0 else 0:.1f}%
- **错误文件数**: {len(files_with_errors)}

## 更新统计

### 引用类型统计

"""
        
        # 统计引用类型
        import_count = sum(len([ref for ref in r.references if ref.reference_type == "import"]) for r in self.update_log)
        call_count = sum(len([ref for ref in r.references if ref.reference_type == "call"]) for r in self.update_log)
        attr_count = sum(len([ref for ref in r.references if ref.reference_type == "attribute"]) for r in self.update_log)
        
        report_content += f"""- **Import语句**: {import_count} 个
- **函数调用**: {call_count} 个  
- **属性访问**: {attr_count} 个

### 更新详情

"""
        
        for result in self.update_log:
            if result.updated_references > 0:
                report_content += f"#### `{result.file_path.relative_to(self.project_root)}`\n\n"
                report_content += f"- 更新引用: {result.updated_references}/{result.total_references}\n"
                
                if result.references:
                    report_content += "- 更新内容:\n"
                    for ref in result.references[:5]:  # 只显示前5个
                        report_content += f"  - L{ref.line_number}: `{ref.original_code}` → `{ref.updated_code}`\n"
                    
                    if len(result.references) > 5:
                        report_content += f"  - ... 还有 {len(result.references) - 5} 个更新\n"
                
                report_content += "\n"
        
        if files_with_errors:
            report_content += "### 错误文件\n\n"
            for result in files_with_errors:
                report_content += f"#### `{result.file_path.relative_to(self.project_root)}`\n\n"
                for error in result.errors:
                    report_content += f"- ❌ {error}\n"
                report_content += "\n"
        
        report_content += f"""
## 后续步骤

1. 检查语法错误和导入错误
2. 运行完整的单元测试
3. 验证配置访问功能正常
4. 删除备份文件（.py.bak）
5. 提交代码变更

## 备份说明

所有更新的文件都已创建备份（.py.bak），如需回滚可使用备份文件恢复。

---
*报告由配置引用更新工具自动生成*
"""
        
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(report_content)
        
        self.logger.info(f"更新报告已生成: {report_file}")


async def main():
    """主函数"""
    updater = ConfigReferenceUpdater()
    success = await updater.run_full_update()
    
    if success:
        print("✅ 配置引用更新成功完成")
        return 0
    else:
        print("❌ 配置引用更新失败，请检查日志")
        return 1


if __name__ == "__main__":
    import asyncio
    exit_code = asyncio.run(main())
    exit(exit_code)