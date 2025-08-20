#!/usr/bin/env python3
"""
Error Classification System for Claude Flow v2
Provides structured error handling with severity levels and recovery strategies
"""

from enum import Enum
from typing import Optional, Dict, Any, List
from dataclasses import dataclass


class ErrorSeverity(Enum):
    """Error severity levels that determine handling strategy"""
    CRITICAL = "critical"      # Stop execution immediately
    HIGH = "high"             # Stop execution, allow user override
    MEDIUM = "medium"         # Log error, continue execution
    LOW = "low"               # Log warning, continue execution


class ErrorCategory(Enum):
    """Categories of errors for classification"""
    FILESYSTEM = "filesystem"      # File/directory access issues
    VALIDATION = "validation"      # Parameter/input validation
    EXECUTION = "execution"        # Runtime execution failures
    NETWORK = "network"           # Network/API failures
    CONFIGURATION = "configuration"  # Config/setup issues
    DEPENDENCY = "dependency"      # Missing dependencies
    TIMEOUT = "timeout"           # Operation timeouts
    PERMISSION = "permission"      # Permission/access denied
    RESOURCE = "resource"         # Resource exhaustion


@dataclass
class ErrorContext:
    """Context information for error handling"""
    step_name: Optional[str] = None
    file_path: Optional[str] = None
    method_name: Optional[str] = None
    parameters: Optional[Dict[str, Any]] = None
    attempt_number: int = 1
    max_attempts: int = 1
    metadata: Optional[Dict[str, Any]] = None


