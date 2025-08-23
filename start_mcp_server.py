#!/usr/bin/env python3
"""
Claude Flow MCP 服务器启动脚本
提供多种启动方式和配置选项
"""

import sys
import subprocess
import argparse
import json
from pathlib import Path


def install_dependencies():
    """安装必要的依赖"""
    print("正在安装依赖...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✓ 依赖安装成功")
        return True
    except subprocess.CalledProcessError as e:
        print(f"✗ 依赖安装失败: {e}")
        return False


def check_fastmcp():
    """检查 FastMCP 是否已安装"""
    try:
        import fastmcp
        print(f"✓ FastMCP 已安装 (版本: {fastmcp.__version__})")
        return True
    except ImportError:
        print("✗ FastMCP 未安装")
        return False


def start_stdio_mode():
    """启动 STDIO 模式"""
    print("启动 Claude Flow MCP 服务器 (STDIO 模式)")
    try:
        subprocess.run([sys.executable, "mcp_server.py"])
    except KeyboardInterrupt:
        print("\n服务器已停止")


def start_http_mode(host="localhost", port=8000):
    """启动 HTTP 模式"""
    print(f"启动 Claude Flow MCP 服务器 (HTTP 模式) - http://{host}:{port}")
    try:
        subprocess.run([sys.executable, "mcp_server.py", "--http", "--host", host, "--port", str(port)])
    except KeyboardInterrupt:
        print("\n服务器已停止")


def start_with_fastmcp_cli():
    """使用 FastMCP CLI 启动"""
    print("使用 FastMCP CLI 启动服务器...")
    try:
        subprocess.run(["fastmcp", "run", "mcp_server.py"])
    except FileNotFoundError:
        print("✗ FastMCP CLI 未找到，请先安装 FastMCP")
        return False
    except KeyboardInterrupt:
        print("\n服务器已停止")
    return True


def show_claude_desktop_config():
    """显示 Claude Desktop 配置指南"""
    current_path = Path(__file__).parent.absolute()
    config_example = {
        "mcpServers": {
            "claude-flow": {
                "command": "python",
                "args": [str(current_path / "mcp_server.py")],
                "env": {
                    "PYTHONPATH": str(current_path)
                }
            }
        }
    }
    
    print("\n" + "="*60)
    print("Claude Desktop 配置指南")
    print("="*60)
    print("\n1. 找到 Claude Desktop 配置文件:")
    print("   • Windows: %APPDATA%/Claude/claude_desktop_config.json")  
    print("   • macOS: ~/Library/Application Support/Claude/claude_desktop_config.json")
    print("   • Linux: ~/.config/Claude/claude_desktop_config.json")
    
    print("\n2. 添加以下配置到文件中:")
    print(json.dumps(config_example, indent=2, ensure_ascii=False))
    
    print("\n3. 重启 Claude Desktop")
    print("\n4. 在 Claude 中使用以下工具:")
    print("   • list_scenarios() - 查看所有可用场景")
    print("   • run_scenario() - 执行预定义场景")
    print("   • analyze_structure() - 分析代码结构")
    print("   • pack_files() - 打包文件内容")


def test_server():
    """测试服务器功能"""
    print("测试 MCP 服务器功能...")
    
    # 检查依赖
    if not check_fastmcp():
        print("请先安装依赖: pip install fastmcp")
        return False
    
    # 尝试导入主模块
    try:
        sys.path.insert(0, str(Path(__file__).parent))
        import mcp_server
        print("✓ 服务器模块导入成功")
        
        # 测试场景加载
        scenarios = mcp_server.load_scenarios()
        workflows = mcp_server.load_workflows()
        if scenarios or workflows:
            print(f"✓ 找到 {len(scenarios)} 个场景, {len(workflows)} 个工作流")
        else:
            print("⚠️ 未找到场景配置文件")
        
        # 测试工具包
        from claude_toolkit import ClaudeToolkit
        toolkit = ClaudeToolkit()
        result = toolkit.analyze_structure(".")
        if result and result.get('summary'):
            print("✓ 代码结构分析功能正常")
        else:
            print("✗ 代码结构分析失败")
            
        print("✓ 服务器功能测试完成")
        return True
        
    except Exception as e:
        print(f"✗ 服务器测试失败: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(description='Claude Flow MCP 服务器启动工具')
    parser.add_argument('--mode', choices=['stdio', 'http', 'cli', 'test', 'config'], 
                       default='stdio', help='启动模式')
    parser.add_argument('--host', default='localhost', help='HTTP 模式主机地址')
    parser.add_argument('--port', type=int, default=8000, help='HTTP 模式端口')
    parser.add_argument('--install', action='store_true', help='安装依赖')
    
    args = parser.parse_args()
    
    # 安装依赖
    if args.install:
        if not install_dependencies():
            sys.exit(1)
        return
    
    # 检查依赖
    if args.mode != 'config' and not check_fastmcp():
        print("正在尝试安装 FastMCP...")
        if not install_dependencies():
            print("请手动安装: pip install fastmcp")
            sys.exit(1)
    
    # 执行对应模式
    if args.mode == 'stdio':
        start_stdio_mode()
    elif args.mode == 'http':
        start_http_mode(args.host, args.port)
    elif args.mode == 'cli':
        start_with_fastmcp_cli()
    elif args.mode == 'test':
        if not test_server():
            sys.exit(1)
    elif args.mode == 'config':
        show_claude_desktop_config()


if __name__ == "__main__":
    main()