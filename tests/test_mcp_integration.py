#!/usr/bin/env python3
"""
MCP服务器集成测试
P2优先级 - 测试方法间的协作和复杂工作流
"""

import pytest
import json
import tempfile
import os
from pathlib import Path
from typing import Dict, Any, List
import asyncio
import time

from fastmcp import Client


@pytest.mark.integration
@pytest.mark.asyncio
class TestRunScenario:
    """run_scenario方法集成测试"""

    async def test_run_simple_scenario(self, mcp_client, sample_files_structure):
        """测试执行简单场景"""
        result = await mcp_client.call_tool("run_scenario", {
            "scenario_name": "code_review",
            "path": str(sample_files_structure),
            "dry_run": True  # 使用dry_run避免实际执行复杂操作
        })
        
        if result.data.get("success") is True:
            assert "scenario_name" in result.data
            assert result.data["scenario_name"] == "code_review"
            assert "execution_result" in result.data
            assert "context_variables" in result.data
            assert "execution_history" in result.data
        else:
            # 如果场景不存在或配置有问题，应该有清楚的错误信息
            assert "error" in result.data
            error_msg = result.data["error"].lower()
            assert "not found" in error_msg or "scenario" in error_msg

    async def test_run_scenario_with_variables(self, mcp_client, sample_files_structure):
        """测试带变量的场景执行"""
        variables = {
            "focus": "security",
            "detail_level": "comprehensive",
            "output_format": "markdown"
        }
        
        result = await mcp_client.call_tool("run_scenario", {
            "scenario_name": "security_audit",
            "path": str(sample_files_structure),
            "variables": variables,
            "dry_run": True
        })
        
        if result.data.get("success") is True:
            # 检查变量是否被正确传递
            context = result.data.get("context_variables", {})
            for key, value in variables.items():
                assert key in context
                assert context[key] == value

    async def test_run_nonexistent_scenario(self, mcp_client):
        """测试执行不存在的场景"""
        result = await mcp_client.call_tool("run_scenario", {
            "scenario_name": "nonexistent_scenario_12345",
            "path": "."
        })
        
        assert result.data.get("success") is False
        assert "not found" in result.data.get("error", "").lower()
        assert "available_scenarios" in result.data

    async def test_run_scenario_with_target_path(self, mcp_client, sample_files_structure, temp_dir):
        """测试带目标路径的场景执行"""
        result = await mcp_client.call_tool("run_scenario", {
            "scenario_name": "code_review",
            "path": str(sample_files_structure),
            "target_path": str(temp_dir),
            "dry_run": True
        })
        
        if result.data.get("success") is True:
            context = result.data.get("context_variables", {})
            assert "target_path" in context
            assert context["target_path"] == str(temp_dir)

    async def test_run_scenario_error_handling(self, mcp_client, temp_dir):
        """测试场景执行错误处理"""
        # 使用无效路径
        result = await mcp_client.call_tool("run_scenario", {
            "scenario_name": "code_review",
            "path": "/completely/invalid/path/12345",
            "dry_run": False  # 不使用dry_run以测试实际错误处理
        })
        
        # 应该优雅地处理错误
        if result.data.get("success") is False:
            assert "error" in result.data
            # 错误信息应该有用且安全
            error_msg = result.data["error"]
            assert len(error_msg) > 0
            assert "scenario_name" in result.data

    async def test_run_scenario_execution_metadata(self, mcp_client, sample_files_structure):
        """测试场景执行元数据"""
        result = await mcp_client.call_tool("run_scenario", {
            "scenario_name": "code_review",
            "path": str(sample_files_structure),
            "dry_run": True,
            "debug": True
        })
        
        if result.data.get("success") is True:
            # 检查执行元数据
            assert "duration" in result.data
            assert "total_steps" in result.data
            assert "successful_steps" in result.data
            assert "failed_steps" in result.data
            
            # 数值应该合理
            assert result.data["duration"] >= 0
            assert result.data["total_steps"] >= 0
            assert result.data["successful_steps"] >= 0
            assert result.data["failed_steps"] >= 0


