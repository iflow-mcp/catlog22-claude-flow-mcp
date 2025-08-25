# Claude Flow v2.2.0 - MCP集成的多模型AI工作流系统

一个安全加固的智能化代码分析和工作流自动化工具，支持MCP服务集成、预定义场景执行、自定义工作流构建、变量上下文传递和 CLI 工具集成。

## 🚀 版本 2.2.0 新特性 - MCP 集成版

### 🔌 MCP 服务集成
- **🌐 MCP 协议支持** - 完整支持 Model Context Protocol，可作为 Claude Code 服务
- **🛠️ 工作流即服务** - 通过 MCP 接口提供代码分析和工作流执行功能
- **📊 结果标准化** - 统一的输出格式，便于 Claude Code 集成使用
- **⚡ 高性能服务** - 优化的服务架构，支持并发请求处理

### 🧪 完整测试框架
- **✅ 核心测试覆盖率 99.3%** - 139/140 测试通过，全面验证核心功能
- **🔧 修复关键问题** - 解决 CLIStep、ScriptStep、ConditionalStep 测试问题
- **🚀 集成测试** - 新增集成测试、压力测试和性能基线测试
- **📈 持续验证** - 自动化测试流程确保代码质量

## 🚀 版本 2.1.0 特性 - 安全增强版

### 🔒 关键安全修复
- **🛡️ 命令注入防护** - 完全修复CLI参数注入漏洞，移除 `shell=True` 风险
- **📊 资源限制保护** - 实施严格的文件大小、目录深度和文件数量限制
- **🔍 输入验证增强** - 全面的参数白名单和危险字符过滤
- **📋 安全日志系统** - 详细的安全事件记录和监控

### ✅ 测试与验证
- **🧪 19个安全测试** - 100%通过率，全面验证安全修复
- **📈 综合覆盖** - 命令注入、资源限制、错误处理全面测试
- **🔬 集成验证** - 端到端安全性验证

### 📚 文档与支持  
- **📖 安全文档** - 详细的安全修复文档和最佳实践指南
- **🔧 诊断工具** - CLI工具可用性检查和故障排除
- **📝 完整记录** - 安全修复过程和测试结果完整记录

### 🛡️ 原有功能增强
- **🔍 增强错误处理系统** - 支持错误分级、自动停止执行、重试机制
- **📊 全面调试日志** - 详细的执行过程日志，支持文件输出
- **🔒 文件验证机制** - 执行前检查文件存在性，防止无效操作  
- **🔄 智能重试系统** - 可配置的重试策略和指数退避
- **⚙️ 灵活错误配置** - 三种错误处理模式：停止/继续/交互式

## 🌟 特性

### 核心功能
- **智能代码分析**: 支持 .gitignore 过滤，分析代码结构和统计信息
- **文档自动打包**: 自动收集 Claude.md 文件和项目文档
- **工作流自动化**: 支持多步骤工作流，自动处理变量传递
- **CLI 工具集成**: 无缝集成 Claude 和 Gemini CLI 工具
- **预定义场景**: 提供多种常用分析场景（代码审查、安全审计等）
- **自定义工作流**: 灵活的工作流配置和步骤组合
- **上下文管理**: 智能的变量替换和数据传递机制

### 新增强化功能 (v2.1.0)
- **🚨 错误处理与恢复**:
  - 分层错误处理 (Critical/High/Medium/Low)
  - 可配置的错误处理策略
  - 智能重试机制，支持指数退避
  - 详细错误上下文和堆栈跟踪

- **📊 调试与监控**:
  - 结构化日志系统，支持多个输出目标
  - 实时执行进度跟踪
  - 性能指标收集 (执行时间、成功率等)
  - 调试模式下的详细步骤信息

- **🔧 配置与定制**:
  - 灵活的配置文件支持
  - 命令行参数覆盖配置
  - 日志级别和输出控制
  - 错误处理模式选择

## 📦 安装

### 环境要求
- Python 3.7+
- Claude CLI (可选)
- Gemini CLI (可选)

### 安装步骤

1. **克隆项目仓库**

