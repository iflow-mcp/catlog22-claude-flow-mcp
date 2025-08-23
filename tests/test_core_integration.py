#!/usr/bin/env python3
"""
核心组件集成测试
测试组件间的交互和端到端工作流
"""

import pytest
import time
import json
import tempfile
import os
from pathlib import Path
from typing import Dict, Any, List
from unittest.mock import Mock, patch, MagicMock

# 导入核心组件
from core.engine import WorkflowEngine
from core.interfaces import (
    BaseStep, ExecutionContext, StepResult, StepStatus, 
    WorkflowConfig, Plugin, Middleware
)
from core.steps import ToolkitStep, CLIStep, ConditionalStep, ParallelStep, ScriptStep
from core.container import DIContainer, get_container, configure_container
from core.errors import (
    FlowError, ErrorMapper, ErrorHandler, ErrorSeverity, ErrorCategory,
    CriticalError, FileSystemError, ValidationError, ExecutionError
)
from core.logger import get_logger
from core.timeout_manager import get_timeout_manager


@pytest.mark.integration
class TestWorkflowEngineIntegration:
    """工作流引擎集成测试"""
    
    def setup_method(self):
        """测试前设置"""
        self.engine = WorkflowEngine()
        self.toolkit = self._create_mock_toolkit()
    
    def teardown_method(self):
        """测试后清理"""
        if hasattr(self.engine, 'context'):
            self.engine.context.clear()
    
    def _create_mock_toolkit(self):
        """创建模拟工具包"""
        toolkit = Mock()
        toolkit.methods = {
            'analyze': Mock(return_value={'files': 10, 'size': '1.2MB'}),
            'process': Mock(return_value='processed_data'),
            'validate': Mock(return_value={'valid': True, 'errors': []}),
            'slow_operation': Mock(return_value='slow_result')
        }
        # 模拟慢操作
        def slow_method():
            time.sleep(0.1)
            return 'slow_result'
        toolkit.methods['slow_operation'].side_effect = slow_method
        
        return toolkit
    
    def test_simple_workflow_execution(self):
        """测试简单工作流执行"""
        scenario = {
            'analyze': 'analyze:.',
            'process': 'process:data'
        }
        
        self.engine.load_scenario(scenario, self.toolkit)
        result = self.engine.execute()
        
        assert result['success'] is True
        assert result['total_steps'] == 2
        assert result['successful_steps'] == 2
        assert result['failed_steps'] == 0
        
        # 验证上下文包含结果
        assert self.engine.context.get('analyze') == {'files': 10, 'size': '1.2MB'}
        assert self.engine.context.get('process') == 'processed_data'
        
        # 验证工具包方法被调用
        self.toolkit.methods['analyze'].assert_called_once()
        self.toolkit.methods['process'].assert_called_once()
    
    def test_complex_workflow_with_conditions(self):
        """测试包含条件的复杂工作流"""
        workflow = {
            'name': 'Complex Analysis Workflow',
            'steps': [
                {
                    'type': 'toolkit',
                    'name': 'initial_scan',
                    'method': 'analyze',
                    'params': '.'
                },
                {
                    'type': 'conditional',
                    'name': 'size_check',
                    'condition': 'initial_scan["files"] > 5',
                    'true_step': {
                        'type': 'toolkit',
                        'name': 'detailed_analysis',
                        'method': 'process',
                        'params': 'detailed'
                    },
                    'false_step': {
                        'type': 'script',
                        'name': 'simple_report',
                        'code': 'result = "Small project, no detailed analysis needed"'
                    }
                }
            ]
        }
        
        self.engine.load_workflow(workflow, self.toolkit)
        result = self.engine.execute()
        
        assert result['success'] is True
        assert result['total_steps'] == 2
        
        # 验证条件逻辑正确执行（files=10 > 5，所以执行true分支）
        assert self.engine.context.get('detailed_analysis') == 'processed_data'
        assert self.engine.context.get('simple_report') is None
    
    def test_parallel_execution_integration(self):
        """测试并行执行集成"""
        workflow = {
            'name': 'Parallel Processing Workflow',
            'steps': [
                {
                    'type': 'parallel',
                    'name': 'parallel_analysis',
                    'max_concurrent': 2,
                    'steps': [
                        {
                            'type': 'toolkit',
                            'name': 'analyze_structure',
                            'method': 'analyze',
                            'params': 'structure'
                        },
                        {
                            'type': 'toolkit',
                            'name': 'analyze_content',
                            'method': 'analyze',
                            'params': 'content'
                        },
                        {
                            'type': 'script',
                            'name': 'compute_stats',
                            'code': 'result = {"lines": 1000, "words": 5000}'
                        }
                    ]
                },
                {
                    'type': 'script',
                    'name': 'merge_results',
                    'code': '''
import json
results = parallel_analysis
merged = {"timestamp": "2024-01-01", "analyses": len(results)}
result = merged
'''
                }
            ]
        }
        
        self.engine.load_workflow(workflow, self.toolkit)
        result = self.engine.execute()
        
        assert result['success'] is True
        assert result['total_steps'] == 2
        
        # 验证并行步骤执行结果
        parallel_results = self.engine.context.get('parallel_analysis')
        assert isinstance(parallel_results, list)
        assert len(parallel_results) == 3
        
        # 验证合并结果
        merged = self.engine.context.get('merge_results')
        assert merged['analyses'] == 3
    
    def test_error_handling_integration(self):
        """测试错误处理集成"""
        # 设置一个方法抛出异常
        self.toolkit.methods['validate'].side_effect = ValueError("Validation failed")
        
        scenario = {
            'analyze': 'analyze:.',
            'validate': 'validate:data',
            'process': 'process:final'
        }
        
        self.engine.load_scenario(scenario, self.toolkit)
        self.engine.set_error_handling_config({
            'mode': 'continue_on_error',
            'max_retries': 2
        })
        
        result = self.engine.execute()
        
        # 工作流应该继续执行，尽管validate失败了
        assert result['success'] is False  # 因为有步骤失败
        assert result['failed_steps'] == 1
        assert result['successful_steps'] == 2  # analyze和process成功
        
        # 验证analyze和process仍被执行
        self.toolkit.methods['analyze'].assert_called_once()
        self.toolkit.methods['process'].assert_called_once()
        
        # 验证错误历史
        assert len(result['history']) == 3
    
    def test_variable_resolution_integration(self):
        """测试变量解析集成"""
        # 设置初始变量
        self.engine.set_variables({
            'input_path': '/test/path',
            'config': {'debug': True, 'verbose': False}
        })
        
        scenario = {
            'scan': 'analyze:[input_path]',
            'debug_info': {
                'executor': 'claude',
                'content': 'Debug mode: [config.debug], Verbose: [config.verbose]',
                'params': '--path [input_path]'
            }
        }
        
        with patch.object(self.engine.executor_registry, 'get_executor') as mock_get_exec:
            mock_executor = Mock()
            mock_executor.execute.return_value = {
                'success': True,
                'output': 'Debug info processed'
            }
            mock_get_exec.return_value = mock_executor
            
            self.engine.load_scenario(scenario, self.toolkit)
            result = self.engine.execute()
        
        assert result['success'] is True
        
        # 验证变量解析
        self.toolkit.methods['analyze'].assert_called_once_with('/test/path')
        
        # 验证CLI步骤的变量解析
        mock_executor.execute.assert_called_once()
        args = mock_executor.execute.call_args[0]
        assert 'Debug mode: True' in args[0]  # content
        assert 'Verbose: False' in args[0]
        assert '--path /test/path' in args[1]  # params
    
    def test_plugin_middleware_integration(self):
        """测试插件和中间件集成"""
        # 创建测试插件
        test_plugin = Mock()
        test_plugin.name = 'test_plugin'
        
        # 创建测试中间件
        test_middleware = Mock()
        test_middleware.before_step.return_value = True
        test_middleware.after_step.side_effect = lambda step, result, context: result
        
        # 注册插件和中间件
        self.engine.plugin_manager.register(test_plugin)
        self.engine.middleware_manager.register(test_middleware)
        
        scenario = {
            'test_step': 'analyze:.'
        }
        
        self.engine.load_scenario(scenario, self.toolkit)
        result = self.engine.execute()
        
        assert result['success'] is True
        
        # 验证插件事件
        test_plugin.on_workflow_start.assert_called_once()
        test_plugin.on_workflow_complete.assert_called_once_with(
            self.engine.context, True
        )
        test_plugin.on_step_start.assert_called_once()
        test_plugin.on_step_complete.assert_called_once()
        
        # 验证中间件调用
        test_middleware.before_step.assert_called_once()
        test_middleware.after_step.assert_called_once()
    
    def test_storage_integration(self):
        """测试存储集成"""
        # 使用临时目录作为文件存储
        with tempfile.TemporaryDirectory() as temp_dir:
            # 配置文件存储
            configure_container({
                'storage': {
                    'type': 'file',
                    'base_path': temp_dir
                }
            })
            
            # 重新创建引擎以使用新配置
            self.engine = WorkflowEngine()
            storage = self.engine.storage_backend
            
            # 测试存储操作
            test_data = {'workflow': 'test', 'results': [1, 2, 3]}
            success = storage.save('test_workflow', test_data)
            assert success is True
            
            loaded_data = storage.load('test_workflow')
            assert loaded_data == test_data
            
            # 验证文件确实被创建
            expected_file = os.path.join(temp_dir, 'test_workflow.json')
            assert os.path.exists(expected_file)
    
    def test_timeout_integration(self):
        """测试超时集成"""
        # 配置短超时
        with patch.object(get_timeout_manager(), 'get_toolkit_timeout', return_value=0.05):
            scenario = {
                'slow_task': 'slow_operation'
            }
            
            self.engine.load_scenario(scenario, self.toolkit)
            result = self.engine.execute()
            
            # 应该由于超时而失败
            assert result['success'] is False
            assert result['failed_steps'] == 1
            assert 'timeout' in str(result['history'][0]['error']).lower()
    
    def test_full_workflow_lifecycle(self):
        """测试完整工作流生命周期"""
        # 创建复杂的多步骤工作流
        workflow = {
            'name': 'Complete Analysis Pipeline',
            'variables': {
                'project_path': '/test/project',
                'output_format': 'json'
            },
            'steps': [
                # 初始扫描
                {
                    'type': 'toolkit',
                    'name': 'initial_scan',
                    'method': 'analyze',
                    'params': '[project_path]'
                },
                # 条件处理
                {
                    'type': 'conditional',
                    'name': 'processing_decision',
                    'condition': 'initial_scan["files"] > 0',
                    'true_step': {
                        'type': 'parallel',
                        'name': 'parallel_processing',
                        'steps': [
                            {
                                'type': 'toolkit',
                                'name': 'validate_structure',
                                'method': 'validate',
                                'params': 'structure'
                            },
                            {
                                'type': 'toolkit',
                                'name': 'process_content',
                                'method': 'process',
                                'params': 'content'
                            }
                        ]
                    }
                },
                # 生成报告
                {
                    'type': 'script',
                    'name': 'generate_report',
                    'code': '''
import json
report = {
    "scan_results": initial_scan,
    "validation": parallel_processing[0]["output"] if parallel_processing else None,
    "processing": parallel_processing[1]["output"] if parallel_processing else None,
    "format": output_format
}
result = report
'''
                }
            ]
        }
        
        # 创建新引擎并加载配置
        engine = WorkflowEngine()
        engine.load_config(workflow)
        
        # 设置工具包
        for step in engine.steps:
            if hasattr(step, 'toolkit') and step.toolkit is None:
                step.toolkit = self.toolkit
        
        # 执行工作流
        result = engine.execute()
        
        assert result['success'] is True
        assert result['total_steps'] == 3
        
        # 验证最终报告
        report = engine.context.get('generate_report')
        assert report is not None
        assert report['scan_results']['files'] == 10
        assert report['format'] == 'json'
        assert report['validation']['valid'] is True
        assert report['processing'] == 'processed_data'
        
        # 验证执行历史完整性
        assert len(result['history']) == 3
        for history_entry in result['history']:
            assert 'step' in history_entry
            assert 'status' in history_entry
            assert 'duration' in history_entry


