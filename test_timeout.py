#!/usr/bin/env python3
"""
超时功能测试
"""

import time
import json
from core.timeout_manager import get_timeout_manager
from core.steps import ToolkitStep
from core.interfaces import ExecutionContext

class MockToolkit:
    """测试用的模拟工具包"""
    
    def __init__(self):
        self.methods = {
            'quick_method': self.quick_method,
            'slow_method': self.slow_method,
            'very_slow_method': self.very_slow_method
        }
    
    def quick_method(self, param=None):
        """快速方法 - 1秒内完成"""
        time.sleep(0.1)
        return {'status': 'quick_completed', 'param': param}
    
    def slow_method(self, param=None):
        """较慢方法 - 10秒内完成"""
        time.sleep(2)
        return {'status': 'slow_completed', 'param': param}
    
    def very_slow_method(self, param=None):
        """很慢方法 - 超过30秒（用于测试超时）"""
        time.sleep(40)  # 超过默认的30秒超时
        return {'status': 'very_slow_completed', 'param': param}

def test_timeout_manager():
    """测试超时管理器"""
    print("=== 测试超时管理器 ===")
    
    timeout_manager = get_timeout_manager()
    
    # 测试各种超时获取
    print(f"CLI commands timeout: {timeout_manager.get_cli_timeout()}s")
    print(f"Regular commands timeout: {timeout_manager.get_regular_timeout()}s")
    print(f"Toolkit methods timeout: {timeout_manager.get_toolkit_timeout()}s")
    print(f"API calls timeout: {timeout_manager.get_api_timeout()}s")
    print(f"File operations timeout: {timeout_manager.get_file_operation_timeout()}s")
    
    # 测试智能超时判断
    print(f"Claude command timeout: {timeout_manager.determine_timeout_by_command('claude -p \"test\"')}s")
    print(f"System ls timeout: {timeout_manager.determine_timeout_by_command('ls -la')}s")
    print(f"Copy file timeout: {timeout_manager.determine_timeout_by_command('cp file1 file2')}s")
    
    print()

def test_toolkit_timeout():
    """测试工具包方法超时"""
    print("=== 测试工具包方法超时 ===")
    
    toolkit = MockToolkit()
    context = ExecutionContext()
    
    # 测试快速方法 - 应该成功
    print("测试快速方法...")
    step = ToolkitStep("test_quick", "quick_method", "test_param", toolkit)
    try:
        start_time = time.time()
        result = step.execute(context)
        duration = time.time() - start_time
        print(f"✅ 快速方法成功: {result.status.value}, 耗时: {duration:.2f}s")
    except Exception as e:
        print(f"❌ 快速方法失败: {e}")
    
    # 测试较慢方法 - 应该成功（在30秒内）
    print("\n测试较慢方法...")
    step = ToolkitStep("test_slow", "slow_method", "test_param", toolkit)
    try:
        start_time = time.time()
        result = step.execute(context)
        duration = time.time() - start_time
        print(f"✅ 较慢方法成功: {result.status.value}, 耗时: {duration:.2f}s")
    except Exception as e:
        print(f"❌ 较慢方法失败: {e}")
    
    # 测试很慢方法 - 应该超时
    print("\n测试超时方法...")
    step = ToolkitStep("test_timeout", "very_slow_method", "test_param", toolkit)
    try:
        start_time = time.time()
        result = step.execute(context)
        duration = time.time() - start_time
        print(f"❓ 超时方法意外成功: {result.status.value}, 耗时: {duration:.2f}s")
    except Exception as e:
        duration = time.time() - start_time
        print(f"✅ 超时方法按预期失败: {type(e).__name__}: {str(e)[:100]}, 耗时: {duration:.2f}s")
    
    print()

def main():
    """主测试函数"""
    print("Claude Flow v2.1.0 - 超时功能测试")
    print("=" * 50)
    
    test_timeout_manager()
    test_toolkit_timeout()
    
    print("测试完成!")

if __name__ == '__main__':
    main()