```bash
# 使用 git 克隆项目
git clone https://github.com/catlog22/Claude-flow-mcp.git

# 进入项目目录
cd Claude-flow-mcp

# 检查 Python 版本 (需要 3.7+)
python --version
```

2. **安装依赖（如果需要）**

```bash
# 安装测试依赖 (可选)
pip install -r requirements-test.txt

# 或安装运行时依赖 (可选)
pip install -r requirements.txt
```

3. **验证安装**

```bash
# 测试工具包功能
python claude_toolkit.py analyze .

# 查看可用场景
python claude_flow.py --list

# 测试MCP服务
python mcp_server.py --test
```

4. **配置 Claude CLI 和 Gemini CLI（根据需要）**
   - 安装并配置 Claude CLI
   - 安装并配置 Gemini CLI

## 🔌 MCP 服务安装配置

Claude Flow v2 支持作为 MCP (Model Context Protocol) 服务运行，可集成到 Claude Code 中使用。

### MCP 服务配置

1. **获取项目完整路径**

```bash
# 在项目目录中获取完整路径
cd Claude-flow-mcp
pwd  # Linux/Mac
cd   # Windows
```

2. **添加 MCP 服务配置到 Claude Code**

找到并编辑 Claude Code 的配置文件 `claude_desktop_config.json`：

**配置文件位置:**
- **Windows**: `%APPDATA%\Claude\claude_desktop_config.json`
- **macOS**: `~/Library/Application Support/Claude/claude_desktop_config.json` 
- **Linux**: `~/.config/Claude/claude_desktop_config.json`

在配置文件中添加（根据你的实际路径修改）：

**Windows 示例:**
```json
{
  "mcpServers": {
    "claude-flow": {
      "command": "python",
      "args": ["C:\\Users\\YourName\\Claude-flow-mcp\\mcp_server.py"],
      "env": {
        "PYTHONPATH": "C:\\Users\\YourName\\Claude-flow-mcp"
      }
    }
  }
}
```

**Linux/Mac 示例:**
```json
{
  "mcpServers": {
    "claude-flow": {
      "command": "python",
      "args": ["/home/yourname/Claude-flow-mcp/mcp_server.py"],
      "env": {
        "PYTHONPATH": "/home/yourname/Claude-flow-mcp"
      }
    }
  }
}
```

> **重要**: 将 `/path/to/Claude-flow-mcp` 替换为你实际克隆项目的完整路径

3. **启动 MCP 服务**

```bash
# 进入项目目录
cd Claude-flow-mcp

# 直接运行 MCP 服务器
python mcp_server.py

# 或使用批处理脚本 (Windows)
start_mcp.bat

# 或使用 Shell 脚本 (Linux/Mac)
./start_mcp.sh
```

4. **验证 MCP 服务状态**

```bash
# 测试 MCP 连接
python test_mcp_client.py

# 检查服务可用性
python start_mcp_server.py --test
```

### MCP 功能特性

- **🚀 工作流执行**: 通过 `execute_workflow` 方法执行预定义场景
- **🔍 代码分析**: 通过 `analyze_code` 方法分析项目结构
- **📦 文件打包**: 通过 `pack_files` 方法打包项目文件
- **🛠️ 场景管理**: 支持列出和选择不同分析场景
- **📊 结果格式化**: 自动格式化输出结果，便于 Claude Code 使用
- **🎯 智能路径处理**: 自动解析相对路径和绝对路径
- **⚡ 高性能处理**: 支持大型项目的高效分析
- **🔄 实时状态反馈**: 详细的执行进度和结果信息

## 🎯 MCP 使用指南

### 基本MCP方法调用

在 Claude Code 中，MCP服务提供以下主要方法：

#### 1. 执行工作流 (`execute_workflow`)

```python
# 基本代码审查
execute_workflow("code_review", path="./src")

# 安全审计，启用调试模式
execute_workflow("security_audit", path=".", debug=True)

# 性能分析，指定输出格式
execute_workflow("performance_analysis", path="./src", output_format="markdown")

# 综合分析，设置错误处理模式
execute_workflow("comprehensive_analysis", path=".", error_mode="continue_on_error")
```

#### 2. 代码结构分析 (`analyze_code`)

