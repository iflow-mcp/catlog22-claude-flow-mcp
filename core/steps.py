#!/usr/bin/env python3
"""
具体步骤实现
实现各种类型的工作流步骤
"""

import time
import re
import json
import signal
from typing import Any, Dict, List, Optional, Union
from .interfaces import BaseStep, ExecutionContext, StepResult, StepStatus
from .errors import FlowError, ErrorMapper, ExecutionError, ErrorSeverity, ErrorContext
from .logger import get_logger
from .timeout_manager import get_timeout_manager


class ToolkitStep(BaseStep):
    """工具包方法调用步骤"""
    
    def __init__(self, name: str, method: str, params: Union[str, Dict[str, Any]] = None, toolkit=None):
        super().__init__(name)
        self.method = method
        self.params = params
        self.toolkit = toolkit
        self.logger = get_logger()
        self.timeout_manager = get_timeout_manager()
    
    def validate(self, context: ExecutionContext) -> tuple[bool, Optional[str]]:
        """验证工具包方法是否存在"""
        if not self.toolkit:
            return False, "Toolkit not provided"
        
        if not hasattr(self.toolkit, 'methods') or self.method not in self.toolkit.methods:
            return False, f"Method '{self.method}' not found in toolkit"
        
        return True, None
    
    def execute(self, context: ExecutionContext) -> StepResult:
        """执行工具包方法"""
        start_time = time.time()
        
        try:
            self.logger.execution_detail("ToolkitStep", f"Starting execution of {self.method}")
            
            # Pre-execution validation
            is_valid, error_msg = self.validate(context)
            if not is_valid:
                raise ExecutionError(f"Toolkit step validation failed: {error_msg}", self.name, self.method)
            
            # 解析参数
            self.logger.execution_detail("ToolkitStep", "Resolving parameters")
            if isinstance(self.params, str):
                resolved_params = self._resolve_variables(self.params, context)
            elif isinstance(self.params, dict):
                resolved_params = self._resolve_dict_variables(self.params, context)
            else:
                resolved_params = self.params
            
            # Log method call
            self.logger.method_call(self.method, resolved_params)
            
            # 获取超时配置
            timeout = self.timeout_manager.get_toolkit_timeout()
            
            # 调用方法
            method_func = self.toolkit.methods[self.method]
            
            self.logger.execution_detail("ToolkitStep", 
                                       f"Calling {self.method} with {timeout}s timeout")
            
            # 使用超时执行方法
            result = self._execute_method_with_timeout(method_func, resolved_params, timeout)
            
            # Log result details
            result_type = type(result).__name__
            result_size = None
            if isinstance(result, dict):
                result_size = len(result)
            elif isinstance(result, (list, str)):
                result_size = len(result)
                
            self.logger.method_result(self.method, result_type, result_size)
            
            duration = time.time() - start_time
            
            return StepResult(
                status=StepStatus.COMPLETED,
                output=result,
                duration=duration,
                metadata={
                    'method': self.method,
                    'params': resolved_params,
                    'type': 'toolkit'
                }
            )
            
        except FlowError:
            # Re-raise Flow errors
            raise
            
        except Exception as e:
            duration = time.time() - start_time
            self.logger.exception(f"Unexpected error in toolkit step {self.name}: {e}")
            
            # Map to Flow error
            flow_error = ErrorMapper.map_exception(e, self.name, method_name=self.method)
            
            return StepResult(
                status=StepStatus.FAILED,
                error=str(e),
                duration=duration,
                metadata={
                    'method': self.method,
                    'params': self.params,
                    'type': 'toolkit'
                }
            )
    
    def _execute_method_with_timeout(self, method_func, params, timeout: int):
        """
        在超时限制内执行方法
        
        Args:
            method_func: 要执行的方法
            params: 方法参数
            timeout: 超时时间（秒）
            
        Returns:
            方法执行结果
            
        Raises:
            TimeoutError: 如果方法执行超时
        """
        import concurrent.futures
        
        def execute_method():
            """执行实际方法"""
            try:
                if params:
                    if isinstance(params, str):
                        return method_func(params)
                    elif isinstance(params, dict):
                        return method_func(**params)
                    else:
                        return method_func(params)
                else:
                    return method_func()
            except Exception as e:
                # 在线程中重新抛出异常
                raise e
        
        # 使用ThreadPoolExecutor来执行带超时的方法
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(execute_method)
            
            try:
                result = future.result(timeout=timeout)
                return result
            except concurrent.futures.TimeoutError:
                self.logger.error(f"Method {self.method} timed out after {timeout} seconds")
                raise ExecutionError(
                    f"Method {self.method} execution timed out after {timeout} seconds",
                    self.name, self.method, ErrorSeverity.HIGH
                )
            except Exception as e:
                # 重新抛出其他异常
                raise e
    
    def get_dependencies(self) -> List[str]:
        """获取参数中引用的变量"""
        deps = []
        if isinstance(self.params, str):
            deps.extend(self._extract_variables(self.params))
        elif isinstance(self.params, dict):
            for value in self.params.values():
                if isinstance(value, str):
                    deps.extend(self._extract_variables(value))
        return deps
    
    def _resolve_variables(self, text: str, context: ExecutionContext) -> str:
        """解析字符串中的变量"""
        if not isinstance(text, str):
            return text
        
        def replacer(match):
            var_path = match.group(1)
            value = context.get(var_path)
            
            if value is None:
                return f"[{var_path}]"  # 保持原样
            
            if isinstance(value, (dict, list)):
                return json.dumps(value, ensure_ascii=False)
            else:
                return str(value)
        
        pattern = r'\[([a-zA-Z_]\w*(?:\.[a-zA-Z_]\w*|\.\d+)*)\]'
        return re.sub(pattern, replacer, text)
    
    def _resolve_dict_variables(self, data: Dict[str, Any], context: ExecutionContext) -> Dict[str, Any]:
        """解析字典中的变量"""
        result = {}
        for key, value in data.items():
            if isinstance(value, str):
                result[key] = self._resolve_variables(value, context)
            elif isinstance(value, dict):
                result[key] = self._resolve_dict_variables(value, context)
            elif isinstance(value, list):
                result[key] = [
                    self._resolve_variables(item, context) if isinstance(item, str) else item
                    for item in value
                ]
            else:
                result[key] = value
        return result
    
    def _extract_variables(self, text: str) -> List[str]:
        """提取字符串中的变量名"""
        if not isinstance(text, str):
            return []
        
        pattern = r'\[([a-zA-Z_]\w*(?:\.[a-zA-Z_]\w*|\.\d+)*)\]'
        matches = re.findall(pattern, text)
        return [match.split('.')[0] for match in matches]  # 只返回根变量名


