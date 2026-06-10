"""DdlService 与提醒生命周期单元测试（不调用 LLM）。"""

from __future__ import annotations

import json
import shutil
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from tools.assignments import AssignmentStore
from tools.reminders import ReminderScheduler
from tools.service import DdlService


@pytest.fixture
def temp_service():
    tmp = Path(tempfile.mkdtemp())
    service = DdlService(tmp)
    yield service
    service.shutdown()
    shutil.rmtree(tmp)


def _future_deadline(minutes: int = 30) -> str:
    return (datetime.now() + timedelta(minutes=minutes)).isoformat(timespec="seconds")


def test_add_and_list(temp_service: DdlService):
    result = temp_service.dispatch("add_assignment", {
        "title": "高数习题",
        "deadline": _future_deadline(),
        "course": "高等数学",
    })
    assert result["ok"] is True
    listed = temp_service.dispatch("list_assignments", {"filter": "all"})
    assert listed["count"] == 1
    assert listed["assignments"][0]["title"] == "高数习题"


def test_priority_dashboard(temp_service: DdlService):
    temp_service.dispatch("add_assignment", {
        "title": "A",
        "deadline": _future_deadline(60),
    })
    board = temp_service.dispatch("get_priority_dashboard", {})
    assert len(board["dashboard"]) == 1
    assert len(board["today_focus"]) >= 1


def test_mark_done_cancels_reminders(temp_service: DdlService):
    added = temp_service.dispatch("add_assignment", {
        "title": "待完成",
        "deadline": _future_deadline(120),
        "remind_before_hours": [1],
    })
    aid = added["assignment"]["id"]
    temp_service.dispatch("mark_assignment_done", {"assignment_id": aid})
    listed = temp_service.dispatch("list_assignments", {})
    assert listed["count"] == 0


def test_delete_assignment(temp_service: DdlService):
    added = temp_service.dispatch("add_assignment", {
        "title": "删除我",
        "deadline": _future_deadline(),
    })
    aid = added["assignment"]["id"]
    deleted = temp_service.dispatch("delete_assignment", {"assignment_id": aid})
    assert deleted["ok"] is True
    listed = temp_service.dispatch("list_assignments", {})
    assert listed["count"] == 0


def test_update_reminders(temp_service: DdlService):
    added = temp_service.dispatch("add_assignment", {
        "title": "更新提醒",
        "deadline": _future_deadline(180),
        "remind_before_hours": [24],
    })
    aid = added["assignment"]["id"]
    updated = temp_service.dispatch("update_reminders", {
        "assignment_id": aid,
        "remind_before_hours": [3, 1],
    })
    assert updated["ok"] is True
    assert updated["assignment"]["remind_before_hours"] == [3, 1]


def test_restore_reminders_after_restart():
    tmp = Path(tempfile.mkdtemp())
    try:
        svc1 = DdlService(tmp)
        svc1.dispatch("add_assignment", {
            "title": "重启测试",
            "deadline": _future_deadline(90),
            "remind_before_hours": [1],
        })
        svc1.shutdown()

        svc2 = DdlService(tmp)
        count = svc2.restore_reminders()
        assert count >= 1
        scheduled = svc2.dispatch("list_scheduled_reminders", {})
        assert len(scheduled["scheduled"]) >= 1
        svc2.shutdown()
    finally:
        shutil.rmtree(tmp)


def test_export_weekly_briefing(temp_service: DdlService):
    temp_service.dispatch("add_assignment", {
        "title": "周报条目",
        "deadline": _future_deadline(1440),
        "course": "线性代数",
    })
    result = temp_service.dispatch("export_weekly_briefing", {"days_ahead": 7})
    assert result["ok"] is True
    path = Path(result["path"])
    assert path.exists()
    content = path.read_text(encoding="utf-8")
    assert "周报条目" in content
    assert "线性代数" in content


def test_cancel_for_assignment():
    tmp = Path(tempfile.mkdtemp())
    try:
        store = AssignmentStore(tmp)
        sched = ReminderScheduler(tmp)
        dl = datetime.now() + timedelta(hours=2)
        a = store.add("x", dl, remind_before_hours=[1])
        sched.schedule_for_assignment(a)
        assert a.id in sched.list_scheduled()
        sched.cancel_for_assignment(a.id, a.remind_before_hours)
        assert a.id not in sched.list_scheduled()
        sched.shutdown()
    finally:
        shutil.rmtree(tmp)