class FlowError(Exception):
    """Base exception class for Claude Flow errors"""
    
    def __init__(self, message: str, severity: ErrorSeverity = ErrorSeverity.MEDIUM,
                 category: ErrorCategory = ErrorCategory.EXECUTION,
                 context: Optional[ErrorContext] = None,
                 recoverable: bool = None, original_error: Optional[Exception] = None):
        super().__init__(message)
        self.message = message
        self.severity = severity
        self.category = category
        self.context = context or ErrorContext()
        self.original_error = original_error
        
        # Auto-determine if recoverable based on severity if not specified
        if recoverable is None:
            self.recoverable = severity in [ErrorSeverity.MEDIUM, ErrorSeverity.LOW]
        else:
            self.recoverable = recoverable
    
    def should_stop_execution(self) -> bool:
        """Determine if this error should stop workflow execution"""
        return self.severity in [ErrorSeverity.CRITICAL, ErrorSeverity.HIGH]
    
    def can_retry(self) -> bool:
        """Determine if this error allows retry attempts"""
        return self.recoverable and self.context.attempt_number < self.context.max_attempts
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert error to dictionary for logging/serialization"""
        return {
            'message': self.message,
            'severity': self.severity.value,
            'category': self.category.value,
            'recoverable': self.recoverable,
            'step_name': self.context.step_name,
            'file_path': self.context.file_path,
            'method_name': self.context.method_name,
            'attempt': f"{self.context.attempt_number}/{self.context.max_attempts}",
            'original_error': str(self.original_error) if self.original_error else None
        }


# Specific error types

class CriticalError(FlowError):
    """Critical errors that must stop execution immediately"""
    
    def __init__(self, message: str, category: ErrorCategory = ErrorCategory.EXECUTION,
                 context: Optional[ErrorContext] = None, original_error: Optional[Exception] = None):
        super().__init__(message, ErrorSeverity.CRITICAL, category, context, False, original_error)


class FileSystemError(FlowError):
    """File system related errors"""
    
    def __init__(self, message: str, file_path: str = None, 
                 severity: ErrorSeverity = ErrorSeverity.HIGH,
                 original_error: Optional[Exception] = None):
        context = ErrorContext(file_path=file_path)
        recoverable = severity != ErrorSeverity.CRITICAL
        super().__init__(message, severity, ErrorCategory.FILESYSTEM, context, recoverable, original_error)


class ValidationError(FlowError):
    """Parameter and input validation errors"""
    
    def __init__(self, message: str, step_name: str = None, parameters: Dict[str, Any] = None,
                 severity: ErrorSeverity = ErrorSeverity.HIGH,
                 original_error: Optional[Exception] = None):
        context = ErrorContext(step_name=step_name, parameters=parameters)
        super().__init__(message, severity, ErrorCategory.VALIDATION, context, False, original_error)


class ExecutionError(FlowError):
    """Runtime execution errors"""
    
    def __init__(self, message: str, step_name: str = None, method_name: str = None,
                 severity: ErrorSeverity = ErrorSeverity.MEDIUM,
                 recoverable: bool = True, original_error: Optional[Exception] = None):
        context = ErrorContext(step_name=step_name, method_name=method_name)
        super().__init__(message, severity, ErrorCategory.EXECUTION, context, recoverable, original_error)


class NetworkError(FlowError):
    """Network and API related errors"""
    
    def __init__(self, message: str, severity: ErrorSeverity = ErrorSeverity.MEDIUM,
                 original_error: Optional[Exception] = None):
        super().__init__(message, severity, ErrorCategory.NETWORK, None, True, original_error)


class ConfigurationError(FlowError):
    """Configuration and setup errors"""
    
    def __init__(self, message: str, severity: ErrorSeverity = ErrorSeverity.HIGH,
                 original_error: Optional[Exception] = None):
        super().__init__(message, severity, ErrorCategory.CONFIGURATION, None, False, original_error)


class DependencyError(FlowError):
    """Missing dependency errors"""
    
    def __init__(self, message: str, dependency_name: str = None,
                 severity: ErrorSeverity = ErrorSeverity.HIGH,
                 original_error: Optional[Exception] = None):
        context = ErrorContext(metadata={'dependency': dependency_name})
        super().__init__(message, severity, ErrorCategory.DEPENDENCY, context, False, original_error)


class TimeoutError(FlowError):
    """Operation timeout errors"""
    
    def __init__(self, message: str, timeout_seconds: float = None,
                 severity: ErrorSeverity = ErrorSeverity.MEDIUM,
                 original_error: Optional[Exception] = None):
        context = ErrorContext(metadata={'timeout': timeout_seconds})
        super().__init__(message, severity, ErrorCategory.TIMEOUT, context, True, original_error)


class PermissionError(FlowError):
    """Permission and access denied errors"""
    
    def __init__(self, message: str, file_path: str = None,
                 severity: ErrorSeverity = ErrorSeverity.HIGH,
                 original_error: Optional[Exception] = None):
        context = ErrorContext(file_path=file_path)
        super().__init__(message, severity, ErrorCategory.PERMISSION, context, False, original_error)


class ResourceError(FlowError):
    """Resource exhaustion errors"""
    
    def __init__(self, message: str, resource_type: str = None,
                 severity: ErrorSeverity = ErrorSeverity.HIGH,
                 original_error: Optional[Exception] = None):
        context = ErrorContext(metadata={'resource_type': resource_type})
        super().__init__(message, severity, ErrorCategory.RESOURCE, context, True, original_error)


class ErrorMapper:
    """Maps standard Python exceptions to Flow errors"""
    
    # Mapping of standard exceptions to Flow error types and severities
    _mappings = {
        FileNotFoundError: (FileSystemError, ErrorSeverity.CRITICAL),
        PermissionError: (PermissionError, ErrorSeverity.HIGH),
        IsADirectoryError: (FileSystemError, ErrorSeverity.HIGH),
        OSError: (FileSystemError, ErrorSeverity.HIGH),
        ValueError: (ValidationError, ErrorSeverity.HIGH),
        TypeError: (ValidationError, ErrorSeverity.HIGH),
        KeyError: (ValidationError, ErrorSeverity.MEDIUM),
        AttributeError: (ExecutionError, ErrorSeverity.MEDIUM),
        ImportError: (DependencyError, ErrorSeverity.HIGH),
        ModuleNotFoundError: (DependencyError, ErrorSeverity.HIGH),
        ConnectionError: (NetworkError, ErrorSeverity.MEDIUM),
        TimeoutError: (TimeoutError, ErrorSeverity.MEDIUM),
        MemoryError: (ResourceError, ErrorSeverity.CRITICAL),
        RecursionError: (ResourceError, ErrorSeverity.HIGH),
    }
    
    @classmethod
    def map_exception(cls, exc: Exception, step_name: str = None,
                     file_path: str = None, method_name: str = None) -> FlowError:
        """Map a standard Python exception to a Flow error"""
        exc_type = type(exc)
        
        if exc_type in cls._mappings:
            error_class, default_severity = cls._mappings[exc_type]
            
            # Create context
            context = ErrorContext(
                step_name=step_name,
                file_path=file_path,
                method_name=method_name
            )
            
            # Create appropriate error instance
            if error_class == FileSystemError:
                return FileSystemError(str(exc), file_path, default_severity, exc)
            elif error_class == ValidationError:
                return ValidationError(str(exc), step_name, None, default_severity, exc)
            elif error_class == ExecutionError:
                return ExecutionError(str(exc), step_name, method_name, default_severity, True, exc)
            elif error_class == DependencyError:
                return DependencyError(str(exc), None, default_severity, exc)
            elif error_class == NetworkError:
                return NetworkError(str(exc), default_severity, exc)
            elif error_class == PermissionError:
                return PermissionError(str(exc), file_path, default_severity, exc)
            elif error_class == TimeoutError:
                return TimeoutError(str(exc), None, default_severity, exc)
            elif error_class == ResourceError:
                return ResourceError(str(exc), exc_type.__name__, default_severity, exc)
        
        # Default mapping for unknown exceptions
        context = ErrorContext(
            step_name=step_name,
            file_path=file_path,
            method_name=method_name
        )
        
        return ExecutionError(
            f"Unexpected error: {exc}",
            step_name, method_name,
            ErrorSeverity.MEDIUM, True, exc
        )


class ErrorHandler:
    """Centralized error handling and recovery logic"""
    
    def __init__(self):
        self.error_history: List[FlowError] = []
        self.recovery_strategies = {}
    
    def handle_error(self, error: FlowError, stop_on_error: bool = True,
                    interactive: bool = False) -> bool:
        """
        Handle a flow error and determine if execution should continue
        
        Returns:
            bool: True if execution should continue, False if it should stop
        """
        self.error_history.append(error)
        
        # Always stop for critical errors
        if error.severity == ErrorSeverity.CRITICAL:
            return False
        
        # Stop for high severity if stop_on_error is enabled
        if error.severity == ErrorSeverity.HIGH and stop_on_error:
            if interactive:
                return self._ask_user_to_continue(error)
            return False
        
        # Continue for medium and low severity errors
        return True
    
    def _ask_user_to_continue(self, error: FlowError) -> bool:
        """Ask user if they want to continue after an error"""
        print(f"\n⚠️ Error occurred: {error.message}")
        print(f"Severity: {error.severity.value.upper()}")
        print(f"Category: {error.category.value}")
        
        while True:
            response = input("Continue execution? (y/N): ").strip().lower()
            if response in ['y', 'yes']:
                return True
            elif response in ['n', 'no', '']:
                return False
            else:
                print("Please enter 'y' for yes or 'n' for no")
    
    def get_error_summary(self) -> Dict[str, Any]:
        """Get summary of all errors encountered"""
        if not self.error_history:
            return {'total_errors': 0}
        
        summary = {
            'total_errors': len(self.error_history),
            'by_severity': {},
            'by_category': {},
            'critical_errors': [],
            'recoverable_count': 0
        }
        
        for error in self.error_history:
            # Count by severity
            severity = error.severity.value
            summary['by_severity'][severity] = summary['by_severity'].get(severity, 0) + 1
            
            # Count by category
            category = error.category.value
            summary['by_category'][category] = summary['by_category'].get(category, 0) + 1
            
            # Track critical errors
            if error.severity == ErrorSeverity.CRITICAL:
                summary['critical_errors'].append(error.to_dict())
            
            # Count recoverable errors
            if error.recoverable:
                summary['recoverable_count'] += 1
        
        return summary
    
    def clear_history(self):
        """Clear error history"""
        self.error_history.clear()


# Global error handler instance
error_handler = ErrorHandler()

def get_error_handler() -> ErrorHandler:
    """Get the global error handler instance"""
    return error_handler