class CLIStep(BaseStep):
    """CLI命令执行步骤"""
    
    def __init__(self, name: str, executor: str, content: str = "", params: str = "", executor_strategy=None):
        super().__init__(name)
        self.executor = executor
        self.content = content
        self.params = params
        self.executor_strategy = executor_strategy
        self.logger = get_logger()
    
    def validate(self, context: ExecutionContext) -> tuple[bool, Optional[str]]:
        """验证执行器是否可用"""
        if not self.executor_strategy:
            return False, "Executor strategy not provided"
        
        if not self.executor_strategy.can_handle(self.executor):
            return False, f"Executor '{self.executor}' not supported"
        
        return True, None
    
    def execute(self, context: ExecutionContext) -> StepResult:
        """执行CLI命令"""
        start_time = time.time()
        
        try:
            self.logger.debug(f"Executing CLI step: {self.name}, executor: {self.executor}")
            
            # Pre-execution validation
            is_valid, error_msg = self.validate(context)
            if not is_valid:
                raise ValidationError(f"CLI step validation failed: {error_msg}", self.name)
            
            # 解析变量
            resolved_content = self._resolve_variables(self.content, context)
            resolved_params = self._resolve_variables(self.params, context)
            
            self.logger.debug(f"Resolved content: {resolved_content}")
            self.logger.debug(f"Resolved params: {resolved_params}")
            
            # 构建命令
            if resolved_content:
                command = resolved_content
            else:
                command = ""
                
            if not command.strip():
                self.logger.warning(f"Empty command in CLI step: {self.name}")
            
            # 执行命令 with error handling
            try:
                result = self.executor_strategy.execute(command, resolved_params, context)
                
                # Ensure result has proper metadata
                result.metadata = result.metadata or {}
                result.metadata.update({
                    'executor': self.executor,
                    'content': resolved_content,
                    'params': resolved_params,
                    'type': 'cli'
                })
                
                # Check for executor-specific errors
                if result.status == StepStatus.FAILED:
                    # Map common CLI errors to Flow errors
                    error_msg = result.error or "CLI execution failed"
                    if "not found" in error_msg.lower() or "no such file" in error_msg.lower():
                        raise FileSystemError(
                            f"CLI command not found: {error_msg}",
                            severity=ErrorSeverity.HIGH
                        )
                    elif "permission denied" in error_msg.lower():
                        raise FileSystemError(
                            f"CLI permission error: {error_msg}",
                            severity=ErrorSeverity.HIGH
                        )
                    else:
                        raise ExecutionError(
                            f"CLI execution failed: {error_msg}",
                            self.name, self.executor, ErrorSeverity.MEDIUM
                        )
                
                self.logger.debug(f"CLI step completed with status: {result.status.value}")
                return result
                
            except Exception as executor_error:
                # Map executor errors
                flow_error = ErrorMapper.map_exception(executor_error, self.name, method_name=self.executor)
                flow_error.context = ErrorContext(
                    step_name=self.name,
                    method_name=self.executor,
                    parameters={'command': command, 'params': resolved_params}
                )
                raise flow_error
            
        except FlowError:
            # Re-raise Flow errors
            raise
            
        except Exception as e:
            duration = time.time() - start_time
            self.logger.exception(f"Unexpected error in CLI step {self.name}: {e}")
            
            # Map to Flow error
            flow_error = ErrorMapper.map_exception(e, self.name, method_name=self.executor)
            
            return StepResult(
                status=StepStatus.FAILED,
                error=flow_error.message,
                duration=duration,
                metadata={
                    'executor': self.executor,
                    'content': self.content,
                    'params': self.params,
                    'type': 'cli',
                    'error_type': type(e).__name__,
                    'flow_error_severity': flow_error.severity.value
                }
            )
    
    def get_dependencies(self) -> List[str]:
        """获取内容和参数中引用的变量"""
        deps = []
        deps.extend(self._extract_variables(self.content))
        deps.extend(self._extract_variables(self.params))
        return deps
    
    def _resolve_variables(self, text: str, context: ExecutionContext) -> str:
        """解析字符串中的变量"""
        if not isinstance(text, str):
            return text
        
        def replacer(match):
            var_path = match.group(1)
            value = context.get(var_path)
            
            if value is None:
                return f"[{var_path}]"  # 保持原样
            
            if isinstance(value, (dict, list)):
                return json.dumps(value, ensure_ascii=False)
            else:
                return str(value)
        
        pattern = r'\[([a-zA-Z_]\w*(?:\.[a-zA-Z_]\w*|\.\d+)*)\]'
        return re.sub(pattern, replacer, text)
    
    def _extract_variables(self, text: str) -> List[str]:
        """提取字符串中的变量名"""
        if not isinstance(text, str):
            return []
        
        pattern = r'\[([a-zA-Z_]\w*(?:\.[a-zA-Z_]\w*|\.\d+)*)\]'
        matches = re.findall(pattern, text)
        return [match.split('.')[0] for match in matches]


