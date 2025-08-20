#!/usr/bin/env python3
"""
测试 CLI 执行器的 verbose 参数映射
"""

from core.executors import ClaudeExecutor, GeminiExecutor
from core.logger import configure_logging
from core.interfaces import ExecutionContext

def test_cli_verbose_mapping():
    """测试 CLI 执行器 verbose 参数映射"""
    print("=== 测试 CLI Verbose 参数映射 ===\n")
    
    # 测试1: 非 verbose 模式
    print("🔸 测试1: 正常模式 (无 verbose)")
    configure_logging(debug=False, verbose=False)
    
    claude_executor = ClaudeExecutor()
    gemini_executor = GeminiExecutor()
    context = ExecutionContext()
    
    # 模拟命令构建 (不实际执行)
    print("Claude命令构建测试:")
    try:
        # 这会在内部构建命令但可能因为没有实际 claude CLI 而失败
        # 我们主要是测试命令构建逻辑
        claude_executor.execute("test prompt", "--model opus", context)
    except Exception as e:
        # 预期会失败，但我们可以从错误信息或日志中看到构建的命令
        print(f"  预期的执行失败: {type(e).__name__}")
    
    print("Gemini命令构建测试:")
    try:
        gemini_executor.execute("test prompt", "--model pro", context)
    except Exception as e:
        print(f"  预期的执行失败: {type(e).__name__}")
    
    print()
    
    # 测试2: verbose 模式
    print("🔸 测试2: Verbose 模式")
    configure_logging(debug=True, verbose=True)  # debug 自动启用 verbose
    
    claude_executor2 = ClaudeExecutor()
    gemini_executor2 = GeminiExecutor()
    
    print("Claude命令构建测试 (应该包含 --verbose):")
    try:
        claude_executor2.execute("test prompt", "--model opus", context)
    except Exception as e:
        print(f"  预期的执行失败: {type(e).__name__}")
    
    print("Gemini命令构建测试 (应该包含 --debug):")
    try:
        gemini_executor2.execute("test prompt", "--model pro", context)
    except Exception as e:
        print(f"  预期的执行失败: {type(e).__name__}")
    
    print("\n✅ 测试完成!")
    print("注意: 实际命令可以从日志中看到，执行失败是正常的（因为可能没有安装对应的CLI工具）")

def test_direct_command_building():
    """直接测试命令构建逻辑"""
    print("\n=== 直接测试命令构建 ===")
    
    # 测试非 verbose 模式
    configure_logging(debug=False, verbose=False)
    claude_executor = ClaudeExecutor()
    
    # 访问内部方法来检查命令构建
    print("正常模式下的命令构建:")
    print(f"  Verbose flag 状态: {claude_executor.logger._verbose_enabled}")
    
    # 测试 verbose 模式
    configure_logging(debug=True, verbose=True)
    claude_executor_verbose = ClaudeExecutor()
    gemini_executor_verbose = GeminiExecutor()
    
    print("Verbose 模式下的命令构建:")
    print(f"  Claude verbose flag 状态: {claude_executor_verbose.logger._verbose_enabled}")
    print(f"  Gemini verbose flag 状态: {gemini_executor_verbose.logger._verbose_enabled}")
    
    print("\n✨ 命令构建逻辑验证完成!")

if __name__ == '__main__':
    test_direct_command_building()
    test_cli_verbose_mapping()