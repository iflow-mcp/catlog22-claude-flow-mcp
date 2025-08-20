#!/usr/bin/env python3
"""
工作流执行引擎 - 修复版本
基于新架构的工作流执行器
"""

import time
from typing import Dict, List, Any, Optional, Union
from .interfaces import (
    BaseStep, ExecutionContext, StepResult, StepStatus, 
    WorkflowConfig, Plugin, Middleware
)
from .steps import ToolkitStep, CLIStep, ConditionalStep, ParallelStep, ScriptStep
from .container import get_container


class WorkflowEngine:
    """工作流执行引擎"""
    
    def __init__(self, container=None):
        self.container = container or get_container()
        self.context = ExecutionContext()
        self.steps: List[BaseStep] = []
        self.config: Optional[WorkflowConfig] = None
        self.execution_history: List[Dict[str, Any]] = []
        
        # 获取依赖服务
        self.executor_registry = self.container.get_required('executor_registry')
        self.variable_resolver = self.container.get_required('variable_resolver_registry')
        self.plugin_manager = self.container.get_required('plugin_manager')
        self.middleware_manager = self.container.get_required('middleware_manager')
        self.storage_backend = self.container.get_required('storage_backend')
    
    def load_config(self, config: Union[WorkflowConfig, Dict[str, Any]]) -> None:
        """加载工作流配置"""
        if isinstance(config, dict):
            self.config = WorkflowConfig(**config)
        else:
            self.config = config
        
        # 设置初始变量
        if self.config.variables:
            self.context.update(self.config.variables)
        
        # 构建步骤  
        self.steps = self._build_steps(self.config.steps, None)
        
        # 加载插件
        self._load_plugins(self.config.plugins)
        
        # 加载中间件
        self._load_middleware(self.config.middleware)
    
    def load_scenario(self, scenario_dict: Dict[str, Any], toolkit=None) -> None:
        """从场景字典加载配置（兼容旧格式）"""
        steps = []
        
        for step_name, step_config in scenario_dict.items():
            if isinstance(step_config, str):
                # 工具包方法调用格式：method:params
                if ':' in step_config:
                    method, params = step_config.split(':', 1)
                    step = ToolkitStep(step_name, method, params, toolkit)
                else:
                    # 无参数方法调用
                    step = ToolkitStep(step_name, step_config, None, toolkit)
            elif isinstance(step_config, dict):
                # CLI执行格式
                executor = step_config.get('executor', 'claude')
                content = step_config.get('content', '')
                params = step_config.get('params', '')
                
                # 获取执行器策略
                executor_strategy = self.executor_registry.get_executor(executor)
                step = CLIStep(step_name, executor, content, params, executor_strategy)
            else:
                raise ValueError(f"Invalid step config for {step_name}: {step_config}")
            
            steps.append(step)
        
        self.steps = steps
    
    def load_workflow(self, workflow_dict: Dict[str, Any], toolkit=None) -> None:
        """加载复杂工作流配置"""
        if 'steps' not in workflow_dict:
            raise ValueError("工作流配置必须包含'steps'字段")
        
        # 设置基本信息
        self.workflow_name = workflow_dict.get('name', 'Unnamed Workflow')
        self.workflow_description = workflow_dict.get('description', '')
        
        # 构建步骤
        self.steps = self._build_steps(workflow_dict['steps'], toolkit)
    
    def _build_steps(self, steps_config: List[Dict[str, Any]], toolkit=None) -> List[BaseStep]:
        """构建步骤列表"""
        steps = []
        
        for step_config in steps_config:
            step_type = step_config.get('type', 'toolkit')
            step_name = step_config.get('name', f'step_{len(steps)}')
            
            if step_type == 'toolkit':
                method = step_config.get('method', '')
                params = step_config.get('params', '')
                step = ToolkitStep(step_name, method, params, toolkit)
                
            elif step_type == 'cli':
                executor = step_config.get('executor', 'claude')
                content = step_config.get('content', '')
                params = step_config.get('params', '')
                executor_strategy = self.executor_registry.get_executor(executor)
                step = CLIStep(step_name, executor, content, params, executor_strategy)
                
            elif step_type == 'conditional':
                condition = step_config.get('condition', 'false')
                true_step_config = step_config.get('true_step')
                false_step_config = step_config.get('false_step')
                
                true_step = None
                false_step = None
                
                if true_step_config:
                    true_step = self._build_steps([true_step_config], toolkit)[0]
                if false_step_config:
                    false_step = self._build_steps([false_step_config], toolkit)[0]
                    
                step = ConditionalStep(step_name, condition, true_step, false_step)
                
            elif step_type == 'parallel':
                parallel_steps_config = step_config.get('steps', [])
                max_concurrent = step_config.get('max_concurrent', 3)
                parallel_steps = self._build_steps(parallel_steps_config, toolkit)
                step = ParallelStep(step_name, parallel_steps, max_concurrent)
                
            elif step_type == 'script':
                code = step_config.get('code', '')
                step = ScriptStep(step_name, code)
                
            else:
                raise ValueError(f"不支持的步骤类型: {step_type}")
            
            steps.append(step)
        
        return steps
    
    def set_variables(self, variables: Dict[str, Any]) -> None:
        """设置上下文变量"""
        self.context.update(variables)
    
    def execute(self, dry_run: bool = False) -> Dict[str, Any]:
        """执行工作流"""
        start_time = time.time()
        
        try:
            # 触发工作流开始事件
            self.plugin_manager.emit_workflow_start(self.context)
            
            if dry_run:
                return self._dry_run()
            
            # 验证所有步骤
            validation_errors = self._validate_steps()
            if validation_errors:
                return {
                    'success': False,
                    'error': f"Validation failed: {'; '.join(validation_errors)}",
                    'duration': time.time() - start_time
                }
            
            # 执行步骤
            successful_steps = 0
            failed_steps = 0
            
            for step in self.steps:
                step_start_time = time.time()
                
                try:
                    # 中间件前置处理
                    if not self.middleware_manager.emit_before_step(step, self.context):
                        continue
                    
                    # 执行步骤
                    result = step.execute(self.context)
                    
                    # 中间件后置处理
                    result = self.middleware_manager.emit_after_step(step, result, self.context)
                    
                    # 记录执行历史
                    step_duration = time.time() - step_start_time
                    self.execution_history.append({
                        'step': step.name,
                        'status': result.status.value,
                        'duration': step_duration,
                        'message': result.message,
                        'timestamp': time.time()
                    })
                    
                    if result.status == StepStatus.SUCCESS:
                        successful_steps += 1
                        # 触发步骤完成事件
                        self.plugin_manager.emit_step_complete(step, result, self.context)
                    else:
                        failed_steps += 1
                        # 触发错误事件
                        if not self.plugin_manager.emit_error(step, Exception(result.message), self.context):
                            # 如果插件没有处理错误，则停止执行
                            break
                        
                except Exception as e:
                    failed_steps += 1
                    step_duration = time.time() - step_start_time
                    self.execution_history.append({
                        'step': step.name,
                        'status': 'error',
                        'duration': step_duration,
                        'message': str(e),
                        'timestamp': time.time()
                    })
                    
                    # 触发错误事件
                    if not self.plugin_manager.emit_error(step, e, self.context):
                        break
            
            total_duration = time.time() - start_time
            success = failed_steps == 0
            
            return {
                'success': success,
                'total_steps': len(self.steps),
                'successful_steps': successful_steps,
                'failed_steps': failed_steps,
                'duration': total_duration,
                'context': dict(self.context._store),
                'history': self.execution_history
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'duration': time.time() - start_time,
                'context': dict(self.context._store),
                'history': self.execution_history
            }
    
    def _dry_run(self) -> Dict[str, Any]:
        """干运行模式"""
        print("\n🔍 工作流干运行预览:")
        print("=" * 60)
        
        for i, step in enumerate(self.steps, 1):
            print(f"\n步骤 {i}: {step.name}")
            print(f"  类型: {type(step).__name__}")
            
            # 显示步骤详细信息
            if isinstance(step, ToolkitStep):
                print(f"  方法: {step.method}")
                print(f"  参数: {step.params}")
            elif isinstance(step, CLIStep):
                print(f"  执行器: {step.executor}")
                print(f"  内容: {step.content[:100]}...")
            elif isinstance(step, ConditionalStep):
                print(f"  条件: {step.condition}")
                print(f"  真分支: {step.true_step.name if step.true_step else 'None'}")
                print(f"  假分支: {step.false_step.name if step.false_step else 'None'}")
            elif isinstance(step, ParallelStep):
                print(f"  并行步骤数: {len(step.steps)}")
                print(f"  最大并发数: {step.max_concurrent}")
            elif isinstance(step, ScriptStep):
                print(f"  脚本长度: {len(step.code)} 字符")
        
        print(f"\n总共 {len(self.steps)} 个步骤")
        print("\n💡 使用 --path 指定路径，去掉 --dry-run 开始执行")
        
        return {
            'success': True,
            'dry_run': True,
            'total_steps': len(self.steps),
            'duration': 0
        }
    
    def _validate_steps(self) -> List[str]:
        """验证所有步骤"""
        errors = []
        
        for step in self.steps:
            is_valid, error_message = step.validate(self.context)
            if not is_valid:
                errors.append(f"{step.name}: {error_message}")
        
        return errors
    
    def get_context(self) -> ExecutionContext:
        """获取执行上下文"""
        return self.context
    
    def export_context(self, filepath: str) -> None:
        """导出上下文到文件"""
        import json
        
        export_data = {
            'variables': dict(self.context._store),
            'history': self.execution_history,
            'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
        }
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, indent=2, ensure_ascii=False)
        
        print(f"上下文已导出到: {filepath}")
    
    def _load_plugins(self, plugin_names: List[str]) -> None:
        """加载插件"""
        # TODO: 实现插件动态加载
        pass
    
    def _load_middleware(self, middleware_names: List[str]) -> None:
        """加载中间件"""
        # TODO: 实现中间件动态加载
        pass