class ConditionalStep(BaseStep):
    """条件执行步骤"""
    
    def __init__(self, name: str, condition: str, true_step: BaseStep, false_step: Optional[BaseStep] = None):
        super().__init__(name)
        self.condition = condition
        self.true_step = true_step
        self.false_step = false_step
        self.logger = get_logger()
    
    def validate(self, context: ExecutionContext) -> tuple[bool, Optional[str]]:
        """验证条件和子步骤"""
        if not self.condition:
            return False, "Condition cannot be empty"
        
        # 尝试验证条件表达式的语法
        try:
            # 创建安全的执行环境
            safe_globals = {
                '__builtins__': {},
                **context._store
            }
            # 尝试编译条件表达式
            compile(self.condition, '<condition>', 'eval')
            # 简单测试评估（可能会因未定义变量失败，但语法应该正确）
            try:
                eval(self.condition, safe_globals)
            except NameError:
                # 变量未定义是可以接受的，只要语法正确
                pass
        except SyntaxError:
            return False, f"Invalid condition syntax: {self.condition}"
        
        # 验证true_step
        is_valid, error = self.true_step.validate(context)
        if not is_valid:
            return False, f"True step validation failed: {error}"
        
        # 验证false_step（如果存在）
        if self.false_step:
            is_valid, error = self.false_step.validate(context)
            if not is_valid:
                return False, f"False step validation failed: {error}"
        
        return True, None
    
    def execute(self, context: ExecutionContext) -> StepResult:
        """根据条件执行相应步骤"""
        start_time = time.time()
        
        try:
            # 评估条件
            condition_result = self._evaluate_condition(self.condition, context)
            
            # 选择执行的步骤
            if condition_result:
                if self.true_step:
                    result = self.true_step.execute(context)
                    chosen_step = "true"
                else:
                    result = StepResult(status=StepStatus.SKIPPED)
                    chosen_step = "true (skipped)"
            else:
                if self.false_step:
                    result = self.false_step.execute(context)
                    chosen_step = "false"
                else:
                    result = StepResult(status=StepStatus.SKIPPED)
                    chosen_step = "false (skipped)"
            
            # 更新元数据
            result.metadata = result.metadata or {}
            result.metadata.update({
                'condition': self.condition,
                'condition_result': condition_result,
                'chosen_step': chosen_step,
                'type': 'conditional'
            })
            
            return result
            
        except Exception as e:
            duration = time.time() - start_time
            return StepResult(
                status=StepStatus.FAILED,
                error=str(e),
                duration=duration,
                metadata={
                    'condition': self.condition,
                    'type': 'conditional'
                }
            )
    
    def get_dependencies(self) -> List[str]:
        """获取条件和子步骤的依赖"""
        deps = []
        deps.extend(self._extract_variables(self.condition))
        deps.extend(self.true_step.get_dependencies())
        if self.false_step:
            deps.extend(self.false_step.get_dependencies())
        return deps
    
    def get_outputs(self) -> List[str]:
        """获取可能的输出变量"""
        outputs = [self.name]
        outputs.extend(self.true_step.get_outputs())
        if self.false_step:
            outputs.extend(self.false_step.get_outputs())
        return outputs
    
    def _evaluate_condition(self, condition: str, context: ExecutionContext) -> bool:
        """评估条件表达式"""
        try:
            # 创建安全的执行环境，只包含上下文变量
            safe_globals = {
                '__builtins__': {},  # 禁用内置函数
                **context._store  # 上下文变量
            }
            
            # 评估条件表达式
            result = eval(condition, safe_globals)
            return bool(result)
            
        except NameError:
            # 变量未定义，条件评估失败
            raise ValueError(f"Undefined variable in condition: {condition}")
        except Exception as e:
            # 其他错误，条件评估失败
            raise ValueError(f"Invalid condition expression: {condition}, error: {e}")
    
    def _resolve_variables(self, text: str, context: ExecutionContext) -> str:
        """解析字符串中的变量"""
        if not isinstance(text, str):
            return text
        
        def replacer(match):
            var_path = match.group(1)
            value = context.get(var_path)
            
            if value is None:
                return ""
            
            if isinstance(value, (dict, list)):
                return json.dumps(value, ensure_ascii=False)
            else:
                return str(value)
        
        pattern = r'\[([a-zA-Z_]\w*(?:\.[a-zA-Z_]\w*|\.\d+)*)\]'
        return re.sub(pattern, replacer, text)
    
    def _extract_variables(self, text: str) -> List[str]:
        """提取字符串中的变量名"""
        if not isinstance(text, str):
            return []
        
        pattern = r'\[([a-zA-Z_]\w*(?:\.[a-zA-Z_]\w*|\.\d+)*)\]'
        matches = re.findall(pattern, text)
        return [match.split('.')[0] for match in matches]