```python
# 分析项目整体结构
analyze_code("./", analysis_type="structure")

# 分析特定目录的文件统计
analyze_code("./src", analysis_type="files")

# 深度分析包含子目录
analyze_code("./project", analysis_type="deep", include_subdirs=True)
```

#### 3. 文件打包 (`pack_files`)

```python
# 打包Python文件
pack_files("./src", file_types=["*.py"])

# 打包多种文件类型
pack_files("./", file_types=["*.py", "*.js", "*.md"])

# 打包指定目录，排除某些文件
pack_files("./src", exclude_patterns=["__pycache__", "*.pyc"])
```

### 高级使用技巧

#### 场景链式执行

```python
# 先分析结构，再执行代码审查
structure = analyze_code("./src", analysis_type="structure")
review = execute_workflow("code_review", path="./src", context=structure)
```

#### 自定义参数传递

```python
# 使用自定义配置执行工作流
execute_workflow("code_review", 
    path="./src",
    custom_params={
        "focus_areas": ["security", "performance"],
        "severity_threshold": "medium",
        "output_detail": "verbose"
    }
)
```

#### 批量处理

```python
# 批量分析多个目录
directories = ["./src", "./tests", "./docs"]
results = []
for dir_path in directories:
    result = analyze_code(dir_path, analysis_type="structure")
    results.append(result)
```

## 💬 Claude Code 提示词交互指南

### 基础交互模式

在 Claude Code 中，你可以通过自然语言提示词来调用 MCP 服务：

#### 直接方法调用
```
# 简单调用
执行代码审查: execute_workflow("code_review", path="./src")

# 带参数调用  
分析项目结构: analyze_code("./", analysis_type="structure")

# 复杂参数调用
打包文件: pack_files("./src", file_types=["*.py", "*.js"], exclude_patterns=["test_*"])
```

#### 自然语言描述
```
请帮我分析这个Python项目的代码质量，重点关注安全问题和性能优化建议。

请对我的项目进行全面的代码审查，包括架构分析、安全检查和最佳实践评估。

帮我打包项目中的所有源代码文件，排除测试文件和缓存文件。
```

### 高级交互技巧

#### 1. 组合任务请求
```
请先分析我的项目结构，然后基于分析结果执行代码审查，最后生成改进建议报告。

步骤：
1. analyze_code("./", analysis_type="structure") 
2. execute_workflow("code_review", path="./src")
3. 基于前两步结果生成综合分析报告
```

#### 2. 指定输出格式
```
请执行安全审计并以Markdown格式输出详细报告：
execute_workflow("security_audit", path=".", output_format="markdown", detail_level="verbose")
```

#### 3. 自定义分析重点
```
请对我的Web应用进行代码审查，特别关注：
- SQL注入漏洞
- XSS攻击防护  
- 认证和授权机制
- API安全性

execute_workflow("security_audit", path="./", focus_areas=["sql_injection", "xss", "auth", "api_security"])
```

### 常用对话模板

#### 新项目评估模板
```
我有一个新的[项目类型]项目，请帮我进行全面评估：

1. 首先分析项目结构和代码组织
2. 执行代码质量检查
3. 进行安全审计
4. 检查测试覆盖率
5. 提供改进建议

项目路径: [你的项目路径]
```

#### 代码质量检查模板
```
请对我的项目进行深度代码质量分析：

分析重点:
- 代码风格和一致性
- 潜在的bug和问题
- 性能优化机会
- 架构设计合理性

execute_workflow("code_review", path="./src", analysis_depth="deep")
```

#### 安全审计模板
```
请对我的应用进行全面安全审计：

检查项目:
- 常见安全漏洞(OWASP Top 10)
- 依赖包安全问题
- 配置文件安全性
- 敏感信息泄露风险

execute_workflow("security_audit", path=".", security_level="comprehensive")
```

#### 性能分析模板
```
请分析我的应用性能并提供优化建议：

关注方面:
- 代码执行效率
- 数据结构使用
- 算法复杂度
- 资源使用情况

execute_workflow("performance_analysis", path="./src")
```

### 错误处理和调试

#### 调试模式交互
```
我的项目执行时遇到问题，请启用调试模式进行分析：
execute_workflow("code_review", path="./src", debug=True, log_level="DEBUG")
```