@pytest.mark.integration  
class TestContainerIntegration:
    """容器集成测试"""
    
    def setup_method(self):
        """测试前设置"""
        self.container = DIContainer()
    
    def test_service_dependencies(self):
        """测试服务依赖关系"""
        # 获取各个服务
        executor_registry = self.container.get('executor_registry')
        variable_resolver = self.container.get('variable_resolver_registry')
        storage_backend = self.container.get('storage_backend')
        plugin_manager = self.container.get('plugin_manager')
        middleware_manager = self.container.get('middleware_manager')
        
        # 验证所有服务都存在
        assert executor_registry is not None
        assert variable_resolver is not None
        assert storage_backend is not None
        assert plugin_manager is not None
        assert middleware_manager is not None
        
        # 验证单例行为
        assert self.container.get('executor_registry') is executor_registry
        assert self.container.get('storage_backend') is storage_backend
    
    def test_engine_container_integration(self):
        """测试引擎与容器的集成"""
        # 创建引擎，应该自动获取容器服务
        engine = WorkflowEngine(self.container)
        
        assert engine.container is self.container
        assert engine.executor_registry is self.container.get('executor_registry')
        assert engine.variable_resolver is self.container.get('variable_resolver_registry')
        assert engine.plugin_manager is self.container.get('plugin_manager')
        assert engine.middleware_manager is self.container.get('middleware_manager')
        assert engine.storage_backend is self.container.get('storage_backend')
    
    def test_configuration_cascading(self):
        """测试配置级联"""
        config = {
            'storage': {
                'type': 'memory'
            },
            'variables': {
                'agent_config_path': 'test_agent.json'
            }
        }
        
        # 配置容器
        configure_container(config)
        
        # 创建引擎并验证配置已应用
        engine = WorkflowEngine()
        
        # 验证存储后端配置
        from core.container import MemoryStorageBackend
        assert isinstance(engine.storage_backend, MemoryStorageBackend)


