#!/usr/bin/env python3
"""
执行器策略实现
实现各种类型的命令执行器
"""

import subprocess
import time
import json
import sys
from typing import Dict, Any, Optional
from .interfaces import ExecutorStrategy, ExecutionContext, StepResult, StepStatus
from .timeout_manager import get_timeout_manager
from .logger import get_logger, get_interaction_logger
from .cli_params import get_cli_params_parser


class ClaudeExecutor(ExecutorStrategy):
    """Claude CLI执行器"""
    
    def __init__(self):
        self.timeout_manager = get_timeout_manager()
        self.logger = get_logger()
        self.interaction_logger = get_interaction_logger()
        self.params_parser = get_cli_params_parser()
    
    def can_handle(self, executor_type: str) -> bool:
        return executor_type.lower() in ['claude', 'claude-cli']
    
    def execute(self, command: str, params: str = "", context: ExecutionContext = None) -> StepResult:
        """执行Claude CLI命令"""
        start_time = time.time()
        
        try:
            # 解析和验证参数
            parsed_params = self.params_parser.parse_params(params, 'claude')
            is_valid, validation_error = self.params_parser.validate_params(parsed_params, 'claude')
            
            if not is_valid:
                self.logger.warning(f"Claude CLI parameter validation failed: {validation_error}")
            
            # 添加verbose标志（如果启用）
            if self.logger._verbose_enabled:
                parsed_params['verbose'] = True
                
            # 构建参数字符串
            params_str = self.params_parser.build_command_args(parsed_params)
            
            # 构建完整命令
            if command:
                full_command = f'claude -p "{self._escape_quotes(command)}" {params_str}'.strip()
            else:
                full_command = f'claude {params_str}'.strip()
            
            # 获取超时配置
            timeout = self.timeout_manager.get_timeout_with_context(
                executor_type="claude", 
                command=full_command
            )
            
            if self.logger._verbose_enabled:
                self.logger.debug(f"ClaudeExecutor: Executing command with timeout {timeout}s")
            
            # 执行命令
            result = self._execute_system_command(full_command, timeout=timeout)
            duration = time.time() - start_time
            
            if result['success']:
                return StepResult(
                    status=StepStatus.COMPLETED,
                    output=result,
                    duration=duration
                )
            else:
                return StepResult(
                    status=StepStatus.FAILED,
                    error=result.get('error', result.get('stderr', 'Unknown error')),
                    duration=duration
                )
                
        except Exception as e:
            duration = time.time() - start_time
            return StepResult(
                status=StepStatus.FAILED,
                error=str(e),
                duration=duration
            )
    
    def _escape_quotes(self, text: str) -> str:
        """转义引号"""
        return text.replace('"', '\\"').replace("'", "\\'")
    
    def _execute_system_command(self, command: str, timeout: int = None) -> Dict[str, Any]:
        """执行系统命令，支持流式输出捕获"""
        if timeout is None:
            timeout = self.timeout_manager.get_cli_timeout()
        
        start_time = time.time()
        
        try:
            self.logger.debug(f"Executing system command with {timeout}s timeout: {command[:100]}...")
            
            # 记录命令执行
            self.interaction_logger.log_command(command)
            
            # 检测是否为CLI命令（Claude/Gemini）
            is_cli_command = any(cli in command.lower() for cli in ['claude', 'gemini'])
            
            # 使用 Popen 支持流式输出
            process = subprocess.Popen(
                command,
                shell=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding='utf-8',
                errors='replace',
                bufsize=0 if is_cli_command else 1,  # CLI命令无缓冲，其他命令行缓冲
                universal_newlines=True
            )
            
            stdout_lines = []
            stderr_lines = []
            
            # 检查是否需要实时输出
            show_streaming = self.logger._verbose_enabled or self.logger._debug_enabled
            
            try:
                # 实时读取 stdout
                if process.stdout:
                    for line in iter(process.stdout.readline, ''):
                        if not line:
                            break
                        stdout_lines.append(line)
                        
                        # 记录到交互日志
                        self.interaction_logger.log_streaming_line(line, False)
                        
                        if show_streaming:
                            print(line.rstrip())  # 实时显示，去除多余换行
                
                # 等待进程完成并获取 stderr
                stderr_output, _ = process.communicate(timeout=timeout)
                if stderr_output:
                    stderr_lines.append(stderr_output)
                    
                    # 记录stderr到交互日志
                    self.interaction_logger.log_streaming_line(stderr_output, True)
                    
                    if show_streaming and stderr_output.strip():
                        print(f"STDERR: {stderr_output.strip()}", file=sys.stderr)
                
            except subprocess.TimeoutExpired:
                process.kill()
                # 尝试获取已经输出的内容
                try:
                    remaining_stdout, remaining_stderr = process.communicate(timeout=1)
                    if remaining_stdout:
                        stdout_lines.append(remaining_stdout)
                    if remaining_stderr:
                        stderr_lines.append(remaining_stderr)
                except:
                    pass
                raise
            
            duration = time.time() - start_time
            
            command_result = {
                'command': command,
                'stdout': ''.join(stdout_lines),
                'stderr': ''.join(stderr_lines),
                'returncode': process.returncode,
                'success': process.returncode == 0
            }
            
            # 记录最终输出到交互日志
            self.interaction_logger.log_output(command_result['stdout'], False)
            if command_result['stderr']:
                self.interaction_logger.log_output(command_result['stderr'], True)
            
            # Log CLI output in verbose mode
            self.logger.cli_output(
                command=command,
                stdout=command_result['stdout'],
                stderr=command_result['stderr'],
                returncode=process.returncode,
                duration=duration
            )
            
            return command_result
            
        except subprocess.TimeoutExpired:
            duration = time.time() - start_time
            # 收集已经捕获的输出
            collected_stdout = ''.join(stdout_lines) if 'stdout_lines' in locals() else ""
            collected_stderr = ''.join(stderr_lines) if 'stderr_lines' in locals() else ""
            
            error_result = {
                'command': command,
                'stdout': collected_stdout,
                'stderr': collected_stderr + f"\nCommand timeout after {timeout} seconds",
                'error': f'Command timeout ({timeout}s)',
                'returncode': -1,
                'success': False
            }
            
            # Log timeout error
            self.logger.cli_output(
                command=command,
                stdout=collected_stdout,
                stderr=error_result['stderr'],
                returncode=-1,
                duration=duration
            )
            
            return error_result
        except Exception as e:
            duration = time.time() - start_time
            # 收集已经捕获的输出
            collected_stdout = ''.join(stdout_lines) if 'stdout_lines' in locals() else ""
            collected_stderr = ''.join(stderr_lines) if 'stderr_lines' in locals() else ""
            
            error_result = {
                'command': command,
                'stdout': collected_stdout,
                'stderr': collected_stderr + f"\nExecution error: {str(e)}",
                'error': str(e),
                'returncode': -1,
                'success': False
            }
            
            # Log execution error
            self.logger.cli_output(
                command=command,
                stdout=collected_stdout,
                stderr=error_result['stderr'],
                returncode=-1,
                duration=duration
            )
            
            return error_result


