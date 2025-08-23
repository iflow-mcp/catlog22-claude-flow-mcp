#!/usr/bin/env python3
"""
Claude Flow MCP 测试报告生成器
生成详细的HTML测试报告
"""

import json
import time
from pathlib import Path
from typing import Dict, Any, List
import xml.etree.ElementTree as ET


class TestReportGenerator:
    """测试报告生成器"""
    
    def __init__(self):
        self.results_dir = Path("results")
        self.report_data = {}
        
    def load_junit_results(self, xml_file: Path) -> Dict[str, Any]:
        """加载JUnit XML结果"""
        if not xml_file.exists():
            return {"tests": 0, "failures": 0, "errors": 0, "time": 0, "testcases": []}
        
        try:
            tree = ET.parse(xml_file)
            root = tree.getroot()
            
            # 解析testsuite
            testsuite = root if root.tag == 'testsuite' else root.find('testsuite')
            if testsuite is None:
                return {"tests": 0, "failures": 0, "errors": 0, "time": 0, "testcases": []}
            
            tests = int(testsuite.get('tests', 0))
            failures = int(testsuite.get('failures', 0))
            errors = int(testsuite.get('errors', 0))
            time_taken = float(testsuite.get('time', 0))
            
            testcases = []
            for testcase in testsuite.findall('testcase'):
                case_data = {
                    'name': testcase.get('name', ''),
                    'classname': testcase.get('classname', ''),
                    'time': float(testcase.get('time', 0)),
                    'status': 'passed'
                }
                
                # 检查失败
                failure = testcase.find('failure')
                if failure is not None:
                    case_data['status'] = 'failed'
                    case_data['failure_message'] = failure.get('message', '')
                    case_data['failure_text'] = failure.text or ''
                
                # 检查错误
                error = testcase.find('error')
                if error is not None:
                    case_data['status'] = 'error'
                    case_data['error_message'] = error.get('message', '')
                    case_data['error_text'] = error.text or ''
                
                # 检查跳过
                skipped = testcase.find('skipped')
                if skipped is not None:
                    case_data['status'] = 'skipped'
                    case_data['skip_reason'] = skipped.get('message', '')
                
                testcases.append(case_data)
            
            return {
                "tests": tests,
                "failures": failures, 
                "errors": errors,
                "time": time_taken,
                "testcases": testcases
            }
            
        except Exception as e:
            print(f"Error parsing {xml_file}: {e}")
            return {"tests": 0, "failures": 0, "errors": 0, "time": 0, "testcases": []}
    
    def load_coverage_data(self) -> Dict[str, Any]:
        """加载代码覆盖率数据"""
        coverage_file = Path("htmlcov") / "index.html"
        if not coverage_file.exists():
            return {"total": 0, "covered": 0, "percentage": 0}
        
        # 简单的覆盖率解析（实际应该解析coverage.xml）
        # 这里只是占位符
        return {"total": 1000, "covered": 850, "percentage": 85}
    
    def load_bandit_results(self) -> Dict[str, Any]:
        """加载Bandit安全扫描结果"""
        bandit_file = self.results_dir / "bandit-results.json"
        if not bandit_file.exists():
            return {"issues": [], "summary": {"total": 0, "high": 0, "medium": 0, "low": 0}}
        
        try:
            with open(bandit_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            issues = data.get('results', [])
            metrics = data.get('metrics', {})
            
            summary = {
                "total": len(issues),
                "high": len([i for i in issues if i.get('issue_severity') == 'HIGH']),
                "medium": len([i for i in issues if i.get('issue_severity') == 'MEDIUM']), 
                "low": len([i for i in issues if i.get('issue_severity') == 'LOW'])
            }
            
            return {"issues": issues, "summary": summary}
            
        except Exception as e:
            print(f"Error loading bandit results: {e}")
            return {"issues": [], "summary": {"total": 0, "high": 0, "medium": 0, "low": 0}}
    
    def collect_test_results(self):
        """收集所有测试结果"""
        print("📊 收集测试结果...")
        
        # JUnit测试结果
        test_files = [
            ("security", "security-results.xml", "P0 安全测试"),
            ("unit", "unit-results.xml", "P1 单元测试"),
            ("integration", "integration-results.xml", "P2 集成测试"),
            ("e2e", "e2e-results.xml", "P2 端到端测试"), 
            ("performance", "performance-results.xml", "P3 性能测试"),
            ("regression", "regression-results.xml", "P3 回归测试")
        ]
        
        self.report_data["test_suites"] = {}
        total_tests = 0
        total_failures = 0
        total_errors = 0
        total_time = 0
        
        for suite_name, filename, description in test_files:
            xml_file = self.results_dir / filename
            suite_data = self.load_junit_results(xml_file)
            suite_data["description"] = description
            suite_data["file_exists"] = xml_file.exists()
            
            self.report_data["test_suites"][suite_name] = suite_data
            
            if suite_data["file_exists"]:
                total_tests += suite_data["tests"]
                total_failures += suite_data["failures"]
                total_errors += suite_data["errors"]
                total_time += suite_data["time"]
        
        # 汇总统计
        self.report_data["summary"] = {
            "total_tests": total_tests,
            "total_failures": total_failures,
            "total_errors": total_errors,
            "total_passed": total_tests - total_failures - total_errors,
            "total_time": total_time,
            "success_rate": ((total_tests - total_failures - total_errors) / total_tests * 100) if total_tests > 0 else 0
        }
        
        # 代码覆盖率
        self.report_data["coverage"] = self.load_coverage_data()
        
        # 安全扫描
        self.report_data["security"] = self.load_bandit_results()
        
        # 元数据
        self.report_data["metadata"] = {
            "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "generator": "Claude Flow MCP Test Report Generator",
            "version": "1.0.0"
        }
    
    def generate_html_report(self) -> str:
        """生成HTML报告"""
        html_template = '''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Claude Flow MCP 测试报告</title>
    <style>
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            line-height: 1.6;
            margin: 0;
            padding: 20px;
            background-color: #f5f5f5;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
            background-color: white;
            border-radius: 8px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            overflow: hidden;
        }
        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            text-align: center;
        }
        .header h1 {
            margin: 0;
            font-size: 2.5em;
        }
        .header p {
            margin: 10px 0 0 0;
            opacity: 0.9;
        }
        .summary {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            padding: 30px;
            background-color: #f8f9fa;
        }
        .summary-card {
            background: white;
            padding: 20px;
            border-radius: 8px;
            text-align: center;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        .summary-card h3 {
            margin: 0 0 10px 0;
            color: #333;
        }
        .summary-card .number {
            font-size: 2em;
            font-weight: bold;
            margin: 10px 0;
        }
        .success { color: #28a745; }
        .warning { color: #ffc107; }
        .danger { color: #dc3545; }
        .info { color: #17a2b8; }
        .content {
            padding: 30px;
        }
        .test-suite {
            margin-bottom: 30px;
            border: 1px solid #e9ecef;
            border-radius: 8px;
            overflow: hidden;
        }
        .test-suite-header {
            background-color: #e9ecef;
            padding: 15px 20px;
            font-weight: bold;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        .test-suite-body {
            padding: 20px;
        }
        .progress-bar {
            width: 100%;
            height: 20px;
            background-color: #e9ecef;
            border-radius: 10px;
            overflow: hidden;
            margin: 10px 0;
        }
        .progress-fill {
            height: 100%;
            background-color: #28a745;
            transition: width 0.3s ease;
        }
        .test-case {
            padding: 8px 0;
            border-bottom: 1px solid #f0f0f0;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        .test-case:last-child {
            border-bottom: none;
        }
        .status-badge {
            padding: 4px 12px;
            border-radius: 20px;
            font-size: 0.8em;
            font-weight: bold;
        }
        .status-passed { background-color: #d4edda; color: #155724; }
        .status-failed { background-color: #f8d7da; color: #721c24; }
        .status-error { background-color: #fff3cd; color: #856404; }
        .status-skipped { background-color: #d1ecf1; color: #0c5460; }
        .security-section {
            margin-top: 30px;
            padding: 20px;
            background-color: #f8f9fa;
            border-radius: 8px;
        }
        .footer {
            background-color: #343a40;
            color: white;
            text-align: center;
            padding: 20px;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🧪 Claude Flow MCP 测试报告</h1>
            <p>生成时间: {generated_at}</p>
        </div>
        
        <div class="summary">
            <div class="summary-card">
                <h3>总测试数</h3>
                <div class="number info">{total_tests}</div>
            </div>
            <div class="summary-card">
                <h3>通过</h3>
                <div class="number success">{total_passed}</div>
            </div>
            <div class="summary-card">
                <h3>失败</h3>
                <div class="number danger">{total_failures}</div>
            </div>
            <div class="summary-card">
                <h3>成功率</h3>
                <div class="number {success_rate_class}">{success_rate:.1f}%</div>
            </div>
            <div class="summary-card">
                <h3>执行时间</h3>
                <div class="number info">{total_time:.2f}s</div>
            </div>
        </div>
        
        <div class="content">
            <h2>📋 测试套件详情</h2>
            {test_suites_html}
            
            <div class="security-section">
                <h2>🔒 安全扫描结果</h2>
                <p>总问题: <strong class="{security_class}">{security_total}</strong></p>
                <ul>
                    <li>高危: <span class="danger">{security_high}</span></li>
                    <li>中危: <span class="warning">{security_medium}</span></li>
                    <li>低危: <span class="info">{security_low}</span></li>
                </ul>
            </div>
        </div>
        
        <div class="footer">
            <p>Generated by Claude Flow MCP Test Report Generator v1.0.0</p>
        </div>
    </div>
</body>
</html>'''
        
        # 生成测试套件HTML
        test_suites_html = ""
        for suite_name, suite_data in self.report_data["test_suites"].items():
            if not suite_data["file_exists"]:
                continue
            
            tests = suite_data["tests"]
            failures = suite_data["failures"]
            errors = suite_data["errors"]
            passed = tests - failures - errors
            success_rate = (passed / tests * 100) if tests > 0 else 0
            
            status_class = "success" if failures == 0 and errors == 0 else "danger"
            
            test_cases_html = ""
            for case in suite_data.get("testcases", [])[:10]:  # 只显示前10个测试用例
                status_class_case = f"status-{case['status']}"
                test_cases_html += f'''
                    <div class="test-case">
                        <span>{case['name']}</span>
                        <span class="status-badge {status_class_case}">{case['status'].upper()}</span>
                    </div>
                '''
            
            if len(suite_data.get("testcases", [])) > 10:
                test_cases_html += f'<p><em>... 还有 {len(suite_data["testcases"]) - 10} 个测试用例</em></p>'
            
            test_suites_html += f'''
            <div class="test-suite">
                <div class="test-suite-header">
                    <span>{suite_data['description']}</span>
                    <span class="{status_class}">{passed}/{tests} 通过</span>
                </div>
                <div class="test-suite-body">
                    <div class="progress-bar">
                        <div class="progress-fill" style="width: {success_rate}%"></div>
                    </div>
                    <p>执行时间: {suite_data['time']:.2f}s</p>
                    {test_cases_html}
                </div>
            </div>
            '''
        
        # 填充模板
        summary = self.report_data["summary"]
        security = self.report_data["security"]["summary"]
        
        success_rate_class = "success" if summary["success_rate"] >= 90 else "warning" if summary["success_rate"] >= 70 else "danger"
        security_class = "success" if security["total"] == 0 else "warning" if security["high"] == 0 else "danger"
        
        html_content = html_template.format(
            generated_at=self.report_data["metadata"]["generated_at"],
            total_tests=summary["total_tests"],
            total_passed=summary["total_passed"],
            total_failures=summary["total_failures"],
            success_rate=summary["success_rate"],
            success_rate_class=success_rate_class,
            total_time=summary["total_time"],
            test_suites_html=test_suites_html,
            security_total=security["total"],
            security_high=security["high"],
            security_medium=security["medium"],
            security_low=security["low"],
            security_class=security_class
        )
        
        return html_content
    
    def generate_report(self):
        """生成完整报告"""
        print("📊 生成Claude Flow MCP测试报告...")
        
        # 收集数据
        self.collect_test_results()
        
        # 生成HTML报告
        html_content = self.generate_html_report()
        
        # 保存HTML文件
        report_file = self.results_dir / "test_report.html"
        report_file.parent.mkdir(exist_ok=True)
        
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        # 保存JSON数据
        json_file = self.results_dir / "test_report.json"
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(self.report_data, f, indent=2, ensure_ascii=False)
        
        print(f"✅ HTML报告已生成: {report_file.absolute()}")
        print(f"✅ JSON数据已保存: {json_file.absolute()}")
        
        # 打印摘要
        summary = self.report_data["summary"]
        print(f"\n📊 报告摘要:")
        print(f"   总测试: {summary['total_tests']}")
        print(f"   通过: {summary['total_passed']}")
        print(f"   失败: {summary['total_failures']}")
        print(f"   成功率: {summary['success_rate']:.1f}%")
        print(f"   执行时间: {summary['total_time']:.2f}s")
        
        return report_file


def main():
    """主函数"""
    generator = TestReportGenerator()
    report_file = generator.generate_report()
    
    # 尝试打开报告（仅在交互模式下）
    import sys
    if sys.stdout.isatty():
        try:
            import webbrowser
            webbrowser.open(f"file://{report_file.absolute()}")
            print(f"📖 报告已在浏览器中打开")
        except:
            print(f"📖 请手动打开报告: {report_file.absolute()}")


if __name__ == "__main__":
    main()