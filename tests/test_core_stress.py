#!/usr/bin/env python3
"""
核心组件压力测试
测试系统在高负载、边界条件和异常情况下的表现
"""

import pytest
import time
import threading
import concurrent.futures
import gc
import psutil
import os
import tempfile
import json
from typing import Dict, Any, List
from unittest.mock import Mock, patch
import random

# 导入核心组件
from core.engine import WorkflowEngine
from core.interfaces import (
    BaseStep, ExecutionContext, StepResult, StepStatus, 
    WorkflowConfig, Plugin, Middleware
)
from core.steps import ToolkitStep, CLIStep, ConditionalStep, ParallelStep, ScriptStep
from core.container import DIContainer, get_container
from core.errors import (
    FlowError, ErrorMapper, ErrorHandler, ErrorSeverity, ErrorCategory,
    CriticalError, ExecutionError
)


@pytest.mark.stress
@pytest.mark.slow
class TestHighVolumeWorkflows:
    """大规模工作流压力测试"""
    
    def setup_method(self):
        """测试前设置"""
        self.engine = WorkflowEngine()
    
    def teardown_method(self):
        """测试后清理"""
        if hasattr(self.engine, 'context'):
            self.engine.context.clear()
        gc.collect()
    
    def test_large_sequential_workflow(self):
        """测试大型顺序工作流"""
        # 创建包含100个步骤的工作流
        steps = []
        for i in range(100):
            steps.append({
                'type': 'script',
                'name': f'step_{i}',
                'code': f'result = {i} * 2 + 1'
            })
        
        workflow = {
            'name': 'Large Sequential Workflow',
            'steps': steps
        }
        
        start_time = time.time()
        self.engine.load_config(workflow)
        result = self.engine.execute()
        execution_time = time.time() - start_time
        
        assert result['success'] is True
        assert result['total_steps'] == 100
        assert result['successful_steps'] == 100
        assert result['failed_steps'] == 0
        
        # 验证执行时间合理（不应超过10秒）
        assert execution_time < 10.0
        
        # 验证内存使用合理
        process = psutil.Process()
        memory_mb = process.memory_info().rss / 1024 / 1024
        assert memory_mb < 500  # 不应超过500MB
    
    def test_deep_nested_conditionals(self):
        """测试深度嵌套条件"""
        def create_nested_conditional(depth):
            """递归创建嵌套条件"""
            if depth == 0:
                return {
                    'type': 'script',
                    'name': f'leaf_{depth}',
                    'code': f'result = "reached_depth_{depth}"'
                }
            
            return {
                'type': 'conditional',
                'name': f'condition_{depth}',
                'condition': 'True',  # 总是执行true分支
                'true_step': create_nested_conditional(depth - 1)
            }
        
        # 创建20层深度的嵌套条件
        workflow = {
            'name': 'Deep Nested Conditionals',
            'steps': [create_nested_conditional(20)]
        }
        
        self.engine.load_config(workflow)
        result = self.engine.execute()
        
        assert result['success'] is True
        # 深度嵌套应该不会导致栈溢出
    
    def test_massive_parallel_execution(self):
        """测试大规模并行执行"""
        # 创建100个并行步骤
        parallel_steps = []
        for i in range(100):
            parallel_steps.append({
                'type': 'script',
                'name': f'parallel_task_{i}',
                'code': f'''
import time
import random
# 随机延迟模拟真实工作负载
time.sleep(random.uniform(0.001, 0.01))
result = "task_{i}_completed"
'''
            })
        
        workflow = {
            'name': 'Massive Parallel Workflow',
            'steps': [
                {
                    'type': 'parallel',
                    'name': 'massive_parallel',
                    'max_concurrent': 20,
                    'steps': parallel_steps
                }
            ]
        }
        
        start_time = time.time()
        self.engine.load_config(workflow)
        result = self.engine.execute()
        execution_time = time.time() - start_time
        
        assert result['success'] is True
        assert result['total_steps'] == 1
        
        # 验证并行执行结果
        parallel_result = self.engine.context.get('massive_parallel')
        assert len(parallel_result) == 100
        
        # 并行执行应该比串行快很多（串行需要至少5秒，并行应该在2秒内）
        assert execution_time < 5.0
    
    def test_memory_intensive_workflow(self):
        """测试内存密集型工作流"""
        workflow = {
            'name': 'Memory Intensive Workflow',
            'steps': [
                {
                    'type': 'script',
                    'name': 'create_large_data',
                    'code': '''
# 创建大型数据结构
large_list = list(range(100000))
large_dict = {f"key_{i}": f"value_{i}" for i in range(10000)}
nested_structure = {
    "data": large_list,
    "metadata": large_dict,
    "summary": {"size": len(large_list), "keys": len(large_dict)}
}
result = nested_structure
'''
                },
                {
                    'type': 'script',
                    'name': 'process_large_data',
                    'code': '''
# 处理大型数据
data = create_large_data["data"]
metadata = create_large_data["metadata"]

# 统计计算
total = sum(data)
avg = total / len(data)
filtered_data = [x for x in data if x % 100 == 0]

result = {
    "total": total,
    "average": avg,
    "filtered_count": len(filtered_data),
    "memory_size_mb": len(str(create_large_data)) / 1024 / 1024
}
'''
                },
                {
                    'type': 'script',
                    'name': 'cleanup',
                    'code': '''
# 清理大型数据结构
import gc
del create_large_data  # 删除对大型数据的引用
gc.collect()  # 强制垃圾回收
result = {"cleaned": True}
'''
                }
            ]
        }
        
        # 监控内存使用
        process = psutil.Process()
        initial_memory = process.memory_info().rss / 1024 / 1024
        
        self.engine.load_config(workflow)
        result = self.engine.execute()
        
        peak_memory = process.memory_info().rss / 1024 / 1024
        
        assert result['success'] is True
        
        # 验证处理结果
        process_result = self.engine.context.get('process_large_data')
        assert process_result['total'] == sum(range(100000))
        assert process_result['filtered_count'] == 1000  # 100个整百数
        
        # 内存增长应该在合理范围内（允许增长但不应过度）
        memory_growth = peak_memory - initial_memory
        assert memory_growth < 1000  # 不应增长超过1GB
    
    def test_context_scalability(self):
        """测试上下文可扩展性"""
        # 创建大量上下文变量
        large_context = {}
        for i in range(10000):
            large_context[f'var_{i}'] = {
                'value': f'data_{i}',
                'metadata': {'index': i, 'type': 'test'},
                'nested': {'deep': {'very_deep': i * 2}}
            }
        
        self.engine.set_variables(large_context)
        
        # 测试上下文访问性能
        workflow = {
            'name': 'Context Scalability Test',
            'steps': [
                {
                    'type': 'script',
                    'name': 'access_random_vars',
                    'code': '''
import random
import time

# 随机访问上下文变量
start_time = time.time()
accessed_vars = []
for _ in range(1000):
    var_index = random.randint(0, 9999)
    var_name = f"var_{var_index}"
    if var_name in locals():
        accessed_vars.append(eval(var_name))

access_time = time.time() - start_time
result = {
    "accessed_count": len(accessed_vars),
    "access_time": access_time
}
'''
                }
            ]
        }
        
        start_time = time.time()
        self.engine.load_config(workflow)
        result = self.engine.execute()
        total_time = time.time() - start_time
        
        assert result['success'] is True
        
        # 上下文访问应该保持快速
        access_result = self.engine.context.get('access_random_vars')
        assert access_result['access_time'] < 1.0  # 1000次访问应在1秒内
        assert total_time < 5.0  # 总执行时间应在5秒内