#### 错误容忍模式
```
请继续执行分析，即使遇到错误也不要停止：
execute_workflow("comprehensive_analysis", path="./", error_mode="continue_on_error")
```

### 结果解读和后续处理

#### 结果分析请求
```
请解读分析结果并提供具体的改进步骤：

[上次分析结果]

请基于这些结果：
1. 优先级排序问题
2. 提供具体修复方案
3. 给出实施时间估算
```

#### 持续改进循环
```
请建立持续代码质量改进流程：

1. 定期执行代码审查
2. 跟踪改进进度
3. 更新质量标准
4. 生成质量报告

制定一个适合我项目的质量管理计划。
```

### 实际应用场景

#### 场景1: 新项目初始评估
```python
# 步骤1: 分析项目结构
structure = analyze_code("./", analysis_type="structure")

# 步骤2: 执行综合分析
analysis = execute_workflow("comprehensive_analysis", path="./")

# 步骤3: 生成评估报告
```

#### 场景2: 代码质量检查
```python
# 步骤1: 执行代码审查
review = execute_workflow("code_review", path="./src")

# 步骤2: 安全审计
security = execute_workflow("security_audit", path="./")

# 步骤3: 测试覆盖率检查
coverage = execute_workflow("test_coverage", path="./")
```

#### 场景3: 项目文档生成
```python
# 步骤1: 打包相关文件
files = pack_files("./", file_types=["*.py", "*.md", "*.json"])

# 步骤2: 执行文档评估
docs = execute_workflow("documentation_review", path="./")

# 步骤3: 生成改进建议
```

### 配置文件说明

- `mcp_config.json` - MCP 服务运行配置
- `scenarios.json` - 预定义工作流场景定义
- `agent.json` - AI 代理提示词和参数配置

## 🚀 快速开始

### 基本用法

```bash
# 查看所有可用场景
python claude_flow_v2.py --list

# 执行代码审查场景
python claude_flow_v2.py --scenario code_review --path ./src

# 执行安全审计（启用调试模式）
python claude_flow_v2.py --scenario security_audit --path . --debug

# 使用错误继续模式执行
python claude_flow_v2.py --scenario comprehensive_analysis --error-mode continue_on_error

# 保存详细日志到文件
python claude_flow_v2.py --scenario code_review --path ./src --debug --log-file analysis.log
```

### 新版本调试和错误处理

```bash
# 基本调试模式 - 显示详细执行过程
python claude_flow_v2.py --scenario code_review --path ./src --debug

# 错误处理模式
# 1. 停止模式 (默认) - 遇到关键错误立即停止
python claude_flow_v2.py --scenario analysis --error-mode stop_on_error

# 2. 继续模式 - 记录错误但继续执行
python claude_flow_v2.py --scenario analysis --error-mode continue_on_error

# 3. 交互模式 - 遇到错误时询问用户
python claude_flow_v2.py --scenario analysis --error-mode interactive

# 日志配置
# 保存详细日志到文件
python claude_flow_v2.py --scenario security_audit --debug --log-file security_analysis.log

# 设置日志级别
python claude_flow_v2.py --scenario code_review --log-level DEBUG --log-file debug.log
```

### 自定义工作流

```bash
# 简单的工具包调用序列
python claude_flow_v2.py \
  --exec "files:analyze:src/" \
  --exec "docs:pack_claude_md" \
  --exec "config:pack:./config"

# 混合工具包和CLI调用
python claude_flow_v2.py \
  --exec "structure:analyze:." \
  --cli "review:claude:Review this structure [structure]:--permission-mode plan"

# 复杂的多步工作流（启用错误继续模式）
python claude_flow_v2.py \
  --exec "src_files:analyze:src/" \
  --exec "test_files:analyze:tests/" \
  --cli "coverage:gemini:Analyze test coverage - source: [src_files] tests: [test_files]:-y" \
  --cli "report:claude:Generate final report based on [coverage.stdout]:--output-format markdown" \
  --error-mode continue_on_error --debug
```

## 📋 预定义场景

### code_review - 代码审查
全面的代码质量审查，包括架构分析、安全检查和最佳实践评估。

