"""Agent 编排循环：LLM ↔ function calling ↔ 工具执行。"""

from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

from openai import OpenAI

from agent.executor import ToolExecutor
from agent.tool_schemas import TOOL_SCHEMAS


class DDLAgent:
    def __init__(self, executor: ToolExecutor, prompts_dir: Path, max_history_turns: int = 20) -> None:
        self.executor = executor
        self.max_history_turns = max_history_turns
        self.client = OpenAI(
            api_key=os.environ["OPENAI_API_KEY"],
            base_url=os.environ.get("OPENAI_BASE_URL"),
        )
        self.model = os.environ.get("MODEL", "deepseek-chat")
        self.prompts_dir = prompts_dir
        self._base_system_prompt = self._load_system_prompt()
        self.messages: list[dict] = []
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

    def chat(self, user_message: str, max_rounds: int = 8) -> str:
        self.messages[0] = {"role": "system", "content": self._build_system_message()}
        self.messages.append({"role": "user", "content": user_message})
        self._trim_history()

        for _ in range(max_rounds):
            response = self.client.chat.completions.create(
                model=self.model,
                messages=self.messages,
                tools=TOOL_SCHEMAS,
                tool_choice="auto",
            )
            choice = response.choices[0]
            assistant_msg = choice.message

            self.messages.append(self._assistant_to_dict(assistant_msg))

            if not assistant_msg.tool_calls:
                reply = assistant_msg.content or ""
                self._trim_history()
                return reply

            for tool_call in assistant_msg.tool_calls:
                result = self.executor.execute(
                    tool_call.function.name,
                    tool_call.function.arguments,
                )
                self.messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": result,
                })

        return "抱歉，处理超时，请简化请求后重试。"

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