class GeminiExecutor(ExecutorStrategy):
    """Gemini CLI执行器"""
    
    def __init__(self):
        self.timeout_manager = get_timeout_manager()
        self.logger = get_logger()
        self.interaction_logger = get_interaction_logger()
        self.params_parser = get_cli_params_parser()
    
    def can_handle(self, executor_type: str) -> bool:
        return executor_type.lower() in ['gemini', 'gemini-cli']
    
    def execute(self, command: str, params: str = "", context: ExecutionContext = None) -> StepResult:
        """执行Gemini CLI命令"""
        start_time = time.time()
        
        try:
            # 解析和验证参数
            parsed_params = self.params_parser.parse_params(params, 'gemini')
            is_valid, validation_error = self.params_parser.validate_params(parsed_params, 'gemini')
            
            if not is_valid:
                self.logger.warning(f"Gemini CLI parameter validation failed: {validation_error}")
            
            # 添加debug标志（如果启用verbose模式，Gemini CLI使用--debug用于详细输出）
            if self.logger._verbose_enabled:
                parsed_params['debug'] = True
                
            # 构建参数字符串
            params_str = self.params_parser.build_command_args(parsed_params)
            
            # 构建完整命令
            if command:
                full_command = f'gemini -p "{self._escape_quotes(command)}" {params_str}'.strip()
            else:
                full_command = f'gemini {params_str}'.strip()
            
            # 获取超时配置
            timeout = self.timeout_manager.get_timeout_with_context(
                executor_type="gemini", 
                command=full_command
            )
            
            if self.logger._verbose_enabled:
                self.logger.debug(f"GeminiExecutor: Executing command with timeout {timeout}s")
            
            # 执行命令
            result = self._execute_system_command(full_command, timeout=timeout)
            duration = time.time() - start_time
            
            if result['success']:
                return StepResult(
                    status=StepStatus.COMPLETED,
                    output=result,
                    duration=duration
                )
            else:
                return StepResult(
                    status=StepStatus.FAILED,
                    error=result.get('error', result.get('stderr', 'Unknown error')),
                    duration=duration
                )
                
        except Exception as e:
            duration = time.time() - start_time
            return StepResult(
                status=StepStatus.FAILED,
                error=str(e),
                duration=duration
            )
    
    def _escape_quotes(self, text: str) -> str:
        """转义引号"""
        return text.replace('"', '\\"').replace("'", "\\'")
    
    def _execute_system_command(self, command: str, timeout: int = None) -> Dict[str, Any]:
        """执行系统命令，支持流式输出捕获"""
        if timeout is None:
            timeout = self.timeout_manager.get_cli_timeout()
        
        start_time = time.time()
        
        try:
            self.logger.debug(f"Executing system command with {timeout}s timeout: {command[:100]}...")
            
            # 记录命令执行
            self.interaction_logger.log_command(command)
            
            # 检测是否为CLI命令（Claude/Gemini）
            is_cli_command = any(cli in command.lower() for cli in ['claude', 'gemini'])
            
            # 使用 Popen 支持流式输出
            process = subprocess.Popen(
                command,
                shell=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding='utf-8',
                errors='replace',
                bufsize=0 if is_cli_command else 1,  # CLI命令无缓冲，其他命令行缓冲
                universal_newlines=True
            )
            
            stdout_lines = []
            stderr_lines = []
            
            # 检查是否需要实时输出
            show_streaming = self.logger._verbose_enabled or self.logger._debug_enabled
            
            try:
                # 实时读取 stdout
                if process.stdout:
                    for line in iter(process.stdout.readline, ''):
                        if not line:
                            break
                        stdout_lines.append(line)
                        
                        # 记录到交互日志
                        self.interaction_logger.log_streaming_line(line, False)
                        
                        if show_streaming:
                            print(line.rstrip())  # 实时显示，去除多余换行
                
                # 等待进程完成并获取 stderr
                stderr_output, _ = process.communicate(timeout=timeout)
                if stderr_output:
                    stderr_lines.append(stderr_output)
                    
                    # 记录stderr到交互日志
                    self.interaction_logger.log_streaming_line(stderr_output, True)
                    
                    if show_streaming and stderr_output.strip():
                        print(f"STDERR: {stderr_output.strip()}", file=sys.stderr)
                
            except subprocess.TimeoutExpired:
                process.kill()
                # 尝试获取已经输出的内容
                try:
                    remaining_stdout, remaining_stderr = process.communicate(timeout=1)
                    if remaining_stdout:
                        stdout_lines.append(remaining_stdout)
                    if remaining_stderr:
                        stderr_lines.append(remaining_stderr)
                except:
                    pass
                raise
            
            duration = time.time() - start_time
            
            command_result = {
                'command': command,
                'stdout': ''.join(stdout_lines),
                'stderr': ''.join(stderr_lines),
                'returncode': process.returncode,
                'success': process.returncode == 0
            }
            
            # 记录最终输出到交互日志
            self.interaction_logger.log_output(command_result['stdout'], False)
            if command_result['stderr']:
                self.interaction_logger.log_output(command_result['stderr'], True)
            
            # Log CLI output in verbose mode
            self.logger.cli_output(
                command=command,
                stdout=command_result['stdout'],
                stderr=command_result['stderr'],
                returncode=process.returncode,
                duration=duration
            )
            
            return command_result
            
        except subprocess.TimeoutExpired:
            duration = time.time() - start_time
            # 收集已经捕获的输出
            collected_stdout = ''.join(stdout_lines) if 'stdout_lines' in locals() else ""
            collected_stderr = ''.join(stderr_lines) if 'stderr_lines' in locals() else ""
            
            error_result = {
                'command': command,
                'stdout': collected_stdout,
                'stderr': collected_stderr + f"\nCommand timeout after {timeout} seconds",
                'error': f'Command timeout ({timeout}s)',
                'returncode': -1,
                'success': False
            }
            
            # Log timeout error
            self.logger.cli_output(
                command=command,
                stdout=collected_stdout,
                stderr=error_result['stderr'],
                returncode=-1,
                duration=duration
            )
            
            return error_result
        except Exception as e:
            duration = time.time() - start_time
            # 收集已经捕获的输出
            collected_stdout = ''.join(stdout_lines) if 'stdout_lines' in locals() else ""
            collected_stderr = ''.join(stderr_lines) if 'stderr_lines' in locals() else ""
            
            error_result = {
                'command': command,
                'stdout': collected_stdout,
                'stderr': collected_stderr + f"\nExecution error: {str(e)}",
                'error': str(e),
                'returncode': -1,
                'success': False
            }
            
            # Log execution error
            self.logger.cli_output(
                command=command,
                stdout=collected_stdout,
                stderr=error_result['stderr'],
                returncode=-1,
                duration=duration
            )
            
            return error_result


