"""
Service Layer测试运行脚本

统一的测试执行入口，支持：
1. 分类测试执行 (单元/集成/性能/端到端)
2. 覆盖率报告生成
3. 测试结果分析和汇总
4. CI/CD集成支持
5. 性能基准对比

Author: Claude-06 (Service Layer Developer)
Created: 2025-08-28
Version: v1.0
"""

import asyncio
import sys
import os
import argparse
import subprocess
import time
import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Any, List, Optional

# 添加Service Layer到Python路径
service_layer_root = Path(__file__).parent.parent
sys.path.insert(0, str(service_layer_root))


class TestRunner:
    """测试运行器"""
    
    def __init__(self):
        self.test_results = {}
        self.coverage_data = {}
        self.performance_metrics = {}
        self.start_time = None
        self.end_time = None
    
    
    def run_unit_tests(self, verbose: bool = True) -> Dict[str, Any]:
        """运行单元测试"""
        print("🧪 执行单元测试...")
        
        cmd = [
            'pytest', 
            'tests/unit/',
            '-v' if verbose else '',
            '--tb=short',
            '--cov=.',
            '--cov-report=term-missing',
            '--cov-report=html:tests/htmlcov/unit',
            '--cov-report=json:tests/coverage_unit.json',
            '--junit-xml=tests/junit_unit.xml',
            '-m', 'unit'
        ]
        
        cmd = [arg for arg in cmd if arg]  # 移除空字符串
        
        result = subprocess.run(cmd, capture_output=True, text=True, cwd=service_layer_root)
        
        self.test_results['unit'] = {
            'exit_code': result.returncode,
            'stdout': result.stdout,
            'stderr': result.stderr,
            'success': result.returncode == 0
        }
        
        return self.test_results['unit']
    
    
    def run_integration_tests(self, verbose: bool = True) -> Dict[str, Any]:
        """运行集成测试"""
        print("🔗 执行集成测试...")
        
        cmd = [
            'pytest',
            'tests/integration/',
            '-v' if verbose else '',
            '--tb=short',
            '--cov=.',
            '--cov-append',
            '--cov-report=html:tests/htmlcov/integration',
            '--cov-report=json:tests/coverage_integration.json',
            '--junit-xml=tests/junit_integration.xml',
            '-m', 'integration'
        ]
        
        cmd = [arg for arg in cmd if arg]
        
        result = subprocess.run(cmd, capture_output=True, text=True, cwd=service_layer_root)
        
        self.test_results['integration'] = {
            'exit_code': result.returncode,
            'stdout': result.stdout,
            'stderr': result.stderr,
            'success': result.returncode == 0
        }
        
        return self.test_results['integration']
    
    
    def run_performance_tests(self, verbose: bool = True) -> Dict[str, Any]:
        """运行性能测试"""
        print("⚡ 执行性能测试...")
        
        cmd = [
            'pytest',
            'tests/performance/',
            '-v' if verbose else '',
            '--tb=short',
            '--benchmark-only',
            '--benchmark-json=tests/benchmark_results.json',
            '--junit-xml=tests/junit_performance.xml',
            '-m', 'performance'
        ]
        
        cmd = [arg for arg in cmd if arg]
        
        result = subprocess.run(cmd, capture_output=True, text=True, cwd=service_layer_root)
        
        self.test_results['performance'] = {
            'exit_code': result.returncode,
            'stdout': result.stdout,
            'stderr': result.stderr,
            'success': result.returncode == 0
        }
        
        return self.test_results['performance']
    
    
    def run_e2e_tests(self, verbose: bool = True) -> Dict[str, Any]:
        """运行端到端测试"""
        print("🎯 执行端到端测试...")
        
        cmd = [
            'pytest',
            'tests/e2e/',
            '-v' if verbose else '',
            '--tb=long',
            '--junit-xml=tests/junit_e2e.xml',
            '-m', 'e2e',
            '--timeout=300'  # 5分钟超时
        ]
        
        cmd = [arg for arg in cmd if arg]
        
        result = subprocess.run(cmd, capture_output=True, text=True, cwd=service_layer_root)
        
        self.test_results['e2e'] = {
            'exit_code': result.returncode,
            'stdout': result.stdout,
            'stderr': result.stderr,
            'success': result.returncode == 0
        }
        
        return self.test_results['e2e']
    
    
    def run_all_tests(self, verbose: bool = True, include_slow: bool = False) -> Dict[str, Any]:
        """运行所有测试"""
        print("🚀 执行完整测试套件...")
        print("=" * 60)
        
        self.start_time = datetime.now()
        
        # 按顺序执行不同类型的测试
        test_types = ['unit', 'integration', 'performance']
        
        if include_slow:
            test_types.append('e2e')
        
        success_count = 0
        total_count = len(test_types)
        
        for test_type in test_types:
            print(f"\n📋 执行{test_type}测试...")
            
            try:
                if test_type == 'unit':
                    result = self.run_unit_tests(verbose)
                elif test_type == 'integration':
                    result = self.run_integration_tests(verbose)
                elif test_type == 'performance':
                    result = self.run_performance_tests(verbose)
                elif test_type == 'e2e':
                    result = self.run_e2e_tests(verbose)
                
                if result['success']:
                    print(f"   ✅ {test_type}测试通过")
                    success_count += 1
                else:
                    print(f"   ❌ {test_type}测试失败")
                    if verbose:
                        print(f"      错误信息: {result['stderr']}")
                
            except Exception as e:
                print(f"   💥 {test_type}测试执行异常: {e}")
                self.test_results[test_type] = {
                    'success': False,
                    'error': str(e)
                }
        
        self.end_time = datetime.now()
        
        # 生成汇总报告
        return self._generate_test_summary(success_count, total_count)
    
    
    def generate_coverage_report(self) -> Dict[str, Any]:
        """生成覆盖率报告"""
        print("\n📊 生成覆盖率报告...")
        
        # 合并覆盖率数据
        cmd = [
            'coverage', 'combine',
            'tests/.coverage*'
        ]
        
        subprocess.run(cmd, cwd=service_layer_root)
        
        # 生成文本报告
        cmd = [
            'coverage', 'report',
            '--format=markdown',
            '--output=tests/coverage_report.md'
        ]
        
        text_result = subprocess.run(cmd, capture_output=True, text=True, cwd=service_layer_root)
        
        # 生成HTML报告
        cmd = [
            'coverage', 'html',
            '--directory=tests/htmlcov',
            '--title=Service Layer Coverage Report'
        ]
        
        html_result = subprocess.run(cmd, capture_output=True, text=True, cwd=service_layer_root)
        
        # 解析覆盖率数据
        coverage_data = self._parse_coverage_data()
        
        self.coverage_data = coverage_data
        
        return coverage_data
    
    
    def _parse_coverage_data(self) -> Dict[str, Any]:
        """解析覆盖率数据"""
        coverage_file = service_layer_root / 'tests' / 'coverage.json'
        
        if coverage_file.exists():
            with open(coverage_file, 'r', encoding='utf-8') as f:
                coverage_json = json.load(f)
            
            # 提取关键指标
            totals = coverage_json.get('totals', {})
            
            return {
                'overall_coverage': totals.get('percent_covered', 0),
                'lines_covered': totals.get('covered_lines', 0),
                'lines_total': totals.get('num_statements', 0),
                'missing_lines': totals.get('missing_lines', 0),
                'files': coverage_json.get('files', {}),
                'generated_at': datetime.now()
            }
        
        return {}
    
    
    def _generate_test_summary(self, success_count: int, total_count: int) -> Dict[str, Any]:
        """生成测试摘要报告"""
        test_duration = self.end_time - self.start_time if self.end_time and self.start_time else timedelta(0)
        
        summary = {
            'test_execution': {
                'start_time': self.start_time,
                'end_time': self.end_time,
                'total_duration': test_duration.total_seconds(),
                'tests_run': total_count,
                'tests_passed': success_count,
                'tests_failed': total_count - success_count,
                'success_rate': success_count / total_count if total_count > 0 else 0
            },
            'test_results': self.test_results,
            'coverage_data': self.coverage_data,
            'performance_metrics': self.performance_metrics
        }
        
        return summary
    
    
    def generate_html_report(self, summary: Dict[str, Any]) -> str:
        """生成HTML测试报告"""
        html_template = f"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Service Layer 测试报告</title>
    <style>
        body {{ font-family: 'Segoe UI', Arial, sans-serif; margin: 20px; background: #f5f5f5; }}
        .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 20px; border-radius: 8px; margin-bottom: 20px; }}
        .summary {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; margin-bottom: 20px; }}
        .card {{ background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
        .success {{ border-left: 4px solid #4CAF50; }}
        .warning {{ border-left: 4px solid #FF9800; }}
        .error {{ border-left: 4px solid #F44336; }}
        .metric {{ font-size: 24px; font-weight: bold; margin-bottom: 5px; }}
        .label {{ color: #666; font-size: 14px; }}
        .progress {{ width: 100%; height: 20px; background: #eee; border-radius: 10px; overflow: hidden; margin: 10px 0; }}
        .progress-bar {{ height: 100%; transition: width 0.3s ease; }}
        .success-bar {{ background: linear-gradient(90deg, #4CAF50 0%, #81C784 100%); }}
        .details {{ margin-top: 20px; }}
        table {{ width: 100%; border-collapse: collapse; background: white; border-radius: 8px; overflow: hidden; }}
        th, td {{ padding: 12px; text-align: left; border-bottom: 1px solid #eee; }}
        th {{ background: #f8f9fa; font-weight: 600; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>🧪 Service Layer 测试报告</h1>
        <p>生成时间: {summary['test_execution']['end_time']}</p>
        <p>测试耗时: {summary['test_execution']['total_duration']:.2f}秒</p>
    </div>
    
    <div class="summary">
        <div class="card {'success' if summary['test_execution']['success_rate'] >= 0.95 else 'warning' if summary['test_execution']['success_rate'] >= 0.8 else 'error'}">
            <div class="metric">{summary['test_execution']['success_rate']:.1%}</div>
            <div class="label">测试通过率</div>
            <div class="progress">
                <div class="progress-bar success-bar" style="width: {summary['test_execution']['success_rate'] * 100}%"></div>
            </div>
        </div>
        
        <div class="card">
            <div class="metric">{summary['test_execution']['tests_passed']}/{summary['test_execution']['tests_run']}</div>
            <div class="label">通过/总计</div>
        </div>
        
        <div class="card {'success' if summary.get('coverage_data', {}).get('overall_coverage', 0) >= 90 else 'warning'}">
            <div class="metric">{summary.get('coverage_data', {}).get('overall_coverage', 0):.1f}%</div>
            <div class="label">代码覆盖率</div>
            <div class="progress">
                <div class="progress-bar success-bar" style="width: {summary.get('coverage_data', {}).get('overall_coverage', 0)}%"></div>
            </div>
        </div>
        
        <div class="card">
            <div class="metric">{summary['test_execution']['total_duration']:.1f}s</div>
            <div class="label">总执行时间</div>
        </div>
    </div>
    
    <div class="details">
        <div class="card">
            <h3>📋 测试分类结果</h3>
            <table>
                <tr>
                    <th>测试类型</th>
                    <th>状态</th>
                    <th>执行时间</th>
                    <th>详情</th>
                </tr>
                {self._generate_test_type_rows(summary)}
            </table>
        </div>
        
        <div class="card">
            <h3>📊 覆盖率详情</h3>
            <p><strong>总覆盖率:</strong> {summary.get('coverage_data', {}).get('overall_coverage', 0):.1f}%</p>
            <p><strong>覆盖行数:</strong> {summary.get('coverage_data', {}).get('lines_covered', 0)}</p>
            <p><strong>总代码行数:</strong> {summary.get('coverage_data', {}).get('lines_total', 0)}</p>
            <p><strong>未覆盖行数:</strong> {summary.get('coverage_data', {}).get('missing_lines', 0)}</p>
            <p><a href="htmlcov/index.html">查看详细覆盖率报告</a></p>
        </div>
    </div>
</body>
</html>
        """
        
        # 写入HTML报告
        report_path = service_layer_root / 'tests' / 'test_report.html'
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(html_template)
        
        return str(report_path)
    
    
    def _generate_test_type_rows(self, summary: Dict[str, Any]) -> str:
        """生成测试类型表格行"""
        rows = []
        
        for test_type, result in summary.get('test_results', {}).items():
            status = "✅ 通过" if result.get('success') else "❌ 失败"
            duration = "N/A"  # 可以从stdout解析获得
            details = result.get('stderr', '')[:100] + '...' if result.get('stderr') else '正常'
            
            rows.append(f"""
                <tr>
                    <td>{test_type}</td>
                    <td>{status}</td>  
                    <td>{duration}</td>
                    <td>{details}</td>
                </tr>
            """)
        
        return ''.join(rows)
    
    
    def run_coverage_analysis(self) -> Dict[str, Any]:
        """运行覆盖率分析"""
        print("📊 分析代码覆盖率...")
        
        # 生成覆盖率报告
        coverage_data = self.generate_coverage_report()
        
        # 分析覆盖率趋势
        analysis = self._analyze_coverage_trends(coverage_data)
        
        return analysis
    
    
    def _analyze_coverage_trends(self, coverage_data: Dict[str, Any]) -> Dict[str, Any]:
        """分析覆盖率趋势"""
        analysis = {
            'overall_status': 'unknown',
            'target_achievement': False,
            'critical_gaps': [],
            'recommendations': []
        }
        
        overall_coverage = coverage_data.get('overall_coverage', 0)
        
        # 评估覆盖率状态
        if overall_coverage >= 90:
            analysis['overall_status'] = 'excellent'
            analysis['target_achievement'] = True
        elif overall_coverage >= 80:
            analysis['overall_status'] = 'good'
            analysis['recommendations'].append('继续提升覆盖率到90%+')
        elif overall_coverage >= 70:
            analysis['overall_status'] = 'fair'
            analysis['recommendations'].append('需要大幅提升测试覆盖率')
        else:
            analysis['overall_status'] = 'poor'
            analysis['critical_gaps'].append('覆盖率严重不足')
        
        # 分析文件级覆盖率
        files = coverage_data.get('files', {})
        
        low_coverage_files = []
        for file_path, file_data in files.items():
            file_coverage = file_data.get('summary', {}).get('percent_covered', 0)
            if file_coverage < 80:  # 低于80%认为是关键缺口
                low_coverage_files.append({
                    'file': file_path,
                    'coverage': file_coverage
                })
        
        if low_coverage_files:
            analysis['critical_gaps'].extend([
                f"{item['file']}: {item['coverage']:.1f}%"
                for item in sorted(low_coverage_files, key=lambda x: x['coverage'])[:5]
            ])
        
        return analysis
    
    
    def generate_performance_benchmark_report(self) -> str:
        """生成性能基准报告"""
        print("⚡ 生成性能基准报告...")
        
        benchmark_file = service_layer_root / 'tests' / 'benchmark_results.json'
        
        if not benchmark_file.exists():
            return "性能基准数据不可用"
        
        with open(benchmark_file, 'r', encoding='utf-8') as f:
            benchmark_data = json.load(f)
        
        # 生成性能报告
        report_lines = [
            "# Service Layer 性能基准报告\n",
            f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n",
            "## 关键性能指标\n"
        ]
        
        if 'benchmarks' in benchmark_data:
            for benchmark in benchmark_data['benchmarks']:
                name = benchmark.get('name', 'Unknown')
                stats = benchmark.get('stats', {})
                
                mean_ms = stats.get('mean', 0) * 1000
                p95_ms = stats.get('q95', 0) * 1000
                
                report_lines.append(f"### {name}\n")
                report_lines.append(f"- 平均执行时间: {mean_ms:.2f}ms\n") 
                report_lines.append(f"- P95执行时间: {p95_ms:.2f}ms\n")
                report_lines.append(f"- 执行次数: {stats.get('rounds', 0)}\n\n")
        
        performance_report = ''.join(report_lines)
        
        # 写入性能报告文件
        performance_file = service_layer_root / 'tests' / 'performance_report.md'
        with open(performance_file, 'w', encoding='utf-8') as f:
            f.write(performance_report)
        
        return str(performance_file)
    
    
    def check_test_environment(self) -> Dict[str, bool]:
        """检查测试环境"""
        print("🔧 检查测试环境...")
        
        checks = {}
        
        # 检查Python版本
        try:
            python_version = sys.version_info
            checks['python_version'] = python_version >= (3, 10)
        except:
            checks['python_version'] = False
        
        # 检查必需的包
        required_packages = ['pytest', 'pytest-asyncio', 'pytest-cov', 'coverage']
        
        for package in required_packages:
            try:
                __import__(package.replace('-', '_'))
                checks[f'package_{package}'] = True
            except ImportError:
                checks[f'package_{package}'] = False
        
        # 检查测试目录结构
        required_dirs = ['tests/unit', 'tests/integration', 'tests/performance', 'tests/e2e']
        
        for test_dir in required_dirs:
            dir_path = service_layer_root / test_dir
            checks[f'dir_{test_dir.replace("/", "_")}'] = dir_path.exists()
        
        # 检查配置文件
        config_files = ['tests/pytest.ini', 'tests/.coveragerc', 'tests/conftest.py']
        
        for config_file in config_files:
            file_path = service_layer_root / config_file
            checks[f'config_{Path(config_file).name}'] = file_path.exists()
        
        return checks


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='Service Layer测试运行器')
    
    parser.add_argument('--type', choices=['unit', 'integration', 'performance', 'e2e', 'all'], 
                       default='all', help='测试类型')
    parser.add_argument('--verbose', '-v', action='store_true', help='详细输出')
    parser.add_argument('--coverage', action='store_true', help='生成覆盖率报告')
    parser.add_argument('--html-report', action='store_true', help='生成HTML报告')
    parser.add_argument('--include-slow', action='store_true', help='包含慢速测试')
    parser.add_argument('--check-env', action='store_true', help='检查测试环境')
    
    args = parser.parse_args()
    
    runner = TestRunner()
    
    # 检查测试环境
    if args.check_env:
        env_check = runner.check_test_environment()
        print("\n🔧 测试环境检查结果:")
        for check_name, status in env_check.items():
            status_icon = "✅" if status else "❌"
            print(f"   {status_icon} {check_name}: {status}")
        
        if not all(env_check.values()):
            print("\n⚠️  测试环境检查发现问题，请修复后重试")
            return 1
    
    # 执行测试
    try:
        if args.type == 'unit':
            result = runner.run_unit_tests(args.verbose)
            success = result['success']
            
        elif args.type == 'integration':
            result = runner.run_integration_tests(args.verbose)
            success = result['success']
            
        elif args.type == 'performance':
            result = runner.run_performance_tests(args.verbose)
            success = result['success']
            
        elif args.type == 'e2e':
            result = runner.run_e2e_tests(args.verbose)
            success = result['success']
            
        elif args.type == 'all':
            summary = runner.run_all_tests(args.verbose, args.include_slow)
            success = summary['test_execution']['success_rate'] >= 0.9
            
            # 生成完整报告
            if args.coverage:
                runner.generate_coverage_report()
            
            if args.html_report:
                html_report_path = runner.generate_html_report(summary)
                print(f"\n📄 HTML报告已生成: {html_report_path}")
            
            # 输出摘要
            print("\n" + "=" * 60)
            print("📊 测试执行摘要:")
            print(f"   - 总测试: {summary['test_execution']['tests_run']}")
            print(f"   - 通过: {summary['test_execution']['tests_passed']}")
            print(f"   - 失败: {summary['test_execution']['tests_failed']}")
            print(f"   - 成功率: {summary['test_execution']['success_rate']:.1%}")
            print(f"   - 执行时间: {summary['test_execution']['total_duration']:.2f}秒")
            
            if runner.coverage_data:
                print(f"   - 代码覆盖率: {runner.coverage_data.get('overall_coverage', 0):.1f}%")
            
            if success:
                print("\n🎉 所有测试通过！Service Layer已准备就绪。")
            else:
                print("\n⚠️  部分测试失败，请检查测试结果详情。")
        
        return 0 if success else 1
        
    except Exception as e:
        print(f"\n💥 测试执行异常: {e}")
        return 1


if __name__ == '__main__':
    exit_code = main()
    sys.exit(exit_code)