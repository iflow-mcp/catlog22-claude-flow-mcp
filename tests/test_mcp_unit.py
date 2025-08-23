#!/usr/bin/env python3
"""
MCP服务器核心方法单元测试
P1优先级 - 测试所有9个核心方法的基本功能
"""

import pytest
import json
import tempfile
import os
from pathlib import Path
from typing import Dict, Any, List
import asyncio

from fastmcp import Client


@pytest.mark.unit
@pytest.mark.asyncio
class TestInitMCP:
    """init_mcp方法测试"""

    async def test_init_mcp_basic_functionality(self, mcp_client):
        """测试基本初始化功能"""
        result = await mcp_client.call_tool("init_mcp")
        
        # 检查基本结构
        assert result.data.get("success") is True
        assert "service_name" in result.data
        assert "version" in result.data
        assert "tools" in result.data
        
        # 检查服务信息
        assert result.data["service_name"] == "Claude Flow Workflow System"
        assert result.data["version"] == "2.1.0"
        
        # 检查工具计数
        assert result.data.get("total_tools", 0) >= 8  # 至少8个工具
        assert result.data.get("total_scenarios", 0) >= 0
        assert result.data.get("total_workflows", 0) >= 0

    async def test_init_mcp_debug_mode(self, mcp_client):
        """测试调试模式"""
        result = await mcp_client.call_tool("init_mcp", {"debug": True})
        
        assert result.data.get("success") is True
        # 调试模式应该包含额外的元数据
        # 具体实现依赖于OutputFormatter的debug功能

    async def test_init_mcp_tools_structure(self, mcp_client):
        """测试工具结构完整性"""
        result = await mcp_client.call_tool("init_mcp")
        
        tools = result.data.get("tools", {})
        expected_tools = [
            "run_scenario", "run_workflow", "run_custom",
            "analyze_structure", "pack_files", "pack_claude_md", 
            "list_scenarios", "get_scenario_info"
        ]
        
        for tool_name in expected_tools:
            assert tool_name in tools
            tool_info = tools[tool_name]
            assert "description" in tool_info
            assert "parameters" in tool_info
            assert "example" in tool_info
            assert "use_cases" in tool_info

    async def test_init_mcp_quick_start_guide(self, mcp_client):
        """测试快速开始指南"""
        result = await mcp_client.call_tool("init_mcp")
        
        assert "quick_start" in result.data
        assert "examples" in result.data
        assert "best_practices" in result.data
        assert "troubleshooting" in result.data
        
        # 检查推荐工作流
        assert "recommended_flow" in result.data
        recommended_flow = result.data["recommended_flow"]
        assert isinstance(recommended_flow, list)
        assert len(recommended_flow) >= 3


@pytest.mark.unit  
@pytest.mark.asyncio
class TestListScenarios:
    """list_scenarios方法测试"""

    async def test_list_scenarios_basic(self, mcp_client):
        """测试基本场景列表功能"""
        result = await mcp_client.call_tool("list_scenarios")
        
        assert result.data.get("success") is True
        assert "scenarios" in result.data
        assert "workflows" in result.data
        assert "total_scenarios" in result.data
        assert "total_workflows" in result.data

    async def test_list_scenarios_structure(self, mcp_client):
        """测试场景结构"""
        result = await mcp_client.call_tool("list_scenarios")
        
        scenarios = result.data.get("scenarios", {})
        for name, info in scenarios.items():
            assert isinstance(name, str)
            assert "type" in info
            assert info["type"] == "scenario"
            assert "step_count" in info
            assert "steps" in info
            assert isinstance(info["steps"], list)
            assert "has_more_steps" in info

    async def test_list_scenarios_debug_mode(self, mcp_client):
        """测试调试模式下的场景列表"""
        result = await mcp_client.call_tool("list_scenarios", {"debug": True})
        
        assert result.data.get("success") is True
        # 调试模式可能包含额外信息

    async def test_list_scenarios_empty_config(self, mcp_client, monkeypatch):
        """测试空配置文件处理"""
        # 这个测试可能需要mock文件系统或修改load_scenarios函数
        # 当前简单测试基本功能
        result = await mcp_client.call_tool("list_scenarios")
        assert "scenarios" in result.data


