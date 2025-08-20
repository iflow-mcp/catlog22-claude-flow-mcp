#!/usr/bin/env python3
"""
测试详细日志和结果显示功能
"""

import time
from core.engine import WorkflowEngine
from core.steps import ToolkitStep
from core.interfaces import ExecutionContext
from claude_toolkit import ClaudeToolkit
from core.logger import configure_logging, get_logger

def test_verbose_workflow():
    """测试详细日志工作流"""
    print("=== 测试详细日志和结果显示 ===\n")
    
    # 配置详细日志
    configure_logging(debug=True, verbose=True)
    logger = get_logger()
    
    # 创建引擎和工具包
    engine = WorkflowEngine()
    toolkit = ClaudeToolkit()
    
    # 添加测试步骤
    steps = [
        ToolkitStep("analyze_workspace", "analyze", "./", toolkit),
        ToolkitStep("pack_docs", "pack_claude_md", None, toolkit),
    ]
    
    for step in steps:
        engine.add_step(step)
    
    print("📋 开始执行测试工作流...")
    print("=" * 50)
    
    # 执行工作流
    result = engine.execute("test_workflow")
    
    print("=" * 50)
    print("📊 执行结果摘要:")
    print(f"   成功: {result['success']}")
    print(f"   总步骤: {result['total_steps']}")
    print(f"   成功步骤: {result['successful_steps']}")
    print(f"   失败步骤: {result['failed_steps']}")
    print(f"   总耗时: {result['duration']:.2f}秒")
    
    # 显示最后一步结果
    last_step = result.get('last_step_result')
    if last_step:
        print(f"\n🎯 最后一步结果:")
        print(f"   步骤名称: {last_step['name']}")
        print(f"   执行时间: {last_step['duration']:.2f}秒")
        print(f"   状态: {last_step['status']}")
        
        if last_step.get('output'):
            output = last_step['output']
            print(f"   输出类型: {type(output).__name__}")
            
            if isinstance(output, dict):
                print(f"   输出详情: {len(output)} 项")
                if 'metadata' in output:
                    metadata = output['metadata']
                    if isinstance(metadata, dict):
                        print(f"   元数据: {metadata}")
    
    print("\n✅ 测试完成!")
    
    return result

if __name__ == '__main__':
    test_verbose_workflow()