```bash
python claude_flow_v2.py --scenario code_review --path ./src
```

### security_audit - 安全审计
专注于安全漏洞检测、配置文件审查和敏感信息扫描。

```bash
python claude_flow_v2.py --scenario security_audit --path . --debug
```

### performance_analysis - 性能分析
代码性能评估、瓶颈识别和优化建议。

```bash
python claude_flow.py --scenario performance_analysis --path ./src
```

### test_coverage - 测试覆盖率
测试覆盖率分析和缺失测试识别。

```bash
python claude_flow.py --scenario test_coverage --path .
```

### documentation_review - 文档评估
项目文档完整性和质量评估。

```bash
python claude_flow.py --scenario documentation_review --path .
```

### dependency_analysis - 依赖分析
项目依赖包分析、安全检查和更新建议。

```bash
python claude_flow.py --scenario dependency_analysis --path .
```

### comprehensive_analysis - 综合分析
全面的项目分析，包含多个维度的评估。

```bash
python claude_flow.py --scenario comprehensive_analysis --path .
```

## 🤖 Agent 变量系统

系统支持通过 `[agent:name]` 或 `[agent:name.field]` 格式引用预定义的 agent 配置。agent 定义存储在 `agent.json` 中，包含各种专业代理的提示词、参数和工具配置。

### Agent 引用格式
- `[agent:name]` - 获取完整的 agent 定义（JSON格式）
- `[agent:name.field]` - 获取 agent 的特定字段值
- 支持嵌套字段访问，如 `[agent:name.tools]`、`[agent:name.focus]`

### 可用 Agent 类型

#### 开发类 Agent
- `code-developer` - 代码开发代理，支持TDD和最佳实践
- `code-review` - 代码审查代理，质量和安全检查
- `planning` - 规划代理，任务分解和架构设计
- `boomerang` - 全流程协调代理，自适应复杂度管理

#### 分析类 Agent  
- `general` - 通用分析代理，研究和综合分析
- `security-audit` - 安全审计专家，漏洞和合规检查
- `performance-optimizer` - 性能优化专家，瓶颈分析
- `test-coverage` - 测试覆盖率专家，测试策略

#### 专业类 Agent
- `ui-designer` - UI设计专家，界面和用户体验
- `documentation` - 文档生成专家，技术文档
- `refactoring` - 代码重构专家，技术债务管理

#### 配置类 Agent
- `statusline-setup` - Claude Code状态栏配置
- `output-style` - Claude Code输出样式配置

### Agent 使用示例

#### 在命令行中使用
```bash
# 使用agent的提示词
python claude_flow.py \
  --exec "analysis:analyze:." \
  --cli "review:claude:[agent:code-review.prompt] for [analysis.summary]:[agent:code-review.params]"

# 获取agent的工具配置
python claude_flow.py \
  --exec "tools:[agent:code-developer.tools]" \
  --exec "focus:[agent:security-audit.focus]"
```

#### 在场景配置中使用
```json
{
  "smart_review": {
    "scan": "analyze:.",
    "review": {
      "executor": "claude",
      "content": "[agent:code-review.prompt]\n\n项目分析: [scan]\n\n重点关注: [agent:code-review.focus]",
      "params": "[agent:code-review.params]"
    },
    "development": {
      "executor": "claude",
      "content": "[agent:code-developer.prompt]\n\n基于审查: [review.stdout]\n\n使用工具: [agent:code-developer.tools]",
      "params": "[agent:code-developer.params]"
    }
  }
}
```

#### Agent 字段访问
```bash
# 获取特定字段
[agent:code-review.type]          # → "task"
[agent:code-review.prompt]        # → "Review the following code..."  
[agent:code-review.tools]         # → ["Read", "Grep", "WebSearch"]
[agent:code-review.focus]         # → ["代码质量评估", "安全审计", ...]
[agent:security-audit.checklist] # → ["SQL注入", "XSS攻击", ...]
```

### 自定义 Agent 定义

可以编辑 `agent.json` 添加自定义 agent：