@pytest.mark.integration
class TestErrorPropagationIntegration:
    """错误传播集成测试"""
    
    def setup_method(self):
        """测试前设置"""
        self.engine = WorkflowEngine()
        self.toolkit = Mock()
    
    def test_error_propagation_through_workflow(self):
        """测试错误在工作流中的传播"""
        # 设置工具包方法：第一个成功，第二个失败，第三个不应执行
        self.toolkit.methods = {
            'step1': Mock(return_value='success1'),
            'step2': Mock(side_effect=RuntimeError("Critical failure")),
            'step3': Mock(return_value='success3')
        }
        
        scenario = {
            'first': 'step1',
            'failing': 'step2',
            'third': 'step3'
        }
        
        # 配置为遇到错误停止
        self.engine.set_error_handling_config({'mode': 'stop_on_error'})
        self.engine.load_scenario(scenario, self.toolkit)
        
        result = self.engine.execute()
        
        assert result['success'] is False
        assert result['successful_steps'] == 1
        assert result['failed_steps'] == 1
        
        # 验证第三步未执行
        self.toolkit.methods['step1'].assert_called_once()
        self.toolkit.methods['step2'].assert_called_once()
        self.toolkit.methods['step3'].assert_not_called()
    
    def test_error_recovery_integration(self):
        """测试错误恢复集成"""
        # 创建会重试的工具包方法
        call_count = 0
        def flaky_method():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise RuntimeError(f"Temporary failure {call_count}")
            return "Finally succeeded"
        
        self.toolkit.methods = {'flaky': Mock(side_effect=flaky_method)}
        
        scenario = {'test': 'flaky'}
        
        # 配置重试
        self.engine.set_error_handling_config({
            'mode': 'stop_on_error',
            'max_retries': 3,
            'retry_delay': 0.01
        })
        self.engine.load_scenario(scenario, self.toolkit)
        
        result = self.engine.execute()
        
        assert result['success'] is True
        assert result['successful_steps'] == 1
        assert self.toolkit.methods['flaky'].call_count == 3  # 2次重试 + 1次成功
    
    def test_plugin_error_handling_integration(self):
        """测试插件错误处理集成"""
        # 创建会抛出异常的插件
        error_plugin = Mock()
        error_plugin.name = 'error_plugin'
        error_plugin.on_workflow_start.side_effect = RuntimeError("Plugin error")
        
        self.engine.plugin_manager.register(error_plugin)
        
        scenario = {'test': 'analyze:.'}
        self.toolkit.methods = {'analyze': Mock(return_value='success')}
        
        self.engine.load_scenario(scenario, self.toolkit)
        
        # 插件错误不应影响工作流执行
        with patch('builtins.print'):  # 抑制错误输出
            result = self.engine.execute()
        
        assert result['success'] is True
        self.toolkit.methods['analyze'].assert_called_once()


