#!/usr/bin/env python3
"""
执行器策略实现
实现各种类型的命令执行器
"""

import subprocess
import time
import json
from typing import Dict, Any, Optional
from .interfaces import ExecutorStrategy, ExecutionContext, StepResult, StepStatus
from .timeout_manager import get_timeout_manager
from .logger import get_logger


class ClaudeExecutor(ExecutorStrategy):
    """Claude CLI执行器"""
    
    def __init__(self):
        self.timeout_manager = get_timeout_manager()
        self.logger = get_logger()
    
    def can_handle(self, executor_type: str) -> bool:
        return executor_type.lower() in ['claude', 'claude-cli']
    
    def execute(self, command: str, params: str = "", context: ExecutionContext = None) -> StepResult:
        """执行Claude CLI命令"""
        start_time = time.time()
        
        try:
            # 构建完整命令
            # Add --verbose flag if verbose mode is enabled
            verbose_flag = " --verbose" if self.logger._verbose_enabled else ""
            
            if command:
                full_command = f'claude -p "{self._escape_quotes(command)}"{verbose_flag} {params}'.strip()
            else:
                full_command = f'claude{verbose_flag} {params}'.strip()
            
            # 获取超时配置
            timeout = self.timeout_manager.get_timeout_with_context(
                executor_type="claude", 
                command=full_command
            )
            
            self.logger.execution_detail("ClaudeExecutor", 
                                       f"Executing command with timeout {timeout}s", 
                                       full_command[:100] + "..." if len(full_command) > 100 else full_command)
            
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
        """执行系统命令"""
        if timeout is None:
            timeout = self.timeout_manager.get_cli_timeout()
        
        start_time = time.time()
        
        try:
            self.logger.debug(f"Executing system command with {timeout}s timeout: {command[:100]}...")
            
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=timeout,
                encoding='utf-8',
                errors='replace'
            )
            
            duration = time.time() - start_time
            
            command_result = {
                'command': command,
                'stdout': result.stdout,
                'stderr': result.stderr,
                'returncode': result.returncode,
                'success': result.returncode == 0
            }
            
            # Log CLI output in verbose mode
            self.logger.cli_output(
                command=command,
                stdout=result.stdout,
                stderr=result.stderr,
                returncode=result.returncode,
                duration=duration
            )
            
            return command_result
            
        except subprocess.TimeoutExpired:
            duration = time.time() - start_time
            error_result = {
                'command': command,
                'error': f'Command timeout ({timeout}s)',
                'returncode': -1,
                'success': False
            }
            
            # Log timeout error
            self.logger.cli_output(
                command=command,
                stdout="",
                stderr=f"Command timeout after {timeout} seconds",
                returncode=-1,
                duration=duration
            )
            
            return error_result
        except Exception as e:
            duration = time.time() - start_time
            error_result = {
                'command': command,
                'error': str(e),
                'returncode': -1,
                'success': False
            }
            
            # Log execution error
            self.logger.cli_output(
                command=command,
                stdout="",
                stderr=str(e),
                returncode=-1,
                duration=duration
            )
            
            return error_result