```json
{
  "my-custom-agent": {
    "type": "custom",
    "description": "我的自定义代理",
    "prompt": "Execute custom analysis with specific requirements",
    "tools": ["Read", "Write", "Bash"],
    "params": "--permission-mode plan",
    "focus": ["自定义分析", "特定需求"],
    "custom_field": "自定义值"
  }
}
```

然后在工作流中使用：
```bash
python claude_flow.py --exec "task:[agent:my-custom-agent.prompt]"
```

## 🔧 工具包方法

### analyze - 代码结构分析
```python
# 使用示例
result = toolkit.analyze_structure('./src')

# 返回格式
{
  'files': {'file_path': line_count, ...},
  'summary': {
    'total_files': int,
    'total_lines': int,
    'languages': {'.py': count, '.js': count}
  },
  'timestamp': 'YYYY-MM-DD HH:MM:SS'
}
```

### pack_claude_md - 打包 Claude.md 文件
```python
# 使用示例
result = toolkit.pack_claude_md()

# 返回格式
{
  'files': ['/path/to/claude.md', ...],
  'content': 'combined content...',
  'metadata': {
    'file_count': int,
    'total_size': int,
    'files_info': {...}
  }
}
```

### pack - 文件打包
```python
# 使用示例
result = toolkit.pack_files('./src')

# 返回格式
{
  'files': ['/path/to/file', ...],
  'content': {'file_path': 'file_content', ...},
  'metadata': {
    'file_count': int,
    'total_size': int,
    'languages': {'.py': count}
  }
}
```

## 🎛️ 变量系统

### 变量引用格式
- `[variable]` - 引用变量值
- `[variable.field]` - 引用嵌套字段
- `[variable.array.0]` - 引用数组元素

### 变量设置
```bash
# 通过命令行设置
python claude_flow.py --var "project_name=MyProject" --var "threshold=100"

# 在场景中自动设置
{
  "step1": "analyze:src/",      # 结果保存为 step1
  "step2": "pack:[step1]",      # 使用 step1 的结果
  "step3": {
    "executor": "claude",
    "content": "Review [step1.summary] and [step2.metadata]"
  }
}
```

### 内置变量
- `[input_path]` - 来自 --path 参数
- `[target_path]` - 来自 --target 参数

## 📝 场景配置格式

### 基本格式
```json
{
  "scenario_name": {
    "step1": "工具包方法调用",
    "step2": {
      "executor": "claude|gemini",
      "content": "执行内容，支持 [变量] 替换",
      "params": "CLI参数"
    },
    "step3": "另一个工具包调用或字符串处理"
  }
}
```

### 示例场景
```json
{
  "my_analysis": {
    "structure": "analyze:[input_path]",
    "docs": "pack_claude_md",
    "review": {
      "executor": "claude",
      "content": "分析项目结构: [structure.summary]，文档: [docs.metadata]",
      "params": "--permission-mode plan --output-format markdown"
    },
    "summary": {
      "executor": "gemini",
      "content": "生成总结报告: [review.stdout]",
      "params": "-y --debug"
    }
  }
}
```

## 🔍 调试和监控

### 调试模式
```bash
# 启用详细调试信息
python claude_flow.py --scenario code_review --path . --debug

# Dry run 模式（仅显示步骤，不执行）
python claude_flow.py --scenario security_audit --dry-run

# 静默模式
python claude_flow.py --scenario quick_scan --path . --quiet
```

### 导出执行结果
```bash
# 导出上下文到文件
python claude_flow.py --scenario comprehensive_analysis --export results.json
```

### 执行历史
系统会自动记录：
- 每个步骤的执行时间
- 成功/失败状态
- 错误信息和堆栈跟踪
- 上下文变量的变化

## 🛠️ 高级用法

### 条件执行和错误处理
```python
# 在 workflow_executor.py 中支持
# 执行失败时的用户选择（继续/中断）
# 变量不存在时的默认处理
# 命令超时和异常捕获
```

### 自定义工具包方法
```python
# 扩展 claude_toolkit.py
class ClaudeToolkit:
    def my_custom_method(self, param=None):
        # 自定义分析逻辑
        return {"result": "custom analysis"}
    
    def __init__(self):
        self.methods = {
            'analyze': self.analyze_structure,
            'pack_claude_md': self.pack_claude_md,
            'pack': self.pack_files,
            'custom': self.my_custom_method  # 添加自定义方法
        }
```

