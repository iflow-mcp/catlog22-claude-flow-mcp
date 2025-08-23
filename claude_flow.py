#!/usr/bin/env python3
"""
Claude Code 工作流系统 v2.0 - 主入口

基于重构后的架构，提供更好的可扩展性、可维护性和功能。

新特性：
- 解耦的模块化架构
- 依赖注入容器
- 插件和中间件支持
- 更强大的变量解析
- 条件和并行执行支持
- 检查点和恢复功能
"""

import argparse
import json
import sys
import os
from pathlib import Path
from typing import Dict, Any, Optional

# 导入新架构组件
from core.engine import WorkflowEngine
from core.container import get_container, configure_container
from core.interfaces import WorkflowConfig, ExecutionContext
from claude_toolkit import ClaudeToolkit

# Import enhanced error handling and logging
from core.logger import configure_logging, get_logger
from core.errors import FlowError, get_error_handler

# 版本信息
__version__ = "2.1.0"
__author__ = "Claude Code Workflow System v2"


def load_scenarios() -> Dict[str, Any]:
    """加载场景配置文件"""
    scenarios_file = Path(__file__).parent / 'scenarios.json'
    
    try:
        with open(scenarios_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"警告: 场景配置文件 {scenarios_file} 未找到")
        return {}
    except json.JSONDecodeError as e:
        print(f"错误: 场景配置文件格式错误: {e}")
        return {}


def load_workflows() -> Dict[str, Any]:
    """加载复杂工作流配置文件"""
    workflows_file = Path(__file__).parent / 'workflows.json'
    
    try:
        with open(workflows_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"警告: 工作流配置文件 {workflows_file} 未找到")
        return {}
    except json.JSONDecodeError as e:
        print(f"错误: 工作流配置文件格式错误: {e}")
        return {}


def load_config() -> Dict[str, Any]:
    """加载系统配置"""
    config_file = Path(__file__).parent / 'config.json'
    
    default_config = {
        "storage": {
            "type": "memory"
        },
        "variables": {
            "agent_config_path": "agent.json"
        },
        "executors": [
            {"type": "claude"},
            {"type": "gemini"},
            {"type": "system"}
        ],
        "plugins": [],
        "middleware": [],
        "retry_policy": {
            "max_retries": 0,
            "backoff": 1.0
        }
    }
    
    try:
        if config_file.exists():
            with open(config_file, 'r', encoding='utf-8') as f:
                user_config = json.load(f)
                # 合并配置
                default_config.update(user_config)
    except Exception as e:
        print(f"警告: 加载配置文件失败: {e}")
    
    return default_config


def print_banner():
    """打印系统横幅"""
    banner = f"""
╭─────────────────────────────────────────────────────╮
│              Claude Code 工作流系统 v2               │
│                   版本 {__version__}                    │
│                                                     │
│   🚀 全新架构 • 模块化设计 • 强大扩展 • 高效执行     │
╰─────────────────────────────────────────────────────╯
"""
    print(banner)


def list_scenarios(scenarios: Dict[str, Any]):
    """列出所有可用场景"""
    if not scenarios:
        print("没有找到可用的场景配置")
        return
        
    print("\n📋 可用场景:")
    print("=" * 60)
    
    for name, config in scenarios.items():
        print(f"\n🔸 {name}")
        
        # 显示场景步骤预览
        steps = list(config.keys())
        if len(steps) <= 3:
            for step in steps:
                print(f"   • {step}")
        else:
            for step in steps[:3]:
                print(f"   • {step}")
            print(f"   ... 还有 {len(steps) - 3} 个步骤")
            
    print(f"\n总共 {len(scenarios)} 个预定义场景")
    print("\n💡 使用方法:")
    print("   python claude_flow_v2.py --scenario <场景名> --path <路径>")


