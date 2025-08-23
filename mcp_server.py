#!/usr/bin/env python3
"""
Claude Flow MCP 服务器
将 claude_flow 工作流系统封装为 MCP (Model Context Protocol) 服务

提供的工具：
- run_scenario: 执行预定义场景  
- run_workflow: 执行复杂工作流
- run_custom: 执行自定义步骤
- analyze_structure: 分析代码结构
- pack_files: 打包文件内容
- pack_claude_md: 打包 Claude.md 文件
- list_scenarios: 列出可用场景
- get_scenario_info: 获取场景详细信息

使用方法：
1. 直接运行: python mcp_server.py
2. 使用 fastmcp CLI: fastmcp run mcp_server.py
3. HTTP 模式: python mcp_server.py --http --port 8000
"""

import json
import sys
import argparse
from pathlib import Path
from typing import Dict, Any, List, Optional, Union
import asyncio
import time

from fastmcp import FastMCP

# 导入现有组件
from claude_toolkit import ClaudeToolkit
from core.engine import WorkflowEngine
from core.container import get_container, configure_container
from core.logger import configure_logging, get_logger
from core.errors import FlowError
from core.output_formatter import OutputFormatter


# 初始化 MCP 服务器
mcp = FastMCP(
    name="Claude Flow Workflow System",
    instructions="""
    Claude Flow 是一个强大的工作流系统，提供代码分析、文档处理和自动化执行功能。

    主要功能：
    - 执行预定义的分析场景（代码审查、安全审计、性能分析等）
    - 运行复杂的多步骤工作流
    - 自定义工作流步骤执行
    - 代码结构分析和文件打包
    - 支持多种执行器（Claude、Gemini等）

    使用建议：
    1. 使用 list_scenarios 查看所有可用场景
    2. 使用 get_scenario_info 了解特定场景的详细信息
    3. 使用 run_scenario 执行预定义场景
    4. 使用 analyze_structure 分析代码结构
    5. 使用 pack_files 打包文件内容以供分析
    """
)