class ScriptStep(BaseStep):
    """脚本执行步骤（Python代码）"""
    
    def __init__(self, name: str, script: str, globals_dict: Dict[str, Any] = None):
        super().__init__(name)
        self.script = script
        self.globals_dict = globals_dict or {}
        self.logger = get_logger()
    
    def validate(self, context: ExecutionContext) -> tuple[bool, Optional[str]]:
        """验证脚本语法"""
        try:
            compile(self.script, '<script>', 'exec')
            return True, None
        except SyntaxError as e:
            return False, f"Script syntax error: {e}"
    
    def execute(self, context: ExecutionContext) -> StepResult:
        """执行Python脚本"""
        start_time = time.time()
        
        try:
            # 准备执行环境
            local_vars = {
                'context': context,
                'result': None,
                'error': None
            }
            
            # 合并全局变量和上下文变量
            exec_globals = {**self.globals_dict, **context._store, **local_vars}
            
            # 执行脚本
            # 对于复杂脚本，需要在同一个命名空间中执行函数定义和调用
            exec(self.script, exec_globals)
            
            duration = time.time() - start_time
            
            # 检查是否有错误
            if exec_globals.get('error'):
                return StepResult(
                    status=StepStatus.FAILED,
                    error=str(exec_globals['error']),
                    duration=duration,
                    metadata={'type': 'script'}
                )
            
            # 构建输出结果
            # 过滤出用户定义的变量（排除预设变量、内置变量和函数）
            excluded_keys = {'context', 'error', 'result'} | set(self.globals_dict.keys()) | set(context._store.keys())
            user_vars = {k: v for k, v in exec_globals.items() 
                        if k not in excluded_keys and not k.startswith('__') and not callable(v)}
            
            output = None
            if 'result' in exec_globals and exec_globals['result'] is not None:
                if user_vars:
                    # 有其他用户变量，返回字典
                    output = {'result': exec_globals['result'], **user_vars}
                else:
                    # 只有result变量，返回其值
                    output = exec_globals['result']
            elif user_vars:
                # 没有result但有其他变量，返回变量字典
                output = user_vars
            
            return StepResult(
                status=StepStatus.COMPLETED,
                output=output,
                duration=duration,
                metadata={'type': 'script'}
            )
            
        except Exception as e:
            duration = time.time() - start_time
            return StepResult(
                status=StepStatus.FAILED,
                error=str(e),
                duration=duration,
                metadata={'type': 'script'}
            )
    
    def get_dependencies(self) -> List[str]:
        """脚本的依赖很难静态分析，返回空列表"""
        return []