@pytest.mark.stress
@pytest.mark.slow
class TestConcurrencyStress:
    """并发压力测试"""
    
    def setup_method(self):
        """测试前设置"""
        self.engines = []
    
    def teardown_method(self):
        """测试后清理"""
        for engine in self.engines:
            if hasattr(engine, 'context'):
                engine.context.clear()
        self.engines.clear()
        gc.collect()
    
    def test_multiple_engine_concurrency(self):
        """测试多引擎并发"""
        def run_workflow(engine_id):
            """运行单个工作流"""
            engine = WorkflowEngine()
            self.engines.append(engine)
            
            workflow = {
                'name': f'Concurrent Workflow {engine_id}',
                'variables': {'engine_id': engine_id},
                'steps': [
                    {
                        'type': 'script',
                        'name': 'compute',
                        'code': '''
import time
import random

# 模拟计算工作
start = time.time()
result_data = []
for i in range(100):
    # 随机计算
    value = sum(range(i * engine_id, (i + 1) * engine_id))
    result_data.append(value)
    
    # 随机短暂延迟
    if random.random() < 0.1:
        time.sleep(0.001)

duration = time.time() - start
result = {
    "engine_id": engine_id,
    "computed_values": len(result_data),
    "duration": duration,
    "sum": sum(result_data)
}
'''
                    }
                ]
            }
            
            engine.load_config(workflow)
            return engine.execute()
        
        # 并发运行10个工作流
        num_concurrent = 10
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=num_concurrent) as executor:
            futures = [executor.submit(run_workflow, i) for i in range(num_concurrent)]
            results = [future.result() for future in concurrent.futures.as_completed(futures)]
        
        # 验证所有工作流都成功完成
        assert len(results) == num_concurrent
        for result in results:
            assert result['success'] is True
    
    def test_shared_resource_contention(self):
        """测试共享资源竞争"""
        # 使用临时文件作为共享资源
        shared_file = tempfile.NamedTemporaryFile(mode='w+', delete=False)
        shared_file.write('0\n')
        shared_file.close()
        
        def worker_workflow(worker_id):
            """工作者工作流"""
            engine = WorkflowEngine()
            self.engines.append(engine)
            
            workflow = {
                'name': f'Shared Resource Worker {worker_id}',
                'variables': {
                    'worker_id': worker_id,
                    'shared_file': shared_file.name
                },
                'steps': [
                    {
                        'type': 'script',
                        'name': 'increment_counter',
                        'code': f'''
import time
import fcntl
import random

# 随机延迟模拟真实场景
time.sleep(random.uniform(0.001, 0.01))

# 使用文件锁确保原子操作
with open(r"{shared_file.name}", 'r+') as f:
    try:
        fcntl.flock(f.fileno(), fcntl.LOCK_EX)  # 排他锁
        
        # 读取当前值
        f.seek(0)
        current_value = int(f.read().strip())
        
        # 增加值
        new_value = current_value + 1
        
        # 写回文件
        f.seek(0)
        f.truncate()
        f.write(str(new_value) + '\\n')
        f.flush()
        
    finally:
        fcntl.flock(f.fileno(), fcntl.LOCK_UN)  # 释放锁

result = {{"worker_id": {worker_id}, "incremented_to": new_value}}
'''
                    }
                ]
            }
            
            engine.load_config(workflow)
            return engine.execute()
        
        try:
            # 并发运行20个工作者
            num_workers = 20
            
            with concurrent.futures.ThreadPoolExecutor(max_workers=num_workers) as executor:
                futures = [executor.submit(worker_workflow, i) for i in range(num_workers)]
                results = [future.result() for future in concurrent.futures.as_completed(futures)]
            
            # 验证所有工作者都成功
            assert len(results) == num_workers
            for result in results:
                assert result['success'] is True
            
            # 验证最终计数器值
            with open(shared_file.name, 'r') as f:
                final_value = int(f.read().strip())
            
            # 应该是初始值0 + 20个增量 = 20
            assert final_value == num_workers
            
        finally:
            # 清理临时文件
            os.unlink(shared_file.name)
    
    def test_plugin_middleware_thread_safety(self):
        """测试插件和中间件线程安全"""
        # 创建线程安全的计数器插件
        counter_lock = threading.Lock()
        counter = {'value': 0}
        
        class ThreadSafePlugin:
            def __init__(self, plugin_id):
                self.name = f'plugin_{plugin_id}'
                self.plugin_id = plugin_id
            
            def on_workflow_start(self, context):
                with counter_lock:
                    counter['value'] += 1
            
            def on_workflow_complete(self, context, success):
                with counter_lock:
                    counter['value'] += 10
            
            def on_step_start(self, step, context):
                pass
            
            def on_step_complete(self, step, result, context):
                pass
            
            def on_error(self, step, error, context):
                return False
        
        def run_workflow_with_plugin(workflow_id):
            """运行带插件的工作流"""
            engine = WorkflowEngine()
            self.engines.append(engine)
            
            # 注册插件
            plugin = ThreadSafePlugin(workflow_id)
            engine.plugin_manager.register(plugin)
            
            workflow = {
                'name': f'Plugin Test Workflow {workflow_id}',
                'steps': [
                    {
                        'type': 'script',
                        'name': 'simple_task',
                        'code': f'result = "workflow_{workflow_id}_completed"'
                    }
                ]
            }
            
            engine.load_config(workflow)
            return engine.execute()
        
        # 并发运行15个工作流
        num_workflows = 15
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=num_workflows) as executor:
            futures = [executor.submit(run_workflow_with_plugin, i) for i in range(num_workflows)]
            results = [future.result() for future in concurrent.futures.as_completed(futures)]
        
        # 验证所有工作流成功
        assert len(results) == num_workflows
        for result in results:
            assert result['success'] is True
        
        # 验证计数器值（每个工作流：start+1，complete+10）
        assert counter['value'] == num_workflows * 11


