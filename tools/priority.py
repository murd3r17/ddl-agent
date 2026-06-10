"""作业紧急度排序：基于真实截止时间的优先级计算。"""

from __future__ import annotations

from datetime import datetime, timedelta

from tools.assignments import Assignment


class PriorityEngine:
    def score(self, assignment: Assignment, now: datetime | None = None) -> float:
        now = now or datetime.now()
        if assignment.status == "done":
            return -1.0

        hours_left = (assignment.deadline - now).total_seconds() / 3600
        weight = {"low": 1.0, "medium": 1.5, "high": 2.0}[assignment.priority]

        if hours_left < 0:
            return 1000 + abs(hours_left) * weight
        if hours_left <= 24:
            return 500 * weight / max(hours_left, 0.5)
        if hours_left <= 72:
            return 200 * weight / hours_left
        return 50 * weight / hours_left

    def humanize_remaining(self, deadline: datetime, now: datetime | None = None) -> str:
        now = now or datetime.now()
        delta = deadline - now
        if delta.total_seconds() < 0:
            overdue = abs(delta)
            days = overdue.days
            hours = overdue.seconds // 3600
            if days:
                return f"已逾期 {days} 天 {hours} 小时"
            return f"已逾期 {hours} 小时"
        days = delta.days
        hours = (delta.seconds // 3600)
        if days:
            return f"还剩 {days} 天 {hours} 小时"
        if hours:
            return f"还剩 {hours} 小时"
        minutes = delta.seconds // 60
        return f"还剩 {minutes} 分钟"

    def dashboard(self, assignments: list[Assignment]) -> list[dict]:
        now = datetime.now()
        ranked = sorted(assignments, key=lambda a: self.score(a, now), reverse=True)
        result = []
        for rank, a in enumerate(ranked, start=1):
            result.append({
                "rank": rank,
                "id": a.id,
                "title": a.title,
                "course": a.course,
                "deadline": a.deadline.isoformat(timespec="minutes"),
                "priority": a.priority,
                "remaining": self.humanize_remaining(a.deadline, now),
                "urgency_score": round(self.score(a, now), 2),
                "recommendation": self._recommendation(a, now),
            })
        return result

    def _recommendation(self, assignment: Assignment, now: datetime) -> str:
        hours_left = (assignment.deadline - now).total_seconds() / 3600
        if hours_left < 0:
            return "立即补交"
        if hours_left <= 6:
            return "今晚必做"
        if hours_left <= 24:
            return "今日优先"
        if hours_left <= 72:
            return "本周安排"
        return "可延后"

    def today_focus(self, assignments: list[Assignment], limit: int = 3) -> list[dict]:
        pending = [a for a in assignments if a.status == "pending"]
        board = self.dashboard(pending)
        return board[:limit]
