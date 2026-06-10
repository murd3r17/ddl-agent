# 工具调用示例

## add_assignment

正确：
```json
{"title": "高数习题5", "course": "高等数学", "deadline": "2026-05-30T23:00:00", "remind_before_hours": [24, 3]}
```

常见错误：
- `deadline` 写成「后天」而非 ISO 8601
- `remind_before_hours` 写成字符串 `"24"` 而非数组 `[24]`

## list_assignments

```json
{"filter": "upcoming", "days_ahead": 7}
```

## get_priority_dashboard

```json
{}
```

## mark_assignment_done / delete_assignment

先 list 拿到 `id`，再：
```json
{"assignment_id": "550e8400-e29b-41d4-a716-446655440000"}
```

## update_reminders

多轮场景：用户录入后说「提前 3 小时提醒刚才那条」
```json
{"assignment_id": "<上一轮返回的 id>", "remind_before_hours": [24, 3]}
```

## export_weekly_briefing

```json
{"days_ahead": 7}
```

返回 `path` 后告知用户文件位置。

## list_scheduled_reminders

```json
{}
```
