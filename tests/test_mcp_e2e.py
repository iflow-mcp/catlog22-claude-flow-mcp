#!/usr/bin/env python3
"""
MCP服务器端到端测试
P2优先级 - 测试完整用户场景和真实工作流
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


@pytest.mark.e2e
@pytest.mark.asyncio  
class TestCompleteUserJourney:
    """完整用户旅程测试"""

    async def test_new_user_onboarding_flow(self, mcp_client):
        """测试新用户入门流程"""
        # 步骤1: 用户首次调用init_mcp了解系统
        init_result = await mcp_client.call_tool("init_mcp")
        assert init_result.data.get("success") is True
        
        # 验证指南内容完整性
        assert "service_name" in init_result.data
        assert "tools" in init_result.data
        assert "scenarios" in init_result.data
        assert "quick_start" in init_result.data
        assert "examples" in init_result.data
        
        tools = init_result.data.get("tools", {})
        assert len(tools) >= 8  # 应该有所有核心工具
        
        # 步骤2: 用户查看可用场景
        list_result = await mcp_client.call_tool("list_scenarios")
        assert list_result.data.get("success") is True
        
        scenarios = list_result.data.get("scenarios", {})
        assert len(scenarios) > 0, "Should have available scenarios"
        
        # 步骤3: 用户了解特定场景详情
        scenario_name = list(scenarios.keys())[0]
        info_result = await mcp_client.call_tool("get_scenario_info", {
            "name": scenario_name
        })
        assert info_result.data.get("success") is True
        assert info_result.data.get("name") == scenario_name
        
        # 步骤4: 用户执行第一个分析
        analyze_result = await mcp_client.call_tool("analyze_structure", {
            "path": "."
        })
        assert analyze_result.data.get("success") is True
        
        # 用户旅程应该顺畅，每步都有清晰的指导

    async def test_code_review_complete_workflow(self, mcp_client, sample_files_structure):
        """测试完整代码审查工作流"""
        # 真实用户场景：对项目进行代码审查
        
        # 步骤1: 分析项目结构
        analyze_result = await mcp_client.call_tool("analyze_structure", {
            "path": str(sample_files_structure)
        })
        assert analyze_result.data.get("success") is True
        
        project_summary = analyze_result.data.get("summary", {})
        total_files = project_summary.get("total_files", 0)
        assert total_files > 0
        
        # 步骤2: 打包项目文件
        pack_result = await mcp_client.call_tool("pack_files", {
            "path": str(sample_files_structure)
        })
        assert pack_result.data.get("success") is True
        
        # 步骤3: 获取项目文档
        docs_result = await mcp_client.call_tool("pack_claude_md")
        # 文档可能不存在，这是正常的
        
        # 步骤4: 执行代码审查场景
        review_result = await mcp_client.call_tool("run_scenario", {
            "scenario_name": "code_review",
            "path": str(sample_files_structure),
            "dry_run": True  # 使用dry_run避免实际AI调用
        })
        
        if review_result.data.get("success") is True:
            # 检查审查结果完整性
            assert "execution_result" in review_result.data
            assert "context_variables" in review_result.data
            assert "execution_history" in review_result.data
            
            # 应该有执行统计
            assert "total_steps" in review_result.data
            assert "duration" in review_result.data
        else:
            # 如果失败，应该有清楚的错误原因
            assert "error" in review_result.data
            error_msg = review_result.data["error"]
            assert len(error_msg) > 0

    async def test_security_audit_workflow(self, mcp_client, sample_files_structure):
        """测试安全审计工作流"""
        # 真实用户场景：对项目进行安全审计
        
        # 步骤1: 先进行基础分析
        analyze_result = await mcp_client.call_tool("analyze_structure", {
            "path": str(sample_files_structure)
        })
        assert analyze_result.data.get("success") is True
        
        # 步骤2: 执行安全审计场景
        audit_result = await mcp_client.call_tool("run_scenario", {
            "scenario_name": "security_audit", 
            "path": str(sample_files_structure),
            "variables": {
                "focus": "critical_vulnerabilities",
                "depth": "comprehensive"
            },
            "dry_run": True
        })
        
        if audit_result.data.get("success") is True:
            # 安全审计应该有特定的输出结构
            context = audit_result.data.get("context_variables", {})
            assert "focus" in context
            assert context["focus"] == "critical_vulnerabilities"
        else:
            # 验证错误处理
            assert "error" in audit_result.data

    async def test_custom_workflow_creation_and_execution(self, mcp_client, sample_files_structure):
        """测试自定义工作流创建和执行"""
        # 真实用户场景：用户创建自定义分析流程
        
        # 用户设计的自定义工作流
        custom_workflow = [
            {
                "name": "project_overview",
                "type": "toolkit", 
                "method": "analyze_structure",
                "args": str(sample_files_structure)
            },
            {
                "name": "file_content",
                "type": "toolkit",
                "method": "pack_files",
                "args": str(sample_files_structure)
            },
            {
                "name": "documentation",
                "type": "toolkit",
                "method": "pack_claude_md"
            },
            {
                "name": "comprehensive_analysis",
                "type": "claude",
                "content": """请基于以下信息进行综合分析：