@pytest.mark.unit
@pytest.mark.asyncio  
class TestGetScenarioInfo:
    """get_scenario_info方法测试"""

    async def test_get_existing_scenario_info(self, mcp_client):
        """测试获取存在的场景信息"""
        # 首先获取场景列表
        list_result = await mcp_client.call_tool("list_scenarios")
        scenarios = list_result.data.get("scenarios", {})
        
        if scenarios:
            scenario_name = list(scenarios.keys())[0]
            
            result = await mcp_client.call_tool("get_scenario_info", {
                "name": scenario_name
            })
            
            assert result.data.get("success") is True
            assert result.data.get("name") == scenario_name
            assert result.data.get("type") == "scenario"
            assert "configuration" in result.data
            assert "steps" in result.data
            assert "step_details" in result.data

    async def test_get_nonexistent_scenario_info(self, mcp_client):
        """测试获取不存在的场景信息"""
        result = await mcp_client.call_tool("get_scenario_info", {
            "name": "nonexistent_scenario_12345"
        })
        
        assert result.data.get("success") is False
        assert "not found" in result.data.get("error", "").lower()
        assert "available_scenarios" in result.data or "available_workflows" in result.data

    async def test_get_workflow_info(self, mcp_client):
        """测试获取工作流信息"""
        # 尝试获取工作流信息（如果有的话）
        list_result = await mcp_client.call_tool("list_scenarios")
        workflows = list_result.data.get("workflows", {})
        
        if workflows:
            workflow_name = list(workflows.keys())[0]
            
            result = await mcp_client.call_tool("get_scenario_info", {
                "name": workflow_name
            })
            
            assert result.data.get("success") is True
            assert result.data.get("name") == workflow_name
            assert result.data.get("type") == "workflow"

    async def test_get_scenario_step_details(self, mcp_client):
        """测试场景步骤详情解析"""
        # 获取一个场景的详细信息
        list_result = await mcp_client.call_tool("list_scenarios")
        scenarios = list_result.data.get("scenarios", {})
        
        if scenarios:
            scenario_name = list(scenarios.keys())[0]
            
            result = await mcp_client.call_tool("get_scenario_info", {
                "name": scenario_name
            })
            
            if result.data.get("success"):
                step_details = result.data.get("step_details", {})
                for step_name, step_info in step_details.items():
                    assert "type" in step_info
                    assert step_info["type"] in ["toolkit", "executor"]
                    assert "config" in step_info


