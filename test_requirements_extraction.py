#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Requirements Discovery 测试脚本
"""

import sys
sys.path.insert(0, 'requirements_discovery')

def test_basic_functionality():
    """测试基本功能"""
    print("🧪 测试需求发现基本功能...")

    try:
        from requirements_discovery import create_engine, create_storage

        # 测试引擎创建
        engine = create_engine()
        print("✅ 引擎创建成功")

        # 测试存储创建
        storage = create_storage("sqlite:///test_requirements.db")
        print("✅ 存储创建成功")

        print("🎉 所有基本功能测试通过!")
        return True

    except Exception as e:
        print(f"❌ 测试失败: {e}")
        return False

if __name__ == "__main__":
    test_basic_functionality()