def list_workflows(workflows: Dict[str, Any]):
    """列出所有可用的复杂工作流"""
    if not workflows:
        print("没有找到可用的工作流配置")
        return
        
    print("\n🌀 可用工作流:")
    print("=" * 60)
    
    for name, config in workflows.items():
        print(f"\n🔸 {name}")
        print(f"   描述: {config.get('description', '无描述')}")
        
        # 显示工作流步骤预览
        steps = config.get('steps', [])
        print(f"   步骤数: {len(steps)}")
        
        # 显示步骤类型
        step_types = []
        for step in steps:
            step_type = step.get('type', 'unknown')
            if step_type not in step_types:
                step_types.append(step_type)
        
        print(f"   类型: {', '.join(step_types)}")
            
    print(f"\n总共 {len(workflows)} 个复杂工作流")
    print("\n💡 使用方法:")
    print("   python claude_flow_v2.py --workflow <工作流名> --path <路径>")


def format_path_references(ref_paths):
    """
    格式化路径引用，添加@前缀
    Args:
        ref_paths: 路径列表或嵌套列表（来自nargs='+' action='append'）
    Returns: 
        格式化的引用字符串，如 "@path1 @path2"
    """
    if not ref_paths:
        return ""
    
    # 展平嵌套列表（因为nargs='+' action='append'会创建嵌套列表）
    flattened_paths = []
    for item in ref_paths:
        if isinstance(item, list):
            flattened_paths.extend(item)
        else:
            flattened_paths.append(item)
    
    # 为每个路径添加@前缀
    formatted_refs = [f"@{path}" for path in flattened_paths]
    return " ".join(formatted_refs)


def parse_custom_steps(exec_steps, cli_steps, ref_paths=None) -> Dict[str, Any]:
    """解析自定义执行步骤"""
    custom_scenario = {}
    
    # 处理路径引用
    ref_string = ""
    if ref_paths:
        ref_string = format_path_references(ref_paths)
    
    # 解析 --exec 参数
    if exec_steps:
        for step in exec_steps:
            if ':' in step:
                var_name, command = step.split(':', 1)
                custom_scenario[var_name.strip()] = command.strip()
            else:
                print(f"警告: 忽略格式错误的执行步骤: {step}")
                
    # 解析 --cli 参数
    if cli_steps:
        for step in cli_steps:
            parts = step.split(':', 3)
            if len(parts) >= 3:
                var_name = parts[0].strip()
                executor_type = parts[1].strip()
                content = parts[2].strip()
                params = parts[3].strip() if len(parts) > 3 else ""
                
                # 如果有路径引用，附加到content末尾
                if ref_string:
                    content = f"{content} {ref_string}"
                
                custom_scenario[var_name] = {
                    'executor': executor_type,
                    'content': content,
                    'params': params
                }
            else:
                print(f"警告: 忽略格式错误的CLI步骤: {step}")
                
    return custom_scenario


def create_engine_with_scenario(scenario_dict: Dict[str, Any], args, config: Dict[str, Any], is_custom_scenario: bool = False) -> WorkflowEngine:
    """根据场景创建工作流引擎"""
    # 配置依赖注入容器
    configure_container(config)
    
    # 创建引擎
    engine = WorkflowEngine()
    
    # 设置CLI参数作为初始变量
    variables = {}
    if args.path:
        variables['input_path'] = args.path
    else:
        variables['input_path'] = '.'
        
    if hasattr(args, 'target') and args.target:
        variables['target_path'] = args.target
    
    # 设置自定义变量
    if hasattr(args, 'var') and args.var:
        for var_assignment in args.var:
            if '=' in var_assignment:
                key, value = var_assignment.split('=', 1)
                variables[key.strip()] = value.strip()
    
    engine.set_variables(variables)
    
    # 如果有路径引用，将其附加到最后一个CLI步骤（仅对预定义场景，自定义步骤已在parse_custom_steps中处理）
    if hasattr(args, 'ref') and args.ref and not is_custom_scenario:
        ref_string = format_path_references(args.ref)
        
        # 找到最后一个CLI执行步骤并附加引用
        for key in reversed(list(scenario_dict.keys())):
            if isinstance(scenario_dict[key], dict) and 'executor' in scenario_dict[key]:
                # 这是一个CLI步骤
                scenario_dict[key]['content'] = f"{scenario_dict[key]['content']} {ref_string}"
                break
    
    # 创建工具包实例
    toolkit = ClaudeToolkit(args)
    
    # 加载场景
    engine.load_scenario(scenario_dict, toolkit)
    
    return engine


