"""周报导出：将待完成作业写入 Markdown 简报。"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from tools.assignments import AssignmentStore
from tools.priority import PriorityEngine


def export_weekly_briefing(
    data_dir: Path,
    store: AssignmentStore,
    priority: PriorityEngine,
    days_ahead: int = 7,
) -> Path:
    briefings_dir = data_dir / "briefings"
    briefings_dir.mkdir(parents=True, exist_ok=True)

    today = datetime.now().strftime("%Y-%m-%d")
    out_path = briefings_dir / f"week_{today}.md"

    items = store.list(filter="upcoming", days_ahead=days_ahead)
    board = priority.dashboard(items)

    lines = [
        f"# 作业 DDL 周报 ({today})",
        "",
        f"> 未来 {days_ahead} 天内待完成作业，共 {len(items)} 条",
        "",
    ]

    if not board:
        lines.append("暂无待完成作业。")
    else:
        lines.append("| 排名 | 课程 | 作业 | 截止 | 剩余 | 建议 |")
        lines.append("|------|------|------|------|------|------|")
        for row in board:
            course = row["course"] or "-"
            lines.append(
                f"| {row['rank']} | {course} | {row['title']} | "
                f"{row['deadline']} | {row['remaining']} | {row['recommendation']} |"
            )
        lines.append("")
        focus = priority.today_focus(items)
        if focus:
            lines.append("## 今日优先")
            lines.append("")
            for row in focus:
                lines.append(f"- **{row['title']}** ({row['remaining']}) — {row['recommendation']}")

    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out_path
