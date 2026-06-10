"""MCP Client Agent：通过 stdio 连接本地 MCP Server 调用工具。"""

from __future__ import annotations

import json
import os
import sys
from contextlib import AsyncExitStack
from datetime import datetime
from pathlib import Path

import anyio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from openai import OpenAI


class MCPDDLAgent:
    def __init__(
        self,
        prompts_dir: Path,
        project_root: Path,
        max_history_turns: int = 20,
    ) -> None:
        self.prompts_dir = prompts_dir
        self.project_root = project_root
        self.max_history_turns = max_history_turns
        self.client = OpenAI(
            api_key=os.environ["OPENAI_API_KEY"],
            base_url=os.environ.get("OPENAI_BASE_URL"),
        )
        self.model = os.environ.get("MODEL", "deepseek-chat")
        self._base_system_prompt = self._load_system_prompt()
        self.messages: list[dict] = []
        self._openai_tools: list[dict] = []
        self._session: ClientSession | None = None
        self._exit_stack: AsyncExitStack | None = None
        self._started = False
        self.reset_conversation()

    def _load_system_prompt(self) -> str:
        raw = (self.prompts_dir / "system_prompt.md").read_text(encoding="utf-8")
        lines = [ln for ln in raw.splitlines() if not ln.startswith("# ")]
        return "\n".join(lines).strip()

    def _build_system_message(self) -> str:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return f"{self._base_system_prompt}\n\n当前本地时间：{now}"

    def reset_conversation(self) -> None:
        self.messages = [{"role": "system", "content": self._build_system_message()}]

    def _trim_history(self) -> None:
        if len(self.messages) <= 1:
            return
        system = self.messages[0]
        rest = self.messages[1:]
        max_msgs = self.max_history_turns * 2
        if len(rest) > max_msgs:
            rest = rest[-max_msgs:]
        self.messages = [system, *rest]

    async def start(self) -> None:
        """建立 MCP 连接（整个 CLI 会话只调用一次）。"""
        if self._started:
            return
        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "mcp_server.server"],
            cwd=str(self.project_root),
            env={**os.environ, "PYTHONPATH": str(self.project_root)},
        )
        self._exit_stack = AsyncExitStack()
        read, write = await self._exit_stack.enter_async_context(stdio_client(params))
        self._session = await self._exit_stack.enter_async_context(ClientSession(read, write))
        await self._session.initialize()
        tools_result = await self._session.list_tools()
        self._openai_tools = [
            {
                "type": "function",
                "function": {
                    "name": t.name,
                    "description": t.description or "",
                    "parameters": t.inputSchema or {"type": "object", "properties": {}},
                },
            }
            for t in tools_result.tools
        ]
        self._started = True

    async def _call_mcp_tool(self, name: str, arguments: str) -> str:
        assert self._session is not None
        args = json.loads(arguments) if arguments else {}
        result = await self._session.call_tool(name, args)
        parts = []
        for block in result.content:
            if hasattr(block, "text"):
                parts.append(block.text)
        return "\n".join(parts) if parts else json.dumps({"ok": True})

    async def chat_async(self, user_message: str, max_rounds: int = 8) -> str:
        if not self._started:
            await self.start()
        self.messages[0] = {"role": "system", "content": self._build_system_message()}
        self.messages.append({"role": "user", "content": user_message})
        self._trim_history()

        for _ in range(max_rounds):
            response = await anyio.to_thread.run_sync(
                lambda: self.client.chat.completions.create(
                    model=self.model,
                    messages=self.messages,
                    tools=self._openai_tools,
                    tool_choice="auto",
                )
            )
            choice = response.choices[0]
            assistant_msg = choice.message
            self.messages.append(self._assistant_to_dict(assistant_msg))

            if not assistant_msg.tool_calls:
                reply = assistant_msg.content or ""
                self._trim_history()
                return reply

            for tool_call in assistant_msg.tool_calls:
                result = await self._call_mcp_tool(
                    tool_call.function.name,
                    tool_call.function.arguments,
                )
                self.messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": result,
                })

        return "抱歉，处理超时，请简化请求后重试。"

    async def aclose(self) -> None:
        if self._exit_stack is not None:
            await self._exit_stack.aclose()
        self._exit_stack = None
        self._session = None
        self._started = False

    @staticmethod
    def _assistant_to_dict(message) -> dict:
        payload: dict = {
            "role": "assistant",
            "content": message.content,
        }
        if message.tool_calls:
            payload["tool_calls"] = [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments,
                    },
                }
                for tc in message.tool_calls
            ]
        return payload


def _read_user_input() -> str:
    try:
        return input("\n你> ").strip()
    except EOFError:
        raise
    except KeyboardInterrupt:
        raise


async def run_mcp_cli(prompts_dir: Path, project_root: Path, restored: int) -> None:
    """在单一 anyio 事件循环中运行 MCP 模式 CLI。"""
    agent = MCPDDLAgent(prompts_dir, project_root)
    cancelled_exc = anyio.get_cancelled_exc_class()
    try:
        await agent.start()
        print("=" * 50)
        print("  DDL Agent — 作业截止提醒助手")
        print("  后端: mcp")
        print(f"  MCP 已连接，可用工具 {len(agent._openai_tools)} 个")
        print(f"  （主进程已恢复 {restored} 条提醒；MCP 子进程另有独立调度）")
        print("  支持多轮对话；输入 /reset 或「清空对话」重置上下文")
        print("  输入 quit 退出")
        print("=" * 50)

        while True:
            try:
                user_input = await anyio.to_thread.run_sync(_read_user_input)
            except (EOFError, KeyboardInterrupt, cancelled_exc):
                print("\n再见！")
                break
            if not user_input:
                continue
            if user_input.lower() in {"quit", "exit", "q"}:
                print("再见！")
                break
            if user_input.lower() in {"/reset", "清空对话"}:
                agent.reset_conversation()
                print("已清空对话上下文。")
                continue

            reply = await agent.chat_async(user_input)
            print(f"\nAgent> {reply}")
    except (KeyboardInterrupt, cancelled_exc):
        print("\n再见！")
    finally:
        try:
            await agent.aclose()
        except Exception:
            pass
