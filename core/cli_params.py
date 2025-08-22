#!/usr/bin/env python3
"""
CLI参数管理系统
处理Claude和Gemini CLI的参数解析、验证和构建
"""

import re
from typing import Dict, List, Tuple, Any, Optional, Union
from .logger import get_logger

# Claude CLI支持的参数配置
CLAUDE_CLI_PARAMS = {
    'permission-mode': ['acceptEdits', 'bypassPermissions', 'default', 'plan'],
    'output-format': ['text', 'json', 'stream-json'],
    'input-format': ['text', 'stream-json'],
    'model': True,  # 接受任意字符串值
    'fallback-model': True,
    'allowedTools': True,
    'allowed-tools': True,
    'disallowedTools': True, 
    'disallowed-tools': True,
    'mcp-config': True,
    'append-system-prompt': True,
    'add-dir': True,
    'session-id': True,
    'settings': True,
    # 布尔标志（无值参数）
    'debug': False,
    'verbose': False,
    'print': False,
    'mcp-debug': False,
    'dangerously-skip-permissions': False,
    'replay-user-messages': False,
    'continue': False,
    'ide': False,
    'strict-mcp-config': False,
    'version': False,
    'help': False
}

# Gemini CLI支持的参数配置
GEMINI_CLI_PARAMS = {
    'model': True,
    'prompt': True,
    'prompt-interactive': True,
    'sandbox-image': True,
    'approval-mode': ['default', 'auto_edit', 'yolo'],
    'telemetry-target': ['local', 'gcp'],
    'telemetry-otlp-endpoint': True,
    'telemetry-otlp-protocol': ['grpc', 'http'],
    'telemetry-outfile': True,
    'allowed-mcp-server-names': True,
    'extensions': True,
    'proxy': True,
    'include-directories': True,
    # 布尔标志（无值参数）
    'sandbox': False,
    'debug': False,
    'all-files': False,
    'all_files': False,  # deprecated but still supported
    'show-memory-usage': False,
    'show_memory_usage': False,  # deprecated but still supported
    'yolo': False,
    'telemetry': False,
    'telemetry-log-prompts': False,
    'checkpointing': False,
    'experimental-acp': False,
    'list-extensions': False,
    'version': False,
    'help': False
}

# 参数别名映射（向后兼容性）
PARAM_ALIASES = {
    'allowed-tools': 'allowedTools',
    'disallowed-tools': 'disallowedTools',
    'all_files': 'all-files',
    'show_memory_usage': 'show-memory-usage'
}

# 参数值映射（修正常见错误）
PARAM_VALUE_MAPPINGS = {
    'output-format': {
        'markdown': 'text',  # Claude不支持markdown格式，映射为text
        'md': 'text',
        'txt': 'text'
    },
    'permission-mode': {
        'accept': 'acceptEdits',
        'bypass': 'bypassPermissions',
        'def': 'default'
    },
    'approval-mode': {
        'auto': 'auto_edit',
        'yes': 'yolo',
        'default': 'default'
    }
}


