# Claude Flow MCP 服务使用示例

本文档提供了详细的使用示例，演示如何在 Claude 中使用 Claude Flow MCP 服务的各种功能。

## 基础使用

### 1. 查看所有可用场景

```python
list_scenarios()
```

这将返回所有可用的预定义场景和工作流，包括：
- 场景列表（代码审查、安全审计等）
- 每个场景的步骤数量
- 工作流信息

### 2. 获取特定场景信息

```python
get_scenario_info(name="code_review")
```

获取 code_review 场景的详细信息，包括所有步骤和配置。

### 3. 分析代码结构

```python
analyze_structure(path="./src")
```

分析指定路径的代码结构，返回：
- 文件列表和行数统计
- 编程语言分布
- 总文件数和代码行数

## 场景执行示例

### 代码审查场景

```python
run_scenario(
    scenario_name="code_review",
    path="./src",
    variables={
        "focus_area": "security",
        "output_format": "detailed"
    }
)
```

执行全面的代码审查，包括：
1. 代码结构分析
2. 文档内容检查  
3. 源代码打包
4. Claude AI 代码审查

### 安全审计场景

```python
run_scenario(
    scenario_name="security_audit", 
    path=".",
    variables={
        "audit_level": "comprehensive"
    }
)
```

执行安全审计，检查：
- 敏感信息泄露
- 输入验证问题
- 依赖包漏洞
- 配置安全设置

### 性能分析场景

```python
run_scenario(
    scenario_name="performance_analysis",
    path="./app",
    variables={
        "optimization_focus": "database"
    }
)
```

分析性能问题，包括：
- 代码复杂度分析
- 内存使用优化
- 算法效率评估
- 性能瓶颈识别

## 自定义工作流示例

### 简单分析流程

```python
run_custom(
    steps=[
        {
            "name": "structure",
            "type": "toolkit",
            "method": "analyze_structure"
        },
        {
            "name": "review", 
            "type": "claude",
            "content": "基于代码结构 [structure] 进行简要分析",
            "params": "--permission-mode plan"
        }
    ],
    path="./src"
)
```

### 复杂多步骤分析

```python
run_custom(
    steps=[
        {
            "name": "files_analysis",
            "type": "toolkit",
            "method": "analyze_structure", 
            "args": "./src"
        },
        {
            "name": "pack_source",
            "type": "toolkit",
            "method": "pack_files",
            "args": "./src"
        },
        {
            "name": "claude_review",
            "type": "claude", 
            "content": """请对以下代码进行全面审查：

代码结构：[files_analysis]

源代码内容：[pack_source]

重点关注：
1. 代码质量和架构
2. 潜在的bug和安全问题  
3. 性能优化建议
4. 最佳实践遵循""",
            "params": "--permission-mode plan --model claude-opus-4"
        },
        {
            "name": "gemini_suggestions",
            "type": "gemini",
            "content": "基于 Claude 的审查结果 [claude_review]，提供具体的改进建议和实施方案",
            "params": "--all-files"
        }
    ],
    path="./src",
    variables={
        "project_type": "web_app",
        "tech_stack": "python_django"
    }
)
```

### 专项文档分析

```python
run_custom(
    steps=[
        {
            "name": "claude_docs",
            "type": "toolkit", 
            "method": "pack_claude_md"
        },
        {
            "name": "readme_files",
            "type": "toolkit",
            "method": "pack_files",
            "args": "README*"
        },
        {
            "name": "doc_review",
            "type": "claude",
            "content": """请评估项目文档质量：

Claude文档：[claude_docs]
README文件：[readme_files] 

评估维度：
1. 文档完整性和准确性
2. 新用户友好性
3. 安装使用说明清晰度
4. 示例代码实用性""",
            "params": "--permission-mode plan"
        }
    ]
)
```

## 文件处理示例

### 打包特定类型文件

```python
pack_files(path="./config")
```

打包配置目录下的所有文件，自动应用 .gitignore 过滤规则。

### 打包项目文档

```python
pack_claude_md()
```

收集工作空间中所有 Claude.md 文件的内容。

## 高级用法示例

### 带条件的复杂场景

```python
# 首先分析项目结构
structure = analyze_structure(path=".")

# 根据项目大小决定分析策略
if structure["summary"]["total_lines"] > 10000:
    # 大型项目使用综合分析
    run_scenario(
        scenario_name="comprehensive_analysis",
        path=".",
        variables={"analysis_depth": "deep"}
    )
else:
    # 小型项目使用快速审查
    run_scenario(
        scenario_name="code_review", 
        path=".",
        variables={"analysis_depth": "standard"}
    )
```

### 多阶段分析流程

```python
# 阶段1：基础分析
basic_analysis = run_scenario(
    scenario_name="code_review",
    path="./src", 
    dry_run=True  # 先做计划
)

# 阶段2：根据结果决定深度分析
if basic_analysis["successful_steps"] > 0:
    # 执行实际分析
    run_scenario(
        scenario_name="code_review",
        path="./src",
        variables={"output_detail": "comprehensive"}
    )
    
    # 如果发现问题，执行安全审计
    run_scenario(
        scenario_name="security_audit",
        path="./src"
    )
```

### 自定义变量传递

```python
run_scenario(
    scenario_name="performance_analysis",
    path="./app",
    variables={
        "database_type": "postgresql", 
        "framework": "django",
        "optimization_target": "api_response_time",
        "baseline_metrics": "current_performance.json"
    },
    target_path="./reports"  # 结果输出路径
)
```

## 调试和测试

### Dry Run 模式

```python
# 仅显示执行计划，不实际运行
run_scenario(
    scenario_name="code_review",
    path="./src",
    dry_run=True
)
```

### 错误处理示例

```python
try:
    result = run_scenario(
        scenario_name="custom_scenario",
        path="./nonexistent"
    )
    if not result["success"]:
        print(f"执行失败: {result['error']}")
        # 查看可用场景
        scenarios = list_scenarios()
        print(f"可用场景: {list(scenarios['scenarios'].keys())}")
except Exception as e:
    print(f"调用出错: {e}")
```

## 最佳实践

### 1. 路径规范

```python
# 推荐：使用相对路径
analyze_structure(path="./src")

# 推荐：使用具体的子目录
pack_files(path="./components/ui")

# 避免：使用过于宽泛的路径
# pack_files(path="/")  # 不推荐
```

### 2. 变量命名

```python
# 清晰的变量名
run_custom(
    steps=[...],
    variables={
        "project_name": "my_web_app",
        "analysis_focus": "security_and_performance", 
        "output_format": "markdown_report"
    }
)
```

### 3. 分阶段执行

```python
# 先进行快速分析
quick_result = analyze_structure(path="./src")

# 根据结果决定详细分析范围
if quick_result["summary"]["total_files"] < 50:
    # 小项目，全面分析
    run_scenario(scenario_name="comprehensive_analysis", path="./src")
else:
    # 大项目，分模块分析
    for module in ["core", "api", "ui"]:
        run_scenario(scenario_name="code_review", path=f"./src/{module}")
```

这些示例展示了 Claude Flow MCP 服务的强大功能和灵活性，帮助你在各种代码分析和工作流场景中高效使用。