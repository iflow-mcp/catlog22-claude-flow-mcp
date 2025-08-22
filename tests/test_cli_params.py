#!/usr/bin/env python3
"""
CLI参数解析器单元测试
测试CLIParamsParser类的各种功能
"""

import unittest
import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from core.cli_params import CLIParamsParser, CLAUDE_CLI_PARAMS, GEMINI_CLI_PARAMS


class TestCLIParamsParser(unittest.TestCase):
    """CLI参数解析器测试类"""
    
    def setUp(self):
        """测试前设置"""
        self.parser = CLIParamsParser()
    
    def test_parse_empty_params(self):
        """测试空参数字符串"""
        result = self.parser.parse_params("", "claude")
        self.assertEqual(result, {})
        
        result = self.parser.parse_params("   ", "gemini")
        self.assertEqual(result, {})
    
    def test_parse_single_flag_param(self):
        """测试单个布尔标志参数"""
        result = self.parser.parse_params("--debug", "claude")
        self.assertEqual(result, {"debug": True})
        
        result = self.parser.parse_params("--verbose", "claude")
        self.assertEqual(result, {"verbose": True})
        
        result = self.parser.parse_params("--yolo", "gemini")
        self.assertEqual(result, {"yolo": True})
    
    def test_parse_single_value_param(self):
        """测试单个带值参数"""
        result = self.parser.parse_params("--model claude-opus-4", "claude")
        self.assertEqual(result, {"model": "claude-opus-4"})
        
        result = self.parser.parse_params("--permission-mode plan", "claude")
        self.assertEqual(result, {"permission-mode": "plan"})
    
    def test_parse_multiple_params(self):
        """测试多个参数组合"""
        result = self.parser.parse_params(
            "--permission-mode plan --debug --model claude-opus-4", "claude"
        )
        expected = {
            "permission-mode": "plan",
            "debug": True,
            "model": "claude-opus-4"
        }
        self.assertEqual(result, expected)
    
    def test_parse_params_with_quotes(self):
        """测试包含引号的参数值"""
        result = self.parser.parse_params(
            '--append-system-prompt "This is a test prompt"', "claude"
        )
        expected = {"append-system-prompt": "This is a test prompt"}
        self.assertEqual(result, expected)
    
    def test_param_value_mapping(self):
        """测试参数值映射"""
        # 测试output-format的值映射
        result = self.parser.parse_params("--output-format markdown", "claude")
        self.assertEqual(result, {"output-format": "text"})
        
        result = self.parser.parse_params("--output-format md", "claude")
        self.assertEqual(result, {"output-format": "text"})
        
        # 测试permission-mode的值映射
        result = self.parser.parse_params("--permission-mode accept", "claude")
        self.assertEqual(result, {"permission-mode": "acceptEdits"})
    
    def test_param_aliases(self):
        """测试参数别名"""
        result = self.parser.parse_params("--allowed-tools Read,Write", "claude")
        self.assertEqual(result, {"allowedTools": "Read,Write"})
        
        result = self.parser.parse_params("--all_files", "gemini")
        self.assertEqual(result, {"all-files": True})
    
    def test_unsupported_params(self):
        """测试不支持的参数（应该被忽略但发出警告）"""
        result = self.parser.parse_params("--unknown-param value", "claude")
        # 不支持的参数应该被忽略
        self.assertEqual(result, {})
        
        result = self.parser.parse_params("--max-turns 5", "claude")
        # max-turns不被Claude CLI支持
        self.assertEqual(result, {})
    
    def test_validate_params_success(self):
        """测试参数验证成功"""
        params = {
            "permission-mode": "plan",
            "debug": True,
            "model": "claude-opus-4"
        }
        is_valid, error = self.parser.validate_params(params, "claude")
        self.assertTrue(is_valid)
        self.assertEqual(error, "")
    
    def test_validate_params_invalid_value(self):
        """测试参数验证失败 - 无效值"""
        params = {
            "permission-mode": "invalid_mode",
            "output-format": "invalid_format"
        }
        is_valid, error = self.parser.validate_params(params, "claude")
        self.assertFalse(is_valid)
        self.assertIn("Invalid value", error)
    
    def test_validate_params_unsupported(self):
        """测试参数验证失败 - 不支持的参数"""
        params = {
            "unsupported-param": "value"
        }
        is_valid, error = self.parser.validate_params(params, "claude")
        self.assertFalse(is_valid)
        self.assertIn("Unsupported parameter", error)
    
    def test_build_command_args_empty(self):
        """测试构建空命令参数"""
        result = self.parser.build_command_args({})
        self.assertEqual(result, "")
    
    def test_build_command_args_flags(self):
        """测试构建布尔标志参数"""
        params = {"debug": True, "verbose": True}
        result = self.parser.build_command_args(params)
        # 顺序可能不同，所以分别检查
        self.assertIn("--debug", result)
        self.assertIn("--verbose", result)
    
    def test_build_command_args_values(self):
        """测试构建带值参数"""
        params = {"model": "claude-opus-4", "permission-mode": "plan"}
        result = self.parser.build_command_args(params)
        self.assertIn("--model claude-opus-4", result)
        self.assertIn("--permission-mode plan", result)
    
    def test_build_command_args_quoted_values(self):
        """测试构建包含空格的参数值（需要引号）"""
        params = {"append-system-prompt": "This is a test prompt"}
        result = self.parser.build_command_args(params)
        self.assertIn('--append-system-prompt "This is a test prompt"', result)
    
    def test_build_command_args_mixed(self):
        """测试构建混合类型参数"""
        params = {
            "debug": True,
            "model": "claude-opus-4",
            "permission-mode": "plan",
            "append-system-prompt": "Test prompt with spaces"
        }
        result = self.parser.build_command_args(params)
        
        self.assertIn("--debug", result)
        self.assertIn("--model claude-opus-4", result)
        self.assertIn("--permission-mode plan", result)
        self.assertIn('--append-system-prompt "Test prompt with spaces"', result)
    
    def test_tokenize_params(self):
        """测试参数字符串分词"""
        test_cases = [
            ('--debug --model test', ['--debug', '--model', 'test']),
            ('--prompt "hello world"', ['--prompt', 'hello world']),
            ('--model "claude-opus-4" --debug', ['--model', 'claude-opus-4', '--debug'])
        ]
        
        for input_str, expected in test_cases:
            result = self.parser._tokenize_params(input_str)
            self.assertEqual(result, expected, f"Failed for input: {input_str}")
    
    def test_find_closest_value(self):
        """测试寻找最相近的有效值"""
        valid_values = ['acceptEdits', 'bypassPermissions', 'default', 'plan']
        
        result = self.parser._find_closest_value('accept', valid_values)
        self.assertEqual(result, 'acceptEdits')
        
        result = self.parser._find_closest_value('bypass', valid_values)
        self.assertEqual(result, 'bypassPermissions')
        
        result = self.parser._find_closest_value('xyz', valid_values)
        self.assertIsNone(result)  # 没有相似的值
    
    def test_claude_specific_params(self):
        """测试Claude特定参数"""
        claude_params = "--permission-mode plan --allowedTools Read,Write --print"
        result = self.parser.parse_params(claude_params, "claude")
        
        expected = {
            "permission-mode": "plan",
            "allowedTools": "Read,Write",
            "print": True
        }
        self.assertEqual(result, expected)
    
    def test_gemini_specific_params(self):
        """测试Gemini特定参数"""
        gemini_params = "--yolo --all-files --approval-mode auto_edit"
        result = self.parser.parse_params(gemini_params, "gemini")
        
        expected = {
            "yolo": True,
            "all-files": True,
            "approval-mode": "auto_edit"
        }
        self.assertEqual(result, expected)
    
    def test_cross_cli_validation(self):
        """测试跨CLI参数验证"""
        # Claude参数不应该在Gemini中有效（除了通用的debug）
        params = {"permission-mode": "plan", "allowedTools": "Read"}
        is_valid, _ = self.parser.validate_params(params, "gemini")
        self.assertFalse(is_valid)
        
        # Gemini参数不应该在Claude中有效
        params = {"yolo": True, "all-files": True}
        is_valid, _ = self.parser.validate_params(params, "claude")
        self.assertFalse(is_valid)


if __name__ == '__main__':
    unittest.main()