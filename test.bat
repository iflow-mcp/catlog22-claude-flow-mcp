@echo off
REM Claude Flow MCP测试运行器 - Windows版本

echo ========================================
echo    Claude Flow MCP 测试套件
echo ========================================

REM 检查Python
python --version >nul 2>&1
if errorlevel 1 (
    echo 错误: 未找到Python，请确保Python已安装并在PATH中
    pause
    exit /b 1
)

REM 检查参数
if "%1"=="" (
    echo 使用方法:
    echo   test.bat security   - 运行安全测试 ^(P0^)
    echo   test.bat unit       - 运行单元测试 ^(P1^)  
    echo   test.bat integration - 运行集成测试 ^(P2^)
    echo   test.bat e2e        - 运行端到端测试 ^(P2^)
    echo   test.bat performance - 运行性能测试 ^(P3^)
    echo   test.bat regression - 运行回归测试 ^(P3^)
    echo   test.bat quality    - 运行代码质量检查
    echo   test.bat quick      - 快速测试 ^(P0+P1^)
    echo   test.bat all        - 运行所有测试
    echo   test.bat ci         - CI模式 ^(完整测试^)
    echo.
    pause
    exit /b 1
)

REM 创建结果目录
if not exist "results" mkdir results

REM 运行测试
echo 开始运行测试: %1
echo.

python run_tests.py --test %1

echo.
echo 测试完成！
pause