#!/usr/bin/env python3
"""
Claude Code 工作流工具包

包含三个核心方法：
1. analyze_structure - 分析代码结构，支持.gitignore过滤，返回路径及代码行数
2. pack_claude_md - 打包当前工作空间中所有Claude.md文件内容，返回路径+内容形式
3. pack_files - 打包指定文件夹或文件，支持.gitignore过滤，返回路径+内容形式
"""

import os
import json
from pathlib import Path
import fnmatch
import time
from typing import Dict, Any

# Import the new error handling system
try:
    from core.logger import get_logger
    from core.errors import (
        FileSystemError, ValidationError, ErrorSeverity, ErrorContext
    )
except ImportError:
    # Fallback for standalone usage
    class DummyLogger:
        def debug(self, msg): pass
        def info(self, msg): pass
        def warning(self, msg): pass
        def error(self, msg): pass
    
    def get_logger():
        return DummyLogger()
    
    class FileSystemError(Exception): pass
    class ValidationError(Exception): pass


def output_as(name):
    """
    装饰器：定义方法返回值的变量名
    方法返回的整个对象会存储为该变量名，支持点号访问属性
    
    Args:
        name: 变量名，返回值会存储到context中的这个变量
    
    Example:
        @output_as('project_analysis')
        def some_method(self, path=None):
            return {'files': {...}, 'summary': {...}}
        
        # 在prompt中可以使用：
        # [project_analysis.files] 或 [project_analysis.summary.total_lines]
    """
    def decorator(func):
        func._output_name = name
        return func
    return decorator


