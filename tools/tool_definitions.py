"""工具定义单源：OpenAI function calling schema。"""

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "add_assignment",
            "description": "添加一条作业并持久化到本地，同时自动调度截止前提醒。",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "作业标题"},
                    "course": {"type": "string", "description": "课程名称，可选"},
                    "deadline": {
                        "type": "string",
                        "description": "截止日期时间，ISO 8601，如 2026-05-30T23:59:00",
                    },
                    "description": {"type": "string", "description": "备注"},
                    "priority": {
                        "type": "string",
                        "enum": ["low", "medium", "high"],
                        "description": "优先级",
                    },
                    "remind_before_hours": {
                        "type": "array",
                        "items": {"type": "integer"},
                        "description": "截止前多少小时提醒，如 [24, 3, 1]",
                    },
                },
                "required": ["title", "deadline"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_assignments",
            "description": "列出本地已保存的待完成作业。",
            "parameters": {
                "type": "object",
                "properties": {
                    "filter": {
                        "type": "string",
                        "enum": ["all", "upcoming", "overdue", "today"],
                        "description": "筛选条件",
                    },
                    "days_ahead": {
                        "type": "integer",
                        "description": "upcoming 模式下向前看多少天，默认 7",
                    },
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_priority_dashboard",
            "description": "按紧急程度排序所有待完成作业，返回今日优先建议。",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "mark_assignment_done",
            "description": "将指定作业标记为已完成，并取消相关提醒。",
            "parameters": {
                "type": "object",
                "properties": {
                    "assignment_id": {"type": "string", "description": "作业 ID"},
                },
                "required": ["assignment_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "delete_assignment",
            "description": "删除指定作业记录，并取消相关提醒。删除前若只有标题无 ID，应先 list_assignments 确认 ID。",
            "parameters": {
                "type": "object",
                "properties": {
                    "assignment_id": {"type": "string", "description": "作业 ID"},
                },
                "required": ["assignment_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_reminders",
            "description": "更新某作业的提醒时间点并重新调度。",
            "parameters": {
                "type": "object",
                "properties": {
                    "assignment_id": {"type": "string"},
                    "remind_before_hours": {
                        "type": "array",
                        "items": {"type": "integer"},
                    },
                },
                "required": ["assignment_id", "remind_before_hours"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_scheduled_reminders",
            "description": "查看当前已调度的所有提醒任务。",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "export_weekly_briefing",
            "description": "导出未来一周作业 DDL 简报到本地 Markdown 文件。",
            "parameters": {
                "type": "object",
                "properties": {
                    "days_ahead": {
                        "type": "integer",
                        "description": "向前看多少天，默认 7",
                    },
                },
                "required": [],
            },
        },
    },
]

TOOL_NAMES = [t["function"]["name"] for t in TOOL_SCHEMAS]
