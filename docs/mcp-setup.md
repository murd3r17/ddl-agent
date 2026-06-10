# MCP 配置说明

DDL Agent 提供两种 MCP 相关使用方式。

## 方式一：Agent 内置 MCP Client（`--backend mcp`）

CLI 会启动子进程运行 `mcp_server/server.py`，Agent 通过 stdio MCP 协议调用工具。

```powershell
cd D:\github\lab2\ddl-agent
$env:PYTHONIOENCODING = 'utf-8'
.venv\Scripts\python.exe main.py --backend mcp
```

与 `--backend function`（默认）对比：

| 后端 | 工具调用路径 |
|------|--------------|
| `function` | LLM → ToolExecutor → DdlService |
| `mcp` | LLM → MCP Client → MCP Server → DdlService |

## 方式二：Cursor / IDE 独立挂载 MCP Server

将 [`mcp_config.example.json`](../mcp_config.example.json) 中的路径改为本机实际路径后，合并到 Cursor MCP 配置。

独立启动（调试 server 用）：

```powershell
.venv\Scripts\python.exe -m mcp_server.server
```

注意：必须用 `-m mcp_server.server` 从项目根目录启动，否则 `tools` 包无法导入会导致 `Connection closed`。

## 环境变量

MCP Server 与 CLI 共用 `.env`：

- `OPENAI_API_KEY` — 仅 Agent 对话需要
- `DATA_DIR` — 数据目录，默认 `./data`

Server 启动时会自动 `restore_reminders()` 恢复未完成作业的提醒。

## 可用工具（8 个）

`add_assignment`, `list_assignments`, `get_priority_dashboard`,
`mark_assignment_done`, `delete_assignment`, `update_reminders`,
`list_scheduled_reminders`, `export_weekly_briefing`
