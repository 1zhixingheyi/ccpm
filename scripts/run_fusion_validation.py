"""
融合系统验证运行脚本

用于运行完整的融合系统验证测试套件
生成详细的验证报告和建议
"""

import asyncio
import sys
import os
import json
from datetime import datetime
from pathlib import Path

# 添加项目路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

try:
    from L_SERVICE.tests.test_fusion_validation_suite import FusionValidationSuite
except ImportError as e:
    print(f"❌ 导入错误: {e}")
    print("请确保在项目根目录运行此脚本")
    sys.exit(1)


def print_banner():
    """打印横幅"""
    banner = """
    ╔══════════════════════════════════════════════════════════════╗
    ║                                                              ║
    ║             🚀 融合系统完整验证工具 v1.0                    ║
    ║                                                              ║
    ║    原项目 + 新项目五层架构融合效果全面验证                   ║
    ║                                                              ║
    ╚══════════════════════════════════════════════════════════════╝
    """
    print(banner)


def print_system_info():
    """打印系统信息"""
    print("🔧 系统环境信息:")
    print(f"  Python版本: {sys.version}")
    print(f"  项目路径: {project_root}")
    print(f"  验证时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()


async def main():
    """主函数"""
    print_banner()
    print_system_info()
    
    # 创建验证套件
    validation_suite = FusionValidationSuite()
    
    try:
        print("🚀 开始初始化融合系统验证环境...")
        await validation_suite.initialize()
        print("✅ 初始化完成\n")
        
        print("🔍 开始执行完整验证测试...")
        report = await validation_suite.run_complete_validation()
        
        # 保存详细报告
        report_time = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_filename = f"fusion_validation_report_{report_time}.json"
        report_path = project_root / "reports" / report_filename
        
        # 创建报告目录
        report_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 保存JSON报告
        with open(report_path, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        
        # 生成简化的文本报告
        text_report_path = report_path.with_suffix('.txt')
        generate_text_report(report, text_report_path)
        
        print(f"\n📊 详细报告已保存:")
        print(f"  JSON报告: {report_path}")
        print(f"  文本报告: {text_report_path}")
        
        # 打印最终结论
        print(f"\n{report.get('fusion_validation_conclusion', '验证完成')}")
        
        # 返回成功代码
        total_score = report.get('validation_summary', {}).get('total_score', 0)
        return 0 if total_score >= 70 else 1
        
    except Exception as e:
        print(f"❌ 验证过程发生严重错误: {e}")
        import traceback
        traceback.print_exc()
        return 2


def generate_text_report(report: dict, output_path: Path):
    """生成文本格式的报告"""
    with open(output_path, "w", encoding="utf-8") as f:
        f.write("融合系统验证报告\n")
        f.write("=" * 50 + "\n")
        f.write(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        
        # 总体摘要
        summary = report.get('validation_summary', {})
        f.write("📊 验证摘要\n")
        f.write("-" * 20 + "\n")
        f.write(f"总体得分: {summary.get('total_score', 0)}/100\n")
        f.write(f"成功率: {summary.get('success_rate', 0):.1%}\n")
        f.write(f"测试项目数: {summary.get('total_tests', 0)}\n")
        f.write(f"成功项目数: {summary.get('successful_tests', 0)}\n")
        f.write(f"验证耗时: {summary.get('total_time_seconds', 0):.1f}秒\n\n")
        
        # 得分分布
        distribution = report.get('score_distribution', {})
        f.write("🎯 得分分布\n")
        f.write("-" * 20 + "\n")
        for level, count in distribution.items():
            f.write(f"{level}: {count}项\n")
        f.write("\n")
        
        # 详细结果
        f.write("📋 详细测试结果\n")
        f.write("-" * 20 + "\n")
        detailed = report.get('detailed_results', {})
        for test_name, result in detailed.items():
            status = "✅ 通过" if result.get('success') else "❌ 失败"
            f.write(f"{test_name}: {result.get('score', 0):.1f}分 {status}\n")
        f.write("\n")
        
        # 建议
        recommendations = report.get('recommendations', [])
        if recommendations:
            f.write("💡 改进建议\n")
            f.write("-" * 20 + "\n")
            for i, rec in enumerate(recommendations, 1):
                f.write(f"{i}. {rec}\n")
            f.write("\n")
        
        # 结论
        conclusion = report.get('fusion_validation_conclusion', '')
        f.write("🎯 融合验证结论\n")
        f.write("-" * 20 + "\n")
        f.write(f"{conclusion}\n")


def run_quick_validation():
    """快速验证模式（仅运行核心测试）"""
    print("⚡ 快速验证模式（核心测试）")
    # 这里可以实现快速验证逻辑
    pass


def run_detailed_validation():
    """详细验证模式（完整测试套件）"""
    return asyncio.run(main())


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="融合系统验证工具")
    parser.add_argument(
        "--mode", 
        choices=["quick", "full"], 
        default="full",
        help="验证模式：quick（快速）或 full（完整）"
    )
    parser.add_argument(
        "--output-dir",
        default="./reports",
        help="报告输出目录"
    )
    
    args = parser.parse_args()
    
    if args.mode == "quick":
        print("⚡ 快速验证模式暂未实现，使用完整验证...")
    
    # 运行验证
    exit_code = run_detailed_validation()
    sys.exit(exit_code)