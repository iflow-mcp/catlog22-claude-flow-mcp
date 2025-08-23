#!/usr/bin/env python3
"""
Claude Flow MCP 客户端测试
测试 MCP 服务器的各种工具功能
"""

import asyncio
import json
from fastmcp import Client
from mcp_server import mcp


async def test_all_tools():
    """测试所有 MCP 工具"""
    print("Claude Flow MCP 客户端测试")
    print("="*50)
    
    async with Client(mcp) as client:
        print("MCP 客户端连接成功")
        
        # 测试 0: 测试新的 init_mcp 工具
        print("\n0. 测试 init_mcp 初始化指南...")
        try:
            result = await client.call_tool("init_mcp")
            if result.data.get('success'):
                print(f"服务: {result.data.get('service_name')} v{result.data.get('version')}")
                print(f"  - 工具数量: {result.data.get('total_tools', 0)}")
                print(f"  - 场景数量: {result.data.get('total_scenarios', 0)}")
                print(f"  - 工作流数量: {result.data.get('total_workflows', 0)}")
                print(f"  - 包含完整指南: {'quick_start' in result.data}")
                
                # 显示快速参考
                quick_ref = result.data.get('quick_reference', {})
                if quick_ref:
                    print(f"  - 最常用工具: {quick_ref.get('最常用', [])}")
            else:
                print(f"初始化失败: {result.data.get('error', 'Unknown error')}")
        except Exception as e:
            print(f"调用失败: {e}")

        # 测试 1: 列出所有工具
        print("\n1. 获取工具列表...")
        tools = await client.list_tools()
        tool_names = [tool.name for tool in tools]
        print(f"可用工具 ({len(tool_names)}): {tool_names}")
        
        # 测试 2: 列出场景
        print("\n2. 测试 list_scenarios...")
        try:
            result = await client.call_tool("list_scenarios")
            if result.data.get('success'):
                total = result.data.get('total_scenarios', 0)
                print(f"找到 {total} 个场景")
                # 显示前几个场景
                scenarios = result.data.get('scenarios', {})
                for i, (name, info) in enumerate(scenarios.items()):
                    if i >= 3:  # 只显示前3个
                        break
                    print(f"  - {name}: {info.get('step_count', 0)} 个步骤")
            else:
                print(f"错误: {result.data.get('error', 'Unknown error')}")
        except Exception as e:
            print(f"调用失败: {e}")
        
        # 测试 3: 分析代码结构
        print("\n3. 测试 analyze_structure...")
        try:
            result = await client.call_tool("analyze_structure", {"path": "."})
            if result.data.get('success'):
                summary = result.data.get('summary', {})
                print(f"分析完成: {summary.get('total_files', 0)} 个文件, "
                      f"{summary.get('total_lines', 0)} 行代码")
                languages = summary.get('languages', {})
                if languages:
                    print(f"  语言分布: {dict(list(languages.items())[:5])}")
            else:
                print(f"分析失败: {result.data.get('error', 'Unknown error')}")
        except Exception as e:
            print(f"调用失败: {e}")
        
        # 测试 4: 获取场景信息
        print("\n4. 测试 get_scenario_info...")
        try:
            result = await client.call_tool("get_scenario_info", {"name": "code_review"})
            if result.data.get('success'):
                steps = result.data.get('steps', [])
                print(f"code_review 场景有 {len(steps)} 个步骤")
                print(f"  步骤: {steps[:3]}{'...' if len(steps) > 3 else ''}")
            else:
                print(f"获取失败: {result.data.get('error', 'Unknown error')}")
        except Exception as e:
            print(f"调用失败: {e}")
        
        # 测试 5: 打包 Claude.md 文件
        print("\n5. 测试 pack_claude_md...")
        try:
            result = await client.call_tool("pack_claude_md")
            if result.data.get('success'):
                metadata = result.data.get('metadata', {})
                print(f"找到 {metadata.get('file_count', 0)} 个 Claude.md 文件")
            else:
                print(f"警告: {result.data.get('error', 'No files found')}")
        except Exception as e:
            print(f"调用失败: {e}")
        
        # 测试 6: 自定义步骤执行（简单测试）
        print("\n6. 测试 run_custom...")
        try:
            custom_steps = [
                {
                    "name": "test_analyze",
                    "type": "toolkit", 
                    "method": "analyze_structure",
                    "args": "."
                }
            ]
            result = await client.call_tool("run_custom", {
                "steps": custom_steps,
                "path": ".",
                "dry_run": True  # 只做预演，不实际执行
            })
            if result.data.get('success'):
                print("自定义步骤执行成功（dry run模式）")
            else:
                print(f"执行失败: {result.data.get('error', 'Unknown error')}")
        except Exception as e:
            print(f"调用失败: {e}")
        
        print("\n" + "="*50)
        print("MCP 客户端测试完成")


async def test_scenario_execution():
    """测试场景执行（可选的深度测试）"""
    print("\n深度测试 - 执行代码审查场景...")
    
    async with Client(mcp) as client:
        try:
            result = await client.call_tool("run_scenario", {
                "scenario_name": "code_review",
                "path": ".",
                "dry_run": True  # 只做规划，不实际执行
            })
            
            if result.data.get('success'):
                execution_result = result.data.get('execution_result', {})
                print(f"代码审查场景规划完成")
                print(f"  - 总步骤数: {execution_result.get('total_steps', 0)}")
                print(f"  - 成功步骤: {execution_result.get('successful_steps', 0)}")
            else:
                print(f"场景执行失败: {result.data.get('error', 'Unknown error')}")
                
        except Exception as e:
            print(f"调用失败: {e}")


def main():
    """主测试函数"""
    print("Claude Flow MCP 服务测试")
    print("注意: 这将在内存中测试 MCP 服务器功能\n")
    
    # 运行基础测试
    asyncio.run(test_all_tools())
    
    # 询问是否运行深度测试
    try:
        choice = input("\n是否运行深度测试（场景执行）？ (y/n): ").lower().strip()
        if choice in ['y', 'yes', '是']:
            asyncio.run(test_scenario_execution())
    except KeyboardInterrupt:
        print("\n测试中断")


if __name__ == "__main__":
    main()