class GeminiExecutor(ExecutorStrategy):
    """Gemini CLI执行器"""
    
    def __init__(self):
        self.timeout_manager = get_timeout_manager()
        self.logger = get_logger()
    
    def can_handle(self, executor_type: str) -> bool:
        return executor_type.lower() in ['gemini', 'gemini-cli']
    
    def execute(self, command: str, params: str = "", context: ExecutionContext = None) -> StepResult:
        """执行Gemini CLI命令"""
        start_time = time.time()
        
        try:
            # 构建完整命令
            # Add --debug flag if verbose mode is enabled (Gemini CLI uses --debug for verbose output)
            verbose_flag = " --debug" if self.logger._verbose_enabled else ""
            
            if command:
                full_command = f'gemini -p "{self._escape_quotes(command)}"{verbose_flag} {params}'.strip()
            else:
                full_command = f'gemini{verbose_flag} {params}'.strip()
            
            # 获取超时配置
            timeout = self.timeout_manager.get_timeout_with_context(
                executor_type="gemini", 
                command=full_command
            )
            
            self.logger.execution_detail("GeminiExecutor", 
                                       f"Executing command with timeout {timeout}s", 
                                       full_command[:100] + "..." if len(full_command) > 100 else full_command)
            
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
        """执行系统命令"""
        if timeout is None:
            timeout = self.timeout_manager.get_cli_timeout()
        
        start_time = time.time()
        
        try:
            self.logger.debug(f"Executing system command with {timeout}s timeout: {command[:100]}...")
            
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=timeout,
                encoding='utf-8',
                errors='replace'
            )
            
            duration = time.time() - start_time
            
            command_result = {
                'command': command,
                'stdout': result.stdout,
                'stderr': result.stderr,
                'returncode': result.returncode,
                'success': result.returncode == 0
            }
            
            # Log CLI output in verbose mode
            self.logger.cli_output(
                command=command,
                stdout=result.stdout,
                stderr=result.stderr,
                returncode=result.returncode,
                duration=duration
            )
            
            return command_result
            
        except subprocess.TimeoutExpired:
            duration = time.time() - start_time
            error_result = {
                'command': command,
                'error': f'Command timeout ({timeout}s)',
                'returncode': -1,
                'success': False
            }
            
            # Log timeout error
            self.logger.cli_output(
                command=command,
                stdout="",
                stderr=f"Command timeout after {timeout} seconds",
                returncode=-1,
                duration=duration
            )
            
            return error_result
        except Exception as e:
            duration = time.time() - start_time
            error_result = {
                'command': command,
                'error': str(e),
                'returncode': -1,
                'success': False
            }
            
            # Log execution error
            self.logger.cli_output(
                command=command,
                stdout="",
                stderr=str(e),
                returncode=-1,
                duration=duration
            )
            
            return error_result


class SystemExecutor(ExecutorStrategy):
    """系统命令执行器"""
    
    def __init__(self):
        self.timeout_manager = get_timeout_manager()
        self.logger = get_logger()
    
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
            
            self.logger.execution_detail("SystemExecutor", 
                                       f"Executing command with timeout {timeout}s", 
                                       full_command[:100] + "..." if len(full_command) > 100 else full_command)
            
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
        """执行系统命令"""
        if timeout is None:
            timeout = self.timeout_manager.get_cli_timeout()
        
        start_time = time.time()
        
        try:
            self.logger.debug(f"Executing system command with {timeout}s timeout: {command[:100]}...")
            
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=timeout,
                encoding='utf-8',
                errors='replace'
            )
            
            duration = time.time() - start_time
            
            command_result = {
                'command': command,
                'stdout': result.stdout,
                'stderr': result.stderr,
                'returncode': result.returncode,
                'success': result.returncode == 0
            }
            
            # Log CLI output in verbose mode
            self.logger.cli_output(
                command=command,
                stdout=result.stdout,
                stderr=result.stderr,
                returncode=result.returncode,
                duration=duration
            )
            
            return command_result
            
        except subprocess.TimeoutExpired:
            duration = time.time() - start_time
            error_result = {
                'command': command,
                'error': f'Command timeout ({timeout}s)',
                'returncode': -1,
                'success': False
            }
            
            # Log timeout error
            self.logger.cli_output(
                command=command,
                stdout="",
                stderr=f"Command timeout after {timeout} seconds",
                returncode=-1,
                duration=duration
            )
            
            return error_result
        except Exception as e:
            duration = time.time() - start_time
            error_result = {
                'command': command,
                'error': str(e),
                'returncode': -1,
                'success': False
            }
            
            # Log execution error
            self.logger.cli_output(
                command=command,
                stdout="",
                stderr=str(e),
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