@pytest.mark.unit
@pytest.mark.asyncio
class TestAnalyzeStructure:
    """analyze_structure方法测试"""

    async def test_analyze_current_directory(self, mcp_client):
        """测试分析当前目录"""
        result = await mcp_client.call_tool("analyze_structure", {
            "path": "."
        })
        
        assert result.data.get("success") is True
        assert "analysis" in result.data
        assert "summary" in result.data
        
        summary = result.data["summary"]
        assert "total_files" in summary
        assert "total_lines" in summary  
        assert "languages" in summary
        assert summary["total_files"] >= 0

    async def test_analyze_specific_path(self, mcp_client, sample_files_structure):
        """测试分析特定路径"""
        result = await mcp_client.call_tool("analyze_structure", {
            "path": str(sample_files_structure)
        })
        
        assert result.data.get("success") is True
        analysis = result.data.get("analysis", {})
        
        assert "files" in analysis
        assert "summary" in analysis
        
        files = analysis["files"]
        assert len(files) > 0
        
        # 检查语言统计
        summary = analysis["summary"] 
        languages = summary.get("languages", {})
        assert ".py" in languages or ".js" in languages

    async def test_analyze_nonexistent_path(self, mcp_client):
        """测试分析不存在的路径"""
        result = await mcp_client.call_tool("analyze_structure", {
            "path": "/nonexistent/path/12345"
        })
        
        assert result.data.get("success") is False
        assert "error" in result.data
        error_msg = result.data["error"].lower()
        assert any(keyword in error_msg for keyword in 
                  ["not found", "does not exist", "invalid", "error"])

    async def test_analyze_gitignore_filtering(self, mcp_client, sample_files_structure):
        """测试.gitignore过滤功能"""
        result = await mcp_client.call_tool("analyze_structure", {
            "path": str(sample_files_structure)
        })
        
        if result.data.get("success"):
            analysis = result.data.get("analysis", {})
            files = analysis.get("files", {})
            
            # 检查.gitignore文件中指定的文件是否被过滤
            # (根据sample_files_structure fixture，应该有.gitignore文件)
            file_paths = list(files.keys())
            
            # 检查.pyc文件被过滤 
            pyc_files = [f for f in file_paths if f.endswith('.pyc')]
            assert len(pyc_files) == 0  # 应该被过滤

    async def test_analyze_debug_mode(self, mcp_client, sample_files_structure):
        """测试调试模式"""
        result = await mcp_client.call_tool("analyze_structure", {
            "path": str(sample_files_structure),
            "debug": True
        })
        
        # 调试模式应该成功并可能包含额外信息
        if result.data.get("success"):
            assert "analysis" in result.data


@pytest.mark.unit
@pytest.mark.asyncio
class TestPackFiles:
    """pack_files方法测试"""

    async def test_pack_valid_directory(self, mcp_client, sample_files_structure):
        """测试打包有效目录"""
        result = await mcp_client.call_tool("pack_files", {
            "path": str(sample_files_structure)
        })
        
        assert result.data.get("success") is True
        assert "packed_files" in result.data
        assert "metadata" in result.data
        
        packed_files = result.data["packed_files"]
        assert "files" in packed_files
        assert "content" in packed_files
        assert "metadata" in packed_files
        
        metadata = result.data["metadata"]
        assert "file_count" in metadata
        assert "total_size" in metadata
        assert "languages" in metadata

    async def test_pack_single_file(self, mcp_client, sample_files_structure):
        """测试打包单个文件"""
        # 选择一个具体文件
        test_file = sample_files_structure / "main.py"
        
        result = await mcp_client.call_tool("pack_files", {
            "path": str(test_file)
        })
        
        assert result.data.get("success") is True
        packed_files = result.data.get("packed_files", {})
        content = packed_files.get("content", {})
        
        # 应该包含该文件的内容
        assert str(test_file) in content

    async def test_pack_large_files_filtering(self, mcp_client, large_file_structure):
        """测试大文件过滤"""
        result = await mcp_client.call_tool("pack_files", {
            "path": str(large_file_structure)
        })
        
        assert result.data.get("success") is True
        packed_files = result.data.get("packed_files", {})
        content = packed_files.get("content", {})
        
        # 检查大文件是否被跳过
        large_file_path = str(large_file_structure / "large.txt")
        assert large_file_path not in content

    async def test_pack_binary_files_handling(self, mcp_client, large_file_structure):
        """测试二进制文件处理"""
        result = await mcp_client.call_tool("pack_files", {
            "path": str(large_file_structure)
        })
        
        assert result.data.get("success") is True
        packed_files = result.data.get("packed_files", {})
        content = packed_files.get("content", {})
        
        # 二进制文件应该被跳过或特殊处理
        binary_file_path = str(large_file_structure / "binary.bin")
        # 根据实现，二进制文件可能被跳过或有特殊标记

    async def test_pack_nonexistent_path(self, mcp_client):
        """测试打包不存在的路径"""
        result = await mcp_client.call_tool("pack_files", {
            "path": "/nonexistent/path/12345"
        })
        
        assert result.data.get("success") is False
        assert "error" in result.data

    async def test_pack_with_gitignore(self, mcp_client, sample_files_structure):
        """测试.gitignore规则应用"""
        result = await mcp_client.call_tool("pack_files", {
            "path": str(sample_files_structure)
        })
        
        if result.data.get("success"):
            packed_files = result.data.get("packed_files", {})
            content = packed_files.get("content", {})
            
            # 检查.gitignore中的文件被过滤
            file_paths = list(content.keys())
            
            # .log文件应该被过滤
            log_files = [f for f in file_paths if f.endswith('.log')]
            assert len(log_files) == 0


