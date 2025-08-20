#!/usr/bin/env python3
"""
Claude Code 工作流执行器

负责执行场景配置，处理变量替换和上下文传递
支持两种配置格式：
1. 字符串：工具包方法调用
2. 字典：CLI执行配置 {executor, content, params}
"""

import json
import subprocess
import re
import time
from pathlib import Path
from claude_toolkit import ClaudeToolkit


class WorkflowExecutor:
    def __init__(self, cli_args=None):
        """初始化工作流执行器"""
        self.toolkit = ClaudeToolkit(cli_args)
        self.context = {}  # 存储执行结果的上下文
        self.history = []  # 执行历史
        self.agents = {}  # 存储agent配置
        
        # 加载agent配置
        self.load_agents()
        
        # 从CLI参数初始化变量
        if cli_args:
            # 设置 input_path，如果没有指定则默认为当前目录
            if hasattr(cli_args, 'path'):
                self.context['input_path'] = cli_args.path if cli_args.path else '.'
            else:
                self.context['input_path'] = '.'
                
            # 设置 target_path
            if hasattr(cli_args, 'target') and cli_args.target:
                self.context['target_path'] = cli_args.target
        else:
            # 如果没有CLI参数，设置默认值
            self.context['input_path'] = '.'
    
    def load_agents(self):
        """加载agent配置文件"""
        agent_file = Path(__file__).parent / 'agent.json'
        
        try:
            if agent_file.exists():
                with open(agent_file, 'r', encoding='utf-8') as f:
                    self.agents = json.load(f)
                print(f"✓ 加载了 {len(self.agents)} 个agent配置")
            else:
                self.agents = {}
                print("⚠️ 未找到agent.json配置文件")
        except json.JSONDecodeError as e:
            print(f"❌ agent.json格式错误: {e}")
            self.agents = {}
        except Exception as e:
            print(f"❌ 加载agent配置失败: {e}")
            self.agents = {}
    
    
    def replace_agents(self, text):
        """替换 [agent:name] 或 [agent:name.field] 格式的agent引用"""
        if not isinstance(text, str):
            return text
            
        def agent_replacer(match):
            agent_name = match.group(1)
            field = match.group(2) if len(match.groups()) >= 2 and match.group(2) else None
            
            if agent_name in self.agents:
                agent_data = self.agents[agent_name]
                
                if field:
                    # 访问特定字段
                    value = agent_data.get(field)
                    if value is None:
                        print(f"⚠️ Agent {agent_name} 没有字段: {field}")
                        return f"[agent:{agent_name}.{field}]"
                else:
                    # 返回整个agent定义
                    value = agent_data
                
                # 转换为字符串
                if isinstance(value, (list, dict)):
                    return json.dumps(value, ensure_ascii=False)
                elif isinstance(value, bool):
                    return str(value).lower()
                else:
                    return str(value)
            else:
                print(f"⚠️ 未找到agent: {agent_name}")
                return f"[agent:{agent_name}]"  # 未找到则保持原样
        
        # 匹配 [agent:name] 或 [agent:name.field] 格式
        pattern = r'\[agent:([a-zA-Z_-]+)(?:\.([a-zA-Z_]+))?\]'
        return re.sub(pattern, agent_replacer, text)
    
                
    def execute_scenario(self, scenario_dict):
        """
        执行场景配置
        
        Args:
            scenario_dict: 场景配置字典，格式为 {var_name: config}
        """
        if not isinstance(scenario_dict, dict):
            raise ValueError("Scenario must be a dictionary")
            
        print(f"开始执行工作流，共 {len(scenario_dict)} 个步骤")
        start_time = time.time()
        
        for step_num, (var_name, config) in enumerate(scenario_dict.items(), 1):
            step_start = time.time()
            print(f"\n[{step_num}/{len(scenario_dict)}] 执行步骤: {var_name}")
            print("-" * 50)
            
            try:
                if isinstance(config, dict):
                    # 字典形式：CLI执行配置
                    result = self.execute_cli_config(config)
                else:
                    # 字符串形式：工具包方法或简单替换
                    resolved = self.replace_variables(config)
                    result = self.execute_command(resolved, config)
                    
                # 保存结果到上下文
                self.context[var_name] = result
                
                # 记录执行历史
                self.history.append({
                    'step': step_num,
                    'var_name': var_name,
                    'config': config,
                    'duration': time.time() - step_start,
                    'success': True
                })
                
                print(f"✓ 步骤完成，结果保存为变量: {var_name}")
                print(f"  执行时间: {time.time() - step_start:.2f}秒")
                
            except Exception as e:
                error_info = {
                    'step': step_num,
                    'var_name': var_name,
                    'config': config,
                    'error': str(e),
                    'duration': time.time() - step_start,
                    'success': False
                }
                self.history.append(error_info)
                
                print(f"✗ 步骤执行失败: {e}")
                print(f"  是否继续执行剩余步骤？(y/N)")
                
                user_input = input().strip().lower()
                if user_input not in ['y', 'yes']:
                    print("工作流执行中断")
                    break
                else:
                    # 保存错误信息到上下文
                    self.context[var_name] = {'error': str(e)}
                    
        total_time = time.time() - start_time
        successful_steps = len([h for h in self.history if h['success']])
        
        print(f"\n" + "=" * 50)
        print(f"工作流执行完成")
        print(f"总时间: {total_time:.2f}秒")
        print(f"成功步骤: {successful_steps}/{len(scenario_dict)}")
        
    def execute_cli_config(self, config):
        """
        执行CLI配置
        
        Args:
            config: 包含executor, content, params的字典
            
        Returns:
            dict: 执行结果
        """
        executor = config.get('executor', 'claude')
        content = self.replace_variables(config.get('content', ''))
        params = config.get('params', '')
        
        # 构建完整命令
        if executor == 'claude':
            # 确保content被正确引用
            if content:
                command = f'claude -p "{self._escape_quotes(content)}" {params}'.strip()
            else:
                command = f'claude {params}'.strip()
        elif executor == 'gemini':
            if content:
                command = f'gemini -p "{self._escape_quotes(content)}" {params}'.strip()
            else:
                command = f'gemini {params}'.strip()
        else:
            raise ValueError(f"Unknown executor: {executor}")
            
        print(f"  执行命令: {command[:100]}{'...' if len(command) > 100 else ''}")
        
        # 执行命令
        return self._execute_system_command(command)
        
    def execute_command(self, resolved_command, original_config):
        """
        执行工具包方法、agent调用或其他命令
        
        Args:
            resolved_command: 变量替换后的命令
            original_config: 原始配置（用于调试）
            
        Returns:
            执行结果
        """
        
        # 检查是否是工具包方法调用
        if ':' in resolved_command:
            method_name, args = resolved_command.split(':', 1)
            if method_name in self.toolkit.methods:
                print(f"  调用工具包方法: {method_name}({args if args else '无参数'})")
                
                # 处理参数
                processed_args = args.strip() if args else None
                if processed_args and processed_args != original_config:
                    # 参数已被变量替换，直接传递
                    return self.toolkit.methods[method_name](processed_args)
                else:
                    # 使用原始参数或无参数
                    return self.toolkit.methods[method_name](
                        processed_args if processed_args else None
                    )
                    
        # 检查无参数的工具包方法
        if resolved_command in self.toolkit.methods:
            print(f"  调用工具包方法: {resolved_command}()")
            return self.toolkit.methods[resolved_command]()
            
        # 检查是否是系统命令
        if any(resolved_command.startswith(cmd) for cmd in ['claude ', 'gemini ', 'git ', 'npm ', 'python ']):
            print(f"  执行系统命令: {resolved_command[:100]}{'...' if len(resolved_command) > 100 else ''}")
            return self._execute_system_command(resolved_command)
            
        # 默认返回替换后的字符串
        print(f"  字符串处理: {resolved_command}")
        return resolved_command
        
    def replace_variables(self, text):
        """
        替换[variable]格式的变量和[agent:name]格式的agent引用
        支持嵌套访问，如 [var.field.subfield]
        支持agent调用，如 [agent:code-developer]
        
        Args:
            text: 要处理的文本
            
        Returns:
            str: 替换后的文本
        """
        if not isinstance(text, str):
            return text
            
        # 首先替换 agent 引用
        text = self.replace_agents(text)
            
        def replacer(match):
            var_path = match.group(1)
            
            # 支持嵌套访问，如 [var.field.subfield]
            parts = var_path.split('.')
            value = self.context.get(parts[0])
            
            # 逐层访问嵌套字段
            for part in parts[1:]:
                if isinstance(value, dict):
                    value = value.get(part)
                elif isinstance(value, list) and part.isdigit():
                    try:
                        index = int(part)
                        value = value[index] if 0 <= index < len(value) else None
                    except (ValueError, IndexError):
                        value = None
                else:
                    value = None
                    break
                    
            if value is None:
                # 变量不存在，保持原样（可能是CLI参数或未设置的变量）
                return f"[{var_path}]"
                
            # 根据值类型进行适当转换
            if isinstance(value, (dict, list)):
                # 复杂对象转为格式化的JSON
                return json.dumps(value, ensure_ascii=False, indent=2)
            elif isinstance(value, bool):
                return str(value).lower()
            else:
                return str(value)
                
        # 匹配 [variable] 或 [variable.field] 格式
        pattern = r'\[([a-zA-Z_]\w*(?:\.[a-zA-Z_]\w*|\.\d+)*)\]'
        result = re.sub(pattern, replacer, text)
        
        return result
        
    def _escape_quotes(self, text):
        """转义引号以防止命令注入"""
        return text.replace('"', '\\"').replace("'", "\\'")
        
    def _execute_system_command(self, command):
        """
        执行系统命令
        
        Args:
            command: 要执行的命令
            
        Returns:
            dict: 包含命令输出和状态的字典
        """
        try:
            # 在Windows上使用shell=True
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=300,  # 5分钟超时
                encoding='utf-8',
                errors='replace'
            )
            
            return {
                'command': command,
                'stdout': result.stdout,
                'stderr': result.stderr,
                'returncode': result.returncode,
                'success': result.returncode == 0
            }
            
        except subprocess.TimeoutExpired:
            return {
                'command': command,
                'error': 'Command timeout (5 minutes)',
                'returncode': -1,
                'success': False
            }
        except Exception as e:
            return {
                'command': command,
                'error': str(e),
                'returncode': -1,
                'success': False
            }
            
    def get_variable(self, var_name):
        """获取上下文变量"""
        return self.context.get(var_name)
        
    def set_variable(self, var_name, value):
        """设置上下文变量"""
        self.context[var_name] = value
        
    def get_execution_summary(self):
        """获取执行摘要"""
        successful = len([h for h in self.history if h['success']])
        failed = len([h for h in self.history if not h['success']])
        total_time = sum(h['duration'] for h in self.history)
        
        return {
            'total_steps': len(self.history),
            'successful_steps': successful,
            'failed_steps': failed,
            'total_duration': total_time,
            'context_variables': list(self.context.keys())
        }
        
    def export_context(self, filepath):
        """导出上下文到文件"""
        export_data = {
            'context': self.context,
            'history': self.history,
            'summary': self.get_execution_summary(),
            'exported_at': time.strftime('%Y-%m-%d %H:%M:%S')
        }
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, indent=2, ensure_ascii=False)
            
        print(f"上下文已导出到: {filepath}")


# 测试代码
if __name__ == '__main__':
    import argparse
    
    # 简单的测试场景
    test_scenario = {
        'structure': 'analyze:.',
        'claude_docs': 'pack_claude_md',
        'simple_test': {
            'executor': 'claude',
            'content': 'Test command with structure: [structure.summary]',
            'params': '--help'
        }
    }
    
    # 创建模拟CLI参数
    class MockArgs:
        def __init__(self):
            self.path = '.'
            self.target = None
            
    # 执行测试
    executor = WorkflowExecutor(MockArgs())
    print("执行测试场景...")
    
    try:
        executor.execute_scenario(test_scenario)
        print("\n最终上下文变量:")
        for key, value in executor.context.items():
            print(f"  {key}: {type(value).__name__}")
            
        print(f"\n执行摘要: {executor.get_execution_summary()}")
        
    except KeyboardInterrupt:
        print("\n测试被用户中断")
    except Exception as e:
        print(f"\n测试失败: {e}")
        import traceback
        traceback.print_exc()