# Claude Flow MCP 服务

将 Claude Flow 工作流系统封装为 MCP (Model Context Protocol) 服务，使其能够被 Claude 和其他支持 MCP 的客户端直接调用。

## 功能特性

### 🚀 核心工具

- **init_mcp** - **获取完整的使用指南和帮助信息（推荐首次调用）**
- **run_scenario** - 执行预定义场景（代码审查、安全审计、性能分析等）
- **run_workflow** - 执行复杂的多步骤工作流
- **run_custom** - 执行自定义步骤序列
- **analyze_structure** - 分析代码结构和统计信息
- **pack_files** - 打包文件内容用于分析
- **pack_claude_md** - 打包工作空间中的 Claude.md 文件
- **list_scenarios** - 列出所有可用场景和工作流
- **get_scenario_info** - 获取特定场景的详细信息

### 💡 主要特性

- **完全兼容现有功能** - 保留所有原有 claude_flow 功能
- **多种执行器支持** - Claude、Gemini、系统命令
- **智能过滤** - 支持 .gitignore 规则
- **实时输出** - 流式显示执行进度
- **错误处理** - 详细的错误信息和调试支持
- **灵活配置** - 支持多种启动模式

## 快速开始

### 1. 安装依赖

```bash
# 自动安装
python start_mcp_server.py --install

# 或手动安装
pip install -r requirements.txt
```

### 2. 启动服务

#### 方式一：使用启动脚本（推荐）

**Windows:**
```cmd
start_mcp.bat
```

**Linux/macOS:**
```bash
./start_mcp.sh
```

#### 方式二：直接启动

**STDIO 模式（用于 Claude Desktop）:**
```bash
python mcp_server.py
```

**HTTP 模式（用于 Web 客户端）:**
```bash
python mcp_server.py --http --port 8000
```

### 3. 配置 Claude Desktop

1. 找到配置文件：
   - **Windows:** `%APPDATA%/Claude/claude_desktop_config.json`
   - **macOS:** `~/Library/Application Support/Claude/claude_desktop_config.json`  
   - **Linux:** `~/.config/Claude/claude_desktop_config.json`

2. 添加配置（替换为实际路径）：
```json
{
  "mcpServers": {
    "claude-flow": {
      "command": "python",
      "args": [
        "/path/to/claude_flow2/mcp_server.py"
      ],
      "env": {
        "PYTHONPATH": "/path/to/claude_flow2"
      }
    }
  }
}
```

3. 重启 Claude Desktop

## 使用指南

### 在 Claude 中使用

配置完成后，你可以在 Claude 中直接调用这些工具：

```python
# 🌟 首次使用推荐：获取完整使用指南
init_mcp()  # 返回详细的使用指南、工具说明和示例

# 查看所有可用场景
list_scenarios()

# 执行代码审查
run_scenario(
    scenario_name="code_review", 
    path="./src"
)

# 分析代码结构  
analyze_structure(path="./src")

# 打包文件内容
pack_files(path="./components")

# 执行自定义工作流
run_custom(
    steps=[
        {
            "name": "analyze", 
            "type": "toolkit", 
            "method": "analyze_structure"
        },
        {
            "name": "review", 
            "type": "claude", 
            "content": "请审查这个代码结构: [analyze]",
            "params": "--permission-mode plan"
        }
    ],
    path="./src"
)
```

### 可用场景

使用 `list_scenarios()` 查看所有场景，常用场景包括：

- **code_review** - 全面代码审查
- **security_audit** - 安全漏洞审计
- **performance_analysis** - 性能分析  
- **test_coverage** - 测试覆盖率分析
- **documentation_review** - 文档质量评估
- **dependency_analysis** - 依赖分析
- **comprehensive_analysis** - 综合分析

### 自定义步骤

`run_custom` 工具支持灵活的步骤定义：

