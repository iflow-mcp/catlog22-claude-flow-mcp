#!/bin/bash
# Claude Flow MCP测试运行器 - Unix/Linux版本

set -e

echo "========================================"
echo "    Claude Flow MCP 测试套件"
echo "========================================"

# 检查Python
if ! command -v python3 &> /dev/null && ! command -v python &> /dev/null; then
    echo "错误: 未找到Python，请确保Python已安装并在PATH中"
    exit 1
fi

# 使用python3如果可用，否则使用python
if command -v python3 &> /dev/null; then
    PYTHON_CMD="python3"
else
    PYTHON_CMD="python"
fi

# 显示使用方法
show_usage() {
    echo "使用方法:"
    echo "  $0 security      - 运行安全测试 (P0)"
    echo "  $0 unit          - 运行单元测试 (P1)"
    echo "  $0 integration   - 运行集成测试 (P2)"
    echo "  $0 e2e           - 运行端到端测试 (P2)"
    echo "  $0 performance   - 运行性能测试 (P3)"
    echo "  $0 regression    - 运行回归测试 (P3)"
    echo "  $0 quality       - 运行代码质量检查"
    echo "  $0 quick         - 快速测试 (P0+P1)"
    echo "  $0 all           - 运行所有测试"
    echo "  $0 ci            - CI模式 (完整测试)"
    echo ""
}

# 检查参数
if [ $# -eq 0 ]; then
    show_usage
    exit 1
fi

# 创建结果目录
mkdir -p results

# 运行测试
echo "开始运行测试: $1"
echo ""

$PYTHON_CMD run_tests.py --test "$1"

echo ""
echo "测试完成！"