class CLIParamsParser:
    """CLI参数解析器"""
    
    def __init__(self):
        self.logger = get_logger()
        
    def parse_params(self, params_str: str, cli_type: str) -> Dict[str, Any]:
        """
        解析参数字符串为结构化参数
        
        Args:
            params_str: 参数字符串，如 "--permission-mode plan --debug"
            cli_type: CLI类型，'claude' 或 'gemini'
            
        Returns:
            解析后的参数字典
        """
        if not params_str or not params_str.strip():
            return {}
            
        # 获取对应CLI的参数配置
        config = CLAUDE_CLI_PARAMS if cli_type.lower() == 'claude' else GEMINI_CLI_PARAMS
        
        params = {}
        tokens = self._tokenize_params(params_str)
        i = 0
        
        while i < len(tokens):
            token = tokens[i]
            
            # 跳过非参数token
            if not token.startswith('-'):
                i += 1
                continue
                
            # 处理参数名
            param_name = token.lstrip('-')
            
            # 处理别名
            if param_name in PARAM_ALIASES:
                param_name = PARAM_ALIASES[param_name]
                
            # 检查参数是否被支持
            if param_name not in config:
                self.logger.warning(f"Unsupported parameter for {cli_type}: --{param_name}")
                i += 1
                continue
                
            param_config = config[param_name]
            
            # 布尔标志参数（无值）
            if param_config is False:
                params[param_name] = True
                i += 1
            else:
                # 需要值的参数
                if i + 1 < len(tokens) and not tokens[i + 1].startswith('-'):
                    value = tokens[i + 1]
                    
                    # 应用值映射
                    if param_name in PARAM_VALUE_MAPPINGS:
                        value = PARAM_VALUE_MAPPINGS[param_name].get(value, value)
                    
                    # 验证值
                    if isinstance(param_config, list):
                        if value not in param_config:
                            self.logger.warning(
                                f"Invalid value '{value}' for --{param_name}. "
                                f"Valid values: {param_config}"
                            )
                            # 尝试找到最接近的匹配
                            closest = self._find_closest_value(value, param_config)
                            if closest:
                                self.logger.info(f"Using closest match: {closest}")
                                value = closest
                    
                    params[param_name] = value
                    i += 2
                else:
                    self.logger.warning(f"Missing value for parameter --{param_name}")
                    i += 1
                    
        return params
    
    def validate_params(self, params: Dict[str, Any], cli_type: str) -> Tuple[bool, str]:
        """
        验证参数有效性
        
        Args:
            params: 参数字典
            cli_type: CLI类型
            
        Returns:
            (is_valid, error_message)
        """
        config = CLAUDE_CLI_PARAMS if cli_type.lower() == 'claude' else GEMINI_CLI_PARAMS
        errors = []
        
        for param_name, value in params.items():
            if param_name not in config:
                errors.append(f"Unsupported parameter: --{param_name}")
                continue
                
            param_config = config[param_name]
            
            # 检查列表类型参数的值
            if isinstance(param_config, list):
                if value not in param_config:
                    errors.append(
                        f"Invalid value '{value}' for --{param_name}. "
                        f"Valid values: {param_config}"
                    )
            
            # 检查布尔类型参数
            elif param_config is False:
                if not isinstance(value, bool):
                    errors.append(f"Parameter --{param_name} should be a boolean flag")
        
        is_valid = len(errors) == 0
        error_message = "; ".join(errors) if errors else ""
        
        return is_valid, error_message
    
    def build_command_args(self, params: Dict[str, Any]) -> str:
        """
        构建CLI命令参数字符串
        
        Args:
            params: 参数字典
            
        Returns:
            命令参数字符串
        """
        if not params:
            return ""
            
        args = []
        
        for param_name, value in params.items():
            if isinstance(value, bool) and value:
                # 布尔标志参数
                args.append(f"--{param_name}")
            elif not isinstance(value, bool):
                # 带值参数
                # 处理包含空格的值
                if ' ' in str(value):
                    args.append(f'--{param_name} "{value}"')
                else:
                    args.append(f"--{param_name} {value}")
        
        return " ".join(args)
    
    def _tokenize_params(self, params_str: str) -> List[str]:
        """
        将参数字符串分解为tokens
        处理引号内的空格
        """
        # 使用正则表达式处理引号
        pattern = r'("[^"]*"|\S+)'
        tokens = re.findall(pattern, params_str)
        
        # 去除引号
        return [token.strip('"') for token in tokens]
    
    def _find_closest_value(self, value: str, valid_values: List[str]) -> Optional[str]:
        """
        找到最相近的有效值
        使用简单的字符串相似度
        """
        if not valid_values:
            return None
            
        value_lower = value.lower()
        best_match = None
        best_score = 0
        
        for valid_value in valid_values:
            valid_lower = valid_value.lower()
            
            # 计算相似度（简单的包含关系）
            if value_lower in valid_lower or valid_lower in value_lower:
                score = min(len(value_lower), len(valid_lower))
                if score > best_score:
                    best_score = score
                    best_match = valid_value
        
        return best_match if best_score > 0 else None


# 提供便捷的全局解析器实例
_global_parser = None

def get_cli_params_parser() -> CLIParamsParser:
    """获取全局CLI参数解析器实例"""
    global _global_parser
    if _global_parser is None:
        _global_parser = CLIParamsParser()
    return _global_parser