@pytest.mark.integration
class TestPerformanceIntegration:
    """性能集成测试"""
    
    def setup_method(self):
        """测试前设置"""
        self.engine = WorkflowEngine()
    
    def test_parallel_performance_gain(self):
        """测试并行执行的性能提升"""
        def slow_operation(duration):
            def method():
                time.sleep(duration)
                return f"completed_after_{duration}s"
            return method
        
        # 创建串行工作流
        serial_steps = []
        for i in range(3):
            step = Mock()
            step.name = f'serial_step_{i}'
            step.validate.return_value = (True, None)
            step.execute.return_value = StepResult(
                status=StepStatus.COMPLETED,
                output=f'result_{i}',
                duration=0.1
            )
            step.execute.side_effect = lambda ctx, i=i: time.sleep(0.1) or StepResult(
                status=StepStatus.COMPLETED, output=f'result_{i}', duration=0.1
            )
            serial_steps.append(step)
        
        # 测试串行执行
        self.engine.steps = serial_steps
        start_time = time.time()
        serial_result = self.engine.execute()
        serial_duration = time.time() - start_time
        
        # 创建并行工作流
        parallel_step = ParallelStep('parallel', serial_steps, max_concurrent=3)
        self.engine.steps = [parallel_step]
        
        start_time = time.time()
        parallel_result = self.engine.execute()
        parallel_duration = time.time() - start_time
        
        # 并行执行应该明显快于串行执行
        assert parallel_duration < serial_duration * 0.8  # 至少快20%
        assert parallel_result['success'] is True
        assert serial_result['success'] is True
    
    def test_memory_usage_stability(self):
        """测试内存使用稳定性"""
        import gc
        import sys
        
        # 创建大量简单步骤
        large_workflow = {
            'steps': [
                {
                    'type': 'script',
                    'name': f'step_{i}',
                    'code': f'result = {i} * 2'
                }
                for i in range(50)
            ]
        }
        
        # 记录初始内存
        gc.collect()
        initial_objects = len(gc.get_objects())
        
        # 执行工作流
        self.engine.load_config(large_workflow)
        result = self.engine.execute()
        
        # 清理并检查内存
        del self.engine
        gc.collect()
        final_objects = len(gc.get_objects())
        
        assert result['success'] is True
        assert result['successful_steps'] == 50
        
        # 内存增长应该在合理范围内（允许一些增长）
        memory_growth = final_objects - initial_objects
        assert memory_growth < 1000  # 允许最多1000个新对象


