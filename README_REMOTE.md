# Claude Flow MCP Server - 远程仓库部署指南

一个功能强大的 Claude MCP (Model Context Protocol) 服务器实现，提供智能化代码分析、工作流自动化和多模型集成能力。

## 🌟 项目概述

Claude Flow MCP Server 是一个基于 Python 的 MCP 服务器实现，专为 Claude 桌面应用设计。它提供了丰富的工具集和工作流引擎，支持代码分析、文件管理、任务自动化等功能。

### 核心特性

- 🔧 **完整的 MCP 服务器实现** - 符合 MCP 协议标准
- 🤖 **多模型工作流引擎** - 支持 Claude 和 Gemini 模型协作
- 📊 **智能代码分析** - 支持多种编程语言和项目结构
- 🛡️ **安全加固设计** - 完善的输入验证和资源限制
- 📝 **丰富的文档系统** - 自动生成和管理项目文档
- ⚙️ **灵活的配置管理** - 支持多种配置方式和场景

## 🚀 快速开始

### 1. 环境准备

**系统要求：**
- Python 3.8+
- Windows 10+ 或 Linux/macOS
- Claude Desktop App（用于 MCP 集成）

**依赖检查：**
```bash
# 检查 Python 版本
python --version

# 检查必要的包
pip list | grep -E "json|subprocess|logging"
```

### 2. 项目下载

```bash
# 克隆仓库
git clone https://github.com/your-username/claude-flow-mcp.git
cd claude-flow-mcp

# 或直接下载 ZIP 文件并解压
```

### 3. 安装依赖

```bash
# 安装 Python 依赖（如有 requirements.txt）
pip install -r requirements.txt

# 基本依赖通常已包含在 Python 标准库中
```

## 📡 MCP 服务器配置

### 配置 Claude Desktop

MCP 服务器需要在 Claude Desktop 中进行配置才能使用。

#### Windows 配置

1. **找到配置文件位置：**
   ```
   %APPDATA%\Claude\claude_desktop_config.json
   ```

2. **编辑配置文件：**
   ```json
   {
     "mcpServers": {
       "claude-flow": {
         "command": "python",
         "args": [
           "D:/path/to/your/claude-flow-mcp/mcp_server.py"
         ],
         "env": {
           "PATH": "D:/path/to/your/claude-flow-mcp"
         }
       }
     }
   }
   ```

#### macOS/Linux 配置

1. **找到配置文件位置：**
   ```bash
   # macOS
   ~/Library/Application Support/Claude/claude_desktop_config.json
   
   # Linux
   ~/.config/Claude/claude_desktop_config.json
   ```

2. **编辑配置文件：**
   ```json
   {
     "mcpServers": {
       "claude-flow": {
         "command": "python3",
         "args": [
           "/path/to/your/claude-flow-mcp/mcp_server.py"
         ],
         "env": {
           "PATH": "/path/to/your/claude-flow-mcp"
         }
       }
     }
   }
   ```

### 启动脚本配置

项目提供了便捷的启动脚本：

**Windows (start_mcp.bat):**
```batch
@echo off
cd /d "D:\path\to\your\claude-flow-mcp"
python mcp_server.py
pause
```

**Unix/Linux (start_mcp.sh):**
```bash
#!/bin/bash
cd "/path/to/your/claude-flow-mcp"
python3 mcp_server.py
```

记得给脚本添加执行权限：
```bash
chmod +x start_mcp.sh
```

## 🔧 MCP 服务器功能

### 可用工具

MCP 服务器提供以下工具：

#### 1. **代码分析工具 (analyze_structure)**
分析项目结构和代码统计信息
```json
{
  "name": "analyze_structure", 
  "arguments": {
    "path": "./src"
  }
}
```

#### 2. **文档打包工具 (pack_claude_md)**
收集和整理 Claude.md 文档
```json
{
  "name": "pack_claude_md",
  "arguments": {}
}
```

#### 3. **文件打包工具 (pack_files)**
打包指定目录的文件内容
```json
{
  "name": "pack_files",
  "arguments": {
    "path": "./config"
  }
}
```

#### 4. **工作流执行工具 (execute_workflow)**
执行预定义的工作流场景
```json
{
  "name": "execute_workflow",
  "arguments": {
    "scenario": "code_review",
    "path": "./src"
  }
}
```

#### 5. **CLI执行工具 (execute_cli)**
执行外部CLI命令
```json
{
  "name": "execute_cli",
  "arguments": {
    "executor": "claude",
    "content": "Review this code",
    "params": "--permission-mode plan"
  }
}
```

### 预定义工作流场景

#### 代码审查 (code_review)
全面的代码质量审查
```bash
# 在 Claude 中使用
使用 execute_workflow 工具，scenario 设为 "code_review"，path 设为要审查的代码路径
```

#### 安全审计 (security_audit)
专注于安全漏洞检测
```bash
# 检查整个项目的安全性
scenario: "security_audit"
path: "."
```

#### 性能分析 (performance_analysis)
代码性能评估和优化建议
```bash
# 分析性能瓶颈
scenario: "performance_analysis"  
path: "./src"
```

### 配置文件说明

#### mcp_config.json
MCP 服务器的主要配置文件：
```json
{
  "server": {
    "name": "claude-flow",
    "version": "2.1.0"
  },
  "tools": {
    "max_file_size": 10485760,
    "max_directory_depth": 20,
    "timeout": 300
  },
  "security": {
    "enable_input_validation": true,
    "enable_resource_limits": true,
    "log_security_events": true
  }
}
```

