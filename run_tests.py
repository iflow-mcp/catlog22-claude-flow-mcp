#!/usr/bin/env python3
"""
Claude Flow MCP测试运行器
提供便捷的测试执行和报告功能
"""

import sys
import argparse
import subprocess
import time
from pathlib import Path
from typing import List, Dict, Any
import json


class TestRunner:
    """测试运行器类"""
    
    def __init__(self):
        self.test_dir = Path(__file__).parent / "tests"
        self.results = {}
        
    def run_command(self, command: List[str], description: str) -> Dict[str, Any]:
        """运行命令并返回结果"""
        print(f"\n{'='*60}")
        print(f"🔄 {description}")
        print(f"{'='*60}")
        
        start_time = time.time()
        
        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=300  # 5分钟超时
            )
            
            end_time = time.time()
            duration = end_time - start_time
            
            success = result.returncode == 0
            
            if success:
                print(f"✅ {description} - 完成 ({duration:.2f}s)")
            else:
                print(f"❌ {description} - 失败 ({duration:.2f}s)")
                print("错误输出:")
                print(result.stderr)
            
            return {
                "success": success,
                "duration": duration,
                "returncode": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "command": " ".join(command)
            }
            
        except subprocess.TimeoutExpired:
            print(f"⏰ {description} - 超时")
            return {
                "success": False,
                "duration": 300,
                "returncode": -1,
                "stdout": "",
                "stderr": "Test timed out",
                "command": " ".join(command)
            }
        except Exception as e:
            print(f"💥 {description} - 异常: {e}")
            return {
                "success": False,
                "duration": 0,
                "returncode": -1,
                "stdout": "",
                "stderr": str(e),
                "command": " ".join(command)
            }

    def run_security_tests(self) -> Dict[str, Any]:
        """运行P0安全测试"""
        command = [
            "python", "-m", "pytest", 
            "tests/test_mcp_security.py",
            "-v", "--tb=short", "-m", "security",
            "--junit-xml=results/security-results.xml"
        ]
        return self.run_command(command, "P0 安全测试")

    def run_unit_tests(self) -> Dict[str, Any]:
        """运行P1单元测试"""
        command = [
            "python", "-m", "pytest",
            "tests/test_mcp_unit.py", 
            "-v", "--tb=short", "-m", "unit",
            "--cov=mcp_server", "--cov=claude_toolkit", "--cov=core",
            "--cov-report=html:htmlcov",
            "--cov-report=term-missing",
            "--junit-xml=results/unit-results.xml"
        ]
        return self.run_command(command, "P1 单元测试")

    def run_integration_tests(self) -> Dict[str, Any]:
        """运行P2集成测试"""
        command = [
            "python", "-m", "pytest",
            "tests/test_mcp_integration.py",
            "-v", "--tb=short", "-m", "integration",
            "--junit-xml=results/integration-results.xml"
        ]
        return self.run_command(command, "P2 集成测试")

    def run_e2e_tests(self) -> Dict[str, Any]:
        """运行P2端到端测试"""
        command = [
            "python", "-m", "pytest",
            "tests/test_mcp_e2e.py",
            "-v", "--tb=short", "-m", "e2e",
            "--junit-xml=results/e2e-results.xml"
        ]
        return self.run_command(command, "P2 端到端测试")

    def run_performance_tests(self) -> Dict[str, Any]:
        """运行P3性能测试"""
        command = [
            "python", "-m", "pytest",
            "tests/test_mcp_performance.py",
            "-v", "--tb=short", "-m", "performance",
            "--junit-xml=results/performance-results.xml"
        ]
        return self.run_command(command, "P3 性能测试")

    def run_regression_tests(self) -> Dict[str, Any]:
        """运行P3回归测试"""
        command = [
            "python", "-m", "pytest",
            "tests/test_mcp_regression.py",
            "-v", "--tb=short", "-m", "regression",
            "--junit-xml=results/regression-results.xml"
        ]
        return self.run_command(command, "P3 回归测试")

    def run_all_tests(self) -> Dict[str, Any]:
        """运行所有测试"""
        command = [
            "python", "-m", "pytest",
            "tests/",
            "-v", "--tb=short",
            "--cov=mcp_server", "--cov=claude_toolkit", "--cov=core",
            "--cov-report=html:htmlcov",
            "--cov-report=term-missing",
            "--junit-xml=results/all-results.xml"
        ]
        return self.run_command(command, "所有测试")

    def run_code_quality_checks(self) -> Dict[str, Any]:
        """运行代码质量检查"""
        checks = {}
        
        # Black代码格式检查
        command = ["python", "-m", "black", "--check", "--diff", 
                  "mcp_server.py", "claude_toolkit.py", "core/", "tests/"]
        checks["black"] = self.run_command(command, "代码格式检查 (Black)")
        
        # Flake8代码规范检查
        command = ["python", "-m", "flake8", 
                  "mcp_server.py", "claude_toolkit.py", "core/", "tests/",
                  "--max-line-length=100", "--ignore=E203,W503"]
        checks["flake8"] = self.run_command(command, "代码规范检查 (Flake8)")
        
        # MyPy类型检查
        command = ["python", "-m", "mypy", 
                  "mcp_server.py", "claude_toolkit.py", "core/",
                  "--ignore-missing-imports"]
        checks["mypy"] = self.run_command(command, "类型检查 (MyPy)")
        
        # Bandit安全检查
        command = ["python", "-m", "bandit", "-r", 
                  "mcp_server.py", "claude_toolkit.py", "core/",
                  "-f", "json", "-o", "results/bandit-results.json"]
        checks["bandit"] = self.run_command(command, "安全检查 (Bandit)")
        
        # 计算总体成功率
        successful_checks = sum(1 for result in checks.values() if result["success"])
        total_checks = len(checks)
        
        return {
            "success": successful_checks == total_checks,
            "checks": checks,
            "summary": f"{successful_checks}/{total_checks} 检查通过"
        }

    def generate_report(self):
        """生成测试报告"""
        print(f"\n{'='*60}")
        print("📊 测试报告摘要")
        print(f"{'='*60}")
        
        total_tests = len(self.results)
        successful_tests = sum(1 for result in self.results.values() 
                             if isinstance(result, dict) and result.get("success", False))
        
        print(f"总测试套件: {total_tests}")
        print(f"成功: {successful_tests}")
        print(f"失败: {total_tests - successful_tests}")
        print(f"成功率: {(successful_tests/total_tests*100):.1f}%")
        
        print(f"\n{'='*60}")
        print("详细结果:")
        print(f"{'='*60}")
        
        for test_name, result in self.results.items():
            if isinstance(result, dict):
                status = "✅" if result.get("success", False) else "❌"
                duration = result.get("duration", 0)
                print(f"{status} {test_name}: {duration:.2f}s")
                
                if not result.get("success", False) and result.get("stderr"):
                    print(f"   错误: {result['stderr'][:100]}...")
            else:
                print(f"❓ {test_name}: 结果格式异常")
        
        # 保存结果到JSON文件
        results_file = Path("results") / "test_summary.json"
        results_file.parent.mkdir(exist_ok=True)
        
        summary = {
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "total_tests": total_tests,
            "successful_tests": successful_tests,
            "failed_tests": total_tests - successful_tests,
            "success_rate": successful_tests/total_tests*100 if total_tests > 0 else 0,
            "results": self.results
        }
        
        with open(results_file, 'w', encoding='utf-8') as f:
            json.dump(summary, f, indent=2, ensure_ascii=False)
        
        print(f"\n📄 详细报告已保存到: {results_file}")
        
        return successful_tests == total_tests

    def setup_environment(self):
        """设置测试环境"""
        # 创建结果目录
        results_dir = Path("results")
        results_dir.mkdir(exist_ok=True)
        
        # 检查依赖
        print("🔧 检查测试环境...")
        
        required_packages = ["pytest", "pytest-cov", "pytest-asyncio"]
        missing_packages = []
        
        for package in required_packages:
            try:
                __import__(package.replace("-", "_"))
            except ImportError:
                missing_packages.append(package)
        
        if missing_packages:
            print(f"❌ 缺少依赖包: {', '.join(missing_packages)}")
            print("请运行: pip install -r requirements-test.txt")
            return False
        
        print("✅ 测试环境就绪")
        return True


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="Claude Flow MCP 测试运行器")
    parser.add_argument("--test", choices=[
        "security", "unit", "integration", "e2e", "performance", "regression", "all", "quality"
    ], help="指定要运行的测试类型")
    parser.add_argument("--quick", action="store_true", help="快速测试 (只运行P0和P1)")
    parser.add_argument("--ci", action="store_true", help="CI模式 (所有测试)")
    parser.add_argument("--report-only", action="store_true", help="只生成报告，不运行测试")
    
    args = parser.parse_args()
    
    runner = TestRunner()
    
    if not args.report_only:
        # 设置环境
        if not runner.setup_environment():
            sys.exit(1)
        
        print("🚀 开始运行Claude Flow MCP测试套件")
        print(f"时间: {time.strftime('%Y-%m-%d %H:%M:%S')}")
        
        # 根据参数运行测试
        if args.test == "security" or args.ci or args.quick:
            runner.results["security"] = runner.run_security_tests()
        
        if args.test == "unit" or args.ci or args.quick:
            runner.results["unit"] = runner.run_unit_tests()
        
        if args.test == "integration" or args.ci:
            runner.results["integration"] = runner.run_integration_tests()
        
        if args.test == "e2e" or args.ci:
            runner.results["e2e"] = runner.run_e2e_tests()
        
        if args.test == "performance" or args.ci:
            runner.results["performance"] = runner.run_performance_tests()
        
        if args.test == "regression" or args.ci:
            runner.results["regression"] = runner.run_regression_tests()
        
        if args.test == "all":
            runner.results["all"] = runner.run_all_tests()
        
        if args.test == "quality" or args.ci:
            runner.results["quality"] = runner.run_code_quality_checks()
    
    # 生成报告
    success = runner.generate_report()
    
    if success:
        print("\n🎉 所有测试通过！")
        sys.exit(0)
    else:
        print("\n💥 部分测试失败！")
        sys.exit(1)


if __name__ == "__main__":
    main()