@pytest.mark.unit
@pytest.mark.asyncio  
class TestPackClaudeMd:
    """pack_claude_md方法测试"""

    async def test_pack_claude_md_with_files(self, mcp_client, claude_md_files):
        """测试打包存在的Claude.md文件"""
        # 切换到测试目录
        import os
        original_cwd = os.getcwd()
        try:
            os.chdir(claude_md_files)
            
            result = await mcp_client.call_tool("pack_claude_md")
            
            assert result.data.get("success") is True
            assert "claude_docs" in result.data
            assert "metadata" in result.data
            
            claude_docs = result.data["claude_docs"]
            assert "files" in claude_docs
            assert "content" in claude_docs
            assert "metadata" in claude_docs
            
            metadata = result.data["metadata"] 
            assert metadata.get("file_count", 0) >= 2  # 至少有2个Claude.md文件
            
        finally:
            os.chdir(original_cwd)

    async def test_pack_claude_md_no_files(self, mcp_client, temp_dir):
        """测试无Claude.md文件的情况"""
        import os
        original_cwd = os.getcwd()
        try:
            os.chdir(temp_dir)
            
            result = await mcp_client.call_tool("pack_claude_md")
            
            # 可能成功但文件数为0，或者失败
            if result.data.get("success") is True:
                metadata = result.data.get("metadata", {})
                assert metadata.get("file_count", 0) == 0
            else:
                assert "no files" in result.data.get("error", "").lower()
                
        finally:
            os.chdir(original_cwd)

    async def test_pack_claude_md_nested_search(self, mcp_client, claude_md_files):
        """测试嵌套目录搜索"""
        import os
        original_cwd = os.getcwd()
        try:
            os.chdir(claude_md_files)
            
            result = await mcp_client.call_tool("pack_claude_md")
            
            if result.data.get("success"):
                claude_docs = result.data.get("claude_docs", {})
                files = claude_docs.get("files", [])
                
                # 应该找到不同目录中的Claude.md文件
                assert len(files) >= 3  # 根据fixture应该有3个
                
                # 验证文件路径包含不同目录
                file_paths = [str(f) for f in files]
                assert any("docs" in path for path in file_paths)
                assert any("components" in path for path in file_paths)
                
        finally:
            os.chdir(original_cwd)

    async def test_pack_claude_md_content_merging(self, mcp_client, claude_md_files):
        """测试内容合并"""
        import os
        original_cwd = os.getcwd()
        try:
            os.chdir(claude_md_files)
            
            result = await mcp_client.call_tool("pack_claude_md")
            
            if result.data.get("success"):
                claude_docs = result.data.get("claude_docs", {})
                content = claude_docs.get("content", "")
                
                # 内容应该包含来自不同文件的文本
                assert "Project Instructions" in content
                assert "Documentation" in content  
                assert "Component Guidelines" in content
                
        finally:
            os.chdir(original_cwd)


@pytest.mark.unit
@pytest.mark.asyncio
class TestParameterValidation:
    """参数验证测试"""

    async def test_missing_required_parameters(self, mcp_client):
        """测试缺少必需参数"""
        # get_scenario_info需要name参数
        with pytest.raises(Exception):
            await mcp_client.call_tool("get_scenario_info", {})

    async def test_invalid_parameter_types(self, mcp_client):
        """测试无效参数类型"""
        # debug应该是布尔值
        with pytest.raises(Exception):
            await mcp_client.call_tool("analyze_structure", {
                "path": ".",
                "debug": "invalid_boolean"
            })

    async def test_empty_string_parameters(self, mcp_client):
        """测试空字符串参数"""
        result = await mcp_client.call_tool("analyze_structure", {
            "path": ""
        })
        
        # 空路径应该失败
        assert result.data.get("success") is False

    async def test_none_parameters(self, mcp_client):
        """测试None参数"""
        with pytest.raises(Exception):
            await mcp_client.call_tool("analyze_structure", {
                "path": None
            })