项目结构: [project_overview]
文件内容: [file_content] 
项目文档: [documentation]

请提供：
1. 项目架构评估
2. 代码质量分析
3. 改进建议""",
                "params": "--permission-mode plan --output-format markdown"
            },
            {
                "name": "summary_report",
                "type": "gemini",
                "content": "基于Claude的分析结果 [comprehensive_analysis.stdout]，生成执行摘要",
                "params": "-y --format json"
            }
        ]
        
        # 执行自定义工作流
        result = await mcp_client.call_tool("run_custom", {
            "steps": custom_workflow,
            "path": str(sample_files_structure),
            "variables": {
                "project_name": "Test Project",
                "analysis_type": "comprehensive"
            },
            "dry_run": True
        })
        
        if result.data.get("success") is True:
            # 验证工作流执行结果
            context = result.data.get("context_variables", {})
            
            # 应该有来自各个步骤的数据
            expected_vars = ["project_overview", "file_content", "project_name", "analysis_type"]
            for var in expected_vars:
                assert var in context, f"Missing context variable: {var}"
                
            # 检查执行历史
            history = result.data.get("execution_history", [])
            assert len(history) > 0

    async def test_error_handling_and_recovery_scenario(self, mcp_client):
        """测试错误处理和恢复场景"""
        # 真实用户场景：用户遇到错误并学会如何恢复
        
        # 步骤1: 用户尝试无效操作
        invalid_result = await mcp_client.call_tool("analyze_structure", {
            "path": "/completely/invalid/path/that/does/not/exist"
        })
        
        assert invalid_result.data.get("success") is False
        error_msg = invalid_result.data.get("error", "")
        assert len(error_msg) > 0
        
        # 错误消息应该有用且用户友好
        assert any(keyword in error_msg.lower() for keyword in 
                  ["not found", "invalid", "does not exist", "error"])
        
        # 步骤2: 用户尝试无效场景
        invalid_scenario = await mcp_client.call_tool("run_scenario", {
            "scenario_name": "nonexistent_scenario",
            "path": "."
        })
        
        assert invalid_scenario.data.get("success") is False
        assert "available_scenarios" in invalid_scenario.data
        
        # 应该提供可用选项帮助用户恢复
        available = invalid_scenario.data["available_scenarios"]
        assert isinstance(available, list)
        assert len(available) > 0
        
        # 步骤3: 用户使用有效场景恢复
        valid_scenario = available[0]
        recovery_result = await mcp_client.call_tool("run_scenario", {
            "scenario_name": valid_scenario,
            "path": ".",
            "dry_run": True
        })
        
        # 恢复操作应该成功
        if recovery_result.data.get("success") is True:
            assert "execution_result" in recovery_result.data


@pytest.mark.e2e
@pytest.mark.asyncio
class TestRealWorldScenarios:
    """真实世界场景测试"""

    async def test_large_project_analysis_pipeline(self, mcp_client, deep_directory_structure):
        """测试大型项目分析管道"""
        # 模拟分析大型开源项目的场景
        
        start_time = time.time()
        
        # 步骤1: 快速结构分析
        structure_result = await mcp_client.call_tool("analyze_structure", {
            "path": str(deep_directory_structure)
        })
        
        if structure_result.data.get("success") is True:
            total_files = structure_result.data.get("summary", {}).get("total_files", 0)
            
            # 步骤2: 基于文件数量决定分析策略
            if total_files > 100:
                # 大项目 - 使用采样分析
                sample_result = await mcp_client.call_tool("pack_files", {
                    "path": str(deep_directory_structure / "level_0")  # 只分析顶层
                })
                
                if sample_result.data.get("success") is True:
                    # 步骤3: 生成大项目报告
                    report_steps = [{
                        "name": "large_project_summary",
                        "type": "claude",
                        "content": f"大型项目分析 (共{total_files}个文件)：[基于采样分析生成概览]",
                        "params": "--permission-mode plan"
                    }]
                    
                    summary_result = await mcp_client.call_tool("run_custom", {
                        "steps": report_steps,
                        "dry_run": True
                    })
                    
                    assert summary_result.data.get("success") is True
            else:
                # 中小项目 - 完整分析
                full_result = await mcp_client.call_tool("pack_files", {
                    "path": str(deep_directory_structure)
                })
                # 根据实际情况处理结果
        
        end_time = time.time()
        analysis_duration = end_time - start_time
        
        # 分析应该在合理时间内完成
        assert analysis_duration < 60, f"Analysis took too long: {analysis_duration}s"

    async def test_team_code_review_workflow(self, mcp_client, sample_files_structure):
        """测试团队代码审查工作流"""
        # 模拟团队开发中的代码审查流程
        
        team_review_workflow = [
            {
                "name": "structure_analysis",
                "type": "toolkit",
                "method": "analyze_structure",
                "args": str(sample_files_structure)
            },
            {
                "name": "code_packaging",
                "type": "toolkit",
                "method": "pack_files", 
                "args": str(sample_files_structure)
            },
            {
                "name": "senior_review",
                "type": "claude",
                "content": """作为资深开发者，请审查：
