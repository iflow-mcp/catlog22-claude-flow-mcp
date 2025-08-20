#!/usr/bin/env python3
"""
验证 CLI 执行器的 verbose 参数映射
"""

from core.executors import ClaudeExecutor, GeminiExecutor, SystemExecutor
from core.logger import configure_logging

def demonstrate_verbose_mapping():
    """演示不同执行器的 verbose 参数映射"""
    print("=== CLI Verbose 参数映射演示 ===\n")
    
    test_cases = [
        ("正常模式", False, False),
        ("Verbose 模式", False, True), 
        ("Debug 模式", True, False),  # debug 自动启用 verbose
    ]
    
    for mode_name, debug, verbose in test_cases:
        print(f"🔸 {mode_name}:")
        configure_logging(debug=debug, verbose=verbose)
        
        # 创建执行器实例
        claude_exec = ClaudeExecutor()
        gemini_exec = GeminiExecutor()
        system_exec = SystemExecutor()
        
        print(f"  Logger verbose 状态: {claude_exec.logger._verbose_enabled}")
        
        # 模拟命令构建
        test_prompt = "Analyze this code"
        test_params = "--model opus"
        
        # 显示预期的命令格式
        claude_verbose_flag = " --verbose" if claude_exec.logger._verbose_enabled else ""
        gemini_verbose_flag = " --debug" if gemini_exec.logger._verbose_enabled else ""
        
        expected_claude_cmd = f'claude -p "{test_prompt}"{claude_verbose_flag} {test_params}'
        expected_gemini_cmd = f'gemini -p "{test_prompt}"{gemini_verbose_flag} {test_params}'
        expected_system_cmd = f'{test_prompt} {test_params}'  # 系统命令不变
        
        print(f"  Claude 命令: {expected_claude_cmd}")
        print(f"  Gemini 命令: {expected_gemini_cmd}")
        print(f"  System 命令: {expected_system_cmd}")
        print()
    
    print("📋 映射规则总结:")
    print("  • Claude CLI: --verbose 参数 → --verbose")
    print("  • Gemini CLI: --verbose 参数 → --debug")
    print("  • System 命令: 不添加额外参数")
    print("  • Debug 模式自动启用 Verbose")
    
    print("\n✅ 演示完成!")

if __name__ == '__main__':
    demonstrate_verbose_mapping()