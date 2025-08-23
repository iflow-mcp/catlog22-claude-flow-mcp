@echo off
REM Claude Flow MCP 服务器启动脚本 (Windows)

echo Claude Flow MCP Server Launcher
echo ================================

REM 检查 Python 是否存在
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python not found. Please install Python first.
    pause
    exit /b 1
)

REM 切换到脚本目录
cd /d "%~dp0"

REM 显示菜单
:menu
echo.
echo Select startup mode:
echo 1. STDIO mode (for Claude Desktop)
echo 2. HTTP mode (for web clients)
echo 3. Test server functionality
echo 4. Show Claude Desktop configuration
echo 5. Install dependencies
echo 6. Exit
echo.
set /p choice="Enter your choice (1-6): "

if "%choice%"=="1" goto stdio
if "%choice%"=="2" goto http
if "%choice%"=="3" goto test
if "%choice%"=="4" goto config
if "%choice%"=="5" goto install
if "%choice%"=="6" goto exit
goto menu

:stdio
echo Starting MCP Server in STDIO mode...
python start_mcp_server.py --mode stdio
goto menu

:http
set /p host="Enter host (default: localhost): "
if "%host%"=="" set host=localhost
set /p port="Enter port (default: 8000): "
if "%port%"=="" set port=8000
echo Starting MCP Server in HTTP mode on %host%:%port%...
python start_mcp_server.py --mode http --host %host% --port %port%
goto menu

:test
echo Testing server functionality...
python start_mcp_server.py --mode test
pause
goto menu

:config
python start_mcp_server.py --mode config
pause
goto menu

:install
echo Installing dependencies...
python start_mcp_server.py --install
pause
goto menu

:exit
echo Goodbye!
exit /b 0