@pytest.mark.integration
class TestRealWorldScenarios:
    """真实世界场景测试"""
    
    def setup_method(self):
        """测试前设置"""
        self.engine = WorkflowEngine()
        self.temp_dir = tempfile.mkdtemp()
    
    def teardown_method(self):
        """测试后清理"""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_file_processing_pipeline(self):
        """测试文件处理管道"""
        # 创建测试文件
        test_files = []
        for i in range(5):
            file_path = os.path.join(self.temp_dir, f'test_{i}.txt')
            with open(file_path, 'w') as f:
                f.write(f'Test content {i}\n' * (i + 1))
            test_files.append(file_path)
        
        # 创建文件处理工作流
        workflow = {
            'name': 'File Processing Pipeline',
            'variables': {
                'input_dir': self.temp_dir,
                'output_dir': os.path.join(self.temp_dir, 'output')
            },
            'steps': [
                # 扫描输入目录
                {
                    'type': 'script',
                    'name': 'scan_files',
                    'code': f'''
import os
import glob
files = glob.glob(os.path.join(r"{self.temp_dir}", "*.txt"))
result = {{"files": files, "count": len(files)}}
'''
                },
                # 条件检查
                {
                    'type': 'conditional',
                    'name': 'check_files',
                    'condition': 'scan_files["count"] > 0',
                    'true_step': {
                        'type': 'parallel',
                        'name': 'process_files',
                        'max_concurrent': 2,
                        'steps': [
                            {
                                'type': 'script',
                                'name': 'count_lines',
                                'code': '''
total_lines = 0
for file_path in scan_files["files"]:
    with open(file_path, 'r') as f:
        total_lines += len(f.readlines())
result = {"total_lines": total_lines}
'''
                            },
                            {
                                'type': 'script',
                                'name': 'calculate_sizes',
                                'code': '''
import os
total_size = 0
file_sizes = {}
for file_path in scan_files["files"]:
    size = os.path.getsize(file_path)
    file_sizes[file_path] = size
    total_size += size
result = {"total_size": total_size, "file_sizes": file_sizes}
'''
                            }
                        ]
                    }
                },
                # 生成汇总报告
                {
                    'type': 'script',
                    'name': 'generate_summary',
                    'code': '''
import os
os.makedirs(output_dir, exist_ok=True)

summary = {
    "files_processed": scan_files["count"],
    "total_lines": process_files[0]["output"]["total_lines"],
    "total_size": process_files[1]["output"]["total_size"],
    "timestamp": "2024-01-01"
}

# 写入摘要文件
import json
summary_file = os.path.join(output_dir, "summary.json")
with open(summary_file, 'w') as f:
    json.dump(summary, f, indent=2)

result = summary
'''
                }
            ]
        }
        
        self.engine.load_config(workflow)
        result = self.engine.execute()
        
        assert result['success'] is True
        assert result['total_steps'] == 3
        
        # 验证文件扫描结果
        scan_results = self.engine.context.get('scan_files')
        assert scan_results['count'] == 5
        
        # 验证并行处理结果
        process_results = self.engine.context.get('process_files')
        assert len(process_results) == 2
        assert process_results[0]['output']['total_lines'] == 15  # 1+2+3+4+5
        
        # 验证摘要文件创建
        summary_file = os.path.join(self.temp_dir, 'output', 'summary.json')
        assert os.path.exists(summary_file)
        
        with open(summary_file, 'r') as f:
            summary = json.load(f)
            assert summary['files_processed'] == 5
            assert summary['total_lines'] == 15
    
    def test_data_analysis_workflow(self):
        """测试数据分析工作流"""
        # 创建模拟数据分析工作流
        workflow = {
            'name': 'Data Analysis Workflow',
            'variables': {
                'dataset_size': 1000,
                'analysis_type': 'statistical'
            },
            'steps': [
                # 数据生成
                {
                    'type': 'script',
                    'name': 'generate_data',
                    'code': '''
import random
random.seed(42)  # 确保可重复性

data = [random.gauss(50, 15) for _ in range(dataset_size)]
result = {
    "data": data,
    "size": len(data),
    "sample": data[:10]  # 前10个样本
}
'''
                },
                # 并行统计分析
                {
                    'type': 'parallel',
                    'name': 'statistical_analysis',
                    'steps': [
                        {
                            'type': 'script',
                            'name': 'basic_stats',
                            'code': '''
import statistics
data = generate_data["data"]

result = {
    "mean": statistics.mean(data),
    "median": statistics.median(data),
    "stdev": statistics.stdev(data),
    "min": min(data),
    "max": max(data)
}
'''
                        },
                        {
                            'type': 'script',
                            'name': 'distribution_analysis',
                            'code': '''
data = generate_data["data"]

# 分组统计
bins = {}
for value in data:
    bin_key = int(value // 10) * 10  # 10的倍数分组
    bins[bin_key] = bins.get(bin_key, 0) + 1

result = {
    "histogram": bins,
    "outliers": [x for x in data if abs(x - 50) > 30]  # 距离均值超过30的outliers
}
'''
                        }
                    ]
                },
                # 生成分析报告
                {
                    'type': 'script',
                    'name': 'generate_report',
                    'code': '''
basic = statistical_analysis[0]["output"]
dist = statistical_analysis[1]["output"]

report = {
    "dataset_info": {
        "size": generate_data["size"],
        "type": analysis_type
    },
    "summary_statistics": basic,
    "distribution": {
        "histogram_bins": len(dist["histogram"]),
        "outlier_count": len(dist["outliers"])
    },
    "insights": []
}

# 生成洞察
if basic["mean"] > 45:
    report["insights"].append("Dataset shows above-average values")
if len(dist["outliers"]) < generate_data["size"] * 0.05:
    report["insights"].append("Low outlier rate detected")

result = report
'''
                }
            ]
        }
        
        self.engine.load_config(workflow)
        result = self.engine.execute()
        
        assert result['success'] is True
        assert result['total_steps'] == 3
        
        # 验证数据生成
        data_gen = self.engine.context.get('generate_data')
        assert data_gen['size'] == 1000
        assert len(data_gen['data']) == 1000
        
        # 验证统计分析
        stats = self.engine.context.get('statistical_analysis')
        basic_stats = stats[0]['output']
        assert 'mean' in basic_stats
        assert 'stdev' in basic_stats
        assert basic_stats['mean'] > 0  # 应该有合理的统计值
        
        # 验证最终报告
        report = self.engine.context.get('generate_report')
        assert report['dataset_info']['size'] == 1000
        assert 'summary_statistics' in report
        assert len(report['insights']) > 0