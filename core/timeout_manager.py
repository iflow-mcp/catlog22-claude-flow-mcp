#!/usr/bin/env python3
"""
超时管理器
管理不同类型操作的超时配置
"""

import json
from pathlib import Path
from typing import Dict, Any, Optional
from .logger import get_logger


class TimeoutManager:
    """超时配置管理器"""
    
    def __init__(self, config_path: str = "config.json"):
        self.logger = get_logger()
        self.config_path = config_path
        self._timeout_config = {}
        self._load_config()
    
    def _load_config(self):
        """加载超时配置"""
        try:
            config_file = Path(self.config_path)
            if config_file.exists():
                with open(config_file, 'r', encoding='utf-8') as f:
                    config_data = json.load(f)
                    self._timeout_config = config_data.get('timeout_config', {})
            
            # 设置默认值
            self._apply_defaults()
            
            self.logger.debug(f"Loaded timeout config: {self._timeout_config}")
                    
        except (json.JSONDecodeError, IOError) as e:
            self.logger.warning(f"Failed to load timeout config from {self.config_path}: {e}")
            self._apply_defaults()
    
    def _apply_defaults(self):
        """应用默认超时配置"""
        defaults = {
            "cli_commands": 3600,      # 1 hour for CLI commands
            "regular_commands": 30,    # 30 seconds for regular commands
            "toolkit_methods": 30,     # 30 seconds for toolkit methods
            "api_calls": 300,          # 5 minutes for API calls
            "file_operations": 10      # 10 seconds for file operations
        }
        
        # 只设置缺失的默认值
        for key, value in defaults.items():
            if key not in self._timeout_config:
                self._timeout_config[key] = value
    
    def get_timeout(self, operation_type: str, default: int = 30) -> int:
        """
        获取指定操作类型的超时时间
        
        Args:
            operation_type: 操作类型 (cli_commands, regular_commands, toolkit_methods, api_calls, file_operations)
            default: 默认超时时间（秒）
            
        Returns:
            超时时间（秒）
        """
        timeout = self._timeout_config.get(operation_type, default)
        
        self.logger.execution_detail("TimeoutManager", 
                                   f"Get timeout for {operation_type}", 
                                   f"{timeout}s")
        
        return timeout
    
    def get_cli_timeout(self) -> int:
        """获取CLI命令超时时间（1小时）"""
        return self.get_timeout("cli_commands", 3600)
    
    def get_regular_timeout(self) -> int:
        """获取普通命令超时时间（30秒）"""
        return self.get_timeout("regular_commands", 30)
    
    def get_toolkit_timeout(self) -> int:
        """获取工具包方法超时时间（30秒）"""
        return self.get_timeout("toolkit_methods", 30)
    
    def get_api_timeout(self) -> int:
        """获取API调用超时时间（5分钟）"""
        return self.get_timeout("api_calls", 300)
    
    def get_file_operation_timeout(self) -> int:
        """获取文件操作超时时间（10秒）"""
        return self.get_timeout("file_operations", 10)
    
    def determine_timeout_by_executor(self, executor_type: str) -> int:
        """
        根据执行器类型确定超时时间
        
        Args:
            executor_type: 执行器类型 (claude, gemini, system)
            
        Returns:
            超时时间（秒）
        """
        if executor_type.lower() in ['claude', 'gemini']:
            return self.get_cli_timeout()  # CLI工具使用1小时超时
        elif executor_type.lower() == 'system':
            return self.get_regular_timeout()  # 系统命令使用30秒超时
        else:
            return self.get_regular_timeout()  # 默认使用30秒
    
    def determine_timeout_by_command(self, command: str) -> int:
        """
        根据命令内容智能确定超时时间
        
        Args:
            command: 要执行的命令
            
        Returns:
            超时时间（秒）
        """
        command_lower = command.lower()
        
        # CLI工具命令 - 1小时
        if any(cli_tool in command_lower for cli_tool in ['claude', 'gemini', 'openai', 'anthropic']):
            return self.get_cli_timeout()
        
        # 长时间运行的命令 - 1小时
        elif any(long_cmd in command_lower for long_cmd in ['install', 'build', 'compile', 'test', 'npm', 'pip', 'conda']):
            return self.get_cli_timeout()
        
        # 文件操作命令 - 10秒
        elif any(file_cmd in command_lower for file_cmd in ['cp', 'copy', 'mv', 'move', 'rm', 'del', 'mkdir']):
            return self.get_file_operation_timeout()
        
        # 网络操作 - 5分钟
        elif any(net_cmd in command_lower for net_cmd in ['curl', 'wget', 'ping', 'ssh', 'scp']):
            return self.get_api_timeout()
        
        # 默认普通命令 - 30秒
        else:
            return self.get_regular_timeout()
    
    def get_timeout_with_context(self, executor_type: str = None, command: str = None, 
                                operation_type: str = None) -> int:
        """
        综合考虑多种因素确定超时时间
        
        Args:
            executor_type: 执行器类型
            command: 命令内容
            operation_type: 操作类型
            
        Returns:
            超时时间（秒）
        """
        # 优先级：指定的操作类型 > 命令内容分析 > 执行器类型 > 默认
        if operation_type:
            return self.get_timeout(operation_type)
        elif command:
            return self.determine_timeout_by_command(command)
        elif executor_type:
            return self.determine_timeout_by_executor(executor_type)
        else:
            return self.get_regular_timeout()


# 全局超时管理器实例
_timeout_manager = None

def get_timeout_manager(config_path: str = "config.json") -> TimeoutManager:
    """获取超时管理器单例"""
    global _timeout_manager
    if _timeout_manager is None:
        _timeout_manager = TimeoutManager(config_path)
    return _timeout_manager