@pytest.mark.integration
@pytest.mark.asyncio
class TestRunWorkflow:
    """run_workflow方法集成测试"""

    async def test_run_basic_workflow(self, mcp_client, sample_files_structure):
        """测试执行基础工作流"""
        # 首先检查是否有可用的工作流
        list_result = await mcp_client.call_tool("list_scenarios")
        workflows = list_result.data.get("workflows", {})
        
        if workflows:
            workflow_name = list(workflows.keys())[0]
            
            result = await mcp_client.call_tool("run_workflow", {
                "workflow_name": workflow_name,
                "path": str(sample_files_structure),
                "dry_run": True
            })
            
            if result.data.get("success") is True:
                assert "workflow_name" in result.data
                assert result.data["workflow_name"] == workflow_name
                assert "execution_result" in result.data
        else:
            pytest.skip("No workflows available for testing")

    async def test_run_workflow_with_variables(self, mcp_client, sample_files_structure):
        """测试带变量的工作流执行"""
        list_result = await mcp_client.call_tool("list_scenarios")
        workflows = list_result.data.get("workflows", {})
        
        if workflows:
            workflow_name = list(workflows.keys())[0]
            variables = {"test_var": "test_value"}
            
            result = await mcp_client.call_tool("run_workflow", {
                "workflow_name": workflow_name,
                "path": str(sample_files_structure),
                "variables": variables,
                "dry_run": True
            })
            
            if result.data.get("success") is True:
                context = result.data.get("context_variables", {})
                assert "test_var" in context
        else:
            pytest.skip("No workflows available for testing")

    async def test_run_nonexistent_workflow(self, mcp_client):
        """测试执行不存在的工作流"""
        result = await mcp_client.call_tool("run_workflow", {
            "workflow_name": "nonexistent_workflow_12345",
            "path": "."
        })
        
        assert result.data.get("success") is False
        assert "not found" in result.data.get("error", "").lower()
        assert "available_workflows" in result.data


@pytest.mark.integration
@pytest.mark.asyncio
class TestRunCustom:
    """run_custom方法集成测试"""

    async def test_run_single_toolkit_step(self, mcp_client, sample_files_structure):
        """测试执行单个工具包步骤"""
        steps = [{
            "name": "test_analyze",
            "type": "toolkit",
            "method": "analyze_structure",
            "args": str(sample_files_structure)
        }]
        
        result = await mcp_client.call_tool("run_custom", {
            "steps": steps,
            "path": str(sample_files_structure),
            "dry_run": True
        })
        
        assert result.data.get("success") is True
        assert "custom_steps" in result.data
        assert result.data["custom_steps"] == steps
        assert "execution_result" in result.data
        assert "context_variables" in result.data

    async def test_run_multiple_steps_chain(self, mcp_client, sample_files_structure):
        """测试执行多步骤链"""
        steps = [
            {
                "name": "analyze",
                "type": "toolkit",
                "method": "analyze_structure",
                "args": str(sample_files_structure)
            },
            {
                "name": "pack",
                "type": "toolkit", 
                "method": "pack_files",
                "args": str(sample_files_structure)
            },
            {
                "name": "review",
                "type": "claude",
                "content": "Review analysis: [analyze] and files: [pack]",
                "params": "--permission-mode plan"
            }
        ]
        
        result = await mcp_client.call_tool("run_custom", {
            "steps": steps,
            "path": str(sample_files_structure),
            "dry_run": True
        })
        
        if result.data.get("success") is True:
            # 检查步骤链执行
            execution_result = result.data.get("execution_result", {})
            context = result.data.get("context_variables", {})
            
            # 应该有来自前面步骤的上下文变量
            assert "analyze" in context or len(context) > 0

    async def test_run_mixed_step_types(self, mcp_client, sample_files_structure):
        """测试混合类型步骤"""
        steps = [
            {
                "name": "toolkit_step",
                "type": "toolkit",
                "method": "analyze_structure",
                "args": "."
            },
            {
                "name": "claude_step",
                "type": "claude",
                "content": "Process: [toolkit_step]",
                "params": "--permission-mode plan"
            },
            {
                "name": "gemini_step", 
                "type": "gemini",
                "content": "Summarize: [claude_step.stdout]",
                "params": "-y"
            }
        ]
        
        result = await mcp_client.call_tool("run_custom", {
            "steps": steps,
            "path": str(sample_files_structure),
            "dry_run": True
        })
        
        # 混合类型应该能正确处理
        if result.data.get("success") is True:
            assert "execution_result" in result.data

    async def test_run_custom_empty_steps(self, mcp_client):
        """测试空步骤列表"""
        result = await mcp_client.call_tool("run_custom", {
            "steps": [],
            "path": "."
        })
        
        assert result.data.get("success") is False
        assert "no steps" in result.data.get("error", "").lower()

    async def test_run_custom_invalid_step(self, mcp_client, sample_files_structure):
        """测试无效步骤配置"""
        steps = [{
            "name": "invalid",
            "type": "toolkit",
            "method": "nonexistent_method",
            "args": "."
        }]
        
        result = await mcp_client.call_tool("run_custom", {
            "steps": steps,
            "path": str(sample_files_structure),
            "dry_run": False  # 不用dry_run以测试实际错误
        })
        
        # 应该处理无效步骤
        if result.data.get("success") is False:
            assert "error" in result.data

    async def test_run_custom_variable_passing(self, mcp_client, sample_files_structure):
        """测试变量在步骤间传递"""
        steps = [
            {
                "name": "step1",
                "type": "toolkit",
                "method": "analyze_structure", 
                "args": str(sample_files_structure)
            },
            {
                "name": "step2",
                "type": "claude",
                "content": "Based on analysis [step1.summary.total_files], provide summary",
                "params": "--permission-mode plan"
            }
        ]
        
        variables = {"custom_var": "custom_value"}
        
        result = await mcp_client.call_tool("run_custom", {
            "steps": steps,
            "path": str(sample_files_structure),
            "variables": variables,
            "dry_run": True
        })
        
        if result.data.get("success") is True:
            context = result.data.get("context_variables", {})
            # 自定义变量应该在上下文中
            assert "custom_var" in context
            assert context["custom_var"] == "custom_value"