class ParallelStep(BaseStep):
    """并行执行步骤"""
    
    def __init__(self, name: str, steps: List[BaseStep], max_concurrent: int = None):
        super().__init__(name)
        self.steps = steps
        self.max_concurrent = max_concurrent or len(steps)
        self.logger = get_logger()
    
    def validate(self, context: ExecutionContext) -> tuple[bool, Optional[str]]:
        """验证所有子步骤"""
        for i, step in enumerate(self.steps):
            is_valid, error = step.validate(context)
            if not is_valid:
                return False, f"Step {i} validation failed: {error}"
        return True, None
    
    def execute(self, context: ExecutionContext) -> StepResult:
        """并行执行所有步骤"""
        import concurrent.futures
        import threading
        
        start_time = time.time()
        results = []
        errors = []
        
        # 为每个步骤创建独立的上下文副本
        def execute_step(step):
            try:
                # 创建上下文副本（简单实现）
                step_context = ExecutionContext()
                step_context._store = context._store.copy()
                
                result = step.execute(step_context)
                return step.name, result, step_context
            except Exception as e:
                return step.name, StepResult(status=StepStatus.FAILED, error=str(e)), None
        
        try:
            with concurrent.futures.ThreadPoolExecutor(max_workers=self.max_concurrent) as executor:
                futures = [executor.submit(execute_step, step) for step in self.steps]
                
                for future in concurrent.futures.as_completed(futures):
                    step_name, result, step_context = future.result()
                    results.append((step_name, result))
                    
                    # 合并上下文（简单合并，实际应该更谨慎）
                    if step_context and result.status == StepStatus.COMPLETED:
                        if result.output is not None:
                            context.set(step_name, result.output)
                    
                    if result.status == StepStatus.FAILED:
                        errors.append(f"{step_name}: {result.error}")
            
            duration = time.time() - start_time
            
            if errors:
                return StepResult(
                    status=StepStatus.FAILED,
                    error="; ".join(errors),
                    duration=duration,
                    metadata={
                        'type': 'parallel',
                        'completed_steps': len(results) - len(errors),
                        'failed_steps': len(errors),
                        'total_steps': len(self.steps)
                    }
                )
            else:
                return StepResult(
                    status=StepStatus.COMPLETED,
                    output={name: result.output for name, result in results},
                    duration=duration,
                    metadata={
                        'type': 'parallel',
                        'completed_steps': len(results),
                        'total_steps': len(self.steps)
                    }
                )
                
        except Exception as e:
            duration = time.time() - start_time
            return StepResult(
                status=StepStatus.FAILED,
                error=str(e),
                duration=duration,
                metadata={'type': 'parallel'}
            )
    
    def get_dependencies(self) -> List[str]:
        """获取所有子步骤的依赖"""
        deps = []
        for step in self.steps:
            deps.extend(step.get_dependencies())
        return list(set(deps))  # 去重
    
    def get_outputs(self) -> List[str]:
        """获取所有子步骤的输出"""
        outputs = [self.name]
        for step in self.steps:
            outputs.extend(step.get_outputs())
        return outputs