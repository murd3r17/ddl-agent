"""定时提醒调度：APScheduler 在截止前触发通知。"""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Callable, TYPE_CHECKING

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.date import DateTrigger

from tools.assignments import Assignment

if TYPE_CHECKING:
    from tools.assignments import AssignmentStore


class ReminderScheduler:
    def __init__(self, data_dir: Path, on_fire: Callable[[str], None] | None = None) -> None:
        self.data_dir = data_dir
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.log_path = self.data_dir / "reminders.log"
        self.scheduler = BackgroundScheduler()
        self.scheduler.start()
        self.on_fire = on_fire or self._default_on_fire

    def _default_on_fire(self, message: str) -> None:
        line = f"[{datetime.now().isoformat(timespec='seconds')}] {message}\n"
        print(f"\n[REMINDER] {message}\n")
        self._try_desktop_notify(message)
        with self.log_path.open("a", encoding="utf-8") as f:
            f.write(line)

    @staticmethod
    def _try_desktop_notify(message: str) -> None:
        try:
            from win10toast import ToastNotifier

            ToastNotifier().show_toast("DDL Agent 提醒", message, duration=8, threaded=True)
        except Exception:
            pass

    def _job_ids_for(self, assignment_id: str, remind_before_hours: list[int]) -> list[str]:
        ids = [f"{assignment_id}:{h}h" for h in remind_before_hours]
        ids.append(f"{assignment_id}:due")
        return ids

    def cancel_for_assignment(self, assignment_id: str, remind_before_hours: list[int] | None = None) -> None:
        """取消某作业的全部调度任务。"""
        if remind_before_hours is None:
            scheduled = self.list_scheduled().get(assignment_id, [])
            remind_before_hours = [e.get("hours_before", 0) for e in scheduled if e.get("hours_before", 0) > 0]
        job_ids = self._job_ids_for(assignment_id, remind_before_hours)
        for job_id in job_ids:
            try:
                self.scheduler.remove_job(job_id)
            except Exception:
                pass
        self._remove_persisted(assignment_id)

    def schedule_for_assignment(self, assignment: Assignment) -> list[dict]:
        """为单条作业注册截止前提醒，返回已调度的提醒计划。"""
        self.cancel_for_assignment(assignment.id, assignment.remind_before_hours)

        scheduled: list[dict] = []
        now = datetime.now()

        for hours_before in assignment.remind_before_hours:
            fire_at = assignment.deadline - timedelta(hours=hours_before)
            if fire_at <= now:
                continue

            job_id = f"{assignment.id}:{hours_before}h"
            message = (
                f"「{assignment.title}」"
                f"{f'（{assignment.course}）' if assignment.course else ''}"
                f" 将在 {hours_before} 小时后到期（截止 {assignment.deadline:%m-%d %H:%M}）"
            )

            self.scheduler.add_job(
                func=lambda m=message: self.on_fire(m),
                trigger=DateTrigger(run_date=fire_at),
                id=job_id,
                replace_existing=True,
            )
            scheduled.append({
                "job_id": job_id,
                "fire_at": fire_at.isoformat(timespec="minutes"),
                "hours_before": hours_before,
                "message": message,
            })

        if assignment.deadline > now:
            due_job_id = f"{assignment.id}:due"
            due_message = f"[DUE] 截止提醒：「{assignment.title}」现在到期！"
            self.scheduler.add_job(
                func=lambda m=due_message: self.on_fire(m),
                trigger=DateTrigger(run_date=assignment.deadline),
                id=due_job_id,
                replace_existing=True,
            )
            scheduled.append({
                "job_id": due_job_id,
                "fire_at": assignment.deadline.isoformat(timespec="minutes"),
                "hours_before": 0,
                "message": due_message,
            })

        self._persist_scheduled(assignment.id, scheduled)
        return scheduled

    def restore_from_store(self, store: AssignmentStore) -> int:
        """从本地存储恢复未完成作业的提醒调度。"""
        now = datetime.now()
        count = 0
        for assignment in store.list(filter="all"):
            if assignment.deadline <= now:
                continue
            self.schedule_for_assignment(assignment)
            count += 1
        return count

    def _persist_scheduled(self, assignment_id: str, scheduled: list[dict]) -> None:
        path = self.data_dir / "scheduled_reminders.json"
        existing: dict = {}
        if path.exists():
            with path.open("r", encoding="utf-8") as f:
                existing = json.load(f)
        existing[assignment_id] = scheduled
        with path.open("w", encoding="utf-8") as f:
            json.dump(existing, f, ensure_ascii=False, indent=2)

    def _remove_persisted(self, assignment_id: str) -> None:
        path = self.data_dir / "scheduled_reminders.json"
        if not path.exists():
            return
        with path.open("r", encoding="utf-8") as f:
            existing = json.load(f)
        if assignment_id in existing:
            del existing[assignment_id]
            with path.open("w", encoding="utf-8") as f:
                json.dump(existing, f, ensure_ascii=False, indent=2)

    def list_scheduled(self) -> dict:
        path = self.data_dir / "scheduled_reminders.json"
        if not path.exists():
            return {}
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)

    def shutdown(self) -> None:
        self.scheduler.shutdown(wait=False)
