#!/usr/bin/env python3
"""
核心接口定义
定义系统的抽象基类和接口
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional, List
from dataclasses import dataclass
from enum import Enum


class StepStatus(Enum):
    """步骤执行状态"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class StepResult:
    """步骤执行结果"""
    status: StepStatus
    output: Any = None
    error: Optional[str] = None
    duration: float = 0.0
    metadata: Dict[str, Any] = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


class ExecutionContext:
    """执行上下文管理器"""
    
    def __init__(self):
        self._store: Dict[str, Any] = {}
        self._history: List[Dict[str, Any]] = []
    
    def get(self, key: str, default: Any = None) -> Any:
        """获取上下文变量"""
        # 支持嵌套访问，如 'var.field.subfield'
        keys = key.split('.')
        value = self._store.get(keys[0], default)
        
        for k in keys[1:]:
            if isinstance(value, dict):
                value = value.get(k, default)
            elif isinstance(value, list) and k.isdigit():
                try:
                    index = int(k)
                    value = value[index] if 0 <= index < len(value) else default
                except (ValueError, IndexError):
                    return default
            else:
                return default
                
        return value
    
    def set(self, key: str, value: Any) -> None:
        """设置上下文变量"""
        self._store[key] = value
        self._history.append({
            'action': 'set',
            'key': key,
            'value': type(value).__name__,
            'timestamp': self._current_timestamp()
        })
    
    def has(self, key: str) -> bool:
        """检查变量是否存在"""
        return key in self._store
    
    def update(self, data: Dict[str, Any]) -> None:
        """批量更新变量"""
        self._store.update(data)
        self._history.append({
            'action': 'update',
            'keys': list(data.keys()),
            'timestamp': self._current_timestamp()
        })
    
    
    def get_history(self) -> List[Dict[str, Any]]:
        """获取操作历史"""
        return self._history.copy()
    
    def clear(self) -> None:
        """清空上下文"""
        self._store.clear()
        self._history.append({
            'action': 'clear',
            'timestamp': self._current_timestamp()
        })
    
    def keys(self) -> List[str]:
        """获取所有变量名"""
        return list(self._store.keys())
    
    @staticmethod
    def _current_timestamp() -> str:
        """获取当前时间戳"""
        import time
        return time.strftime('%Y-%m-%d %H:%M:%S')


class BaseStep(ABC):
    """步骤抽象基类"""
    
    def __init__(self, name: str, config: Dict[str, Any] = None):
        self.name = name
        self.config = config or {}
    
    @abstractmethod
    def validate(self, context: ExecutionContext) -> tuple[bool, Optional[str]]:
        """验证步骤配置和前置条件
        
        Returns:
            tuple: (is_valid, error_message)
        """
        pass
    
    @abstractmethod
    def execute(self, context: ExecutionContext) -> StepResult:
        """执行步骤
        
        Args:
            context: 执行上下文
            
        Returns:
            StepResult: 执行结果
        """
        pass
    
    def rollback(self, context: ExecutionContext) -> bool:
        """回滚步骤（可选实现）
        
        Args:
            context: 执行上下文
            
        Returns:
            bool: 是否回滚成功
        """
        return True
    
    def get_dependencies(self) -> List[str]:
        """获取步骤依赖的变量列表"""
        return []
    
    def get_outputs(self) -> List[str]:
        """获取步骤产生的输出变量列表"""
        return [self.name]


class ExecutorStrategy(ABC):
    """执行器策略抽象基类"""
    
    @abstractmethod
    def can_handle(self, executor_type: str) -> bool:
        """检查是否能处理指定类型的执行器"""
        pass
    
    @abstractmethod
    def execute(self, command: str, params: str = "", context: ExecutionContext = None) -> StepResult:
        """执行命令
        
        Args:
            command: 要执行的命令
            params: 命令参数
            context: 执行上下文
            
        Returns:
            StepResult: 执行结果
        """
        pass


class VariableResolver(ABC):
    """变量解析器抽象基类"""
    
    @abstractmethod
    def can_resolve(self, variable_expr: str) -> bool:
        """检查是否能解析指定的变量表达式"""
        pass
    
    @abstractmethod
    def resolve(self, variable_expr: str, context: ExecutionContext) -> Any:
        """解析变量值
        
        Args:
            variable_expr: 变量表达式，如 'var.field', 'agent:name.field'
            context: 执行上下文
            
        Returns:
            Any: 解析后的值
        """
        pass


class Plugin(ABC):
    """插件抽象基类"""
    
    @property
    @abstractmethod
    def name(self) -> str:
        """插件名称"""
        pass
    
    def on_workflow_start(self, context: ExecutionContext) -> None:
        """工作流开始时触发"""
        pass
    
    def on_workflow_complete(self, context: ExecutionContext, success: bool) -> None:
        """工作流完成时触发"""
        pass
    
    def on_step_start(self, step: BaseStep, context: ExecutionContext) -> None:
        """步骤开始时触发"""
        pass
    
    def on_step_complete(self, step: BaseStep, result: StepResult, context: ExecutionContext) -> None:
        """步骤完成时触发"""
        pass
    
    def on_error(self, step: BaseStep, error: Exception, context: ExecutionContext) -> bool:
        """错误发生时触发
        
        Returns:
            bool: 是否已处理错误（True表示继续执行，False表示中断）
        """
        return False


class StorageBackend(ABC):
    """存储后端抽象基类"""
    
    @abstractmethod
    def save(self, key: str, value: Any) -> bool:
        """保存数据"""
        pass
    
    @abstractmethod
    def load(self, key: str, default: Any = None) -> Any:
        """加载数据"""
        pass
    
    @abstractmethod
    def exists(self, key: str) -> bool:
        """检查数据是否存在"""
        pass
    
    @abstractmethod
    def delete(self, key: str) -> bool:
        """删除数据"""
        pass
    
    @abstractmethod
    def keys(self) -> List[str]:
        """获取所有键"""
        pass


class Middleware(ABC):
    """中间件抽象基类"""
    
    @abstractmethod
    def before_step(self, step: BaseStep, context: ExecutionContext) -> bool:
        """步骤执行前调用
        
        Returns:
            bool: 是否继续执行步骤
        """
        pass
    
    @abstractmethod
    def after_step(self, step: BaseStep, result: StepResult, context: ExecutionContext) -> StepResult:
        """步骤执行后调用
        
        Returns:
            StepResult: 可能被修改的执行结果
        """
        pass


@dataclass
class WorkflowConfig:
    """工作流配置"""
    name: str = "Workflow"
    description: str = ""
    steps: List[Dict[str, Any]] = None
    variables: Dict[str, Any] = None
    plugins: List[str] = None
    middleware: List[str] = None
    retry_policy: Dict[str, Any] = None
    error_handling: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.steps is None:
            self.steps = []
        if self.variables is None:
            self.variables = {}
        if self.plugins is None:
            self.plugins = []
        if self.middleware is None:
            self.middleware = []
        if self.retry_policy is None:
            self.retry_policy = {"max_retries": 0, "backoff": 1.0}
        if self.error_handling is None:
            # default compatible error handling config
            self.error_handling = {"mode": "stop_on_error", "max_retries": 0, "retry_delay": 1.0, "retry_backoff": 2.0}