class ClaudeToolkit:
    def __init__(self, cli_args=None):
        self.cli_args = cli_args or {}
        self.logger = get_logger()
        self.methods = {
            'analyze': self.analyze_structure,
            'pack_claude_md': self.pack_claude_md,
            'pack': self.pack_files
        }
        
        # Set logger context
        self.logger.set_context(component='toolkit')
        
    def _read_gitignore(self, path):
        """读取.gitignore规则"""
        gitignore_patterns = []
        current_path = Path(path).resolve()
        
        # 向上递归查找所有.gitignore文件
        while current_path != current_path.parent:
            gitignore_path = current_path / '.gitignore'
            if gitignore_path.exists():
                try:
                    with open(gitignore_path, 'r', encoding='utf-8') as f:
                        for line in f:
                            line = line.strip()
                            if line and not line.startswith('#'):
                                gitignore_patterns.append(line)
                except UnicodeDecodeError:
                    continue
            current_path = current_path.parent
            
        # 添加一些默认忽略规则
        default_ignores = [
            '*.pyc', '__pycache__', '.git', '.svn', '.hg',
            'node_modules', '.DS_Store', '*.log', '.env'
        ]
        gitignore_patterns.extend(default_ignores)
        
        return gitignore_patterns
    
    def _should_ignore(self, file_path, ignore_patterns):
        """检查文件是否应被忽略"""
        file_path = Path(file_path)
        
        for pattern in ignore_patterns:
            # 处理目录匹配
            if pattern.endswith('/'):
                if file_path.is_dir() and fnmatch.fnmatch(file_path.name, pattern[:-1]):
                    return True
                # 检查路径中是否包含被忽略的目录
                for parent in file_path.parents:
                    if fnmatch.fnmatch(parent.name, pattern[:-1]):
                        return True
            else:
                # 文件匹配
                if fnmatch.fnmatch(file_path.name, pattern):
                    return True
                # 路径匹配
                if fnmatch.fnmatch(str(file_path), pattern):
                    return True
                    
        return False
    
    @output_as('workspace_struct')
    def analyze_structure(self, path=None):
        """
        分析代码结构，支持.gitignore过滤，返回路径及代码行数
        
        使用示例：
        - [workspace_struct.files] - 获取文件列表
        - [workspace_struct.summary.total_lines] - 获取总行数
        - [workspace_struct.summary.languages] - 获取语言统计
        
        Args:
            path: 要分析的路径，如果为None则从CLI参数获取，默认为当前目录
            
        Returns:
            dict: {
                'files': {path: lines_count},
                'summary': {
                    'total_files': int,
                    'total_lines': int,
                    'languages': {ext: count}
                },
                'timestamp': str
            }
            
        Raises:
            FileSystemError: When path doesn't exist or access is denied
            ValidationError: When path parameter is invalid
        """
        if not path:
            path = self.cli_args.get('path', '.')
            
        # Validate path parameter
        if not isinstance(path, (str, Path)):
            raise ValidationError(
                f"Invalid path type: {type(path)}. Expected str or Path",
                parameters={'path': path, 'type': type(path)}
            )
        
        try:
            path = Path(path).resolve()
        except (OSError, ValueError) as e:
            raise ValidationError(f"Invalid path format: {path} - {e}", parameters={'path': str(path)})
        
        self.logger.debug(f"🔍 Analyzing structure for path: {path}")
        self.logger.execution_detail("toolkit", "analyze_structure", f"Target path: {path}")
        
        # Check if path exists
        if not path.exists():
            raise FileSystemError(
                f"Path does not exist: {path}",
                str(path), ErrorSeverity.CRITICAL
            )
        
        # Check if path is readable
        if not os.access(path, os.R_OK):
            raise FileSystemError(
                f"Permission denied: cannot read path {path}",
                str(path), ErrorSeverity.HIGH
            )
            
        result = {
            'files': {},
            'summary': {
                'total_files': 0,
                'total_lines': 0,
                'languages': {}
            },
            'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
        }
        
        ignore_patterns = self._read_gitignore(path)
        
        if path.is_file():
            # 单个文件
            if not self._should_ignore(path, ignore_patterns):
                try:
                    with open(path, 'r', encoding='utf-8') as f:
                        lines = len(f.readlines())
                        result['files'][str(path)] = lines
                        result['summary']['total_files'] = 1
                        result['summary']['total_lines'] = lines
                        
                        ext = path.suffix.lower()
                        result['summary']['languages'][ext] = 1
                        
                        self.logger.debug(f"Analyzed file {path}: {lines} lines")
                        
                except UnicodeDecodeError as e:
                    self.logger.warning(f"Cannot decode file {path}: {e}")
                    result['files'][str(path)] = 0
                    result['summary']['total_files'] = 1
                except PermissionError as e:
                    raise FileSystemError(
                        f"Permission denied reading file: {path}",
                        str(path), ErrorSeverity.HIGH, e
                    )
                except IOError as e:
                    raise FileSystemError(
                        f"IO error reading file: {path} - {e}",
                        str(path), ErrorSeverity.HIGH, e
                    )
        else:
            # 目录遍历
            for root, dirs, files in os.walk(path):
                root_path = Path(root)
                
                # 过滤目录
                dirs[:] = [d for d in dirs if not self._should_ignore(root_path / d, ignore_patterns)]
                
                for file in files:
                    file_path = root_path / file
                    
                    if not self._should_ignore(file_path, ignore_patterns):
                        try:
                            with open(file_path, 'r', encoding='utf-8') as f:
                                lines = len(f.readlines())
                                result['files'][str(file_path)] = lines
                                result['summary']['total_lines'] += lines
                                result['summary']['total_files'] += 1
                                
                                # 统计语言类型
                                ext = file_path.suffix.lower()
                                if ext:
                                    result['summary']['languages'][ext] = result['summary']['languages'].get(ext, 0) + 1
                                    
                        except UnicodeDecodeError as e:
                            self.logger.warning(f"Cannot decode file {file_path}: skipping")
                            result['files'][str(file_path)] = 0
                            result['summary']['total_files'] += 1
                        except PermissionError as e:
                            self.logger.warning(f"Permission denied for file {file_path}: skipping")
                            result['files'][str(file_path)] = 0
                            result['summary']['total_files'] += 1
                        except IOError as e:
                            self.logger.warning(f"IO error reading {file_path}: {e}")
                            result['files'][str(file_path)] = 0
                            result['summary']['total_files'] += 1
        
        # Log final results
        self.logger.execution_detail("toolkit", "analyze_structure", 
                                     f"Completed: {result['summary']['total_files']} files, "
                                     f"{result['summary']['total_lines']} lines")
        
        return result
    
    @output_as('claude_docs')
    def pack_claude_md(self):
        """
        打包当前工作空间中所有Claude.md文件内容，返回路径+内容形式
        
        使用示例：
        - [claude_docs.content] - 获取合并的内容
        - [claude_docs.files] - 获取文件列表
        - [claude_docs.metadata.file_count] - 获取文件数量
        
        Returns:
            dict: {
                'files': [file_paths],
                'content': combined_content,
                'metadata': {
                    'file_count': int,
                    'total_size': int,
                    'files_info': {path: {size, modified}}
                },
                'timestamp': str
            }
        """
        result = {
            'files': [],
            'content': '',
            'metadata': {
                'file_count': 0,
                'total_size': 0,
                'files_info': {}
            },
            'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
        }
        
        ignore_patterns = self._read_gitignore('.')
        
        # 查找所有Claude.md文件
        for root, dirs, files in os.walk('.'):
            root_path = Path(root)
            
            # 过滤目录
            dirs[:] = [d for d in dirs if not self._should_ignore(root_path / d, ignore_patterns)]
            
            for file in files:
                if file.lower() in ['claude.md', 'CLAUDE.md']:
                    file_path = root_path / file
                    
                    if not self._should_ignore(file_path, ignore_patterns):
                        try:
                            stat = file_path.stat()
                            with open(file_path, 'r', encoding='utf-8') as f:
                                content = f.read()
                                
                                # 添加到结果
                                result['files'].append(str(file_path))
                                result['content'] += f"\n\n# File: {file_path}\n# Modified: {time.ctime(stat.st_mtime)}\n\n{content}"
                                result['metadata']['file_count'] += 1
                                result['metadata']['total_size'] += stat.st_size
                                result['metadata']['files_info'][str(file_path)] = {
                                    'size': stat.st_size,
                                    'modified': time.ctime(stat.st_mtime)
                                }
                                
                        except (UnicodeDecodeError, PermissionError) as e:
                            result['metadata']['files_info'][str(file_path)] = {
                                'error': str(e)
                            }
                            
        if not result['files']:
            result['content'] = "No Claude.md files found in the workspace."
            
        return result
    
    @output_as('source_code')
    def pack_files(self, path=None):
        """
        打包指定文件夹或文件，支持.gitignore过滤，返回路径+内容形式
        
        使用示例：
        - [source_code.content] - 获取打包的内容
        - [source_code.files] - 获取文件列表
        - [source_code.metadata.total_size] - 获取总大小
        
        Args:
            path: 要打包的路径，如果为None则从CLI参数获取，默认为当前目录
            
        Returns:
            dict: {
                'files': [file_paths],
                'content': {path: file_content},
                'metadata': {
                    'file_count': int,
                    'total_size': int,
                    'languages': {ext: count}
                },
                'timestamp': str
            }
            
        Raises:
            FileSystemError: When path doesn't exist or access is denied
            ValidationError: When path parameter is invalid
        """
        if not path:
            path = self.cli_args.get('path', '.')
            
        # Validate path parameter
        if not isinstance(path, (str, Path)):
            raise ValidationError(
                f"Invalid path type: {type(path)}. Expected str or Path",
                parameters={'path': path, 'type': type(path)}
            )
        
        try:
            path = Path(path).resolve()
        except (OSError, ValueError) as e:
            raise ValidationError(f"Invalid path format: {path} - {e}", parameters={'path': str(path)})
        
        self.logger.debug(f"📦 Packing files for path: {path}")
        self.logger.execution_detail("toolkit", "pack_files", f"Target path: {path}")
        
        if not path.exists():
            raise FileSystemError(
                f"Path does not exist: {path}",
                str(path), ErrorSeverity.CRITICAL
            )
        
        # Check if path is readable
        if not os.access(path, os.R_OK):
            raise FileSystemError(
                f"Permission denied: cannot read path {path}",
                str(path), ErrorSeverity.HIGH
            )
            
        result = {
            'files': [],
            'content': {},
            'metadata': {
                'file_count': 0,
                'total_size': 0,
                'languages': {}
            },
            'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
        }
        
        ignore_patterns = self._read_gitignore(path if path.is_dir() else path.parent)
        
        if path.is_file():
            # 单个文件
            if not self._should_ignore(path, ignore_patterns):
                try:
                    stat = path.stat()
                    with open(path, 'r', encoding='utf-8') as f:
                        content = f.read()
                        result['files'].append(str(path))
                        result['content'][str(path)] = content
                        result['metadata']['file_count'] = 1
                        result['metadata']['total_size'] = stat.st_size
                        
                        ext = path.suffix.lower()
                        if ext:
                            result['metadata']['languages'][ext] = 1
                            
                        self.logger.debug(f"Packed file {path}: {len(content)} chars")
                            
                except UnicodeDecodeError as e:
                    error_msg = f"Cannot decode file {path}: {e}"
                    self.logger.error(error_msg)
                    result['content'][str(path)] = f"Error: {error_msg}"
                    result['metadata']['file_count'] = 1
                except PermissionError as e:
                    raise FileSystemError(
                        f"Permission denied reading file: {path}",
                        str(path), ErrorSeverity.HIGH, e
                    )
                except IOError as e:
                    raise FileSystemError(
                        f"IO error reading file: {path} - {e}",
                        str(path), ErrorSeverity.HIGH, e
                    )
        else:
            # 目录遍历
            for root, dirs, files in os.walk(path):
                root_path = Path(root)
                
                # 过滤目录
                dirs[:] = [d for d in dirs if not self._should_ignore(root_path / d, ignore_patterns)]
                
                for file in files:
                    file_path = root_path / file
                    
                    if not self._should_ignore(file_path, ignore_patterns):
                        try:
                            stat = file_path.stat()
                            
                            # 跳过过大的文件（>1MB）
                            if stat.st_size > 1024 * 1024:
                                result['content'][str(file_path)] = f"File too large ({stat.st_size} bytes), skipped."
                            else:
                                with open(file_path, 'r', encoding='utf-8') as f:
                                    content = f.read()
                                    result['files'].append(str(file_path))
                                    result['content'][str(file_path)] = content
                                    
                            result['metadata']['file_count'] += 1
                            result['metadata']['total_size'] += stat.st_size
                            
                            # 统计语言类型
                            ext = file_path.suffix.lower()
                            if ext:
                                result['metadata']['languages'][ext] = result['metadata']['languages'].get(ext, 0) + 1
                                
                        except (UnicodeDecodeError, PermissionError) as e:
                            result['content'][str(file_path)] = f"Error reading file: {e}"
                            result['metadata']['file_count'] += 1
                            
        return result
    
    def get_output_name(self, method_name):
        """获取方法的输出变量名"""
        # First try direct method lookup
        method = self.methods.get(method_name)
        
        # If not found, try to get method directly from the class
        if not method:
            method = getattr(self, method_name, None)
        
        if method and hasattr(method, '_output_name'):
            return method._output_name
        # 如果没有装饰器，使用方法名作为默认变量名
        return method_name


# 测试代码
if __name__ == '__main__':
    import sys
    
    # 简单的命令行测试
    toolkit = ClaudeToolkit()
    
    if len(sys.argv) > 1:
        method = sys.argv[1]
        path = sys.argv[2] if len(sys.argv) > 2 else None
        
        if method == 'analyze':
            result = toolkit.analyze_structure(path)
        elif method == 'pack_claude_md':
            result = toolkit.pack_claude_md()
        elif method == 'pack':
            result = toolkit.pack_files(path)
        else:
            print(f"Unknown method: {method}")
            sys.exit(1)
            
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print("Usage:")
        print("  python claude_toolkit.py analyze [path]")
        print("  python claude_toolkit.py pack_claude_md")
        print("  python claude_toolkit.py pack [path]")