#!/usr/bin/env python3
"""
依赖注入容器
管理各种服务和组件的依赖关系
"""

from typing import Any, Dict, Type, TypeVar, Optional, Callable
from .interfaces import ExecutorStrategy, VariableResolver, Plugin, StorageBackend, Middleware
from .executors import ExecutorRegistry
from .resolvers import VariableResolverRegistry


T = TypeVar('T')


class DIContainer:
    """依赖注入容器"""
    
    def __init__(self):
        self._services: Dict[str, Any] = {}
        self._factories: Dict[str, Callable] = {}
        self._singletons: Dict[str, Any] = {}
        self._configure_defaults()
    
    def _configure_defaults(self):
        """配置默认服务"""
        # 注册执行器注册表
        self.register_singleton('executor_registry', lambda: ExecutorRegistry())
        
        # 注册变量解析器注册表
        self.register_singleton('variable_resolver_registry', 
                              lambda: VariableResolverRegistry())
        
        # 注册内存存储后端
        self.register_singleton('storage_backend', lambda: MemoryStorageBackend())
        
        # 注册插件管理器
        self.register_singleton('plugin_manager', lambda: PluginManager())
        
        # 注册中间件管理器
        self.register_singleton('middleware_manager', lambda: MiddlewareManager())
    
    def register_singleton(self, name: str, factory: Callable[[], T]) -> None:
        """注册单例服务"""
        self._factories[name] = factory
    
    def register_transient(self, name: str, factory: Callable[[], T]) -> None:
        """注册瞬态服务（每次获取都创建新实例）"""
        self._services[name] = factory
    
    def register_instance(self, name: str, instance: T) -> None:
        """注册实例"""
        self._singletons[name] = instance
    
    def get(self, name: str) -> Optional[Any]:
        """获取服务"""
        # 先检查单例缓存
        if name in self._singletons:
            return self._singletons[name]
        
        # 检查单例工厂
        if name in self._factories:
            instance = self._factories[name]()
            self._singletons[name] = instance
            return instance
        
        # 检查瞬态服务
        if name in self._services:
            return self._services[name]()
        
        return None
    
    def get_required(self, name: str) -> Any:
        """获取必需的服务（如果不存在则抛出异常）"""
        service = self.get(name)
        if service is None:
            raise ValueError(f"Required service '{name}' not found")
        return service
    
    def configure_executor_registry(self, config: Dict[str, Any]) -> None:
        """配置执行器注册表"""
        registry = self.get_required('executor_registry')
        
        # 清除现有执行器
        registry.executors.clear()
        
        # 根据配置注册执行器
        for executor_config in config.get('executors', []):
            executor_type = executor_config.get('type')
            executor_class = self._get_executor_class(executor_type)
            if executor_class:
                executor = executor_class()
                registry.register(executor)
    
    def configure_variable_resolvers(self, config: Dict[str, Any]) -> None:
        """配置变量解析器"""
        registry = self.get_required('variable_resolver_registry')
        
        # 根据配置更新解析器
        agent_config_path = config.get('agent_config_path', 'agent.json')
        
        # 重新创建注册表
        new_registry = VariableResolverRegistry(agent_config_path)
        self.register_instance('variable_resolver_registry', new_registry)
    
    def _get_executor_class(self, executor_type: str) -> Optional[Type[ExecutorStrategy]]:
        """根据类型获取执行器类"""
        from .executors import ClaudeExecutor, GeminiExecutor, SystemExecutor
        
        executor_classes = {
            'claude': ClaudeExecutor,
            'gemini': GeminiExecutor,
            'system': SystemExecutor
        }
        
        return executor_classes.get(executor_type.lower())


class MemoryStorageBackend(StorageBackend):
    """内存存储后端"""
    
    def __init__(self):
        self._data: Dict[str, Any] = {}
    
    def save(self, key: str, value: Any) -> bool:
        try:
            self._data[key] = value
            return True
        except Exception:
            return False
    
    def load(self, key: str, default: Any = None) -> Any:
        return self._data.get(key, default)
    
    def exists(self, key: str) -> bool:
        return key in self._data
    
    def delete(self, key: str) -> bool:
        if key in self._data:
            del self._data[key]
            return True
        return False
    
    def keys(self) -> list[str]:
        return list(self._data.keys())