class SystemExecutor(ExecutorStrategy):
    """系统命令执行器"""
    
    def __init__(self):
        self.timeout_manager = get_timeout_manager()
        self.logger = get_logger()
        self.interaction_logger = get_interaction_logger()
    
    def can_handle(self, executor_type: str) -> bool:
        return executor_type.lower() in ['system', 'shell', 'bash', 'cmd']
    
    def execute(self, command: str, params: str = "", context: ExecutionContext = None) -> StepResult:
        """执行系统命令"""
        start_time = time.time()
        
        try:
            # 构建完整命令
            full_command = f'{command} {params}'.strip()
            
            # 获取超时配置
            timeout = self.timeout_manager.get_timeout_with_context(
                executor_type="system", 
                command=full_command
            )
            
            if self.logger._verbose_enabled:
                self.logger.debug(f"SystemExecutor: Executing command with timeout {timeout}s")
            
            # 执行命令
            result = self._execute_system_command(full_command, timeout=timeout)
            duration = time.time() - start_time
            
            if result['success']:
                return StepResult(
                    status=StepStatus.COMPLETED,
                    output=result,
                    duration=duration
                )
            else:
                return StepResult(
                    status=StepStatus.FAILED,
                    error=result.get('error', result.get('stderr', 'Unknown error')),
                    duration=duration
                )
                
        except Exception as e:
            duration = time.time() - start_time
            return StepResult(
                status=StepStatus.FAILED,
                error=str(e),
                duration=duration
            )
    
    def _execute_system_command(self, command: str, timeout: int = None) -> Dict[str, Any]:
        """执行系统命令，支持流式输出捕获"""
        if timeout is None:
            timeout = self.timeout_manager.get_cli_timeout()
        
        start_time = time.time()
        
        try:
            self.logger.debug(f"Executing system command with {timeout}s timeout: {command[:100]}...")
            
            # 记录命令执行
            self.interaction_logger.log_command(command)
            
            # 检测是否为CLI命令（Claude/Gemini）
            is_cli_command = any(cli in command.lower() for cli in ['claude', 'gemini'])
            
            # 使用 Popen 支持流式输出
            process = subprocess.Popen(
                command,
                shell=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding='utf-8',
                errors='replace',
                bufsize=0 if is_cli_command else 1,  # CLI命令无缓冲，其他命令行缓冲
                universal_newlines=True
            )
            
            stdout_lines = []
            stderr_lines = []
            
            # 检查是否需要实时输出
            show_streaming = self.logger._verbose_enabled or self.logger._debug_enabled
            
            try:
                # 实时读取 stdout
                if process.stdout:
                    for line in iter(process.stdout.readline, ''):
                        if not line:
                            break
                        stdout_lines.append(line)
                        
                        # 记录到交互日志
                        self.interaction_logger.log_streaming_line(line, False)
                        
                        if show_streaming:
                            print(line.rstrip())  # 实时显示，去除多余换行
                
                # 等待进程完成并获取 stderr
                stderr_output, _ = process.communicate(timeout=timeout)
                if stderr_output:
                    stderr_lines.append(stderr_output)
                    
                    # 记录stderr到交互日志
                    self.interaction_logger.log_streaming_line(stderr_output, True)
                    
                    if show_streaming and stderr_output.strip():
                        print(f"STDERR: {stderr_output.strip()}", file=sys.stderr)
                
            except subprocess.TimeoutExpired:
                process.kill()
                # 尝试获取已经输出的内容
                try:
                    remaining_stdout, remaining_stderr = process.communicate(timeout=1)
                    if remaining_stdout:
                        stdout_lines.append(remaining_stdout)
                    if remaining_stderr:
                        stderr_lines.append(remaining_stderr)
                except:
                    pass
                raise
            
            duration = time.time() - start_time
            
            command_result = {
                'command': command,
                'stdout': ''.join(stdout_lines),
                'stderr': ''.join(stderr_lines),
                'returncode': process.returncode,
                'success': process.returncode == 0
            }
            
            # 记录最终输出到交互日志
            self.interaction_logger.log_output(command_result['stdout'], False)
            if command_result['stderr']:
                self.interaction_logger.log_output(command_result['stderr'], True)
            
            # Log CLI output in verbose mode
            self.logger.cli_output(
                command=command,
                stdout=command_result['stdout'],
                stderr=command_result['stderr'],
                returncode=process.returncode,
                duration=duration
            )
            
            return command_result
            
        except subprocess.TimeoutExpired:
            duration = time.time() - start_time
            # 收集已经捕获的输出
            collected_stdout = ''.join(stdout_lines) if 'stdout_lines' in locals() else ""
            collected_stderr = ''.join(stderr_lines) if 'stderr_lines' in locals() else ""
            
            error_result = {
                'command': command,
                'stdout': collected_stdout,
                'stderr': collected_stderr + f"\nCommand timeout after {timeout} seconds",
                'error': f'Command timeout ({timeout}s)',
                'returncode': -1,
                'success': False
            }
            
            # Log timeout error
            self.logger.cli_output(
                command=command,
                stdout=collected_stdout,
                stderr=error_result['stderr'],
                returncode=-1,
                duration=duration
            )
            
            return error_result
        except Exception as e:
            duration = time.time() - start_time
            # 收集已经捕获的输出
            collected_stdout = ''.join(stdout_lines) if 'stdout_lines' in locals() else ""
            collected_stderr = ''.join(stderr_lines) if 'stderr_lines' in locals() else ""
            
            error_result = {
                'command': command,
                'stdout': collected_stdout,
                'stderr': collected_stderr + f"\nExecution error: {str(e)}",
                'error': str(e),
                'returncode': -1,
                'success': False
            }
            
            # Log execution error
            self.logger.cli_output(
                command=command,
                stdout=collected_stdout,
                stderr=error_result['stderr'],
                returncode=-1,
                duration=duration
            )
            
            return error_result


class ExecutorRegistry:
    """执行器注册表"""
    
    def __init__(self):
        self.executors = []
        self._register_default_executors()
    
    def _register_default_executors(self):
        """注册默认执行器"""
        self.register(ClaudeExecutor())
        self.register(GeminiExecutor())
        self.register(SystemExecutor())
    
    def register(self, executor: ExecutorStrategy):
        """注册执行器"""
        self.executors.append(executor)
    
    def get_executor(self, executor_type: str) -> Optional[ExecutorStrategy]:
        """获取支持指定类型的执行器"""
        for executor in self.executors:
            if executor.can_handle(executor_type):
                return executor
        return None
    
    def list_supported_types(self) -> list[str]:
        """列出所有支持的执行器类型"""
        types = []
        for executor in self.executors:
            # 这里需要执行器提供支持的类型列表
            # 暂时硬编码一些常见类型
            if isinstance(executor, ClaudeExecutor):
                types.extend(['claude', 'claude-cli'])
            elif isinstance(executor, GeminiExecutor):
                types.extend(['gemini', 'gemini-cli'])
            elif isinstance(executor, SystemExecutor):
                types.extend(['system', 'shell', 'bash', 'cmd'])
        return types