def create_engine_with_workflow(workflow_dict: Dict[str, Any], args, config: Dict[str, Any]) -> WorkflowEngine:
    """根据工作流创建引擎"""
    # 配置依赖注入容器
    configure_container(config)
    
    # 创建引擎
    engine = WorkflowEngine()
    
    # 设置CLI参数作为初始变量
    variables = {}
    if args.path:
        variables['input_path'] = args.path
    else:
        variables['input_path'] = '.'
        
    if hasattr(args, 'target') and args.target:
        variables['target_path'] = args.target
    
    # 设置自定义变量
    if hasattr(args, 'var') and args.var:
        for var_assignment in args.var:
            if '=' in var_assignment:
                key, value = var_assignment.split('=', 1)
                variables[key.strip()] = value.strip()
    
    engine.set_variables(variables)
    
    # 创建工具包实例
    toolkit = ClaudeToolkit(args)
    
    # 加载工作流
    engine.load_workflow(workflow_dict, toolkit)
    
    return engine


def create_engine_with_config(workflow_config: WorkflowConfig, args, config: Dict[str, Any]) -> WorkflowEngine:
    """根据工作流配置创建引擎"""
    # 配置依赖注入容器
    configure_container(config)
    
    # 创建引擎
    engine = WorkflowEngine()
    
    # 加载配置
    engine.load_config(workflow_config)
    
    # 设置CLI参数
    variables = {}
    if args.path:
        variables['input_path'] = args.path
    if hasattr(args, 'target') and args.target:
        variables['target_path'] = args.target
    
    engine.set_variables(variables)
    
    return engine


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description='Claude Code 工作流系统 v2.1.0 - 增强错误处理和调试系统',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法:

基本场景:
  %(prog)s --scenario code_review --path ./src
  %(prog)s --scenario security_audit --path . --debug
  %(prog)s --scenario quick_scan --path ./project

自定义工作流:
  %(prog)s --exec "files:analyze:src/" --exec "docs:pack_claude_md"
  %(prog)s --cli "review:claude:Review files [files]:--permission-mode plan"

新功能:
  %(prog)s --scenario comprehensive_analysis --checkpoint before_analysis
  %(prog)s --load-checkpoint before_analysis --resume
  %(prog)s --config custom_config.json --scenario code_review

其他功能:
  %(prog)s --list                    # 列出所有场景
  %(prog)s --version                 # 显示版本信息
  %(prog)s --help                    # 显示此帮助