结构: [structure_analysis]
代码: [code_packaging]

重点关注：
- 架构设计合理性
- 代码规范遵循
- 潜在性能问题
- 安全隐患""",
                "params": "--permission-mode plan --model claude-opus-4"
            },
            {
                "name": "security_specialist_review",
                "type": "claude",
                "content": """作为安全专家，基于代码内容进行安全审查：
代码分析: [code_packaging]

专注于：
- 输入验证
- 权限控制  
- 数据加密
- 常见漏洞""",
                "params": "--permission-mode plan"
            },
            {
                "name": "consolidation_report",
                "type": "gemini",
                "content": """整合审查结果：
资深开发者意见: [senior_review.stdout]
安全专家意见: [security_specialist_review.stdout]

生成：
1. 关键问题清单
2. 优先级建议
3. 行动计划""",
                "params": "-y --format markdown"
            }
        ]
        
        result = await mcp_client.call_tool("run_custom", {
            "steps": team_review_workflow,
            "path": str(sample_files_structure),
            "variables": {
                "review_type": "team_review",
                "urgency": "high"
            },
            "dry_run": True
        })
        
        if result.data.get("success") is True:
            # 验证团队审查工作流完整性
            context = result.data.get("context_variables", {})
            expected_steps = [
                "structure_analysis", "code_packaging", 
                "review_type", "urgency"
            ]
            
            for step in expected_steps:
                assert step in context
                
            # 执行历史应该记录所有步骤
            history = result.data.get("execution_history", [])
            assert len(history) >= 3  # 至少前3个工具包步骤

    async def test_continuous_integration_scenario(self, mcp_client, sample_files_structure):
        """测试持续集成场景"""
        # 模拟CI/CD管道中的代码质量检查
        
        ci_pipeline = [
            {
                "name": "pre_commit_check",
                "type": "toolkit",
                "method": "analyze_structure",
                "args": str(sample_files_structure)
            },
            {
                "name": "security_scan",
                "type": "claude",
                "content": "执行自动化安全扫描，检查常见漏洞模式",
                "params": "--permission-mode plan"
            },
            {
                "name": "quality_gate",
                "type": "claude", 
                "content": """质量门检查：
