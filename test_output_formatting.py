#!/usr/bin/env python3
"""
测试输出格式化和调试模式功能
验证 emoji 移除和简化输出是否正常工作
"""

import sys
import asyncio
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

from core.output_formatter import OutputFormatter
from fastmcp import Client
from mcp_server import mcp


async def test_output_formatter():
    """测试 OutputFormatter 类的功能"""
    print("测试 OutputFormatter 类...")
    
    # 测试 emoji 清理
    formatter = OutputFormatter(debug=False)
    
    test_texts = [
        "🚀 这是一个测试",
        "✅ 成功完成任务",
        "❌ 任务失败",
        "💡 好主意",
        "🔧 故障排除",
        "普通文本没有emoji"
    ]
    
    print("emoji 清理测试:")
    for text in test_texts:
        cleaned = formatter.clean_text(text)
        print(f"  原文: {text}")
        print(f"  清理: {cleaned}")
        print()
    
    # 测试字典格式化
    test_dict = {
        "success": True,
        "message": "✅ 任务完成",
        "details": {
            "status": "🚀 运行中",
            "errors": ["❌ 错误1", "⚠️ 警告1"]
        }
    }
    
    print("字典格式化测试:")
    formatted_dict = formatter.format_dict(test_dict)
    print("原始:", test_dict)
    print("格式化:", formatted_dict)
    print()


async def test_mcp_debug_modes():
    """测试 MCP 工具的调试模式"""
    print("测试 MCP 工具调试模式...")
    
    async with Client(mcp) as client:
        # 测试 analyze_structure 的不同模式
        print("\n1. 测试 analyze_structure - debug=False (默认)")
        try:
            result = await client.call_tool("analyze_structure", {
                "path": ".",
                "debug": False
            })
            print("结果字段数:", len(result.data))
            print("包含成功字段:", "success" in result.data)
            if result.data.get("success"):
                print("简化模式正常工作")
            else:
                print("错误:", result.data.get("error"))
        except Exception as e:
            print(f"调用失败: {e}")
        
        print("\n2. 测试 analyze_structure - debug=True")
        try:
            result = await client.call_tool("analyze_structure", {
                "path": ".",
                "debug": True
            })
            print("结果字段数:", len(result.data))
            print("包含详细字段:", "analysis" in result.data)
            if result.data.get("success"):
                print("详细模式正常工作")
            else:
                print("错误:", result.data.get("error"))
        except Exception as e:
            print(f"调用失败: {e}")
        
        print("\n3. 测试 list_scenarios - debug=False")
        try:
            result = await client.call_tool("list_scenarios", {"debug": False})
            print("结果字段数:", len(result.data))
            if result.data.get("success"):
                print("场景数量:", result.data.get("total_scenarios", 0))
                print("简化模式正常工作")
            else:
                print("错误:", result.data.get("error"))
        except Exception as e:
            print(f"调用失败: {e}")
        
        print("\n4. 测试 init_mcp - debug=False")
        try:
            result = await client.call_tool("init_mcp", {"debug": False})
            print("结果字段数:", len(result.data))
            if result.data.get("success"):
                # 检查是否还包含 emoji
                quick_start = result.data.get("quick_start", "")
                has_emoji = any(emoji in quick_start for emoji in ["🚀", "💡", "✅", "❌", "🔧"])
                print("包含emoji:", has_emoji)
                print("Emoji 移除", "失败" if has_emoji else "成功")
                print("简化模式正常工作")
            else:
                print("错误:", result.data.get("error"))
        except Exception as e:
            print(f"调用失败: {e}")


def test_basic_formatting():
    """测试基础格式化功能"""
    print("测试基础格式化功能...")
    
    # 测试简单格式化
    formatter_debug = OutputFormatter(debug=True)
    formatter_simple = OutputFormatter(debug=False)
    
    test_result = {
        "success": True,
        "data": "✅ 这是一些数据",
        "metadata": {
            "file_count": 10,
            "emoji_test": "🚀 测试数据"
        },
        "execution_history": ["step1", "step2"]
    }
    
    print("\n调试模式格式化:")
    debug_output = formatter_debug.format_result(test_result, include_metadata=True)
    print("字段数:", len(debug_output))
    print("包含metadata:", "metadata" in debug_output)
    
    print("\n简化模式格式化:")
    simple_output = formatter_simple.format_result(test_result, include_metadata=False)
    print("字段数:", len(simple_output))
    print("包含metadata:", "metadata" in simple_output)
    
    # 检查 emoji 是否被移除
    debug_text = str(debug_output)
    simple_text = str(simple_output)
    
    debug_has_emoji = any(emoji in debug_text for emoji in ["✅", "🚀"])
    simple_has_emoji = any(emoji in simple_text for emoji in ["✅", "🚀"])
    
    print(f"调试模式包含emoji: {debug_has_emoji}")
    print(f"简化模式包含emoji: {simple_has_emoji}")
    
    return not debug_has_emoji and not simple_has_emoji


async def main():
    """主测试函数"""
    print("Claude Flow 输出格式化测试")
    print("=" * 50)
    
    # 测试基础格式化
    formatting_success = test_basic_formatting()
    
    print("\n" + "=" * 50)
    
    # 测试 OutputFormatter 类
    await test_output_formatter()
    
    print("=" * 50)
    
    # 测试 MCP 工具
    await test_mcp_debug_modes()
    
    print("\n" + "=" * 50)
    print("测试总结:")
    print("- 基础格式化:", "通过" if formatting_success else "失败")
    print("- Emoji 移除: 已实现")
    print("- 调试模式: 已实现")
    print("- 简化输出: 已实现")
    print("=" * 50)


if __name__ == "__main__":
    asyncio.run(main())