def load_scenarios() -> Dict[str, Any]:
    """加载场景配置"""
    scenarios_file = Path(__file__).parent / 'scenarios.json'
    try:
        with open(scenarios_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def load_workflows() -> Dict[str, Any]:
    """加载工作流配置"""
    workflows_file = Path(__file__).parent / 'workflows.json'
    try:
        with open(workflows_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def load_config() -> Dict[str, Any]:
    """加载系统配置"""
    config_file = Path(__file__).parent / 'config.json'
    default_config = {
        "storage": {"type": "memory"},
        "variables": {"agent_config_path": "agent.json"},
        "executors": [
            {"type": "claude"},
            {"type": "gemini"},
            {"type": "system"}
        ],
        "plugins": [],
        "middleware": [],
        "retry_policy": {"max_retries": 0, "backoff": 1.0}
    }
    
    try:
        if config_file.exists():
            with open(config_file, 'r', encoding='utf-8') as f:
                user_config = json.load(f)
                default_config.update(user_config)
    except Exception:
        pass
    
    return default_config


@mcp.tool
def run_scenario(
    scenario_name: str,
    path: str = ".",
    variables: Optional[Dict[str, str]] = None,
    target_path: Optional[str] = None,
    dry_run: bool = False,
    debug: bool = False
) -> Dict[str, Any]:
    """
    执行预定义场景
    
    Args:
        scenario_name: 场景名称（如 'code_review', 'security_audit'）
        path: 分析路径，默认为当前目录
        variables: 自定义变量字典
        target_path: 目标路径（如果需要）
        dry_run: 仅显示执行计划，不实际执行
        debug: 启用调试模式，显示详细输出（默认False）
        
    Returns:
        Dict containing execution results, context variables, and metadata
    """
    try:
        # 创建输出格式化器
        formatter = OutputFormatter(debug=debug)
        
        # 配置日志
        configure_logging(debug=debug, verbose=debug)
        logger = get_logger()
        logger.set_context(component='mcp_server')
        
        # 加载场景
        scenarios = load_scenarios()
        if scenario_name not in scenarios:
            return {
                "success": False,
                "error": f"Scenario '{scenario_name}' not found",
                "available_scenarios": list(scenarios.keys())
            }
        
        # 加载配置
        config = load_config()
        configure_container(config)
        
        # 创建模拟参数对象
        class MockArgs:
            def __init__(self):
                self.path = path
                self.target = target_path
                self.var = []
                if variables:
                    for key, value in variables.items():
                        self.var.append(f"{key}={value}")
        
        mock_args = MockArgs()
        
        # 创建工作流引擎
        engine = WorkflowEngine()
        
        # 设置变量
        engine_vars = {'input_path': path}
        if target_path:
            engine_vars['target_path'] = target_path
        if variables:
            engine_vars.update(variables)
        engine.set_variables(engine_vars)
        
        # 创建工具包
        toolkit = ClaudeToolkit(vars(mock_args))
        
        # 加载场景
        scenario_dict = scenarios[scenario_name]
        engine.load_scenario(scenario_dict, toolkit)
        
        # 执行
        result = engine.execute(dry_run=dry_run)
        
        # 构建结果
        full_result = {
            "success": result.get('success', False),
            "scenario_name": scenario_name,
            "execution_result": result,
            "context_variables": result.get('context', {}),
            "execution_history": result.get('history', []),
            "duration": result.get('duration', 0),
            "total_steps": result.get('total_steps', 0),
            "successful_steps": result.get('successful_steps', 0),
            "failed_steps": result.get('failed_steps', 0)
        }
        
        # 使用格式化器处理输出
        return formatter.format_result(full_result, include_metadata=debug)
        
    except Exception as e:
        logger = get_logger()
        logger.error(f"Error executing scenario {scenario_name}: {e}")
        
        # 格式化错误结果
        error_result = {
            "success": False,
            "error": str(e),
            "scenario_name": scenario_name
        }
        
        # 使用格式化器处理错误输出
        formatter = OutputFormatter(debug=debug)
        return formatter.format_result(error_result, include_metadata=debug)


@mcp.tool
def run_workflow(
    workflow_name: str,
    path: str = ".",
    variables: Optional[Dict[str, str]] = None,
    target_path: Optional[str] = None,
    dry_run: bool = False,
    debug: bool = False
) -> Dict[str, Any]:
    """
    执行复杂工作流
    
    Args:
        workflow_name: 工作流名称
        path: 分析路径，默认为当前目录
        variables: 自定义变量字典
        target_path: 目标路径（如果需要）
        dry_run: 仅显示执行计划，不实际执行
        debug: 启用调试模式，显示详细输出（默认False）
        
    Returns:
        Dict containing execution results and metadata
    """
    try:
        # 创建输出格式化器
        formatter = OutputFormatter(debug=debug)
        
        # 配置日志
        configure_logging(debug=debug, verbose=debug)
        logger = get_logger()
        logger.set_context(component='mcp_server')
        
        # 加载工作流
        workflows = load_workflows()
        if workflow_name not in workflows:
            return {
                "success": False,
                "error": f"Workflow '{workflow_name}' not found",
                "available_workflows": list(workflows.keys())
            }
        
        # 加载配置
        config = load_config()
        configure_container(config)
        
        # 创建模拟参数对象
        class MockArgs:
            def __init__(self):
                self.path = path
                self.target = target_path
                self.var = []
                if variables:
                    for key, value in variables.items():
                        self.var.append(f"{key}={value}")
        
        mock_args = MockArgs()
        
        # 创建工作流引擎
        engine = WorkflowEngine()
        
        # 设置变量
        engine_vars = {'input_path': path}
        if target_path:
            engine_vars['target_path'] = target_path
        if variables:
            engine_vars.update(variables)
        engine.set_variables(engine_vars)
        
        # 创建工具包
        toolkit = ClaudeToolkit(vars(mock_args))
        
        # 加载工作流
        workflow_dict = workflows[workflow_name]
        engine.load_workflow(workflow_dict, toolkit)
        
        # 执行
        result = engine.execute(dry_run=dry_run)
        
        # 构建结果
        full_result = {
            "success": result.get('success', False),
            "workflow_name": workflow_name,
            "execution_result": result,
            "context_variables": result.get('context', {}),
            "execution_history": result.get('history', []),
            "duration": result.get('duration', 0)
        }
        
        # 使用格式化器处理输出
        return formatter.format_result(full_result, include_metadata=debug)
        
    except Exception as e:
        logger = get_logger()
        logger.error(f"Error executing workflow {workflow_name}: {e}")
        
        # 格式化错误结果
        error_result = {
            "success": False,
            "error": str(e),
            "workflow_name": workflow_name
        }
        
        # 使用格式化器处理错误输出
        formatter = OutputFormatter(debug=debug)
        return formatter.format_result(error_result, include_metadata=debug)


@mcp.tool
def run_custom(
    steps: List[Dict[str, str]],
    path: str = ".",
    variables: Optional[Dict[str, str]] = None,
    dry_run: bool = False,
    debug: bool = False
) -> Dict[str, Any]:
    """
    执行自定义步骤序列
    
    Args:
        steps: 步骤列表，每个步骤包含 name, type, content 等字段
        path: 工作路径
        variables: 自定义变量
        dry_run: 仅显示执行计划
        debug: 启用调试模式，显示详细输出（默认False）
        
    Returns:
        Dict containing execution results
        
    Example:
        steps = [
            {"name": "analyze", "type": "toolkit", "method": "analyze_structure"},
            {"name": "review", "type": "claude", "content": "Review: [analyze]", "params": "--permission-mode plan"}
        ]
    """
    try:
        # 创建输出格式化器
        formatter = OutputFormatter(debug=debug)
        
        # 配置日志
        configure_logging(debug=debug, verbose=debug)
        logger = get_logger()
        logger.set_context(component='mcp_server')
        
        if not steps:
            return {"success": False, "error": "No steps provided"}
        
        # 加载配置
        config = load_config()
        configure_container(config)
        
        # 创建模拟参数对象
        class MockArgs:
            def __init__(self):
                self.path = path
                self.var = []
                if variables:
                    for key, value in variables.items():
                        self.var.append(f"{key}={value}")
        
        mock_args = MockArgs()
        
        # 创建工作流引擎
        engine = WorkflowEngine()
        
        # 设置变量
        engine_vars = {'input_path': path}
        if variables:
            engine_vars.update(variables)
        engine.set_variables(engine_vars)
        
        # 创建工具包
        toolkit = ClaudeToolkit(vars(mock_args))
        
        # 构建场景字典
        scenario_dict = {}
        for step in steps:
            step_name = step.get('name', f'step_{len(scenario_dict)}')
            step_type = step.get('type', 'toolkit')
            
            if step_type == 'toolkit':
                # 工具包方法调用
                method = step.get('method', 'analyze_structure')
                args = step.get('args', '')
                scenario_dict[step_name] = f"{method}:{args}" if args else method
            else:
                # CLI 执行器调用
                scenario_dict[step_name] = {
                    'executor': step_type,
                    'content': step.get('content', ''),
                    'params': step.get('params', '')
                }
        
        # 加载并执行场景
        engine.load_scenario(scenario_dict, toolkit)
        result = engine.execute(dry_run=dry_run)
        
        # 构建结果
        full_result = {
            "success": result.get('success', False),
            "custom_steps": steps,
            "execution_result": result,
            "context_variables": result.get('context', {}),
            "execution_history": result.get('history', []),
            "duration": result.get('duration', 0)
        }
        
        # 使用格式化器处理输出
        return formatter.format_result(full_result, include_metadata=debug)
        
    except Exception as e:
        logger = get_logger()
        logger.error(f"Error executing custom steps: {e}")
        
        # 格式化错误结果
        error_result = {
            "success": False,
            "error": str(e),
            "steps": steps
        }
        
        # 使用格式化器处理错误输出
        formatter = OutputFormatter(debug=debug)
        return formatter.format_result(error_result, include_metadata=debug)


@mcp.tool
def analyze_structure(path: str = ".", debug: bool = False) -> Dict[str, Any]:
    """
    分析代码结构，支持 .gitignore 过滤
    
    Args:
        path: 要分析的路径
        debug: 启用调试模式，显示详细输出（默认False）
        
    Returns:
        Dict containing file structure analysis with line counts and language statistics
    """
    try:
        # 创建输出格式化器
        formatter = OutputFormatter(debug=debug)
        
        toolkit = ClaudeToolkit({'path': path})
        result = toolkit.analyze_structure(path)
        
        # 构建结果
        full_result = {
            "success": True,
            "path": path,
            "analysis": result,
            "summary": {
                "total_files": result['summary']['total_files'],
                "total_lines": result['summary']['total_lines'],
                "languages": result['summary']['languages']
            }
        }
        
        # 使用格式化器处理输出
        return formatter.format_result(full_result, include_metadata=debug)
        
    except Exception as e:
        # 格式化错误结果
        error_result = {
            "success": False,
            "error": str(e),
            "path": path
        }
        
        # 使用格式化器处理错误输出
        formatter = OutputFormatter(debug=debug)
        return formatter.format_result(error_result, include_metadata=debug)


@mcp.tool  
def pack_files(path: str = ".", debug: bool = False) -> Dict[str, Any]:
    """
    打包指定路径的文件内容，支持 .gitignore 过滤
    
    Args:
        path: 要打包的路径
        debug: 启用调试模式，显示详细输出（默认False）
        
    Returns:
        Dict containing packed file contents and metadata
    """
    try:
        # 创建输出格式化器
        formatter = OutputFormatter(debug=debug)
        
        toolkit = ClaudeToolkit({'path': path})
        result = toolkit.pack_files(path)
        
        # 构建结果
        full_result = {
            "success": True,
            "path": path,
            "packed_files": result,
            "metadata": {
                "file_count": result['metadata']['file_count'],
                "total_size": result['metadata']['total_size'],
                "languages": result['metadata']['languages']
            }
        }
        
        # 使用格式化器处理输出
        return formatter.format_result(full_result, include_metadata=debug)
        
    except Exception as e:
        # 格式化错误结果
        error_result = {
            "success": False,
            "error": str(e),
            "path": path
        }
        
        # 使用格式化器处理错误输出
        formatter = OutputFormatter(debug=debug)
        return formatter.format_result(error_result, include_metadata=debug)


@mcp.tool
def pack_claude_md(debug: bool = False) -> Dict[str, Any]:
    """
    打包工作空间中的所有 Claude.md 文件内容
    
    Args:
        debug: 启用调试模式，显示详细输出（默认False）
    
    Returns:
        Dict containing packed Claude.md files and metadata
    """
    try:
        # 创建输出格式化器
        formatter = OutputFormatter(debug=debug)
        
        toolkit = ClaudeToolkit()
        result = toolkit.pack_claude_md()
        
        # 构建结果
        full_result = {
            "success": True,
            "claude_docs": result,
            "metadata": {
                "file_count": result['metadata']['file_count'],
                "total_size": result['metadata']['total_size']
            }
        }
        
        # 使用格式化器处理输出
        return formatter.format_result(full_result, include_metadata=debug)
        
    except Exception as e:
        # 格式化错误结果
        error_result = {
            "success": False,
            "error": str(e)
        }
        
        # 使用格式化器处理错误输出
        formatter = OutputFormatter(debug=debug)
        return formatter.format_result(error_result, include_metadata=debug)


@mcp.tool
def list_scenarios(debug: bool = False) -> Dict[str, Any]:
    """
    列出所有可用的预定义场景
    
    Args:
        debug: 启用调试模式，显示详细输出（默认False）
    
    Returns:
        Dict containing all available scenarios with descriptions
    """
    try:
        # 创建输出格式化器
        formatter = OutputFormatter(debug=debug)
        
        scenarios = load_scenarios()
        workflows = load_workflows()
        
        scenario_info = {}
        for name, config in scenarios.items():
            steps = list(config.keys())
            scenario_info[name] = {
                "type": "scenario",
                "step_count": len(steps),
                "steps": steps[:5],  # 只显示前5个步骤
                "has_more_steps": len(steps) > 5
            }
        
        workflow_info = {}
        for name, config in workflows.items():
            workflow_info[name] = {
                "type": "workflow", 
                "description": config.get('description', 'No description'),
                "step_count": len(config.get('steps', []))
            }
        
        # 构建结果
        full_result = {
            "success": True,
            "scenarios": scenario_info,
            "workflows": workflow_info,
            "total_scenarios": len(scenarios),
            "total_workflows": len(workflows)
        }
        
        # 使用格式化器处理输出
        return formatter.format_result(full_result, include_metadata=debug)
        
    except Exception as e:
        # 格式化错误结果
        error_result = {
            "success": False,
            "error": str(e)
        }
        
        # 使用格式化器处理错误输出
        formatter = OutputFormatter(debug=debug)
        return formatter.format_result(error_result, include_metadata=debug)


@mcp.tool  
def get_scenario_info(name: str, debug: bool = False) -> Dict[str, Any]:
    """
    获取特定场景或工作流的详细信息
    
    Args:
        name: 场景或工作流名称
        debug: 启用调试模式，显示详细输出（默认False）
        
    Returns:
        Dict containing detailed scenario/workflow information
    """
    try:
        # 创建输出格式化器
        formatter = OutputFormatter(debug=debug)
        
        scenarios = load_scenarios()
        workflows = load_workflows()
        
        result = None
        if name in scenarios:
            config = scenarios[name]
            result = {
                "success": True,
                "name": name,
                "type": "scenario",
                "configuration": config,
                "steps": list(config.keys()),
                "step_details": {
                    step_name: {
                        "type": "toolkit" if isinstance(step_config, str) else "executor",
                        "config": step_config
                    }
                    for step_name, step_config in config.items()
                }
            }
        elif name in workflows:
            config = workflows[name]
            result = {
                "success": True,
                "name": name,
                "type": "workflow",
                "configuration": config,
                "description": config.get('description', 'No description'),
                "steps": config.get('steps', [])
            }
        else:
            result = {
                "success": False,
                "error": f"Scenario or workflow '{name}' not found",
                "available_scenarios": list(scenarios.keys()),
                "available_workflows": list(workflows.keys())
            }
        
        # 使用格式化器处理输出
        return formatter.format_result(result, include_metadata=debug)
        
    except Exception as e:
        # 格式化错误结果
        error_result = {
            "success": False,
            "error": str(e),
            "name": name
        }
        
        # 使用格式化器处理错误输出
        formatter = OutputFormatter(debug=debug)
        return formatter.format_result(error_result, include_metadata=debug)


@mcp.tool
def init_mcp(debug: bool = False) -> Dict[str, Any]:
    """
    初始化 Claude Flow MCP 服务并返回详细使用指南
    
    这是开始使用 Claude Flow MCP 服务的入口点。
    调用此方法获取所有可用功能的完整说明、场景列表和使用示例。
    
    Args:
        debug: 启用调试模式，显示详细输出（默认False）
    
    Returns:
        包含完整使用指南、工具列表、场景说明和示例的详细字典
    """
    try:
        # 创建输出格式化器
        formatter = OutputFormatter(debug=debug)
        
        # 动态加载场景和工作流
        scenarios = load_scenarios()
        workflows = load_workflows()
        
        # 工具详细信息
        tools_info = {
            "run_scenario": {
                "description": "执行预定义的分析场景，如代码审查、安全审计、性能分析等",
                "parameters": {
                    "scenario_name": "场景名称（必需）- 如 'code_review', 'security_audit'",
                    "path": "分析路径（默认当前目录）- 如 './src', './app'",
                    "variables": "自定义变量字典（可选）- 如 {'focus': 'security'}",
                    "target_path": "目标输出路径（可选）",
                    "dry_run": "仅显示执行计划，不实际执行（默认false）"
                },
                "example": '''run_scenario(
    scenario_name="code_review",
    path="./src",
    variables={"focus": "security", "detail": "comprehensive"}
)''',
                "use_cases": ["全面代码审查", "安全漏洞检测", "性能瓶颈分析", "测试覆盖率评估"]
            },
            
            "run_workflow": {
                "description": "执行复杂的多步骤工作流，支持条件执行和并行处理",
                "parameters": {
                    "workflow_name": "工作流名称（必需）",
                    "path": "工作路径（默认当前目录）",
                    "variables": "工作流变量字典（可选）",
                    "target_path": "输出路径（可选）",
                    "dry_run": "预演模式（默认false）"
                },
                "example": '''run_workflow(
    workflow_name="comprehensive_analysis",
    path="./project",
    variables={"depth": "deep", "format": "report"}
)''',
                "use_cases": ["复杂项目分析", "多阶段处理", "条件分支执行", "自动化流水线"]
            },
            
            "run_custom": {
                "description": "执行自定义步骤序列，灵活组合工具包方法和AI分析器",
                "parameters": {
                    "steps": "步骤列表（必需）- 包含name, type, content等字段",
                    "path": "工作路径（默认当前目录）",
                    "variables": "自定义变量（可选）",
                    "dry_run": "仅显示计划（默认false）"
                },
                "example": '''run_custom(
    steps=[
        {"name": "analyze", "type": "toolkit", "method": "analyze_structure"},
        {"name": "review", "type": "claude", "content": "分析结果: [analyze]", "params": "--permission-mode plan"}
    ],
    path="./src"
)''',
                "use_cases": ["自定义分析流程", "混合AI处理", "特殊需求场景", "实验性工作流"]
            },
            
            "analyze_structure": {
                "description": "分析代码结构，统计文件信息，支持.gitignore过滤",
                "parameters": {
                    "path": "分析路径（默认当前目录）- 支持文件或目录"
                },
                "example": '''analyze_structure(path="./src")''',
                "use_cases": ["项目概览", "代码统计", "语言分布分析", "文件结构了解"],
                "returns": "文件列表、行数统计、语言分布、总体信息"
            },
            
            "pack_files": {
                "description": "打包指定路径的文件内容，自动过滤大文件和忽略文件",
                "parameters": {
                    "path": "打包路径（默认当前目录）- 文件或目录"
                },
                "example": '''pack_files(path="./components")''',
                "use_cases": ["代码内容获取", "AI分析准备", "文件内容整理", "批量文件处理"],
                "returns": "文件内容字典、元数据、统计信息"
            },
            
            "pack_claude_md": {
                "description": "收集工作空间中所有Claude.md文件的内容",
                "parameters": "无参数",
                "example": '''pack_claude_md()''',
                "use_cases": ["项目文档收集", "Claude配置获取", "文档内容整理"],
                "returns": "Claude.md文件列表和内容"
            },
            
            "list_scenarios": {
                "description": "列出所有可用的预定义场景和工作流信息",
                "parameters": "无参数",
                "example": '''list_scenarios()''',
                "use_cases": ["功能探索", "场景选择", "能力了解"],
                "returns": "场景列表、工作流信息、统计数据"
            },
            
            "get_scenario_info": {
                "description": "获取特定场景或工作流的详细配置信息",
                "parameters": {
                    "name": "场景或工作流名称（必需）"
                },
                "example": '''get_scenario_info(name="code_review")''',
                "use_cases": ["场景了解", "配置查看", "步骤分析"],
                "returns": "详细配置、步骤列表、参数说明"
            }
        }
        
        # 生成场景详情
        scenario_details = {}
        for name, config in scenarios.items():
            steps = list(config.keys())
            scenario_details[name] = {
                "description": _get_scenario_description(name),
                "step_count": len(steps),
                "steps": steps,
                "primary_focus": _get_scenario_focus(name),
                "complexity": "简单" if len(steps) <= 3 else "中等" if len(steps) <= 6 else "复杂",
                "estimated_time": _estimate_scenario_time(len(steps)),
                "example_usage": f'''run_scenario(scenario_name="{name}", path="./src")'''
            }
        
        # 生成工作流详情
        workflow_details = {}
        for name, config in workflows.items():
            workflow_steps = config.get('steps', [])
            workflow_details[name] = {
                "description": config.get('description', '复杂的多步骤工作流'),
                "step_count": len(workflow_steps),
                "complexity": "高级",
                "features": ["条件执行", "并行处理", "错误恢复"],
                "example_usage": f'''run_workflow(workflow_name="{name}", path="./project")'''
            }
        
        # 快速开始指南
        quick_start = """
# Claude Flow MCP 服务使用指南

## 快速开始

### 1. 查看所有可用功能
```python
list_scenarios()  # 查看所有场景和工作流
```

### 2. 执行常用分析场景
```python
# 代码审查（最常用）
run_scenario(scenario_name="code_review", path="./src")

# 安全审计
run_scenario(scenario_name="security_audit", path=".")

# 性能分析
run_scenario(scenario_name="performance_analysis", path="./app")
```

### 3. 基础代码分析
```python
# 分析项目结构
analyze_structure(path="./src")

# 打包文件内容
pack_files(path="./components")
```

### 4. 自定义工作流
```python
run_custom(
    steps=[
        {"name": "struct", "type": "toolkit", "method": "analyze_structure"},
        {"name": "review", "type": "claude", "content": "分析: [struct]"}
    ],
    path="./src"
)
```

## 选择建议

- **新手用户**: 从 `list_scenarios()` 开始，选择 `code_review`
- **安全关注**: 使用 `security_audit` 场景
- **性能优化**: 使用 `performance_analysis` 场景  
- **文档检查**: 使用 `documentation_review` 场景
- **自定义需求**: 使用 `run_custom` 构建专属流程
"""
        
        # 使用示例
        examples = [
            {
                "title": "项目初始化分析",
                "description": "对新项目进行全面的初始分析",
                "code": '''# 1. 先了解项目结构
structure = analyze_structure(path=".")

# 2. 根据项目大小选择场景
if structure["summary"]["total_files"] < 50:
    run_scenario(scenario_name="comprehensive_analysis", path=".")
else:
    run_scenario(scenario_name="code_review", path="./src")'''
            },
            {
                "title": "安全审计流程",
                "description": "执行完整的安全检查流程",
                "code": '''# 1. 基础安全审计
security_result = run_scenario(scenario_name="security_audit", path=".")

# 2. 如果发现问题，深入分析配置文件
pack_files(path="./config")'''
            },
            {
                "title": "自定义分析流程",
                "description": "创建个性化的代码分析流程",
                "code": '''run_custom(
    steps=[
        {"name": "files", "type": "toolkit", "method": "analyze_structure"},
        {"name": "source", "type": "toolkit", "method": "pack_files", "args": "./src"},
        {"name": "docs", "type": "toolkit", "method": "pack_claude_md"},
        {"name": "analysis", "type": "claude", 
         "content": "基于以下信息进行分析:\\n结构: [files]\\n代码: [source]\\n文档: [docs]",
         "params": "--permission-mode plan --model claude-opus-4"}
    ],
    path="."
)'''
            }
        ]
        
        # 最佳实践
        best_practices = """
## 最佳实践

### 路径使用
- 推荐使用相对路径: `./src`, `./app`  
- 推荐指定具体目录: `./components/ui`
- 避免使用根路径: `/`, `C:\\`

### 场景选择
- **日常使用**: code_review (全面且平衡)
- **安全重点**: security_audit  
- **性能关注**: performance_analysis
- **文档检查**: documentation_review

### 参数设置
- 使用 `dry_run=True` 预览执行计划
- 通过 `variables` 传递自定义参数
- 设置 `target_path` 指定输出位置

### 错误处理
- 检查返回的 `success` 字段
- 查看 `error` 信息了解问题
- 使用 `get_scenario_info()` 了解场景详情
"""
        
        # 故障排除
        troubleshooting = """
## 故障排除

### 常见问题

1. **场景未找到**
   ```python
   # 查看所有可用场景
   scenarios = list_scenarios()
   print(scenarios["scenarios"].keys())
   ```

2. **路径不存在**
   ```python
   # 检查路径是否正确
   analyze_structure(path="./src")  # 先测试路径
   ```

3. **权限错误**
   - 确保对目标路径有读取权限
   - 检查文件是否被其他程序占用

4. **内存或超时问题**
   - 对大型项目使用更具体的路径
   - 使用 `dry_run=True` 先查看执行计划

### 调试模式
- 设置环境变量 `CLAUDE_FLOW_DEBUG=1`
- 查看详细的执行日志
"""

        # 构建完整结果
        full_result = {
            "success": True,
            "service_name": "Claude Flow Workflow System",
            "version": "2.1.0",
            "total_tools": len(tools_info),
            "total_scenarios": len(scenarios),
            "total_workflows": len(workflows),
            
            "quick_start": quick_start.strip(),
            
            "tools": tools_info,
            
            "scenarios": scenario_details,
            
            "workflows": workflow_details,
            
            "examples": examples,
            
            "best_practices": best_practices.strip(),
            
            "troubleshooting": troubleshooting.strip(),
            
            "recommended_flow": [
                "1. 调用 init_mcp() 查看此指南",
                "2. 使用 list_scenarios() 浏览可用场景", 
                "3. 选择合适场景执行 run_scenario()",
                "4. 根据需要使用 analyze_structure() 等工具",
                "5. 对于复杂需求使用 run_custom() 自定义流程"
            ],
            
            "quick_reference": {
                "最常用": ["run_scenario", "analyze_structure", "list_scenarios"],
                "代码分析": ["code_review", "performance_analysis", "test_coverage"],
                "安全相关": ["security_audit", "dependency_analysis"],
                "文档相关": ["documentation_review", "pack_claude_md"],
                "自定义": ["run_custom", "get_scenario_info"]
            }
        }
        
        # 使用格式化器处理输出
        return formatter.format_result(full_result, include_metadata=debug)
        
    except Exception as e:
        # 格式化错误结果
        error_result = {
            "success": False,
            "error": f"初始化失败: {str(e)}",
            "fallback_guide": "请使用 list_scenarios() 查看可用功能"
        }
        
        # 使用格式化器处理错误输出
        formatter = OutputFormatter(debug=debug)
        return formatter.format_result(error_result, include_metadata=debug)


def _get_scenario_description(scenario_name: str) -> str:
    """获取场景描述"""
    descriptions = {
        "code_review": "全面的代码质量审查，检查架构、安全性、性能和可维护性",
        "security_audit": "深度安全审计，检测潜在漏洞和安全风险",
        "performance_analysis": "性能分析和优化建议，识别瓶颈和改进机会",
        "test_coverage": "测试覆盖率评估和测试质量分析",
        "documentation_review": "文档质量评估和改进建议",
        "dependency_analysis": "依赖包分析和安全漏洞检查",
        "comprehensive_analysis": "综合性项目分析，适合项目整体评估",
        "quick_scan": "快速代码扫描，适合日常检查",
        "refactoring_analysis": "重构分析和代码改进建议",
        "api_analysis": "API设计和文档分析",
        "database_review": "数据库设计和查询优化分析",
        "frontend_analysis": "前端代码和UI/UX分析",
        "backend_analysis": "后端服务和架构分析",
        "deployment_review": "部署配置和DevOps分析",
        "monitoring_setup": "监控和日志配置分析",
        "scalability_assessment": "可扩展性和高可用性评估"
    }
    return descriptions.get(scenario_name, f"{scenario_name} 分析场景")


def _get_scenario_focus(scenario_name: str) -> str:
    """获取场景主要关注点"""
    focus_areas = {
        "code_review": "代码质量",
        "security_audit": "安全性",
        "performance_analysis": "性能优化",
        "test_coverage": "测试质量",
        "documentation_review": "文档完善",
        "dependency_analysis": "依赖安全",
        "comprehensive_analysis": "全面评估",
        "quick_scan": "快速检查",
        "refactoring_analysis": "代码重构",
        "api_analysis": "API设计",
        "database_review": "数据库优化",
        "frontend_analysis": "前端质量",
        "backend_analysis": "后端架构",
        "deployment_review": "部署配置",
        "monitoring_setup": "监控体系",
        "scalability_assessment": "扩展能力"
    }
    return focus_areas.get(scenario_name, "专项分析")


def _estimate_scenario_time(step_count: int) -> str:
    """估算场景执行时间"""
    if step_count <= 3:
        return "1-3分钟"
    elif step_count <= 6:
        return "3-8分钟" 
    else:
        return "8-15分钟"


def main():
    """主函数，支持命令行参数"""
    parser = argparse.ArgumentParser(description='Claude Flow MCP Server')
    parser.add_argument('--http', action='store_true', 
                       help='Run in HTTP mode instead of STDIO')
    parser.add_argument('--port', type=int, default=8000,
                       help='Port for HTTP mode (default: 8000)')
    parser.add_argument('--host', default='localhost',
                       help='Host for HTTP mode (default: localhost)')
    
    args = parser.parse_args()
    
    if args.http:
        print(f"Starting Claude Flow MCP Server in HTTP mode on {args.host}:{args.port}")
        mcp.run(transport="http", host=args.host, port=args.port)
    else:
        print("Starting Claude Flow MCP Server in STDIO mode")
        mcp.run()


if __name__ == "__main__":
    main()