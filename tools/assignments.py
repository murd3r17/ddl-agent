"""本地作业存储：JSON 持久化 CRUD。"""

from __future__ import annotations

import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field


class Assignment(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    course: str = ""
    deadline: datetime
    description: str = ""
    priority: Literal["low", "medium", "high"] = "medium"
    remind_before_hours: list[int] = Field(default_factory=lambda: [24, 3])
    status: Literal["pending", "done"] = "pending"
    created_at: datetime = Field(default_factory=datetime.now)


class AssignmentStore:
    def __init__(self, data_dir: Path) -> None:
        self.data_dir = data_dir
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.file_path = self.data_dir / "assignments.json"
        if not self.file_path.exists():
            self._write([])

    def _read(self) -> list[dict[str, Any]]:
        with self.file_path.open("r", encoding="utf-8") as f:
            return json.load(f)

    def _write(self, rows: list[dict[str, Any]]) -> None:
        with self.file_path.open("w", encoding="utf-8") as f:
            json.dump(rows, f, ensure_ascii=False, indent=2, default=str)

    def add(
        self,
        title: str,
        deadline: datetime,
        course: str = "",
        description: str = "",
        priority: str = "medium",
        remind_before_hours: list[int] | None = None,
    ) -> Assignment:
        assignment = Assignment(
            title=title,
            course=course,
            deadline=deadline,
            description=description,
            priority=priority,  # type: ignore[arg-type]
            remind_before_hours=remind_before_hours or [24, 3],
        )
        rows = self._read()
        rows.append(assignment.model_dump(mode="json"))
        self._write(rows)
        return assignment

    def list(
        self,
        filter: Literal["all", "upcoming", "overdue", "today"] = "all",
        days_ahead: int = 7,
    ) -> list[Assignment]:
        now = datetime.now()
        items = [Assignment.model_validate(r) for r in self._read() if r.get("status") == "pending"]

        if filter == "overdue":
            items = [a for a in items if a.deadline < now]
        elif filter == "today":
            items = [
                a for a in items
                if a.deadline.date() == now.date()
            ]
        elif filter == "upcoming":
            from datetime import timedelta
            horizon = now + timedelta(days=days_ahead)
            items = [a for a in items if now <= a.deadline <= horizon]
        return sorted(items, key=lambda a: a.deadline)

    def get(self, assignment_id: str) -> Assignment | None:
        for row in self._read():
            if row.get("id") == assignment_id:
                return Assignment.model_validate(row)
        return None

    def mark_done(self, assignment_id: str) -> Assignment | None:
        rows = self._read()
        updated: Assignment | None = None
        for row in rows:
            if row.get("id") == assignment_id:
                row["status"] = "done"
                updated = Assignment.model_validate(row)
                break
        if updated:
            self._write(rows)
        return updated

    def delete(self, assignment_id: str) -> bool:
        rows = self._read()
        new_rows = [r for r in rows if r.get("id") != assignment_id]
        if len(new_rows) == len(rows):
            return False
        self._write(new_rows)
        return True

    def update_reminders(self, assignment_id: str, remind_before_hours: list[int]) -> Assignment | None:
        rows = self._read()
        updated: Assignment | None = None
        for row in rows:
            if row.get("id") == assignment_id:
                row["remind_before_hours"] = remind_before_hours
                updated = Assignment.model_validate(row)
                break
        if updated:
            self._write(rows)
        return updated