@pytest.mark.stress
class TestBoundaryConditions:
    """边界条件测试"""
    
    def setup_method(self):
        """测试前设置"""
        self.engine = WorkflowEngine()
    
    def teardown_method(self):
        """测试后清理"""
        if hasattr(self.engine, 'context'):
            self.engine.context.clear()
    
    def test_empty_workflow(self):
        """测试空工作流"""
        workflow = {
            'name': 'Empty Workflow',
            'steps': []
        }
        
        self.engine.load_config(workflow)
        result = self.engine.execute()
        
        assert result['success'] is True
        assert result['total_steps'] == 0
        assert result['successful_steps'] == 0
        assert result['failed_steps'] == 0
    
    def test_extremely_long_variable_names(self):
        """测试极长变量名"""
        very_long_name = 'x' * 1000  # 1000字符的变量名
        
        workflow = {
            'name': 'Long Variable Names Test',
            'variables': {
                very_long_name: 'test_value'
            },
            'steps': [
                {
                    'type': 'script',
                    'name': 'access_long_var',
                    'code': f'result = {very_long_name}'
                }
            ]
        }
        
        self.engine.load_config(workflow)
        result = self.engine.execute()
        
        assert result['success'] is True
        assert self.engine.context.get('access_long_var') == 'test_value'
    
    def test_deeply_nested_data_structures(self):
        """测试深度嵌套数据结构"""
        # 创建100层深度嵌套
        def create_nested_dict(depth):
            if depth == 0:
                return 'leaf_value'
            return {'nested': create_nested_dict(depth - 1)}
        
        deep_data = create_nested_dict(100)
        
        workflow = {
            'name': 'Deep Nesting Test',
            'variables': {
                'deep_data': deep_data
            },
            'steps': [
                {
                    'type': 'script',
                    'name': 'traverse_deep_data',
                    'code': '''
# 遍历深度嵌套数据
def get_depth(obj):
    if isinstance(obj, dict) and 'nested' in obj:
        return 1 + get_depth(obj['nested'])
    return 0

depth = get_depth(deep_data)
result = {"max_depth": depth}
'''
                }
            ]
        }
        
        self.engine.load_config(workflow)
        result = self.engine.execute()
        
        assert result['success'] is True
        traverse_result = self.engine.context.get('traverse_deep_data')
        assert traverse_result['max_depth'] == 100
    
    def test_unicode_and_special_characters(self):
        """测试Unicode和特殊字符处理"""
        special_data = {
            'emoji': '🔥💯🚀',
            'chinese': '测试中文字符',
            'special': '!@#$%^&*()_+-=[]{}|;:,.<>?',
            'unicode_escape': '\\u4e2d\\u6587',
            'newlines': 'line1\nline2\r\nline3',
            'quotes': 'single\'quote and "double"quote'
        }
        
        workflow = {
            'name': 'Unicode Test Workflow',
            'variables': special_data,
            'steps': [
                {
                    'type': 'script',
                    'name': 'process_special_chars',
                    'code': '''
# 处理特殊字符
processed = {}
for key, value in {
    "emoji": emoji,
    "chinese": chinese,
    "special": special,
    "unicode_escape": unicode_escape,
    "newlines": newlines,
    "quotes": quotes
}.items():
    processed[key] = {
        "length": len(value),
        "type": type(value).__name__,
        "encoded": value.encode('utf-8', errors='replace').decode('utf-8')
    }

result = processed
'''
                }
            ]
        }
        
        self.engine.load_config(workflow)
        result = self.engine.execute()
        
        assert result['success'] is True
        processed = self.engine.context.get('process_special_chars')
        assert processed['emoji']['length'] == 6  # 3个emoji字符，每个2个码点
        assert processed['chinese']['length'] == 6  # 6个中文字符
    
    def test_maximum_parallel_steps(self):
        """测试最大并行步骤数"""
        # 创建1000个并行步骤（极限测试）
        parallel_steps = []
        for i in range(1000):
            parallel_steps.append({
                'type': 'script',
                'name': f'micro_task_{i}',
                'code': f'result = {i}'
            })
        
        workflow = {
            'name': 'Maximum Parallel Test',
            'steps': [
                {
                    'type': 'parallel',
                    'name': 'max_parallel',
                    'max_concurrent': 50,  # 限制并发数
                    'steps': parallel_steps
                }
            ]
        }
        
        start_time = time.time()
        self.engine.load_config(workflow)
        result = self.engine.execute()
        execution_time = time.time() - start_time
        
        assert result['success'] is True
        
        # 验证所有并行步骤都完成
        parallel_result = self.engine.context.get('max_parallel')
        assert len(parallel_result) == 1000
        
        # 执行时间应该合理（不应超过30秒）
        assert execution_time < 30.0