基于结构分析: [pre_commit_check]

检查项目：
- 代码覆盖率指标
- 复杂度控制
- 依赖安全性
- 文档完整性

返回: PASS/FAIL 和详细报告""",
                "params": "--permission-mode plan"
            },
            {
                "name": "ci_report",
                "type": "gemini",
                "content": """生成CI报告：
安全扫描: [security_scan.stdout]  
质量检查: [quality_gate.stdout]

格式：JSON报告，包含：
- overall_status: PASS/FAIL
- issues_found: []
- recommendations: []""",
                "params": "-y --format json"
            }
        ]
        
        result = await mcp_client.call_tool("run_custom", {
            "steps": ci_pipeline,
            "path": str(sample_files_structure),
            "variables": {
                "build_id": "ci-123",
                "branch": "main", 
                "commit": "abc123"
            },
            "dry_run": True
        })
        
        # CI管道应该能够处理并提供清晰的通过/失败状态
        if result.data.get("success") is True:
            context = result.data.get("context_variables", {})
            assert "build_id" in context
            assert "branch" in context
            assert "commit" in context


@pytest.mark.e2e
@pytest.mark.asyncio  
class TestMultiLanguageProjects:
    """多语言项目测试"""

    async def test_polyglot_project_analysis(self, mcp_client, sample_files_structure):
        """测试多语言项目分析"""
        # 模拟包含多种编程语言的项目
        
        # 分析项目结构
        analyze_result = await mcp_client.call_tool("analyze_structure", {
            "path": str(sample_files_structure)
        })
        
        if analyze_result.data.get("success") is True:
            summary = analyze_result.data.get("summary", {})
            languages = summary.get("languages", {})
            
            # 验证多语言检测
            assert len(languages) > 0
            
            # 常见语言应该被正确识别
            expected_extensions = [".py", ".js", ".json"]
            found_extensions = list(languages.keys())
            
            common_extensions = set(expected_extensions) & set(found_extensions) 
            assert len(common_extensions) > 0, f"Expected some common extensions, found: {found_extensions}"
            
            # 为多语言项目创建专门的分析工作流
            multilang_analysis = [{
                "name": "language_specific_analysis",
                "type": "claude",
                "content": f"""多语言项目分析：

检测到的语言：{languages}
文件分布：{summary}

