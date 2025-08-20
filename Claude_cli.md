# Use with your MCP server configuration
claude -p "Analyze and fix the security issues" \
  --permission-prompt-tool mcp__security__approval_prompt \
  --mcp-config security-tools.json \
  --allowedTools "Read,Grep" \
  --disallowedTools "Bash(rm*),Write"

# With custom permission rules
claude -p "Refactor the codebase" \
  --permission-prompt-tool mcp__custom__permission_check \
  --mcp-config custom-config.json \
  --output-format json

# SRE incident response agent
claude -p "API is down, investigate" \
  --append-system-prompt "You are an SRE expert. Diagnose issues systematically and provide actionable solutions."

# Legal document review agent  
claude -p "Review this contract" \
  --append-system-prompt "You are a corporate lawyer. Identify risks, suggest improvements, and ensure compliance."

# Append to default system prompt
claude -p "Refactor this function" \
  --append-system-prompt "Always include comprehensive error handling and unit tests."

claude -p "Review this code" --permission-mode plan

--allowedTools	允许的工具的空格分隔列表，或

允许的工具的逗号分隔列表字符串	claude --allowedTools mcp__slack mcp__filesystem

claude --allowedTools "Bash(npm install),mcp__filesystem"

CLI 标志
使用以下命令行标志自定义 Claude Code 的行为：

旗	描述	例
--add-dir	添加其他工作目录供 Claude 访问（验证每个路径是否作为目录存在）	claude --add-dir ../apps ../lib
--allowedTools	除了settings.json文件外，还应允许在不提示用户授予权限的情况下允许的工具列表	"Bash(git log:*)" "Bash(git diff:*)" "Read"
--disallowedTools	除settings.json文件外，还应在不提示用户许可的情况下禁止的工具列表	"Bash(git log:*)" "Bash(git diff:*)" "Edit"
--print,-p	不带交互模式的打印响应（有关编程用法详细信息，请参阅 SDK 文档）	claude -p "query"
--append-system-prompt	附加到系统提示符（仅使用--print)	claude --append-system-prompt "Custom instruction"
--output-format	指定打印模式的输出格式（选项：、、textjsonstream-json)	claude -p "query" --output-format json
--input-format	指定打印模式的输入格式（选项：、textstream-json)	claude -p --output-format json --input-format stream-json
--verbose	启用详细日志记录，显示完整的逐向输出（有助于在打印和交互模式下进行调试）	claude --verbose
--max-turns	限制非交互模式下的代理轮次次数	claude -p --max-turns 3 "query"
--model	使用最新模型的别名 （ 或 ） 或模型的全名设置当前会话的模型sonnetopus	claude --model claude-sonnet-4-20250514
--permission-mode	以指定的权限模式开始	claude --permission-mode plan
--permission-prompt-tool	指定MCP工具在非交互模式下处理权限提示	claude -p --permission-prompt-tool mcp_auth_tool "query"
--resume	通过 ID 或选择交互模式恢复特定会话	claude --resume abc123 "query"
--continue	加载当前目录中的最新对话	claude --continue
--dangerously-skip-permissions	跳过权限提示（谨慎使用）	claude --dangerously-skip-permissions


claude -p "Analyze system performance" \
  --append-system-prompt "You are a performance engineer" \
  --allowedTools "Bash,Read,Edit,WebFetch" \
  --permission-mode acceptEdits \
  --cwd /path/to/project


                                                   |

## Tools available to Claude

Claude Code has access to a set of powerful tools that help it understand and modify your codebase:

| Tool             | Description                                          | Permission Required |
| :--------------- | :--------------------------------------------------- | :------------------ |
| **Bash**         | Executes shell commands in your environment          | Yes                 |
| **Edit**         | Makes targeted edits to specific files               | Yes                 |
| **Glob**         | Finds files based on pattern matching                | No                  |
| **Grep**         | Searches for patterns in file contents               | No                  |
| **LS**           | Lists files and directories                          | No                  |
| **MultiEdit**    | Performs multiple edits on a single file atomically  | Yes                 |
| **NotebookEdit** | Modifies Jupyter notebook cells                      | Yes                 |
| **NotebookRead** | Reads and displays Jupyter notebook contents         | No                  |
| **Read**         | Reads the contents of files                          | No                  |
| **Task**         | Runs a sub-agent to handle complex, multi-step tasks | No                  |
| **TodoWrite**    | Creates and manages structured task lists            | No                  |
| **WebFetch**     | Fetches content from a specified URL                 | Yes                 |
| **WebSearch**    | Performs web searches with domain filtering          | Yes                 |
| **Write**        | Creates or overwrites files                          | Yes                 |

Permission rules can be configured using `/allowed-tools` or in [permission settings](/en/docs/claude-code/settings#available-settings).

### Extending tools with hooks

You can run custom commands before or after any tool executes using
[Claude Code hooks](/en/docs/claude-code/hooks-guide).

For example, you could automatically run a Python formatter after Claude
modifies Python files, or prevent modifications to production configuration
files by blocking Write operations to certain paths.

## See also

* [Identity and Access Management](/en/docs/claude-code/iam#configuring-permissions) - Learn about Claude Code's permission system
* [IAM and access control](/en/docs/claude-code/iam#enterprise-managed-policy-settings) - Enterprise policy management
* [Troubleshooting](/en/docs/claude-code/troubleshooting#auto-updater-issues) - Solutions for common configuration issues