@pytest.mark.stress
class TestErrorRecoveryStress:
    """错误恢复压力测试"""
    
    def setup_method(self):
        """测试前设置"""
        self.engine = WorkflowEngine()
    
    def teardown_method(self):
        """测试后清理"""
        if hasattr(self.engine, 'context'):
            self.engine.context.clear()
    
    def test_cascading_failures(self):
        """测试级联失败"""
        workflow = {
            'name': 'Cascading Failures Test',
            'steps': [
                {
                    'type': 'script',
                    'name': 'step1',
                    'code': 'result = "success"'
                },
                {
                    'type': 'script',
                    'name': 'failing_step',
                    'code': 'raise ValueError("Intentional failure")'
                },
                {
                    'type': 'script',
                    'name': 'dependent_step',
                    'code': 'result = failing_step + " processed"'  # 依赖失败步骤
                },
                {
                    'type': 'script',
                    'name': 'recovery_step',
                    'code': 'result = "recovered"'
                }
            ]
        }
        
        # 配置继续执行模式
        self.engine.set_error_handling_config({'mode': 'continue_on_error'})
        self.engine.load_config(workflow)
        result = self.engine.execute()
        
        assert result['success'] is False  # 有步骤失败
        assert result['successful_steps'] == 2  # step1 和 recovery_step
        assert result['failed_steps'] == 2    # failing_step 和 dependent_step
        
        # 验证错误历史
        assert len(result['history']) == 4
    
    def test_random_failure_recovery(self):
        """测试随机失败恢复"""
        random.seed(42)  # 确保可重复性
        
        # 创建100个步骤，其中20%随机失败
        steps = []
        for i in range(100):
            if random.random() < 0.2:  # 20%失败率
                steps.append({
                    'type': 'script',
                    'name': f'step_{i}',
                    'code': f'raise RuntimeError("Random failure in step {i}")'
                })
            else:
                steps.append({
                    'type': 'script',
                    'name': f'step_{i}',
                    'code': f'result = {i} * 2'
                })
        
        workflow = {
            'name': 'Random Failure Recovery Test',
            'steps': steps
        }
        
        # 配置重试和继续执行
        self.engine.set_error_handling_config({
            'mode': 'continue_on_error',
            'max_retries': 2,
            'retry_delay': 0.001
        })
        
        self.engine.load_config(workflow)
        result = self.engine.execute()
        
        assert result['total_steps'] == 100
        assert result['successful_steps'] + result['failed_steps'] == 100
        
        # 应该有大约20个失败（基于20%失败率）
        assert 15 <= result['failed_steps'] <= 25  # 允许一些随机性
    
    def test_memory_exhaustion_recovery(self):
        """测试内存耗尽恢复"""
        workflow = {
            'name': 'Memory Exhaustion Recovery Test',
            'steps': [
                {
                    'type': 'script',
                    'name': 'create_huge_data',
                    'code': '''
try:
    # 尝试创建大量数据
    huge_list = []
    for i in range(1000000):  # 100万个元素
        huge_list.append(f"large_string_data_{i}_" + "x" * 100)
    result = {"size": len(huge_list)}
except MemoryError:
    result = {"error": "memory_exhausted", "recovered": True}
except Exception as e:
    result = {"error": str(e), "recovered": True}
'''
                },
                {
                    'type': 'script',
                    'name': 'cleanup_and_continue',
                    'code': '''
import gc
# 强制垃圾回收
gc.collect()
result = {"cleaned": True, "continued": True}
'''
                }
            ]
        }
        
        self.engine.set_error_handling_config({'mode': 'continue_on_error'})
        self.engine.load_config(workflow)
        result = self.engine.execute()
        
        # 工作流应该能够从内存问题中恢复
        cleanup_result = self.engine.context.get('cleanup_and_continue')
        assert cleanup_result['cleaned'] is True
        assert cleanup_result['continued'] is True
    
    def test_plugin_failure_resilience(self):
        """测试插件失败恢复能力"""
        # 创建会失败的插件
        class FailingPlugin:
            def __init__(self):
                self.name = 'failing_plugin'
                self.call_count = 0
            
            def on_workflow_start(self, context):
                self.call_count += 1
                if self.call_count <= 2:
                    raise RuntimeError(f"Plugin failure {self.call_count}")
            
            def on_workflow_complete(self, context, success):
                pass
            
            def on_step_start(self, step, context):
                pass
            
            def on_step_complete(self, step, result, context):
                pass
            
            def on_error(self, step, error, context):
                return False
        
        failing_plugin = FailingPlugin()
        self.engine.plugin_manager.register(failing_plugin)
        
        workflow = {
            'name': 'Plugin Failure Resilience Test',
            'steps': [
                {
                    'type': 'script',
                    'name': 'test_step',
                    'code': 'result = "plugin_test_completed"'
                }
            ]
        }
        
        # 执行多次以触发插件失败
        results = []
        for i in range(3):
            self.engine.load_config(workflow)
            with patch('builtins.print'):  # 抑制错误输出
                result = self.engine.execute()
            results.append(result)
        
        # 所有执行都应该成功，即使插件失败
        for result in results:
            assert result['success'] is True
            
        # 第三次执行时插件不应再失败
        assert failing_plugin.call_count == 3