请提供：
1. 各语言模块的架构评估
2. 跨语言集成分析
3. 技术栈一致性检查
4. 维护性建议""",
                "params": "--permission-mode plan"
            }]
            
            multilang_result = await mcp_client.call_tool("run_custom", {
                "steps": multilang_analysis,
                "path": str(sample_files_structure),
                "dry_run": True
            })
            
            assert multilang_result.data.get("success") is True


@pytest.mark.e2e
@pytest.mark.asyncio
class TestUserExperienceFlow:
    """用户体验流程测试"""

    async def test_help_and_guidance_system(self, mcp_client):
        """测试帮助和指导系统"""
        # 测试用户在遇到困难时的指导体验
        
        # 步骤1: 用户寻求帮助
        help_result = await mcp_client.call_tool("init_mcp")
        assert help_result.data.get("success") is True
        
        # 验证帮助内容的质量
        assert "quick_start" in help_result.data
        assert "examples" in help_result.data
        assert "troubleshooting" in help_result.data
        
        quick_start = help_result.data["quick_start"]
        assert "list_scenarios()" in quick_start
        assert "run_scenario" in quick_start
        
        # 步骤2: 用户查看示例
        examples = help_result.data.get("examples", [])
        assert len(examples) > 0
        
        for example in examples:
            assert "title" in example
            assert "description" in example
            assert "code" in example
            
        # 步骤3: 用户查看最佳实践
        best_practices = help_result.data.get("best_practices", "")
        assert len(best_practices) > 0
        assert "路径" in best_practices or "path" in best_practices.lower()
        
        # 步骤4: 用户查看故障排除
        troubleshooting = help_result.data.get("troubleshooting", "")
        assert len(troubleshooting) > 0
        assert "问题" in troubleshooting or "problem" in troubleshooting.lower()

    async def test_progressive_complexity_learning(self, mcp_client, sample_files_structure):
        """测试渐进式复杂度学习"""
        # 模拟用户从简单到复杂的学习路径
        
        # 阶段1: 基础操作
        basic_analyze = await mcp_client.call_tool("analyze_structure", {
            "path": str(sample_files_structure)
        })
        assert basic_analyze.data.get("success") is True
        
        # 阶段2: 简单场景
        simple_scenario = await mcp_client.call_tool("run_scenario", {
            "scenario_name": "code_review",
            "path": str(sample_files_structure),
            "dry_run": True
        })
        
        if simple_scenario.data.get("success") is True:
            # 阶段3: 带参数的高级场景
            advanced_scenario = await mcp_client.call_tool("run_scenario", {
                "scenario_name": "code_review",
                "path": str(sample_files_structure),
                "variables": {
                    "focus": "architecture",
                    "depth": "detailed"
                },
                "debug": True,
                "dry_run": True
            })
            
            if advanced_scenario.data.get("success") is True:
                # 阶段4: 自定义工作流
                custom_workflow = [{
                    "name": "custom_analysis",
                    "type": "claude",
                    "content": "执行自定义分析基于用户学习进度",
                    "params": "--permission-mode plan"
                }]
                
                custom_result = await mcp_client.call_tool("run_custom", {
                    "steps": custom_workflow,
                    "path": str(sample_files_structure),
                    "dry_run": True
                })
                
                # 用户应该能够成功完成整个学习路径
                assert custom_result.data.get("success") is True

    async def test_comprehensive_project_onboarding(self, mcp_client, sample_files_structure):
        """测试完整项目入门"""
        # 模拟新团队成员了解项目的完整流程
        
        onboarding_steps = []
        
        # 步骤1: 项目概览
        overview_result = await mcp_client.call_tool("analyze_structure", {
            "path": str(sample_files_structure)
        })
        assert overview_result.data.get("success") is True
        onboarding_steps.append("项目结构了解")
        
        # 步骤2: 文档收集
        docs_result = await mcp_client.call_tool("pack_claude_md")
        # 文档可能不存在，记录状态
        if docs_result.data.get("success") is True:
            onboarding_steps.append("项目文档获取")
        else:
            onboarding_steps.append("文档缺失 - 需要创建")
        
        # 步骤3: 代码理解
        code_result = await mcp_client.call_tool("pack_files", {
            "path": str(sample_files_structure)
        })
        if code_result.data.get("success") is True:
            onboarding_steps.append("代码内容分析")
        
        # 步骤4: 生成入门报告
        onboarding_report = [{
            "name": "new_member_guide",
            "type": "claude", 
            "content": f"""为新团队成员生成项目入门指南：

已完成步骤：{onboarding_steps}

请提供：
1. 项目架构概览
2. 关键代码模块说明  
3. 开发环境设置指南
4. 第一个任务建议""",
            "params": "--permission-mode plan --output-format markdown"
        }]
        
        guide_result = await mcp_client.call_tool("run_custom", {
            "steps": onboarding_report,
            "path": str(sample_files_structure),
            "variables": {
                "new_member": "true",
                "team": "development"
            },
            "dry_run": True
        })
        
        # 入门流程应该完整且有用
        assert guide_result.data.get("success") is True
        context = guide_result.data.get("context_variables", {})
        assert "new_member" in context
        assert len(onboarding_steps) >= 2  # 至少完成基本步骤


if __name__ == "__main__":
    # 运行端到端测试
    pytest.main([__file__, "-v", "--tb=short", "-m", "e2e"])