```python
steps = [
    # 工具包方法调用
    {
        "name": "structure",
        "type": "toolkit", 
        "method": "analyze_structure",
        "args": "./src"
    },
    
    # Claude 执行器调用
    {
        "name": "review",
        "type": "claude",
        "content": "基于结构分析结果 [structure] 进行代码审查",
        "params": "--permission-mode plan --model claude-opus-4"
    },
    
    # Gemini 执行器调用  
    {
        "name": "suggestions",
        "type": "gemini",
        "content": "基于审查结果 [review] 提供改进建议",
        "params": "--all-files"
    }
]

run_custom(steps=steps, path="./src")
```

## 高级配置

### 环境变量

- `PYTHONPATH` - Python 模块搜索路径
- `CLAUDE_FLOW_DEBUG` - 启用调试模式
- `CLAUDE_FLOW_LOG_LEVEL` - 日志级别 (DEBUG, INFO, WARNING, ERROR)

### HTTP 模式配置

启动 HTTP 服务器用于 Web 客户端：

```bash
python mcp_server.py --http --host 0.0.0.0 --port 8000
```

然后可以通过 HTTP 客户端访问：

```python
from fastmcp import Client

async def main():
    async with Client("http://localhost:8000") as client:
        result = await client.call_tool("list_scenarios")
        print(result)

import asyncio
asyncio.run(main())
```

## 故障排除

### 常见问题

1. **FastMCP 未安装**
   ```bash
   pip install fastmcp
   ```

2. **模块导入错误**
   - 确保 PYTHONPATH 包含项目根目录
   - 检查所有依赖是否已安装

3. **Claude Desktop 连接失败**
   - 检查配置文件路径是否正确
   - 确保 Python 路径正确
   - 重启 Claude Desktop

4. **权限错误**
   ```bash
   chmod +x start_mcp.sh  # Linux/macOS
   ```

### 调试模式

启用详细日志：

```bash
CLAUDE_FLOW_DEBUG=1 python mcp_server.py
```

测试服务器功能：

```bash
python start_mcp_server.py --mode test
```

## 开发指南

### 添加新工具

在 `mcp_server.py` 中添加新的 `@mcp.tool` 函数：

```python
@mcp.tool
def my_new_tool(param1: str, param2: int = 10) -> Dict[str, Any]:
    """
    我的新工具描述
    
    Args:
        param1: 参数1描述
        param2: 参数2描述，默认值10
        
    Returns:
        包含结果的字典
    """
    try:
        # 工具逻辑
        result = do_something(param1, param2)
        
        return {
            "success": True,
            "result": result
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }
```

### 添加新资源

```python
@mcp.resource("my-resource://data")
def my_resource() -> str:
    """提供特定数据资源"""
    return "资源内容"
```

### 测试新功能

```python
# 创建测试脚本
import asyncio
from fastmcp import Client
from mcp_server import mcp

async def test_new_tool():
    async with Client(mcp) as client:
        result = await client.call_tool("my_new_tool", {"param1": "test"})
        print(result)

asyncio.run(test_new_tool())
```

## 技术架构

### 组件说明

- **mcp_server.py** - MCP 服务主文件，定义所有工具
- **claude_toolkit.py** - 核心工具包，提供文件分析功能
- **core/** - 工作流引擎和执行器
- **scenarios.json** - 预定义场景配置
- **workflows.json** - 复杂工作流配置

### 执行流程

1. MCP 客户端调用工具
2. 参数验证和预处理
3. 创建 WorkflowEngine 实例
4. 加载场景或工作流配置
5. 执行步骤序列
6. 返回结构化结果

### 扩展点

- 自定义执行器 (core/executors.py)
- 新的工具包方法 (claude_toolkit.py)  
- 中间件和插件 (core/container.py)
- 自定义场景配置 (scenarios.json)

## 许可证

与原 claude_flow 项目相同的许可证。

## 贡献指南

1. Fork 项目
2. 创建特性分支
3. 提交更改
4. 创建 Pull Request

欢迎贡献新功能、bug 修复和文档改进！