### 批量场景执行
```bash
# 可以通过脚本组合多个场景
python claude_flow.py --scenario quick_scan --path . --quiet
python claude_flow.py --scenario security_audit --path . --export security.json
python claude_flow.py --scenario performance_analysis --path . --export performance.json
```

## 📁 项目结构
```
claude_flow2/
├── claude_toolkit.py      # 核心工具包实现
├── workflow_executor.py   # 工作流执行引擎
├── claude_flow.py         # CLI 主入口
├── scenarios.json         # 预定义场景配置
├── Claude_cli.md          # Claude CLI 参考文档
├── gemini_cli.md          # Gemini CLI 参考文档
└── README.md             # 本文档
```

## 🔧 配置文件

### .gitignore 支持
系统会自动读取和应用 .gitignore 规则，包括：
- 当前目录和父目录的 .gitignore 文件
- 默认忽略模式（.git, node_modules, __pycache__ 等）
- 递归目录遍历时的过滤

### 默认忽略规则
```
*.pyc
__pycache__
.git
.svn
.hg
node_modules
.DS_Store
*.log
.env
```

## ⚠️ 注意事项

1. **文件大小限制**: pack_files 方法会跳过大于 1MB 的文件
2. **命令超时**: 系统命令默认超时时间为 5 分钟
3. **编码处理**: 自动处理 UTF-8 编码，忽略无法读取的文件
4. **权限问题**: 部分文件可能因权限问题无法读取
5. **CLI 工具依赖**: 使用 Claude 或 Gemini 功能需要相应 CLI 工具

## 🚫 故障排除

### 常见问题

**Q: 场景执行失败，提示 "场景不存在"**
A: 使用 `--list` 查看可用场景，确认场景名称正确

**Q: CLI 命令执行失败**
A: 确认 Claude/Gemini CLI 工具已正确安装并在 PATH 中

**Q: 文件读取权限错误**
A: 检查目标文件/目录的读取权限，或使用 `--debug` 查看详细错误

**Q: 变量替换不生效**
A: 确认变量名格式正确 `[variable_name]`，检查变量是否在前面的步骤中定义

**Q: 内存使用过高**
A: 大型项目建议使用 `quick_scan` 场景，或者分批处理文件

### 调试步骤

1. 使用 `--debug` 模式查看详细信息
2. 使用 `--dry-run` 验证配置正确性
3. 检查 Python 和 CLI 工具版本兼容性
4. 查看执行历史和错误堆栈

## 🔄 更新日志

### v2.2.0 - MCP集成版
- ✨ **MCP服务支持** - 完整的 Model Context Protocol 实现，可作为 Claude Code 服务
- ✨ **高质量测试** - 核心测试覆盖率 99.3%，修复关键功能问题
- ✨ **工作流优化** - 增强的错误处理和变量解析系统

### v2.1.0 - 安全增强版  
- 🛡️ **安全修复** - 修复CLI注入漏洞，添加资源限制保护
- 📊 **错误处理** - 分层错误系统，支持重试和交互模式
- 🔍 **调试优化** - 详细日志系统和性能监控

## 🤝 贡献

欢迎提交 Issue 和 Pull Request 来改进这个工具！请遵循以下原则：

1. **Bug 报告**: 请包含详细的错误信息和复现步骤
2. **功能请求**: 请描述具体的使用场景和预期效果
3. **代码贡献**: 请遵循项目的代码风格和测试规范

### 开发指南

1. Fork 项目
2. 创建功能分支
3. 编写测试用例
4. 提交代码并创建 PR

### 扩展建议

- 支持更多 CLI 工具集成
- 添加配置文件支持
- 实现场景模板系统
- 增加并行执行能力
- 支持远程场景配置

## 📄 许可证

本项目基于 MIT 许可证开源。

## 🔗 相关链接

- [Claude CLI 文档](https://docs.anthropic.com/claude/docs)
- [Gemini CLI 文档](https://ai.google.dev/)

---

**Claude Code 工作流系统** - 让代码分析和工作流自动化变得简单高效！