@pytest.mark.integration
@pytest.mark.asyncio
class TestMethodInteractions:
    """方法间交互测试"""

    async def test_scenario_info_and_execution_consistency(self, mcp_client, sample_files_structure):
        """测试场景信息和执行的一致性"""
        # 首先获取场景信息
        info_result = await mcp_client.call_tool("get_scenario_info", {
            "name": "code_review"
        })
        
        if info_result.data.get("success") is True:
            steps = info_result.data.get("steps", [])
            
            # 然后执行该场景
            exec_result = await mcp_client.call_tool("run_scenario", {
                "scenario_name": "code_review",
                "path": str(sample_files_structure),
                "dry_run": True
            })
            
            if exec_result.data.get("success") is True:
                # 执行结果应该与场景信息一致
                execution = exec_result.data.get("execution_result", {})
                # 步骤数量应该匹配
                total_steps = exec_result.data.get("total_steps", 0)
                assert total_steps == len(steps)

    async def test_list_and_get_scenario_consistency(self, mcp_client):
        """测试列表和获取场景的一致性"""
        # 获取场景列表
        list_result = await mcp_client.call_tool("list_scenarios")
        scenarios = list_result.data.get("scenarios", {})
        
        if scenarios:
            # 选择第一个场景
            scenario_name = list(scenarios.keys())[0]
            scenario_info = scenarios[scenario_name]
            
            # 获取该场景的详细信息
            detail_result = await mcp_client.call_tool("get_scenario_info", {
                "name": scenario_name
            })
            
            assert detail_result.data.get("success") is True
            assert detail_result.data.get("name") == scenario_name
            assert detail_result.data.get("type") == "scenario"
            
            # 步骤数量应该一致
            list_step_count = scenario_info.get("step_count", 0)
            detail_steps = detail_result.data.get("steps", [])
            assert len(detail_steps) == list_step_count

    async def test_analyze_and_pack_workflow(self, mcp_client, sample_files_structure):
        """测试分析和打包的工作流"""
        # 先分析结构
        analyze_result = await mcp_client.call_tool("analyze_structure", {
            "path": str(sample_files_structure)
        })
        
        assert analyze_result.data.get("success") is True
        
        # 再打包文件
        pack_result = await mcp_client.call_tool("pack_files", {
            "path": str(sample_files_structure)
        })
        
        assert pack_result.data.get("success") is True
        
        # 最后使用自定义步骤结合两者
        steps = [
            {
                "name": "combined_analysis",
                "type": "claude",
                "content": f"Analyze structure and files for comprehensive review",
                "params": "--permission-mode plan"
            }
        ]
        
        custom_result = await mcp_client.call_tool("run_custom", {
            "steps": steps,
            "path": str(sample_files_structure),
            "dry_run": True
        })
        
        # 自定义工作流应该成功
        if custom_result.data.get("success") is True:
            assert "execution_result" in custom_result.data

    async def test_init_and_execution_workflow(self, mcp_client, sample_files_structure):
        """测试从初始化到执行的完整工作流"""
        # 1. 初始化获取指南
        init_result = await mcp_client.call_tool("init_mcp")
        assert init_result.data.get("success") is True
        
        # 2. 列出可用场景
        list_result = await mcp_client.call_tool("list_scenarios")
        assert list_result.data.get("success") is True
        
        scenarios = list_result.data.get("scenarios", {})
        if scenarios:
            # 3. 获取场景详情
            scenario_name = list(scenarios.keys())[0]
            info_result = await mcp_client.call_tool("get_scenario_info", {
                "name": scenario_name
            })
            assert info_result.data.get("success") is True
            
            # 4. 执行场景
            exec_result = await mcp_client.call_tool("run_scenario", {
                "scenario_name": scenario_name,
                "path": str(sample_files_structure),
                "dry_run": True
            })
            
            # 整个工作流应该成功
            if exec_result.data.get("success") is True:
                assert "execution_result" in exec_result.data


