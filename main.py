"""DDL Agent CLI 入口。"""

from __future__ import annotations

import argparse
import atexit
import os
import sys
from pathlib import Path

import anyio
from dotenv import load_dotenv

from agent.executor import ToolExecutor
from agent.loop import DDLAgent
from agent.mcp_loop import run_mcp_cli
from tools.service import DdlService

ROOT = Path(__file__).parent
load_dotenv(ROOT / ".env")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="DDL Agent — 作业截止提醒助手")
    parser.add_argument(
        "--backend",
        choices=["function", "mcp"],
        default="function",
        help="工具调用后端：function（默认）或 mcp",
    )
    return parser


def run_function_cli(service: DdlService, restored: int) -> None:
    executor = ToolExecutor(service)
    agent = DDLAgent(executor, ROOT / "prompts")

    print("=" * 50)
    print("  DDL Agent — 作业截止提醒助手")
    print("  后端: function")
    print(f"  已恢复 {restored} 条作业的待触发提醒")
    print("  支持多轮对话；输入 /reset 或「清空对话」重置上下文")
    print("  输入 quit 退出")
    print("=" * 50)

    while True:
        try:
            user_input = input("\n你> ").strip()
        except (EOFError, KeyboardInterrupt):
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

        reply = agent.chat(user_input)
        print(f"\nAgent> {reply}")


def main() -> None:
    args = build_parser().parse_args()

    if not os.environ.get("OPENAI_API_KEY"):
        print("请设置 OPENAI_API_KEY（可复制 .env.example 为 .env）")
        sys.exit(1)

    data_dir = Path(os.environ.get("DATA_DIR", ROOT / "data"))
    if args.backend == "mcp":
        # MCP 子进程自带 DdlService；主进程仅用于显示，不重复调度
        restored = 0
        if data_dir.exists() and (data_dir / "assignments.json").exists():
            import json
            with (data_dir / "assignments.json").open(encoding="utf-8") as f:
                rows = json.load(f)
            restored = sum(1 for r in rows if r.get("status") == "pending")
        try:
            anyio.run(run_mcp_cli, ROOT / "prompts", ROOT, restored)
        except KeyboardInterrupt:
            pass
        return

    service = DdlService(data_dir)
    restored = service.restore_reminders()
    atexit.register(service.shutdown)
    run_function_cli(service, restored)


if __name__ == "__main__":
    main()
