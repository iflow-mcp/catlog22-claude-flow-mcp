#!/usr/bin/env python3
"""
Centralized Logging System for Claude Flow v2
Provides comprehensive logging with multiple levels and debug support
"""

import logging
import sys
import os
import json
from typing import Optional, Dict, Any, List
from pathlib import Path
from datetime import datetime
import threading


class FlowLogger:
    """Centralized logger for workflow system"""
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if hasattr(self, '_initialized'):
            return
        self._initialized = True
        
        self.logger = logging.getLogger('claude_flow')
        self.logger.setLevel(logging.DEBUG)
        
        # Prevent duplicate handlers
        if not self.logger.handlers:
            self._setup_default_handler()
        
        self._debug_enabled = False
        self._verbose_enabled = False
        self._log_file = None
        self._context = {}
    
    def _setup_default_handler(self):
        """Setup default console handler"""
        handler = logging.StreamHandler(sys.stdout)
        handler.setLevel(logging.INFO)
        
        formatter = logging.Formatter(
            '%(asctime)s [%(levelname)s] %(name)s: %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        handler.setFormatter(formatter)
        self.logger.addHandler(handler)
    
    def configure(self, debug: bool = False, verbose: bool = False, log_file: Optional[str] = None, 
                  log_level: str = 'INFO', context: Dict[str, Any] = None):
        """Configure logger settings"""
        self._debug_enabled = debug
        # Auto-enable verbose when debug is enabled
        self._verbose_enabled = verbose or debug
        
        # Auto-create log file in debug mode if not specified
        if debug and not log_file:
            from datetime import datetime
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            log_file = f"workflow_debug_{timestamp}.log"
            self.info(f"Debug mode: Auto-created log file: {log_file}")
        
        self._log_file = log_file
        self._context = context or {}
        
        # Clear existing handlers
        self.logger.handlers.clear()
        
        # Set log level
        level = getattr(logging, log_level.upper(), logging.INFO)
        self.logger.setLevel(level)
        
        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_level = logging.DEBUG if debug else level
        console_handler.setLevel(console_level)
        
        # Enhanced formatter for debug mode
        if debug:
            formatter = logging.Formatter(
                '%(asctime)s.%(msecs)03d [%(levelname)8s] %(name)s:%(funcName)s:%(lineno)d - %(message)s',
                datefmt='%H:%M:%S'
            )
        else:
            formatter = logging.Formatter(
                '%(asctime)s [%(levelname)s] %(message)s',
                datefmt='%H:%M:%S'
            )
        
        console_handler.setFormatter(formatter)
        self.logger.addHandler(console_handler)
        
        # File handler - auto-enable in debug mode or when explicitly specified
        if log_file:
            # In debug mode, record all levels to file
            file_level = logging.DEBUG if debug else level
            self._setup_file_handler(log_file, file_level)
        
        self.debug(f"Logger configured: debug={debug}, level={log_level}, file={log_file}")
    
    def _setup_file_handler(self, log_file: str, level: int):
        """Setup file handler for logging"""
        try:
            log_path = Path(log_file)
            log_path.parent.mkdir(parents=True, exist_ok=True)
            
            file_handler = logging.FileHandler(log_path, mode='a', encoding='utf-8')
            file_handler.setLevel(level)
            
            # Detailed formatter for file output
            formatter = logging.Formatter(
                '%(asctime)s.%(msecs)03d [%(levelname)8s] %(name)s:%(module)s:%(funcName)s:%(lineno)d - %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            )
            file_handler.setFormatter(formatter)
            self.logger.addHandler(file_handler)
            
        except Exception as e:
            self.error(f"Failed to setup file handler: {e}")
    
    def set_context(self, **kwargs):
        """Set logging context variables"""
        self._context.update(kwargs)
    
    def clear_context(self):
        """Clear logging context"""
        self._context.clear()
    
    def _format_message(self, message: str) -> str:
        """Format message with context"""
        if not self._context:
            return message
        
        context_str = " | ".join(f"{k}={v}" for k, v in self._context.items())
        return f"[{context_str}] {message}"
    
    # Logging methods with context support
    def debug(self, message: str, **kwargs):
        """Log debug message"""
        if self._debug_enabled or self.logger.isEnabledFor(logging.DEBUG):
            formatted_msg = self._format_message(message)
            self.logger.debug(formatted_msg, **kwargs)
    
    def info(self, message: str, **kwargs):
        """Log info message"""
        formatted_msg = self._format_message(message)
        self.logger.info(formatted_msg, **kwargs)
    
    def warning(self, message: str, **kwargs):
        """Log warning message"""
        formatted_msg = self._format_message(message)
        self.logger.warning(formatted_msg, **kwargs)
    
    def error(self, message: str, **kwargs):
        """Log error message"""
        formatted_msg = self._format_message(message)
        self.logger.error(formatted_msg, **kwargs)
    
    def critical(self, message: str, **kwargs):
        """Log critical message"""
        formatted_msg = self._format_message(message)
        self.logger.critical(formatted_msg, **kwargs)
    
    def exception(self, message: str, **kwargs):
        """Log exception with traceback"""
        formatted_msg = self._format_message(message)
        self.logger.exception(formatted_msg, **kwargs)
    
    # Workflow-specific logging methods
    def step_start(self, step_name: str, step_type: str = None, **details):
        """Log step start"""
        step_info = f"step={step_name}"
        if step_type:
            step_info += f", type={step_type}"
        
        details_str = ", ".join(f"{k}={v}" for k, v in details.items()) if details else ""
        if details_str:
            step_info += f", {details_str}"
        
        self.info(f"🚀 Starting step: {step_name}")
        if self._debug_enabled:
            self.debug(f"Step details: {step_info}")
    
    def step_success(self, step_name: str, duration: float = None, output_type: str = None):
        """Log step success"""
        message = f"✅ Step completed: {step_name}"
        if duration is not None:
            message += f" ({duration:.2f}s)"
        if output_type:
            message += f" -> {output_type}"
        
        self.info(message)
    
    def step_failure(self, step_name: str, error: str, duration: float = None):
        """Log step failure"""
        message = f"❌ Step failed: {step_name}"
        if duration is not None:
            message += f" (after {duration:.2f}s)"
        
        self.error(message)
        if self._debug_enabled:
            self.debug(f"Failure details: {error}")
    
    def step_skip(self, step_name: str, reason: str = None):
        """Log step skip"""
        message = f"⏭️ Step skipped: {step_name}"
        if reason:
            message += f" - {reason}"
        
        self.info(message)
    
    def workflow_start(self, workflow_name: str, total_steps: int = None):
        """Log workflow start"""
        message = f"🎯 Starting workflow: {workflow_name}"
        if total_steps is not None:
            message += f" ({total_steps} steps)"
        
        self.info(message)
    
    def workflow_complete(self, workflow_name: str, success: bool, duration: float = None, 
                         successful_steps: int = None, failed_steps: int = None):
        """Log workflow completion"""
        status = "✅ COMPLETED" if success else "❌ FAILED"
        message = f"{status}: {workflow_name}"
        
        if duration is not None:
            message += f" ({duration:.2f}s)"
        
        if successful_steps is not None and failed_steps is not None:
            message += f" - Success: {successful_steps}, Failed: {failed_steps}"
        
        if success:
            self.info(message)
        else:
            self.error(message)
    
    def validation_error(self, component: str, error: str):
        """Log validation error"""
        self.error(f"🔍 Validation failed: {component} - {error}")
    
    def retry_attempt(self, step_name: str, attempt: int, max_attempts: int, delay: float = None):
        """Log retry attempt"""
        message = f"🔄 Retry {attempt}/{max_attempts}: {step_name}"
        if delay:
            message += f" (waiting {delay}s)"
        
        self.warning(message)
    
    def method_call(self, method_name: str, params: Any = None):
        """Log method call details"""
        if not self._debug_enabled:
            return
            
        message = f"🔧 Calling method: {method_name}"
        if params:
            # Truncate long parameters
            param_str = str(params)
            if len(param_str) > 100:
                param_str = param_str[:97] + "..."
            message += f" with params: {param_str}"
        
        self.debug(message)
    
    def method_result(self, method_name: str, result_type: str = None, result_size: int = None):
        """Log method result details"""
        if not self._debug_enabled:
            return
            
        message = f"📤 Method result: {method_name}"
        if result_type:
            message += f" -> {result_type}"
        if result_size is not None:
            message += f" ({result_size} items/chars)"
        
        self.debug(message)
    
    def execution_detail(self, component: str, action: str, details: str = None):
        """Log detailed execution information"""
        if not self._debug_enabled:
            return
            
        message = f"⚙️ [{component}] {action}"
        if details:
            message += f": {details}"
        
        self.debug(message)
    
    def step_result(self, step_name: str, result_data: Any = None, output_summary: str = None):
        """Log detailed step result"""
        if not self._verbose_enabled:
            return
        
        message = f"Step result: {step_name}"
        if output_summary:
            message += f" -> {output_summary}"
        
        self.info(message)
        
        # Log detailed result in debug mode
        if self._debug_enabled and result_data:
            if isinstance(result_data, dict):
                if 'stdout' in result_data:
                    self.debug(f"STDOUT: {result_data['stdout'][:200]}...")
                if 'stderr' in result_data:
                    self.debug(f"STDERR: {result_data['stderr'][:200]}...")
                if 'returncode' in result_data:
                    self.debug(f"Return Code: {result_data['returncode']}")
    
    def cli_output(self, command: str, stdout: str = None, stderr: str = None, 
                   returncode: int = None, duration: float = None):
        """Log CLI command output in verbose mode"""
        if not self._verbose_enabled:
            return
        
        # Command execution summary
        status = "OK" if returncode == 0 else "FAIL"
        message = f"{status} Command: {command[:80]}{'...' if len(command) > 80 else ''}"
        if duration:
            message += f" ({duration:.2f}s)"
        
        self.info(message)
        
        # Show detailed output in debug mode - no truncation
        if self._debug_enabled:
            if stdout and stdout.strip():
                # Show full output without truncation
                output_content = stdout.strip()
                self.debug(f"STDOUT:\n{output_content}")
            
            if stderr and stderr.strip():
                # Show full error output without truncation
                error_content = stderr.strip()
                self.debug(f"STDERR:\n{error_content}")
    
    def final_result(self, workflow_name: str, last_step_result: Dict[str, Any] = None):
        """Log final workflow result"""
        if not last_step_result:
            return
        
        self.info(f"Final result from workflow: {workflow_name}")
        
        # Show last step details
        if 'name' in last_step_result:
            self.info(f"   Last step: {last_step_result['name']}")
        
        if 'output' in last_step_result and last_step_result['output']:
            output = last_step_result['output']
            output_type = type(output).__name__
            
            if isinstance(output, dict):
                summary = f"{len(output)} items"
            elif isinstance(output, (list, str)):
                summary = f"{len(output)} items/chars"
            else:
                summary = output_type
                
            self.info(f"   Output: {output_type} ({summary})")
        
        if 'duration' in last_step_result:
            self.info(f"   Duration: {last_step_result['duration']:.2f}s")
        
        # Detailed output in verbose mode
        if self._verbose_enabled and 'output' in last_step_result:
            output = last_step_result['output']
            if isinstance(output, dict) and 'stdout' in output:
                stdout = output['stdout']
                if stdout and stdout.strip():
                    preview = stdout.strip()[:300]
                    self.info(f"   Output preview: {preview}{'...' if len(stdout) > 300 else ''}")
    
    def save_debug_summary(self, filepath: str = None):
        """Save debug information summary to file"""
        if not filepath:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filepath = f"workflow_debug_{timestamp}.log"
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(f"# Claude Flow Debug Summary\n")
                f.write(f"# Generated: {datetime.now().isoformat()}\n")
                f.write(f"# Debug enabled: {self._debug_enabled}\n")
                f.write(f"# Log file: {self._log_file}\n\n")
                
                if self._context:
                    f.write("## Context Variables:\n")
                    for key, value in self._context.items():
                        f.write(f"  {key}: {value}\n")
                    f.write("\n")
                
                f.write("## Log Configuration:\n")
                f.write(f"  Level: {self.logger.level}\n")
                f.write(f"  Handlers: {len(self.logger.handlers)}\n")
                for i, handler in enumerate(self.logger.handlers):
                    f.write(f"    {i}: {type(handler).__name__} (level={handler.level})\n")
            
            self.info(f"Debug summary saved to: {filepath}")
            return filepath
            
        except Exception as e:
            self.error(f"Failed to save debug summary: {e}")
            return None


class InteractionLogger:
    """专门记录CLI交互的类"""
    
    def __init__(self, logger: FlowLogger):
        self.logger = logger
        self.interactions: List[Dict[str, Any]] = []
        self._lock = threading.Lock()
    
    def log_command(self, command: str):
        """记录执行的命令"""
        entry = {
            'timestamp': datetime.now().isoformat(),
            'type': 'command',
            'content': command
        }
        
        with self._lock:
            self.interactions.append(entry)
        
        self.logger.info(f"Executing: {command}")
        self.logger.debug(f"CMD: {command}")
    
    def log_output(self, output: str, is_error: bool = False):
        """记录命令输出"""
        if not output.strip():
            return
            
        entry = {
            'timestamp': datetime.now().isoformat(),
            'type': 'error' if is_error else 'output',
            'content': output.strip()
        }
        
        with self._lock:
            self.interactions.append(entry)
        
        if is_error:
            self.logger.error(f"CLI Error: {output.strip()}")
        else:
            self.logger.debug(f"CLI Output: {output.strip()}")
    
    def log_streaming_line(self, line: str, is_error: bool = False):
        """记录流式输出的单行"""
        if not line.strip():
            return
            
        # 记录到交互历史
        entry = {
            'timestamp': datetime.now().isoformat(),
            'type': 'stream_error' if is_error else 'stream_output',
            'content': line.strip()
        }
        
        with self._lock:
            self.interactions.append(entry)
        
        # 记录到日志文件
        if is_error:
            self.logger.debug(f"CLI Stream Error: {line.strip()}")
        else:
            self.logger.debug(f"CLI Stream: {line.strip()}")
    
    def save_interactions(self, filepath: str = None):
        """保存完整交互历史"""
        if not filepath:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filepath = f"workflow_interactions_{timestamp}.json"
        
        try:
            with self._lock:
                interactions_copy = self.interactions.copy()
            
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(interactions_copy, f, indent=2, ensure_ascii=False)
            
            self.logger.info(f"Interactions saved to: {filepath}")
            return filepath
            
        except Exception as e:
            self.logger.error(f"Failed to save interactions: {e}")
            return None
    
    def get_interaction_count(self) -> int:
        """获取交互记录数量"""
        with self._lock:
            return len(self.interactions)
    
    def clear_interactions(self):
        """清空交互记录"""
        with self._lock:
            self.interactions.clear()


# Global logger instance
logger = FlowLogger()

# Global interaction logger
interaction_logger = InteractionLogger(logger)

# Convenience functions for direct import
def configure_logging(debug: bool = False, verbose: bool = False, log_file: Optional[str] = None, 
                     log_level: str = 'INFO', context: Dict[str, Any] = None):
    """Configure the global logger"""
    logger.configure(debug=debug, verbose=verbose, log_file=log_file, log_level=log_level, context=context)

def get_logger() -> FlowLogger:
    """Get the global logger instance"""
    return logger

def get_interaction_logger() -> InteractionLogger:
    """Get the global interaction logger instance"""
    return interaction_logger

def debug(message: str, **kwargs):
    """Log debug message"""
    logger.debug(message, **kwargs)

def info(message: str, **kwargs):
    """Log info message"""
    logger.info(message, **kwargs)

def warning(message: str, **kwargs):
    """Log warning message"""
    logger.warning(message, **kwargs)

def error(message: str, **kwargs):
    """Log error message"""
    logger.error(message, **kwargs)

def critical(message: str, **kwargs):
    """Log critical message"""
    logger.critical(message, **kwargs)

def exception(message: str, **kwargs):
    """Log exception with traceback"""
    logger.exception(message, **kwargs)