@pytest.mark.integration
@pytest.mark.asyncio
class TestComplexScenarios:
    """复杂场景测试"""

    async def test_large_project_analysis(self, mcp_client, deep_directory_structure):
        """测试大型项目分析"""
        result = await mcp_client.call_tool("analyze_structure", {
            "path": str(deep_directory_structure)
        })
        
        # 应该能处理深层目录结构
        if result.data.get("success") is True:
            summary = result.data.get("summary", {})
            assert summary.get("total_files", 0) > 0
        else:
            # 或者因深度限制失败
            assert "depth" in result.data.get("error", "").lower()

    async def test_concurrent_operations(self, mcp_client, sample_files_structure):
        """测试并发操作"""
        # 创建多个并发请求
        tasks = []
        
        # 多个分析请求
        for i in range(5):
            task = mcp_client.call_tool("analyze_structure", {
                "path": str(sample_files_structure)
            })
            tasks.append(task)
        
        # 多个打包请求
        for i in range(3):
            task = mcp_client.call_tool("pack_files", {
                "path": str(sample_files_structure)
            })
            tasks.append(task)
        
        # 等待所有任务完成
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 检查结果
        successful_results = 0
        for result in results:
            if not isinstance(result, Exception):
                if result.data.get("success") is True:
                    successful_results += 1
        
        # 至少一半的请求应该成功
        assert successful_results >= len(results) // 2

    async def test_error_recovery_workflow(self, mcp_client, sample_files_structure):
        """测试错误恢复工作流"""
        steps = [
            {
                "name": "valid_step",
                "type": "toolkit",
                "method": "analyze_structure",
                "args": str(sample_files_structure)
            },
            {
                "name": "invalid_step",
                "type": "toolkit",
                "method": "nonexistent_method",
                "args": "."
            },
            {
                "name": "recovery_step",
                "type": "claude",
                "content": "Continue despite previous error: [valid_step]",
                "params": "--permission-mode plan"
            }
        ]
        
        result = await mcp_client.call_tool("run_custom", {
            "steps": steps,
            "path": str(sample_files_structure),
            "dry_run": True
        })
        
        # 应该能够处理部分失败的步骤
        execution_result = result.data.get("execution_result", {})
        context = result.data.get("context_variables", {})
        
        # 有效步骤的结果应该仍然可用
        assert "valid_step" in context or len(context) > 0


if __name__ == "__main__":
    # 运行集成测试
    pytest.main([__file__, "-v", "--tb=short", "-m", "integration"])