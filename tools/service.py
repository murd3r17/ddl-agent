"""DdlService：所有工具副作用的统一入口。"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from tools.assignments import AssignmentStore
from tools.briefing import export_weekly_briefing
from tools.priority import PriorityEngine
from tools.reminders import ReminderScheduler


class DdlService:
    def __init__(self, data_dir: Path) -> None:
        self.data_dir = Path(data_dir)
        self.store = AssignmentStore(self.data_dir)
        self.scheduler = ReminderScheduler(self.data_dir)
        self.priority = PriorityEngine()
        self._restored_count = 0

    def restore_reminders(self) -> int:
        self._restored_count = self.scheduler.restore_from_store(self.store)
        return self._restored_count

    @property
    def restored_count(self) -> int:
        return self._restored_count

    def shutdown(self) -> None:
        self.scheduler.shutdown()

    def dispatch(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        try:
            handler = getattr(self, f"_tool_{name}", None)
            if handler is None:
                return {"ok": False, "error": f"unknown tool: {name}"}
            return handler(args)
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def dispatch_json(self, name: str, args: dict[str, Any]) -> str:
        return json.dumps(self.dispatch(name, args), ensure_ascii=False, default=str)

    def _tool_add_assignment(self, args: dict[str, Any]) -> dict[str, Any]:
        deadline = datetime.fromisoformat(args["deadline"])
        assignment = self.store.add(
            title=args["title"],
            deadline=deadline,
            course=args.get("course", ""),
            description=args.get("description", ""),
            priority=args.get("priority", "medium"),
            remind_before_hours=args.get("remind_before_hours"),
        )
        scheduled = self.scheduler.schedule_for_assignment(assignment)
        return {
            "ok": True,
            "assignment": assignment.model_dump(mode="json"),
            "scheduled_reminders": scheduled,
        }

    def _tool_list_assignments(self, args: dict[str, Any]) -> dict[str, Any]:
        items = self.store.list(
            filter=args.get("filter", "all"),
            days_ahead=args.get("days_ahead", 7),
        )
        return {
            "count": len(items),
            "assignments": [
                {
                    **a.model_dump(mode="json"),
                    "remaining": self.priority.humanize_remaining(a.deadline),
                }
                for a in items
            ],
        }

    def _tool_get_priority_dashboard(self, args: dict[str, Any]) -> dict[str, Any]:
        items = self.store.list(filter="all")
        return {
            "dashboard": self.priority.dashboard(items),
            "today_focus": self.priority.today_focus(items),
        }

    def _tool_mark_assignment_done(self, args: dict[str, Any]) -> dict[str, Any]:
        assignment = self.store.get(args["assignment_id"])
        if not assignment:
            return {"ok": False, "error": "assignment not found"}
        updated = self.store.mark_done(args["assignment_id"])
        if updated:
            self.scheduler.cancel_for_assignment(updated.id, updated.remind_before_hours)
        return {"ok": True, "assignment": updated.model_dump(mode="json")}

    def _tool_delete_assignment(self, args: dict[str, Any]) -> dict[str, Any]:
        assignment = self.store.get(args["assignment_id"])
        if not assignment:
            return {"ok": False, "error": "assignment not found"}
        self.scheduler.cancel_for_assignment(assignment.id, assignment.remind_before_hours)
        deleted = self.store.delete(args["assignment_id"])
        return {"ok": deleted, "deleted_id": args["assignment_id"]}

    def _tool_update_reminders(self, args: dict[str, Any]) -> dict[str, Any]:
        updated = self.store.update_reminders(
            args["assignment_id"],
            args["remind_before_hours"],
        )
        if not updated:
            return {"ok": False, "error": "assignment not found"}
        scheduled = self.scheduler.schedule_for_assignment(updated)
        return {
            "ok": True,
            "assignment": updated.model_dump(mode="json"),
            "scheduled_reminders": scheduled,
        }

    def _tool_list_scheduled_reminders(self, args: dict[str, Any]) -> dict[str, Any]:
        return {"scheduled": self.scheduler.list_scheduled()}

    def _tool_export_weekly_briefing(self, args: dict[str, Any]) -> dict[str, Any]:
        days_ahead = args.get("days_ahead", 7)
        path = export_weekly_briefing(
            self.data_dir,
            self.store,
            self.priority,
            days_ahead=days_ahead,
        )
        return {"ok": True, "path": str(path), "days_ahead": days_ahead}