更多信息请参考 README.md 文档。
"""
    )
    
    # 主要功能参数
    main_group = parser.add_argument_group('主要功能')
    main_group.add_argument('--scenario', '-s', 
                          help='执行预定义场景')
    main_group.add_argument('--workflow', '-w',
                          help='执行复杂工作流')
    main_group.add_argument('--config', 
                          help='指定配置文件路径')
    main_group.add_argument('--list', '-l', action='store_true',
                          help='列出所有可用场景和工作流')
    main_group.add_argument('--version', '-V', action='store_true',
                          help='显示版本信息')
    
    # 参数传递
    params_group = parser.add_argument_group('参数设置')
    params_group.add_argument('--path', '-p',
                            help='指定分析路径（传递给工具包方法）')
    params_group.add_argument('--target', '-t',
                            help='指定目标路径参数')
    params_group.add_argument('--var', '-v', action='append',
                            help='设置自定义变量（格式: key=value）')
    params_group.add_argument('--ref', '-r', nargs='+', action='append',
                            help='引用文件或文件夹路径，将以@path格式附加到prompt末尾 (支持多个路径: --ref path1 path2 path3)')
    
    # 自定义执行
    custom_group = parser.add_argument_group('自定义执行')
    custom_group.add_argument('--exec', '-e', action='append',
                            help='添加工具包执行步骤（格式: var_name:command）')
    custom_group.add_argument('--cli', '-c', action='append',
                            help='添加CLI执行步骤（格式: var_name:executor:content:params）')
    
    # 调试和控制
    debug_group = parser.add_argument_group('调试选项')
    debug_group.add_argument('--debug', '-d', action='store_true',
                           help='启用调试模式，显示详细执行信息')
    debug_group.add_argument('--verbose', action='store_true',
                           help='显示详细的执行过程和输出（debug模式自动启用）')
    debug_group.add_argument('--dry-run', action='store_true',
                           help='仅显示将要执行的步骤，不实际执行')
    debug_group.add_argument('--export', 
                           help='执行完成后导出上下文到指定文件')
    debug_group.add_argument('--log-file',
                           help='将调试日志保存到指定文件')
    debug_group.add_argument('--log-level', choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
                           default='INFO', help='设置日志级别 (默认: INFO)')
    debug_group.add_argument('--error-mode', choices=['stop_on_error', 'continue_on_error', 'interactive'],
                           default='stop_on_error', help='错误处理模式 (默认: stop_on_error)')
    debug_group.add_argument('--quiet', '-q', action='store_true',
                           help='静默模式，减少输出信息')
    debug_group.add_argument('--no-banner', action='store_true',
                           help='不显示启动横幅')
    
    
    # 解析参数
    args = parser.parse_args()
    
    # 显示版本信息
    if args.version:
        print(f"Claude Code 工作流系统 版本 {__version__}")
        print(f"作者: {__author__}")
        print("\n新架构特性:")
        print("• 模块化设计和依赖注入")
        print("• 插件和中间件支持")
        print("• 条件和并行执行")
        print("• 检查点和恢复功能")
        print("• 强化的变量解析系统")
        print("\n版本 2.1.0 增强功能:")
        print("• 综合错误处理和分级")
        print("• 详细调试日志系统")
        print("• 文件验证和预检查")
        print("• 重试机制和故障恢复")
        sys.exit(0)
    
    # Auto-enable verbose when debug is enabled
    if args.debug:
        args.verbose = True
    
    # Configure logging early with enhanced settings
    configure_logging(
        debug=args.debug,
        verbose=args.verbose,
        log_file=args.log_file,
        log_level=args.log_level if not args.quiet else 'ERROR'
    )
    
    # Get logger instance
    logger = get_logger()
    
    # Log startup information in debug mode
    if args.debug:
        logger.debug(f"Claude Flow v{__version__} starting")
        logger.debug(f"Command line: {' '.join(sys.argv)}")
        logger.debug(f"Debug mode enabled, log file: {logger._log_file or 'auto-generated'}")
        logger.debug(f"Verbose mode: {args.verbose}")
        
        # Also initialize interaction logging
        from core.logger import get_interaction_logger
        interaction_logger = get_interaction_logger()
        interaction_logger.clear_interactions()  # Start fresh
    
    # 显示横幅（除非禁用）
    if not args.quiet and not args.no_banner:
        print_banner()
        if args.debug:
            logger.info("Debug mode enabled - detailed execution logs will be shown")
    
    # 加载系统配置
    config = load_config()
    
    # Override config with command line arguments
    if 'error_handling' not in config:
        config['error_handling'] = {}
    config['error_handling']['mode'] = args.error_mode
    
    # Load user config if specified
    if args.config:
        try:
            with open(args.config, 'r', encoding='utf-8') as f:
                user_config = json.load(f)
                config.update(user_config)
                logger.debug(f"Loaded user configuration from {args.config}")
        except FileNotFoundError:
            logger.error(f"Configuration file not found: {args.config}")
            sys.exit(1)
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in configuration file: {e}")
            sys.exit(1)
        except Exception as e:
            logger.error(f"Failed to load configuration file: {e}")
            sys.exit(1)
    
    # 加载场景和工作流配置
    try:
        scenarios = load_scenarios()
        workflows = load_workflows()
        logger.debug(f"Loaded {len(scenarios)} scenarios and {len(workflows)} workflows")
    except Exception as e:
        logger.error(f"Failed to load scenarios/workflows: {e}")
        scenarios = {}
        workflows = {}
    
    # 列出场景和工作流
    if args.list:
        list_scenarios(scenarios)
        list_workflows(workflows)
        return
    
    # 验证参数
    has_scenario = args.scenario
    has_workflow = args.workflow
    has_custom = args.exec or args.cli
    
    if not has_scenario and not has_workflow and not has_custom:
        if not args.quiet:
            print("🤔 没有指定执行内容")
            print("   使用 --scenario 执行预定义场景")
            print("   使用 --workflow 执行复杂工作流")
            print("   使用 --exec 或 --cli 创建自定义工作流")
            print("   使用 --list 查看所有可用场景和工作流")
            print("   使用 --help 查看详细帮助")
        parser.print_help()
        return
    
    try:
        engine = None
        scenario_name = None
        
        # Set up error handler with configuration
        error_handler = get_error_handler()
        logger.debug(f"Error handling mode: {config['error_handling']['mode']}")
        
        # 处理预定义场景
        if has_scenario:
            if args.scenario not in scenarios:
                logger.error(f"Scenario '{args.scenario}' not found")
                if not args.quiet:
                    print(f"❌ 错误: 场景 '{args.scenario}' 不存在")
                    print("💡 使用 --list 查看所有可用场景")
                sys.exit(1)
            
            scenario_dict = scenarios[args.scenario]
            engine = create_engine_with_scenario(scenario_dict, args, config)
            scenario_name = args.scenario
            logger.debug(f"Created engine for scenario: {scenario_name}")
            
        # 处理复杂工作流
        elif has_workflow:
            if args.workflow not in workflows:
                logger.error(f"Workflow '{args.workflow}' not found")
                if not args.quiet:
                    print(f"❌ 错误: 工作流 '{args.workflow}' 不存在")
                    print("💡 使用 --list 查看所有可用工作流")
                sys.exit(1)
            
            workflow_dict = workflows[args.workflow]
            engine = create_engine_with_workflow(workflow_dict, args, config)
            scenario_name = args.workflow
            logger.debug(f"Created engine for workflow: {scenario_name}")
            
        # 处理自定义工作流
        elif has_custom:
            scenario_dict = parse_custom_steps(args.exec, args.cli, args.ref if hasattr(args, 'ref') else None)
            
            if not scenario_dict:
                logger.error("No valid execution steps provided")
                if not args.quiet:
                    print("❌ 错误: 没有有效的执行步骤")
                sys.exit(1)
            
            engine = create_engine_with_scenario(scenario_dict, args, config, True)
            scenario_name = "自定义工作流"
            logger.debug("Created engine for custom workflow")
        
        
        # Configure engine error handling
        engine.set_error_handling_config(config.get('error_handling', {}))
        
        # 执行工作流
        if not args.quiet:
            print(f"🎯 开始执行: {scenario_name}")
            if args.path:
                print(f"📁 工作路径: {args.path}")
            if hasattr(args, 'target') and args.target:
                print(f"🎯 目标路径: {args.target}")
            
        logger.info(f"Starting workflow execution: {scenario_name}")
        if args.path:
            logger.info(f"Working path: {args.path}")
        
        # Log workflow parameters in debug mode
        if args.debug:
            logger.debug(f"Scenario/Workflow: {scenario_name}")
            logger.debug(f"Engine type: {type(engine).__name__}")
            logger.debug(f"Dry run: {args.dry_run}")
            logger.debug(f"Error mode: {args.error_mode}")
            if hasattr(args, 'cli_steps') and args.cli_steps:
                logger.debug(f"CLI steps: {len(args.cli_steps)}")
            if hasattr(args, 'exec_steps') and args.exec_steps:
                logger.debug(f"Exec steps: {len(args.exec_steps)}")
        
        # 执行
        result = engine.execute(dry_run=args.dry_run)
        
        # 显示执行结果
        if not args.quiet:
            if result.get('dry_run'):
                return
            
            print(f"\n📊 执行摘要:")
            print(f"   成功: {'✓' if result['success'] else '✗'}")
            print(f"   总步骤: {result.get('total_steps', 0)}")
            print(f"   成功步骤: {result.get('successful_steps', 0)}")
            print(f"   失败步骤: {result.get('failed_steps', 0)}")
            print(f"   耗时: {result.get('duration', 0):.2f}秒")
            
            if result.get('context'):
                print(f"   上下文变量: {len(result['context'])} 个")
            
            # Show error summary if available
            error_summary = result.get('error_summary', {})
            if error_summary.get('total_errors', 0) > 0:
                print(f"\n⚠️ 错误摘要:")
                print(f"   总错误: {error_summary['total_errors']}")
                if error_summary.get('by_severity'):
                    for severity, count in error_summary['by_severity'].items():
                        print(f"   {severity.upper()}: {count}")
        
        # 调试信息
        if args.debug:
            print(f"\n🔧 调试信息:")
            print("-" * 50)
            
            # Context variables
            if result.get('context'):
                print("📋 上下文变量:")
                for key, value in result['context'].items():
                    value_preview = str(value)[:100]
                    if len(str(value)) > 100:
                        value_preview += "..."
                    print(f"  • {key}: {type(value).__name__} - {value_preview}")
            
            # Execution history
            if result.get('history'):
                print("\n📈 执行历史:")
                for entry in result['history']:
                    status_icon = "✓" if entry['status'] == 'completed' else "✗" if entry['status'] == 'failed' else "⊙"
                    duration_str = f"({entry['duration']:.2f}s)" if 'duration' in entry else ""
                    print(f"  {status_icon} {entry['step']}: {entry['status']} {duration_str}")
                    if entry.get('error'):
                        print(f"    ⚠️ Error: {entry['error']}")
            
            # Detailed error information
            error_summary = result.get('error_summary', {})
            if error_summary.get('total_errors', 0) > 0:
                print("\n错误详情:")
                if error_summary.get('critical_errors'):
                    for critical_error in error_summary['critical_errors']:
                        print(f"  {critical_error.get('message', 'Unknown error')}")
            
            # Save debug summary and interactions if requested
            if args.log_file or args.debug:
                logger.save_debug_summary()
                # Also save interaction history in debug mode
                if args.debug:
                    from core.logger import get_interaction_logger
                    interaction_logger = get_interaction_logger()
                    if interaction_logger.get_interaction_count() > 0:
                        interaction_logger.save_interactions()
        
        # 导出上下文
        if args.export:
            export_path = Path(args.export)
            if export_path.suffix.lower() != '.json':
                export_path = export_path.with_suffix('.json')
            engine.export_context(str(export_path))
        
        if not args.quiet:
            if result['success']:
                print("\n执行完成")
                logger.info("Workflow execution completed successfully")
                
                # Always show CLI command results
                last_step = result.get('last_step_result')
                if last_step:
                    # Show step name and duration in verbose mode
                    if args.verbose:
                        print(f"\n最后步骤: {last_step['name']}")
                        if last_step.get('duration'):
                            print(f"耗时: {last_step['duration']:.2f}秒")
                    
                    # Always show CLI output for better user experience
                    output = last_step.get('output')
                    if output and isinstance(output, dict):
                        # CLI command result
                        if 'stdout' in output and output['stdout'] and output['stdout'].strip():
                            print(f"\n执行结果:")
                            # Format JSON output if possible
                            stdout_content = output['stdout'].strip()
                            try:
                                import json
                                json_data = json.loads(stdout_content)
                                formatted_json = json.dumps(json_data, indent=2, ensure_ascii=False)
                                print(formatted_json)
                            except (json.JSONDecodeError, ValueError):
                                # Not JSON, show as plain text
                                print(stdout_content)
                        
                        # Show stderr if present and different from stdout
                        if 'stderr' in output and output['stderr'] and output['stderr'].strip():
                            stderr_content = output['stderr'].strip()
                            if stderr_content != output.get('stdout', '').strip():
                                print(f"\n错误信息:")
                                print(stderr_content)
                    elif output and not isinstance(output, dict):
                        # Non-dict output (string, list, etc.)
                        print(f"\n执行结果:")
                        print(str(output))
                
                # Log final result in logger
                scenario_name = getattr(args, 'scenario', 'workflow')
                if last_step:
                    logger.final_result(scenario_name, last_step)
            else:
                error_msg = result.get('error', '未知错误')
                print(f"\n执行失败: {error_msg}")
                logger.error(f"Workflow execution failed: {error_msg}")
                
                sys.exit(1)
        
    except KeyboardInterrupt:
        logger.warning("Workflow interrupted by user")
        print("\n\n工作流被中断")
        sys.exit(130)
        
    except FlowError as e:
        logger.error(f"Workflow failed with FlowError: {e.message}")
        if not args.quiet:
            print(f"\n工作流错误: {e.message}")
        sys.exit(2 if e.severity.name in ['CRITICAL', 'HIGH'] else 1)
        
    except Exception as e:
        logger.exception(f"Unexpected error during execution: {e}")
        if not args.quiet:
            print(f"\n执行错误: {e}")
            if args.debug:
                import traceback
                print("\n详细错误信息:")
                traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()