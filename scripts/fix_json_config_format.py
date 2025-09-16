#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
修复数据库中JSON配置格式错误的脚本

修复内容：
1. 将Python列表语法['field']修复为JSON数组语法["field"]
2. 将单引号修复为双引号
3. 验证JSON格式的正确性
4. 批量更新config_json字段

Author: 量化交易系统开发团队
Date: 2025-09-02
Version: 1.0
Purpose: 标准化数据库中的JSON配置格式
"""

import sys
import pymysql
import json
import logging
import re
from pathlib import Path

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

class JSONConfigFixer:
    """JSON配置格式修复器"""
    
    def __init__(self):
        self.connection = None
        self.fixed_count = 0
        self.error_count = 0
        
    def connect_database(self):
        """连接数据库"""
        try:
            self.connection = pymysql.connect(**MYSQL_CONFIG)
            logger.info("✅ 数据库连接成功")
            return True
        except Exception as e:
            logger.error(f"❌ 数据库连接失败: {e}")
            return False
    
    def fix_python_list_syntax(self, config_str):
        """修复Python列表语法为JSON格式"""
        if not config_str:
            return config_str
            
        try:
            # 尝试直接解析JSON
            json.loads(config_str)
            return config_str  # 已经是有效的JSON
        except json.JSONDecodeError:
            pass
        
        # 修复常见的Python语法问题
        fixed_str = config_str
        
        # 1. 将单引号替换为双引号
        # 使用正则表达式更精确地替换
        fixed_str = re.sub(r"'([^']*)'", r'"\1"', fixed_str)
        
        # 2. 修复Python的True/False为JSON的true/false
        fixed_str = fixed_str.replace('True', 'true')
        fixed_str = fixed_str.replace('False', 'false')
        
        # 3. 修复Python的None为JSON的null
        fixed_str = fixed_str.replace('None', 'null')
        
        # 验证修复后的JSON格式
        try:
            json.loads(fixed_str)
            return fixed_str
        except json.JSONDecodeError as e:
            logger.warning(f"⚠️ 无法自动修复JSON格式: {config_str[:100]}... - 错误: {e}")
            return config_str  # 返回原始字符串，手动处理
    
    def get_problematic_configs(self):
        """获取有问题的配置"""
        try:
            cursor = self.connection.cursor()
            
            cursor.execute("""
                SELECT interface_name, config_json 
                FROM hybrid_interface_config 
                WHERE config_json IS NOT NULL 
                AND config_json != ''
                ORDER BY interface_name
            """)
            
            results = cursor.fetchall()
            problematic_configs = []
            
            for interface_name, config_json in results:
                try:
                    # 尝试解析JSON
                    json.loads(config_json)
                except json.JSONDecodeError:
                    problematic_configs.append((interface_name, config_json))
            
            cursor.close()
            logger.info(f"🔍 发现 {len(problematic_configs)} 个问题配置")
            return problematic_configs
            
        except Exception as e:
            logger.error(f"❌ 获取问题配置失败: {e}")
            return []
    
    def fix_single_config(self, interface_name, old_config):
        """修复单个配置"""
        try:
            cursor = self.connection.cursor()
            
            # 修复配置格式
            fixed_config = self.fix_python_list_syntax(old_config)
            
            if fixed_config != old_config:
                # 更新数据库
                cursor.execute("""
                    UPDATE hybrid_interface_config 
                    SET config_json = %s 
                    WHERE interface_name = %s
                """, (fixed_config, interface_name))
                
                self.connection.commit()
                
                logger.info(f"✅ 修复成功: {interface_name}")
                logger.info(f"   修复前: {old_config[:80]}...")
                logger.info(f"   修复后: {fixed_config[:80]}...")
                
                self.fixed_count += 1
            else:
                logger.info(f"⚠️ 无法自动修复: {interface_name}")
                self.error_count += 1
            
            cursor.close()
            return True
            
        except Exception as e:
            logger.error(f"❌ 修复配置失败 {interface_name}: {e}")
            self.error_count += 1
            return False
    
    def batch_fix_configs(self):
        """批量修复配置"""
        try:
            # 获取问题配置
            problematic_configs = self.get_problematic_configs()
            
            if not problematic_configs:
                logger.info("✅ 所有JSON配置格式都正确")
                return True
            
            logger.info(f"🔧 开始修复 {len(problematic_configs)} 个问题配置")
            
            # 逐个修复
            for interface_name, config_json in problematic_configs:
                self.fix_single_config(interface_name, config_json)
            
            logger.info(f"🎯 修复完成: 成功 {self.fixed_count} 个，失败 {self.error_count} 个")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ 批量修复配置失败: {e}")
            return False
    
    def verify_all_configs(self):
        """验证所有配置的JSON格式"""
        try:
            cursor = self.connection.cursor()
            
            cursor.execute("""
                SELECT interface_name, config_json 
                FROM hybrid_interface_config 
                WHERE config_json IS NOT NULL 
                AND config_json != ''
                ORDER BY interface_name
            """)
            
            results = cursor.fetchall()
            valid_count = 0
            invalid_count = 0
            
            for interface_name, config_json in results:
                try:
                    json.loads(config_json)
                    valid_count += 1
                except json.JSONDecodeError:
                    invalid_count += 1
                    logger.error(f"❌ JSON格式仍有问题: {interface_name}")
            
            logger.info(f"📊 JSON格式验证结果: 有效 {valid_count} 个，无效 {invalid_count} 个")
            
            cursor.close()
            return invalid_count == 0
            
        except Exception as e:
            logger.error(f"❌ 验证配置格式失败: {e}")
            return False
    
    def close_connection(self):
        """关闭数据库连接"""
        if self.connection:
            self.connection.close()
            logger.info("🔒 数据库连接已关闭")

def main():
    """主函数"""
    print("🔧 JSON配置格式修复工具")
    print("=" * 50)
    
    fixer = JSONConfigFixer()
    
    try:
        # 1. 连接数据库
        print("📋 步骤1: 连接数据库")
        if not fixer.connect_database():
            return False
        
        # 2. 检查问题配置
        print("\n🔍 步骤2: 检查问题配置")
        problematic_configs = fixer.get_problematic_configs()
        
        if not problematic_configs:
            logger.info("✅ 所有JSON配置格式都正确，无需修复")
            return True
        
        # 3. 批量修复配置
        print("\n🔧 步骤3: 批量修复配置")
        fixer.batch_fix_configs()
        
        # 4. 验证修复结果
        print("\n📊 步骤4: 验证修复结果")
        success = fixer.verify_all_configs()
        
        if success:
            print("\n✅ JSON配置格式修复完成!")
        else:
            print("\n⚠️ 部分配置仍需要手动修复")
            
        return success
        
    except Exception as e:
        logger.error(f"❌ JSON配置修复异常: {e}")
        return False
    
    finally:
        fixer.close_connection()

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)