class FileStorageBackend(StorageBackend):
    """文件存储后端"""
    
    def __init__(self, base_path: str = "./.workflow_cache"):
        import os
        self.base_path = base_path
        os.makedirs(base_path, exist_ok=True)
    
    def save(self, key: str, value: Any) -> bool:
        import json
        import os
        
        try:
            file_path = os.path.join(self.base_path, f"{key}.json")
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(value, f, ensure_ascii=False, indent=2)
            return True
        except Exception:
            return False
    
    def load(self, key: str, default: Any = None) -> Any:
        import json
        import os
        
        try:
            file_path = os.path.join(self.base_path, f"{key}.json")
            if os.path.exists(file_path):
                with open(file_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception:
            pass
        
        return default
    
    def exists(self, key: str) -> bool:
        import os
        file_path = os.path.join(self.base_path, f"{key}.json")
        return os.path.exists(file_path)
    
    def delete(self, key: str) -> bool:
        import os
        try:
            file_path = os.path.join(self.base_path, f"{key}.json")
            if os.path.exists(file_path):
                os.remove(file_path)
                return True
        except Exception:
            pass
        return False
    
    def keys(self) -> list[str]:
        import os
        try:
            files = os.listdir(self.base_path)
            return [f[:-5] for f in files if f.endswith('.json')]
        except Exception:
            return []


class PluginManager:
    """插件管理器"""
    
    def __init__(self):
        self.plugins: list[Plugin] = []
    
    def register(self, plugin: Plugin) -> None:
        """注册插件"""
        self.plugins.append(plugin)
    
    def unregister(self, plugin_name: str) -> bool:
        """注销插件"""
        for i, plugin in enumerate(self.plugins):
            if plugin.name == plugin_name:
                del self.plugins[i]
                return True
        return False
    
    def emit_workflow_start(self, context) -> None:
        """触发工作流开始事件"""
        for plugin in self.plugins:
            try:
                plugin.on_workflow_start(context)
            except Exception as e:
                print(f"Plugin {plugin.name} error in on_workflow_start: {e}")
    
    def emit_workflow_complete(self, context, success: bool) -> None:
        """触发工作流完成事件"""
        for plugin in self.plugins:
            try:
                plugin.on_workflow_complete(context, success)
            except Exception as e:
                print(f"Plugin {plugin.name} error in on_workflow_complete: {e}")
    
    def emit_step_start(self, step, context) -> None:
        """触发步骤开始事件"""
        for plugin in self.plugins:
            try:
                plugin.on_step_start(step, context)
            except Exception as e:
                print(f"Plugin {plugin.name} error in on_step_start: {e}")
    
    def emit_step_complete(self, step, result, context) -> None:
        """触发步骤完成事件"""
        for plugin in self.plugins:
            try:
                plugin.on_step_complete(step, result, context)
            except Exception as e:
                print(f"Plugin {plugin.name} error in on_step_complete: {e}")
    
    def emit_error(self, step, error, context) -> bool:
        """触发错误事件"""
        for plugin in self.plugins:
            try:
                if plugin.on_error(step, error, context):
                    return True  # 错误已被处理
            except Exception as e:
                print(f"Plugin {plugin.name} error in on_error: {e}")
        return False


class MiddlewareManager:
    """中间件管理器"""
    
    def __init__(self):
        self.middleware: list[Middleware] = []
    
    def register(self, middleware: Middleware) -> None:
        """注册中间件"""
        self.middleware.append(middleware)
    
    def before_step(self, step, context) -> bool:
        """执行步骤前中间件"""
        for mw in self.middleware:
            try:
                if not mw.before_step(step, context):
                    return False  # 中止执行
            except Exception as e:
                print(f"Middleware error in before_step: {e}")
                return False
        return True
    
    def after_step(self, step, result, context):
        """执行步骤后中间件"""
        for mw in reversed(self.middleware):  # 反向执行
            try:
                result = mw.after_step(step, result, context)
            except Exception as e:
                print(f"Middleware error in after_step: {e}")
        return result


# 全局容器实例
container = DIContainer()


def get_container() -> DIContainer:
    """获取全局容器"""
    return container


def configure_container(config: Dict[str, Any]) -> None:
    """配置全局容器"""
    global container
    
    # 配置存储后端
    storage_config = config.get('storage', {})
    storage_type = storage_config.get('type', 'memory')
    
    if storage_type == 'file':
        base_path = storage_config.get('base_path', './.workflow_cache')
        container.register_singleton('storage_backend', lambda: FileStorageBackend(base_path))
    
    # 配置执行器
    if 'executors' in config:
        container.configure_executor_registry(config)
    
    # 配置变量解析器
    if 'variables' in config:
        container.configure_variable_resolvers(config['variables'])