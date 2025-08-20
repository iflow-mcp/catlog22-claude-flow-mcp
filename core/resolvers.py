#!/usr/bin/env python3
"""
变量解析器实现
处理各种类型的变量引用和替换
"""

import re
import json
from typing import Any, Dict, List, Optional
from pathlib import Path
from .interfaces import VariableResolver, ExecutionContext


class ContextVariableResolver(VariableResolver):
    """上下文变量解析器"""
    
    def can_resolve(self, variable_expr: str) -> bool:
        """检查是否是普通的上下文变量"""
        # 匹配格式：var, var.field, var.field.subfield
        pattern = r'^[a-zA-Z_]\w*(?:\.[a-zA-Z_]\w*|\.\d+)*$'
        return bool(re.match(pattern, variable_expr))
    
    def resolve(self, variable_expr: str, context: ExecutionContext) -> Any:
        """解析上下文变量"""
        return context.get(variable_expr)


class AgentVariableResolver(VariableResolver):
    """Agent变量解析器"""
    
    def __init__(self, agent_config_path: str = "agent.json"):
        self.agent_config_path = agent_config_path
        self.agents = self._load_agents()
    
    def _load_agents(self) -> Dict[str, Any]:
        """加载agent配置"""
        try:
            agent_file = Path(self.agent_config_path)
            if agent_file.exists():
                with open(agent_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            print(f"Warning: Failed to load agent config: {e}")
        return {}
    
    def can_resolve(self, variable_expr: str) -> bool:
        """检查是否是agent变量"""
        # 匹配格式：agent:name, agent:name.field
        pattern = r'^agent:[a-zA-Z_-]+(?:\.[a-zA-Z_]+)?$'
        return bool(re.match(pattern, variable_expr))
    
    def resolve(self, variable_expr: str, context: ExecutionContext) -> Any:
        """解析agent变量"""
        # 解析agent引用：agent:name 或 agent:name.field
        if not variable_expr.startswith('agent:'):
            return None
        
        agent_ref = variable_expr[6:]  # 移除 'agent:' 前缀
        
        if '.' in agent_ref:
            agent_name, field = agent_ref.split('.', 1)
        else:
            agent_name, field = agent_ref, None
        
        if agent_name not in self.agents:
            return None
        
        agent_data = self.agents[agent_name]
        
        if field:
            value = agent_data.get(field)
        else:
            value = agent_data
        
        # 转换为字符串
        if isinstance(value, (list, dict)):
            return json.dumps(value, ensure_ascii=False)
        elif isinstance(value, bool):
            return str(value).lower()
        else:
            return str(value) if value is not None else None


class EnvironmentVariableResolver(VariableResolver):
    """环境变量解析器"""
    
    def can_resolve(self, variable_expr: str) -> bool:
        """检查是否是环境变量"""
        # 匹配格式：env:VAR_NAME
        pattern = r'^env:[A-Z_][A-Z0-9_]*$'
        return bool(re.match(pattern, variable_expr))
    
    def resolve(self, variable_expr: str, context: ExecutionContext) -> Any:
        """解析环境变量"""
        import os
        
        if not variable_expr.startswith('env:'):
            return None
        
        var_name = variable_expr[4:]  # 移除 'env:' 前缀
        return os.environ.get(var_name)


class FunctionVariableResolver(VariableResolver):
    """函数调用变量解析器"""
    
    def __init__(self):
        self.functions = {
            'now': self._now,
            'today': self._today,
            'uuid': self._uuid,
            'random': self._random,
            'len': self._len,
            'upper': self._upper,
            'lower': self._lower,
            'join': self._join,
            'split': self._split
        }
    
    def can_resolve(self, variable_expr: str) -> bool:
        """检查是否是函数调用"""
        # 匹配格式：func:name() 或 func:name(args)
        pattern = r'^func:[a-zA-Z_]\w*\([^)]*\)$'
        return bool(re.match(pattern, variable_expr))
    
    def resolve(self, variable_expr: str, context: ExecutionContext) -> Any:
        """解析函数调用"""
        if not variable_expr.startswith('func:'):
            return None
        
        func_call = variable_expr[5:]  # 移除 'func:' 前缀
        
        # 解析函数名和参数
        match = re.match(r'^([a-zA-Z_]\w*)\(([^)]*)\)$', func_call)
        if not match:
            return None
        
        func_name, args_str = match.groups()
        
        if func_name not in self.functions:
            return None
        
        # 解析参数
        args = []
        if args_str.strip():
            # 简单的参数解析（不支持复杂表达式）
            arg_parts = [arg.strip().strip('"\'') for arg in args_str.split(',')]
            args = arg_parts
        
        try:
            return self.functions[func_name](context, *args)
        except Exception as e:
            print(f"Warning: Function {func_name} failed: {e}")
            return None
    
    def _now(self, context: ExecutionContext) -> str:
        """当前时间戳"""
        import time
        return time.strftime('%Y-%m-%d %H:%M:%S')
    
    def _today(self, context: ExecutionContext) -> str:
        """今天日期"""
        import time
        return time.strftime('%Y-%m-%d')
    
    def _uuid(self, context: ExecutionContext) -> str:
        """生成UUID"""
        import uuid
        return str(uuid.uuid4())
    
    def _random(self, context: ExecutionContext, min_val: str = "0", max_val: str = "100") -> str:
        """生成随机数"""
        import random
        try:
            min_int = int(min_val)
            max_int = int(max_val)
            return str(random.randint(min_int, max_int))
        except ValueError:
            return "0"
    
    def _len(self, context: ExecutionContext, variable: str) -> str:
        """获取变量长度"""
        value = context.get(variable)
        if value is None:
            return "0"
        
        if isinstance(value, (list, dict, str)):
            return str(len(value))
        else:
            return "1"
    
    def _upper(self, context: ExecutionContext, text: str) -> str:
        """转大写"""
        return text.upper()
    
    def _lower(self, context: ExecutionContext, text: str) -> str:
        """转小写"""
        return text.lower()
    
    def _join(self, context: ExecutionContext, variable: str, separator: str = ",") -> str:
        """连接数组元素"""
        value = context.get(variable)
        if isinstance(value, list):
            return separator.join(str(item) for item in value)
        else:
            return str(value) if value is not None else ""
    
    def _split(self, context: ExecutionContext, text: str, separator: str = ",") -> str:
        """分割字符串（返回JSON数组）"""
        if isinstance(text, str):
            parts = text.split(separator)
            return json.dumps(parts, ensure_ascii=False)
        else:
            return json.dumps([str(text)], ensure_ascii=False)


class VariableResolverRegistry:
    """变量解析器注册表"""
    
    def __init__(self, agent_config_path: str = "agent.json"):
        self.resolvers = []
        self._register_default_resolvers(agent_config_path)
    
    def _register_default_resolvers(self, agent_config_path: str):
        """注册默认解析器"""
        self.register(AgentVariableResolver(agent_config_path))
        self.register(EnvironmentVariableResolver())
        self.register(FunctionVariableResolver())
        self.register(ContextVariableResolver())  # 最后注册，作为后备
    
    def register(self, resolver: VariableResolver):
        """注册解析器"""
        self.resolvers.append(resolver)
    
    def resolve(self, variable_expr: str, context: ExecutionContext) -> Any:
        """解析变量表达式"""
        for resolver in self.resolvers:
            if resolver.can_resolve(variable_expr):
                return resolver.resolve(variable_expr, context)
        return None
    
    def resolve_text(self, text: str, context: ExecutionContext) -> str:
        """解析文本中的所有变量"""
        if not isinstance(text, str):
            return text
        
        def replacer(match):
            var_expr = match.group(1)
            value = self.resolve(var_expr, context)
            
            if value is None:
                return f"[{var_expr}]"  # 保持原样
            
            return str(value)
        
        # 匹配 [variable_expression] 格式
        pattern = r'\[([^\]]+)\]'
        return re.sub(pattern, replacer, text)
    
    def extract_variables(self, text: str) -> List[str]:
        """提取文本中的所有变量表达式"""
        if not isinstance(text, str):
            return []
        
        pattern = r'\[([^\]]+)\]'
        return re.findall(pattern, text)
    
    def get_dependencies(self, text: str) -> List[str]:
        """获取文本依赖的上下文变量（不包括agent、env、func等）"""
        variables = self.extract_variables(text)
        deps = []
        
        for var in variables:
            # 只关心普通的上下文变量
            if not any(var.startswith(prefix) for prefix in ['agent:', 'env:', 'func:']):
                # 提取根变量名
                root_var = var.split('.')[0]
                if root_var not in deps:
                    deps.append(root_var)
        
        return deps