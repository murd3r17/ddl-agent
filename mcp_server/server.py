"""MCP Server：将 DdlService 暴露为标准 MCP 协议。"""

from __future__ import annotations

import os
import sys
from pathlib import Path

# 确保以脚本直接运行时也能 import tools.*
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

from tools.service import DdlService

load_dotenv(ROOT / ".env")

DATA_DIR = Path(os.environ.get("DATA_DIR", ROOT / "data"))
if not DATA_DIR.is_absolute():
    DATA_DIR = ROOT / DATA_DIR

service = DdlService(DATA_DIR)
service.restore_reminders()

mcp = FastMCP("ddl-agent")


def _call(name: str, **kwargs) -> str:
    return service.dispatch_json(name, kwargs)


@mcp.tool()
def add_assignment(
    title: str,
    deadline: str,
    course: str = "",
    description: str = "",
    priority: str = "medium",
    remind_before_hours: list[int] | None = None,
) -> str:
    """添加作业并调度提醒。deadline 为 ISO 8601 格式。"""
    return _call(
        "add_assignment",
        title=title,
        deadline=deadline,
        course=course,
        description=description,
        priority=priority,
        remind_before_hours=remind_before_hours,
    )


@mcp.tool()
def list_assignments(filter: str = "all", days_ahead: int = 7) -> str:
    """列出待完成作业。"""
    return _call("list_assignments", filter=filter, days_ahead=days_ahead)


@mcp.tool()
def get_priority_dashboard() -> str:
    """按紧急度返回作业看板。"""
    return _call("get_priority_dashboard")


@mcp.tool()
def mark_assignment_done(assignment_id: str) -> str:
    """标记作业完成并取消提醒。"""
    return _call("mark_assignment_done", assignment_id=assignment_id)


@mcp.tool()
def delete_assignment(assignment_id: str) -> str:
    """删除作业并取消提醒。"""
    return _call("delete_assignment", assignment_id=assignment_id)


@mcp.tool()
def update_reminders(assignment_id: str, remind_before_hours: list[int]) -> str:
    """更新提醒时间并重新调度。"""
    return _call(
        "update_reminders",
        assignment_id=assignment_id,
        remind_before_hours=remind_before_hours,
    )


@mcp.tool()
def list_scheduled_reminders() -> str:
    """查看已调度提醒。"""
    return _call("list_scheduled_reminders")


@mcp.tool()
def export_weekly_briefing(days_ahead: int = 7) -> str:
    """导出未来一周作业 DDL 简报到 Markdown 文件。"""
    return _call("export_weekly_briefing", days_ahead=days_ahead)


if __name__ == "__main__":
    mcp.run()
