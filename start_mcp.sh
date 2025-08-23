#!/bin/bash
# Claude Flow MCP 服务器启动脚本 (Linux/macOS)

echo "Claude Flow MCP Server Launcher"
echo "================================"

# 检查 Python 是否存在
if ! command -v python3 &> /dev/null; then
    echo "Error: Python3 not found. Please install Python3 first."
    exit 1
fi

# 切换到脚本目录
cd "$(dirname "$0")"

# 显示菜单函数
show_menu() {
    echo
    echo "Select startup mode:"
    echo "1. STDIO mode (for Claude Desktop)"
    echo "2. HTTP mode (for web clients)"
    echo "3. Test server functionality"
    echo "4. Show Claude Desktop configuration"
    echo "5. Install dependencies"
    echo "6. Exit"
    echo
}

# 主循环
while true; do
    show_menu
    read -p "Enter your choice (1-6): " choice
    
    case $choice in
        1)
            echo "Starting MCP Server in STDIO mode..."
            python3 start_mcp_server.py --mode stdio
            ;;
        2)
            read -p "Enter host (default: localhost): " host
            host=${host:-localhost}
            read -p "Enter port (default: 8000): " port
            port=${port:-8000}
            echo "Starting MCP Server in HTTP mode on $host:$port..."
            python3 start_mcp_server.py --mode http --host "$host" --port "$port"
            ;;
        3)
            echo "Testing server functionality..."
            python3 start_mcp_server.py --mode test
            read -p "Press Enter to continue..."
            ;;
        4)
            python3 start_mcp_server.py --mode config
            read -p "Press Enter to continue..."
            ;;
        5)
            echo "Installing dependencies..."
            python3 start_mcp_server.py --install
            read -p "Press Enter to continue..."
            ;;
        6)
            echo "Goodbye!"
            exit 0
            ;;
        *)
            echo "Invalid choice. Please try again."
            ;;
    esac
done