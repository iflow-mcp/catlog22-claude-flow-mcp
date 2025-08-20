Gemini CLI - Launch an interactive CLI, use -p/--prompt for non-interactive mode

命令：
  gemini      Launch Gemini CLI                                                                                                                                                   [默认值]
  gemini mcp  Manage MCP servers

选项：
  -m, --model                     Model                                                                                                                                           [字符串]
  -p, --prompt                    Prompt. Appended to input on stdin (if any).                                                                                                    [字符串]
  -i, --prompt-interactive        Execute the provided prompt and continue in interactive mode                                                                                    [字符串]
  -s, --sandbox                   Run in sandbox?                                                                                                                                   [布尔]
      --sandbox-image             Sandbox image URI.                                                                                                                              [字符串]
  -d, --debug                     Run in debug mode?                                                                                                                [布尔] [默认值: false]
  -a, --all-files                 Include ALL files in context?                                                                                                     [布尔] [默认值: false]
      --all_files                 Include ALL files in context?         [deprecated: Use --all-files instead. We will be removing --all_files in the coming weeks.] [布尔] [默认值: false]
      --show-memory-usage         Show memory usage in status bar                                                                                                   [布尔] [默认值: false]
      --show_memory_usage         Show memory usage in status bar
                                                        [deprecated: Use --show-memory-usage instead. We will be removing --show_memory_usage in the coming weeks.] [布尔] [默认值: false]
  -y, --yolo                      Automatically accept all actions (aka YOLO mode, see https://www.youtube.com/watch?v=xvFZjo5PgG0 for more details)?               [布尔] [默认值: false]
      --approval-mode             Set the approval mode: default (prompt for approval), auto_edit (auto-approve edit tools), yolo (auto-approve all tools)
                                                                                                                                         [字符串] [可选值: "default", "auto_edit", "yolo"]
      --telemetry                 Enable telemetry? This flag specifically controls if telemetry is sent. Other --telemetry-* flags set specific values but do not enable telemetry on    
                                  their own.                                                                                                                                        [布尔]
      --telemetry-target          Set the telemetry target (local or gcp). Overrides settings files.                                                     [字符串] [可选值: "local", "gcp"]
      --telemetry-otlp-endpoint   Set the OTLP endpoint for telemetry. Overrides environment variables and settings files.                                                        [字符串]
      --telemetry-log-prompts     Enable or disable logging of user prompts for telemetry. Overrides settings files.                                                                [布尔]
      --telemetry-outfile         Redirect all telemetry output to the specified file.                                                                                            [字符串]
  -c, --checkpointing             Enables checkpointing of file edits                                                                                               [布尔] [默认值: false]
      --experimental-acp          Starts the agent in ACP mode                                                                                                                      [布尔]
      --allowed-mcp-server-names  Allowed MCP server names                                                                                                                          [数组]
  -e, --extensions                A list of extensions to use. If not provided, all extensions are used.                                                                            [数组]
  -l, --list-extensions           List all available extensions and exit.                                                                                                           [布尔]
      --proxy                     Proxy for gemini client, like schema://user:password@host:port                                                                                  [字符串]
      --include-directories       Additional directories to include in the workspace (comma-separated or multiple --include-directories)                                            [数组]
  -v, --version                   显示版本号                                                                                                                                        [布尔]
  -h, --help                      显示帮助信息  