@pytest.mark.unit
@pytest.mark.asyncio  
class TestErrorHandling:
    """错误处理测试"""

    async def test_permission_denied_error(self, mcp_client):
        """测试权限拒绝错误"""
        # 尝试访问通常受限的系统路径
        restricted_paths = ["/root", "C:\\Windows\\System32\\config"]
        
        for path in restricted_paths:
            result = await mcp_client.call_tool("analyze_structure", {
                "path": path
            })
            
            # 应该优雅处理权限错误
            if result.data.get("success") is False:
                error_msg = result.data.get("error", "").lower()
                assert any(keyword in error_msg for keyword in 
                          ["permission", "access", "denied", "not found"])

    async def test_invalid_json_handling(self, mcp_client, temp_dir):
        """测试无效JSON处理"""
        # 创建无效的JSON文件
        invalid_json = temp_dir / "invalid.json"
        invalid_json.write_text('{"invalid": json content}')
        
        result = await mcp_client.call_tool("pack_files", {
            "path": str(temp_dir)
        })
        
        # 应该能处理无效JSON文件而不崩溃
        # 具体行为取决于实现

    async def test_encoding_errors(self, mcp_client, temp_dir):
        """测试编码错误处理"""
        # 创建包含无效编码的文件
        binary_file = temp_dir / "binary.bin"
        binary_file.write_bytes(b'\xff\xfe\x00\x00invalid\x00utf8')
        
        result = await mcp_client.call_tool("pack_files", {
            "path": str(temp_dir)
        })
        
        # 应该能处理编码错误
        if result.data.get("success") is True:
            # 文件应该被跳过或特殊处理
            content = result.data.get("packed_files", {}).get("content", {})
            # 二进制文件通常被跳过


@pytest.mark.unit
@pytest.mark.asyncio
class TestResultFormatting:
    """结果格式化测试"""

    async def test_success_result_structure(self, mcp_client, sample_files_structure):
        """测试成功结果结构"""
        result = await mcp_client.call_tool("analyze_structure", {
            "path": str(sample_files_structure)
        })
        
        if result.data.get("success") is True:
            # 所有成功结果应该有一致的结构
            assert "success" in result.data
            assert result.data["success"] is True
            
            # 不应该有错误字段（或者为None/空）
            error = result.data.get("error")
            assert error is None or error == ""

    async def test_error_result_structure(self, mcp_client):
        """测试错误结果结构"""
        result = await mcp_client.call_tool("analyze_structure", {
            "path": "/definitely/nonexistent/path/12345"
        })
        
        # 错误结果应该有一致的结构
        assert result.data.get("success") is False
        assert "error" in result.data
        assert isinstance(result.data["error"], str)
        assert len(result.data["error"]) > 0

    async def test_metadata_consistency(self, mcp_client, sample_files_structure):
        """测试元数据一致性"""
        result = await mcp_client.call_tool("pack_files", {
            "path": str(sample_files_structure)
        })
        
        if result.data.get("success") is True:
            metadata = result.data.get("metadata", {})
            
            # 元数据应该有一致的字段
            required_fields = ["file_count", "total_size", "languages"]
            for field in required_fields:
                assert field in metadata
                
            # 数值应该合理
            assert metadata["file_count"] >= 0
            assert metadata["total_size"] >= 0
            assert isinstance(metadata["languages"], dict)


if __name__ == "__main__":
    # 运行单元测试
    pytest.main([__file__, "-v", "--tb=short", "-m", "unit"])