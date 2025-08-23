#!/usr/bin/env python3
"""
Output Formatter for Claude Flow v2
Provides emoji-free output formatting with debug mode support
"""

import re
from typing import Any, Dict, Optional
from enum import Enum


class OutputLevel(Enum):
    """Output verbosity levels"""
    ERROR = "ERROR"
    INFO = "INFO"  
    DEBUG = "DEBUG"


class OutputFormatter:
    """Centralized output formatter for clean, emoji-free outputs"""
    
    # Comprehensive emoji pattern - covers most common emojis used in the codebase
    EMOJI_PATTERN = re.compile(
        r'[\U0001F600-\U0001F64F'  # emoticons
        r'\U0001F300-\U0001F5FF'   # symbols & pictographs
        r'\U0001F680-\U0001F6FF'   # transport & map symbols
        r'\U0001F1E0-\U0001F1FF'   # flags (iOS)
        r'\U00002600-\U000026FF'   # miscellaneous symbols
        r'\U00002700-\U000027BF'   # dingbats
        r'\U0001F900-\U0001F9FF'   # supplemental symbols
        r'✅✓❌✗🚀🌟💡⚠️📁📄📊🔍🛠️💻🔧🎯📚🔒⚡🎉🔥📝🚫]+'  # specific emojis
    )
    
    def __init__(self, debug: bool = False):
        """Initialize formatter with debug mode setting"""
        self.debug = debug
        self.level = OutputLevel.DEBUG if debug else OutputLevel.INFO
    
    def clean_text(self, text: str) -> str:
        """Remove all emojis from text"""
        if not isinstance(text, str):
            return str(text)
        
        # Remove emojis
        cleaned = self.EMOJI_PATTERN.sub('', text)
        
        # Clean up extra spaces that might be left after emoji removal
        cleaned = re.sub(r'\s+', ' ', cleaned)
        cleaned = cleaned.strip()
        
        return cleaned
    
    def format_message(self, message: str, level: OutputLevel = OutputLevel.INFO) -> str:
        """Format a single message based on debug mode and level"""
        if not self.debug and level == OutputLevel.DEBUG:
            return ""  # Skip debug messages when not in debug mode
        
        # Clean emojis
        cleaned_message = self.clean_text(message)
        
        if not self.debug:
            # In non-debug mode, make output more concise
            # Remove verbose prefixes and markers
            cleaned_message = re.sub(r'^(✓|✗|\[.*?\]|\d+\.)\s*', '', cleaned_message)
            cleaned_message = re.sub(r'^\s*-\s*', '', cleaned_message)
        
        return cleaned_message
    
    def format_dict(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Recursively clean emojis from dictionary values"""
        if not isinstance(data, dict):
            return data
        
        cleaned = {}
        for key, value in data.items():
            if isinstance(value, str):
                cleaned[key] = self.clean_text(value)
            elif isinstance(value, dict):
                cleaned[key] = self.format_dict(value)
            elif isinstance(value, list):
                cleaned[key] = self.format_list(value)
            else:
                cleaned[key] = value
        
        return cleaned
    
    def format_list(self, data: list) -> list:
        """Recursively clean emojis from list items"""
        if not isinstance(data, list):
            return data
        
        cleaned = []
        for item in data:
            if isinstance(item, str):
                cleaned.append(self.clean_text(item))
            elif isinstance(item, dict):
                cleaned.append(self.format_dict(item))
            elif isinstance(item, list):
                cleaned.append(self.format_list(item))
            else:
                cleaned.append(item)
        
        return cleaned
    
    def format_result(self, result: Dict[str, Any], include_metadata: bool = None) -> Dict[str, Any]:
        """Format execution result based on debug mode"""
        if include_metadata is None:
            include_metadata = self.debug
        
        # Clean all text content
        formatted_result = self.format_dict(result)
        
        if not include_metadata and 'success' in formatted_result:
            # In non-debug mode, return minimal result
            minimal_result = {
                'success': formatted_result.get('success', False)
            }
            
            # Include essential data
            if 'error' in formatted_result:
                minimal_result['error'] = formatted_result['error']
            
            # Include main result/output if available
            for key in ['result', 'summary', 'execution_result', 'scenarios', 'tools']:
                if key in formatted_result:
                    minimal_result[key] = formatted_result[key]
                    break  # Only include the first main result found
            
            return minimal_result
        
        return formatted_result
    
    def should_show_output(self, level: OutputLevel) -> bool:
        """Determine if output should be shown based on current level"""
        if self.level == OutputLevel.DEBUG:
            return True
        elif self.level == OutputLevel.INFO:
            return level in [OutputLevel.INFO, OutputLevel.ERROR]
        else:  # ERROR level
            return level == OutputLevel.ERROR
    
    @staticmethod
    def create_formatter(debug: bool = False) -> 'OutputFormatter':
        """Factory method to create formatter instance"""
        return OutputFormatter(debug=debug)


# Convenience functions for global usage
def clean_emojis(text: str) -> str:
    """Quick function to clean emojis from text"""
    formatter = OutputFormatter()
    return formatter.clean_text(text)


def format_output(data: Any, debug: bool = False) -> Any:
    """Quick function to format output data"""
    formatter = OutputFormatter(debug=debug)
    
    if isinstance(data, dict):
        return formatter.format_dict(data)
    elif isinstance(data, list):
        return formatter.format_list(data)
    elif isinstance(data, str):
        return formatter.clean_text(data)
    else:
        return data