#### scenarios.json
预定义工作流场景配置：
```json
{
  "code_review": {
    "description": "全面代码审查",
    "steps": {
      "analysis": "analyze:[input_path]",
      "review": {
        "executor": "claude",
        "content": "Please review: [analysis]",
        "params": "--permission-mode plan"
      }
    }
  }
}
```

## 🛠️ 本地开发和测试

### 独立测试 MCP 服务器

```bash
# 直接运行 MCP 服务器（用于调试）
python mcp_server.py

# 使用测试客户端
python test_mcp_client.py

# 初始化和演示
python test_init_mcp.py
```

### 功能测试

```bash
# 测试代码分析功能
python claude_toolkit.py analyze ./src

# 测试文档打包
python claude_toolkit.py pack_claude_md

# 测试工作流执行
python claude_flow.py --scenario code_review --path ./src
```

### 调试模式

```bash
# 启用详细调试日志
python mcp_server.py --debug

# 查看 MCP 通信日志
python mcp_server.py --log-level DEBUG
```

## 🔍 故障排除

### 常见问题和解决方案

#### 1. **MCP 服务器无法连接**
```bash
# 检查配置文件路径是否正确
# 检查 Python 路径是否正确
# 查看 Claude Desktop 的控制台日志
```

**解决方案：**
- 确认 `claude_desktop_config.json` 中的路径使用绝对路径
- 确认 Python 可执行文件路径正确
- 重启 Claude Desktop 应用

#### 2. **工具执行失败**
```bash
# 检查文件权限
ls -la mcp_server.py

# 检查 Python 环境
python --version
python -c "import json, subprocess, logging"
```

**解决方案：**
- 确保脚本有执行权限
- 检查 Python 环境和依赖
- 查看错误日志详情

#### 3. **工作流场景找不到**
```bash
# 检查 scenarios.json 文件
cat scenarios.json

# 验证场景名称
python claude_flow.py --list
```

**解决方案：**
- 确认 `scenarios.json` 文件存在且格式正确
- 检查场景名称拼写
- 验证工作目录正确

#### 4. **文件访问权限错误**
```bash
# 检查目标目录权限
ls -la /path/to/target

# 测试文件读取
python -c "open('/path/to/file').read()"
```

**解决方案：**
- 调整文件/目录权限
- 使用具有适当权限的用户运行
- 检查防病毒软件是否阻止访问

### 日志分析

#### 启用详细日志
```json
// 在 mcp_config.json 中
{
  "logging": {
    "level": "DEBUG",
    "file": "mcp_server.log",
    "console": true
  }
}
```

#### 查看日志
```bash
# 实时监控日志
tail -f mcp_server.log

# 搜索特定错误
grep -i "error" mcp_server.log
```

## 🔒 安全配置

### 安全特性

1. **输入验证** - 所有用户输入都经过严格验证
2. **资源限制** - 防止资源耗尽攻击
3. **文件访问控制** - 限制文件系统访问范围
4. **命令执行安全** - 防止命令注入攻击

### 安全配置建议

```json
{
  "security": {
    "max_file_size": 10485760,
    "max_files_per_request": 1000,
    "max_directory_depth": 10,
    "allowed_extensions": [".py", ".js", ".json", ".md", ".txt"],
    "blocked_paths": ["/etc", "/usr", "/System"]
  }
}
```

## 📈 性能优化

### 建议的系统配置

```json
{
  "performance": {
    "max_concurrent_requests": 5,
    "cache_enabled": true,
    "cache_size": 100,
    "timeout_seconds": 300
  }
}
```

### 大型项目处理

对于大型项目，建议：
- 使用文件过滤减少处理量
- 分批处理大量文件
- 启用缓存机制
- 调整超时设置

## 🤝 贡献指南

### 开发环境设置

```bash
# 克隆项目
git clone https://github.com/your-username/claude-flow-mcp.git
cd claude-flow-mcp

# 创建开发分支
git checkout -b feature/your-feature

# 安装开发依赖
pip install -r requirements-dev.txt
```

### 代码提交规范

```bash
# 提交格式
git commit -m "feat: add new MCP tool"
git commit -m "fix: resolve path resolution issue"
git commit -m "docs: update MCP configuration guide"
```

### 测试要求

```bash
# 运行所有测试
python -m pytest tests/

# 运行特定测试
python test_mcp_client.py
python test_output_formatting.py
```

## 📚 扩展文档

- [架构设计文档](ARCHITECTURE_COMPARISON.md)
- [安全修复文档](SECURITY_FIXES.md)
- [MCP 协议概述](MCP_OVERVIEW.md)
- [使用示例集合](EXAMPLES.md)
- [测试报告](TEST_REPORT.md)

## 📄 许可证

本项目基于 MIT 许可证开源。详见 [LICENSE](LICENSE) 文件。

## 🔗 相关链接

- [Claude Desktop](https://claude.ai/desktop)
- [MCP 协议文档](https://modelcontextprotocol.io/)
- [Python MCP SDK](https://github.com/modelcontextprotocol/python-sdk)

## 📞 支持和反馈

- **问题报告**: [GitHub Issues](https://github.com/your-username/claude-flow-mcp/issues)
- **功能建议**: [GitHub Discussions](https://github.com/your-username/claude-flow-mcp/discussions)
- **安全问题**: security@your-domain.com

---

**🎯 让 Claude 更强大，让工作流更智能！**