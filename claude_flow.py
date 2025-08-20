#!/usr/bin/env python3
"""
Claude Code 工作流系统 - 主入口

这是一个智能工作流执行系统，支持：
1. 预定义场景执行
2. 自定义工作流构建
3. 变量上下文传递
4. CLI工具集成

使用方法:
  python claude_flow.py --scenario code_review --path ./src
  python claude_flow.py --exec "analyze:." --cli "review:claude:Review [analyze]:--permission-mode plan"
"""

import argparse
import json
import sys
import os
from pathlib import Path
from workflow_executor import WorkflowExecutor

# 版本信息
__version__ = "1.0.0"
__author__ = "Claude Code Workflow System"

def load_scenarios():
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

def print_banner():
    """打印系统横幅"""
    banner = f"""
╭─────────────────────────────────────────────────────╮
│              Claude Code 工作流系统                   │
│                   版本 {__version__}                    │
│                                                     │
│     智能化代码分析 • 自动化工作流 • CLI集成           │
╰─────────────────────────────────────────────────────╯
"""
    print(banner)

def list_scenarios(scenarios):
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
    print("   python claude_flow.py --scenario <场景名> --path <路径>")

def parse_custom_steps(exec_steps, cli_steps):
    """解析自定义执行步骤"""
    custom_scenario = {}
    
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
                
                custom_scenario[var_name] = {
                    'executor': executor_type,
                    'content': content,
                    'params': params
                }
            else:
                print(f"警告: 忽略格式错误的CLI步骤: {step}")
                
    return custom_scenario

def validate_scenario(scenario_dict):
    """验证场景配置"""
    if not isinstance(scenario_dict, dict):
        return False, "场景必须是字典格式"
        
    if not scenario_dict:
        return False, "场景不能为空"
        
    # 检查每个步骤的格式
    for var_name, config in scenario_dict.items():
        if not isinstance(var_name, str) or not var_name.strip():
            return False, f"变量名必须是非空字符串: {var_name}"
            
        if isinstance(config, dict):
            # CLI配置验证
            if 'executor' not in config:
                return False, f"CLI配置缺少executor字段: {var_name}"
            if config['executor'] not in ['claude', 'gemini']:
                return False, f"不支持的executor: {config['executor']} in {var_name}"
        elif not isinstance(config, str):
            return False, f"配置必须是字符串或字典: {var_name}"
            
    return True, "验证通过"

def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description='Claude Code 工作流系统 - 智能化代码分析和工作流自动化',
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

混合使用:
  %(prog)s --exec "structure:analyze:." --cli "audit:gemini:Security audit [structure]:-y"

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
    main_group.add_argument('--list', '-l', action='store_true',
                          help='列出所有可用场景')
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
    debug_group.add_argument('--dry-run', action='store_true',
                           help='仅显示将要执行的步骤，不实际执行')
    debug_group.add_argument('--export', 
                           help='执行完成后导出上下文到指定文件')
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
        sys.exit(0)
    
    # 显示横幅（除非禁用）
    if not args.quiet and not args.no_banner:
        print_banner()
    
    # 加载场景配置
    scenarios = load_scenarios()
    
    # 列出场景
    if args.list:
        list_scenarios(scenarios)
        return
    
    # 验证参数
    has_scenario = args.scenario
    has_custom = args.exec or args.cli
    
    if not has_scenario and not has_custom:
        if not args.quiet:
            print("🤔 没有指定执行内容")
            print("   使用 --scenario 执行预定义场景")
            print("   使用 --exec 或 --cli 创建自定义工作流")
            print("   使用 --list 查看所有可用场景")
            print("   使用 --help 查看详细帮助")
        parser.print_help()
        return
    
    # 创建执行器
    if not args.quiet:
        print("🚀 初始化工作流执行器...")
        
    try:
        executor = WorkflowExecutor(args)
        
        # 设置自定义变量
        if args.var:
            if not args.quiet:
                print("📝 设置自定义变量:")
            for var_assignment in args.var:
                if '=' in var_assignment:
                    key, value = var_assignment.split('=', 1)
                    executor.set_variable(key.strip(), value.strip())
                    if not args.quiet:
                        print(f"   {key.strip()} = {value.strip()}")
                else:
                    print(f"警告: 忽略格式错误的变量设置: {var_assignment}")
        
        scenario_to_execute = None
        scenario_name = None
        
        # 准备执行场景
        if has_scenario:
            if args.scenario not in scenarios:
                print(f"❌ 错误: 场景 '{args.scenario}' 不存在")
                print("💡 使用 --list 查看所有可用场景")
                sys.exit(1)
                
            scenario_to_execute = scenarios[args.scenario]
            scenario_name = args.scenario
            
        elif has_custom:
            scenario_to_execute = parse_custom_steps(args.exec, args.cli)
            scenario_name = "自定义工作流"
            
            if not scenario_to_execute:
                print("❌ 错误: 没有有效的执行步骤")
                sys.exit(1)
        
        # 验证场景
        is_valid, validation_msg = validate_scenario(scenario_to_execute)
        if not is_valid:
            print(f"❌ 场景配置错误: {validation_msg}")
            sys.exit(1)
        
        # Dry run 模式
        if args.dry_run:
            print(f"🔍 Dry Run 模式 - {scenario_name}")
            print("=" * 60)
            for i, (var_name, config) in enumerate(scenario_to_execute.items(), 1):
                print(f"[{i}] {var_name}:")
                if isinstance(config, dict):
                    print(f"    执行器: {config.get('executor', 'claude')}")
                    print(f"    内容: {config.get('content', '')[:100]}...")
                    print(f"    参数: {config.get('params', '')}")
                else:
                    print(f"    命令: {config}")
            print("\n🚫 Dry Run 完成，未实际执行")
            return
        
        # 实际执行
        if not args.quiet:
            print(f"🎯 开始执行: {scenario_name}")
            if args.path:
                print(f"📁 工作路径: {args.path}")
            if args.target:
                print(f"🎯 目标路径: {args.target}")
        
        # 执行工作流
        executor.execute_scenario(scenario_to_execute)
        
        # 显示执行摘要
        if not args.quiet:
            summary = executor.get_execution_summary()
            print(f"\n📊 执行摘要:")
            print(f"   总步骤: {summary['total_steps']}")
            print(f"   成功: {summary['successful_steps']}")
            print(f"   失败: {summary['failed_steps']}")
            print(f"   耗时: {summary['total_duration']:.2f}秒")
            print(f"   上下文变量: {len(summary['context_variables'])} 个")
        
        # 调试信息
        if args.debug:
            print(f"\n🔧 调试信息:")
            print("-" * 40)
            print("上下文变量:")
            for key, value in executor.context.items():
                value_preview = str(value)[:100]
                if len(str(value)) > 100:
                    value_preview += "..."
                print(f"  {key}: {type(value).__name__} - {value_preview}")
        
        # 导出上下文
        if args.export:
            export_path = Path(args.export)
            if export_path.suffix.lower() != '.json':
                export_path = export_path.with_suffix('.json')
            executor.export_context(export_path)
        
        if not args.quiet:
            print("\n✅ 工作流执行完成！")
        
    except KeyboardInterrupt:
        print("\n\n⚠️ 工作流被用户中断")
        sys.exit(130)
        
    except Exception as e:
        print(f"\n❌ 执行过程中发生错误: {e}")
        if args.debug:
            import traceback
            print("\n🔍 详细错误信息:")
            traceback.print_exc()
        sys.exit(1)

if __name__ == '__main__':
    main()